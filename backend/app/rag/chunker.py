import logging
from typing import List
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

logger = logging.getLogger("council_of_minds.rag.chunker")

def split_documents(documents: List[Document]) -> List[Document]:
    """Splits a list of Document objects into smaller chunks of 800 characters."""
    logger.info(f"RAG Chunker: Splitting {len(documents)} document objects/pages...")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    logger.info(f"DEBUG RAG Chunker: Chunk size settings: chunk_size=800, chunk_overlap=100")
    chunks = splitter.split_documents(documents)
    logger.info(f"DEBUG RAG Chunker: Number of chunks before filtering: {len(chunks)}")
    
    # Let's see if there's any implicit filtering or if chunks is literally 0 from split_documents
    logger.info(f"DEBUG RAG Chunker: Number of chunks after filtering: {len(chunks)}")
    logger.info(f"RAG Chunker: Splitting finished. Generated {len(chunks)} chunks.")
    return chunks
