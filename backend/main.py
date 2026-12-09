
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Literal
from pathlib import Path
import sqlite3

app = FastAPI(title="Attendance Tracker API")

# Allow your frontend to communicate with FastAPI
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

# Database location
DB_PATH = Path(__file__).resolve().parent / "attendance.db"


# DATABASE FUNCTIONS

def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_tables():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject_id INTEGER NOT NULL,
            attendance_date TEXT NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY (subject_id)
                REFERENCES subjects(id) ON DELETE CASCADE
        )
    """)

    connection.commit()
    connection.close()


create_tables()


# PYDANTIC MODELS

class SubjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class SubjectUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class AttendanceCreate(BaseModel):
    attendance_date: str
    status: Literal["present", "absent"]


class AttendanceUpdate(BaseModel):
    status: Literal["present", "absent"]


# HOME

@app.get("/")
def home():
    return {"message": "Attendance Tracker backend is running!"}


# 1. GET ALL SUBJECTS WITH ATTENDANCE SUMMARY

@app.get("/subjects")
def get_subjects():
    connection = get_connection()

    rows = connection.execute("""
        SELECT
            s.id,
            s.name,
            COUNT(a.id) AS total_classes,
            COALESCE(
                SUM(CASE WHEN a.status = 'present'
                    THEN 1 ELSE 0 END), 0
            ) AS attended_classes
        FROM subjects s
        LEFT JOIN attendance a ON s.id = a.subject_id
        GROUP BY s.id, s.name
        ORDER BY s.id
    """).fetchall()

    connection.close()

    result = []

    for row in rows:
        total = row["total_classes"]
        attended = row["attended_classes"]

        percentage = (
            round((attended / total) * 100, 2)
            if total > 0 else 0
        )

        result.append({
            "id": row["id"],
            "name": row["name"],
            "total_classes": total,
            "attended_classes": attended,
            "percentage": percentage
        })

    return result


# 2. ADD SUBJECT

@app.post("/subjects")
def create_subject(subject: SubjectCreate):
    name = subject.name.strip()

    if not name:
        raise HTTPException(400, "Subject name cannot be empty")

    connection = get_connection()

    try:
        cursor = connection.execute(
            "INSERT INTO subjects (name) VALUES (?)",
            (name,)
        )
        connection.commit()

        return {
            "message": "Subject added successfully!",
            "id": cursor.lastrowid,
            "name": name
        }

    except sqlite3.IntegrityError:
        raise HTTPException(409, "Subject already exists")

    finally:
        connection.close()


# 3. EDIT SUBJECT

@app.put("/subjects/{subject_id}")
def update_subject(subject_id: int, subject: SubjectUpdate):
    name = subject.name.strip()

    if not name:
        raise HTTPException(400, "Subject name cannot be empty")

    connection = get_connection()

    try:
        cursor = connection.execute(
            "UPDATE subjects SET name = ? WHERE id = ?",
            (name, subject_id)
        )

        if cursor.rowcount == 0:
            raise HTTPException(404, "Subject not found")

        connection.commit()
        return {"message": "Subject updated successfully!"}

    except sqlite3.IntegrityError:
        raise HTTPException(409, "Subject name already exists")

    finally:
        connection.close()


# 4. DELETE SUBJECT

@app.delete("/subjects/{subject_id}")
def delete_subject(subject_id: int):
    connection = get_connection()

    cursor = connection.execute(
        "DELETE FROM subjects WHERE id = ?",
        (subject_id,)
    )

    if cursor.rowcount == 0:
        connection.close()
        raise HTTPException(404, "Subject not found")

    connection.commit()
    connection.close()

    return {"message": "Subject deleted successfully!"}


# 5. MARK ATTENDANCE

@app.post("/subjects/{subject_id}/attendance")
def mark_attendance(subject_id: int, attendance: AttendanceCreate):
    connection = get_connection()

    subject = connection.execute(
        "SELECT id FROM subjects WHERE id = ?",
        (subject_id,)
    ).fetchone()

    if subject is None:
        connection.close()
        raise HTTPException(404, "Subject not found")

    cursor = connection.execute("""
        INSERT INTO attendance
        (subject_id, attendance_date, status)
        VALUES (?, ?, ?)
    """, (
        subject_id,
        attendance.attendance_date,
        attendance.status
    ))

    connection.commit()
    attendance_id = cursor.lastrowid
    connection.close()

    return {
        "message": "Attendance marked successfully!",
        "id": attendance_id
    }


# 6. GET ATTENDANCE FOR A SUBJECT

@app.get("/subjects/{subject_id}/attendance")
def get_attendance(subject_id: int):
    connection = get_connection()

    rows = connection.execute("""
        SELECT id, subject_id, attendance_date, status
        FROM attendance
        WHERE subject_id = ?
        ORDER BY attendance_date DESC
    """, (subject_id,)).fetchall()

    connection.close()

    return [dict(row) for row in rows]


# 7. EDIT ATTENDANCE

@app.put("/attendance/{attendance_id}")
def update_attendance(
    attendance_id: int,
    attendance: AttendanceUpdate
):
    connection = get_connection()

    cursor = connection.execute("""
        UPDATE attendance
        SET status = ?
        WHERE id = ?
    """, (attendance.status, attendance_id))

    if cursor.rowcount == 0:
        connection.close()
        raise HTTPException(404, "Attendance record not found")

    connection.commit()
    connection.close()

    return {"message": "Attendance updated successfully!"}


# 8. DELETE ATTENDANCE RECORD

@app.delete("/attendance/{attendance_id}")
def delete_attendance(attendance_id: int):
    connection = get_connection()

    cursor = connection.execute(
        "DELETE FROM attendance WHERE id = ?",
        (attendance_id,)
    )

    if cursor.rowcount == 0:
        connection.close()
        raise HTTPException(404, "Attendance record not found")

    connection.commit()
    connection.close()

    return {"message": "Attendance record deleted successfully!"}
