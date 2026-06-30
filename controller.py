# controller.py
import tkinter as tk
from tkinter import messagebox, filedialog
import os
import webbrowser

from model import CVModel, REPORTLAB_AVAILABLE
from view import CVView
from dialogs import EntryDialog, SkillLanguageDialog

class CVController:
    def __init__(self, parent):
        self.model = CVModel()
        self.view = CVView(parent, self)

    def _sync_view_from_model(self):
        self.view.set_personal_data_dict(self.model.data["personal"])
        self.view.update_treeview(self.view.exp_tree, self.model.data["experience"], ("role", "company"))
        self.view.update_treeview(self.view.edu_tree, self.model.data["education"], ("degree", "institution"))
        self.view.update_listbox(self.view.skills_listbox, self.model.data["skills"])
        self.view.update_listbox(self.view.lang_listbox, self.model.data["languages"])

    def _sync_model_from_view(self):
        current_personal_data = self.view.get_personal_data_dict()
        self.model.update_personal_data(current_personal_data)

    def handle_load_demo(self):
        if messagebox.askyesno("Demo laden", "Möchtest du alle Felder überschreiben?", parent=self.view):
            self.model.load_demo_data()
            self._sync_view_from_model()
            messagebox.showinfo("Erfolg", "Demo-Daten wurden geladen!", parent=self.view)

    def handle_select_photo(self):
        filepath = filedialog.askopenfilename(
            filetypes=self.view.photo_filetypes(), title="Bewerbungsfoto auswählen")
        if filepath:
            ok, err = self.view.load_photo_from_path(filepath)
            if not ok:
                messagebox.showerror("Fehler", f"Bild konnte nicht geladen werden:\n{err}", parent=self.view)

    def handle_remove_photo(self):
        self.view.clear_photo()

    def handle_save_draft(self):
        self._sync_model_from_view()
        filepath = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON-Datei", "*.json")], title="Entwurf speichern")
        if filepath:
            try:
                self.model.save_to_json(filepath)
                messagebox.showinfo("Erfolg", "Entwurf erfolgreich gespeichert!", parent=self.view)
            except Exception as e:
                messagebox.showerror("Fehler", f"Speichern fehlgeschlagen: {e}", parent=self.view)

    def handle_load_draft(self):
        filepath = filedialog.askopenfilename(filetypes=[("JSON-Datei", "*.json")], title="Entwurf laden")
        if filepath:
            try:
                self.model.load_from_json(filepath)
                self._sync_view_from_model()
                messagebox.showinfo("Erfolg", "Entwurf erfolgreich geladen!", parent=self.view)
            except Exception as e:
                messagebox.showerror("Fehler", f"Laden fehlgeschlagen: {e}", parent=self.view)

    def handle_export(self):
        self._sync_model_from_view()
        filepath = filedialog.asksaveasfilename(defaultextension=".md", filetypes=[("Markdown", "*.md"), ("Text", "*.txt")], title="Exportieren")
        if filepath:
            try:
                self.model.export_to_markdown(filepath)
                if messagebox.askyesno("Exportiert", f"Erfolgreich exportiert.\n\nDatei öffnen?", parent=self.view):
                    os.startfile(os.path.abspath(filepath)) if os.name == 'nt' else webbrowser.open(f"file:///{os.path.abspath(filepath)}")
            except ValueError as ve:
                messagebox.showerror("Validierungsfehler", str(ve), parent=self.view)
                self.view.notebook.select(0)
            except Exception as e:
                messagebox.showerror("Fehler", f"Export fehlgeschlagen: {e}", parent=self.view)

    def handle_export_pdf(self):
        if not REPORTLAB_AVAILABLE:
            messagebox.showerror(
                "PDF-Export nicht verfügbar",
                "Für den PDF-Export wird das Paket 'reportlab' benötigt.\n\n"
                "Bitte installieren mit:\n\npip install reportlab",
                parent=self.view)
            return
        self._sync_model_from_view()
        filepath = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF-Datei", "*.pdf")], title="Als PDF exportieren")
        if filepath:
            try:
                self.model.export_to_pdf(filepath)
                if messagebox.askyesno("Exportiert", "PDF erfolgreich erstellt.\n\nDatei öffnen?", parent=self.view):
                    os.startfile(os.path.abspath(filepath)) if os.name == 'nt' else webbrowser.open(f"file:///{os.path.abspath(filepath)}")
            except ValueError as ve:
                messagebox.showerror("Validierungsfehler", str(ve), parent=self.view)
                self.view.notebook.select(0)
            except Exception as e:
                messagebox.showerror("Fehler", f"PDF-Export fehlgeschlagen: {e}", parent=self.view)

    def export_current_pdf(self, filepath):
        """Synchronisiert die Eingaben und exportiert den Lebenslauf als PDF.

        Öffentliche Schnittstelle für andere Tabs (z. B. den E-Mail-Versand).
        Reicht ValueError (kein Name) und RuntimeError (reportlab fehlt) weiter.
        """
        self._sync_model_from_view()
        self.model.export_to_pdf(filepath)

    def _generic_add(self, DialogClass, title, fields, list_key, update_method, view_widget, *args, **kwargs):
        dialog = DialogClass(self.view, title, fields, *args, **kwargs)
        self.view.wait_window(dialog)
        if dialog.result:
            self.model.data[list_key].append(dialog.result)
            update_method(view_widget, self.model.data[list_key], *args)

    def _generic_edit(self, DialogClass, title, fields, list_key, get_index_func, view_widget, update_method, *args, **kwargs):
        idx = get_index_func(view_widget)
        if idx is None:
            messagebox.showinfo("Info", "Bitte wähle einen Eintrag aus.", parent=self.view)
            return
        current_data = self.model.data[list_key][idx]
        dialog = DialogClass(self.view, title, fields, current_data=current_data, *args, **kwargs)
        self.view.wait_window(dialog)
        if dialog.result:
            self.model.data[list_key][idx] = dialog.result
            update_method(view_widget, self.model.data[list_key], *args)

    def _generic_delete(self, list_key, get_index_func, view_widget, update_method, *args):
        idx = get_index_func(view_widget)
        if idx is None:
            messagebox.showinfo("Info", "Bitte wähle einen Eintrag aus.", parent=self.view)
            return
        if messagebox.askyesno("Löschen", "Diesen Eintrag wirklich löschen?", parent=self.view):
            self.model.data[list_key].pop(idx)
            update_method(view_widget, self.model.data[list_key], *args)

    def handle_add_exp(self):
        fields = [("role", "Beruf:", "text"), ("company", "Firma:", "text"), ("period", "Zeitraum:", "text"), ("desc", "Aufgaben:", "textarea")]
        self._generic_add(EntryDialog, "Beruf hinzufügen", fields, "experience", self.view.update_treeview, self.view.exp_tree, ("role", "company"))

    def handle_edit_exp(self):
        fields = [("role", "Beruf:", "text"), ("company", "Firma:", "text"), ("period", "Zeitraum:", "text"), ("desc", "Aufgaben:", "textarea")]
        self._generic_edit(EntryDialog, "Beruf bearbeiten", fields, "experience", self.view.get_selected_index, self.view.exp_tree, self.view.update_treeview, ("role", "company"))

    def handle_delete_exp(self):
        self._generic_delete("experience", self.view.get_selected_index, self.view.exp_tree, self.view.update_treeview, ("role", "company"))

    def handle_add_edu(self):
        fields = [("degree", "Abschluss:", "text"), ("institution", "Institut:", "text"), ("period", "Zeitraum:", "text"), ("desc", "Details:", "textarea")]
        self._generic_add(EntryDialog, "Ausbildung hinzufügen", fields, "education", self.view.update_treeview, self.view.edu_tree, ("degree", "institution"))

    def handle_edit_edu(self):
        fields = [("degree", "Abschluss:", "text"), ("institution", "Institut:", "text"), ("period", "Zeitraum:", "text"), ("desc", "Details:", "textarea")]
        self._generic_edit(EntryDialog, "Ausbildung bearbeiten", fields, "education", self.view.get_selected_index, self.view.edu_tree, self.view.update_treeview, ("degree", "institution"))

    def handle_delete_edu(self):
        self._generic_delete("education", self.view.get_selected_index, self.view.edu_tree, self.view.update_treeview, ("degree", "institution"))

    def handle_add_skill(self):
        self._generic_add(SkillLanguageDialog, "Fähigkeit hinzufügen", "Fähigkeit:", "skills", self.view.update_listbox, self.view.skills_listbox)

    def handle_edit_skill(self):
        self._generic_edit(SkillLanguageDialog, "Fähigkeit bearbeiten", "Fähigkeit:", "skills", self.view.get_selected_list_index, self.view.skills_listbox, self.view.update_listbox)

    def handle_delete_skill(self):
        self._generic_delete("skills", self.view.get_selected_list_index, self.view.skills_listbox, self.view.update_listbox)

    def handle_add_lang(self):
        self._generic_add(SkillLanguageDialog, "Sprache hinzufügen", "Sprache:", "languages", self.view.update_listbox, self.view.lang_listbox, is_lang=True)

    def handle_edit_lang(self):
        self._generic_edit(SkillLanguageDialog, "Sprache bearbeiten", "Sprache:", "languages", self.view.get_selected_list_index, self.view.lang_listbox, self.view.update_listbox, is_lang=True)

    def handle_delete_lang(self):
        self._generic_delete("languages", self.view.get_selected_list_index, self.view.lang_listbox, self.view.update_listbox)