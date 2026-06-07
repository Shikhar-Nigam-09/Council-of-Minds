from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User

class AuthProvider(ABC):
    @abstractmethod
    async def register(self, db: AsyncSession, email: str, password: str, display_name: str) -> User:
        pass

    @abstractmethod
    async def login(self, db: AsyncSession, email: str, password: str) -> Dict[str, Any]:
        """Returns a dictionary containing access_token, user_id, etc."""
        pass

    @abstractmethod
    async def verify_token(self, token: str) -> Dict[str, Any]:
        """Decodes the token and returns the payload."""
        pass
