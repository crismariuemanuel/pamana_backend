from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Float, Boolean, Text
from sqlalchemy.orm import relationship

from ..core.database import Base


class Cause(Base):
    __tablename__ = "causes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    short_description = Column(String, nullable=False)
    long_description = Column(String, nullable=False)
    image_url = Column(String, nullable=False)
    raised = Column(Float, default=0)
    target = Column(Float, nullable=False)
    
    # Ownership and status
    owner_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    status = Column(String, default="pending_review", nullable=False)
    phase = Column(String, nullable=True)
    is_public = Column(Boolean, default=False, nullable=False)
    
    # Moderation fields
    review_notes = Column(Text, nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    rejected_at = Column(DateTime(timezone=True), nullable=True)
    approved_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    owner = relationship("User", foreign_keys=[owner_user_id], backref="owned_causes")
    approved_by = relationship("User", foreign_keys=[approved_by_user_id], backref="approved_causes")

