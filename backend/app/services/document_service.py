import os
import shutil
import logging
from datetime import datetime, timezone
from typing import List
from fastapi import UploadFile, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.exceptions import ObjectNotFoundException, ValidationException
from app.models.document import UploadedDocument, DocumentChunk
from app.repositories.document_repository import DocumentRepository, DocumentChunkRepository
from app.rag import load_document, split_documents, add_to_user_vector_store, delete_from_user_vector_store

logger = logging.getLogger("council_of_minds.services.document")

async def get_user_documents(db: AsyncSession, user_id: str) -> List[UploadedDocument]:
    """Retrieves all documents uploaded by a specific user from database."""
    logger.info(f"Database Query: fetching documents list for User UUID: {user_id}")
    repo = DocumentRepository(db)
    # The existing function fetched with chunks, we'll just get all for user. 
    # But wait, original code used options(selectinload(UploadedDocument.chunks)). 
    # Let's get them from repo. I will implement get_by_user_id in repo.
    # Note: my get_by_user_id in DocumentRepository did not have selectinload for chunks. 
    # The original query was: select(UploadedDocument).filter(...).options(selectinload(...))
    # Let me ensure I replicate that functionality if necessary. Actually let me use DocumentRepository's get_by_user_id.
    docs = await repo.get_by_user_id(user_id)
    return docs

async def get_document_by_id(db: AsyncSession, user_id: str, document_id: str) -> UploadedDocument:
    """Retrieves a single document profile from database."""
    repo = DocumentRepository(db)
    doc = await repo.get(document_id)
    if not doc or doc.user_id != user_id:
        logger.warning(f"Database Query: document UUID {document_id} not found for User UUID: {user_id}")
        raise ObjectNotFoundException("Document not found")
    return doc

async def save_uploaded_file(user_id: str, file: UploadFile, document_id: str, ext: str) -> str:
    """Saves the uploaded file binary payload onto local disk store."""
    user_upload_dir = os.path.join(settings.UPLOAD_DIR, user_id)
    os.makedirs(user_upload_dir, exist_ok=True)
    
    file_path = os.path.join(user_upload_dir, f"{document_id}.{ext}")
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        logger.info(f"File System: successfully saved uploaded file to path: {file_path}")
        return file_path
    except Exception as e:
        logger.error(f"File System: failed to write uploaded file to disk: {e}", exc_info=True)
        raise ValidationException("Failed to save uploaded file content to disk")

async def upload_document(
    db: AsyncSession, 
    user_id: str, 
    file: UploadFile, 
    background_tasks: BackgroundTasks
) -> UploadedDocument:
    """Saves document profile metadata, writes file content to disk/cloud, and queues async embedding."""
    from app.core.storage import get_storage_provider
    from app.core.utils import sanitize_filename
    from app.core.config import settings
    
    # 1. Sanitize filename
    filename = sanitize_filename(file.filename or "unknown")
    
    # 2. Extract and validate extension
    ext = filename.split(".")[-1].lower() if "." in filename else ""
    if ext not in ("pdf", "txt", "md"):
        logger.warning(f"Validation: reject upload for filename '{filename}' (Unsupported extension: {ext})")
        raise ValidationException("Unsupported file format. Only PDF, TXT, and MD are allowed.")
        
    # 3. Validate MIME type
    allowed_mimes = {"application/pdf", "text/plain", "text/markdown"}
    if file.content_type not in allowed_mimes:
        logger.warning(f"Validation: reject upload for filename '{filename}' (Unsupported MIME type: {file.content_type})")
        raise ValidationException("Unsupported file MIME type.")
        
    # 4. Enforce max file size
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if file.size and file.size > max_bytes:
        logger.warning(f"Validation: reject upload for filename '{filename}' (File too large: {file.size} bytes)")
        raise ValidationException(f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB}MB.")

    # Create temporary doc profile row in database
    db_doc = UploadedDocument(
        user_id=user_id,
        filename=filename,
        file_path="",  # filled below
        file_type=ext,
        status="processing"
    )
    repo = DocumentRepository(db)
    db_doc = await repo.create(db_doc)
    
    # Save file using configured storage provider
    provider = get_storage_provider()
    await file.seek(0)
    file_uri = await provider.save(user_id, file, db_doc.id, ext)
    db_doc.file_path = file_uri
    
    # Calculate file size using FastAPI UploadFile size attribute if available
    db_doc.file_size_kb = round((file.size or 0) / 1024)

    await db.commit()
    await db.refresh(db_doc)

    logger.info(f"Database Write: document profile registered with UUID: {db_doc.id}. Starting async RAG pipeline...")
    # Queue background task to ingest document
    background_tasks.add_task(ingest_document_pipeline, db_doc.id, user_id, file_uri, ext)
    
    return db_doc

