from sqlalchemy.ext.asyncio import AsyncSession
from app.models.question import AgentOutput
from app.repositories.base import BaseRepository

class AgentOutputRepository(BaseRepository[AgentOutput]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, AgentOutput)
