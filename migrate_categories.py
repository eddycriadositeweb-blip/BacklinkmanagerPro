"""
Migration SQLite : table categories + valeurs par défaut
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("backlinkmanager.db")

def migrate():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS categories(
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                label TEXT UNIQUE NOT NULL
            );
            """
        )
        defaults = ["Blog", "Forum", "E-commerce", "News", "Autre"]
        for label in defaults:
            conn.execute("INSERT OR IGNORE INTO categories(label) VALUES(?)", (label,))
        conn.commit()
    print("✅ Table categories prête")

if __name__ == "__main__":
    migrate()