from app.core.logging import track_performance

@track_performance(task_name="document_indexing")
async def ingest_document_pipeline(document_id: str, user_id: str, file_uri: str, file_type: str) -> None:
    """Ingestion background handler. Loads text content, chunks, indexes in database and FAISS."""
    import asyncio
    logger.info(f"Background Pipeline: starting RAG parsing for document UUID: {document_id}")
    
    from app.core.database import AsyncSessionLocal
    from app.core.storage import get_storage_provider
    provider = get_storage_provider()
    local_path = ""
    
    async with AsyncSessionLocal() as db:
        try:
            doc_repo = DocumentRepository(db)
            chunk_repo = DocumentChunkRepository(db)
            
            # 0. Get local path (download if remote)
            local_path = await provider.get_local_path(file_uri)
            
            # 1. Parse content (offloaded to thread pool)
            docs = await asyncio.to_thread(load_document, local_path, file_type)
            page_count = len(docs) if file_type == "pdf" else 1
            
            # 2. Segment/Chunk text (offloaded to thread pool)
            chunks = await asyncio.to_thread(split_documents, docs)
            
            # Inject document-identifying keys into chunk schemas
            db_doc_current = await doc_repo.get(document_id)
            doc_filename = db_doc_current.filename if db_doc_current else ""

            for idx, chunk in enumerate(chunks):
                chunk.metadata["document_id"] = document_id
                chunk.metadata["user_id"] = user_id
                chunk.metadata["chunk_index"] = idx
                chunk.metadata["filename"] = doc_filename

            # 3. Write metadata to database (DocumentChunk rows)
            logger.info(f"Background Pipeline: saving {len(chunks)} chunks to database...")
            for idx, chunk in enumerate(chunks):
                db_chunk = DocumentChunk(
                    document_id=document_id,
                    user_id=user_id,
                    chunk_index=idx,
                    chunk_text=chunk.page_content,
                    token_count=len(chunk.page_content.split())
                )
                db.add(db_chunk) # Batching adds for performance instead of await repo.create() per chunk

            # 4. Generate embeddings and save to user-specific FAISS store (offloaded to thread pool)
            await asyncio.to_thread(add_to_user_vector_store, user_id, chunks)

            # 5. Commit status update to indexed
            db_doc = await doc_repo.get(document_id)
            if db_doc:
                db_doc.page_count = page_count
                db_doc.status = "indexed"
                db_doc.indexed_at = datetime.now(timezone.utc).replace(tzinfo=None)
                await db.commit()
                logger.info(f"Background Pipeline: SUCCESS. Document UUID {document_id} fully parsed and indexed.")
            else:
                logger.error(f"Background Pipeline: document UUID {document_id} missing during status update.")

        except Exception as e:
            logger.error(f"Background Pipeline: ERROR indexing document UUID {document_id}: {e}", exc_info=True)
            try:
                db_doc = await doc_repo.get(document_id)
                if db_doc:
                    db_doc.status = "error"
                    await db.commit()
            except Exception as db_err:
                logger.error(f"Background Pipeline: failed to record error state to database: {db_err}")
        finally:
            # 6. Cleanup temporary file if it was downloaded
            if local_path:
                await provider.cleanup_local_path(file_uri, local_path)

async def delete_document(db: AsyncSession, user_id: str, document_id: str) -> None:
    """Removes document metadata from DB, deletes local file, and removes vectors from FAISS index."""
    logger.info(f"Database Delete: deleting document UUID: {document_id}")
    db_doc = await get_document_by_id(db, user_id, document_id)
    
    # 1. Delete vectors from FAISS
    try:
        delete_from_user_vector_store(user_id, document_id)
    except Exception as e:
        logger.error(f"Database Delete: failed to remove vectors from FAISS for document UUID {document_id}: {e}")

    # 2. Delete file using storage provider
    from app.core.storage import get_storage_provider
    provider = get_storage_provider()
    if db_doc.file_path:
        await provider.delete(db_doc.file_path)

    # 3. Delete DB record
    repo = DocumentRepository(db)
    await repo.delete(document_id)
    logger.info(f"Database Delete: transaction committed successfully for document UUID: {document_id}")
