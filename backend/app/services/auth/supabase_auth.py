import logging
import json
from typing import Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from supabase import create_client, Client
import jwt

from app.core.config import settings
from app.core.exceptions import AuthenticationException
from app.models.user import User
from app.models.preference import UserPreference
from app.repositories.user_repository import UserRepository
from app.services.auth.provider import AuthProvider
from app.services import user_service

logger = logging.getLogger("council_of_minds.services.auth.supabase")

class SupabaseAuthProvider(AuthProvider):
    def __init__(self):
        self.supabase: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)

    async def register(self, db: AsyncSession, email: str, password: str, display_name: str) -> User:
        auth_res = self.supabase.auth.sign_up({
            "email": email,
            "password": password
        })
        
        if not auth_res.user:
            raise AuthenticationException("Failed to register user with Supabase")
            
        supabase_uid = auth_res.user.id
        user_repo = UserRepository(db)
        existing = await user_repo.get_by_email(email)
        if existing:
            return existing
            
        db_user = User(id=supabase_uid, email=email, display_name=display_name)
        db.add(db_user)
        
        default_weights = {"logical": 20, "rational": 20, "practical": 20, "spiritual": 20, "skeptical": 20}
        db_pref = UserPreference(
            user_id=supabase_uid,
            theme="dark",
            font_size="md",
            default_weights_json=json.dumps(default_weights)
        )
        db.add(db_pref)
        await db.commit()
        await db.refresh(db_user)
        return db_user

    async def login(self, db: AsyncSession, email: str, password: str) -> Dict[str, Any]:
        auth_res = self.supabase.auth.sign_in_with_password({
            "email": email,
            "password": password
        })
        
        if not auth_res.session:
            raise AuthenticationException("Failed to authenticate with Supabase")
            
        db_user = await user_service.get_user_by_id(db, auth_res.user.id)
        if not db_user:
            raise AuthenticationException("User profile missing")
            
        return {
            "access_token": auth_res.session.access_token,
            "user_id": db_user.id,
            "email": db_user.email
        }

    async def verify_token(self, token: str) -> Dict[str, Any]:
        try:
            payload = jwt.decode(
                token, 
                settings.SUPABASE_JWT_SECRET, 
                algorithms=["HS256"],
                audience="authenticated"
            )
            return payload
        except jwt.ExpiredSignatureError:
            raise AuthenticationException("Session has expired")
        except jwt.InvalidTokenError as e:
            raise AuthenticationException("Invalid authentication token")
