"""Ollama ile konuşan katman (Issue #7).

Streamlit'e bağımlı değildir; arayüz bu fonksiyonları çağırır.
"""

from collections.abc import Iterator

import ollama


def list_local_models() -> list[str]:
    """Bilgisayarda yüklü Ollama modellerini listeler.

    Ollama'ya ulaşılamazsa boş liste döner.
    """
    try:
        response = ollama.list()
        return [m.model for m in response.models]
    except Exception:
        return []


def stream_chat(model: str, system_prompt: str, messages: list[dict]) -> Iterator[str]:
    """Modele sistem promptu ve sohbet geçmişini gönderir, cevabı parça parça döndürür."""
    full_history = [{"role": "system", "content": system_prompt}] + messages
    for chunk in ollama.chat(model=model, messages=full_history, stream=True):
        yield chunk["message"]["content"]
