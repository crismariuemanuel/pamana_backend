from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ....api.deps import get_current_active_user
from ....core.database import get_db
from ....models.user import User
from ....schemas.cause import CauseCreate, CauseResponse
from ....services.cause_service import create_cause, get_cause_by_id

router = APIRouter(prefix="/causes", tags=["causes"])


@router.get("/{cause_id}", response_model=CauseResponse)
def get_cause(cause_id: int, db: Session = Depends(get_db)):
    """Get a specific cause by ID."""
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise HTTPException(status_code=404, detail="Cause not found")
    return cause


@router.post("", response_model=CauseResponse, status_code=201)
def add_cause(
    payload: CauseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Create a new cause. Requires authentication."""
    if payload.target <= 0:
        raise HTTPException(status_code=400, detail="Target must be greater than 0")
    return create_cause(db, payload)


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

