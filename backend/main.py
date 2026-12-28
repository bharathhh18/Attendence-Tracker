from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from datetime import datetime, timezone

from database import engine, Base, get_db
from database_models import User, Subject
from schemas import RegisterData, LoginData, SubjectData

from auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user
)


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
        "https://trackyourattendancehere.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# HELPER FUNCTIONS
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
        "updatedAt": subject.updated_at
    }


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


# HOME
@app.get("/")
def home():
    return {
        "message": "Attendance Tracker backend is running!"
    }


# 1. REGISTER
@app.post("/register")
def register(
    data: RegisterData,
    db: Session = Depends(get_db)
):

    name = data.name.strip()

    if not name:
        raise HTTPException(
            status_code=400,
            detail="Name cannot be empty"
        )

    #Checking if user exist if yes raise HTTPException
    existing_user = db.query(User).filter(
        User.email == str(data.email).lower()
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    new_user = User(
        name=name,
        email=str(data.email).lower(),
        hashed_password=hash_password(data.password)
    )

    db.add(new_user)

    try:
        db.commit()
        db.refresh(new_user)

        return {
            "message": "Registration successful!"
        }

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )


# 2. LOGIN
@app.post("/login")
def login(
    data: LoginData,
    db: Session = Depends(get_db)
):

    user = db.query(User).filter(
        User.email == str(data.email).lower()
    ).first()

    #Checks if the user exists...even user doesn't exists || password,email incorrect both gives same error message 
    #In next i will make it correct

    if not user or not verify_password(
        data.password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    access_token = create_access_token(user.id)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }
    }


# ==================================
# PROTECTED SUBJECT ROUTES
# ==================================


# 3. GET ALL SUBJECTS
@app.get("/subjects")
def get_subjects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    subjects = (
        db.query(Subject)
        .filter(Subject.user_id == current_user.id)
        .order_by(Subject.id)
        .all()
    )

    return [
        format_subject(subject)
        for subject in subjects
    ]


# 4. ADD SUBJECT
@app.post("/subjects")
def create_subject(
    subject: SubjectData,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    name = subject.name.strip()

    if not name:
        raise HTTPException(
            status_code=400,
            detail="Subject name cannot be empty"
        )
    #Checks whether conducted is greater than estimated and attended is greater than conducted 
    validate_counts(subject)

    now = current_time()

    new_subject = Subject(
        name=name,
        estimated=subject.estimated,
        conducted=subject.conducted,
        attended=subject.attended,
        created_at=now,
        updated_at=now,
        user_id=current_user.id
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


# 5. EDIT SUBJECT
@app.put("/subjects/{subject_id}")
def update_subject(
    subject_id: int,
    subject: SubjectData,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    name = subject.name.strip()

    if not name:
        raise HTTPException(
            status_code=400,
            detail="Subject name cannot be empty"
        )

    validate_counts(subject)

    existing = db.query(Subject).filter(
        Subject.id == subject_id,
        Subject.user_id == current_user.id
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


# 6. DELETE SUBJECT
@app.delete("/subjects/{subject_id}")
def delete_subject(
    subject_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    subject = db.query(Subject).filter(
        Subject.id == subject_id,
        Subject.user_id == current_user.id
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
#Checking backend health 
@app.get("/health")
def health_check():
    return {"status": "healthy"}