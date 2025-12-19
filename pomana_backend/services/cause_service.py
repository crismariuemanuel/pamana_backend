from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from ..models.cause import Cause
from ..models.cause_timeline import CauseTimelineEvent
from ..schemas.cause import CauseCreate, CauseUserUpdate


def create_cause(db: Session, payload: CauseCreate, user_id: int) -> Cause:
    """Insert a new cause with automatic defaults:
    - raised = 0
    - status = "pending_review"
    - is_public = False
    - owner_user_id = user_id
    """
    db_cause = Cause(
        title=payload.title,
        short_description=payload.short_description,
        long_description=payload.long_description,
        image_url=str(payload.image_url),
        raised=0,
        target=payload.target,
        owner_user_id=user_id,
        status="pending_review",
        is_public=False,
        phase=None,
    )
    db.add(db_cause)
    db.commit()
    db.refresh(db_cause)
    
    # Log CREATED event
    log_cause_event(
        db=db,
        cause_id=db_cause.id,
        event_type="CREATED",
        message="Cause created",
        user_id=user_id,
    )
    
    # Log SUBMITTED_FOR_REVIEW event
    log_cause_event(
        db=db,
        cause_id=db_cause.id,
        event_type="SUBMITTED",
        message="Cause submitted for review",
        user_id=user_id,
    )
    
    return db_cause


def list_causes(db: Session) -> list[Cause]:
    """List all causes that are publicly visible (is_public = True)."""
    return (
        db.query(Cause)
        .filter(Cause.is_public == True)
        .order_by(Cause.id.asc())
        .all()
    )


def list_all_causes(db: Session, status: str | None = None) -> list[Cause]:
    """List all causes (for admin use). Optionally filter by status."""
    query = db.query(Cause)
    if status:
        query = query.filter(Cause.status == status)
    return query.order_by(Cause.id.asc()).all()


def list_user_causes(db: Session, user_id: int) -> list[Cause]:
    """List all causes owned by a specific user."""
    return (
        db.query(Cause)
        .filter(Cause.owner_user_id == user_id)
        .order_by(Cause.id.asc())
        .all()
    )


def get_cause_by_id(db: Session, cause_id: int) -> Cause | None:
    return db.query(Cause).filter(Cause.id == cause_id).first()


