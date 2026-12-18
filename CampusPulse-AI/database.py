
import sqlite3
from datetime import datetime

DATABASE = "campuspulse.db"


def get_connection():
    return sqlite3.connect(DATABASE)


def initialize_database():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            result TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS datasets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            uploaded_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


def save_analysis(question, result):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO analysis_history
        (question, result, created_at)
        VALUES (?, ?, ?)
    """, (
        question,
        str(result),
        datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()


def save_dataset(filename):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO datasets (filename, uploaded_at)
        VALUES (?, ?)
    """, (filename, datetime.now().isoformat()))

    conn.commit()
    conn.close()


def get_history():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM analysis_history
        ORDER BY id DESC
    """)

    records = cursor.fetchall()
    conn.close()

    return records


if __name__ == "__main__":
    initialize_database()
    print("CampusPulse database created successfully!")
