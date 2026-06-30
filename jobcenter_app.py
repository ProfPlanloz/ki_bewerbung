# jobcenter_app.py
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import webbrowser

import config
from database import CacheDB, LocalStorage
from services import JobcenterAPI, AIGenerator
from theme import theme


def safe_after(widget, func, *args):
    """Plant einen Callback im Main-Thread – aber nur, wenn das Widget noch existiert.

    Schützt vor TclError, falls das Fenster geschlossen wird, während ein
    Hintergrund-Thread noch auf eine Antwort wartet.
    """
    try:
        if widget.winfo_exists():
            widget.after(0, func, *args)
    except tk.TclError:
        pass

class AIDialog(tk.Toplevel):
    def __init__(self, parent, job_details):
        super().__init__(parent)
        self.title("🤖 KI-Bewerbungsgenerator")
        self.geometry("900x650")
        self.minsize(800, 500)
        self.job_details = job_details
        self.api_keys = LocalStorage.load_json(config.API_KEYS_FILE)
        self.create_widgets()
        
        profile_text = LocalStorage.load_text(config.USER_PROFILE_FILE)
        self.text_profile.insert(tk.END, profile_text)
        self.update_provider_ui()

    def create_widgets(self):
        settings_frame = ttk.LabelFrame(self, text=" KI-Einstellungen ", padding=10)
        settings_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(settings_frame, text="Anbieter:").grid(row=0, column=0, sticky="w", padx=5, pady=2)
        self.combo_provider = ttk.Combobox(settings_frame, values=["Ollama (Lokal)", "OpenAI", "Anthropic", "Google Gemini"], state="readonly", width=20)
        self.combo_provider.grid(row=0, column=1, sticky="w", padx=5, pady=2)
        self.combo_provider.set("Ollama (Lokal)")
        self.combo_provider.bind("<<ComboboxSelected>>", self.on_provider_change)
        
        ttk.Label(settings_frame, text="Modell:").grid(row=0, column=2, sticky="w", padx=5, pady=2)
        self.combo_model = ttk.Combobox(settings_frame, width=25)
        self.combo_model.grid(row=0, column=3, sticky="w", padx=5, pady=2)
        
        self.btn_refresh_models = ttk.Button(settings_frame, text="🔄 Modelle laden", command=self.load_models)
        self.btn_refresh_models.grid(row=0, column=4, sticky="w", padx=5, pady=2)
        
        self.lbl_api_key = ttk.Label(settings_frame, text="API Key:")
        self.lbl_api_key.grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.entry_api_key = ttk.Entry(settings_frame, width=50, show="*")
        self.entry_api_key.grid(row=1, column=1, columnspan=3, sticky="w", padx=5, pady=5)
        
        ttk.Label(settings_frame, text="Tonalität:").grid(row=2, column=0, sticky="w", padx=5, pady=2)
        self.combo_tonality = ttk.Combobox(settings_frame, values=[
            "Klassisch & Formell (Sehr höflich, professionell, konservativ)",
            "Modern & Authentisch (Zeitgemäß, natürlich, selbstbewusst)",
            "Kreativ & Mutig (Auffällig, originell, out-of-the-box)",
            "Kurz & Prägnant (Fokussiert, direkt auf den Punkt ohne Floskeln)"
        ], state="readonly", width=50)
        self.combo_tonality.grid(row=2, column=1, columnspan=3, sticky="w", padx=5, pady=2)
        self.combo_tonality.set("Modern & Authentisch (Zeitgemäß, natürlich, selbstbewusst)")
        
        paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        profile_frame = ttk.LabelFrame(paned, text=" Mein Profil / Lebenslauf (Stichpunkte) ", padding=5)
        paned.add(profile_frame, weight=1)
        self.text_profile = scrolledtext.ScrolledText(profile_frame, wrap=tk.WORD)
        theme.track(self.text_profile, "text")
        self.text_profile.pack(fill=tk.BOTH, expand=True)
        
        letter_frame = ttk.LabelFrame(paned, text=" Generiertes Anschreiben ", padding=5)
        paned.add(letter_frame, weight=2)
        self.text_letter = scrolledtext.ScrolledText(letter_frame, wrap=tk.WORD)
        theme.track(self.text_letter, "text")
        self.text_letter.pack(fill=tk.BOTH, expand=True)
        
        btn_frame = ttk.Frame(self, padding=10)
        btn_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        self.btn_generate = ttk.Button(btn_frame, text="✨ Anschreiben generieren", command=self.generate_letter)
        self.btn_generate.pack(side=tk.RIGHT, padx=5)
        self.lbl_status = ttk.Label(btn_frame, text="Bereit", foreground="gray")
        self.lbl_status.pack(side=tk.LEFT, padx=5)

    def on_provider_change(self, event=None):
        self.update_provider_ui()
        
    def update_provider_ui(self):
        provider = self.combo_provider.get()
        self.entry_api_key.delete(0, tk.END)
        # "Modelle laden" ist jetzt für alle Anbieter verfügbar (nicht nur Ollama).
        self.btn_refresh_models.config(state=tk.NORMAL)

        if provider == "Ollama (Lokal)":
            self.lbl_api_key.grid_remove()
            self.entry_api_key.grid_remove()
            self.load_models()
        else:
            self.lbl_api_key.grid()
            self.entry_api_key.grid()
            self.entry_api_key.insert(0, self.api_keys.get(provider, ""))
            # Fallback-Liste aus der Config; per "Modelle laden" live aktualisierbar,
            # Feld bleibt zudem frei editierbar.
            self._set_model_values(config.AI_MODELS.get(provider, []))

    def _set_model_values(self, models):
        self.combo_model['values'] = models
        if models:
            self.combo_model.set(models[0])

    def load_models(self):
        provider = self.combo_provider.get()
        api_key = self.entry_api_key.get().strip()

        if provider != "Ollama (Lokal)" and not api_key:
            messagebox.showinfo(
                "API Key nötig",
                f"Bitte zuerst einen API Key für {provider} eingeben, "
                "um die aktuelle Modell-Liste vom Anbieter zu laden.", parent=self)
            return

        self.btn_refresh_models.config(state=tk.DISABLED)
        self.lbl_status.config(text="Lade Modelle...", foreground="blue")

        def fetch():
            if provider == "Ollama (Lokal)":
                models = AIGenerator.fetch_ollama_models()
            else:
                models = AIGenerator.fetch_models(provider, api_key)
            safe_after(self, self._on_models_loaded, provider, models)
        threading.Thread(target=fetch, daemon=True).start()

    def _on_models_loaded(self, provider, models):
        self.btn_refresh_models.config(state=tk.NORMAL)
        if models:
            self._set_model_values(models)
            self.lbl_status.config(text=f"{len(models)} Modell(e) geladen", foreground="green")
            return
        # Keine Modelle erhalten -> verständlicher Hinweis + Standardliste als Rückfall
        if provider == "Ollama (Lokal)":
            self.lbl_status.config(text="Ollama nicht erreichbar (läuft 'ollama serve'?)", foreground="red")
        else:
            self._set_model_values(config.AI_MODELS.get(provider, []))
            self.lbl_status.config(text="Modelle nicht ladbar – Standardliste aktiv", foreground="red")

    def generate_letter(self):
        provider = self.combo_provider.get()
        model = self.combo_model.get().split(" ")[0]
        api_key = self.entry_api_key.get().strip()
        profile = self.text_profile.get("1.0", tk.END).strip()
        
        if not profile:
            messagebox.showwarning("Fehlende Daten", "Bitte gib deinen Lebenslauf / dein Profil ein.", parent=self)
            return
        if provider != "Ollama (Lokal)" and not api_key:
            messagebox.showwarning("Fehlender API Key", f"Bitte gib einen API Key für {provider} ein.", parent=self)
            return

        LocalStorage.save_text(config.USER_PROFILE_FILE, profile)
        if provider != "Ollama (Lokal)":
            self.api_keys[provider] = api_key
            LocalStorage.save_json(config.API_KEYS_FILE, self.api_keys)

        self.btn_generate.config(state=tk.DISABLED)
        self.text_letter.delete("1.0", tk.END)
        self.text_letter.insert(tk.END, "Generiere Anschreiben... Bitte warten...")
        self.lbl_status.config(text="KI generiert Anschreiben...", foreground="blue")
        
        job_title = self.job_details.get('titel', 'Unbekannte Stelle')
        company = self.job_details.get('arbeitgeber', 'Unbekanntes Unternehmen')
        desc = self.job_details.get('stellenbeschreibung', '')
        tonality = self.combo_tonality.get()
        
        prompt = config.AI_PROMPT_TEMPLATE.format(
            job_title=job_title, company=company, desc=desc[:1500], profile=profile, tonality=tonality
        )
        
        def call_ai():
            try:
                result_text = AIGenerator.generate_letter(provider, model, api_key, prompt)
                safe_after(self, self._finalize_generation, result_text, True)
            except Exception as e:
                safe_after(self, self._finalize_generation, f"Generierung fehlgeschlagen:\n\n{e}", False)

        threading.Thread(target=call_ai, daemon=True).start()

    def _finalize_generation(self, text, success=True):
        self.text_letter.delete("1.0", tk.END)
        self.text_letter.insert(tk.END, text)
        self.btn_generate.config(state=tk.NORMAL)
        if success:
            self.lbl_status.config(text="Anschreiben erfolgreich generiert", foreground="green")
        else:
            self.lbl_status.config(text="Fehler bei der Generierung", foreground="red")

