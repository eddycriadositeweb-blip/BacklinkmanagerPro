"""
Widget « onglets + treeview » réutilisable.
Usage :
    notebook = NotebookTabs(parent)
    notebook.populate("Général", list_of_backlinks)
"""

from __future__ import annotations

import tkinter as tk
from ttkwidgets import CheckboxTreeview
import ttkbootstrap as ttkb


class NotebookTabs(ttkb.Notebook):
    def __init__(self, master, controller, **kwargs):
        super().__init__(master, **kwargs)
        self.controller = controller
        self._trees: dict[str, CheckboxTreeview] = {}

    # ------------------------------------------------------------------
    # Création / suppression d’onglets
    # ------------------------------------------------------------------
    def add_tab(self, name: str) -> None:
        if name in self._trees:          # déjà créé → on sort
            return
        frame = ttkb.Frame(self)
        self.add(frame, text=name)
        tree = self._build_tree(frame)
        self._trees[name] = tree

    def clear_all(self) -> None:
        for tree in self._trees.values():
            tree.delete(*tree.get_children())

    # ------------------------------------------------------------------
    # Remplissage
    # ------------------------------------------------------------------
    def populate(self, tab_name: str, backlinks: list) -> None:
        if tab_name not in self._trees:
            self.add_tab(tab_name)
        tree = self._trees[tab_name]
        tree.delete(*tree.get_children())
        if not backlinks:
            tree.insert("", "end", values=("", "Aucun backlink trouvé", "", "", "", ""))
            return
        STATUS_EMOJI = {"Indexé": "🟢", "Non indexé": "🔴", "À vérifier": "🟡"}
        for b in backlinks:
            emoji = STATUS_EMOJI.get(b.status, "❓")
            tree.insert(
                "",
                "end",
                values=(
                    b.id,
                    b.domain_short,
                    b.url_display,
                    b.created_date.strftime("%d/%m/%Y"),
                    b.domain_da or "—",
                    f"{emoji} {b.status}",
                ),
            )

    # ------------------------------------------------------------------
    # Accès sélection
    # ------------------------------------------------------------------
    def selected_ids(self, tab_name: str) -> list[int]:
        """Renvoie les IDs (col 0) des lignes cochées."""
        if tab_name not in self._trees:
            return []
        tree = self._trees[tab_name]
        return [int(tree.item(i, "values")[0]) for i in tree.get_checked()]

    # ------------------------------------------------------------------
    # Construction interne
    # ------------------------------------------------------------------
    def _build_tree(self, parent_frame) -> CheckboxTreeview:
        """Crée un Treeview pour un onglet donné"""
        # Frame pour le tree + scrollbar
        tree_frame = ttkb.Frame(parent_frame)
        tree_frame.pack(fill='both', expand=True)

        tree = CheckboxTreeview(
            tree_frame,
            columns=("id", "domain", "url", "date", "da", "status"),
            show="headings",
            height=20,
            bootstyle='primary',
        )
        vsb = ttkb.Scrollbar(tree_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)

        # Configuration des colonnes
        headers = (
            ("id", "ID", 50),
            ("domain", "Domaine", 200),
            ("url", "URL", 300),
            ("date", "Date", 80),
            ("da", "DA", 70),
            ("status", "Statut", 120),
        )
        for col, txt, w in headers:
            tree.heading(col, text=txt)
            anchor = tk.CENTER if col != "url" else tk.W
            tree.column(col, width=w, anchor=anchor)

        tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        # --- binding double-clic ---
        tree.bind("<Double-1>", self.on_double_click)

        return tree

    # ------------------------------------------------------------------
    # Double-clic → transmet au contrôleur
    # ------------------------------------------------------------------
    def on_double_click(self, event: tk.Event) -> None:
        """Transmet l’événement au contrôleur."""
        tree = event.widget
        item = tree.identify_row(event.y)
        if not item:
            return
        values = tree.item(item, "values")
        if not values or len(values) < 2:
            return
        try:
            bl_id = int(values[0])
        except ValueError:
            return
        # On stocke l’ID dans le contrôleur
        self.controller._last_clicked_id = bl_id
        self.controller._on_double_click()