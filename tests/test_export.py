"""export.py birim testleri (Issue #11, FR-18, FR-19). Çalıştırma: python -m pytest"""

import json
from datetime import datetime

import pytest

from export import EXPORT_FORMATS, ROLE_LABELS, export_chat, format_response_info

CHAT = [
    {"role": "user", "content": "Merhaba, adım Belis."},
    {"role": "assistant", "content": "Merhaba Belis! Size nasıl yardımcı olabilirim?",
     "model": "gemma3:4b", "duration": 1.234},
    {"role": "user", "content": "Çağrı, ğüşıöç İĞÜŞÖÇ yazabiliyor musun?"},
    {"role": "assistant", "content": "Evet: ğüşıöç İĞÜŞÖÇ", "model": "qwen3:8b", "duration": 7.86},
]


def test_format_response_info():
    assert format_response_info(CHAT[1]) == "Model: gemma3:4b · Yanıt süresi: 1.2 sn"
    assert format_response_info({"model": "m", "duration": 0.04}) == "Model: m · Yanıt süresi: 0.0 sn"


@pytest.mark.parametrize("fmt", ["md", "txt"])
def test_formats_have_mime_types(fmt):
    assert EXPORT_FORMATS[fmt].startswith("text/")


def test_markdown_export_keeps_order_roles_and_response_info():
    text = export_chat(CHAT, "md")
    assert text.startswith("# Sohbet dökümü\n")
    assert text.endswith("\n")
    # Mesajlar sırayla ve rol etiketleriyle (KK-18.1)
    positions = [text.index(m["content"]) for m in CHAT]
    assert positions == sorted(positions)
    assert text.count("## Kullanıcı") == 2
    assert text.count("## Asistan") == 2
    # Yalnızca asistan cevaplarında yanıt bilgisi (FR-19)
    assert "_Model: gemma3:4b · Yanıt süresi: 1.2 sn_" in text
    assert "_Model: qwen3:8b · Yanıt süresi: 7.9 sn_" in text
    assert text.count("Model:") == 2


def test_text_export_uses_plain_labels():
    text = export_chat(CHAT, "txt")
    assert text.startswith("SOHBET DÖKÜMÜ\n")
    assert "[Kullanıcı]\n\nMerhaba, adım Belis." in text
    assert "(Model: gemma3:4b · Yanıt süresi: 1.2 sn)" in text
    assert "#" not in text and "_Model" not in text


@pytest.mark.parametrize("fmt", ["md", "txt"])
def test_turkish_characters_survive_utf8_roundtrip(fmt):
    # KK-18.3: dosya UTF-8 olarak yazılıp okunduğunda Türkçe karakterler bozulmaz
    text = export_chat(CHAT, fmt)
    assert text.encode("utf-8").decode("utf-8") == text
    assert "ğüşıöç İĞÜŞÖÇ" in text


def test_empty_chat_exports_only_header():
    assert export_chat([], "md") == "# Sohbet dökümü\n"
    assert export_chat([], "txt") == "SOHBET DÖKÜMÜ\n"


def test_unknown_role_is_written_as_is():
    text = export_chat([{"role": "system", "content": "talimat"}], "md")
    assert "## system" in text
    assert set(ROLE_LABELS) == {"user", "assistant"}


# --- JSON (#23 ile geliyor; o birleşene kadar atlanır) ----------------------


@pytest.fixture
def json_export():
    if "json" not in EXPORT_FORMATS:
        pytest.skip("JSON dışa aktarma henüz main'de değil (PR #23)")
    return json.loads(export_chat(CHAT, "json"))


def test_json_export_is_valid_and_complete(json_export):
    assert EXPORT_FORMATS["json"] == "application/json"
    msgs = json_export["messages"]
    assert [m["role"] for m in msgs] == ["user", "assistant", "user", "assistant"]
    assert [m["content"] for m in msgs] == [m["content"] for m in CHAT]
    assert msgs[1]["model"] == "gemma3:4b"
    assert msgs[1]["duration_seconds"] == 1.234
    assert "model" not in msgs[0] and "duration" not in msgs[1]


def test_json_export_has_date_and_last_model(json_export):
    exported = datetime.fromisoformat(json_export["exported_at"])
    assert exported.tzinfo is not None
    assert json_export["model"] == "qwen3:8b"


def test_json_export_keeps_turkish_characters_readable():
    if "json" not in EXPORT_FORMATS:
        pytest.skip("JSON dışa aktarma henüz main'de değil (PR #23)")
    text = export_chat(CHAT, "json")
    assert "ğüşıöç İĞÜŞÖÇ" in text  # ğ gibi kaçış dizileri yok
    assert json.loads(export_chat([], "json"))["model"] is None
