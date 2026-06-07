from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from app.models.document import UploadedDocument, DocumentChunk
from app.repositories.base import BaseRepository

class DocumentRepository(BaseRepository[UploadedDocument]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, UploadedDocument)

    async def get_by_user_id(self, user_id: str) -> List[UploadedDocument]:
        result = await self.db.execute(
            select(UploadedDocument)
            .options(selectinload(UploadedDocument.chunks))
            .filter(UploadedDocument.user_id == user_id)
        )
        return list(result.scalars().all())

    async def get_with_chunks(self, document_id: str) -> Optional[UploadedDocument]:
        result = await self.db.execute(
            select(UploadedDocument)
            .options(selectinload(UploadedDocument.chunks))
            .filter(UploadedDocument.id == document_id)
        )
        return result.scalars().first()

class DocumentChunkRepository(BaseRepository[DocumentChunk]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, DocumentChunk)
