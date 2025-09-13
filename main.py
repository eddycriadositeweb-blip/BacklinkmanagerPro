#!/usr/bin/env python3
"""
BacklinkManager Pro 2025
Point d'entrée unique.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Ajoute le dossier racine au PYTHONPATH (résout les erreurs d'import)
ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR))

# Imports internes
from ui.controllers.main_controller import MainController


def main() -> None:
    """Lance l'application."""
    MainController().run()


if __name__ == "__main__":
    main()