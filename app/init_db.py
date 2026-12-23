"""
init_db.py — builds a tiny SQLite database for the vulnerable lab app.

Run this once before starting app.py:
    python init_db.py
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "lab.db")


def init_db():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            is_admin INTEGER NOT NULL DEFAULT 0
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            author TEXT NOT NULL,
            body TEXT NOT NULL
        )
        """
    )

    # Seed data. These are intentionally weak/fake credentials for a local
    # teaching lab only — never reuse patterns like this in a real app.
    cur.executemany(
        "INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)",
        [
            ("alice", "alice_password123", 0),
            ("bob", "bob_password123", 0),
            ("admin", "S3cretAdminPass!", 1),
        ],
    )

    cur.executemany(
        "INSERT INTO comments (author, body) VALUES (?, ?)",
        [
            ("alice", "Welcome to the guestbook!"),
            ("bob", "This lab is a great way to learn about injection bugs."),
        ],
    )

    conn.commit()
    conn.close()
    print(f"Initialized database at {DB_PATH}")


if __name__ == "__main__":
    init_db()
