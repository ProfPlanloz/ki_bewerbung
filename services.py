# services.py
import requests
import hashlib
import base64
import os
import sys
import shutil
import subprocess
from pathlib import Path
import config
import warnings

# Unterdrücke die RequestsDependencyWarning
try:
    from requests.exceptions import RequestsDependencyWarning
    warnings.simplefilter('ignore', RequestsDependencyWarning)
except ImportError:
    pass

class JobcenterAPI:
    """Kapselt die Aufrufe an die Bundesagentur für Arbeit."""
    def __init__(self, cache_db):
        self.cache = cache_db
        self.headers = {
            "X-API-Key": config.CLIENT_ID,
            "User-Agent": "JobcenterSearchApp/2.0"
        }

    def search_jobs(self, was, wo, umkreis, angebotsart, page, size=20):
        query_str = f"{was}_{wo}_{umkreis}_{angebotsart}_{page}"
        query_hash = hashlib.md5(query_str.encode('utf-8')).hexdigest()
        
        cached_data = self.cache.get_search(query_hash)
        if cached_data: return cached_data, True

        params = {"page": page, "size": size, "angebotsart": angebotsart}
        if was: params["was"] = was
        if wo: params["wo"] = wo
        if umkreis and umkreis != "0": params["umkreis"] = umkreis
            
        url = f"{config.API_BASE_URL}/pc/v4/app/jobs"
        response = requests.get(url, headers=self.headers, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            self.cache.save_search(query_hash, data)
            return data, False
        else:
            raise Exception(f"API Fehler: Status {response.status_code}")

    def get_job_details(self, refnr):
        cached_details = self.cache.get_details(refnr)
        if cached_details: return cached_details, True

        encoded_refnr = base64.b64encode(refnr.encode('utf-8')).decode('utf-8')
        url = f"{config.API_BASE_URL}/pc/v4/jobdetails/{encoded_refnr}"
        response = requests.get(url, headers=self.headers, timeout=8)
        
        if response.status_code == 200:
            details = response.json()
            self.cache.save_details(refnr, details)
            return details, False
        else:
            raise Exception(f"Details konnten nicht geladen werden (Status {response.status_code}).")

class AIGenerationError(Exception):
    """Wird ausgelöst, wenn ein LLM-Anbieter keinen gültigen Text liefert."""
    pass


class AIGenerator:
    """Kapselt die API-Aufrufe zu den verschiedenen LLM-Anbietern."""
    @staticmethod
    def fetch_ollama_models():
        try:
            response = requests.get("http://localhost:11434/api/tags", timeout=3)
            if response.status_code == 200:
                return [m["name"] for m in response.json().get("models", [])]
        except Exception:
            pass
        return []

    @staticmethod
    def fetch_models(provider, api_key):
        """Holt die aktuelle Modell-Liste live vom Anbieter.

        Best-effort: Gibt bei fehlendem Key, Netzwerkfehler oder unerwartetem
        Format eine leere Liste zurück. Der Aufrufer fällt dann auf die
        Standardliste aus config.AI_MODELS zurück.
        """
        if not api_key:
            return []
        try:
            if provider == "OpenAI":
                res = requests.get("https://api.openai.com/v1/models",
                                   headers={"Authorization": f"Bearer {api_key}"}, timeout=10)
                if res.status_code == 200:
                    ids = [m.get("id", "") for m in res.json().get("data", [])]
                    # Heuristik: Nur Text-/Chat-Modelle, keine Embeddings/Audio/Bild-Modelle.
                    blocked = ("text-embedding", "whisper", "tts", "dall-e",
                               "omni-moderation", "text-moderation", "babbage", "davinci")
                    return sorted([i for i in ids if i and not i.startswith(blocked)], reverse=True)
            elif provider == "Anthropic":
                res = requests.get("https://api.anthropic.com/v1/models",
                                   headers={"x-api-key": api_key, "anthropic-version": "2023-06-01"}, timeout=10)
                if res.status_code == 200:
                    return [m.get("id", "") for m in res.json().get("data", []) if m.get("id")]
            elif provider == "Google Gemini":
                res = requests.get(f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}", timeout=10)
                if res.status_code == 200:
                    return [m.get("name", "").replace("models/", "")
                            for m in res.json().get("models", [])
                            if "generateContent" in m.get("supportedGenerationMethods", [])]
        except Exception:
            pass
        return []

    @staticmethod
    def _extract(data, *path):
        """Greift verschachtelt auf die Antwort zu und meldet ein unerwartetes Format klar."""
        try:
            for key in path:
                data = data[key]
            return data
        except (KeyError, IndexError, TypeError) as e:
            raise AIGenerationError(f"Unerwartetes Antwortformat des Anbieters: {e}")

    @staticmethod
    def generate_letter(provider, model, api_key, prompt):
        try:
            if provider == "Ollama (Lokal)":
                url = "http://localhost:11434/api/generate"
                res = requests.post(url, json={"model": model, "prompt": prompt, "stream": False}, timeout=120)
            elif provider == "OpenAI":
                url = "https://api.openai.com/v1/chat/completions"
                headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
                payload = {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.7}
                res = requests.post(url, headers=headers, json=payload, timeout=60)
            elif provider == "Anthropic":
                url = "https://api.anthropic.com/v1/messages"
                headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
                payload = {"model": model, "max_tokens": 1500, "messages": [{"role": "user", "content": prompt}]}
                res = requests.post(url, headers=headers, json=payload, timeout=60)
            elif provider == "Google Gemini":
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
                res = requests.post(url, headers={"Content-Type": "application/json"},
                                    json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=60)
            else:
                raise AIGenerationError("Unbekannter Anbieter.")
        except requests.exceptions.RequestException as e:
            if provider == "Ollama (Lokal)":
                raise AIGenerationError("Ollama ist nicht erreichbar. Läuft der lokale Server (ollama serve)?") from e
            raise AIGenerationError(f"Verbindung zu {provider} fehlgeschlagen: {e}") from e

        if res.status_code != 200:
            raise AIGenerationError(f"{provider} Fehler: Status {res.status_code} - {res.text[:300]}")

        try:
            body = res.json()
        except ValueError as e:
            raise AIGenerationError(f"Antwort von {provider} war kein gültiges JSON: {e}")

        if provider == "Ollama (Lokal)":
            return AIGenerator._extract(body, "response")
        elif provider == "OpenAI":
            return AIGenerator._extract(body, "choices", 0, "message", "content")
        elif provider == "Anthropic":
            return AIGenerator._extract(body, "content", 0, "text")
        elif provider == "Google Gemini":
            return AIGenerator._extract(body, "candidates", 0, "content", "parts", 0, "text")

class ThunderbirdSender:
    """Öffnet ein vorbefülltes Thunderbird-Verfassen-Fenster über die Kommandozeile.

    Es wird bewusst NICHT automatisch gesendet – der Nutzer prüft die Mail in
    Thunderbird und klickt selbst auf Senden.
    """

    @staticmethod
    def find_executable():
        """Sucht die Thunderbird-Programmdatei plattformübergreifend. None, wenn nicht gefunden."""
        exe = shutil.which("thunderbird")
        if exe:
            return exe
        candidates = []
        if os.name == "nt":
            for base in (os.environ.get("ProgramFiles", r"C:\Program Files"),
                         os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                         os.environ.get("ProgramW6432", r"C:\Program Files")):
                candidates.append(os.path.join(base, "Mozilla Thunderbird", "thunderbird.exe"))
        elif sys.platform == "darwin":
            candidates += ["/Applications/Thunderbird.app/Contents/MacOS/thunderbird",
                           os.path.expanduser("~/Applications/Thunderbird.app/Contents/MacOS/thunderbird")]
        else:
            candidates += ["/usr/bin/thunderbird", "/usr/local/bin/thunderbird",
                           "/snap/bin/thunderbird", "/opt/thunderbird/thunderbird",
                           "/var/lib/flatpak/exports/bin/org.mozilla.Thunderbird"]
        for c in candidates:
            if c and os.path.isfile(c):
                return c
        return None

    @staticmethod
    def _file_uri(path):
        # as_uri() liefert ein korrekt prozentkodiertes file://-URI (auch bei Leerzeichen),
        # daher enthalten die URIs keine Kommas/Leerzeichen -> Komma-Trennung ist sicher.
        return Path(os.path.abspath(path)).as_uri()

    @staticmethod
    def build_compose_argument(to="", cc="", subject="", body="", attachments=None):
        """Baut den -compose-Argumentstring gemäß Thunderbird-Syntax.

        Felder werden durch Kommas getrennt (ohne Leerzeichen davor/danach) und in
        einfache Anführungszeichen gesetzt; mehrere Anhänge sind kommagetrennte file://-URIs.
        """
        def clean(v):
            # ' begrenzt die Feldwerte. Ein literales ' würde den Wert vorzeitig beenden,
            # daher durch ein typografisches Apostroph ersetzen.
            return str(v).replace("'", "\u2019")

        fields = []
        if to:
            fields.append(f"to='{clean(to)}'")
        if cc:
            fields.append(f"cc='{clean(cc)}'")
        if subject:
            fields.append(f"subject='{clean(subject)}'")
        if body:
            fields.append(f"body='{clean(body)}'")
        if attachments:
            uris = ",".join(ThunderbirdSender._file_uri(p) for p in attachments)
            fields.append(f"attachment='{uris}'")
        return ",".join(fields)

    @staticmethod
    def open_composer(to="", cc="", subject="", body="", attachments=None, executable=None):
        """Startet Thunderbird mit vorbefülltem Verfassen-Fenster.

        Wirft FileNotFoundError, wenn Thunderbird nicht gefunden wird, und RuntimeError,
        wenn der Start fehlschlägt.
        """
        exe = executable or ThunderbirdSender.find_executable()
        if not exe:
            raise FileNotFoundError(
                "Thunderbird wurde nicht gefunden. Bitte installieren oder den Pfad zur "
                "ausführbaren Datei manuell angeben.")
        arg = ThunderbirdSender.build_compose_argument(to, cc, subject, body, attachments)
        try:
            subprocess.Popen([exe, "-compose", arg])
        except Exception as e:
            raise RuntimeError(f"Thunderbird konnte nicht gestartet werden: {e}")
