# theme.py
# Zentrale Verwaltung von Schriftart, Schriftgröße und Farben (Darstellung).
#
# Mechanik:
# - Benannte Tk-Fonts (ein Font-Objekt pro Rolle). Wird die Schrift geändert,
#   aktualisieren sich automatisch ALLE Widgets, die den benannten Font nutzen.
# - ttk-Styles werden zentral gesetzt und bei Änderung neu angewandt (live).
# - tk-Widgets (Text/Listbox/Canvas) werden registriert und bei Änderung aktualisiert.
# - Einstellungen werden in appearance.json gespeichert.

import tkinter as tk
import tkinter.font as tkfont

from database import LocalStorage

APPEARANCE_FILE = "appearance.json"

DEFAULTS = {
    "font_family": "Helvetica",
    "font_size": 10,
    "accent": "#2563EB",
    "text": "#111827",
    "bg": "#F3F4F6",
}


def _hex_to_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _rgb_to_hex(rgb):
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(c))) for c in rgb)


def _luminance(h):
    r, g, b = _hex_to_rgb(h)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


def _mix(h1, h2, t):
    """Mischt zwei Farben (t=0 -> h1, t=1 -> h2)."""
    a, b = _hex_to_rgb(h1), _hex_to_rgb(h2)
    return _rgb_to_hex(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))


def _darken(h, amount=0.18):
    return _mix(h, "#000000", amount)


def _lighten(h, amount=0.18):
    return _mix(h, "#FFFFFF", amount)


