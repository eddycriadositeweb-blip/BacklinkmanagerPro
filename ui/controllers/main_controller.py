"""
Contrôleur principal UI ↔ services.
Instancie les widgets, centralise les callbacks.
"""

from __future__ import annotations

import tkinter as tk
from datetime import date, datetime
from tkinter import filedialog, messagebox, simpledialog
from typing import List, Optional, cast

import ttkbootstrap as ttkb
from ttkbootstrap import Combobox, Label

from app.models import Backlink, Site
from app.services import (
    build_stats,
    build_anchor_stats,
    export_csv,
    export_json,
    filter_backlinks,
    build_acquisition_data,  # Import manquant ajouté
)
from app.exceptions import ExportError
from app.database import (
    list_sites,
    insert_site,
    delete_site,
    list_categories,
    list_platforms,
    list_backlinks_for_site,
    list_backlinks_for_site_and_category,
    insert_backlink,
    get_backlink,
)
from ui.root_window import RootWindow
from ui.themes import apply_global_styles
from ui.widgets.add_backlink_dialog import AddBacklinkDialog
from ui.widgets.detail_dialog import DetailDialog
from ui.widgets.filter_bar import FilterBar
from ui.widgets.notebook_tabs import NotebookTabs
from ui.widgets.platforms_dialog import PlatformsDialog
from ui.widgets.categories_dialog import CategoriesDialog
from ui.widgets.acquisition_graph import AcquisitionGraph
from app.services import export_excel
from app.services import import_csv, import_excel
from app.services import import_json



