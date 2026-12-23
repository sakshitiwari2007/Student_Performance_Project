
import sqlite3
import os
import json
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "students.db")


# Create database and table
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            student_details TEXT,
            prediction TEXT NOT NULL,
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()


# Save student prediction
def save_prediction(student_name, details, prediction):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO predictions
        (student_name, student_details, prediction, created_at)
        VALUES (?, ?, ?, ?)
    """, (
        student_name,
        json.dumps(details),
        prediction,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()


# Get all prediction history
def get_history():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM predictions
        ORDER BY id DESC
    """)

    records = cursor.fetchall()
    conn.close()

    history = []

    for record in records:
        details = json.loads(record["student_details"] or "{}")

        history.append({
            "name": record["student_name"],
            "studytime": details.get("studytime", 0),
            "absences": details.get("absences", 0),
            "grade": str(details.get("G1", "-")) + " / " + str(details.get("G2", "-")),
            "prediction": record["prediction"],
            "created_at": record["created_at"],
            "risk": 1 if "At Risk" in record["prediction"] and "Not At Risk" not in record["prediction"] else 0
        })

    return history


# Get dashboard statistics
def get_dashboard_stats():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            COUNT(*),
            SUM(CASE
                WHEN prediction LIKE '%At Risk%'
                AND prediction NOT LIKE '%Not At Risk%'
                THEN 1 ELSE 0
            END),
            SUM(CASE
                WHEN prediction LIKE '%Not At Risk%'
                THEN 1 ELSE 0
            END)
        FROM predictions
    """)

    result = cursor.fetchone()
    conn.close()

    return {
        "total": result[0] or 0,
        "at_risk": result[1] or 0,
        "good": result[2] or 0
    }
