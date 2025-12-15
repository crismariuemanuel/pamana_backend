from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from . import crud, models, schemas
from .database import Base, engine, get_db

# Create tables on startup (simple approach; migrations recommended later)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Pomana Backend", version="0.1.0")

# Allow local dev frontends; tighten this in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/causes", response_model=list[schemas.CauseResponse])
def get_causes(db: Session = Depends(get_db)):
    return crud.list_causes(db)


@app.get("/causes/{cause_id}", response_model=schemas.CauseResponse)
def get_cause(cause_id: int, db: Session = Depends(get_db)):
    cause = crud.get_cause_by_id(db, cause_id)
    if not cause:
        raise HTTPException(status_code=404, detail="Cause not found")
    return cause


@app.post("/causes", response_model=schemas.CauseResponse, status_code=201)
def add_cause(payload: schemas.CauseCreate, db: Session = Depends(get_db)):
    if payload.target <= 0:
        raise HTTPException(status_code=400, detail="Target must be greater than 0")
    return crud.create_cause(db, payload)


@app.delete("/causes/{cause_id}", status_code=204)
def delete_cause(cause_id: int, db: Session = Depends(get_db)):
    """Delete a cause by ID. Useful for cleaning up test data."""
    cause = crud.get_cause_by_id(db, cause_id)
    if not cause:
        raise HTTPException(status_code=404, detail="Cause not found")
    db.delete(cause)
    db.commit()
    return None

