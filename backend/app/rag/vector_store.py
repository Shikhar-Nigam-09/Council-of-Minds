import os
import logging
from typing import List
from langchain_core.documents import Document
from app.core.config import settings
from app.rag.embeddings import get_embeddings_model

logger = logging.getLogger("council_of_minds.rag.vector_store")

def get_user_vector_store_path(user_id: str) -> str:
    """Returns the isolated local folder path of the user's FAISS vector store."""
    return os.path.join(settings.VECTOR_STORE_PATH, user_id)

def add_to_user_vector_store(user_id: str, chunks: List[Document]) -> None:
    """Inserts text chunks to the user's isolated FAISS vector database."""
    if not chunks:
        logger.info("RAG Vector Store: No chunks to add to vector database.")
        return

    folder_path = get_user_vector_store_path(user_id)
    embeddings = get_embeddings_model()

    from langchain_community.vectorstores import FAISS

    logger.info(f"RAG Vector Store: Adding {len(chunks)} chunks to vector store for user UUID: {user_id}")
    
    # Check if the user already has a saved FAISS index
    index_file = os.path.join(folder_path, "index.faiss")
    if os.path.exists(index_file):
        logger.info(f"RAG Vector Store: Loading existing FAISS index from: {folder_path}")
        db = FAISS.load_local(folder_path, embeddings, allow_dangerous_deserialization=True)
        db.add_documents(chunks)
    else:
        logger.info(f"RAG Vector Store: Creating new FAISS index for user UUID: {user_id}")
        os.makedirs(folder_path, exist_ok=True)
        db = FAISS.from_documents(chunks, embeddings)

    db.save_local(folder_path)
    logger.info(f"RAG Vector Store: Saved updated FAISS index to: {folder_path}")

def delete_from_user_vector_store(user_id: str, document_id: str) -> None:
    """Deletes all vector store entries belonging to a specific document UUID."""
    folder_path = get_user_vector_store_path(user_id)
    index_file = os.path.join(folder_path, "index.faiss")
    if not os.path.exists(index_file):
        logger.info(f"RAG Vector Store: No FAISS index found for user UUID: {user_id}. Skipping deletion.")
        return

    embeddings = get_embeddings_model()
    logger.info(f"RAG Vector Store: Removing vectors for document UUID: {document_id} from user {user_id} store")
    
    from langchain_community.vectorstores import FAISS
    db = FAISS.load_local(folder_path, embeddings, allow_dangerous_deserialization=True)
    
    # Filter internal docstore IDs that match document_id
    ids_to_delete = [
        v_id for v_id, doc in db.docstore._dict.items()
        if doc.metadata.get("document_id") == document_id
    ]
    
    if ids_to_delete:
        logger.info(f"RAG Vector Store: Deleting {len(ids_to_delete)} vectors matching document metadata")
        db.delete(ids_to_delete)
        db.save_local(folder_path)
        logger.info("RAG Vector Store: Successfully deleted document vectors and saved index.")
    else:
        logger.info(f"RAG Vector Store: No vector entries found matching document UUID: {document_id}")
