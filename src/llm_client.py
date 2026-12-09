"""Ollama ile konuşan katman (Issue #7).

Streamlit'e bağımlı değildir; arayüz bu fonksiyonları çağırır.
"""

from collections.abc import Iterator

import ollama

from src.config import DEFAULT_MODEL, DEFAULT_TEMPERATURE
from src.errors import user_message


# Sohbet edemeyen embedding modelleri (RAG için, #12) listede gösterilmez (KK-1.2).
# Test planı, bulunan hata #9: nomic-embed-text seçilince "does not support chat" hatası.
EMBEDDING_MODEL_HINTS = ("embed", "minilm", "bge-")


def is_chat_model(name: str) -> bool:
    """Model adı bir embedding modeline ait değilse True."""
    base = name.split("/")[-1].lower()
    return not any(hint in base for hint in EMBEDDING_MODEL_HINTS)


def list_models_or_error() -> tuple[list[str], str | None]:
    """Yüklü Ollama modellerini ve varsa kullanıcıya gösterilecek hata mesajını döndürür.

    Ollama kapalıysa ([], "Ollama'ya bağlanılamadı…"), çalışıyor ama hiç model
    yoksa ([], "… ollama pull …") döner.
    """
    try:
        response = ollama.list()
        models = [m.model for m in response.models if is_chat_model(m.model)]
    except Exception as exc:
        return [], user_message(exc)
    if not models:
        return [], (
            "Yüklü model bulunamadı. Terminalde "
            f"`ollama pull {DEFAULT_MODEL}` komutuyla bir model indirin."
        )
    return models, None


def list_local_models() -> list[str]:
    """Bilgisayarda yüklü Ollama modellerini listeler.

    Ollama'ya ulaşılamazsa boş liste döner.
    """
    return list_models_or_error()[0]


def stream_chat(
    model: str,
    system_prompt: str,
    messages: list[dict],
    temperature: float = DEFAULT_TEMPERATURE,
) -> Iterator[str]:
    """Modele sistem promptu ve sohbet geçmişini gönderir, cevabı parça parça döndürür.

    Ollama'ya yalnızca rol ve içerik gider; mesajlardaki model, süre gibi
    ek alanlar (yanıt bilgileri) arayüze aittir ve gönderilmez.
    """
    history = [{"role": "system", "content": system_prompt}] + [
        {"role": m["role"], "content": m["content"]} for m in messages
    ]
    for chunk in ollama.chat(
        model=model,
        messages=history,
        stream=True,
        options={"temperature": temperature},
    ):
        yield chunk["message"]["content"]
