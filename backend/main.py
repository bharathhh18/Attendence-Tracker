
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pathlib import Path
from datetime import datetime, timezone
import sqlite3

app = FastAPI(title="Attendance Tracker API")


# CORS: allow our local frontend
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


# DATABASE
DB_PATH = Path(__file__).resolve().parent / "attendance.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_tables():
    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            estimated INTEGER NOT NULL DEFAULT 1,
            conducted INTEGER NOT NULL DEFAULT 0,
            attended INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL DEFAULT ''
        )
    """)

    # Migrate an older subjects table without deleting its data.
    existing_columns = {
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(subjects)"
        ).fetchall()
    }

    migrations = {
        "estimated": "INTEGER NOT NULL DEFAULT 1",
        "conducted": "INTEGER NOT NULL DEFAULT 0",
        "attended": "INTEGER NOT NULL DEFAULT 0",
        "created_at": "TEXT NOT NULL DEFAULT ''",
        "updated_at": "TEXT NOT NULL DEFAULT ''",
    }

    for column, definition in migrations.items():
        if column not in existing_columns:
            connection.execute(
                f"ALTER TABLE subjects ADD COLUMN {column} {definition}"
            )

    connection.execute("""
        UPDATE subjects
        SET created_at = CURRENT_TIMESTAMP
        WHERE created_at = ''
    """)

    connection.execute("""
        UPDATE subjects
        SET updated_at = created_at
        WHERE updated_at = ''
    """)

    connection.commit()
    connection.close()


create_tables()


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


def format_subject(row):
    return {
        "id": row["id"],
        "name": row["name"],
        "estimated": row["estimated"],
        "conducted": row["conducted"],
        "attended": row["attended"],
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
    }


# HOME
@app.get("/")
def home():
    return {"message": "Attendance Tracker backend is running!"}


# 1. GET ALL SUBJECTS
@app.get("/subjects")
def get_subjects():
    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT *
            FROM subjects
            ORDER BY id
        """).fetchall()

        return [format_subject(row) for row in rows]

    finally:
        connection.close()


# 2. ADD SUBJECT
@app.post("/subjects")
def create_subject(subject: SubjectData):
    name = subject.name.strip()

    if not name:
        raise HTTPException(400, "Subject name cannot be empty")

    validate_counts(subject)

    connection = get_connection()
    now = current_time()

    try:
        cursor = connection.execute("""
            INSERT INTO subjects
            (name, estimated, conducted, attended, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            name,
            subject.estimated,
            subject.conducted,
            subject.attended,
            now,
            now
        ))

        connection.commit()

        row = connection.execute(
            "SELECT * FROM subjects WHERE id = ?",
            (cursor.lastrowid,)
        ).fetchone()

        return {
            "message": "Subject added successfully!",
            "subject": format_subject(row)
        }

    except sqlite3.IntegrityError:
        raise HTTPException(409, "Subject already exists")

    finally:
        connection.close()


# 3. EDIT SUBJECT
@app.put("/subjects/{subject_id}")
def update_subject(subject_id: int, subject: SubjectData):
    name = subject.name.strip()

    if not name:
        raise HTTPException(400, "Subject name cannot be empty")

    validate_counts(subject)

    connection = get_connection()

    try:
        existing = connection.execute(
            "SELECT id FROM subjects WHERE id = ?",
            (subject_id,)
        ).fetchone()

        if existing is None:
            raise HTTPException(404, "Subject not found")

        connection.execute("""
            UPDATE subjects
            SET name = ?,
                estimated = ?,
                conducted = ?,
                attended = ?,
                updated_at = ?
            WHERE id = ?
        """, (
            name,
            subject.estimated,
            subject.conducted,
            subject.attended,
            current_time(),
            subject_id
        ))

        connection.commit()

        row = connection.execute(
            "SELECT * FROM subjects WHERE id = ?",
            (subject_id,)
        ).fetchone()

        return {
            "message": "Subject updated successfully!",
            "subject": format_subject(row)
        }

    except sqlite3.IntegrityError:
        raise HTTPException(409, "Subject name already exists")

    finally:
        connection.close()


# 4. DELETE SUBJECT
@app.delete("/subjects/{subject_id}")
def delete_subject(subject_id: int):
    connection = get_connection()

    try:
        cursor = connection.execute(
            "DELETE FROM subjects WHERE id = ?",
            (subject_id,)
        )

        if cursor.rowcount == 0:
            raise HTTPException(404, "Subject not found")

        connection.commit()

        return {"message": "Subject deleted successfully!"}

    finally:
        connection.close()
