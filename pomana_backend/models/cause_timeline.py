from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from ..core.database import Base


class CauseTimelineEvent(Base):
    __tablename__ = "cause_timeline_events"

    id = Column(Integer, primary_key=True, index=True)
    cause_id = Column(Integer, ForeignKey("causes.id"), nullable=False, index=True)
    event_type = Column(String, nullable=False)  # "CREATED", "SUBMITTED", "APPROVED", "STATUS_CHANGED", "UPDATE", etc.
    message = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    metadata_json = Column(JSON, nullable=True)  # Optional metadata: {"from_status": "...", "to_status": "..."}
    
    # Relationships
    cause = relationship("Cause", backref="timeline_events")
    created_by = relationship("User", backref="timeline_events_created")

