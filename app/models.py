"""
Dataclasses immutables décrivant les entités.
Aucune dépendance UI ou SQL ici.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass(frozen=True)
class Site:
    id: int
    name: str


@dataclass(frozen=True)
class Category:
    id: int
    label: str


@dataclass(frozen=True)
class Platform:
    id: int
    name: str


@dataclass(frozen=True)
class Backlink:
    id: int
    site_id: int
    domain: str
    url: str
    created_date: date
    domain_da: Optional[int]
    status: str
    category: str
    follow: bool = True
    ancre: str = ""
    type_ancre: str = "Générique"
    ping_urls: str = ""
    note: str = ""
    platform: Optional[str] = None
    price: float = 0.0

    @property
    def domain_short(self) -> str:
        """netloc uniquement, sans schéma."""
        return self.domain.split("://")[-1].split("/")[0]

    @property
    def url_display(self) -> str:
        """URL tronquée à 50 car. pour l'affichage."""
        return self.url if len(self.url) <= 50 else f"{self.url[:50]}…"