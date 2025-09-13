"""
Dialog modal « Détails du backlink » - avec édition via AddBacklinkDialog.
"""

from __future__ import annotations

import tkinter as tk
import ttkbootstrap as ttkb
from tkinter import messagebox
from datetime import date
from typing import Optional
import webbrowser
import urllib.parse
from dataclasses import replace

# Import du dialog d'édition
from ui.widgets.add_backlink_dialog import AddBacklinkDialog
# Import de la fonction de mise à jour
from app.database import update_backlink


class DetailDialog(tk.Toplevel):
    def __init__(self, master, backlink, categories=None, platforms=None, **kwargs):
        super().__init__(master, **kwargs)
        self.backlink = backlink
        self.categories = categories or ["Blog", "Forum", "E-commerce", "News"]
        self.platforms = platforms or ["Rocketlink", "Boosterlink", "SeedingUp", "Linksgarden", "Autre"]

        self.title("Détail du backlink")
        self.resizable(True, True)
        self.geometry("700x850")  # Augmenté pour les nouveaux champs
        self.minsize(600, 750)
        self._build_ui()
        self._center()
        self.grab_set()

        # Focus sur la fenêtre
        self.focus_set()

        # Fermeture avec Escape
        self.bind('<Escape>', lambda e: self.destroy())

    # ------------------------------------------------------------------
    # Construction UI avec scroll général
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        # Créer le canvas et la scrollbar pour le scroll général
        self.canvas = tk.Canvas(self, highlightthickness=0)
        scrollbar = ttkb.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.scroll_frame = ttkb.Frame(self.canvas)

        # Configuration du scroll
        self.scroll_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        self.canvas.create_window((0, 0), window=self.scroll_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        # Pack canvas et scrollbar
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Configuration de la grille du scroll_frame
        self.scroll_frame.columnconfigure(0, weight=0)  # Colonne labels
        self.scroll_frame.columnconfigure(1, weight=1)  # Colonne valeurs

        pad = {"padx": 10, "pady": 5}
        self._create_simple_fields(pad)
        self._create_text_fields(pad)
        self._create_buttons(pad)

        # Bind mousewheel pour le scroll général
        self._bind_mousewheel()

    def _create_simple_fields(self, pad: dict) -> None:
        """Crée les champs simples (lecture seule)"""
        normal_fields = [
            ("Domaine", self._safe_str(self.backlink.domain)),
            ("Domain Authority", self._safe_str(self.backlink.domain_da)),
            ("Statut", self._safe_str(self.backlink.status)),
            ("Catégorie", self._safe_str(self.backlink.category)),
            ("Plateforme", self._safe_str(getattr(self.backlink, 'platform', 'Non spécifiée'))),
            ("Prix", self._format_price(getattr(self.backlink, 'price', None))),
            ("Date", self._format_date(self.backlink.created_date)),
            ("Ancre", self._safe_str(self.backlink.ancre)),
            ("Type d'ancre", self._safe_str(getattr(self.backlink, 'type_ancre', 'Non spécifié'))),
        ]

        row = 0
        for label, value in normal_fields:
            self._create_readonly_field(label, value, row, pad)
            row += 1

        self._create_url_field_with_button("URL", self._safe_str(self.backlink.url), row, pad)
        row += 1
        self._create_follow_field(row, pad)

    def _create_readonly_field(self, label: str, value: str, row: int, pad: dict) -> None:
        lbl = ttkb.Label(self.scroll_frame, text=f"{label} :")
        lbl.grid(row=row, column=0, sticky='ne', **pad)

        if label == "Prix" and value != "Non spécifié":
            value_label = ttkb.Label(
                self.scroll_frame,
                text=value,
                anchor='w',
                wraplength=400,
                foreground='green' if value != "0,00 €" else 'gray',
                font=('TkDefaultFont', 9, 'bold' if value != "0,00 €" else 'normal')
            )
        else:
            value_label = ttkb.Label(
                self.scroll_frame,
                text=value,
                anchor='w',
                wraplength=400
            )
        value_label.grid(row=row, column=1, sticky='ew', **pad)

    def _create_url_field_with_button(self, label: str, url: str, row: int, pad: dict) -> None:
        lbl = ttkb.Label(self.scroll_frame, text=f"{label} :")
        lbl.grid(row=row, column=0, sticky='ne', **pad)

        url_frame = ttkb.Frame(self.scroll_frame)
        url_frame.grid(row=row, column=1, sticky='ew', **pad)
        url_frame.columnconfigure(0, weight=1)
        url_frame.columnconfigure(1, weight=0)

        url_label = ttkb.Label(url_frame, text=url, anchor='w', wraplength=300)
        url_label.grid(row=0, column=0, sticky='ew', padx=(0, 5))

        if url and url.strip():
            verify_btn = ttkb.Button(
                url_frame,
                text="Vérifier indexation",
                bootstyle='info-outline',
                width=15,
                command=lambda: self._verify_indexation(url.strip())
            )
            verify_btn.grid(row=0, column=1, sticky='e')

    def _create_follow_field(self, row: int, pad: dict) -> None:
        ttkb.Label(self.scroll_frame, text="Follow :").grid(row=row, column=0, sticky='ne', **pad)
        self.follow_var = tk.BooleanVar(value=getattr(self.backlink, 'follow', False))
        switch = ttkb.Checkbutton(
            self.scroll_frame,
            text="Lien en dofollow" if self.follow_var.get() else "Lien en nofollow",
            variable=self.follow_var,
            bootstyle="success-round-toggle",
            state="disabled"
        )
        switch.grid(row=row, column=1, sticky='w', **pad)

    def _create_text_fields(self, pad: dict) -> None:
        # URLs Ping avec scrollbar
        ttkb.Label(self.scroll_frame, text="URLs Ping :").grid(row=12, column=0, sticky='ne', padx=10, pady=5)

        ping_frame = ttkb.Frame(self.scroll_frame)
        ping_frame.grid(row=12, column=1, sticky='ew', padx=(10, 10), pady=5)
        ping_frame.columnconfigure(0, weight=1)
        ping_frame.rowconfigure(0, weight=1)

        # Créer le Text widget pour URLs Ping
        self.ping_txt = tk.Text(ping_frame, width=45, height=4, wrap='word', state='disabled')
        self.ping_txt.grid(row=0, column=0, sticky='nsew')

        # Scrollbar pour URLs Ping
        ping_scrollbar = ttkb.Scrollbar(ping_frame, orient="vertical", command=self.ping_txt.yview)
        ping_scrollbar.grid(row=0, column=1, sticky='ns')
        self.ping_txt.configure(yscrollcommand=ping_scrollbar.set)

        # Remplir le contenu
        self.ping_txt.configure(state='normal')
        self.ping_txt.insert("1.0", self._safe_str(self.backlink.ping_urls).replace(";", "\n"))
        self.ping_txt.configure(state='disabled')

        # Bind mousewheel pour URLs Ping
        self._bind_text_mousewheel(self.ping_txt)

        # Note avec scrollbar
        ttkb.Label(self.scroll_frame, text="Note :").grid(row=13, column=0, sticky='ne', **pad)

        note_frame = ttkb.Frame(self.scroll_frame)
        note_frame.grid(row=13, column=1, sticky='ew', **pad)
        note_frame.columnconfigure(0, weight=1)
        note_frame.rowconfigure(0, weight=1)

        # Créer le Text widget pour Note
        self.note_txt = tk.Text(note_frame, width=60, height=12, wrap='word', state='disabled')
        self.note_txt.grid(row=0, column=0, sticky='nsew')

        # Scrollbar pour Note
        note_scrollbar = ttkb.Scrollbar(note_frame, orient="vertical", command=self.note_txt.yview)
        note_scrollbar.grid(row=0, column=1, sticky='ns')
        self.note_txt.configure(yscrollcommand=note_scrollbar.set)

        # Remplir le contenu
        self.note_txt.configure(state='normal')
        self.note_txt.insert("1.0", self._safe_str(self.backlink.note))
        self.note_txt.configure(state='disabled')

        # Bind mousewheel pour Note
        self._bind_text_mousewheel(self.note_txt)

    def _create_buttons(self, pad: dict) -> None:
        btn_frame = ttkb.Frame(self.scroll_frame)
        btn_frame.grid(row=14, column=0, columnspan=2, pady=15)

        btn_frame.columnconfigure(0, weight=1)
        btn_frame.columnconfigure(1, weight=0)
        btn_frame.columnconfigure(2, weight=0)
        btn_frame.columnconfigure(3, weight=1)

        ttkb.Button(
            btn_frame,
            text="Modifier",
            bootstyle='primary',
            width=12,
            command=self._on_edit
        ).grid(row=0, column=1, padx=5)

        ttkb.Button(
            btn_frame,
            text="Fermer",
            bootstyle='secondary',
            width=12,
            command=self.destroy
        ).grid(row=0, column=2, padx=5)

    # ------------------------------------------------------------------
    # Edition via AddBacklinkDialog
    # ------------------------------------------------------------------
    def _on_edit(self) -> None:
        """Ouvre AddBacklinkDialog en mode édition"""
        dialog = AddBacklinkDialog(self, categories=self.categories, platforms=self.platforms)

        # Pré-remplir les champs
        dialog.domain_var.set(self.backlink.domain or "")
        dialog.url_var.set(self.backlink.url or "")
        dialog.da_var.set(self.backlink.domain_da or 0)
        dialog.status_var.set(self.backlink.status or "À vérifier")
        dialog.cat_var.set(self.backlink.category or "")
        dialog.platform_var.set(getattr(self.backlink, "platform", "Autre"))
        dialog.price_var.set(getattr(self.backlink, "price", 0.0))
        if self.backlink.created_date:
            dialog.date_entry.entry.delete(0, "end")
            dialog.date_entry.entry.insert(0, self.backlink.created_date.strftime("%d/%m/%Y"))
        dialog.follow_var.set(bool(self.backlink.follow))
        dialog.ancre_var.set(self.backlink.ancre or "")
        dialog.type_ancre_var.set(getattr(self.backlink, "type_ancre", "Générique"))
        dialog.ping_text.insert("1.0", (self.backlink.ping_urls or "").replace(";", "\n"))
        dialog.note_text.insert("1.0", self.backlink.note or "")

        self.wait_window(dialog)

        if dialog.result:
            try:
                # Convertir created_date de string vers date si nécessaire
                from datetime import datetime
                if 'created_date' in dialog.result and isinstance(dialog.result['created_date'], str):
                    try:
                        dialog.result['created_date'] = datetime.strptime(dialog.result['created_date'], "%d/%m/%Y").date()
                    except ValueError:
                        # Garder la date actuelle si conversion échoue
                        dialog.result['created_date'] = self.backlink.created_date
                
                # ⚡ Créer une nouvelle instance mise à jour (dataclass frozen)
                updated_backlink = replace(self.backlink, **dialog.result)
                
                # 🔥 SAUVEGARDER EN BASE DE DONNÉES
                update_backlink(updated_backlink)
                
                # Mettre à jour l'objet local
                self.backlink = updated_backlink

                # Rafraîchir l'affichage
                for widget in self.scroll_frame.winfo_children():
                    widget.destroy()
                pad = {"padx": 10, "pady": 5}
                self._create_simple_fields(pad)
                self._create_text_fields(pad)
                self._create_buttons(pad)
                
                # Confirmation visuelle
                messagebox.showinfo("Succès", "Backlink modifié avec succès!", parent=self)
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Impossible de sauvegarder: {e}", parent=self)

    # ------------------------------------------------------------------
    # Méthodes utilitaires
    # ------------------------------------------------------------------
    def _verify_indexation(self, url: str) -> None:
        if not url or not url.strip():
            return
        encoded_url = urllib.parse.quote(url.strip(), safe='')
        webbrowser.open(f"https://www.google.com/search?q=site%3A{encoded_url}")

    def _bind_mousewheel(self):
        """Bind mousewheel pour le scroll général de la fenêtre"""
        def _on_mousewheel(event):
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        self.canvas.bind("<MouseWheel>", _on_mousewheel)

    def _bind_text_mousewheel(self, text_widget):
        """Bind mousewheel spécifiquement pour un widget Text"""
        def _on_text_mousewheel(event):
            # Empêcher la propagation vers le canvas principal
            text_widget.yview_scroll(int(-1 * (event.delta / 120)), "units")
            return "break"  # Empêche la propagation de l'événement
        
        # Bind sur le widget Text et quand la souris entre/sort
        def _bind_to_mousewheel(event):
            text_widget.bind_all("<MouseWheel>", _on_text_mousewheel)
        
        def _unbind_from_mousewheel(event):
            text_widget.unbind_all("<MouseWheel>")
            # Rebind le scroll général
            self._bind_mousewheel()
        
        text_widget.bind('<Enter>', _bind_to_mousewheel)
        text_widget.bind('<Leave>', _unbind_from_mousewheel)

    def _safe_str(self, value) -> str:
        return str(value) if value is not None else ""

    def _format_date(self, date_obj) -> str:
        if date_obj is None:
            return ""
        try:
            return date_obj.strftime("%d/%m/%Y")
        except Exception:
            return str(date_obj)

    def _format_price(self, price) -> str:
        if price is None:
            return "Non spécifié"
        try:
            price_float = float(price)
            if price_float == 0:
                return "0,00 €"
            return f"{price_float:.2f} €".replace(".", ",")
        except Exception:
            return str(price) if price else "Non spécifié"

    def _center(self) -> None:
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.geometry(f"+{x}+{y}")