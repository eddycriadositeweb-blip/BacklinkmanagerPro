"""
Fenêtre Tk principale (Toplevel).
Centralise :
- icône, titre, taille min/max
- menu « Fichier | Aide »
- binding global Escape / Ctrl-q
- protocole WM_DELETE_WINDOW
"""
import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *

from app.config import APP_NAME, WIN_SIZE, WIN_MINSIZE
from ui.themes import apply_global_styles


class RootWindow(ttkb.Window):
    def __init__(self):
        super().__init__(
            title=APP_NAME,
            themename="superhero",
            size=WIN_SIZE,
            minsize=WIN_MINSIZE,
            resizable=(True, True),
        )
        self._set_icon()
        self._build_menu()
        self._bind_globals()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # ------------------------------------------------------------------
    # Icone
    # ------------------------------------------------------------------
    def _set_icon(self):
        try:
            # Si vous avez un icon.ico dans assets/
            from pathlib import Path
            icon_path = Path(__file__).resolve().parent.parent / "assets" / "icon.ico"
            if icon_path.exists():
                self.iconbitmap(str(icon_path))
        except Exception:
            pass  # ignorer silencieusement

    # ------------------------------------------------------------------
    # Menu
    # ------------------------------------------------------------------
    def _build_menu(self):
        menubar = tk.Menu(self)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Quitter", command=self.on_close, accelerator="Ctrl+Q")
        menubar.add_cascade(label="Fichier", menu=file_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="À propos", command=self._show_about)
        menubar.add_cascade(label="Aide", menu=help_menu)

        self.config(menu=menubar)

    # ------------------------------------------------------------------
    # Bindings globaux
    # ------------------------------------------------------------------
    def _bind_globals(self):
        self.bind_all("<Control-q>", lambda e: self.on_close())
        self.bind_all("<Escape>", lambda e: self.on_close())

    # ------------------------------------------------------------------
    # Fermeture
    # ------------------------------------------------------------------
    def on_close(self):
        if messagebox.askokcancel("Quitter ?", "Fermer l’application ?"):
            self.quit()
            self.destroy()

    # ------------------------------------------------------------------
    # À propos
    # ------------------------------------------------------------------
    def _show_about(self):
        messagebox.showinfo(
            "À propos",
            f"{APP_NAME}\nVersion {APP_NAME.split()[-1]}\nDéveloppé en 2025",
            parent=self,
        )