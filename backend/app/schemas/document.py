from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict

class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    status: str
    file_size_kb: Optional[int] = None
    message: str

class DocumentStatusResponse(BaseModel):
    document_id: str
    status: str
    chunk_count: int
    indexed_at: Optional[datetime] = None

class DocumentResponse(BaseModel):
    document_id: str
    filename: str
    file_type: str
    file_size_kb: Optional[int] = None
    chunk_count: int
    status: str
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)

class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int
