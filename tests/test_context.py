"""src/context.py birim testleri (Issue #9, FR-13). Çalıştırma: python -m pytest"""

from src.context import (
    CHARS_PER_TOKEN,
    MESSAGE_OVERHEAD_TOKENS,
    estimate_message_tokens,
    estimate_tokens,
    trim_history,
)


def msg(role: str, n_tokens: int) -> dict:
    """Yaklaşık n_tokens (rol payı dahil) tutan bir mesaj üretir."""
    chars = (n_tokens - MESSAGE_OVERHEAD_TOKENS) * CHARS_PER_TOKEN
    return {"role": role, "content": "a" * chars}


def test_estimate_tokens():
    assert estimate_tokens("") == 0
    assert estimate_tokens("a") == 1
    assert estimate_tokens("a" * CHARS_PER_TOKEN) == 1
    assert estimate_tokens("a" * (CHARS_PER_TOKEN + 1)) == 2


def test_estimate_message_tokens_includes_overhead():
    assert estimate_message_tokens({"role": "user", "content": ""}) == MESSAGE_OVERHEAD_TOKENS


def test_short_chat_is_not_trimmed():
    messages = [msg("user", 50), msg("assistant", 50), msg("user", 50)]
    kept, trimmed = trim_history(messages, "sistem", max_tokens=4096)
    assert kept == messages
    assert trimmed is False


def test_empty_history():
    assert trim_history([], "sistem") == ([], False)


def test_oldest_messages_are_dropped_first_and_order_is_kept():
    messages = [msg("user", 100), msg("assistant", 100), msg("user", 100), msg("assistant", 100), msg("user", 100)]
    # bütçe: 300 - 0 (cevap payı) - 0 (sistem) = 300 token => son 3 mesaj sığar
    kept, trimmed = trim_history(messages, "", max_tokens=300, reply_reserve=0)
    assert trimmed is True
    assert kept == messages[2:]


def test_last_message_is_always_sent_even_if_over_budget():
    huge = msg("user", 10_000)
    kept, trimmed = trim_history([msg("user", 50), msg("assistant", 50), huge], "sistem", max_tokens=1000)
    assert kept == [huge]
    assert trimmed is True


def test_system_prompt_is_part_of_the_budget():
    messages = [msg("user", 100), msg("user", 100), msg("user", 100)]
    prompt = "s" * (100 * CHARS_PER_TOKEN)  # 100 token
    without_prompt, _ = trim_history(messages, "", max_tokens=300, reply_reserve=0)
    with_prompt, trimmed = trim_history(messages, prompt, max_tokens=300, reply_reserve=0)
    assert len(without_prompt) == 3
    assert len(with_prompt) == 2
    assert trimmed is True


def test_reply_reserve_and_extra_tokens_reduce_budget():
    messages = [msg("user", 100), msg("user", 100), msg("user", 100)]
    kept, _ = trim_history(messages, "", max_tokens=300, reply_reserve=0)
    assert len(kept) == 3
    kept, _ = trim_history(messages, "", max_tokens=300, reply_reserve=100)
    assert len(kept) == 2
    kept, _ = trim_history(messages, "", max_tokens=300, reply_reserve=0, extra_tokens=100)
    assert len(kept) == 2


def test_history_never_starts_with_an_orphan_assistant_reply():
    messages = [msg("user", 100), msg("assistant", 100), msg("user", 100), msg("assistant", 100), msg("user", 100)]
    # 200 token bütçe: son iki mesaj (assistant, user) sığar ama başta yetim asistan kalmamalı
    kept, trimmed = trim_history(messages, "", max_tokens=200, reply_reserve=0)
    assert trimmed is True
    assert kept[0]["role"] == "user"
    assert kept == [messages[-1]]


def test_input_list_is_not_modified():
    messages = [msg("user", 100), msg("assistant", 100), msg("user", 100)]
    snapshot = list(messages)
    trim_history(messages, "", max_tokens=150, reply_reserve=0)
    assert messages == snapshot


def test_extra_message_fields_are_preserved():
    messages = [
        {"role": "user", "content": "merhaba"},
        {"role": "assistant", "content": "selam", "model": "gemma3:4b", "duration": 1.2},
        {"role": "user", "content": "nasılsın"},
    ]
    kept, trimmed = trim_history(messages, "sistem")
    assert kept[1]["model"] == "gemma3:4b"
    assert trimmed is False


def test_negative_budget_still_sends_last_message():
    messages = [msg("user", 100), msg("user", 100)]
    kept, trimmed = trim_history(messages, "x" * 30_000, max_tokens=1000)
    assert kept == [messages[-1]]
    assert trimmed is True
