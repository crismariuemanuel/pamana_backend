from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, ConfigDict


class CauseBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    short_description: str = Field(
        ...,
        min_length=1,
        max_length=255,
        alias="shortDescription",
        serialization_alias="shortDescription",
    )
    long_description: str = Field(
        ...,
        min_length=1,
        alias="longDescription",
        serialization_alias="longDescription",
    )
    image_url: str = Field(
        ...,
        alias="imageUrl",
        serialization_alias="imageUrl",
    )
    target: float = Field(..., gt=0)


class CauseCreate(CauseBase):
    """Payload used to create a cause. 
    Server-side sets: raised=0, status="pending_review", is_public=False, owner_user_id=current_user.id
    User cannot set status, phase, is_public, or moderation fields.
    """
    model_config = ConfigDict(populate_by_name=True)


class CauseResponse(CauseBase):
    """Response schema for cause data."""
    id: int
    raised: float
    status: str
    phase: str | None
    is_public: bool
    owner_user_id: int
    owner_email: str | None = None  # Owner's email
    owner_full_name: str | None = None  # Owner's full name
    review_notes: str | None = None
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class CauseAdminUpdate(BaseModel):
    """Schema for admin to update cause status, phase, and review notes."""
    status: str | None = None
    phase: str | None = None
    review_notes: str | None = None
    model_config = ConfigDict(populate_by_name=True)


class CauseTimelineEventResponse(BaseModel):
    event_type: str
    message: str
    created_at: datetime
    created_by_user_id: int | None
    metadata_json: dict[str, Any] | None = None
    model_config = ConfigDict(from_attributes=True)


class CauseTimelineEventCreate(BaseModel):
    """Schema for admin to create a timeline event."""
    event_type: str = Field(..., min_length=1, description="Event type (e.g., 'UPDATE', 'FUNDS_ALLOCATED', 'FUNDS_DISTRIBUTED')")
    message: str = Field(..., min_length=1, description="Descriptive message about the event")
    metadata_json: dict[str, Any] | None = Field(None, description="Optional metadata (e.g., {'amount': 1000, 'partner': 'NGO Name'})")
    model_config = ConfigDict(populate_by_name=True)


class CauseStatusChangeRequest(BaseModel):
    """Request body for changing cause status."""
    new_status: str
    message: str | None = None
    model_config = ConfigDict(populate_by_name=True)


class CauseRejectRequest(BaseModel):
    """Request body for rejecting a cause. review_notes is required."""
    review_notes: str = Field(..., min_length=1, description="Reason for rejection")
    model_config = ConfigDict(populate_by_name=True)


class CauseUserUpdate(BaseModel):
    """Schema for user to update their own cause (only editable fields).
    User cannot set status, phase, is_public, or moderation fields.
    """
    title: str | None = Field(None, min_length=1, max_length=255)
    short_description: str | None = Field(None, min_length=1, max_length=255, alias="shortDescription")
    long_description: str | None = Field(None, min_length=1, alias="longDescription")
    image_url: str | None = Field(None, alias="imageUrl")
    target: float | None = Field(None, gt=0)
    model_config = ConfigDict(populate_by_name=True)

