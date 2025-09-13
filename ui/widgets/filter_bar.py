"""
Widget réutilisable : barre de filtres (search + dates + reset).
Usage :
    bar = FilterBar(parent,
                    on_change=ctrl.apply_filters,
                    date_start_var=self.start_var,
                    date_end_var=self.end_var)
    bar.pack(side=TOP, fill=X, padx=10, pady=5)
"""

import tkinter as tk
from ttkbootstrap.widgets import DateEntry
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *


class FilterBar(ttkb.Frame):
    def __init__(
        self,
        master,
        on_change=None,
        date_start_var=None,
        date_end_var=None,
        **kwargs,
    ):
        super().__init__(master, **kwargs)

        self.on_change = on_change or (lambda: None)

        # --- Search ---
        ttkb.Label(self, text="🔍 Recherche :", font=("Inter", 9, "bold")).pack(
            side=tk.LEFT, padx=(0, 5)
        )
        self.search_var = tk.StringVar()
        search_entry = ttkb.Entry(self, textvariable=self.search_var, width=25)
        search_entry.pack(side=tk.LEFT, padx=5)
        search_entry.bind("<KeyRelease>", lambda e: self.on_change())

        # --- Date DEBUT ---
        ttkb.Label(self, text="📅 Du :", font=("Inter", 9, "bold")).pack(
            side=tk.LEFT, padx=(20, 5)
        )
        self.start_var = date_start_var or tk.StringVar()
        self.date_start = DateEntry(
            self,
            bootstyle='primary',
            width=12,
            dateformat="%d/%m/%Y",
        )
        self.date_start.pack(side=tk.LEFT, padx=5)
        # Lien manuel var ↔ widget
        self.start_var.set(self.date_start.entry.get())
        self.date_start.entry.config(textvariable=self.start_var)
        self.start_var.trace_add("write", lambda *a: self.on_change())

        # --- Date FIN ---
        ttkb.Label(self, text="Au :", font=("Inter", 9, "bold")).pack(
            side=tk.LEFT, padx=5
        )
        self.end_var = date_end_var or tk.StringVar()
        self.date_end = DateEntry(
            self,
            bootstyle='primary',
            width=12,
            dateformat="%d/%m/%Y",
        )
        self.date_end.pack(side=tk.LEFT, padx=5)
        self.end_var.set(self.date_end.entry.get())
        self.date_end.entry.config(textvariable=self.end_var)
        self.end_var.trace_add("write", lambda *a: self.on_change())

        # --- Boutons ---
        ttkb.Button(self, text="🔄 Réinitialiser", bootstyle='secondary', command=self.reset).pack(
            side=tk.LEFT, padx=10
        )

        # --- Label d’erreur (optionnel) ---
        self.error_var = tk.StringVar()
        ttkb.Label(self, textvariable=self.error_var, foreground="red", font=("Inter", 9)).pack(
            side=tk.LEFT, padx=10
        )

    # ------------------------------------------------------------------
    # API publique
    # ------------------------------------------------------------------
    def reset(self) -> None:
        self.search_var.set("")
        self.start_var.set("")
        self.end_var.set("")
        self.date_start.entry.delete(0, tk.END)
        self.date_end.entry.delete(0, tk.END)
        self.clear_error()
        self.on_change()

    def set_error(self, msg: str) -> None:
        self.error_var.set(msg)

    def clear_error(self) -> None:
        self.error_var.set("")