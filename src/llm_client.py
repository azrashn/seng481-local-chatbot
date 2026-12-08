"""Ollama ile konuşan katman (Issue #7).

Streamlit'e bağımlı değildir; arayüz bu fonksiyonları çağırır.
"""

from collections.abc import Iterator

import ollama

from src.config import DEFAULT_TEMPERATURE


def list_local_models() -> list[str]:
    """Bilgisayarda yüklü Ollama modellerini listeler.

    Ollama'ya ulaşılamazsa boş liste döner.
    """
    try:
        response = ollama.list()
        return [m.model for m in response.models]
    except Exception:
        return []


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
