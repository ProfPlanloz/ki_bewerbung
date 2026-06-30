# database.py
import sqlite3
import json
import os
import time
import threading
import config

class CacheDB:
    """Verwaltet den SQLite Cache mit Thread-Sicherheit."""
    def __init__(self):
        self.lock = threading.Lock()
        self.init_database()

    def init_database(self):
        with self.lock:
            try:
                self.conn = sqlite3.connect(config.DB_FILE, check_same_thread=False)
                c = self.conn.cursor()
                c.execute('''CREATE TABLE IF NOT EXISTS search_cache
                             (query_hash TEXT PRIMARY KEY, response_json TEXT, timestamp REAL)''')
                c.execute('''CREATE TABLE IF NOT EXISTS details_cache
                             (refnr TEXT PRIMARY KEY, details_json TEXT, timestamp REAL)''')
                self.conn.commit()
            except Exception as e:
                print(f"Datenbankfehler bei Initialisierung: {e}")

    def get_search(self, query_hash):
        with self.lock:
            try:
                c = self.conn.cursor()
                c.execute("SELECT response_json, timestamp FROM search_cache WHERE query_hash = ?", (query_hash,))
                row = c.fetchone()
                if row:
                    if time.time() - row[1] < config.CACHE_EXPIRY_SEARCH:
                        return json.loads(row[0])
                    else:
                        c.execute("DELETE FROM search_cache WHERE query_hash = ?", (query_hash,))
                        self.conn.commit()
            except Exception as e:
                print(f"Fehler beim Lesen des Such-Caches: {e}")
        return None

    def save_search(self, query_hash, data):
        with self.lock:
            try:
                c = self.conn.cursor()
                c.execute("REPLACE INTO search_cache (query_hash, response_json, timestamp) VALUES (?, ?, ?)",
                          (query_hash, json.dumps(data), time.time()))
                self.conn.commit()
            except Exception as e:
                print(f"Fehler beim Speichern in Such-Cache: {e}")

    def get_details(self, refnr):
        with self.lock:
            try:
                c = self.conn.cursor()
                c.execute("SELECT details_json, timestamp FROM details_cache WHERE refnr = ?", (refnr,))
                row = c.fetchone()
                if row:
                    if time.time() - row[1] < config.CACHE_EXPIRY_DETAILS:
                        return json.loads(row[0])
                    else:
                        c.execute("DELETE FROM details_cache WHERE refnr = ?", (refnr,))
                        self.conn.commit()
            except Exception as e:
                print(f"Fehler beim Lesen des Detail-Caches: {e}")
        return None

    def save_details(self, refnr, data):
        with self.lock:
            try:
                c = self.conn.cursor()
                c.execute("REPLACE INTO details_cache (refnr, details_json, timestamp) VALUES (?, ?, ?)",
                          (refnr, json.dumps(data), time.time()))
                self.conn.commit()
            except Exception as e:
                print(f"Fehler beim Speichern in Detail-Cache: {e}")

class LocalStorage:
    """Verwaltet JSON und Text-Dateien (Favoriten, API Keys, Profil)"""
    @staticmethod
    def load_json(filepath, default=None):
        if default is None: default = {}
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass
        return default

    @staticmethod
    def save_json(filepath, data):
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"Fehler beim Speichern von {filepath}: {e}")

    @staticmethod
    def load_text(filepath):
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    return f.read()
            except Exception:
                pass
        return ""

    @staticmethod
    def save_text(filepath, text):
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(text.strip())
        except Exception as e:
            print(f"Fehler beim Speichern von {filepath}: {e}")