"""SQLite kaydı testleri (Issue #8). Çalıştırma: python -m pytest"""

import sqlite3

import pytest

from src.chat_store import ChatStore, make_title


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "chats.db"


def test_messages_survive_reopening_the_database(db_path):
    store = ChatStore(db_path)
    store.add_message("user", "Merhaba")
    store.add_message("assistant", "Selam!", model="gemma3:4b", duration=1.5)

    reopened = ChatStore(db_path)
    assert reopened.messages == []  # henüz bir sohbet açılmadı
    assert reopened.open_latest() is True
    assert reopened.messages == [
        {"role": "user", "content": "Merhaba"},
        {"role": "assistant", "content": "Selam!", "model": "gemma3:4b", "duration": 1.5},
    ]


def test_open_latest_returns_false_when_database_is_empty(db_path):
    assert ChatStore(db_path).open_latest() is False


def test_conversation_is_created_with_first_message_only(db_path):
    store = ChatStore(db_path)
    store.new_conversation()
    assert store.list_conversations() == []
    store.add_message("user", "ilk mesaj")
    assert len(store.list_conversations()) == 1


def test_title_comes_from_first_user_message(db_path):
    store = ChatStore(db_path)
    store.add_message("user", "Python'da liste nasıl sıralanır?")
    assert store.list_conversations()[0]["title"] == "Python'da liste nasıl sıralanır?"


def test_make_title_shortens_and_cleans_whitespace():
    assert make_title("  a \n b  ") == "a b"
    long = make_title("x" * 100)
    assert len(long) == 40 and long.endswith("…")
    assert make_title("   ") == "Yeni sohbet"


def test_new_conversation_keeps_old_one_and_switches(db_path):
    store = ChatStore(db_path)
    store.add_message("user", "birinci")
    first = store.current_id
    store.new_conversation()
    assert store.messages == []
    store.add_message("user", "ikinci")
    assert store.current_id != first
    assert [c["title"] for c in store.list_conversations()] == ["ikinci", "birinci"]


def test_open_conversation_loads_its_messages(db_path):
    store = ChatStore(db_path)
    store.add_message("user", "birinci")
    first = store.current_id
    store.new_conversation()
    store.add_message("user", "ikinci")

    store.open_conversation(first)
    assert [m["content"] for m in store.messages] == ["birinci"]


def test_open_unknown_conversation_raises(db_path):
    with pytest.raises(KeyError):
        ChatStore(db_path).open_conversation(999)


def test_adding_message_moves_conversation_to_top_of_list(db_path):
    store = ChatStore(db_path)
    store.add_message("user", "eski")
    old = store.current_id
    store.new_conversation()
    store.add_message("user", "yeni")
    store.open_conversation(old)
    store.add_message("assistant", "cevap")
    assert store.list_conversations()[0]["id"] == old


def test_delete_conversation_removes_its_messages(db_path):
    store = ChatStore(db_path)
    store.add_message("user", "silinecek")
    store.add_message("assistant", "cevap")
    doomed = store.current_id
    store.new_conversation()
    store.add_message("user", "kalacak")

    store.delete_conversation(doomed)

    assert [c["title"] for c in store.list_conversations()] == ["kalacak"]
    raw = sqlite3.connect(db_path)
    assert raw.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 1


def test_deleting_current_conversation_returns_to_empty_chat(db_path):
    store = ChatStore(db_path)
    store.add_message("user", "a")
    store.delete_conversation(store.current_id)
    assert store.current_id is None
    assert store.messages == []


def test_clear_deletes_current_conversation(db_path):
    store = ChatStore(db_path)
    store.add_message("user", "a")
    store.clear()
    assert store.messages == []
    assert store.list_conversations() == []


def test_unknown_extra_field_is_rejected(db_path):
    with pytest.raises(TypeError):
        ChatStore(db_path).add_message("user", "x", foo=1)


def test_database_folder_is_created(tmp_path):
    ChatStore(tmp_path / "data" / "chats.db").add_message("user", "x")
    assert (tmp_path / "data" / "chats.db").exists()
