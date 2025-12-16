from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ....core.database import get_db
from ....schemas.cause import CauseResponse
from ....services.cause_service import list_causes

router = APIRouter(prefix="/causes", tags=["home"])


@router.get("", response_model=list[CauseResponse])
def get_causes(db: Session = Depends(get_db)):
    """Get all causes for home page display."""
    return list_causes(db)

