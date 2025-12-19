from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Annotated

from ....api.deps import get_current_active_user, get_current_admin
from ....core.database import get_db
from ....models.user import User
from ....schemas.cause import CauseCreate, CauseResponse, CauseTimelineEventResponse
from ....services.cause_service import create_cause, get_cause_by_id, get_cause_timeline, list_user_causes
from fastapi import status

router = APIRouter(prefix="/causes", tags=["causes"])


@router.post("", response_model=CauseResponse, status_code=201)
def add_cause(
    payload: CauseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Create a new cause. Requires authentication. 
    Automatically sets: owner_user_id=current_user.id, status="pending_review", is_public=False, raised=0
    """
    if payload.target <= 0:
        raise HTTPException(status_code=400, detail="Target must be greater than 0")
    return create_cause(db, payload, current_user.id)


@router.get("/{cause_id}/timeline", response_model=list[CauseTimelineEventResponse])
def get_cause_timeline_endpoint(
    cause_id: int,
    db: Session = Depends(get_db),
    current_user: Annotated[User | None, Depends(get_current_active_user)] = None
):
    """Get timeline events for a specific cause.
    - Public: only if cause is public (is_public=True)
    - Owner: can access timeline even if cause is not public
    - Admin: can access timeline for any cause
    """
    # Verify that the cause exists
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found")
    
    # Check access permissions
    is_owner = current_user and cause.owner_user_id == current_user.id
    is_admin = current_user and current_user.role == "admin"
    
    if not cause.is_public and not is_owner and not is_admin:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found")
    
    return get_cause_timeline(db, cause_id)


@router.get("/{cause_id}", response_model=CauseResponse)
def get_cause(
    cause_id: int,
    db: Session = Depends(get_db),
    current_user: Annotated[User | None, Depends(get_current_active_user)] = None
):
    """Get a specific cause by ID.
    - Public: only if is_public=True
    - Owner: can access their own causes (even if not public)
    - Admin: can access any cause
    """
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise HTTPException(status_code=404, detail="Cause not found")
    
    # Check access permissions
    is_owner = current_user and cause.owner_user_id == current_user.id
    is_admin = current_user and current_user.role == "admin"
    
    if not cause.is_public and not is_owner and not is_admin:
        raise HTTPException(status_code=404, detail="Cause not found")
    
    return cause


@router.delete("/{cause_id}", status_code=204)
def delete_cause(
    cause_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Delete a cause by ID. Requires authentication."""
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise HTTPException(status_code=404, detail="Cause not found")
    db.delete(cause)
    db.commit()
    return None

