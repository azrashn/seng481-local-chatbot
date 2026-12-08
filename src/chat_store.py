"""Sohbetleri SQLite'a kaydeden katman (Issue #7, #8).

Arayüz (app.py) yalnızca bu sınıfı kullanır. Sınıf, "geçerli sohbet" kavramını
tutar: `add_message`, `messages` ve `clear` geçerli sohbet üzerinde çalışır.
Geçerli sohbet, ilk mesaj eklendiğinde oluşturulur; böylece boş sohbetler
listeyi doldurmaz.

`ChatStore()` varsayılan olarak bellekte çalışır (testler ve geçici kullanım).
Kalıcı kayıt için bir dosya yolu verilir: `ChatStore("data/chats.db")`.
"""

import sqlite3
from pathlib import Path

TITLE_MAX_LENGTH = 40

_SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%f', 'now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%f', 'now', 'localtime'))
);
CREATE TABLE IF NOT EXISTS messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role            TEXT NOT NULL,
    content         TEXT NOT NULL,
    model           TEXT,
    duration        REAL,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%f', 'now', 'localtime'))
);
CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id, id);
"""

# Mesaj sözlüğünde isteğe bağlı olarak bulunabilen alanlar (Issue #11 yanıt bilgileri)
_EXTRA_FIELDS = ("model", "duration")


def make_title(text: str) -> str:
    """İlk kullanıcı mesajından sohbet başlığı üretir."""
    title = " ".join(text.split())
    if len(title) > TITLE_MAX_LENGTH:
        title = title[: TITLE_MAX_LENGTH - 1].rstrip() + "…"
    return title or "Yeni sohbet"


class ChatStore:
    """SQLite destekli sohbet deposu."""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        if str(db_path) != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        # Streamlit her etkileşimde betiği farklı bir iş parçacığında çalıştırabilir
        self._db = sqlite3.connect(str(db_path), check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.executescript(_SCHEMA)
        self._current_id: int | None = None

    # --- Sohbet listesi ---

    def list_conversations(self) -> list[dict]:
        """Sohbetleri en son güncellenenden başlayarak listeler."""
        rows = self._db.execute(
            "SELECT c.id, c.title, c.created_at, c.updated_at FROM conversations c "
            # Son mesajın sırasına göre: zaman damgaları aynı milisaniyeye düşse bile kesin sıralama
            "ORDER BY COALESCE((SELECT MAX(m.id) FROM messages m WHERE m.conversation_id = c.id), 0) DESC, "
            "c.id DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    @property
    def current_id(self) -> int | None:
        """Geçerli sohbetin kimliği; henüz mesaj yoksa None."""
        return self._current_id

    def new_conversation(self) -> None:
        """Yeni (boş) bir sohbete geçer. Kayıt, ilk mesajla oluşturulur."""
        self._current_id = None

    def open_conversation(self, conversation_id: int) -> None:
        """Kayıtlı bir sohbeti geçerli sohbet yapar."""
        exists = self._db.execute(
            "SELECT 1 FROM conversations WHERE id = ?", (conversation_id,)
        ).fetchone()
        if exists is None:
            raise KeyError(f"Sohbet bulunamadı: {conversation_id}")
        self._current_id = conversation_id

    def open_latest(self) -> bool:
        """En son güncellenen sohbeti açar. Kayıtlı sohbet yoksa False döner."""
        conversations = self.list_conversations()
        if not conversations:
            return False
        self._current_id = conversations[0]["id"]
        return True

    def delete_conversation(self, conversation_id: int) -> None:
        """Sohbeti ve mesajlarını siler. Geçerli sohbet silinirse boş sohbete dönülür."""
        with self._db:
            self._db.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        if self._current_id == conversation_id:
            self._current_id = None

    # --- Geçerli sohbet ---

    @property
    def messages(self) -> list[dict]:
        """Geçerli sohbetin mesajları: [{"role", "content", ...}, ...]

        Asistan mesajlarında yanıt bilgileri (model, duration) de bulunabilir.
        """
        if self._current_id is None:
            return []
        rows = self._db.execute(
            "SELECT role, content, model, duration FROM messages "
            "WHERE conversation_id = ? ORDER BY id",
            (self._current_id,),
        ).fetchall()
        messages = []
        for row in rows:
            message = {"role": row["role"], "content": row["content"]}
            for field in _EXTRA_FIELDS:
                if row[field] is not None:
                    message[field] = row[field]
            messages.append(message)
        return messages

    def add_message(self, role: str, content: str, **extra) -> dict:
        """Geçerli sohbete mesaj ekler. extra: model, duration (Issue #11)."""
        unknown = set(extra) - set(_EXTRA_FIELDS)
        if unknown:
            raise TypeError(f"Bilinmeyen mesaj alanı: {', '.join(sorted(unknown))}")

        with self._db:
            if self._current_id is None:
                cursor = self._db.execute(
                    "INSERT INTO conversations (title) VALUES (?)",
                    (make_title(content) if role == "user" else "Yeni sohbet",),
                )
                self._current_id = cursor.lastrowid
            self._db.execute(
                "INSERT INTO messages (conversation_id, role, content, model, duration) "
                "VALUES (?, ?, ?, ?, ?)",
                (self._current_id, role, content, extra.get("model"), extra.get("duration")),
            )
            self._db.execute(
                "UPDATE conversations SET updated_at = strftime('%Y-%m-%d %H:%M:%f', 'now', 'localtime') "
                "WHERE id = ?",
                (self._current_id,),
            )
        return {"role": role, "content": content, **extra}

    def clear(self) -> None:
        """Geçerli sohbetin mesajlarını siler ve sohbeti listeden kaldırır."""
        if self._current_id is not None:
            self.delete_conversation(self._current_id)
