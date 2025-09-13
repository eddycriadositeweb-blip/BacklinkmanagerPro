"""
Exceptions métier personnalisées.
Toute erreur métier remonte une sous-classe de BacklinkManagerError.
"""


class BacklinkManagerError(Exception):
    """Classe de base pour toutes les erreurs de l'application."""
    pass


class DatabaseError(BacklinkManagerError):
    """Erreur liée à la base de données."""
    pass


class ValidationError(BacklinkManagerError):
    """Erreur de validation des données utilisateur."""
    pass


class ExportError(BacklinkManagerError):
    """Erreur lors d'un export (CSV, JSON)."""
    pass