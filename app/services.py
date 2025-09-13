"""
Services métier (couche use-case).
Toute la « vraie » logique est ici ; l'UI ne fait que binder.
"""
import csv
import json
from datetime import date, datetime
from typing import Dict, List, Optional

from app.config import DATE_DISP_FMT, STATUS_EMOJI
from app.models import Backlink, Site
from app.database import (
    delete_backlink,
    insert_backlink,
    list_backlinks_for_site,
    list_backlinks_for_site_and_category,
    list_categories,
    list_sites,
)
from app.exceptions import ValidationError, ExportError


# ---------- Stats ----------
def build_stats(backlinks: List[Backlink]) -> dict:
    total = len(backlinks)
    indexed = sum(1 for b in backlinks if b.status == "Indexé")
    da_scores = [b.domain_da for b in backlinks if b.domain_da is not None]
    avg_da = round(sum(da_scores) / len(da_scores), 1) if da_scores else None
    index_pct = round((indexed / total * 100), 1) if total else 0.0
    return {"total": total, "indexed": indexed, "avg_da": avg_da, "index_pct": index_pct}


def build_anchor_stats(backlinks: List[Backlink]) -> Dict[str, dict]:
    """Renvoie le compte et le % de chaque type d'ancre."""
    total = len(backlinks)
    if not total:
        return {
            "Optimisée": {"count": 0, "pct": 0.0},
            "Générique": {"count": 0, "pct": 0.0},
            "Marque": {"count": 0, "pct": 0.0},
        }

    counts = {
        "Optimisée": 0,
        "Générique": 0,
        "Marque": 0,
    }
    for b in backlinks:
        counts[b.type_ancre] += 1

    return {
        k: {"count": v, "pct": round(v / total * 100, 1)}
        for k, v in counts.items()
    }


