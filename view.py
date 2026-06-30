# view.py
import io
import base64
import tkinter as tk
from tkinter import ttk

from theme import theme

# Pillow ist optional. Image wird für Verarbeitung (Skalieren, JPEG) gebraucht,
# ImageTk nur für die Vorschau. Beides wird unabhängig geprüft, damit der
# JPEG-Import auch dann funktioniert, wenn nur PIL.Image verfügbar ist.
try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    from PIL import ImageTk
    IMAGETK_AVAILABLE = True
except ImportError:
    IMAGETK_AVAILABLE = False

# Magic Bytes, die per tk.PhotoImage(data=...) direkt darstellbar sind (PNG/GIF).
_TK_PREVIEWABLE = (b"\x89PNG\r\n\x1a\n", b"GIF87a", b"GIF89a")


class CVView(ttk.Frame):
    PLACEHOLDER_COLOR = "#9CA3AF"
    TEXT_COLOR = "#111827"

    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self._placeholders = {}
        self.photo_data = ""          # aktuelles Foto als base64-String ("" = keins)
        self._photo_preview_img = None  # Referenz halten, sonst GC -> leere Vorschau
        self.pack(fill=tk.BOTH, expand=True)
        self._setup_styles()
        self._build_ui()

    def _setup_styles(self):
        theme.label_style('CV.Header.TLabel', 'head')
        theme.label_style('CV.SubHeader.TLabel', 'subbold')
        theme.button_style('CV.Primary.TButton', primary=True)

    def _build_ui(self):
        main_layout = ttk.Frame(self, padding="15")
        main_layout.pack(fill=tk.BOTH, expand=True)
        
        header_frame = ttk.Frame(main_layout)
        header_frame.pack(fill=tk.X, pady=(0, 15))
        ttk.Label(header_frame, text="CV-Kreator", style="H1.TLabel").pack(side=tk.LEFT)
        ttk.Label(header_frame, text=" - Erstelle deinen professionellen Lebenslauf", style="Sub.TLabel").pack(side=tk.LEFT, pady=(5, 0), padx=(5, 0))
        ttk.Button(header_frame, text="Beispieldaten laden", command=self.controller.handle_load_demo).pack(side=tk.RIGHT, padx=5)

        self.notebook = ttk.Notebook(main_layout)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        self._build_personal_tab()
        self._build_experience_tab()
        self._build_education_tab()
        self._build_skills_tab()
        self._build_export_tab()

    def _build_personal_tab(self):
        tab = ttk.Frame(self.notebook, padding="20")
        self.notebook.add(tab, text="1. Persönliches")
        
        canvas = tk.Canvas(tab, highlightthickness=0)
        theme.track(canvas, "canvas")
        scrollbar = ttk.Scrollbar(tab, orient="vertical", command=canvas.yview)
        scroll_frame = ttk.Frame(canvas, padding="10")
        
        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        ttk.Label(scroll_frame, text="Persönliche Angaben & Kontaktdaten", style="CV.Header.TLabel").pack(anchor=tk.W, pady=(0, 15))
        form_container = ttk.Frame(scroll_frame)
        form_container.pack(fill=tk.X, anchor=tk.W, pady=(0, 20))
        form_frame = ttk.Frame(form_container)
        form_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self._build_photo_section(form_container)
        
        fields = [
            ("name", "Vollständiger Name:", "z.B. Max Mustermann"), ("profession", "Berufsbezeichnung / Fokus:", "z.B. Senior Softwareentwickler"),
            ("email", "E-Mail-Adresse:", "z.B. max.mustermann@mail.de"), ("phone", "Telefonnummer:", "z.B. +49 170 1234567"),
            ("address", "Adresse:", "z.B. Musterstraße 12, 12345 Musterstadt"), ("birthdate", "Geburtsdatum / -ort:", "z.B. 15.05.1990 in Berlin"),
            ("website", "Webseite / LinkedIn:", "z.B. linkedin.com/in/mustermann"),
        ]
        
        self.personal_entries = {}
        for idx, (key, label_text, placeholder) in enumerate(fields):
            ttk.Label(form_frame, text=label_text, style="CV.SubHeader.TLabel").grid(row=idx, column=0, sticky=tk.W, pady=8, padx=(0, 15))
            entry = ttk.Entry(form_frame, width=50)
            entry.grid(row=idx, column=1, sticky=tk.EW, pady=8)
            self._register_placeholder(entry, placeholder)
            self.personal_entries[key] = entry
            
        ttk.Label(scroll_frame, text="Kurzprofil (Über mich)", style="CV.Header.TLabel").pack(anchor=tk.W, pady=(10, 5))
        ttk.Label(scroll_frame, text="Beschreibe kurz deine beruflichen Kernkompetenzen (3-4 Sätze).", style="CV.SubHeader.TLabel").pack(anchor=tk.W, pady=(0, 10))
        
        self.profile_text = tk.Text(scroll_frame, height=6, width=65, wrap=tk.WORD)
        theme.track(self.profile_text, "text")
        self.profile_text.pack(anchor=tk.W, fill=tk.BOTH, expand=True, pady=5)
        self._register_placeholder(self.profile_text, "z.B. Motivierter Softwareentwickler mit über 5 Jahren Erfahrung in Full-Stack-Projekten...", is_text=True)
        form_frame.columnconfigure(1, weight=1)

    def _register_placeholder(self, widget, placeholder, is_text=False):
        """Robustes Placeholder-Verhalten über einen Statusspeicher statt Stringvergleich."""
        self._placeholders[widget] = {"text": placeholder, "is_text": is_text, "active": False}
        widget.bind("<FocusIn>", lambda e, w=widget: self._on_placeholder_focus_in(w))
        widget.bind("<FocusOut>", lambda e, w=widget: self._on_placeholder_focus_out(w))
        self._show_placeholder(widget)

    def _show_placeholder(self, widget):
        info = self._placeholders[widget]
        info["active"] = True
        if info["is_text"]:
            widget.delete("1.0", tk.END)
            widget.insert("1.0", info["text"])
        else:
            widget.delete(0, tk.END)
            widget.insert(0, info["text"])
        widget.configure(foreground=self.PLACEHOLDER_COLOR)

    def _hide_placeholder(self, widget):
        info = self._placeholders[widget]
        info["active"] = False
        if info["is_text"]:
            widget.delete("1.0", tk.END)
        else:
            widget.delete(0, tk.END)
        widget.configure(foreground=self.TEXT_COLOR)

    def _on_placeholder_focus_in(self, widget):
        if self._placeholders[widget]["active"]:
            self._hide_placeholder(widget)

    def _on_placeholder_focus_out(self, widget):
        info = self._placeholders[widget]
        content = widget.get("1.0", tk.END).strip() if info["is_text"] else widget.get().strip()
        if not content:
            self._show_placeholder(widget)

    def _set_widget_value(self, widget, value):
        """Setzt einen echten Wert (oder zeigt den Placeholder, falls leer)."""
        info = self._placeholders[widget]
        if value:
            info["active"] = False
            if info["is_text"]:
                widget.delete("1.0", tk.END)
                widget.insert("1.0", value)
            else:
                widget.delete(0, tk.END)
                widget.insert(0, value)
            widget.configure(foreground=self.TEXT_COLOR)
        else:
            self._show_placeholder(widget)

    def get_personal_data_dict(self):
        data = {}
        for key, entry in self.personal_entries.items():
            info = self._placeholders.get(entry)
            data[key] = "" if (info and info["active"]) else entry.get().strip()
        prof_info = self._placeholders.get(self.profile_text)
        data["profile"] = "" if (prof_info and prof_info["active"]) else self.profile_text.get("1.0", tk.END).strip()
        data["photo"] = self.photo_data
        return data

    def set_personal_data_dict(self, data):
        for key, entry in self.personal_entries.items():
            self._set_widget_value(entry, data.get(key, ""))
        self._set_widget_value(self.profile_text, data.get("profile", ""))
        self.set_photo(data.get("photo", ""))

    # --- Bewerbungsfoto -------------------------------------------------
    def _build_photo_section(self, parent):
        photo_frame = ttk.LabelFrame(parent, text=" Bewerbungsfoto ", padding=10)
        photo_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(15, 0))

        self.photo_preview = ttk.Label(photo_frame, text="(kein Foto)", anchor="center",
                                       width=18, relief="solid", padding=10)
        self.photo_preview.pack(pady=(0, 8))

        ttk.Button(photo_frame, text="Foto auswählen...", command=self.controller.handle_select_photo).pack(fill=tk.X, pady=2)
        self.btn_remove_photo = ttk.Button(photo_frame, text="Foto entfernen",
                                           command=self.controller.handle_remove_photo, state=tk.DISABLED)
        self.btn_remove_photo.pack(fill=tk.X, pady=2)

        if not PIL_AVAILABLE:
            ttk.Label(photo_frame, text="Für JPEG bitte 'Pillow'\ninstallieren:\npip install Pillow",
                      foreground="#B45309", font=("Helvetica", 8), justify="center").pack(pady=(6, 0))
        self._render_photo_preview()

    def photo_filetypes(self):
        if PIL_AVAILABLE:
            return [("Bilddateien", "*.jpg *.jpeg *.png *.gif"), ("Alle Dateien", "*.*")]
        return [("Bilddateien (PNG/GIF)", "*.png *.gif")]

    def load_photo_from_path(self, path):
        """Liest eine Bilddatei und legt sie als base64 ab. Gibt (ok, fehlertext) zurück."""
        try:
            if PIL_AVAILABLE:
                img = Image.open(path)
                if img.mode not in ("RGB", "L"):
                    img = img.convert("RGB")
                img.thumbnail((600, 600))  # Speicher-/Dateigröße begrenzen
                buf = io.BytesIO()
                img.save(buf, format="JPEG", quality=85)
                raw = buf.getvalue()
            else:
                with open(path, "rb") as f:
                    raw = f.read()
            self.photo_data = base64.b64encode(raw).decode("ascii")
            self._render_photo_preview()
            return True, ""
        except Exception as e:
            return False, str(e)

    def set_photo(self, base64_str):
        self.photo_data = base64_str or ""
        self._render_photo_preview()

    def clear_photo(self):
        self.photo_data = ""
        self._render_photo_preview()

    def _render_photo_preview(self):
        if not hasattr(self, "photo_preview"):
            return
        if not self.photo_data:
            self._photo_preview_img = None
            self.photo_preview.config(image="", text="(kein Foto)")
            self.btn_remove_photo.config(state=tk.DISABLED)
            return

        img_obj = None
        try:
            raw = base64.b64decode(self.photo_data)
            if IMAGETK_AVAILABLE:
                pil_img = Image.open(io.BytesIO(raw))
                pil_img.thumbnail((150, 190))
                img_obj = ImageTk.PhotoImage(pil_img)
            elif raw[:8] in _TK_PREVIEWABLE or raw[:6] in _TK_PREVIEWABLE:
                tk_img = tk.PhotoImage(data=self.photo_data)
                factor = max(1, tk_img.width() // 150)
                img_obj = tk_img.subsample(factor, factor)
        except Exception:
            img_obj = None

        self._photo_preview_img = img_obj
        if img_obj is not None:
            self.photo_preview.config(image=img_obj, text="")
        else:
            self.photo_preview.config(image="", text="Foto gesetzt\n(Vorschau n. v.)")
        self.btn_remove_photo.config(state=tk.NORMAL)

    def _create_treeview_tab(self, tab, title, desc, cols, headings, add_cmd, edit_cmd, del_cmd):
        ttk.Label(tab, text=title, style="CV.Header.TLabel").pack(anchor=tk.W, pady=(0, 5))
        ttk.Label(tab, text=desc, style="CV.SubHeader.TLabel").pack(anchor=tk.W, pady=(0, 15))
        
        tree = ttk.Treeview(tab, columns=cols, show="headings", height=10)
        for col, heading in zip(cols, headings):
            tree.heading(col, text=heading)
            tree.column(col, width=180 if col != "desc" else 250, anchor=tk.W)
        
        scrollbar = ttk.Scrollbar(tab, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, before=tree)
        
        btn_frame = ttk.Frame(tab, padding="10 10 0 0")
        btn_frame.pack(fill=tk.X, side=tk.BOTTOM)
        ttk.Button(btn_frame, text="Hinzufügen", command=add_cmd).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Bearbeiten", command=edit_cmd).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Löschen", command=del_cmd).pack(side=tk.LEFT, padx=5)
        return tree

    def _build_experience_tab(self):
        tab = ttk.Frame(self.notebook, padding="20")
        self.notebook.add(tab, text="2. Berufserfahrung")
        cols = ("role", "company", "period", "desc")
        headings = ("Position / Rolle", "Arbeitgeber / Ort", "Zeitraum", "Beschreibung / Aufgaben")
        self.exp_tree = self._create_treeview_tab(tab, "Berufliche Laufbahn verwalten", "Füge hier deine bisherigen Arbeitsstationen hinzu.", cols, headings, 
                                  self.controller.handle_add_exp, self.controller.handle_edit_exp, self.controller.handle_delete_exp)

    def _build_education_tab(self):
        tab = ttk.Frame(self.notebook, padding="20")
        self.notebook.add(tab, text="3. Ausbildung")
        cols = ("degree", "institution", "period", "desc")
        headings = ("Abschluss / Fachrichtung", "Institut / Schule", "Zeitraum", "Details")
        self.edu_tree = self._create_treeview_tab(tab, "Ausbildung & Qualifikationen verwalten", "Füge hier Schule, Studium, Ausbildung hinzu.", cols, headings,
                                  self.controller.handle_add_edu, self.controller.handle_edit_edu, self.controller.handle_delete_edu)

    def update_treeview(self, tree, data_list, key_mapping):
        for item in tree.get_children(): tree.delete(item)
        for idx, item in enumerate(data_list):
            short_desc = item.get("desc", "").replace('\n', ' ')
            if len(short_desc) > 50: short_desc = short_desc[:47] + "..."
            values = (item.get(key_mapping[0], ""), item.get(key_mapping[1], ""), item.get("period", ""), short_desc)
            tree.insert("", tk.END, iid=str(idx), values=values)

    def get_selected_index(self, tree):
        selected = tree.selection()
        return int(selected[0]) if selected else None

    def _build_skills_tab(self):
        tab = ttk.Frame(self.notebook, padding="20")
        self.notebook.add(tab, text="4. Fähigkeiten & Sprachen")
        main_grid = ttk.Frame(tab)
        main_grid.pack(fill=tk.BOTH, expand=True)
        main_grid.columnconfigure(0, weight=1, uniform="group1")
        main_grid.columnconfigure(1, weight=1, uniform="group1")
        
        sf = ttk.LabelFrame(main_grid, text=" Fähigkeiten / Kompetenzen ", padding="15")
        sf.grid(row=0, column=0, sticky=tk.NSEW, padx=(0, 10))
        ttk.Label(sf, text="Z.B. Programmiersprachen, Software, Soft Skills.", style="CV.SubHeader.TLabel").pack(anchor=tk.W, pady=(0, 10))
        self.skills_listbox = tk.Listbox(sf, height=12)
        theme.track(self.skills_listbox, "listbox")
        self.skills_listbox.pack(fill=tk.BOTH, expand=True, pady=5)
        sbf = ttk.Frame(sf)
        sbf.pack(fill=tk.X, pady=(5, 0))
        ttk.Button(sbf, text="Hinzufügen", command=self.controller.handle_add_skill).pack(side=tk.LEFT, padx=2)
        ttk.Button(sbf, text="Bearbeiten", command=self.controller.handle_edit_skill).pack(side=tk.LEFT, padx=2)
        ttk.Button(sbf, text="Löschen", command=self.controller.handle_delete_skill).pack(side=tk.LEFT, padx=2)
        
        lf = ttk.LabelFrame(main_grid, text=" Fremdsprachen ", padding="15")
        lf.grid(row=0, column=1, sticky=tk.NSEW, padx=(10, 0))
        ttk.Label(lf, text="Trage deine Sprachkenntnisse ein.", style="CV.SubHeader.TLabel").pack(anchor=tk.W, pady=(0, 10))
        self.lang_listbox = tk.Listbox(lf, height=12)
        theme.track(self.lang_listbox, "listbox")
        self.lang_listbox.pack(fill=tk.BOTH, expand=True, pady=5)
        lbf = ttk.Frame(lf)
        lbf.pack(fill=tk.X, pady=(5, 0))
        ttk.Button(lbf, text="Hinzufügen", command=self.controller.handle_add_lang).pack(side=tk.LEFT, padx=2)
        ttk.Button(lbf, text="Bearbeiten", command=self.controller.handle_edit_lang).pack(side=tk.LEFT, padx=2)
        ttk.Button(lbf, text="Löschen", command=self.controller.handle_delete_lang).pack(side=tk.LEFT, padx=2)

    def update_listbox(self, listbox, data_list):
        listbox.delete(0, tk.END)
        for item in data_list: listbox.insert(tk.END, f"{item['name']} — {item['level']}")

    def get_selected_list_index(self, listbox):
        selected = listbox.curselection()
        return selected[0] if selected else None

    def _build_export_tab(self):
        tab = ttk.Frame(self.notebook, padding="20")
        self.notebook.add(tab, text="5. Export")
        
        df = ttk.LabelFrame(tab, text=" Entwurf sichern ", padding="20")
        df.pack(fill=tk.X, pady=(0, 20))
        ttk.Label(df, text="Du kannst alle deine hier eingetragenen Daten in einer Datei abspeichern.").pack(anchor=tk.W, pady=(0, 10))
        bdf = ttk.Frame(df)
        bdf.pack(fill=tk.X)
        ttk.Button(bdf, text="Entwurf speichern (JSON)...", command=self.controller.handle_save_draft).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(bdf, text="Entwurf laden...", command=self.controller.handle_load_draft).pack(side=tk.LEFT)

        ef = ttk.LabelFrame(tab, text=" Lebenslauf exportieren ", padding="20")
        ef.pack(fill=tk.X, pady=(0, 20))
        ttk.Label(ef, text="Exportiere deinen fertigen Lebenslauf als PDF (empfohlen) oder als Markdown.").pack(anchor=tk.W, pady=(0, 12))
        ttk.Button(ef, text="ALS PDF EXPORTIEREN", style="CV.Primary.TButton", command=self.controller.handle_export_pdf).pack(fill=tk.X, ipady=10, pady=(0, 8))
        ttk.Button(ef, text="Als Markdown exportieren", command=self.controller.handle_export).pack(fill=tk.X)