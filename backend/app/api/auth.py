import logging
from typing import Optional
from fastapi import APIRouter, Depends, status, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import verify_access_token
from app.core.exceptions import AuthenticationException
from app.schemas.auth import RegisterRequest, UserResponse, LoginRequest, LoginResponse
from app.services import user_service
from app.models.user import User

from app.services.auth.local_auth import LocalAuthProvider

logger = logging.getLogger("council_of_minds.api.auth")
router = APIRouter()
security_scheme = HTTPBearer(auto_error=False)

# Currently active authentication provider
auth_provider = LocalAuthProvider()

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Dependency injection helper to validate JWT and return the current user."""
    if not credentials:
        raise AuthenticationException("Not authenticated")

    logger.info("HTTP Dependency: validating JWT session token...")
    token = credentials.credentials
    payload = await auth_provider.verify_token(token)
        
    user_id = payload.get("sub")
    if not user_id:
        raise AuthenticationException("Invalid authentication token payload")
    
    user = await user_service.get_user_by_id(db, user_id)
    if not user:
        raise AuthenticationException("User matching credentials not found")
        
    return user

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(request: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """Registers a new user using the active auth provider."""
    try:
        user = await auth_provider.register(
            db=db,
            email=request.email,
            password=request.password,
            display_name=request.display_name
        )
        return UserResponse(
            user_id=user.id,
            email=user.email,
            display_name=user.display_name,
            created_at=user.created_at
        )
    except Exception as e:
        logger.error(f"POST /register: failed for email {request.email}: {e}", exc_info=True)
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Logs in an existing user using the active auth provider."""
    try:
        result = await auth_provider.login(db, request.email, request.password)
        return LoginResponse(
            user_id=result["user_id"],
            email=result["email"],
            session_token=result["access_token"]
        )
    except Exception as e:
        logger.warning(f"POST /login: login rejected. Error: {e}")
        raise HTTPException(status_code=401, detail="Invalid credentials")

@router.post("/token")
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    """OAuth2 compatible token login, required for frontend useApi.ts hook."""
    try:
        result = await auth_provider.login(db, form_data.username, form_data.password)
        return {
            "access_token": result["access_token"],
            "token_type": "bearer",
            "user_id": result["user_id"]
        }
    except Exception as e:
        logger.warning(f"POST /token: login rejected. Error: {e}")
        raise HTTPException(status_code=401, detail="Invalid credentials")

