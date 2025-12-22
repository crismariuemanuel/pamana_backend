from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from ....api.deps import get_current_admin
from ....core.database import get_db
from ....models.user import User
from ....models.cause import Cause
from ....models.cause_timeline import CauseTimelineEvent
from ....schemas.cause import CauseResponse, CauseAdminUpdate, CauseRejectRequest, CauseTimelineEventCreate, CauseTimelineEventResponse
from ....services.cause_service import (
    add_timeline_event,
    approve_cause,
    get_cause_by_id,
    list_all_causes,
    reject_cause,
    update_cause_admin,
)

router = APIRouter(prefix="/admin", tags=["admin"])


def enrich_cause_with_owner(cause: Cause) -> dict:
    """Enrich cause with owner information for response."""
    cause_dict = {
        "id": cause.id,
        "title": cause.title,
        "shortDescription": cause.short_description,
        "longDescription": cause.long_description,
        "imageUrl": cause.image_url,
        "raised": cause.raised,
        "target": cause.target,
        "status": cause.status,
        "phase": cause.phase,
        "is_public": cause.is_public,
        "owner_user_id": cause.owner_user_id,
        "owner_email": cause.owner.email if cause.owner else None,
        "owner_full_name": cause.owner.full_name if cause.owner else None,
        "review_notes": cause.review_notes,
    }
    return cause_dict


@router.get("/causes", response_model=list[CauseResponse])
def get_all_causes(
    status: str | None = Query(None, description="Filter by status (e.g., 'pending_review')"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    """Get all causes. Optionally filter by status. Admin only."""
    # Eager load owner relationship
    query = db.query(Cause).options(joinedload(Cause.owner))
    if status:
        query = query.filter(Cause.status == status)
    causes = query.order_by(Cause.id.asc()).all()
    
    return [CauseResponse.model_validate(enrich_cause_with_owner(cause)) for cause in causes]


@router.post("/causes/{cause_id}/approve", response_model=CauseResponse)
def approve_cause_endpoint(
    cause_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    """Approve a cause. Sets status='in_progress', is_public=True, and records approval info. Admin only."""
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found")
    
    try:
        approved_cause = approve_cause(db, cause_id, current_user.id)
        # Reload with owner relationship
        approved_cause = db.query(Cause).options(joinedload(Cause.owner)).filter(Cause.id == cause_id).first()
        return CauseResponse.model_validate(enrich_cause_with_owner(approved_cause))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/causes/{cause_id}/reject", response_model=CauseResponse)
def reject_cause_endpoint(
    cause_id: int,
    request: CauseRejectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    """Reject a cause. Sets status='rejected', is_public=False, and records rejection info. Admin only.
    review_notes is required."""
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found")
    
    try:
        rejected_cause = reject_cause(db, cause_id, current_user.id, request.review_notes)
        # Reload with owner relationship
        rejected_cause = db.query(Cause).options(joinedload(Cause.owner)).filter(Cause.id == cause_id).first()
        return CauseResponse.model_validate(enrich_cause_with_owner(rejected_cause))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.patch("/causes/{cause_id}", response_model=CauseResponse)
def update_cause_admin_endpoint(
    cause_id: int,
    request: CauseAdminUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    """Update cause status, phase, or review_notes. Admin only."""
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found")
    
    try:
        updated_cause = update_cause_admin(
            db=db,
            cause_id=cause_id,
            admin_id=current_user.id,
            status=request.status,
            phase=request.phase,
            review_notes=request.review_notes,
        )
        # Reload with owner relationship
        updated_cause = db.query(Cause).options(joinedload(Cause.owner)).filter(Cause.id == cause_id).first()
        return CauseResponse.model_validate(enrich_cause_with_owner(updated_cause))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/causes/{cause_id}/timeline", response_model=CauseTimelineEventResponse, status_code=status.HTTP_201_CREATED)
def add_timeline_event_endpoint(
    cause_id: int,
    payload: CauseTimelineEventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    """Add a timeline event to a cause (e.g., update, progress report, funds distribution). Admin only."""
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found")
    
    try:
        return add_timeline_event(
            db=db,
            cause_id=cause_id,
            event_type=payload.event_type,
            message=payload.message,
            admin_id=current_user.id,
            metadata_json=payload.metadata_json,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/causes/{cause_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_cause_admin_endpoint(
    cause_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    """Delete a cause by ID. Admin only.
    First deletes all associated timeline events, then deletes the cause."""
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found")
    
    # Delete all timeline events associated with this cause first
    # This is necessary because cause_id has a NOT NULL constraint
    db.query(CauseTimelineEvent).filter(CauseTimelineEvent.cause_id == cause_id).delete()
    
    # Now delete the cause
    db.delete(cause)
    db.commit()
    return None

