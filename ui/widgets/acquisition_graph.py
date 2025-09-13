"""
Matplotlib : backlinks créés par mois.
"""
import tkinter as tk
from tkinter import ttk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
import ttkbootstrap as ttkb


class AcquisitionGraph(tk.Toplevel):
    def __init__(self, master, data: dict[str, int], **kwargs):
        super().__init__(master, **kwargs)
        self.title("Rythme d’acquisition des backlinks")
        # 1️⃣ plus de taille fixe
        self.geometry("900x600")
        self.minsize(700, 500)
        self.grab_set()
        self._build_ui(data)
        self.center()

    # ---------- UI ----------
    def _build_ui(self, data: dict[str, int]) -> None:
        if not data:
            ttkb.Label(self, text="Pas encore de données à afficher.").pack(pady=40)
            return

        # 2️⃣ Figure un peu plus grande + fond sombre si tu veux
        fig = Figure(figsize=(10, 5), dpi=100, tight_layout=True,
                     facecolor="#1E1E1E", edgecolor="none")
        ax = fig.add_subplot(111, facecolor="#1E1E1E")

        months = list(data.keys())
        counts = list(data.values())

        # barres
        bars = ax.bar(months, counts, color="#4C8BF5", edgecolor="none")

        # couleurs / grille
        ax.set_title("Nombre de backlinks créés par mois", color="white", fontsize=14)
        ax.set_xlabel("Mois", color="white")
        ax.set_ylabel("Backlinks", color="white")
        ax.grid(axis="y", linestyle="--", alpha=0.3, color="grey")
        ax.tick_params(colors="white")

        # rotation si beaucoup de mois
        fig.autofmt_xdate(rotation=45)

        # 3️⃣ Canvas extensible
        canvas = FigureCanvasTkAgg(fig, master=self)
        canvas.draw()

        # 4️⃣ toolbar de navigation (zoom / déplacement)
        toolbar = NavigationToolbar2Tk(canvas, self, pack_toolbar=False)
        toolbar.update()
        toolbar.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=2)

        canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 5️⃣ bouton Fermer
        ttkb.Button(self, text="Fermer", bootstyle="secondary", command=self.destroy).pack(
            side=tk.BOTTOM, pady=5
        )

    # ---------- position ----------
    def center(self) -> None:
        self.update_idletasks()
        x = (self.winfo_screenwidth() - self.winfo_width()) // 2
        y = (self.winfo_screenheight() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")