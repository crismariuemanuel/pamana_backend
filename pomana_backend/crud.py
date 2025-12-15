from sqlalchemy.orm import Session

from . import models, schemas


def create_cause(db: Session, payload: schemas.CauseCreate) -> models.Cause:
    """Insert a new cause, defaulting raised to 0."""
    db_cause = models.Cause(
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


def list_causes(db: Session) -> list[models.Cause]:
    return db.query(models.Cause).order_by(models.Cause.id.asc()).all()


def get_cause_by_id(db: Session, cause_id: int) -> models.Cause | None:
    return db.query(models.Cause).filter(models.Cause.id == cause_id).first()

