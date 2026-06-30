# Karriere-Suite

> Eine Desktop-Anwendung für den kompletten Bewerbungsprozess: Jobs suchen, Lebenslauf erstellen, Anschreiben per KI generieren, Bewerbungen per Thunderbird versenden und den Überblick behalten – alles in einer Oberfläche.

Die Karriere-Suite ist eine in **Python** mit **tkinter** entwickelte Anwendung, die mehrere Schritte der Jobsuche und Bewerbung in einem Programm bündelt. Sie greift auf die offizielle Jobsuche-API der Bundesagentur für Arbeit zu, erstellt formatierte Lebensläufe als Markdown und PDF, generiert Anschreiben über verschiedene KI-Anbieter und verwaltet den Bewerbungsstatus.



## Inhaltsverzeichnis

- [Funktionen](#funktionen)
- [Technischer Überblick](#technischer-überblick)
- [Voraussetzungen](#voraussetzungen)
- [Installation](#installation)
- [Konfiguration](#konfiguration)
- [Nutzung](#nutzung)
- [Projektstruktur](#projektstruktur)
- [Erzeugte Dateien](#erzeugte-dateien)
- [Sicherheitshinweis](#sicherheitshinweis)
- [Roadmap](#roadmap)
- [Mitwirken](#mitwirken)
- [Lizenz](#lizenz)

## Funktionen

Die Anwendung ist in fünf Reiter (Tabs) gegliedert:

### 🔍 Jobsuche & KI-Bewerbung

![Gameplay Screenshot](docs/bf1.png)

- Suche über die offizielle **Jobsuche-API der Bundesagentur für Arbeit** nach Tätigkeit und Ort.
- Lokaler **SQLite-Cache** für Suchergebnisse und Stellendetails, damit wiederholte Abfragen schnell sind und die API geschont wird.
- **Merkliste** (Favoriten) mit Stern-Spalte zum schnellen Markieren interessanter Stellen.
- **KI-gestützte Anschreiben**: Generierung eines Anschreibens aus dem eigenen Profil und der Stellenbeschreibung – wahlweise über **Ollama** (lokal), **OpenAI**, **Anthropic** oder **Google Gemini**. Modelllisten lassen sich live vom Anbieter laden.

### 📄 Lebenslauf-Kreator

![Gameplay Screenshot](docs/bf2.png)

- Strukturierte Eingabe von persönlichen Daten, Kurzprofil, Berufserfahrung, Ausbildung, Fähigkeiten und Sprachen (sauber nach dem **MVC-Muster** umgesetzt).
- Optionales **Bewerbungsfoto** (wird automatisch skaliert).
- Export als **Markdown** und als formatiertes, ATS-freundliches **PDF** (zweispaltiges Layout, eingebettetes Foto).

### ✉️ Bewerbung senden

![Gameplay Screenshot](docs/bf3.png)

- Öffnet **Mozilla Thunderbird** mit vorausgefüllter Bewerbungs-E-Mail (Empfänger, CC, Betreff, Text, Anhänge).
- Hängt auf Wunsch den **Lebenslauf als PDF** direkt an.
- Plattformübergreifende Thunderbird-Erkennung, mit manueller Pfadauswahl als Rückfalloption.

### 📊 Bewerbungs-Tracker

![Gameplay Screenshot](docs/bf4.png)

- Verwaltung aller Bewerbungen mit Firma, Stelle, Status, Datum, Ort, Ansprechpartner, Link und Notizen.
- **Statusabhängige Farbmarkierung** (Geplant, Beworben, Gespräch, Zusage, Absage) und eine kleine Statistik-Übersicht.
- **CSV-Export** (Excel-kompatibel, inkl. Umlaute).
- Direkte Anbindung an den E-Mail-Versand: nach dem Öffnen in Thunderbird kann eine Bewerbung mit einem Klick übernommen werden.

### ⚙️ Einstellungen (Darstellung)

![Gameplay Screenshot](docs/bf5.png)

- **Schriftart, Schriftgröße und Farben** (Akzent-, Text- und Hintergrundfarbe) lassen sich live anpassen – Änderungen wirken sofort in der gesamten Anwendung.
- Einstellungen werden gespeichert und beim nächsten Start automatisch geladen.

## Technischer Überblick

- **Sprache:** Python 3
- **GUI:** tkinter / ttk (Theme „clam")
- **Datenhaltung:** SQLite (Cache) und JSON-Dateien (Favoriten, Bewerbungen, Einstellungen)
- **HTTP:** `requests`
- **PDF-Erzeugung:** `reportlab`
- **Bildverarbeitung:** `Pillow`
- **Architektur:** modularer Aufbau; jeder Tab ist ein eigenständiges Modul. Die Darstellung wird zentral über ein Theme-Modul mit benannten Schriften und ttk-Styles gesteuert.

## Voraussetzungen

- **Python 3.10 oder neuer**
- **tkinter** – bei den meisten Python-Installationen enthalten. Unter Linux ggf. separat installieren:
  ```bash
  # Debian / Ubuntu
  sudo apt install python3-tk
  ```
- Optional, je nach genutzter Funktion:
  - **Mozilla Thunderbird** (für den E-Mail-Versand)
  - **Ollama** (für lokale KI-Anschreiben) bzw. ein API-Schlüssel für OpenAI, Anthropic oder Google Gemini

## Installation

```bash
# Repository klonen
git clone https://github.com/ProfPlanloz/<REPO-NAME>.git
cd <REPO-NAME>

# (Empfohlen) virtuelle Umgebung anlegen und aktivieren
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows

# Abhängigkeiten installieren
pip install -r requirements.txt
```

## Konfiguration

Die Anwendung funktioniert direkt nach der Installation. Für einzelne Funktionen sind zusätzliche Schritte nötig:

- **KI-Anschreiben:** Im KI-Dialog den Anbieter wählen. Für OpenAI, Anthropic oder Gemini wird ein API-Schlüssel eingetragen; für Ollama muss lokal `ollama serve` laufen.
- **E-Mail-Versand:** Thunderbird sollte installiert sein. Wird es nicht automatisch gefunden, kann der Pfad zur ausführbaren Datei manuell gesetzt werden.
- **Darstellung:** Schriftarten und Farben werden im Reiter „Einstellungen" angepasst.

Zentrale Konstanten (API-Endpunkte, Dateinamen, Standard-Modelllisten, Cache-Laufzeiten) befinden sich in [`config.py`](config.py).

## Nutzung

Die Anwendung über das Hauptmodul starten:

```bash
python hauptanwendung.py
```

## Projektstruktur

| Datei | Beschreibung |
|-------|--------------|
| `hauptanwendung.py` | Einstiegspunkt; baut das Hauptfenster mit allen Reitern auf. |
| `config.py` | Zentrale Konstanten und Vorlagen. |
| `database.py` | SQLite-Cache (`CacheDB`) und JSON-Speicher (`LocalStorage`). |
| `services.py` | Anbindung an die Jobsuche-API, die KI-Anbieter und Thunderbird. |
| `dialogs.py` | Wiederverwendbare Dialogfenster. |
| `theme.py` | Zentrale Verwaltung von Schriftarten und Farben. |
| `jobcenter_app.py` | Reiter „Jobsuche & KI-Bewerbung". |
| `model.py`, `view.py`, `controller.py` | Reiter „Lebenslauf-Kreator" (MVC). |
| `email_app.py` | Reiter „Bewerbung senden". |
| `tracker_app.py` | Reiter „Bewerbungs-Tracker". |
| `settings_app.py` | Reiter „Einstellungen" (Darstellung). |

## Erzeugte Dateien

Beim Betrieb legt die Anwendung im Arbeitsverzeichnis folgende Dateien an:

| Datei | Inhalt |
|-------|--------|
| `jobcenter_cache.db` | SQLite-Cache der Suchergebnisse und Stellendetails. |
| `jobcenter_favorites.json` | Gemerkte Stellen (Favoriten). |
| `jobcenter_applications.json` | Einträge des Bewerbungs-Trackers. |
| `api_keys.json` | Gespeicherte API-Schlüssel der KI-Anbieter. |
| `user_profile.txt` | Hinterlegtes Profil für die Anschreiben-Generierung. |
| `appearance.json` | Gespeicherte Darstellungseinstellungen. |

Diese Dateien sind benutzerspezifisch und gehören **nicht** ins Repository. Eine passende `.gitignore` ist empfehlenswert:

```gitignore
__pycache__/
*.pyc
.venv/
jobcenter_cache.db
jobcenter_favorites.json
jobcenter_applications.json
api_keys.json
user_profile.txt
appearance.json
```

## Sicherheitshinweis

API-Schlüssel werden derzeit **im Klartext** in `api_keys.json` gespeichert. Diese Datei sollte niemals in ein öffentliches Repository gelangen (siehe `.gitignore` oben) und nicht weitergegeben werden. Für einen produktiveren Einsatz empfiehlt sich eine sicherere Ablage, etwa über Umgebungsvariablen oder den System-Schlüsselbund.

## Roadmap

Mögliche nächste Schritte:

- „Zur Bewerbungsliste hinzufügen" direkt aus der Jobsuche heraus (mit automatisch übernommenen Stellendaten).
- Fertige Themen-Voreinstellungen (z. B. Hell / Dunkel / Kontrast) zum Umschalten per Klick.
- Sicherere Speicherung der API-Schlüssel.

## Mitwirken

Beiträge sind willkommen. Für Vorschläge oder Fehler bitte ein Issue eröffnen; für Änderungen einen Fork anlegen und einen Pull Request stellen.

## Lizenz

Noch keine Lizenz festgelegt. Wenn das Projekt öffentlich nutzbar sein soll, empfiehlt sich eine etablierte Open-Source-Lizenz (z. B. die [MIT-Lizenz](https://choosealicense.com/licenses/mit/)). Lege die gewählte Lizenz in einer Datei `LICENSE` ab und passe diesen Abschnitt entsprechend an.

---

*Hinweis: Dieses Projekt nutzt die öffentliche Jobsuche-API der Bundesagentur für Arbeit. Es steht in keiner offiziellen Verbindung zur Bundesagentur für Arbeit, zu Mozilla Thunderbird oder zu den genannten KI-Anbietern.*
