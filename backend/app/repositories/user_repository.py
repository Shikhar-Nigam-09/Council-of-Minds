from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.user import User
from app.models.preference import UserPreference
from app.repositories.base import BaseRepository

class UserRepository(BaseRepository[User]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, User)

    async def get_by_email(self, email: str) -> Optional[User]:
        result = await self.db.execute(select(User).filter(User.email == email))
        return result.scalars().first()

class UserPreferenceRepository(BaseRepository[UserPreference]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, UserPreference)

    async def get_by_user_id(self, user_id: str) -> Optional[UserPreference]:
        result = await self.db.execute(select(UserPreference).filter(UserPreference.user_id == user_id))
        return result.scalars().first()
