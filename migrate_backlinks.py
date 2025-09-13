"""
Migration SQLite : ajoute les colonnes manquantes à la table backlinks
- platform (TEXT)
- price (REAL)
- type_ancre (TEXT)
"""

import sqlite3
import os


DB_PATH = os.path.join(os.path.dirname(__file__), "backlinkmanager.db")  # adapte si besoin


def column_exists(conn: sqlite3.Connection, table: str, column: str) -> bool:
    """Vérifie si une colonne existe déjà dans une table."""
    cur = conn.execute(f"PRAGMA table_info({table})")
    cols = [row[1] for row in cur.fetchall()]  # row[1] = nom de la colonne
    return column in cols


def migrate():
    conn = sqlite3.connect(DB_PATH)
    try:
        # Vérifier et ajouter platform
        if not column_exists(conn, "backlinks", "platform"):
            print("➕ Ajout de la colonne platform...")
            conn.execute("ALTER TABLE backlinks ADD COLUMN platform TEXT")

        # Vérifier et ajouter price
        if not column_exists(conn, "backlinks", "price"):
            print("➕ Ajout de la colonne price...")
            conn.execute("ALTER TABLE backlinks ADD COLUMN price REAL DEFAULT 0.0")

        # Vérifier et ajouter type_ancre
        if not column_exists(conn, "backlinks", "type_ancre"):
            print("➕ Ajout de la colonne type_ancre...")
            conn.execute("ALTER TABLE backlinks ADD COLUMN type_ancre TEXT DEFAULT 'Générique'")

        conn.commit()
        print("✅ Migration terminée avec succès.")
    finally:
        conn.close()


if __name__ == "__main__":
    migrate()
