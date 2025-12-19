from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ....api.deps import get_current_active_user
from ....core.database import get_db
from ....models.user import User
from ....schemas.user import UserResponse
from ....schemas.cause import CauseResponse, CauseUserUpdate
from ....services.cause_service import get_cause_by_id, list_user_causes, update_user_cause, resubmit_user_cause

router = APIRouter(prefix="/me", tags=["me"])


@router.get("", response_model=UserResponse)
def get_current_user_profile(
    current_user: User = Depends(get_current_active_user)
):
    """Get current user's profile information."""
    return UserResponse.model_validate(current_user)


@router.get("/causes", response_model=list[CauseResponse])
def get_my_causes(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get all causes owned by the current user (including pending/rejected).
    Includes status, phase, is_public, review_notes.
    """
    causes = list_user_causes(db, current_user.id)
    return causes


@router.get("/causes/{cause_id}", response_model=CauseResponse)
def get_my_cause_details(
    cause_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get details for a specific cause owned by the current user.
    Works even if the cause is not public.
    """
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cause not found"
        )
    
    # Verify ownership
    if cause.owner_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to access this cause"
        )
    
    return cause


@router.patch("/causes/{cause_id}", response_model=CauseResponse)
def update_my_cause(
    cause_id: int,
    payload: CauseUserUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update a cause owned by the current user.
    Only allowed for rejected, draft, or pending_review statuses.
    User cannot set status, phase, is_public, or moderation fields.
    """
    try:
        return update_user_cause(db, cause_id, current_user.id, payload)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/causes/{cause_id}/submit", response_model=CauseResponse)
def resubmit_my_cause(
    cause_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Resubmit a cause for review.
    Sets status to pending_review, is_public=False, and clears review_notes.
    Only allowed for rejected or draft statuses.
    """
    try:
        return resubmit_user_cause(db, cause_id, current_user.id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