class AppTheme:
    def __init__(self):
        self.settings = dict(DEFAULTS)
        self.settings.update(self._load())
        self.style = None
        self._tk_widgets = []      # (widget, role)
        self._label_styles = {}    # style_name -> rolle
        self._button_styles = {}   # style_name -> primary(bool)
        self._frame_styles = set() # themenbare TFrame-Styles
        self.fonts = {}
        # abgeleitete Farben (werden in _recompute_colors gesetzt)
        self.accent = self.text = self.bg = self.surface = self.subtext = self.accent_active = self.accent_fg = ""
        self._recompute_colors()

    # --- Persistenz ----------------------------------------------------
    def _load(self):
        data = LocalStorage.load_json(APPEARANCE_FILE, default={})
        return {k: v for k, v in data.items() if k in DEFAULTS} if isinstance(data, dict) else {}

    def save(self):
        LocalStorage.save_json(APPEARANCE_FILE, self.settings)

    # --- Farben ableiten ----------------------------------------------
    def _recompute_colors(self):
        self.accent = self.settings["accent"]
        self.text = self.settings["text"]
        self.bg = self.settings["bg"]
        self.accent_active = _darken(self.accent, 0.18)
        self.accent_fg = "#FFFFFF" if _luminance(self.accent) < 0.6 else "#111827"
        # Oberfläche (Eingabefelder/Tabellen): hell halten, bei dunklem BG aufhellen
        self.surface = "#FFFFFF" if _luminance(self.bg) > 0.5 else _lighten(self.bg, 0.14)
        # gedämpfte Textfarbe für Untertitel
        self.subtext = _mix(self.text, self.bg, 0.4)

    # --- Initialisierung (nach Erstellung des Tk-Root) -----------------
    def init(self, root):
        from tkinter import ttk
        self.root = root
        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass
        self._build_fonts()
        self.apply()

    def _build_fonts(self):
        fam = self.settings["font_family"]
        size = int(self.settings["font_size"])
        specs = {
            "body": (fam, size, "normal", "roman"),
            "bold": (fam, size, "bold", "roman"),
            "italic": (fam, size, "normal", "italic"),
            "small": (fam, max(7, size - 1), "normal", "roman"),
            "subbold": (fam, size + 1, "bold", "roman"),
            "head": (fam, size + 5, "bold", "roman"),
            "h2": (fam, size + 2, "bold", "roman"),
            "h1": (fam, size + 8, "bold", "roman"),
            "tab": (fam, size + 1, "bold", "roman"),
            "mono": ("Courier New", size, "normal", "roman"),
        }
        for name, (f, s, w, sl) in specs.items():
            self.fonts[name] = self._named_font(f"App{name.capitalize()}", f, s, w, sl)
        # Standard-Tk-Fonts mitziehen (für Widgets ohne expliziten Font)
        for std in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
            try:
                tkfont.nametofont(std).configure(family=fam, size=size)
            except Exception:
                pass
        try:
            tkfont.nametofont("TkFixedFont").configure(size=size)
        except Exception:
            pass

    def _named_font(self, name, family, size, weight, slant):
        try:
            f = tkfont.nametofont(name)
            f.configure(family=family, size=size, weight=weight, slant=slant)
            return f
        except tk.TclError:
            return tkfont.Font(name=name, family=family, size=size, weight=weight, slant=slant)

    # bequeme Font-Attribute (theme.body, theme.h1, ...)
    def __getattr__(self, item):
        fonts = self.__dict__.get("fonts", {})
        if item in fonts:
            return fonts[item]
        raise AttributeError(item)

    # --- Registrierung von Styles/Widgets ------------------------------
    def label_style(self, name, role="body"):
        self._label_styles[name] = role
        if self.style is not None:
            self._apply_label_style(name, role)
        return name

    def button_style(self, name, primary=False):
        self._button_styles[name] = primary
        if self.style is not None:
            self._apply_button_style(name, primary)
        return name

    def frame_style(self, name):
        self._frame_styles.add(name)
        if self.style is not None:
            self.style.configure(name, background=self.bg)
        return name

    def track(self, widget, role="text"):
        """Registriert ein tk-Widget (text/listbox/canvas) für Farb-/Font-Updates."""
        self._tk_widgets.append((widget, role))
        self._style_tk_widget(widget, role)
        return widget

    # --- Anwenden ------------------------------------------------------
    def apply(self):
        if self.style is None:
            return
        self._recompute_colors()
        self._apply_base()
        for name, role in list(self._label_styles.items()):
            self._apply_label_style(name, role)
        for name, primary in list(self._button_styles.items()):
            self._apply_button_style(name, primary)
        for name in list(self._frame_styles):
            self.style.configure(name, background=self.bg)
        # tk-Widgets aktualisieren (zerstörte überspringen)
        for widget, role in list(self._tk_widgets):
            try:
                if widget.winfo_exists():
                    self._style_tk_widget(widget, role)
                else:
                    self._tk_widgets.remove((widget, role))
            except tk.TclError:
                pass
        try:
            self.root.configure(bg=self.bg)
        except Exception:
            pass

    def update(self, **changes):
        """Übernimmt geänderte Einstellungen, baut Fonts neu, wendet alles an und speichert."""
        for k, v in changes.items():
            if k in DEFAULTS:
                self.settings[k] = v
        self._build_fonts()
        self.apply()
        self.save()

    def reset(self):
        self.settings = dict(DEFAULTS)
        self._build_fonts()
        self.apply()
        self.save()

    # --- interne Styling-Helfer ----------------------------------------
    def _apply_base(self):
        s = self.style
        body, bold = self.fonts["body"], self.fonts["bold"]
        s.configure(".", background=self.bg, foreground=self.text,
                    fieldbackground=self.surface, font=body)
        s.configure("TFrame", background=self.bg)
        s.configure("TLabel", background=self.bg, foreground=self.text, font=body)
        s.configure("TLabelframe", background=self.bg)
        s.configure("TLabelframe.Label", background=self.bg, foreground=self.subtext, font=bold)
        s.configure("TButton", font=bold, padding=6)
        s.configure("TCheckbutton", background=self.bg, foreground=self.text)
        s.configure("TRadiobutton", background=self.bg, foreground=self.text)
        for cls in ("TEntry", "TCombobox", "TSpinbox"):
            s.configure(cls, fieldbackground=self.surface, foreground=self.text)
        s.map("TCombobox", fieldbackground=[("readonly", self.surface)],
              foreground=[("readonly", self.text)])
        # Notebook / Tabs
        s.configure("TNotebook", background=self.bg)
        s.configure("TNotebook.Tab", padding=[20, 10], font=self.fonts["tab"])
        s.map("TNotebook.Tab",
              background=[("selected", self.surface)],
              foreground=[("selected", self.accent)])
        # Tabellen
        s.configure("Treeview", background=self.surface, fieldbackground=self.surface,
                    foreground=self.text, font=body, rowheight=int(self.fonts["body"].metrics("linespace")) + 8)
        s.configure("Treeview.Heading", font=bold)
        s.map("Treeview", background=[("selected", self.accent)], foreground=[("selected", self.accent_fg)])
        # Primär-Button (Akzent)
        s.configure("Accent.TButton", font=bold, foreground=self.accent_fg, background=self.accent, padding=8)
        s.map("Accent.TButton",
              background=[("active", self.accent_active), ("pressed", self.accent_active)],
              foreground=[("active", self.accent_fg)])
        # Fertige Label-Styles (von jedem Modul direkt nutzbar)
        for nm, role in (("H1.TLabel", "h1"), ("H2.TLabel", "h2"), ("Sub.TLabel", "sub"),
                         ("Subbold.TLabel", "subbold"), ("Stats.TLabel", "stats")):
            s.configure(nm, background=self.bg, foreground=self._role_fg(role), font=self._role_font(role))

    def _role_font(self, role):
        return {
            "h1": self.fonts["h1"], "h2": self.fonts["h2"], "head": self.fonts["head"],
            "sub": self.fonts["italic"], "subbold": self.fonts["subbold"],
            "stats": self.fonts["bold"], "body": self.fonts["body"],
        }.get(role, self.fonts["body"])

    def _role_fg(self, role):
        if role in ("h1", "h2"):
            return self.accent
        if role in ("sub", "subbold"):
            return self.subtext
        return self.text

    def _apply_label_style(self, name, role):
        self.style.configure(name, background=self.bg, foreground=self._role_fg(role), font=self._role_font(role))

    def _apply_button_style(self, name, primary):
        if primary:
            self.style.configure(name, font=self.fonts["bold"], foreground=self.accent_fg,
                                 background=self.accent, padding=8)
            self.style.map(name, background=[("active", self.accent_active), ("pressed", self.accent_active)],
                           foreground=[("active", self.accent_fg)])
        else:
            self.style.configure(name, font=self.fonts["bold"])

    def _style_tk_widget(self, widget, role):
        try:
            if role == "canvas":
                widget.configure(bg=self.bg, highlightthickness=0)
            elif role == "frame":
                widget.configure(bg=self.bg)
            elif role == "listbox":
                widget.configure(bg=self.surface, fg=self.text, font=self.fonts["body"],
                                 selectbackground=self.accent, selectforeground=self.accent_fg)
            elif role in ("text", "mono"):
                font = self.fonts["mono"] if role == "mono" else self.fonts["body"]
                widget.configure(bg=self.surface, fg=self.text, font=font,
                                 insertbackground=self.text,
                                 selectbackground=self.accent, selectforeground=self.accent_fg)
        except tk.TclError:
            pass


# Singleton, das alle Module importieren
theme = AppTheme()
