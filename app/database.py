"""
Couche bas-niveau SQLite — thread-safe & transaction-safe.
Chaque thread possède sa propre connexion.
Gère l'initialisation du schéma et les adaptateurs date/datetime.
"""
from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Union

from app.config import DB_FILE
from app.exceptions import DatabaseError

# ------------------------------------------------------------------
# Stockage des connexions par thread (évite fuites mémoire)
# ------------------------------------------------------------------
_thread_locals = threading.local()

# ------------------------------------------------------------------
# Adaptateurs / convertisseurs
# ------------------------------------------------------------------
sqlite3.register_adapter(date, lambda d: d.isoformat())
sqlite3.register_adapter(datetime, lambda dt: dt.isoformat(sep=" ", timespec="seconds"))
sqlite3.register_adapter(bool, int)          # True → 1, False → 0
sqlite3.register_converter("BOOLEAN", lambda b: bool(int(b.decode())))
sqlite3.register_converter("DATE", lambda b: date.fromisoformat(b.decode()))
sqlite3.register_converter("DATETIME", lambda b: datetime.fromisoformat(b.decode()))

# ------------------------------------------------------------------
# Schéma
# ------------------------------------------------------------------
SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS sites(
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS categories(
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    label TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS platforms(
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS backlinks(
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    site_id       INTEGER NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
    domain        TEXT    NOT NULL,
    url           TEXT    NOT NULL,
    created_date  DATE    NOT NULL,
    domain_da     INTEGER,
    status        TEXT    NOT NULL CHECK(status IN ('Indexé','Non indexé','À vérifier')),
    category      TEXT    NOT NULL,
    follow        INTEGER NOT NULL DEFAULT 1,          -- 1 = follow, 0 = nofollow
    ancre         TEXT    DEFAULT '',
    type_ancre    TEXT    DEFAULT 'Générique',
    ping_urls     TEXT    DEFAULT '',                  -- séparées par ;
    note          TEXT    DEFAULT '',
    platform      TEXT    DEFAULT '',
    price         REAL    DEFAULT 0.0
);

CREATE INDEX IF NOT EXISTS idx_backlinks_site   ON backlinks(site_id);
CREATE INDEX IF NOT EXISTS idx_backlinks_status ON backlinks(status);
CREATE INDEX IF NOT EXISTS idx_backlinks_date   ON backlinks(created_date);
"""

# ------------------------------------------------------------------
# Connexion thread-safe
# ------------------------------------------------------------------
def _get_conn() -> sqlite3.Connection:
    """Renvoie la connexion liée au thread courant (créée une seule fois)."""
    if not hasattr(_thread_locals, "conn"):
        try:
            DB_FILE.parent.mkdir(exist_ok=True, parents=True)
            conn = sqlite3.connect(
                DB_FILE,
                check_same_thread=True,
                isolation_level=None,
                detect_types=sqlite3.PARSE_DECLTYPES,
            )
            conn.row_factory = sqlite3.Row
            conn.executescript(SCHEMA_SQL)
            _thread_locals.conn = conn
        except sqlite3.Error as e:
            raise DatabaseError(f"Impossible d'ouvrir la DB : {e}") from e
    return _thread_locals.conn

# ------------------------------------------------------------------
# Gestionnaire de transaction (avec possibilité d'imbrication)
# ------------------------------------------------------------------
@contextmanager
def transaction():
    """
    Context-manager :
    - si aucune transaction n'est active : BEGIN / COMMIT / ROLLBACK
    - sinon : création d'un SAVEPOINT (nesting possible)
    """
    conn = _get_conn()
    cursor = conn.cursor()

    # Niveau d'imbrication
    level = getattr(_thread_locals, "tx_level", 0)
    _thread_locals.tx_level = level + 1

    savepoint_name = f"sp_{threading.get_ident()}_{level}"

    try:
        if level == 0:
            cursor.execute("BEGIN")
        else:
            cursor.execute(f"SAVEPOINT {savepoint_name}")

        yield cursor

        if level == 0:
            conn.commit()
        else:
            cursor.execute(f"RELEASE SAVEPOINT {savepoint_name}")

    except Exception:
        if level == 0:
            conn.rollback()
        else:
            cursor.execute(f"ROLLBACK TO SAVEPOINT {savepoint_name}")
        raise

    finally:
        _thread_locals.tx_level = level

# ------------------------------------------------------------------
# Helpers CRUD
# ------------------------------------------------------------------
def fetch_one(query: str, params: Iterable[Any] = ()) -> Optional[sqlite3.Row]:
    with transaction() as cur:
        cur.execute(query, params)
        return cur.fetchone()


def fetch_all(query: str, params: Iterable[Any] = ()) -> List[sqlite3.Row]:
    with transaction() as cur:
        cur.execute(query, params)
        return cur.fetchall()


def execute(query: str, params: Iterable[Any] = ()) -> None:
    with transaction() as cur:
        cur.execute(query, params)


# ------------------------------------------------------------------
# Fermeture propre (appelée à l'arrêt du programme)
# ------------------------------------------------------------------
def close_db() -> None:
    """Ferme la connexion du thread courant."""
    if hasattr(_thread_locals, "conn"):
        _thread_locals.conn.close()
        del _thread_locals.conn

# ------------------------------------------------------------------
# Fonctions de convenance Repository
# ------------------------------------------------------------------
from app.repositories import Repository

def get_connection() -> sqlite3.Connection:
    """Fonction publique pour obtenir la connexion (alias de _get_conn)."""
    return _get_conn()

# Instance Repository thread-safe
def get_repository() -> Repository:
    """Retourne une instance Repository avec la connexion du thread courant."""
    conn = _get_conn()
    return Repository(conn)

# ------------------------------------------------------------------
# Backlinks
# ------------------------------------------------------------------
def delete_backlink(backlink_id: int) -> None:
    repo = get_repository()
    repo.delete_backlink(backlink_id)

def insert_backlink(backlink) -> int:
    repo = get_repository()
    return repo.insert_backlink(backlink)

def update_backlink(backlink) -> None:
    repo = get_repository()
    repo.update_backlink(backlink)

def get_backlink(backlink_id: int):
    repo = get_repository()
    return repo.get_backlink(backlink_id)

def list_backlinks():
    repo = get_repository()
    return repo.list_backlinks()

def list_backlinks_for_site(site_id: int):
    repo = get_repository()
    return repo.list_backlinks_for_site(site_id)

def list_backlinks_for_site_and_category(site_id: int, category: str):
    repo = get_repository()
    return repo.list_backlinks_for_site_and_category(site_id, category)

# ------------------------------------------------------------------
# Sites
# ------------------------------------------------------------------
def insert_site(site) -> int:
    repo = get_repository()
    return repo.insert_site(site)

def list_sites():
    repo = get_repository()
    return repo.list_sites()

def delete_site(site_id: int) -> None:
    repo = get_repository()
    repo.delete_site(site_id)

# ------------------------------------------------------------------
# Categories
# ------------------------------------------------------------------
def insert_category(category) -> int:
    repo = get_repository()
    return repo.insert_category(category)

def list_categories():
    repo = get_repository()
    return repo.list_categories()

# ------------------------------------------------------------------
# Platforms
# ------------------------------------------------------------------
def insert_platform(name: str) -> int:
    repo = get_repository()
    return repo.insert_platform(name)

def list_platforms():
    repo = get_repository()
    return repo.list_platforms()

def delete_platform(platform_id: int) -> None:
    repo = get_repository()
    repo.delete_platform(platform_id)

def update_platform(platform_id: int, new_name: str) -> None:
    repo = get_repository()
    repo.update_platform(platform_id, new_name)

# ---------- Categories ----------
def insert_category(label: str) -> int:
    repo = get_repository()
    return repo.insert_category(label)

def list_categories():
    repo = get_repository()
    return repo.list_categories()

def delete_category(category_id: int) -> None:
    repo = get_repository()
    repo.delete_category(category_id)

def update_category(category_id: int, new_label: str) -> None:
    repo = get_repository()
    repo.update_category(category_id, new_label)