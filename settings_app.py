# settings_app.py
import tkinter as tk
from tkinter import ttk, colorchooser
import tkinter.font as tkfont

from theme import theme


class SettingsApp(ttk.Frame):
    """Tab zum Ändern von Schriftart, Schriftgröße und Farben (live)."""

    def __init__(self, parent):
        super().__init__(parent)
        self.pack(fill=tk.BOTH, expand=True)
        self._swatches = {}
        self._build_ui()

    def _build_ui(self):
        root = ttk.Frame(self, padding=20)
        root.pack(fill=tk.BOTH, expand=True)

        ttk.Label(root, text="Darstellung", style="H1.TLabel").pack(anchor=tk.W)
        ttk.Label(root, text="Schriftart, Schriftgröße und Farben anpassen – wird sofort übernommen und gespeichert.",
                  style="Sub.TLabel").pack(anchor=tk.W, pady=(0, 15))

        # --- Schrift ---
        font_frame = ttk.LabelFrame(root, text=" Schrift ", padding=15)
        font_frame.pack(fill=tk.X, pady=(0, 15))
        font_frame.columnconfigure(1, weight=1)

        ttk.Label(font_frame, text="Schriftart:").grid(row=0, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        families = sorted({f for f in tkfont.families() if not f.startswith("@")})
        self.family_var = tk.StringVar(value=theme.settings["font_family"])
        self.family_cb = ttk.Combobox(font_frame, textvariable=self.family_var, values=families, state="readonly")
        self.family_cb.grid(row=0, column=1, sticky=tk.EW, pady=5)
        self.family_cb.bind("<<ComboboxSelected>>", lambda e: self._on_family())

        ttk.Label(font_frame, text="Schriftgröße:").grid(row=1, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.size_var = tk.IntVar(value=int(theme.settings["font_size"]))
        self.size_spin = ttk.Spinbox(font_frame, from_=8, to=20, width=6, textvariable=self.size_var,
                                     command=self._on_size)
        self.size_spin.grid(row=1, column=1, sticky=tk.W, pady=5)
        self.size_spin.bind("<Return>", lambda e: self._on_size())

        # --- Farben ---
        color_frame = ttk.LabelFrame(root, text=" Farben ", padding=15)
        color_frame.pack(fill=tk.X, pady=(0, 15))
        color_frame.columnconfigure(1, weight=1)
        self._build_color_row(color_frame, 0, "Akzentfarbe:", "accent")
        self._build_color_row(color_frame, 1, "Textfarbe:", "text")
        self._build_color_row(color_frame, 2, "Hintergrundfarbe:", "bg")

        ttk.Button(root, text="Standard wiederherstellen", command=self._on_reset).pack(anchor=tk.W, pady=(0, 18))

        # --- Vorschau ---
        prev = ttk.LabelFrame(root, text=" Vorschau ", padding=15)
        prev.pack(fill=tk.BOTH, expand=True)
        ttk.Label(prev, text="Überschrift / Titel", style="H1.TLabel").pack(anchor=tk.W)
        ttk.Label(prev, text="Abschnittsüberschrift", style="H2.TLabel").pack(anchor=tk.W, pady=(4, 0))
        ttk.Label(prev, text="Dies ist ein normaler Fließtext zur Vorschau der gewählten Schrift.").pack(anchor=tk.W, pady=(6, 8))
        row = ttk.Frame(prev)
        row.pack(fill=tk.X, pady=(0, 8))
        ttk.Entry(row, width=24).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(row, text="Akzent-Button", style="Accent.TButton").pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(row, text="Normaler Button").pack(side=tk.LEFT)

        tree = ttk.Treeview(prev, columns=("a", "b"), show="headings", height=3)
        tree.heading("a", text="Spalte A")
        tree.heading("b", text="Spalte B")
        for vals in (("Beispielzeile 1", "Wert"), ("Beispielzeile 2", "Wert"), ("Beispielzeile 3", "Wert")):
            tree.insert("", tk.END, values=vals)
        tree.pack(fill=tk.X, pady=(8, 0))

    def _build_color_row(self, parent, row, label, key):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky=tk.W, pady=6, padx=(0, 10))
        cell = ttk.Frame(parent)
        cell.grid(row=row, column=1, sticky=tk.W, pady=6)
        swatch = tk.Label(cell, width=6, relief="solid", borderwidth=1, bg=theme.settings[key])
        swatch.pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(cell, text="Ändern…", command=lambda k=key: self._pick_color(k)).pack(side=tk.LEFT)
        self._swatches[key] = swatch

    # --- Aktionen ---
    def _on_family(self):
        theme.update(font_family=self.family_var.get())

    def _on_size(self):
        try:
            size = int(self.size_var.get())
        except (tk.TclError, ValueError):
            return
        theme.update(font_size=max(8, min(20, size)))

    def _pick_color(self, key):
        current = theme.settings[key]
        rgb, hexval = colorchooser.askcolor(color=current, parent=self, title="Farbe wählen")
        if hexval:
            hexval = hexval.upper()
            self._swatches[key].config(bg=hexval)
            theme.update(**{key: hexval})

    def _on_reset(self):
        theme.reset()
        # Bedienelemente auf die Standardwerte zurücksetzen
        self.family_var.set(theme.settings["font_family"])
        self.size_var.set(int(theme.settings["font_size"]))
        for key, swatch in self._swatches.items():
            swatch.config(bg=theme.settings[key])
