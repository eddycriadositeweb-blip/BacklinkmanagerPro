"""
Dialog CRUD catégories.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, simpledialog
import ttkbootstrap as ttkb
from typing import List

from app.models import Category
from app.database import list_categories, insert_category, delete_category, update_category


class CategoriesDialog(tk.Toplevel):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.title("Gérer les catégories")
        self.geometry("350x300")
        self.resizable(False, False)
        self.grab_set()
        self._build_ui()
        self._refresh_list()
        self.center()

    # ---------- UI ----------
    def _build_ui(self) -> None:
        top = ttkb.Frame(self, padding=10)
        top.pack(fill=tk.BOTH, expand=True)

        frame_list = ttkb.Labelframe(top, text="Catégories existantes", padding=10)
        frame_list.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        self.listbox = tk.Listbox(frame_list, height=8, activestyle="none")
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll = ttkb.Scrollbar(frame_list, orient=tk.VERTICAL, command=self.listbox.yview)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox.config(yscrollcommand=scroll.set)

        btn_frame = ttkb.Frame(top)
        btn_frame.pack(fill=tk.X)

        ttkb.Button(btn_frame, text="+ Ajouter", bootstyle="success", command=self._add).pack(
            side=tk.LEFT, padx=2
        )
        ttkb.Button(btn_frame, text="✏ Renommer", bootstyle="warning", command=self._edit).pack(
            side=tk.LEFT, padx=2
        )
        ttkb.Button(btn_frame, text="🗑 Supprimer", bootstyle="danger", command=self._delete).pack(
            side=tk.LEFT, padx=2
        )
        ttkb.Button(btn_frame, text="Fermer", bootstyle="secondary", command=self.destroy).pack(
            side=tk.RIGHT, padx=2
        )

    # ---------- DATA ----------
    def _refresh_list(self) -> None:
        self.categories: List[Category] = list_categories()
        self.listbox.delete(0, tk.END)
        for c in self.categories:
            self.listbox.insert(tk.END, c.label)

    # ---------- CRUD ----------
    def _add(self) -> None:
        label = simpledialog.askstring("Nouvelle catégorie", "Nom :", parent=self)
        if not label or not label.strip():
            return
        try:
            insert_category(label.strip())
            self._refresh_list()
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self)

    def _edit(self) -> None:
        sel = self.listbox.curselection()
        if not sel:
            return
        category = self.categories[sel[0]]
        new = simpledialog.askstring(
            "Renommer",
            "Nouveau nom :",
            initialvalue=category.label,
            parent=self
        )
        if not new or not new.strip() or new.strip() == category.label:
            return
        try:
            update_category(category.id, new.strip())
            self._refresh_list()
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self)

    def _delete(self) -> None:
        sel = self.listbox.curselection()
        if not sel:
            return
        category = self.categories[sel[0]]
        yes = messagebox.askyesno(
            "Confirmation",
            f"Supprimer la catégorie « {category.label} » ?",
            parent=self
        )
        if not yes:
            return
        try:
            delete_category(category.id)
            self._refresh_list()
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self)

    # ---------- position ----------
    def center(self) -> None:
        self.update_idletasks()
        x = (self.winfo_screenwidth() - self.winfo_width()) // 2
        y = (self.winfo_screenheight() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")