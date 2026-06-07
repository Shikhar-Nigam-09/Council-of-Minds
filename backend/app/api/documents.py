import logging
from fastapi import APIRouter, Depends, UploadFile, File, BackgroundTasks, status, Response
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.user import User
from app.schemas.document import DocumentUploadResponse, DocumentListResponse, DocumentResponse
from app.services import document_service

logger = logging.getLogger("council_of_minds.api.documents")
router = APIRouter()

@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Receives file upload and queues background chunking/indexing pipeline."""
    logger.info(f"POST /documents/upload: request received for file '{file.filename}' from user: {current_user.email}")
    db_doc = await document_service.upload_document(
        db=db,
        user_id=current_user.id,
        file=file,
        background_tasks=background_tasks
    )
    return DocumentUploadResponse(
        document_id=db_doc.id,
        filename=db_doc.filename,
        status=db_doc.status,
        file_size_kb=db_doc.file_size_kb,
        message="Document received. Indexing in progress."
    )

@router.get("", response_model=DocumentListResponse)
async def list_documents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Lists all files in the knowledge base uploaded by the user."""
    logger.info(f"GET /documents: fetching files for user: {current_user.email}")
    docs = await document_service.get_user_documents(db, current_user.id)
    
    docs_response = [
        DocumentResponse(
            document_id=d.id,
            filename=d.filename,
            file_type=d.file_type,
            file_size_kb=d.file_size_kb,
            chunk_count=len(d.chunks),
            status=d.status,
            uploaded_at=d.uploaded_at
        )
        for d in docs
    ]
    return DocumentListResponse(
        documents=docs_response,
        total=len(docs_response)
    )

@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Removes a document from storage, SQLite database, and FAISS index."""
    logger.info(f"DELETE /documents/{document_id}: remove request from user: {current_user.email}")
    await document_service.delete_document(db, current_user.id, document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
