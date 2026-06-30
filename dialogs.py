# dialogs.py
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

from theme import theme

class EntryDialog(tk.Toplevel):
    def __init__(self, parent, title, fields, current_data=None):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.fields = fields
        self.result = None
        
        main_frame = ttk.Frame(self, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        self.entries = {}
        
        for idx, (key, label, field_type) in enumerate(fields):
            lbl = ttk.Label(main_frame, text=label)
            lbl.grid(row=idx, column=0, sticky=tk.W, pady=5, padx=(0, 10))
            if field_type == "text":
                entry = ttk.Entry(main_frame, width=40)
                if current_data and key in current_data: entry.insert(0, current_data[key])
                entry.grid(row=idx, column=1, sticky=tk.EW, pady=5)
                self.entries[key] = entry
            elif field_type == "textarea":
                txt_frame = ttk.Frame(main_frame)
                txt_frame.grid(row=idx, column=1, sticky=tk.EW, pady=5)
                txt = tk.Text(txt_frame, width=30, height=5, wrap=tk.WORD, font=theme.body,
                              bg=theme.surface, fg=theme.text, insertbackground=theme.text)
                scrollbar = ttk.Scrollbar(txt_frame, orient="vertical", command=txt.yview)
                txt.configure(yscrollcommand=scrollbar.set)
                txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
                scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
                if current_data and key in current_data: txt.insert(1.0, current_data[key])
                self.entries[key] = txt

        btn_frame = ttk.Frame(main_frame, padding="10 10 0 0")
        btn_frame.grid(row=len(fields), column=0, columnspan=2, sticky=tk.E)
        ttk.Button(btn_frame, text="Abbrechen", command=self.destroy).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Speichern", command=self.save).pack(side=tk.RIGHT, padx=5)
        self.center_window()

    def center_window(self):
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (self.winfo_width() // 2)
        y = (self.winfo_screenheight() // 2) - (self.winfo_height() // 2)
        self.geometry(f'+{x}+{y}')

    def save(self):
        self.result = {}
        for key, _, field_type in self.fields:
            if field_type == "text": self.result[key] = self.entries[key].get().strip()
            elif field_type == "textarea": self.result[key] = self.entries[key].get("1.0", tk.END).strip()
        if not any(self.result.values()):
            messagebox.showwarning("Warnung", "Bitte füllen Sie mindestens ein Feld aus.", parent=self)
            return
        self.destroy()

class SkillLanguageDialog(tk.Toplevel):
    def __init__(self, parent, title, name_label, current_data=None, is_lang=False):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.result = None
        
        main_frame = ttk.Frame(self, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text=name_label).grid(row=0, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.name_entry = ttk.Entry(main_frame, width=30)
        self.name_entry.grid(row=0, column=1, sticky=tk.EW, pady=5)
        if current_data: self.name_entry.insert(0, current_data["name"])
            
        ttk.Label(main_frame, text="Niveau / Kenntnisgrad:").grid(row=1, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        levels = ["A1 (Anfänger)", "A2 (Grundkenntnisse)", "B1 (Fortgeschrittene)", "B2 (Fließend)", "C1 (Fachkundig)", "C2 (Muttersprachlich)"] if is_lang else ["Grundkenntnisse", "Gut", "Sehr Gut", "Hervorragend", "Experte"]
        self.level_cb = ttk.Combobox(main_frame, values=levels, state="readonly", width=28)
        self.level_cb.grid(row=1, column=1, sticky=tk.EW, pady=5)
        
        if current_data: self.level_cb.set(current_data["level"])
        else: self.level_cb.current(2)

        btn_frame = ttk.Frame(main_frame, padding="10 10 0 0")
        btn_frame.grid(row=2, column=0, columnspan=2, sticky=tk.E)
        ttk.Button(btn_frame, text="Abbrechen", command=self.destroy).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Speichern", command=self.save).pack(side=tk.RIGHT, padx=5)
        self.center_window()

    def center_window(self):
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (self.winfo_width() // 2)
        y = (self.winfo_screenheight() // 2) - (self.winfo_height() // 2)
        self.geometry(f'+{x}+{y}')

    def save(self):
        name = self.name_entry.get().strip()
        level = self.level_cb.get()
        if not name:
            messagebox.showwarning("Warnung", "Bitte geben Sie eine Bezeichnung ein.", parent=self)
            return
        self.result = {"name": name, "level": level}
        self.destroy()

class ApplicationDialog(tk.Toplevel):
    """Dialog zum Anlegen/Bearbeiten einer Bewerbung im Bewerbungs-Tracker."""

    def __init__(self, parent, title, statuses, current_data=None):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.result = None
        cd = current_data or {}

        main = ttk.Frame(self, padding="20")
        main.pack(fill=tk.BOTH, expand=True)
        main.columnconfigure(1, weight=1)

        self.entries = {}
        text_fields = [
            ("company", "Firma: *"), ("position", "Stelle / Position: *"),
            ("date", "Beworben am:"), ("location", "Ort:"),
            ("contact", "Ansprechpartner:"), ("url", "Link / Stellen-URL:"),
        ]
        row = 0
        # Firma + Stelle (Reihen 0,1)
        for key, label in text_fields[:2]:
            ttk.Label(main, text=label).grid(row=row, column=0, sticky=tk.W, pady=5, padx=(0, 10))
            ent = ttk.Entry(main, width=40)
            ent.grid(row=row, column=1, sticky=tk.EW, pady=5)
            if cd.get(key):
                ent.insert(0, cd[key])
            self.entries[key] = ent
            row += 1

        # Status (Combobox)
        ttk.Label(main, text="Status:").grid(row=row, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.status_cb = ttk.Combobox(main, values=statuses, state="readonly", width=38)
        self.status_cb.grid(row=row, column=1, sticky=tk.EW, pady=5)
        if cd.get("status") in statuses:
            self.status_cb.set(cd["status"])
        else:
            self.status_cb.set(statuses[1] if len(statuses) > 1 else statuses[0])  # Standard: "Beworben"
        row += 1

        # Restliche Textfelder (Datum/Ort/Kontakt/URL)
        for key, label in text_fields[2:]:
            ttk.Label(main, text=label).grid(row=row, column=0, sticky=tk.W, pady=5, padx=(0, 10))
            ent = ttk.Entry(main, width=40)
            ent.grid(row=row, column=1, sticky=tk.EW, pady=5)
            if cd.get(key):
                ent.insert(0, cd[key])
            elif key == "date":
                ent.insert(0, date.today().strftime("%d.%m.%Y"))  # Standard: heute
            self.entries[key] = ent
            row += 1

        # Notizen (mehrzeilig)
        ttk.Label(main, text="Notizen:").grid(row=row, column=0, sticky=tk.NW, pady=5, padx=(0, 10))
        notes_frame = ttk.Frame(main)
        notes_frame.grid(row=row, column=1, sticky=tk.EW, pady=5)
        self.notes_text = tk.Text(notes_frame, width=30, height=4, wrap=tk.WORD, font=theme.body,
                                  bg=theme.surface, fg=theme.text, insertbackground=theme.text)
        notes_scroll = ttk.Scrollbar(notes_frame, orient="vertical", command=self.notes_text.yview)
        self.notes_text.configure(yscrollcommand=notes_scroll.set)
        self.notes_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        notes_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        if cd.get("notes"):
            self.notes_text.insert("1.0", cd["notes"])
        row += 1

        btns = ttk.Frame(main, padding="10 10 0 0")
        btns.grid(row=row, column=0, columnspan=2, sticky=tk.E)
        ttk.Button(btns, text="Abbrechen", command=self.destroy).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btns, text="Speichern", command=self.save).pack(side=tk.RIGHT, padx=5)
        self.center_window()

    def center_window(self):
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (self.winfo_width() // 2)
        y = (self.winfo_screenheight() // 2) - (self.winfo_height() // 2)
        self.geometry(f'+{x}+{y}')

    def save(self):
        result = {key: ent.get().strip() for key, ent in self.entries.items()}
        result["status"] = self.status_cb.get()
        result["notes"] = self.notes_text.get("1.0", tk.END).strip()
        if not result["company"] and not result["position"]:
            messagebox.showwarning("Warnung", "Bitte mindestens Firma oder Stelle angeben.", parent=self)
            return
        self.result = result
        self.destroy()
