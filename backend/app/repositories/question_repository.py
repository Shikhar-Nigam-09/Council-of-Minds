from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from app.models.question import Question
from app.models.answer import FinalAnswer
from app.repositories.base import BaseRepository

class QuestionRepository(BaseRepository[Question]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, Question)

    async def get_by_user_id(self, user_id: str) -> List[Question]:
        result = await self.db.execute(
            select(Question)
            .options(
                selectinload(Question.final_answer),
                selectinload(Question.agent_outputs),
                selectinload(Question.confidence_score)
            )
            .filter(Question.user_id == user_id)
            .order_by(Question.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_with_relations(self, question_id: str) -> Optional[Question]:
        result = await self.db.execute(
            select(Question)
            .options(
                selectinload(Question.final_answer),
                selectinload(Question.agent_outputs),
                selectinload(Question.confidence_score)
            )
            .filter(Question.id == question_id)
        )
        return result.scalars().first()

class FinalAnswerRepository(BaseRepository[FinalAnswer]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, FinalAnswer)
