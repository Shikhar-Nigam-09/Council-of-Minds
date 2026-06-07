import logging
import json
import uuid
from typing import Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException
import jwt

from app.core.config import settings
from app.core.exceptions import AuthenticationException
from app.core.security import hash_password, verify_password, create_access_token
from app.models.user import User
from app.models.preference import UserPreference
from app.repositories.user_repository import UserRepository
from app.services.auth.provider import AuthProvider

logger = logging.getLogger("council_of_minds.services.auth.local")

class LocalAuthProvider(AuthProvider):
    async def register(self, db: AsyncSession, email: str, password: str, display_name: str) -> User:
        user_repo = UserRepository(db)
        existing = await user_repo.get_by_email(email)
        if existing:
            raise HTTPException(status_code=400, detail="User with this email already exists")
            
        hashed_pw = hash_password(password)
        db_user = User(id=str(uuid.uuid4()), email=email, display_name=display_name, hashed_password=hashed_pw)
        db.add(db_user)
        
        default_weights = {"logical": 20, "rational": 20, "practical": 20, "spiritual": 20, "skeptical": 20}
        db_pref = UserPreference(
            user_id=db_user.id,
            theme="dark",
            font_size="md",
            default_weights_json=json.dumps(default_weights)
        )
        db.add(db_pref)
        await db.commit()
        await db.refresh(db_user)
        return db_user

    async def login(self, db: AsyncSession, email: str, password: str) -> Dict[str, Any]:
        user_repo = UserRepository(db)
        db_user = await user_repo.get_by_email(email)
        if not db_user or not db_user.hashed_password:
            raise AuthenticationException("Invalid credentials")
            
        if not verify_password(password, db_user.hashed_password):
            raise AuthenticationException("Invalid credentials")
            
        token = create_access_token({"sub": db_user.id})
        return {
            "access_token": token,
            "user_id": db_user.id,
            "email": db_user.email
        }

    async def verify_token(self, token: str) -> Dict[str, Any]:
        try:
            payload = jwt.decode(
                token, 
                settings.APP_SECRET_KEY, 
                algorithms=[settings.JWT_ALGORITHM]
            )
            return payload
        except jwt.ExpiredSignatureError:
            raise AuthenticationException("Session has expired")
        except jwt.InvalidTokenError:
            raise AuthenticationException("Invalid authentication token")
