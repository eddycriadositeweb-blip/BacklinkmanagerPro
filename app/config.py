"""
Configuration globale de l'application.
Toutes les constantes regroupées ici.
"""
import locale
import pathlib

APP_NAME = "BacklinkManager Pro 2025"
APP_VERSION = "25.1.0"
DB_FILE = pathlib.Path(__file__).resolve().parent.parent / "data.db"
THEME = "superhero"
LOCALE = "fr_FR"
locale.setlocale(locale.LC_ALL, LOCALE)

# Alias pour compatibilité avec la nouvelle architecture
DATABASE_PATH = DB_FILE

# Palettes WCAG-friendly
COLORS = {
    "primary": "#4C8BF5",
    "success": "#10B981",
    "danger": "#EF4444",
    "warning": "#F59E0B",
    "bg": "#1E1E1E",
    "fg": "#FFFFFF",
    "grey700": "#374151",
    "grey600": "#4B5563",
}

# Dimensions fenêtre
WIN_SIZE = (1200, 900)
WIN_MINSIZE = (1200, 900)

# Statuts possibles
STATUS_OK = "Indexé"
STATUS_KO = "Non indexé"
STATUS_CHECK = "À vérifier"
STATUS_EMOJI = {
    STATUS_OK: "🟢",
    STATUS_KO: "🔴",
    STATUS_CHECK: "🟡",
}

# Format dates
DATE_SQL_FMT = "%Y-%m-%d"
DATE_DISP_FMT = "%d/%m/%Y"