# tracker_app.py
import csv
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import config
from database import LocalStorage
from dialogs import ApplicationDialog
from theme import theme

# Hintergrund-Farbtöne je Status (gut lesbar mit dunklem Text)
STATUS_TINTS = {
    "Geplant": "#F3F4F6",
    "Beworben": "#DBEAFE",
    "Gespräch": "#FEF3C7",
    "Zusage": "#D1FAE5",
    "Absage": "#FEE2E2",
}


class TrackerApp(ttk.Frame):
    """Tab zur Verwaltung der eigenen Bewerbungen (Status, Datum, Notizen)."""

    def __init__(self, parent):
        super().__init__(parent)
        loaded = LocalStorage.load_json(config.APPLICATIONS_FILE, default=[])
        self.applications = loaded if isinstance(loaded, list) else []
        self.pack(fill=tk.BOTH, expand=True)
        self._setup_styles()
        self._build_ui()
        self._refresh()

    def _setup_styles(self):
        theme.label_style('Track.Header.TLabel', 'h1')
        theme.label_style('Track.Sub.TLabel', 'sub')
        theme.label_style('Track.Stats.TLabel', 'stats')

    def _build_ui(self):
        root = ttk.Frame(self, padding=15)
        root.pack(fill=tk.BOTH, expand=True)

        header = ttk.Frame(root)
        header.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(header, text="Bewerbungs-Tracker", style='Track.Header.TLabel').pack(side=tk.LEFT)
        ttk.Label(header, text="  – behalte den Überblick über deine Bewerbungen",
                  style='Track.Sub.TLabel').pack(side=tk.LEFT, pady=(6, 0))

        self.lbl_stats = ttk.Label(root, text="", style='Track.Stats.TLabel')
        self.lbl_stats.pack(fill=tk.X, pady=(0, 10))

        # Tabelle
        table_frame = ttk.Frame(root)
        table_frame.pack(fill=tk.BOTH, expand=True)
        cols = ("firma", "stelle", "status", "datum", "ort")
        headings = ("Firma", "Stelle / Position", "Status", "Beworben am", "Ort")
        widths = (190, 220, 90, 110, 150)
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings")
        for col, heading, width in zip(cols, headings, widths):
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=width, anchor=tk.W)
        self.tree.column("status", anchor=tk.CENTER)
        self.tree.column("datum", anchor=tk.CENTER)
        for status, tint in STATUS_TINTS.items():
            self.tree.tag_configure(status, background=tint)

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind("<Double-1>", lambda e: self.handle_edit())

        # Buttons
        btns = ttk.Frame(root, padding="0 12 0 0")
        btns.pack(fill=tk.X)
        ttk.Button(btns, text="Hinzufügen", command=self.handle_add).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btns, text="Bearbeiten", command=self.handle_edit).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btns, text="Löschen", command=self.handle_delete).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btns, text="Als CSV exportieren…", command=self.export_csv).pack(side=tk.RIGHT)

    # --- Helfer --------------------------------------------------------
    def _selected_index(self):
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def _save(self):
        LocalStorage.save_json(config.APPLICATIONS_FILE, self.applications)

    def _refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for idx, app in enumerate(self.applications):
            status = app.get("status", "")
            tags = (status,) if status in STATUS_TINTS else ()
            self.tree.insert("", tk.END, iid=str(idx), tags=tags, values=(
                app.get("company", ""), app.get("position", ""), status,
                app.get("date", ""), app.get("location", ""),
            ))
        self._update_stats()

    def _update_stats(self):
        counts = {s: 0 for s in config.APPLICATION_STATUSES}
        for app in self.applications:
            s = app.get("status", "")
            if s in counts:
                counts[s] += 1
        parts = [f"Gesamt: {len(self.applications)}"]
        parts += [f"{s}: {counts[s]}" for s in config.APPLICATION_STATUSES]
        self.lbl_stats.config(text="     ".join(parts))

    # --- Aktionen ------------------------------------------------------
    def handle_add(self):
        dialog = ApplicationDialog(self, "Bewerbung hinzufügen", config.APPLICATION_STATUSES)
        self.wait_window(dialog)
        if dialog.result:
            self.applications.append(dialog.result)
            self._save()
            self._refresh()

    def handle_edit(self):
        idx = self._selected_index()
        if idx is None:
            messagebox.showinfo("Info", "Bitte zuerst eine Bewerbung auswählen.", parent=self)
            return
        dialog = ApplicationDialog(self, "Bewerbung bearbeiten", config.APPLICATION_STATUSES,
                                   current_data=self.applications[idx])
        self.wait_window(dialog)
        if dialog.result:
            self.applications[idx] = dialog.result
            self._save()
            self._refresh()

    def handle_delete(self):
        idx = self._selected_index()
        if idx is None:
            messagebox.showinfo("Info", "Bitte zuerst eine Bewerbung auswählen.", parent=self)
            return
        app = self.applications[idx]
        name = app.get("company") or app.get("position") or "diesen Eintrag"
        if messagebox.askyesno("Löschen", f"Bewerbung bei „{name}“ wirklich löschen?", parent=self):
            self.applications.pop(idx)
            self._save()
            self._refresh()

    def export_csv(self):
        if not self.applications:
            messagebox.showinfo("Info", "Es sind keine Bewerbungen zum Exportieren vorhanden.", parent=self)
            return
        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV-Datei", "*.csv")], title="Bewerbungen exportieren")
        if not filepath:
            return
        columns = [("company", "Firma"), ("position", "Stelle"), ("status", "Status"),
                   ("date", "Beworben am"), ("location", "Ort"), ("contact", "Ansprechpartner"),
                   ("url", "Link"), ("notes", "Notizen")]
        try:
            # utf-8-sig + ';' -> öffnet sauber in deutschem Excel inkl. Umlaute
            with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow([title for _, title in columns])
                for app in self.applications:
                    writer.writerow([str(app.get(key, "")).replace("\n", " ") for key, _ in columns])
            messagebox.showinfo("Exportiert", "Bewerbungen erfolgreich als CSV exportiert.", parent=self)
        except Exception as e:
            messagebox.showerror("Fehler", f"CSV-Export fehlgeschlagen:\n{e}", parent=self)

    # --- Externe Schnittstelle (z. B. nach E-Mail-Versand) -------------
    def add_from_external(self, prefill=None):
        """Öffnet den Dialog vorbefüllt (z. B. aus dem E-Mail-Tab) und legt die Bewerbung an."""
        dialog = ApplicationDialog(self, "Bewerbung eintragen", config.APPLICATION_STATUSES,
                                   current_data=prefill or {})
        self.wait_window(dialog)
        if dialog.result:
            self.applications.append(dialog.result)
            self._save()
            self._refresh()
            messagebox.showinfo("Eingetragen", "Die Bewerbung wurde im Bewerbungs-Tracker gespeichert.", parent=self)
