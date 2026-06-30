# email_app.py
import os
import re
import tempfile
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from services import ThunderbirdSender
from theme import theme


class EmailComposerApp(ttk.Frame):
    """Tab zum Versenden der Bewerbung (Anschreiben, Lebenslauf, Anlagen) über Thunderbird.

    Öffnet ein vorbefülltes Thunderbird-Verfassen-Fenster; gesendet wird erst nach
    Kontrolle durch den Nutzer. Wird ein CVController übergeben, kann der aktuelle
    Lebenslauf direkt als PDF angehängt werden.
    """

    def __init__(self, parent, cv_controller=None, on_sent=None):
        super().__init__(parent)
        self.cv_controller = cv_controller
        self.on_sent = on_sent         # optionaler Callback(prefill_dict) -> z. B. Tracker-Eintrag
        self.attachments = []          # Liste absoluter Dateipfade
        self.thunderbird_path = None   # optionaler manuell gewählter Pfad
        self.pack(fill=tk.BOTH, expand=True)
        self._setup_styles()
        self._build_ui()

    def _setup_styles(self):
        theme.label_style('Mail.Header.TLabel', 'h1')
        theme.label_style('Mail.Sub.TLabel', 'sub')
        theme.button_style('Mail.Primary.TButton', primary=True)

    def _build_ui(self):
        root = ttk.Frame(self, padding=15)
        root.pack(fill=tk.BOTH, expand=True)

        header = ttk.Frame(root)
        header.pack(fill=tk.X, pady=(0, 12))
        ttk.Label(header, text="Bewerbung per E-Mail senden", style='Mail.Header.TLabel').pack(side=tk.LEFT)
        ttk.Label(header, text="  – öffnet ein vorbefülltes Thunderbird-Fenster zur Kontrolle",
                  style='Mail.Sub.TLabel').pack(side=tk.LEFT, pady=(6, 0))

        # Empfänger / CC / Betreff
        form = ttk.Frame(root)
        form.pack(fill=tk.X, pady=(0, 10))
        form.columnconfigure(1, weight=1)
        ttk.Label(form, text="Empfänger:").grid(row=0, column=0, sticky=tk.W, pady=4, padx=(0, 10))
        self.entry_to = ttk.Entry(form)
        self.entry_to.grid(row=0, column=1, sticky=tk.EW, pady=4)
        ttk.Label(form, text="CC (optional):").grid(row=1, column=0, sticky=tk.W, pady=4, padx=(0, 10))
        self.entry_cc = ttk.Entry(form)
        self.entry_cc.grid(row=1, column=1, sticky=tk.EW, pady=4)
        ttk.Label(form, text="Betreff:").grid(row=2, column=0, sticky=tk.W, pady=4, padx=(0, 10))
        self.entry_subject = ttk.Entry(form)
        self.entry_subject.grid(row=2, column=1, sticky=tk.EW, pady=4)
        self.entry_subject.insert(0, "Bewerbung als ")

        # Nachrichtentext (Anschreiben)
        body_frame = ttk.LabelFrame(root, text=" Nachrichtentext (Anschreiben) ", padding=10)
        body_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 6))
        self.text_body = tk.Text(body_frame, height=9, wrap=tk.WORD)
        theme.track(self.text_body, "text")
        body_scroll = ttk.Scrollbar(body_frame, orient="vertical", command=self.text_body.yview)
        self.text_body.configure(yscrollcommand=body_scroll.set)
        self.text_body.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        body_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        body_btns = ttk.Frame(root)
        body_btns.pack(fill=tk.X, pady=(0, 10))
        ttk.Button(body_btns, text="Anschreiben aus Datei laden…", command=self.load_body_from_file).pack(side=tk.LEFT)

        # Anhänge
        att_frame = ttk.LabelFrame(root, text=" Anhänge (Lebenslauf, Anschreiben-PDF, Anlagen) ", padding=10)
        att_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 6))
        self.att_list = tk.Listbox(att_frame, height=6)
        theme.track(self.att_list, "listbox")
        att_scroll = ttk.Scrollbar(att_frame, orient="vertical", command=self.att_list.yview)
        self.att_list.configure(yscrollcommand=att_scroll.set)
        self.att_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        att_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        att_btns = ttk.Frame(root)
        att_btns.pack(fill=tk.X, pady=(0, 12))
        ttk.Button(att_btns, text="Datei hinzufügen…", command=self.add_attachment_dialog).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(att_btns, text="Entfernen", command=self.remove_selected_attachment).pack(side=tk.LEFT, padx=(0, 6))
        if self.cv_controller is not None:
            ttk.Button(att_btns, text="Lebenslauf als PDF anhängen", command=self.attach_cv_pdf).pack(side=tk.LEFT, padx=(0, 6))

        # Aktionen
        action = ttk.Frame(root)
        action.pack(fill=tk.X, side=tk.BOTTOM)
        ttk.Button(action, text="IN THUNDERBIRD ÖFFNEN", style='Mail.Primary.TButton',
                   command=self.open_in_thunderbird).pack(side=tk.LEFT, ipadx=10, ipady=8)
        ttk.Button(action, text="Thunderbird-Pfad…", command=self.choose_thunderbird_path).pack(side=tk.LEFT, padx=10)
        self.lbl_status = ttk.Label(action, text="", foreground="gray")
        self.lbl_status.pack(side=tk.RIGHT)

    # --- Anschreiben / Nachrichtentext ---------------------------------
    def load_body_from_file(self):
        path = filedialog.askopenfilename(
            title="Anschreiben laden",
            filetypes=[("Text/Markdown", "*.txt *.md"), ("Alle Dateien", "*.*")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            self.text_body.delete("1.0", tk.END)
            self.text_body.insert("1.0", content)
            self._status(f"Anschreiben geladen: {os.path.basename(path)}", "green")
        except Exception as e:
            messagebox.showerror("Fehler", f"Datei konnte nicht geladen werden:\n{e}", parent=self)

    # --- Anhänge -------------------------------------------------------
    def add_attachment_dialog(self):
        paths = filedialog.askopenfilenames(title="Anhänge auswählen")
        for p in paths:
            self._add_attachment(p)

    def _add_attachment(self, path):
        path = os.path.abspath(path)
        if not os.path.isfile(path) or path in self.attachments:
            return
        self.attachments.append(path)
        self.att_list.insert(tk.END, os.path.basename(path))

    def remove_selected_attachment(self):
        sel = self.att_list.curselection()
        if not sel:
            return
        idx = sel[0]
        self.att_list.delete(idx)
        del self.attachments[idx]

    def attach_cv_pdf(self):
        if self.cv_controller is None:
            return
        try:
            name = (self.cv_controller.model.data["personal"].get("name") or "").strip()
        except Exception:
            name = ""
        safe = re.sub(r'[^\w\-]+', '_', name).strip('_') or "Lebenslauf"
        out_path = os.path.join(tempfile.gettempdir(), f"Lebenslauf_{safe}.pdf")
        try:
            self.cv_controller.export_current_pdf(out_path)
            self._add_attachment(out_path)
            self._status("Lebenslauf-PDF angehängt", "green")
        except RuntimeError as re_err:   # reportlab nicht installiert
            messagebox.showerror("PDF nicht möglich",
                                 f"{re_err}\n\nBitte installieren mit:\npip install reportlab", parent=self)
        except ValueError as ve:         # kein Name im Lebenslauf
            messagebox.showwarning("Lebenslauf unvollständig",
                                   f"{ve}\n\nBitte zuerst im Tab 'Lebenslauf-Kreator' Daten eintragen.", parent=self)
        except Exception as e:
            messagebox.showerror("Fehler", f"Lebenslauf-Export fehlgeschlagen:\n{e}", parent=self)

    # --- Thunderbird ---------------------------------------------------
    def choose_thunderbird_path(self):
        path = filedialog.askopenfilename(title="Thunderbird-Programm auswählen")
        if path:
            self.thunderbird_path = path
            self._status(f"Thunderbird-Pfad gesetzt: {os.path.basename(path)}", "blue")

    def open_in_thunderbird(self):
        to = self.entry_to.get().strip()
        cc = self.entry_cc.get().strip()
        subject = self.entry_subject.get().strip()
        body = self.text_body.get("1.0", tk.END).strip()

        if not to and not self.attachments and not body:
            messagebox.showinfo("Nichts zu senden",
                                "Bitte mindestens einen Empfänger, einen Text oder einen Anhang angeben.",
                                parent=self)
            return
        if not self.attachments:
            if not messagebox.askyesno("Keine Anhänge",
                                       "Es sind keine Anhänge ausgewählt (Lebenslauf/Anschreiben).\n\n"
                                       "Trotzdem fortfahren?", parent=self):
                return
        try:
            ThunderbirdSender.open_composer(
                to=to, cc=cc, subject=subject, body=body,
                attachments=self.attachments, executable=self.thunderbird_path)
            self._status("Thunderbird geöffnet – bitte prüfen und senden.", "green")
            self._offer_tracker_entry(to, cc, subject)
        except FileNotFoundError as fe:
            messagebox.showerror("Thunderbird nicht gefunden",
                                 f"{fe}\n\nÜber 'Thunderbird-Pfad…' kannst du die ausführbare "
                                 "Datei manuell auswählen.", parent=self)
        except Exception as e:
            messagebox.showerror("Fehler", str(e), parent=self)

    def _offer_tracker_entry(self, to, cc, subject):
        """Bietet nach dem Öffnen an, die Bewerbung in den Bewerbungs-Tracker zu übernehmen."""
        if not self.on_sent or not to:
            return
        if not messagebox.askyesno("Bewerbungs-Tracker",
                                   "Diese Bewerbung im Bewerbungs-Tracker eintragen?", parent=self):
            return
        prefix = "bewerbung als "
        position = subject[len(prefix):].strip() if subject.lower().startswith(prefix) else subject
        notes = f"Beworben per E-Mail an {to}" + (f" (CC: {cc})" if cc else "")
        # date wird im Dialog automatisch auf heute gesetzt, Firma trägt der Nutzer nach
        self.on_sent({"position": position, "status": "Beworben", "notes": notes})

    def _status(self, text, color="gray"):
        self.lbl_status.config(text=text, foreground=color)