class JobcenterSearchApp(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.pack(fill=tk.BOTH, expand=True)
        self.cache_db = CacheDB()
        self.job_api = JobcenterAPI(self.cache_db)
        
        self.current_page = 1
        self.page_size = 20
        self.search_results = []
        self.total_results = 0
        self.favorites = LocalStorage.load_json(config.FAVORITES_FILE)
        self.current_selected_job = None
        self.current_job_full_details = {}
        
        self.setup_styles()
        self.configure(style="JC.TFrame")
        self.create_widgets()
        self.update_fav_tree()

    def setup_styles(self):
        # Status-Farbe (Akzent) bleibt für die "Suche läuft..."-Meldung erhalten
        self.primary_color, self.secondary_color, self.accent_color, self.text_color = "#003366", "#e6ecf2", "#e08b00", "#333333"
        theme.frame_style("JC.TFrame")
        theme.label_style("JC.Header.TLabel", "h2")
        theme.label_style("JC.Title.TLabel", "h1")
        theme.button_style("JC.Search.TButton", primary=True)
        theme.button_style("JC.Action.TButton", primary=False)
        theme.button_style("JC.AI.TButton", primary=True)

    def create_widgets(self):
        title_frame = tk.Frame(self, height=60, bd=0)
        theme.track(title_frame, "frame")
        title_frame.pack(fill=tk.X, side=tk.TOP)
        title_frame.pack_propagate(False)
        ttk.Label(title_frame, text="  Bundesagentur für Arbeit – Jobsuche API", style="JC.Title.TLabel").pack(side=tk.LEFT, fill=tk.Y, padx=10)
        
        search_frame = ttk.LabelFrame(self, text=" Suchfilter ", padding=12)
        search_frame.pack(fill=tk.X, padx=15, pady=10)
        
        ttk.Label(search_frame, text="Was:").grid(row=0, column=0, sticky="w", padx=5)
        self.entry_was = ttk.Entry(search_frame)
        self.entry_was.grid(row=1, column=0, sticky="ew", padx=5)
        self.entry_was.insert(0, "Python")
        
        ttk.Label(search_frame, text="Wo:").grid(row=0, column=1, sticky="w", padx=5)
        self.entry_wo = ttk.Entry(search_frame)
        self.entry_wo.grid(row=1, column=1, sticky="ew", padx=5)
        self.entry_wo.insert(0, "Berlin")
        
        ttk.Label(search_frame, text="Umkreis (km):").grid(row=0, column=2, sticky="w", padx=5)
        self.combo_umkreis = ttk.Combobox(search_frame, values=["0", "10", "15", "20", "50", "100", "200"], state="readonly")
        self.combo_umkreis.grid(row=1, column=2, sticky="ew", padx=5)
        self.combo_umkreis.set("20")
        
        ttk.Label(search_frame, text="Art:").grid(row=0, column=3, sticky="w", padx=5)
        self.combo_art = ttk.Combobox(search_frame, values=["Arbeit", "Ausbildung", "Praktikum/Trainee", "Selbstständigkeit"], state="readonly")
        self.combo_art.grid(row=1, column=3, sticky="ew", padx=5)
        self.combo_art.set("Arbeit")
        
        self.btn_search = ttk.Button(search_frame, text="🔍 Suchen", style="JC.Search.TButton", command=self.trigger_search)
        self.btn_search.grid(row=1, column=4, sticky="ew", padx=5)
        
        main_paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=15, pady=5)
        
        self.notebook = ttk.Notebook(main_paned)
        main_paned.add(self.notebook, weight=3)
        
        search_tab = ttk.Frame(self.notebook)
        self.notebook.add(search_tab, text="🔍 Suchergebnisse")
        self.search_tree = self._create_tree(search_tab)
        self.search_tree.bind("<<TreeviewSelect>>", lambda e: self.on_job_selected(e, source="search"))
        
        fav_tab = ttk.Frame(self.notebook)
        self.notebook.add(fav_tab, text="⭐ Merkliste")
        self.fav_tree = self._create_tree(fav_tab)
        self.fav_tree.bind("<<TreeviewSelect>>", lambda e: self.on_job_selected(e, source="fav"))
        
        self.detail_frame = ttk.Frame(main_paned, padding=5)
        main_paned.add(self.detail_frame, weight=2)
        ttk.Label(self.detail_frame, text="Stellenbeschreibung:", style="JC.Header.TLabel").pack(fill=tk.X, pady=5)
        self.detail_text = scrolledtext.ScrolledText(self.detail_frame, wrap=tk.WORD)
        theme.track(self.detail_text, "text")
        self.detail_text.pack(fill=tk.BOTH, expand=True)
        self.detail_text.config(state=tk.DISABLED)
        
        action_frame = ttk.Frame(self.detail_frame)
        action_frame.pack(fill=tk.X, pady=10)
        self.btn_fav = ttk.Button(action_frame, text="⭐ Auf Merkliste", style="JC.Action.TButton", command=self.toggle_favorite, state=tk.DISABLED)
        self.btn_fav.pack(side=tk.LEFT, padx=5)
        self.btn_ai = ttk.Button(action_frame, text="🤖 KI-Bewerbung", style="JC.AI.TButton", command=self.open_ai_dialog, state=tk.DISABLED)
        self.btn_ai.pack(side=tk.LEFT, padx=5)
        self.btn_browser = ttk.Button(action_frame, text="🌐 Browser", style="JC.Action.TButton", command=self.open_in_browser, state=tk.DISABLED)
        self.btn_browser.pack(side=tk.RIGHT, padx=5)
        
        footer_frame = ttk.Frame(self, padding=8)
        footer_frame.pack(fill=tk.X, side=tk.BOTTOM)
        self.btn_prev = ttk.Button(footer_frame, text="◀ Vorherige", command=self.prev_page, state=tk.DISABLED)
        self.btn_prev.pack(side=tk.LEFT, padx=5)
        self.lbl_page_info = ttk.Label(footer_frame, text="Seite 1 / 1 (0 Ergebnisse)")
        self.lbl_page_info.pack(side=tk.LEFT, padx=15)
        self.btn_next = ttk.Button(footer_frame, text="Nächste ▶", command=self.next_page, state=tk.DISABLED)
        self.btn_next.pack(side=tk.LEFT, padx=5)
        self.lbl_status = ttk.Label(footer_frame, text="Bereit für die Suche", foreground="gray")
        self.lbl_status.pack(side=tk.RIGHT, padx=10)

    def _create_tree(self, parent):
        columns = ("fav", "Titel", "Arbeitgeber", "Ort", "Datum")
        tree = ttk.Treeview(parent, columns=columns, show="headings")
        headings = {"fav": "★", "Titel": "Titel", "Arbeitgeber": "Arbeitgeber", "Ort": "Ort", "Datum": "Datum"}
        for col in columns: tree.heading(col, text=headings[col], anchor="w")
        tree.column("fav", width=34, minwidth=34, anchor="center", stretch=False)
        tree.column("Titel", width=250); tree.column("Datum", width=90, anchor="center")
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        return tree

    def trigger_search(self):
        self.current_page = 1
        self.notebook.select(0)
        self.start_background_search()

    def start_background_search(self):
        self.btn_search.config(state=tk.DISABLED)
        self.lbl_status.config(text="Suche läuft...", foreground=self.accent_color)
        art_map = {"Arbeit": "1", "Ausbildung": "2", "Praktikum/Trainee": "4", "Selbstständigkeit": "34"}
        args = (self.entry_was.get().strip(), self.entry_wo.get().strip(), self.combo_umkreis.get(), art_map.get(self.combo_art.get(), "1"), self.current_page, self.page_size)
        
        def _bg_search():
            try:
                data, from_cache = self.job_api.search_jobs(*args)
                safe_after(self, self.update_ui_with_results, data, from_cache)
            except Exception as e:
                safe_after(self, self.show_error, str(e))
        threading.Thread(target=_bg_search, daemon=True).start()

    def update_ui_with_results(self, data, from_cache):
        self.search_results = data.get("stellenangebote", [])
        self.total_results = data.get("maxErgebnisse", len(self.search_results))
        for row in self.search_tree.get_children(): self.search_tree.delete(row)
            
        for index, job in enumerate(self.search_results):
            ort = f"{job.get('arbeitsort', {}).get('plz', '')} {job.get('arbeitsort', {}).get('ort', 'Unbekannt')}".strip()
            star = "⭐" if job.get("refnr") in self.favorites else ""
            self.search_tree.insert("", tk.END, iid=str(index), values=(
                star, job.get("titel", "Kein Titel"), job.get("arbeitgeber", "Anonym"), ort, job.get("aktuelleVeroeffentlichungsdatum", "")
            ))
            
        total_pages = max(1, (self.total_results + self.page_size - 1) // self.page_size)
        self.lbl_page_info.config(text=f"Seite {self.current_page} / {total_pages} ({self.total_results} Treffer)")
        self.btn_prev.config(state=tk.NORMAL if self.current_page > 1 else tk.DISABLED)
        self.btn_next.config(state=tk.NORMAL if self.current_page < total_pages else tk.DISABLED)
        self.btn_search.config(state=tk.NORMAL)
        
        msg = "Suche (aus DB Cache geladen)" if from_cache else "Suche erfolgreich (API)"
        self.lbl_status.config(text=msg, foreground="#008800" if from_cache else "green")
        
        if not self.search_results:
            self.lbl_status.config(text="Keine Treffer gefunden", foreground="red")
            self.show_details_text("Es wurden leider keine passenden Stellenangebote gefunden.")

    def on_job_selected(self, event, source):
        tree = self.search_tree if source == "search" else self.fav_tree
        selection = tree.selection()
        if not selection: return
        
        if source == "search": self.current_selected_job = self.search_results[int(selection[0])]
        else: self.current_selected_job = self.favorites.get(selection[0])
            
        refnr = self.current_selected_job.get("refnr")
        self.btn_browser.config(state=tk.NORMAL)
        self.btn_fav.config(state=tk.NORMAL)
        self.btn_ai.config(state=tk.DISABLED)
        self.btn_fav.config(text="❌ Von Merkliste entfernen" if refnr in self.favorites else "⭐ Auf Merkliste")
        
        if refnr:
            self.show_details_text("Lade detaillierte Stellenbeschreibung...")
            def _bg_details():
                try:
                    details, from_cache = self.job_api.get_job_details(refnr)
                    safe_after(self, self.display_job_details, details, from_cache)
                except Exception:
                    safe_after(self, self.display_fallback_details, self.current_selected_job)
            threading.Thread(target=_bg_details, daemon=True).start()

    def display_job_details(self, details, from_cache):
        self.current_job_full_details = details
        self.btn_ai.config(state=tk.NORMAL)
        ort = f"{details.get('arbeitsort', {}).get('strasse', '')} {details.get('arbeitsort', {}).get('plz', '')} {details.get('arbeitsort', {}).get('ort', '')}"
        text = (f"💼 {details.get('titel', 'Ohne Titel')}\n"
                f"🏢 Arbeitgeber: {details.get('arbeitgeber', 'Anonym')}\n"
                f"📍 Arbeitsort: {ort.strip()}\n\n"
                f"--- STELLENBESCHREIBUNG ---\n{details.get('stellenbeschreibung', 'Keine Beschreibung.')}")
        self.show_details_text(text)
        self.lbl_status.config(text="Details geladen", foreground="#008800" if from_cache else "green")

    def display_fallback_details(self, job):
        self.current_job_full_details = job
        self.btn_ai.config(state=tk.NORMAL)
        self.show_details_text(f"💼 {job.get('titel', 'Kein Titel')}\n🏢 Arbeitgeber: {job.get('arbeitgeber')}\n\nHinweis: Detailbeschreibung konnte nicht geladen werden.")

    def show_details_text(self, text):
        self.detail_text.config(state=tk.NORMAL)
        self.detail_text.delete("1.0", tk.END)
        self.detail_text.insert(tk.END, text)
        self.detail_text.config(state=tk.DISABLED)

    def toggle_favorite(self):
        if not self.current_selected_job: return
        refnr = self.current_selected_job.get("refnr")
        if refnr in self.favorites:
            del self.favorites[refnr]
            self.btn_fav.config(text="⭐ Auf Merkliste")
        else:
            self.favorites[refnr] = self.current_selected_job
            self.btn_fav.config(text="❌ Von Merkliste entfernen")
        LocalStorage.save_json(config.FAVORITES_FILE, self.favorites)
        self.update_fav_tree()
        self._refresh_search_stars()

    def _refresh_search_stars(self):
        """Aktualisiert die Stern-Spalte der Suchergebnisse anhand der aktuellen Merkliste."""
        for iid in self.search_tree.get_children():
            try:
                job = self.search_results[int(iid)]
            except (ValueError, IndexError):
                continue
            self.search_tree.set(iid, "fav", "⭐" if job.get("refnr") in self.favorites else "")

    def update_fav_tree(self):
        for row in self.fav_tree.get_children(): self.fav_tree.delete(row)
        for refnr, job in self.favorites.items():
            ort = f"{job.get('arbeitsort', {}).get('plz', '')} {job.get('arbeitsort', {}).get('ort', 'Unbekannt')}".strip()
            self.fav_tree.insert("", tk.END, iid=refnr, values=("⭐", job.get("titel"), job.get("arbeitgeber"), ort, job.get("aktuelleVeroeffentlichungsdatum")))
        self.notebook.tab(1, text=f"⭐ Merkliste ({len(self.favorites)})")

    def open_in_browser(self):
        if self.current_selected_job and self.current_selected_job.get("refnr"):
            webbrowser.open(f"https://www.arbeitsagentur.de/jobsuche/jobdetail/{self.current_selected_job.get('refnr')}")

    def open_ai_dialog(self):
        if self.current_job_full_details: AIDialog(self, self.current_job_full_details)

    def prev_page(self):
        if self.current_page > 1: self.current_page -= 1; self.start_background_search()

    def next_page(self):
        if self.current_page < (self.total_results + self.page_size - 1) // self.page_size:
            self.current_page += 1; self.start_background_search()
            
    def show_error(self, message):
        self.btn_search.config(state=tk.NORMAL)
        self.lbl_status.config(text="Fehler", foreground="red")
        messagebox.showerror("Fehler", message)