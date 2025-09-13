"""
Dialog modal « Ajouter un backlink » - Version corrigée avec plateforme et prix.
Usage :
    dlg = AddBacklinkDialog(parent, categories=["Blog", "Forum"], platforms=["Rocketlink", "Boosterlink", "SeedingUp"])
    if dlg.result:
        repo.insert_backlink(**dlg.result)
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from ttkbootstrap.widgets import DateEntry
import ttkbootstrap as ttkb
from datetime import date, datetime
import re
from typing import Optional


# ------------------------------------------------------------------
# Widgets scrollables réutilisables
# ------------------------------------------------------------------
class ScrollTextV(ttkb.Frame):
    """Text + scrollbar VERTICAL (une URL par ligne)."""
    def __init__(self, parent, **kw):
        super().__init__(parent)
        self.text = tk.Text(self, wrap='word', **kw)
        self.yscroll = ttkb.Scrollbar(self, orient='vertical', command=self.text.yview)
        self.text.configure(yscrollcommand=self.yscroll.set)
        self.yscroll.pack(side='right', fill='y')
        self.text.pack(side='left', fill='both', expand=True)

    def get(self, *args) -> str:
        return self.text.get(*args)

    def insert(self, index, text):
        return self.text.insert(index, text)


class ScrollTextH(ttkb.Frame):
    """Text + scrollbar HORIZONTAL (note longue sur une ligne)."""
    def __init__(self, parent, **kw):
        super().__init__(parent)
        self.text = tk.Text(self, wrap='none', height=3, **kw)
        self.xscroll = ttkb.Scrollbar(self, orient='horizontal', command=self.text.xview)
        self.text.configure(xscrollcommand=self.xscroll.set)
        self.text.pack(side='top', fill='x', expand=True)
        self.xscroll.pack(side='bottom', fill='x')

    def get(self, *args) -> str:
        return self.text.get(*args)

    def insert(self, index, text):
        return self.text.insert(index, text)


class AddBacklinkDialog(tk.Toplevel):
    def _bind_mousewheel(self, scroll_frame: tk.Frame) -> None:
        """Active la molette au survol du Frame contenant le Text."""
        def _on_mousewheel(event):
            scroll_frame.text.yview_scroll(int(-1 * (event.delta / 120)), "units")
        scroll_frame.bind("<Enter>", lambda e: scroll_frame.focus_set())
        scroll_frame.bind("<MouseWheel>", _on_mousewheel)

    def _bind_canvas_block(self, scroll_frame: tk.Frame) -> None:
        """Désactive le scroll du Canvas quand la souris est sur le Text."""
        def _block():
            self.canvas.unbind_all("<MouseWheel>")

        def _unblock():
            self.canvas.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

        scroll_frame.bind("<Enter>", lambda e: _block())
        scroll_frame.bind("<Leave>", lambda e: _unblock())

    def _bind_mousewheel(self, text_widget: tk.Text) -> None:
        """Active la molette sur un widget Text."""
        def _on_mousewheel(event):
            text_widget.yview_scroll(int(-1 * (event.delta / 120)), "units")

        text_widget.bind("<MouseWheel>", _on_mousewheel)
        
    def __init__(self, master, categories: list[str], platforms: list[str] = None, **kwargs):
        super().__init__(master, **kwargs)
        self.categories = categories
        self.platforms = platforms or self.master.platforms   # ou passe la liste en paramètre
        self.result = None

        self.title("Ajouter un backlink")
        self.resizable(True, True)
        self.geometry("680x850")  # Augmenté pour les nouveaux champs
        self.minsize(680, 850)
        self.maxsize(680, 850)
        self._build_ui()
        self._center()
        self.grab_set()

    # ------------------------------------------------------------------
    # Construction UI (avec zone scrollable)
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        canvas = tk.Canvas(self, highlightthickness=0)
        scrollbar = ttkb.Scrollbar(self, orient="vertical", command=canvas.yview)
        scroll_frame = ttkb.Frame(canvas)

        self.canvas = canvas

        scroll_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self._build_form(scroll_frame)

    def _build_form(self, parent) -> None:
        pad = {"padx": 10, "pady": 5}

        # --- Domaine ---
        ttkb.Label(parent, text="Domaine :").grid(row=0, column=0, sticky='w', pady=20, padx=10)
        self.domain_var = tk.StringVar()
        ttkb.Entry(parent, textvariable=self.domain_var, width=52).grid(row=0, column=1, pady=20)

        # --- URL ---
        ttkb.Label(parent, text="URL :").grid(row=1, column=0, sticky='w', **pad)
        self.url_var = tk.StringVar()
        ttkb.Entry(parent, textvariable=self.url_var, width=52).grid(row=1, column=1, **pad)

        # --- DA ---
        ttkb.Label(parent, text="Domain Authority :").grid(row=2, column=0, sticky='w', **pad)
        self.da_var = tk.IntVar(value=10)
        ttkb.Spinbox(parent, from_=0, to=100, textvariable=self.da_var, width=10).grid(row=2, column=1, sticky='w', **pad)

        # --- Statut ---
        ttkb.Label(parent, text="Statut :").grid(row=3, column=0, sticky='w', **pad)
        self.status_var = tk.StringVar(value="À vérifier")
        ttkb.Combobox(
            parent,
            textvariable=self.status_var,
            values=["Indexé", "Non indexé", "À vérifier"],
            state="readonly",
            width=15,
        ).grid(row=3, column=1, sticky='w', **pad)

        # --- Catégorie ---
        ttkb.Label(parent, text="Catégorie :").grid(row=4, column=0, sticky='w', **pad)
        self.cat_var = tk.StringVar()
        ttkb.Combobox(
            parent,
            textvariable=self.cat_var,
            values=self.categories,
            state="readonly",
            width=15,
        ).grid(row=4, column=1, sticky='w', **pad)
        if self.categories:
            self.cat_var.set(self.categories[0])

        # --- Plateforme (NOUVEAU) ---
        ttkb.Label(parent, text="Plateforme :").grid(row=5, column=0, sticky='w', **pad)
        self.platform_var = tk.StringVar()
        platform_combo = ttkb.Combobox(
            parent,
            textvariable=self.platform_var,
            values=self.platforms,
            width=20,
        )
        platform_combo.grid(row=5, column=1, sticky='w', **pad)
        if self.platforms:
            self.platform_var.set(self.platforms[0])

        # --- Prix (NOUVEAU) - SANS FLÈCHES ---
        ttkb.Label(parent, text="Prix (€) :").grid(row=6, column=0, sticky='w', **pad)
        self.price_var = tk.DoubleVar(value=0.0)
        price_entry = ttkb.Entry(
            parent,
            textvariable=self.price_var,
            width=15
        )
        price_entry.grid(row=6, column=1, sticky='w', **pad)

        # --- Date ---
        ttkb.Label(parent, text="Date :").grid(row=7, column=0, sticky='w', **pad)
        self.date_entry = DateEntry(
            parent,
            dateformat="%d/%m/%Y",
            width=15,
            firstweekday=0,
            startdate=date.today()
        )
        self.date_entry.grid(row=7, column=1, sticky='w', **pad)

        # --- Follow / Nofollow ---
        ttkb.Label(parent, text="Follow :").grid(row=8, column=0, sticky='w', **pad)
        self.follow_var = tk.BooleanVar(value=True)
        ttkb.Checkbutton(parent, text="Follow", variable=self.follow_var, bootstyle='round-toggle').grid(
            row=8, column=1, sticky='w', **pad
        )

        # --- Ancre ---
        ttkb.Label(parent, text="Ancre :").grid(row=9, column=0, sticky='w', **pad)
        self.ancre_var = tk.StringVar()
        ttkb.Entry(parent, textvariable=self.ancre_var, width=52).grid(row=9, column=1, **pad)

        # --- Type d'ancre (déroulante) ---
        ttkb.Label(parent, text="Type d'ancre :").grid(row=10, column=0, sticky='w', **pad)
        self.type_ancre_var = tk.StringVar(value="Générique")
        ttkb.Combobox(
            parent,
            textvariable=self.type_ancre_var,
            values=["Optimisée", "Générique", "Marque"],
            state="readonly",
            width=15,
        ).grid(row=10, column=1, sticky='w', **pad)

        # --- URLs Ping ---
        ttkb.Label(parent, text="URLs Ping :").grid(row=11, column=0, sticky='nw', **pad)
        self.ping_text = ScrollTextV(parent, width=50, height=4)
        self.ping_text.grid(row=11, column=1, **pad)
        self._bind_mousewheel(self.ping_text)   # molette sur le Text
        self._bind_canvas_block(self.ping_text) # bloque le Canvas au survol

        # --- Note ---
        ttkb.Label(parent, text="Note :").grid(row=12, column=0, sticky='nw', **pad)
        self.note_text = ScrollTextV(parent, width=50, height=10)
        self.note_text.grid(row=12, column=1, **pad)
        self._bind_mousewheel(self.note_text)   # molette sur le Text
        self._bind_canvas_block(self.note_text) # bloque le Canvas au survol

        # --- Boutons (dernière ligne, centrés) ---
        btn_frame = ttkb.Frame(parent)
        btn_frame.grid(row=13, column=0, columnspan=2, pady=15)

        ttkb.Button(
            btn_frame,
            text="Enregistrer",
            bootstyle='success',
            command=self._on_ok,
            width=12,
        ).pack(side='left', padx=5)

        ttkb.Button(
            btn_frame,
            text="Annuler",
            bootstyle='secondary',
            command=self.destroy,
            width=12,
        ).pack(side='left', padx=5)

    # ------------------------------------------------------------------
    # Validation améliorée
    # ------------------------------------------------------------------
    def _validate_url(self, url: str) -> bool:
        """Valide le format d'une URL."""
        url_pattern = re.compile(
            r'^https?://'  # http:// ou https://
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
            r'localhost|'  # localhost...
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...ou IP
            r'(?::\d+)?'  # port optionnel
            r'(?:/?|[/?]\S+)$', re.IGNORECASE)
        return url_pattern.match(url) is not None

    def _validate_domain(self, domain: str) -> bool:
        """Valide le format d'un domaine."""
        domain_pattern = re.compile(
            r'^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$'
        )
        return domain_pattern.match(domain) is not None

    def _on_ok(self) -> None:
        domain = self.domain_var.get().strip()
        url = self.url_var.get().strip()
        
        # Validation des champs obligatoires
        if not domain or not url:
            messagebox.showerror("Erreur", "Domaine et URL sont obligatoires.", parent=self)
            return

        # Validation du format du domaine
        if not self._validate_domain(domain):
            messagebox.showerror("Erreur", "Format de domaine invalide.", parent=self)
            return

        # Validation du format de l'URL
        if not self._validate_url(url):
            messagebox.showerror("Erreur", "Format d'URL invalide.", parent=self)
            return

        # Validation du DA
        try:
            da = int(self.da_var.get())
            if not (0 <= da <= 100):
                messagebox.showerror("Erreur", "Domain Authority doit être entre 0 et 100.", parent=self)
                return
        except (ValueError, tk.TclError):
            messagebox.showerror("Erreur", "Domain Authority doit être un nombre entier.", parent=self)
            return

        # Validation du prix
        try:
            price = float(self.price_var.get())
            if price < 0:
                messagebox.showerror("Erreur", "Le prix ne peut pas être négatif.", parent=self)
                return
        except (ValueError, tk.TclError):
            messagebox.showerror("Erreur", "Le prix doit être un nombre valide.", parent=self)
            return

        # Validation des URLs de ping
        ping_urls = self.ping_text.get("1.0", tk.END).strip()
        if ping_urls:
            for ping_url in ping_urls.split('\n'):
                ping_url = ping_url.strip()
                if ping_url and not self._validate_url(ping_url):
                    messagebox.showerror("Erreur", f"URL de ping invalide: {ping_url}", parent=self)
                    return

        self.result = {
            "domain": domain,
            "url": url,
            "domain_da": da,
            "status": self.status_var.get(),
            "category": self.cat_var.get(),
            "platform": self.platform_var.get(),  # NOUVEAU
            "price": price,  # NOUVEAU
            "created_date": self.date_entry.entry.get(),
            "follow": self.follow_var.get(),
            "ancre": self.ancre_var.get().strip(),
            "type_ancre": self.type_ancre_var.get(),
            "ping_urls": ping_urls.replace("\n", ";"),
            "note": self.note_text.get("1.0", tk.END).strip(),
        }
        print("[DEBUG] result =", self.result)
        self.destroy()

    # ------------------------------------------------------------------
    # Conversion date (améliorée)
    # ------------------------------------------------------------------
    def _parse_date(self) -> Optional[date]:
        """Convertit la chaîne dd/mm/YYYY en objet date."""
        try:
            date_str = self.date_entry.entry.get()
            return datetime.strptime(date_str, "%d/%m/%Y").date()
        except (ValueError, AttributeError):
            return date.today()

    # ------------------------------------------------------------------
    # Positionnement centré
    # ------------------------------------------------------------------
    def _center(self) -> None:
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.geometry(f"+{x}+{y}")


# Exemple d'utilisation
if __name__ == "__main__":
    root = ttkb.Window(themename="cosmo")
    root.withdraw()  # Cacher la fenêtre principale pour le test
    
    categories = ["Blog", "Forum", "E-commerce", "News"]
    platforms = ["Rocketlink", "Boosterlink", "SeedingUp", "Linksgarden", "Autre"]
    
    dialog = AddBacklinkDialog(root, categories=categories, platforms=platforms)
    root.wait_window(dialog)
    
    if dialog.result:
        print("Résultat:", dialog.result)
    else:
        print("Annulé")
    
    root.destroy()