# ---------- Filtres ----------
def filter_backlinks(
    backlinks: List[Backlink],
    search: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> List[Backlink]:
    out = backlinks
    if search:

        def _match(b: Backlink) -> bool:
            return search.lower() in b.domain.lower() or search.lower() in b.url.lower()

        out = [b for b in out if _match(b)]
    if start_date:
        out = [b for b in out if b.created_date >= start_date]
    if end_date:
        out = [b for b in out if b.created_date <= end_date]
    return out


# ---------- Exports ----------
def export_csv(backlinks: List[Backlink], file_path: str) -> None:
    try:
        with open(file_path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(
                [
                    "ID",
                    "Domaine",
                    "URL",
                    "Date",
                    "DA",
                    "Statut",
                    "Catégorie",
                    "Plateforme",
                    "Prix",
                    "Type d'ancre",
                    "Follow",
                    "Ancre",
                ]
            )
            for b in backlinks:
                writer.writerow(
                    [
                        b.id,
                        b.domain_short,
                        b.url,
                        b.created_date.strftime(DATE_DISP_FMT),
                        b.domain_da or "",
                        b.status,
                        b.category,
                        b.platform or "",
                        b.price,
                        b.type_ancre,
                        "oui" if b.follow else "non",
                        b.ancre,
                    ]
                )
    except Exception as e:
        raise ExportError(f"Erreur CSV : {e}") from e


def export_json(backlinks: List[Backlink], file_path: str) -> None:
    try:
        payload = [
            {
                "id": b.id,
                "domain": b.domain_short,
                "url": b.url,
                "date": b.created_date.isoformat(),
                "da": b.domain_da,
                "status": b.status,
                "category": b.category,
                "platform": b.platform,
                "price": b.price,
                "type_ancre": b.type_ancre,
                "follow": b.follow,
                "ancre": b.ancre,
            }
            for b in backlinks
        ]
        with open(file_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
    except Exception as e:
        raise ExportError(f"Erreur JSON : {e}") from e
    
# ---------- Graph acquisition ----------
def build_acquisition_data(backlinks: List[Backlink]) -> dict[str, int]:
    """
    Renvoie un dictionnaire {YYYY-MM: nombre_de_backlinks}.
    """
    from collections import Counter
    counter: Counter[str] = Counter()
    for bl in backlinks:
        key = bl.created_date.strftime("%Y-%m")
        counter[key] += 1
    # on trie par mois croissant
    return dict(sorted(counter.items()))

# ---------- Export Excel ----------
def export_excel(backlinks: List[Backlink], file_path: str) -> None:
    """
    Export sans pandas : openpyxl uniquement.
    """
    try:
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.title = "Backlinks"

        # en-têtes
        headers = [
            "ID", "Domaine", "URL", "Date", "DA", "Statut", "Catégorie",
            "Plateforme", "Prix", "Type d'ancre", "Follow", "Ancre"
        ]
        ws.append(headers)

        # données
        for b in backlinks:
            ws.append([
                b.id,
                b.domain_short,
                b.url,
                b.created_date.strftime(DATE_DISP_FMT),
                b.domain_da or "",
                b.status,
                b.category,
                b.platform or "",
                b.price,
                b.type_ancre,
                "oui" if b.follow else "non",
                b.ancre
            ])

        wb.save(file_path)
    except Exception as e:
        raise ExportError(f"Erreur Excel : {e}") from e
    
    # ---------- IMPORT CSV ----------
def import_csv(file_path: str) -> List[dict]:
    """
    Lit un CSV et renvoie une liste de dictionnaires prêts à être transformés en Backlink.
    Colonnes attendues (ordre libre) :
    ID,domain,url,date,da,status,category,platform,price,type_ancre,follow,ancre
    Les champs manquants sont remplacés par des valeurs par défaut.
    """
    import csv
    from datetime import datetime

    backlinks = []
    with open(file_path, newline='', encoding='utf-8-sig') as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            # conversion date
            date_str = row.get("date") or row.get("created_date") or ""
            try:
                created_date = datetime.strptime(date_str, "%d/%m/%Y").date()
            except Exception:
                created_date = date.today()

            backlinks.append({
                "domain": row.get("domain", "").strip(),
                "url": row.get("url", "").strip(),
                "created_date": created_date,
                "domain_da": int(row["da"]) if row.get("da") else None,
                "status": row.get("status", "À vérifier"),
                "category": row.get("category", "Autre"),
                "platform": row.get("platform") or None,
                "price": float(row["price"]) if row.get("price") else 0.0,
                "type_ancre": row.get("type_ancre", "Générique"),
                "follow": (row.get("follow", "oui").lower() == "oui"),
                "ancre": row.get("ancre", ""),
                "ping_urls": row.get("ping_urls", ""),
                "note": row.get("note", ""),
            })
    return backlinks


# ---------- IMPORT EXCEL ----------
def import_excel(file_path: str) -> List[dict]:
    """
    Lit un fichier .xlsx (sans pandas) via openpyxl.
    Même mapping de colonnes que pour le CSV.
    """
    from openpyxl import load_workbook
    from datetime import datetime

    wb = load_workbook(file_path, read_only=True)
    ws = wb.active

    headers = [str(c.value).lower() for c in next(ws.iter_rows(min_row=1, max_row=1))]
    rows = ws.iter_rows(min_row=2, values_only=True)

    backlinks = []
    for raw in rows:
        if not raw or raw[0] is None:
            continue
        row = dict(zip(headers, raw))

        # date
        date_val = row.get("date") or row.get("created_date")
        if isinstance(date_val, datetime):
            created_date = date_val.date()
        else:
            try:
                created_date = datetime.strptime(str(date_val), "%d/%m/%Y").date()
            except Exception:
                created_date = date.today()

        backlinks.append({
            "domain": str(row.get("domain", "")).strip(),
            "url": str(row.get("url", "")).strip(),
            "created_date": created_date,
            "domain_da": int(row["da"]) if row.get("da") else None,
            "status": row.get("status", "À vérifier"),
            "category": row.get("category", "Autre"),
            "platform": row.get("platform") or None,
            "price": float(row["price"]) if row.get("price") else 0.0,
            "type_ancre": row.get("type_ancre", "Générique"),
            "follow": (str(row.get("follow", "oui")).lower() == "oui"),
            "ancre": row.get("ancre", ""),
            "ping_urls": row.get("ping_urls", ""),
            "note": row.get("note", ""),
        })
    wb.close()
    return backlinks

# ---------- IMPORT JSON ----------
def import_json(file_path: str) -> List[dict]:
    """
    Lit un fichier JSON contenant une liste d'objets backlink.
    Champs attendus : même nommage que pour CSV/Excel.
    """
    import json
    from datetime import datetime

    with open(file_path, encoding="utf-8") as fh:
        src = json.load(fh)  # liste de dict

    if not isinstance(src, list):
        raise ValueError("Le JSON racine doit être une liste.")

    backlinks = []
    for row in src:
        # date
        date_val = row.get("date") or row.get("created_date")
        if isinstance(date_val, str):
            try:
                created_date = datetime.strptime(date_val, "%d/%m/%Y").date()
            except Exception:
                created_date = date.today()
        elif isinstance(date_val, int):  # timestamp Unix
            created_date = datetime.fromtimestamp(date_val).date()
        else:
            created_date = date.today()

        backlinks.append({
            "domain": str(row.get("domain", "")).strip(),
            "url": str(row.get("url", "")).strip(),
            "created_date": created_date,
            "domain_da": int(row["da"]) if row.get("da") else None,
            "status": row.get("status", "À vérifier"),
            "category": row.get("category", "Autre"),
            "platform": row.get("platform") or None,
            "price": float(row["price"]) if row.get("price") else 0.0,
            "type_ancre": row.get("type_ancre", "Générique"),
            "follow": (str(row.get("follow", "oui")).lower() == "oui"),
            "ancre": row.get("ancre", ""),
            "ping_urls": row.get("ping_urls", ""),
            "note": row.get("note", ""),
        })
    return backlinks