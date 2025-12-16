from sqlalchemy.orm import Session

from ..models.cause import Cause
from ..schemas.cause import CauseCreate


def create_cause(db: Session, payload: CauseCreate) -> Cause:
    """Insert a new cause, defaulting raised to 0."""
    db_cause = Cause(
        title=payload.title,
        short_description=payload.short_description,
        long_description=payload.long_description,
        image_url=str(payload.image_url),
        raised=0,
        target=payload.target,
    )
    db.add(db_cause)
    db.commit()
    db.refresh(db_cause)
    return db_cause


def list_causes(db: Session) -> list[Cause]:
    return db.query(Cause).order_by(Cause.id.asc()).all()


def get_cause_by_id(db: Session, cause_id: int) -> Cause | None:
    return db.query(Cause).filter(Cause.id == cause_id).first()

