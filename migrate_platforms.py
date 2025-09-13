"""
Migration SQLite : table platforms
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("backlinkmanager.db")

def migrate():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS platforms(
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            );
            """
        )
        # valeurs par défaut
        defaults = ["Rocketlink", "Boosterlink", "SeedingUp", "Linksgarden", "Autre"]
        for name in defaults:
            conn.execute("INSERT OR IGNORE INTO platforms(name) VALUES(?)", (name,))
        conn.commit()
    print("✅ Table platforms prête")

if __name__ == "__main__":
    migrate()