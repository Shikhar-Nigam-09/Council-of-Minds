import json
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.user import User
from app.schemas.preference import PreferenceResponse, UpdatePreferenceRequest
from app.services import user_service

router = APIRouter()

@router.get("", response_model=PreferenceResponse)
async def get_preferences(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Retrieves the default weight settings, theme, and font preferences of the user."""
    pref = await user_service.get_user_preferences(db, current_user.id)
    return PreferenceResponse(
        default_weights=json.loads(pref.default_weights_json),
        theme=pref.theme,
        font_size=pref.font_size
    )

@router.put("", response_model=PreferenceResponse)
async def update_preferences(
    request: UpdatePreferenceRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Modifies default agent weightings, UI theme, or font sizes for the authorized user."""
    pref = await user_service.update_user_preferences(
        db,
        user_id=current_user.id,
        theme=request.theme,
        font_size=request.font_size,
        default_weights=request.default_weights
    )
    return PreferenceResponse(
        default_weights=json.loads(pref.default_weights_json),
        theme=pref.theme,
        font_size=pref.font_size
    )
