"""SQLite persistence: settings, favorites, history and chat. Never stores keys."""
import sqlite3
from contextlib import closing
from pathlib import Path

from config import settings
from utils.secure_storage import decrypt_text, encrypt_text, restrict_file_permissions

DEFAULTS = {"theme": "dark", "unit": "C", "wind_unit": "m/s", "default_city": "Delhi,IN",
            "animations": "1", "ai_enabled": "1"}


class Storage:
    def __init__(self, path):
        self.path = str(path)
        with closing(self._connect()) as db, db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
            CREATE TABLE IF NOT EXISTS favorites(city TEXT PRIMARY KEY COLLATE NOCASE);
            CREATE TABLE IF NOT EXISTS recent(city TEXT PRIMARY KEY COLLATE NOCASE, seq INTEGER);
            CREATE TABLE IF NOT EXISTS searches(id INTEGER PRIMARY KEY, query TEXT,
                at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS chat(id INTEGER PRIMARY KEY, role TEXT, content TEXT);
            """)
            self._migrate_plaintext(db)
        if Path(self.path).resolve() == settings.DB_PATH.resolve():
            restrict_file_permissions(Path(self.path))

    def _connect(self):
        return sqlite3.connect(self.path)

    def _migrate_plaintext(self, db):
        for table, column in (("settings", "value"), ("favorites", "city"),
                              ("recent", "city"), ("searches", "query"),
                              ("chat", "role"), ("chat", "content")):
            rows = db.execute(f"SELECT rowid, {column} FROM {table}").fetchall()
            for rowid, value in rows:
                if value and not str(value).startswith("dpapi:"):
                    db.execute(
                        f"UPDATE {table} SET {column}=? WHERE rowid=?",
                        (encrypt_text(str(value)), rowid),
                    )
        db.commit()

    def _run(self, sql, args=()):
        with closing(self._connect()) as db, db:
            return db.execute(sql, args).fetchall()

    def get(self, key):
        rows = self._run("SELECT value FROM settings WHERE key=?", (key,))
        return decrypt_text(rows[0][0]) if rows else DEFAULTS.get(key, "")

    def set(self, key, value):
        self._run("INSERT OR REPLACE INTO settings VALUES(?,?)",
                  (key, encrypt_text(str(value))))

    def favorites(self):
        rows = self._run("SELECT city FROM favorites")
        return sorted(decrypt_text(r[0]) for r in rows)

    def is_favorite(self, city):
        return city.casefold() in {c.casefold() for c in self.favorites()}

    def toggle_favorite(self, city) -> bool:
        if self.is_favorite(city):
            for (encrypted_city,) in self._run("SELECT city FROM favorites"):
                if decrypt_text(encrypted_city).casefold() == city.casefold():
                    self._run("DELETE FROM favorites WHERE city=?", (encrypted_city,))
            return False
        self._run("INSERT INTO favorites VALUES(?)", (encrypt_text(city),))
        return True

    def add_recent(self, city):
        for (encrypted_city,) in self._run("SELECT city FROM recent"):
            if decrypt_text(encrypted_city).casefold() == city.casefold():
                self._run("DELETE FROM recent WHERE city=?", (encrypted_city,))
        self._run("INSERT OR REPLACE INTO recent VALUES(?,"
                  "(SELECT COALESCE(MAX(seq),0)+1 FROM recent))",
                  (encrypt_text(city),))

    def recent(self, limit=8):
        rows = self._run("SELECT city FROM recent ORDER BY seq DESC LIMIT ?", (limit,))
        return [decrypt_text(r[0]) for r in rows]

    def add_search(self, query):
        self._run("INSERT INTO searches(query) VALUES(?)", (encrypt_text(query),))

    def searches(self, limit=15):
        rows = self._run("SELECT query, datetime(at,'localtime') FROM searches "
                         "ORDER BY id DESC LIMIT ?", (limit,))
        return [(decrypt_text(query), at) for query, at in rows]

    def clear_history(self):
        self._run("DELETE FROM searches")
        self._run("DELETE FROM recent")

    def add_message(self, role, content):
        self._run("INSERT INTO chat(role,content) VALUES(?,?)",
                  (encrypt_text(role), encrypt_text(content)))

    def messages(self, limit=50):
        rows = self._run("SELECT role, content FROM chat ORDER BY id DESC LIMIT ?", (limit,))
        return [(decrypt_text(role), decrypt_text(content))
                for role, content in rows[::-1]]

    def clear_chat(self):
        self._run("DELETE FROM chat")