class MainController:
    def __init__(self) -> None:
        self.root = RootWindow()
        apply_global_styles()

        # --- état ---
        self.current_site_id: Optional[int] = None
        self.sites: List[Site] = []
        self.categories: List[str] = []
        self.platforms: List[str] = []
        self._last_clicked_id: Optional[int] = None

        # --- widgets ---
        self.site_combo: Optional[Combobox] = None
        self.site_var: Optional[tk.StringVar] = None  # Déclaration manquante
        self.stats_label: Optional[Label] = None
        self.filter_bar: Optional[FilterBar] = None
        self.notebook: Optional[NotebookTabs] = None

        # labels ancre (ligne 1)
        self.lbl_opt: Optional[Label] = None
        self.lbl_gen: Optional[Label] = None
        self.lbl_mar: Optional[Label] = None

        # label Total/Indexés (ligne 2)
        self.tot_idx_label: Optional[Label] = None

        self._build_ui()
        self._refresh_site_list()
        self._load_categories()
        self._load_platforms()

        # ➜ affiche les onglets dès le premier site
        if self.sites:
            self._on_site_selected()   # sélectionne le 1ᵉʳ site ET remplit les onglets

    # ------------------------------------------------------------------
    # Construction UI
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        self._build_header()
        self._build_body()
        self._build_footer()

    def _build_header(self) -> None:
        hdr = ttkb.Frame(self.root, padding=10)
        hdr.pack(side=tk.TOP, fill=tk.X)

        # titre
        ttkb.Label(
            hdr,
            text="🎯 BacklinkManager Pro",
            font=("Inter", 16, "bold"),
            foreground="#4C8BF5",
        ).pack(side=tk.LEFT)

        # sélecteur site
        self.site_var = tk.StringVar()
        self.site_combo = Combobox(
            hdr,
            textvariable=self.site_var,
            state="readonly",
            width=25,
            font=("Inter", 10),
        )
        self.site_combo.pack(side=tk.LEFT, padx=10)
        self.site_combo.bind("<<ComboboxSelected>>", self._on_site_selected)

        # boutons +/-
        ttkb.Button(hdr, text="+", bootstyle="success", command=self._add_site, width=3).pack(
            side=tk.LEFT, padx=2
        )
        ttkb.Button(hdr, text="🗑", bootstyle="danger", command=self._delete_site, width=3).pack(
            side=tk.LEFT, padx=2
        )

        # ---------- ligne 1 : ancre ----------
        anc_frame = ttkb.Frame(hdr)
        anc_frame.pack(side=tk.RIGHT, padx=20)

        ttkb.Label(anc_frame, text="Ancres :", font=("Inter", 9, "bold")).pack(side=tk.LEFT, padx=(0, 6))

        self.lbl_opt = ttkb.Label(anc_frame, text="Optimisée 0 %", font=("Inter", 9))
        self.lbl_gen = ttkb.Label(anc_frame, text="Générique 0 %", font=("Inter", 9))
        self.lbl_mar = ttkb.Label(anc_frame, text="Marque 0 %", font=("Inter", 9))

        self.lbl_opt.pack(side=tk.LEFT, padx=3)
        ttkb.Label(anc_frame, text="|", foreground="grey").pack(side=tk.LEFT, padx=2)
        self.lbl_gen.pack(side=tk.LEFT, padx=3)
        ttkb.Label(anc_frame, text="|", foreground="grey").pack(side=tk.LEFT, padx=2)
        self.lbl_mar.pack(side=tk.LEFT, padx=3)

    def _build_body(self) -> None:
        # ligne 2 : Total / Indexés
        self.tot_idx_label = ttkb.Label(
            self.root,
            text="",
            font=("Inter", 10)
        )
        self.tot_idx_label.pack(side=tk.TOP, fill=tk.X, padx=10, pady=(5, 0))

        # barre de filtres
        self.filter_bar = FilterBar(self.root, on_change=self.apply_filters)
        self.filter_bar.pack(side=tk.TOP, fill=tk.X, padx=10, pady=(0, 5))

        # notebook
        self.notebook = NotebookTabs(self.root, controller=self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

    def _build_footer(self) -> None:
        ftr = ttkb.Frame(self.root, padding=10)
        ftr.pack(side=tk.BOTTOM, fill=tk.X)

        # ---------- ligne 1 : ajout + graph + admin ----------
        line1 = ttkb.Frame(ftr)
        line1.pack(side=tk.TOP, fill=tk.X, pady=(0, 5))

        ttkb.Button(line1, text="+ Ajouter backlink", bootstyle="success", command=self._add_backlink).pack(
            side=tk.LEFT, padx=5
        )
        ttkb.Button(line1, text="📈 Rythme acquisition", bootstyle="info", command=self._show_acquisition_graph).pack(
            side=tk.LEFT, padx=5
        )
        ttkb.Button(line1, text="⚙ Plateformes", bootstyle="info", command=self._open_platforms).pack(
            side=tk.LEFT, padx=5
        )
        ttkb.Button(line1, text="⚙ Catégories", bootstyle="warning", command=self._open_categories).pack(
            side=tk.LEFT, padx=5
        )

        # ---------- ligne 2 : imports / exports ----------
        line2 = ttkb.Frame(ftr)
        line2.pack(side=tk.TOP, fill=tk.X)

        ttkb.Button(line2, text="📥 Importer CSV", bootstyle="warning", command=self._import_csv).pack(
            side=tk.LEFT, padx=5
        )
        ttkb.Button(line2, text="📥 Importer Excel", bootstyle="warning", command=self._import_excel).pack(
            side=tk.LEFT, padx=5
        )
        ttkb.Button(line2, text="📥 Importer JSON", bootstyle="warning", command=self._import_json).pack(
            side=tk.LEFT, padx=5
        )
        ttkb.Button(line2, text="📥 Export CSV", bootstyle="secondary", command=self._export_csv).pack(
            side=tk.LEFT, padx=5
        )
        ttkb.Button(line2, text="📤 Export JSON", bootstyle="secondary", command=self._export_json).pack(
            side=tk.LEFT, padx=5
        )
        ttkb.Button(line2, text="📊 Export Excel", bootstyle="success", command=self._export_excel).pack(
            side=tk.LEFT, padx=5
        )

    # ------------------------------------------------------------------
    # Sites
    # ------------------------------------------------------------------
    def _load_categories(self) -> None:
        categories_objects = list_categories()
        self.categories = [c.label for c in categories_objects]

    def _load_platforms(self) -> None:
        self.platforms = [p.name for p in list_platforms()]

    def _refresh_site_list(self) -> None:
        self.sites = list_sites()
        cast(Combobox, self.site_combo)["values"] = [s.name for s in self.sites]
        if self.sites and self.current_site_id is None:
            cast(Combobox, self.site_combo).current(0)
            self._on_site_selected()

    def _on_site_selected(self, _event: Optional[tk.Event] = None) -> None:
        name = self.site_var.get()
        site = next((s for s in self.sites if s.name == name), None)
        if not site:
            self.current_site_id = None
            cast(NotebookTabs, self.notebook).clear_all()
            self._update_stats([])
            return
        self.current_site_id = site.id
        self._load_data()

    def _add_site(self) -> None:
        name = simpledialog.askstring("Nouveau site", "Nom du site :", parent=self.root)
        if not name or not name.strip():
            return
        try:
            insert_site(Site(id=0, name=name.strip()))
            self._refresh_site_list()
            cast(Combobox, self.site_combo).set(name.strip())
            self._on_site_selected()
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self.root)

    def _delete_site(self) -> None:
        if self.current_site_id is None:
            return
        ans = messagebox.askyesno(
            "Confirmation", "Supprimer le site et TOUS ses backlinks ?", parent=self.root
        )
        if not ans:
            return
        delete_site(self.current_site_id)
        self.current_site_id = None
        self._refresh_site_list()

    # ------------------------------------------------------------------
    # Plateformes
    # ------------------------------------------------------------------
    def _open_platforms(self) -> None:
        PlatformsDialog(self.root)
        # on re-récupère la liste à jour
        self.platforms = [p.name for p in list_platforms()]

    # ------------------------------------------------------------------
    # Categorie
    # ------------------------------------------------------------------
    def _open_categories(self) -> None:
        CategoriesDialog(self.root)
        self.categories = [c.label for c in list_categories()]

    # ------------------------------------------------------------------
    # Graphique de rythme d'acquisition
    # ------------------------------------------------------------------
    def _show_acquisition_graph(self) -> None:
        if not self.current_site_id:
            messagebox.showwarning("Aucun site sélectionné", "Veuillez sélectionner un site.", parent=self.root)
            return
        backlinks = list_backlinks_for_site(self.current_site_id)
        data = build_acquisition_data(backlinks)
        AcquisitionGraph(self.root, data)

    # ------------------------------------------------------------------
    # Data
    # ------------------------------------------------------------------
    def _load_data(self) -> None:
        if not self.current_site_id:
            return
        general = list_backlinks_for_site(self.current_site_id)
        for cat in self.categories:
            cat_links = list_backlinks_for_site_and_category(self.current_site_id, cat)
            cast(NotebookTabs, self.notebook).populate(cat, cat_links)
        cast(NotebookTabs, self.notebook).populate("Général", general)
        self._update_stats(general)
        self.categories = [c.label for c in list_categories()]

    # ------------------------------------------------------------------
    # Filtres
    # ------------------------------------------------------------------
    def apply_filters(self, _event: Optional[tk.Event] = None) -> None:
        if not self.current_site_id:
            return
        start_date, end_date = self._parse_date_range()
        # Correction: ne pas retourner si les dates sont None, continuer avec les filtres
        
        search = cast(FilterBar, self.filter_bar).search_var.get().strip() or None
        general = list_backlinks_for_site(self.current_site_id)
        filtered_general = filter_backlinks(general, search, start_date, end_date)
        cast(NotebookTabs, self.notebook).populate("Général", filtered_general)
        for cat in self.categories:
            cat_links = list_backlinks_for_site_and_category(self.current_site_id, cat)
            filtered_cat = filter_backlinks(cat_links, search, start_date, end_date)
            cast(NotebookTabs, self.notebook).populate(cat, filtered_cat)
        self._update_stats(filtered_general)

    def _parse_date_range(self) -> tuple[Optional[date], Optional[date]]:
        try:
            start_str = cast(FilterBar, self.filter_bar).date_start.entry.get().strip()
            end_str = cast(FilterBar, self.filter_bar).date_end.entry.get().strip()
            start_date = datetime.strptime(start_str, "%d/%m/%Y").date() if start_str else None
            end_date = datetime.strptime(end_str, "%d/%m/%Y").date() if end_str else None
            if start_date and end_date and start_date > end_date:
                raise ValueError("Date de début > date de fin")
            cast(FilterBar, self.filter_bar).clear_error()
            return start_date, end_date
        except ValueError as e:
            cast(FilterBar, self.filter_bar).set_error(str(e))
            return None, None

    # ------------------------------------------------------------------
    # Stats
    # ------------------------------------------------------------------
    def _update_stats(self, backlinks: List[Backlink]) -> None:
        stats = build_stats(backlinks)
        anchor = build_anchor_stats(backlinks)

        # ---------- ligne 1 : ancre ----------
        opt_pct = anchor["Optimisée"]["pct"]
        gen_pct = anchor["Générique"]["pct"]
        mar_pct = anchor["Marque"]["pct"]

        if self.lbl_opt:
            self.lbl_opt.config(text=f"Optimisée {opt_pct} %")
        if self.lbl_gen:
            self.lbl_gen.config(text=f"Générique {gen_pct} %")
        if self.lbl_mar:
            self.lbl_mar.config(text=f"Marque {mar_pct} %")

        # seule la valeur devient rouge si >= 10 %
        danger_style = "pct.danger.TLabel"
        normal_style = "TLabel"
        if self.lbl_opt:
            self.lbl_opt.config(style=danger_style if opt_pct >= 10 else normal_style)
        if self.lbl_gen:
            self.lbl_gen.config(style=normal_style)
        if self.lbl_mar:
            self.lbl_mar.config(style=normal_style)

        # ---------- ligne 2 : Total / Indexés ----------
        total = stats["total"]
        indexed = stats["indexed"]
        idx_pct = stats["index_pct"]
        if self.tot_idx_label:
            self.tot_idx_label.config(text=f"Total : {total}  |  Indexés : {indexed} ({idx_pct} %)")

    # ------------------------------------------------------------------
    # Backlink
    # ------------------------------------------------------------------
    def _add_backlink(self) -> None:
        if not self.current_site_id:
            messagebox.showwarning("Aucun site sélectionné", "Sélectionnez d'abord un site.", parent=self.root)
            return
        dlg = AddBacklinkDialog(self.root, categories=self.categories, platforms=self.platforms)
        self.root.wait_window(dlg)
        if not dlg.result:
            return
        try:
            created_date = datetime.strptime(dlg.result["created_date"], "%d/%m/%Y").date()
        except ValueError:
            created_date = date.today()
        try:
            backlink = Backlink(
                id=0,
                site_id=self.current_site_id,
                domain=dlg.result["domain"],
                url=dlg.result["url"],
                created_date=created_date,
                domain_da=dlg.result.get("domain_da"),
                status=dlg.result["status"],
                category=dlg.result["category"],
                follow=dlg.result["follow"],
                ancre=dlg.result["ancre"],
                type_ancre=dlg.result.get("type_ancre", "Générique"),
                ping_urls=dlg.result["ping_urls"],
                note=dlg.result["note"],
                platform=dlg.result.get("platform"),
                price=dlg.result.get("price", 0.0),
            )
            insert_backlink(backlink)
            self._load_categories()
            self._load_data()
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self.root)

    # ------------------------------------------------------------------
    # Exports
    # ------------------------------------------------------------------
    def _export_csv(self) -> None:
        self._export_wrapper(export_csv, "CSV", "*.csv")

    def _export_json(self) -> None:
        self._export_wrapper(export_json, "JSON", "*.json")

    def _export_wrapper(self, exporter, label: str, ext: str) -> None:
        if not self.current_site_id:
            messagebox.showwarning("Aucun site sélectionné", "Aucun site sélectionné.", parent=self.root)
            return
        file = filedialog.asksaveasfilename(
            defaultextension=ext,
            filetypes=[(f"{label}", ext), ("Tous", "*.*")],
            parent=self.root,
        )
        if not file:
            return
        backlinks = list_backlinks_for_site(self.current_site_id)
        try:
            exporter(backlinks, file)
            messagebox.showinfo("Succès", f"Export {label} terminé.", parent=self.root)
        except ExportError as e:
            messagebox.showerror("Erreur", str(e), parent=self.root)

    # ------------------------------------------------------------------
    # Export Excel (placeholder)
    # ------------------------------------------------------------------

    def _export_excel(self) -> None:
        self._export_wrapper(export_excel, "Excel", "*.xlsx")

    # ------------------------------------------------------------------
    # Imports
    # ------------------------------------------------------------------
    def _import_csv(self) -> None:
        self._import_wrapper("CSV", "*.csv", import_csv)

    def _import_excel(self) -> None:
        self._import_wrapper("Excel", "*.xlsx", import_excel)

    def _import_wrapper(self, label: str, ext: str, importer) -> None:
        if not self.current_site_id:
            messagebox.showwarning("Aucun site sélectionné", "Sélectionnez un site avant l’import.", parent=self.root)
            return
        file = filedialog.askopenfilename(
            title=f"Importer {label}",
            filetypes=[(f"{label}", ext), ("Tous", "*.*")],
            parent=self.root,
        )
        if not file:
            return
        try:
            rows = importer(file)
            if not rows:
                messagebox.showinfo("Info", "Aucune ligne à importer.", parent=self.root)
                return

            # création des objets Backlink
            for r in rows:
                bl = Backlink(
                    id=0,
                    site_id=self.current_site_id,
                    domain=r["domain"],
                    url=r["url"],
                    created_date=r["created_date"],
                    domain_da=r["domain_da"],
                    status=r["status"],
                    category=r["category"],
                    follow=r["follow"],
                    ancre=r["ancre"],
                    type_ancre=r["type_ancre"],
                    ping_urls=r["ping_urls"],
                    note=r["note"],
                    platform=r["platform"],
                    price=r["price"],
                )
                insert_backlink(bl)

            self._load_categories()  # au cas où
            self._load_data()
            messagebox.showinfo("Succès", f"{len(rows)} backlinks importés.", parent=self.root)

        except Exception as e:
            messagebox.showerror("Erreur", f"Import impossible :\n{e}", parent=self.root)

    # ------------------------------------------------------------------
    # Import JSON
    # ------------------------------------------------------------------
    def _import_json(self) -> None:
        self._import_wrapper("JSON", "*.json", import_json)



    # ------------------------------------------------------------------
    # Double-clic → détail
    # ------------------------------------------------------------------
    def _on_double_click(self) -> None:
        bl_id = self._last_clicked_id
        if bl_id is None:
            return
        backlink = get_backlink(bl_id)
        if backlink:
            DetailDialog(self.root, backlink, categories=self.categories, platforms=self.platforms)

    # ------------------------------------------------------------------
    # Run
    # ------------------------------------------------------------------
    def run(self) -> None:
        self.root.mainloop()