# config.py
# Enthält alle zentralen Konfigurationen, Konstanten und Vorlagen des Projekts.

API_BASE_URL = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service"
CLIENT_ID = "jobboerse-jobsuche"

# Standard-Modelllisten je KI-Anbieter.
# Wichtig: Diese Listen veralten zwangsläufig – sie dienen nur als Vorauswahl/Fallback.
# Im KI-Dialog lassen sie sich per "Modelle laden" live vom Anbieter aktualisieren,
# und das Modellfeld ist frei editierbar (beliebiger Modellname kann eingetragen werden).
AI_MODELS = {
    "OpenAI": ["gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo"],
    "Anthropic": ["claude-opus-4-8", "claude-sonnet-4-6", "claude-haiku-4-5-20251001"],
    "Google Gemini": ["gemini-1.5-pro", "gemini-1.5-flash"],
}

# Dateipfade für lokale Speicherung
FAVORITES_FILE = "jobcenter_favorites.json"
API_KEYS_FILE = "api_keys.json"
USER_PROFILE_FILE = "user_profile.txt"
DB_FILE = "jobcenter_cache.db"
APPLICATIONS_FILE = "jobcenter_applications.json"

# Status-Werte für den Bewerbungs-Tracker (Reihenfolge = Anzeige-/Pipeline-Reihenfolge)
APPLICATION_STATUSES = ["Geplant", "Beworben", "Gespräch", "Zusage", "Absage"]

# Cache-Ablaufzeiten in Sekunden
CACHE_EXPIRY_SEARCH = 24 * 60 * 60       # 24 Stunden
CACHE_EXPIRY_DETAILS = 7 * 24 * 60 * 60  # 7 Tage

# KI-Prompt Template
AI_PROMPT_TEMPLATE = """
Du bist ein professioneller Karriereberater. Schreibe ein überzeugendes, modernes und professionelles Anschreiben für die folgende Stelle.

**Stelle:** {job_title}
**Unternehmen:** {company}
**Stellenbeschreibung (Auszug):** {desc}

**Mein Profil / Lebenslauf:**
{profile}

**Anforderungen:** - Format: Klassisches, formelles Anschreiben (ohne Adresskopf, beginne direkt mit der Anrede). 
- Sprache: Deutsch.
- Tonalität: {tonality}
"""

# Markdown Template für den Lebenslauf
MARKDOWN_TEMPLATE = """# Lebenslauf: {name}
**{profession}**

{photo_section}## Kontakt
- **E-Mail:** {email}
- **Telefon:** {phone}
- **Adresse:** {address}
- **Geburtsdatum:** {birthdate}
{website_section}

---
{profile_section}
## Berufserfahrung
{experience_md}

---

## Ausbildung
{education_md}

---

## Fähigkeiten
{skills_md}

---

## Sprachen
{languages_md}
"""