import os
import logging
from typing import List
from langchain_core.documents import Document
from app.core.exceptions import ValidationException

logger = logging.getLogger("council_of_minds.rag.loaders")

def load_document(file_path: str, file_type: str) -> List[Document]:
    """Loads a document from disk based on its file type and returns a list of Document objects."""
    logger.info(f"RAG Loader: Loading file: '{file_path}' of type '{file_type}'")
    if not os.path.exists(file_path):
        logger.error(f"RAG Loader: File not found: {file_path}")
        raise ValidationException("File not found on disk")

    try:
        if file_type == "pdf":
            from langchain_community.document_loaders import PyMuPDFLoader
            # Uses PyMuPDF (fitz) to load PDFs fast and clean
            loader = PyMuPDFLoader(file_path)
            docs = loader.load()
        elif file_type in ("txt", "md"):
            from langchain_community.document_loaders import TextLoader
            loader = TextLoader(file_path, encoding="utf-8")
            docs = loader.load()
        else:
            logger.error(f"RAG Loader: Unsupported file type: {file_type}")
            raise ValidationException(f"Unsupported file type: {file_type}")
            
        logger.info(f"DEBUG RAG Loader: Loaded {len(docs)} documents.")
        for idx, d in enumerate(docs):
            text_len = len(d.page_content)
            preview = repr(d.page_content[:200])
            logger.info(f"DEBUG RAG Loader [Doc {idx}]: length={text_len}, content_preview={preview}")
            
        return docs
    except Exception as e:
        logger.error(f"RAG Loader: Failed to load document {file_path}: {e}", exc_info=True)
        raise ValidationException(f"Failed to parse document content: {str(e)}")
