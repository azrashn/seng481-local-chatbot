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
        """Mesaj listesi: [{"role": "user" | "assistant", "content": str, ...}, ...]

        Asistan mesajlarında yanıt bilgileri (model, duration) de bulunabilir.
        """
        return self._messages

    def add_message(self, role: str, content: str, **extra) -> dict:
        """Mesaj ekler. extra: model, duration gibi ek alanlar (Issue #11)."""
        message = {"role": role, "content": content, **extra}
        self._messages.append(message)
        return message

    def clear(self) -> None:
        self._messages.clear()
