import json
import logging
from typing import Optional, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.models.preference import UserPreference
from app.core.exceptions import ObjectNotFoundException, ValidationException
from app.repositories.user_repository import UserRepository, UserPreferenceRepository

logger = logging.getLogger("council_of_minds.services.user")

async def get_user_by_email(db: AsyncSession, email: str) -> Optional[User]:
    """Retrieves a user from the database by email address."""
    logger.info(f"Database Query: fetching user by email: {email}")
    repo = UserRepository(db)
    user = await repo.get_by_email(email)
    if user:
        logger.info(f"Database Query: found user UUID: {user.id} for email: {email}")
    else:
        logger.info(f"Database Query: no user found for email: {email}")
    return user

async def get_user_by_id(db: AsyncSession, user_id: str) -> Optional[User]:
    """Retrieves a user from the database by user UUID."""
    logger.info(f"Database Query: fetching user by UUID: {user_id}")
    repo = UserRepository(db)
    user = await repo.get(user_id)
    if user:
        logger.info(f"Database Query: found user for email: {user.email}")
    else:
        logger.info(f"Database Query: no user found for UUID: {user_id}")
    return user

async def create_user(db: AsyncSession, email: str, display_name: Optional[str]) -> User:
    """Registers a new user and initializes default preferences."""
    logger.info(f"Database Write: initiating transaction for user registration: {email}")
    existing = await get_user_by_email(db, email)
    if existing:
        logger.warning(f"Database Write: registration aborted. Duplicate email detected: {email}")
        raise ValidationException("Email is already registered")
        
    db_user = User(email=email, display_name=display_name)
    user_repo = UserRepository(db)
    db_user = await user_repo.create(db_user)
    logger.info(f"Database Write: adding User model instance for email: {email}")
    logger.info(f"Database Write: User flushed. Allocated UUID: {db_user.id}")
    
    # Initialize user preference defaults
    default_weights = {
        "logical": 20,
        "rational": 20,
        "practical": 20,
        "spiritual": 20,
        "skeptical": 20
    }
    db_pref = UserPreference(
        user_id=db_user.id,
        theme="dark",
        font_size="md",
        default_weights_json=json.dumps(default_weights)
    )
    pref_repo = UserPreferenceRepository(db)
    await pref_repo.create(db_pref)
    logger.info(f"Database Write: adding default preference profile for User UUID: {db_user.id}")
    
    await db.commit()
    logger.info(f"Database Write: transaction committed successfully for user registration: {email}")
    await db.refresh(db_user)
    return db_user

async def get_user_preferences(db: AsyncSession, user_id: str) -> UserPreference:
    """Fetches user preference entries from the database."""
    logger.info(f"Database Query: fetching preferences for User UUID: {user_id}")
    repo = UserPreferenceRepository(db)
    pref = await repo.get_by_user_id(user_id)
    if not pref:
        logger.warning(f"Database Query: preferences record missing for User UUID: {user_id}")
        raise ObjectNotFoundException("Preferences not found for this user")
    logger.info(f"Database Query: successfully loaded preferences for User UUID: {user_id}")
    return pref

async def update_user_preferences(
    db: AsyncSession, 
    user_id: str, 
    theme: Optional[str] = None, 
    font_size: Optional[str] = None, 
    default_weights: Optional[Dict[str, int]] = None
) -> UserPreference:
    """Updates user theme, font_size, and cognitive agent weights presets."""
    logger.info(f"Database Write: initiating preferences update transaction for User UUID: {user_id}")
    pref = await get_user_preferences(db, user_id)
    if theme is not None:
        logger.info(f"Database Write: updating theme to: '{theme}'")
        pref.theme = theme
    if font_size is not None:
        logger.info(f"Database Write: updating font_size to: '{font_size}'")
        pref.font_size = font_size
    if default_weights is not None:
        logger.info(f"Database Write: updating default weights to: {default_weights}")
        pref.default_weights_json = json.dumps(default_weights)
    
    await db.commit()
    logger.info(f"Database Write: preferences transaction committed successfully for User UUID: {user_id}")
    await db.refresh(pref)
    return pref
