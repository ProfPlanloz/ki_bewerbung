# main.py
import tkinter as tk
from tkinter import ttk

# Importiere die einzelnen Module und Apps
from theme import theme
from jobcenter_app import JobcenterSearchApp
from controller import CVController
from email_app import EmailComposerApp
from tracker_app import TrackerApp
from settings_app import SettingsApp

if __name__ == "__main__":
    root = tk.Tk()
    root.title("Karriere-Suite: Jobsuche, CV-Kreator & Bewerbungsversand")
    root.geometry("1200x850")
    root.minsize(1000, 700)

    # Darstellung initialisieren (Schriftarten/Farben, gespeicherte Einstellungen laden)
    theme.init(root)

    # Haupt-Notebook mit den zwei Anwendungen (Tabs)
    main_notebook = ttk.Notebook(root)
    main_notebook.pack(fill=tk.BOTH, expand=True)

    # Tab 1: Jobcenter-App
    tab_jobcenter = ttk.Frame(main_notebook)
    main_notebook.add(tab_jobcenter, text="🔍 Jobsuche & KI-Bewerbung")
    job_app = JobcenterSearchApp(tab_jobcenter)

    # Tab 2: Lebenslauf-Kreator
    tab_cv = ttk.Frame(main_notebook)
    main_notebook.add(tab_cv, text="📄 Lebenslauf-Kreator")
    cv_app = CVController(tab_cv)

    # Tab 3: Bewerbung senden (Frame jetzt anlegen, App später wegen Abhängigkeit)
    tab_email = ttk.Frame(main_notebook)
    main_notebook.add(tab_email, text="✉️ Bewerbung senden")

    # Tab 4: Bewerbungs-Tracker
    tab_tracker = ttk.Frame(main_notebook)
    main_notebook.add(tab_tracker, text="📊 Bewerbungs-Tracker")
    tracker_app = TrackerApp(tab_tracker)

    # E-Mail-App initialisieren, mit Anbindung an Lebenslauf-Export und Tracker
    email_app = EmailComposerApp(tab_email, cv_controller=cv_app,
                                 on_sent=tracker_app.add_from_external)

    # Tab 5: Einstellungen (Darstellung)
    tab_settings = ttk.Frame(main_notebook)
    main_notebook.add(tab_settings, text="⚙️ Einstellungen")
    settings_app = SettingsApp(tab_settings)

    root.mainloop()