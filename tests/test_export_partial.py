"""Süresi olmayan asistan mesajları (Issue #9): yarım kalan cevap ve eski kayıtlar.

`model` alanı olup `duration` olmayan mesaj uygulamayı ve dışa aktarmayı çökertmemeli.
"""

import json

import pytest

from export import EXPORT_FORMATS, export_chat, format_response_info
from src.chat_store import ChatStore

MESSAGES = [
    {"role": "user", "content": "Soru?"},
    {"role": "assistant", "content": "Yarım cevap\n\n⚠️ _Cevap yarıda kesildi._", "model": "gemma3:4b"},
]


def test_response_info_without_duration_shows_only_model():
    assert format_response_info({"role": "assistant", "content": "x", "model": "m"}) == "Model: m"


def test_response_info_with_duration_is_unchanged():
    msg = {"role": "assistant", "content": "x", "model": "m", "duration": 1.25}
    assert format_response_info(msg) == "Model: m · Yanıt süresi: 1.2 sn"


@pytest.mark.parametrize("fmt", list(EXPORT_FORMATS))
def test_export_works_when_duration_is_missing(fmt):
    text = export_chat(MESSAGES, fmt)
    assert "Yarım cevap" in text


def test_json_export_omits_duration_when_missing():
    data = json.loads(export_chat(MESSAGES, "json"))
    assistant = data["messages"][1]
    assert assistant["model"] == "gemma3:4b"
    assert "duration_seconds" not in assistant


def test_partial_message_round_trips_through_database(tmp_path):
    store = ChatStore(tmp_path / "chats.db")
    store.add_message("user", "Soru?")
    store.add_message("assistant", "Yarım", model="gemma3:4b", duration=0.4)

    reopened = ChatStore(tmp_path / "chats.db")
    reopened.open_latest()
    for msg in reopened.messages:
        if "model" in msg:
            format_response_info(msg)
    export_chat(reopened.messages, "md")
