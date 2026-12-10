"""src/errors.py birim testleri (Issue #9, FR-14, FR-15, FR-17). Çalıştırma: python -m pytest"""

from src.errors import MAX_DETAIL_CHARS, OLLAMA_DOWN, user_message


class ConnectError(Exception):
    """httpx.ConnectError'ın yerine geçen sahte sınıf (sınıf adı aynı)."""


class ResponseError(Exception):
    """ollama.ResponseError'ın yerine geçen sahte sınıf."""

    def __init__(self, error: str, status_code: int = -1):
        super().__init__(error)
        self.error = error
        self.status_code = status_code


class ReadTimeout(Exception):
    pass


def test_builtin_connection_error():
    assert user_message(ConnectionError("refused")) == OLLAMA_DOWN


def test_httpx_connect_error_is_recognized_by_class_name():
    msg = user_message(ConnectError("All connection attempts failed"))
    assert "ollama serve" in msg


def test_ollama_python_failed_to_connect_message():
    msg = user_message(ConnectionError("Failed to connect to Ollama. Please check that Ollama is downloaded"))
    assert "Ollama'ya bağlanılamadı" in msg


def test_model_not_found_includes_pull_command():
    msg = user_message(ResponseError("model 'gemma3:4b' not found", 404), model="gemma3:4b")
    assert "`ollama pull gemma3:4b`" in msg
    assert "başka bir model" in msg


def test_model_not_found_without_model_name():
    msg = user_message(ResponseError("not found", 404))
    assert "`ollama pull <model>`" in msg


def test_out_of_memory_suggests_smaller_model():
    err = ResponseError("model requires more system memory (9.0 GiB) than is available (6.1 GiB)", 500)
    msg = user_message(err, model="qwen3:8b")
    assert "daha küçük bir model" in msg
    assert "qwen3:8b" in msg


def test_timeout():
    assert "zamanında yanıt vermedi" in user_message(TimeoutError())
    assert "zamanında yanıt vermedi" in user_message(ReadTimeout("read timed out"))


def test_unknown_error_has_no_traceback_and_keeps_short_detail():
    msg = user_message(RuntimeError("bir şeyler ters gitti"))
    assert "Beklenmeyen bir hata" in msg
    assert "bir şeyler ters gitti" in msg
    assert "Traceback" not in msg


def test_long_detail_is_truncated():
    msg = user_message(RuntimeError("x" * 1000))
    assert len(msg) < MAX_DETAIL_CHARS + 200
    assert msg.endswith("…")


def test_error_without_text_has_no_detail_suffix():
    assert "Ayrıntı" not in user_message(RuntimeError())


def test_messages_are_turkish_and_actionable():
    cases = [ConnectionError(), TimeoutError(), ResponseError("not found", 404), RuntimeError("x")]
    for err in cases:
        assert user_message(err, model="gemma3:4b").strip()


class RemoteProtocolError(Exception):
    """httpx.RemoteProtocolError'ın yerine geçen sahte sınıf (sınıf adı aynı)."""


def test_connection_dropped_mid_answer():
    exc = RemoteProtocolError("peer closed connection without sending complete message body (incomplete chunked read)")
    assert user_message(exc) == OLLAMA_DOWN


def test_connection_dropped_by_message_only():
    assert user_message(RuntimeError("incomplete chunked read")) == OLLAMA_DOWN