def log_cause_event(
    db: Session,
    cause_id: int,
    event_type: str,
    message: str,
    user_id: int | None = None,
    metadata_json: dict[str, Any] | None = None
) -> CauseTimelineEvent:
    """Create a timeline event for a cause."""
    event = CauseTimelineEvent(
        cause_id=cause_id,
        event_type=event_type,
        message=message,
        created_by_user_id=user_id,
        metadata_json=metadata_json,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def get_cause_timeline(db: Session, cause_id: int) -> list[CauseTimelineEvent]:
    """Get all timeline events for a cause, ordered chronologically."""
    return (
        db.query(CauseTimelineEvent)
        .filter(CauseTimelineEvent.cause_id == cause_id)
        .order_by(CauseTimelineEvent.created_at.asc())
        .all()
    )


def validate_status_transition(old_status: str, new_status: str) -> tuple[bool, str]:
    """
    Validate if a status transition is allowed.
    Returns (is_valid, error_message).
    """
    # Cannot transition from rejected to any other status
    if old_status.lower() == "rejected":
        return False, "Cannot change status from rejected"
    
    # Cannot transition directly from pending_review to completed
    if old_status.lower() == "pending_review" and new_status.lower() == "completed":
        return False, "Cannot transition directly from pending_review to completed"
    
    return True, ""


def approve_cause(db: Session, cause_id: int, admin_id: int) -> Cause:
    """Approve a cause. Sets status to 'in_progress', is_public=True, and records approval info.
    After approval, the cause automatically moves to 'in_progress' status."""
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise ValueError("Cause not found")
    
    # Store old status before updating
    old_status = cause.status
    
    # Validate transition to in_progress (since we're going directly to in_progress)
    is_valid, error_msg = validate_status_transition(old_status, "in_progress")
    if not is_valid:
        raise ValueError(error_msg)
    
    # Update cause - set status to 'in_progress' directly after approval
    cause.status = "in_progress"
    cause.approved_by_user_id = admin_id
    cause.approved_at = datetime.now(timezone.utc)
    cause.is_public = True  # Make cause public when approved
    db.commit()
    db.refresh(cause)
    
    # Log APPROVED event first
    log_cause_event(
        db=db,
        cause_id=cause_id,
        event_type="APPROVED",
        message="Cause approved by admin",
        user_id=admin_id,
        metadata_json={"from_status": old_status, "to_status": "approved"},
    )
    
    # Log STATUS_CHANGED event to show transition to in_progress
    log_cause_event(
        db=db,
        cause_id=cause_id,
        event_type="STATUS_CHANGED",
        message="Status changed from approved to in_progress",
        user_id=admin_id,
        metadata_json={"from_status": "approved", "to_status": "in_progress"},
    )
    
    return cause


def reject_cause(db: Session, cause_id: int, admin_id: int, review_notes: str) -> Cause:
    """Reject a cause. Sets status to 'rejected', is_public=False, and records rejection info."""
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise ValueError("Cause not found")
    
    if not review_notes or not review_notes.strip():
        raise ValueError("review_notes is required when rejecting a cause")
    
    # Validate transition
    is_valid, error_msg = validate_status_transition(cause.status, "rejected")
    if not is_valid:
        raise ValueError(error_msg)
    
    # Update cause
    cause.status = "rejected"
    cause.rejected_at = datetime.now(timezone.utc)
    cause.is_public = False  # Ensure rejected causes are not public
    cause.review_notes = review_notes
    db.commit()
    db.refresh(cause)
    
    # Log event with metadata
    old_status = cause.status
    log_cause_event(
        db=db,
        cause_id=cause_id,
        event_type="REJECTED",
        message=f"Cause rejected by admin: {review_notes}",
        user_id=admin_id,
        metadata_json={"from_status": old_status, "to_status": "rejected", "review_notes": review_notes},
    )
    
    return cause


def change_cause_status(
    db: Session,
    cause_id: int,
    new_status: str,
    admin_id: int,
    custom_message: str | None = None
) -> Cause:
    """Change cause status with validation and logging."""
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise ValueError("Cause not found")
    
    # Validate transition
    is_valid, error_msg = validate_status_transition(cause.status, new_status)
    if not is_valid:
        raise ValueError(error_msg)
    
    # Store old status for message
    old_status = cause.status
    
    # Update cause
    cause.status = new_status
    
    # Set is_public based on new status
    if new_status in ["approved", "in_progress"]:
        cause.is_public = True
    elif new_status in ["rejected", "pending_review"]:
        cause.is_public = False
    
    db.commit()
    db.refresh(cause)
    
    # Create timeline message
    if custom_message:
        message = custom_message
    else:
        message = f"Status changed from {old_status} to {new_status}"
    
    # Log event with metadata
    log_cause_event(
        db=db,
        cause_id=cause_id,
        event_type="STATUS_CHANGED",
        message=message,
        user_id=admin_id,
        metadata_json={"from_status": old_status, "to_status": new_status},
    )
    
    return cause


def update_cause_admin(
    db: Session,
    cause_id: int,
    admin_id: int,
    status: str | None = None,
    phase: str | None = None,
    review_notes: str | None = None
) -> Cause:
    """Update cause fields (status, phase, review_notes) by admin."""
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise ValueError("Cause not found")
    
    old_status = cause.status
    
    # Update status if provided
    if status is not None:
        # Validate transition
        is_valid, error_msg = validate_status_transition(cause.status, status)
        if not is_valid:
            raise ValueError(error_msg)
        cause.status = status
        
        # Set is_public = True for approved or in_progress statuses
        if status in ["approved", "in_progress"]:
            cause.is_public = True
        elif status in ["rejected", "pending_review"]:
            cause.is_public = False
    
    # Update phase if provided
    if phase is not None:
        cause.phase = phase
    
    # Update review_notes if provided
    if review_notes is not None:
        cause.review_notes = review_notes
    
    db.commit()
    db.refresh(cause)
    
    # Log event if status changed
    if status is not None and status != old_status:
        log_cause_event(
            db=db,
            cause_id=cause_id,
            event_type="STATUS_CHANGED",
            message=f"Status changed from {old_status} to {status}",
            user_id=admin_id,
            metadata_json={"from_status": old_status, "to_status": status},
        )
    
    return cause


def add_timeline_event(
    db: Session,
    cause_id: int,
    event_type: str,
    message: str,
    admin_id: int,
    metadata_json: dict[str, Any] | None = None
) -> CauseTimelineEvent:
    """Add a manual timeline event (admin only)."""
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise ValueError("Cause not found")
    
    return log_cause_event(
        db=db,
        cause_id=cause_id,
        event_type=event_type,
        message=message,
        user_id=admin_id,
        metadata_json=metadata_json,
    )


def update_user_cause(
    db: Session,
    cause_id: int,
    user_id: int,
    payload: CauseUserUpdate
) -> Cause:
    """Update a cause by its owner. User can edit all their causes regardless of status.
    User cannot set status, phase, is_public, or moderation fields.
    """
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise ValueError("Cause not found")
    
    # Verify ownership
    if cause.owner_user_id != user_id:
        raise ValueError("You don't have permission to edit this cause")
    
    # Update only allowed fields
    if payload.title is not None:
        cause.title = payload.title
    if payload.short_description is not None:
        cause.short_description = payload.short_description
    if payload.long_description is not None:
        cause.long_description = payload.long_description
    if payload.image_url is not None:
        cause.image_url = str(payload.image_url)
    if payload.target is not None:
        if payload.target <= 0:
            raise ValueError("Target must be greater than 0")
        cause.target = payload.target
    
    db.commit()
    db.refresh(cause)
    
    log_cause_event(
        db=db,
        cause_id=cause_id,
        event_type="UPDATED",
        message="Cause details updated by owner",
        user_id=user_id,
    )
    return cause


def resubmit_user_cause(
    db: Session,
    cause_id: int,
    user_id: int
) -> Cause:
    """Resubmit a cause for review. Sets status to pending_review, is_public=False, clears review_notes."""
    cause = get_cause_by_id(db, cause_id)
    if not cause:
        raise ValueError("Cause not found")
    
    # Verify ownership
    if cause.owner_user_id != user_id:
        raise ValueError("You don't have permission to resubmit this cause")
    
    # Update status and clear review notes
    # User can resubmit any cause they own, regardless of current status
    old_status = cause.status
    cause.status = "pending_review"
    cause.is_public = False
    cause.review_notes = None  # Clear review notes on resubmission
    cause.rejected_at = None  # Clear rejected_at timestamp if it exists
    
    db.commit()
    db.refresh(cause)
    
    # Log RESUBMITTED event (or STATUS_CHANGED if already pending_review)
    event_type = "RESUBMITTED" if old_status != "pending_review" else "STATUS_CHANGED"
    event_message = f"Cause resubmitted for review (previously {old_status})" if old_status != "pending_review" else "Cause resubmitted for review"
    
    log_cause_event(
        db=db,
        cause_id=cause_id,
        event_type=event_type,
        message=event_message,
        user_id=user_id,
        metadata_json={"from_status": old_status, "to_status": "pending_review"},
    )
    
    return cause

