"""
Couche « look & feel » unique.
Définit le thème bootstrap + surcouleurs personnalisées.
"""
import ttkbootstrap as ttkb
from app.config import COLORS, THEME


def apply_global_styles():
    """À appeler une seule fois après la création de la fenêtre principale."""
    style = ttkb.Style()

    # ---------- boutons ----------
    style.configure(
        "primary.TButton",
        background=COLORS["primary"],
        foreground=COLORS["fg"],
        borderwidth=1,
        focuscolor=COLORS["primary"],
    )
    style.map(
        "primary.TButton",
        background=[("active", COLORS["primary"]), ("disabled", COLORS["grey600"])],
    )

    style.configure(
        "danger.TButton",
        background=COLORS["danger"],
        foreground=COLORS["fg"],
        borderwidth=1,
        focuscolor=COLORS["danger"],
    )
    style.map(
        "danger.TButton",
        background=[("active", COLORS["danger"]), ("disabled", COLORS["grey600"])],
    )

    # ---------- Treeview ----------
    style.configure(
        "Treeview",
        background=COLORS["bg"],
        foreground=COLORS["fg"],
        fieldbackground=COLORS["bg"],
        borderwidth=0,
        rowheight=26,
    )
    style.configure(
        "Treeview.Heading",
        background=COLORS["grey700"],
        foreground=COLORS["fg"],
        relief="flat",
        borderwidth=0,
    )
    style.map("Treeview.Heading", background=[("active", COLORS["grey600"])])

    # ---------- Notebook ----------
    style.configure(
        "TNotebook",
        background=COLORS["bg"],
        borderwidth=0,
    )
    style.configure(
        "TNotebook.Tab",
        background=COLORS["grey700"],
        foreground=COLORS["fg"],
        borderwidth=0,
        padding=(8, 4),
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", COLORS["primary"]), ("active", COLORS["grey600"])],
    )

    # ---------- Entry / Combobox ----------
    style.configure(
        "TEntry",
        fieldbackground=COLORS["grey700"],
        foreground=COLORS["fg"],
        insertcolor=COLORS["fg"],
        borderwidth=0,
    )
    style.configure(
        "TCombobox",
        fieldbackground=COLORS["grey700"],
        foreground=COLORS["fg"],
        background=COLORS["grey700"],
        arrowcolor=COLORS["fg"],
        borderwidth=0,
    )

    # ---------- label « valeur ancre » rouge ----------
    style.configure(
        "pct.danger.TLabel",
        foreground=COLORS["danger"],
        background=COLORS["bg"],
        font=("Inter", 9, "bold"),
    )