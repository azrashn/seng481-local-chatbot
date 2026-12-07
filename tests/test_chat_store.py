"""src/chat_store.py birim testleri (Issue #7, #8). Çalıştırma: python -m pytest

ChatStore PR #21 ile geliyor; o birleşene kadar bu testler atlanır. Testler
PR #21'deki inceleme yorumunda kararlaştırılan arayüzü kontrol eder:
`add_message(role, content, **extra)`, `messages`, `clear()`.
#8'de SQLite kaydı eklenince kalıcılık testleri buraya eklenecek (FR-7, FR-9).
"""

import pytest

chat_store = pytest.importorskip("src.chat_store", reason="ChatStore henüz main'de değil (PR #21)")
ChatStore = chat_store.ChatStore


@pytest.fixture
def store():
    return ChatStore()


def test_new_store_is_empty(store):
    assert store.messages == []


def test_messages_keep_order_role_and_content(store):
    store.add_message("user", "Merhaba, adım Belis.")
    store.add_message("assistant", "Merhaba Belis!")
    store.add_message("user", "Adım neydi?")
    assert [(m["role"], m["content"]) for m in store.messages] == [
        ("user", "Merhaba, adım Belis."),
        ("assistant", "Merhaba Belis!"),
        ("user", "Adım neydi?"),
    ]


def test_plain_message_has_only_role_and_content(store):
    store.add_message("user", "selam")
    assert store.messages[0] == {"role": "user", "content": "selam"}


def test_extra_fields_are_stored_with_message(store):
    # #20'deki yanıt bilgileri ve dışa aktarma bu alanlara bağlı (KK-2.3, FR-19)
    store.add_message("assistant", "cevap", model="gemma3:4b", duration=1.25)
    assert store.messages[0] == {
        "role": "assistant",
        "content": "cevap",
        "model": "gemma3:4b",
        "duration": 1.25,
    }


def test_clear_removes_all_messages(store):
    store.add_message("user", "a")
    store.add_message("assistant", "b", model="m", duration=0.1)
    store.clear()
    assert store.messages == []
    store.add_message("user", "yeni sohbet")
    assert len(store.messages) == 1


def test_separate_stores_do_not_share_messages():
    a, b = ChatStore(), ChatStore()
    a.add_message("user", "yalnızca a")
    assert b.messages == []


def test_messages_work_with_export(store):
    from export import export_chat

    store.add_message("user", "Soru?")
    store.add_message("assistant", "Cevap.", model="gemma3:4b", duration=2.0)
    text = export_chat(store.messages, "md")
    assert "## Kullanıcı\n\nSoru?" in text
    assert "Model: gemma3:4b · Yanıt süresi: 2.0 sn" in text
