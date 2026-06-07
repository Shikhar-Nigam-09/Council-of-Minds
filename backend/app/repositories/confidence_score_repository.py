from sqlalchemy.ext.asyncio import AsyncSession
from app.models.answer import ConfidenceScore
from app.repositories.base import BaseRepository

class ConfidenceScoreRepository(BaseRepository[ConfidenceScore]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, ConfidenceScore)
