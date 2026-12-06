"""Sohbet geçmişini tutan katman (Issue #7).

Şimdilik geçmiş bellekte tutulur. Issue #8'de aynı arayüzün arkasına SQLite
kaydı eklenecek; app.py bu sınıfın metotlarını kullandığı için arayüz değişmeyecek.
"""


class ChatStore:
    """Tek bir sohbetin mesajlarını tutar."""

    def __init__(self) -> None:
        self._messages: list[dict] = []

    @property
    def messages(self) -> list[dict]:
        """Mesaj listesi: [{"role": "user" | "assistant", "content": str}, ...]"""
        return self._messages

    def add_message(self, role: str, content: str) -> None:
        self._messages.append({"role": role, "content": content})

    def clear(self) -> None:
        self._messages.clear()
