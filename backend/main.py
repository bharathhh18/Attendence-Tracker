from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import engine, Base, get_db
from database_models import Subject


# DATABASE TABLE CREATION
Base.metadata.create_all(bind=engine)


# FASTAPI APP
app = FastAPI(title="Attendance Tracker API")


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "http://127.0.0.1:5501",
        "http://localhost:5501",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# REQUEST MODEL
class SubjectData(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    estimated: int = Field(ge=1)
    conducted: int = Field(ge=0)
    attended: int = Field(ge=0)


# HELPER FUNCTIONS
def validate_counts(subject):
    if subject.conducted > subject.estimated:
        raise HTTPException(
            status_code=400,
            detail="Conducted classes cannot exceed estimated classes"
        )

    if subject.attended > subject.conducted:
        raise HTTPException(
            status_code=400,
            detail="Attended classes cannot exceed conducted classes"
        )


def current_time():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def format_subject(subject):
    return {
        "id": subject.id,
        "name": subject.name,
        "estimated": subject.estimated,
        "conducted": subject.conducted,
        "attended": subject.attended,
        "createdAt": subject.created_at,
        "updatedAt": subject.updated_at,
    }


# HOME
@app.get("/")
def home():
    return {"message": "Attendance Tracker backend is running!"}


# 1. GET ALL SUBJECTS
@app.get("/subjects")
def get_subjects(db: Session = Depends(get_db)):

    subjects = (
        db.query(Subject)
        .order_by(Subject.id)
        .all()
    )

    return [format_subject(subject) for subject in subjects]


# 2. ADD SUBJECT
@app.post("/subjects")
def create_subject(
    subject: SubjectData,
    db: Session = Depends(get_db)
):
    name = subject.name.strip()

    if not name:
        raise HTTPException(
            status_code=400,
            detail="Subject name cannot be empty"
        )

    validate_counts(subject)

    now = current_time()

    new_subject = Subject(
        name=name,
        estimated=subject.estimated,
        conducted=subject.conducted,
        attended=subject.attended,
        created_at=now,
        updated_at=now
    )

    try:
        db.add(new_subject)
        db.commit()
        db.refresh(new_subject)

        return {
            "message": "Subject added successfully!",
            "subject": format_subject(new_subject)
        }

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Subject already exists"
        )


# 3. EDIT SUBJECT
@app.put("/subjects/{subject_id}")
def update_subject(
    subject_id: int,
    subject: SubjectData,
    db: Session = Depends(get_db)
):
    name = subject.name.strip()

    if not name:
        raise HTTPException(
            status_code=400,
            detail="Subject name cannot be empty"
        )

    validate_counts(subject)

    existing = db.query(Subject).filter(
        Subject.id == subject_id
    ).first()

    if existing is None:
        raise HTTPException(
            status_code=404,
            detail="Subject not found"
        )

    existing.name = name
    existing.estimated = subject.estimated
    existing.conducted = subject.conducted
    existing.attended = subject.attended
    existing.updated_at = current_time()

    try:
        db.commit()
        db.refresh(existing)

        return {
            "message": "Subject updated successfully!",
            "subject": format_subject(existing)
        }

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Subject name already exists"
        )


# 4. DELETE SUBJECT
@app.delete("/subjects/{subject_id}")
def delete_subject(
    subject_id: int,
    db: Session = Depends(get_db)
):
    subject = db.query(Subject).filter(
        Subject.id == subject_id
    ).first()

    if subject is None:
        raise HTTPException(
            status_code=404,
            detail="Subject not found"
        )

    db.delete(subject)
    db.commit()

    return {
        "message": "Subject deleted successfully!"
    }