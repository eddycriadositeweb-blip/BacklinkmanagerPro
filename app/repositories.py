"""
Couche d’accès aux données SQLite (repositories).
Toutes les requêtes SQL pures, centralisées dans Repository.
"""

import sqlite3
from datetime import datetime
from typing import List, Optional

from app.models import Site, Category, Backlink, Platform


def row_to_backlink(row) -> Backlink:
    """Convertit une ligne SQLite en objet Backlink."""
    return Backlink(
        id=row["id"],
        site_id=row["site_id"],
        domain=row["domain"],
        url=row["url"],
        created_date=datetime.strptime(row["created_date"], "%Y-%m-%d").date()
        if isinstance(row["created_date"], str)
        else row["created_date"],
        domain_da=row["domain_da"],
        status=row["status"],
        category=row["category"],
        follow=bool(row["follow"]),
        ancre=row["ancre"] or "",
        type_ancre=row["type_ancre"] or "Générique",
        ping_urls=row["ping_urls"] or "",
        note=row["note"] or "",
        platform=row["platform"],
        price=row["price"] if row["price"] is not None else 0.0,
    )


class Repository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    # ------------------------------------------------------------------
    # Sites
    # ------------------------------------------------------------------
    def insert_site(self, site: Site) -> int:
        cur = self.conn.execute("INSERT INTO sites (name) VALUES (?)", (site.name,))
        self.conn.commit()
        return cur.lastrowid

    def list_sites(self) -> List[Site]:
        cur = self.conn.execute("SELECT * FROM sites ORDER BY name")
        return [Site(id=row["id"], name=row["name"]) for row in cur.fetchall()]

    def delete_site(self, site_id: int) -> None:
        """Supprime un site et tous ses backlinks."""
        self.conn.execute("DELETE FROM backlinks WHERE site_id = ?", (site_id,))
        self.conn.execute("DELETE FROM sites WHERE id = ?", (site_id,))
        self.conn.commit()

    # ------------------------------------------------------------------
    # Categories
    # ------------------------------------------------------------------
    def insert_category(self, category: Category) -> int:
        cur = self.conn.execute("INSERT INTO categories (label) VALUES (?)", (category.label,))
        self.conn.commit()
        return cur.lastrowid

    def list_categories(self) -> List[Category]:
        cur = self.conn.execute("SELECT * FROM categories ORDER BY label")
        return [Category(id=row["id"], label=row["label"]) for row in cur.fetchall()]

    # ------------------------------------------------------------------
    # Backlinks
    # ------------------------------------------------------------------
    def insert_backlink(self, backlink: Backlink) -> int:
        cur = self.conn.execute(
            """
            INSERT INTO backlinks
            (site_id, domain, url, created_date, domain_da, status, category,
             follow, ancre, type_ancre, ping_urls, note, platform, price)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                backlink.site_id,
                backlink.domain,
                backlink.url,
                backlink.created_date.isoformat(),
                backlink.domain_da,
                backlink.status,
                backlink.category,
                int(backlink.follow),
                backlink.ancre,
                backlink.type_ancre,
                backlink.ping_urls,
                backlink.note,
                backlink.platform,
                backlink.price,
            ),
        )
        self.conn.commit()
        return cur.lastrowid

    def update_backlink(self, backlink: Backlink) -> None:
        self.conn.execute(
            """
            UPDATE backlinks SET
                site_id = ?,
                domain = ?,
                url = ?,
                created_date = ?,
                domain_da = ?,
                status = ?,
                category = ?,
                follow = ?,
                ancre = ?,
                type_ancre = ?,
                ping_urls = ?,
                note = ?,
                platform = ?,
                price = ?
            WHERE id = ?
            """,
            (
                backlink.site_id,
                backlink.domain,
                backlink.url,
                backlink.created_date.isoformat(),
                backlink.domain_da,
                backlink.status,
                backlink.category,
                int(backlink.follow),
                backlink.ancre,
                backlink.type_ancre,
                backlink.ping_urls,
                backlink.note,
                backlink.platform,
                backlink.price,
                backlink.id,
            ),
        )
        self.conn.commit()

    def get_backlink(self, backlink_id: int) -> Optional[Backlink]:
        cur = self.conn.execute("SELECT * FROM backlinks WHERE id = ?", (backlink_id,))
        row = cur.fetchone()
        return row_to_backlink(row) if row else None

    def list_backlinks(self) -> List[Backlink]:
        cur = self.conn.execute("SELECT * FROM backlinks ORDER BY created_date DESC")
        return [row_to_backlink(r) for r in cur.fetchall()]

    def delete_backlink(self, backlink_id: int) -> None:
        self.conn.execute("DELETE FROM backlinks WHERE id = ?", (backlink_id,))
        self.conn.commit()

    def list_backlinks_for_site(self, site_id: int) -> List[Backlink]:
        cur = self.conn.execute(
            "SELECT * FROM backlinks WHERE site_id=? ORDER BY created_date DESC",
            (site_id,),
        )
        return [row_to_backlink(r) for r in cur.fetchall()]

    def list_backlinks_for_site_and_category(self, site_id: int, category: str) -> List[Backlink]:
        cur = self.conn.execute(
            "SELECT * FROM backlinks WHERE site_id=? AND category=? ORDER BY created_date DESC",
            (site_id, category),
        )
        return [row_to_backlink(r) for r in cur.fetchall()]

    # ------------------------------------------------------------------
    # Platforms
    # ------------------------------------------------------------------
    def insert_platform(self, name: str) -> int:
        cur = self.conn.execute("INSERT INTO platforms(name) VALUES(?)", (name,))
        self.conn.commit()
        return cur.lastrowid

    def list_platforms(self) -> List[Platform]:
        cur = self.conn.execute("SELECT * FROM platforms ORDER BY name")
        return [Platform(id=row["id"], name=row["name"]) for row in cur.fetchall()]

    def delete_platform(self, platform_id: int) -> None:
        self.conn.execute("DELETE FROM platforms WHERE id = ?", (platform_id,))
        self.conn.commit()

    def update_platform(self, platform_id: int, new_name: str) -> None:
        self.conn.execute(
            "UPDATE platforms SET name = ? WHERE id = ?", (new_name, platform_id)
        )
        self.conn.commit()

    # ---------- Categories ----------
    def insert_category(self, label: str) -> int:
        cur = self.conn.execute("INSERT INTO categories(label) VALUES(?)", (label,))
        self.conn.commit()
        return cur.lastrowid

    def list_categories(self) -> List[Category]:
        cur = self.conn.execute("SELECT * FROM categories ORDER BY label")
        return [Category(id=row["id"], label=row["label"]) for row in cur.fetchall()]

    def delete_category(self, category_id: int) -> None:
        self.conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        self.conn.commit()

    def update_category(self, category_id: int, new_label: str) -> None:
        self.conn.execute(
            "UPDATE categories SET label = ? WHERE id = ?", (new_label, category_id)
        )
        self.conn.commit()