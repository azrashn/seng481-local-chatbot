"""src/llm_client.py birim testleri (Issue #7, FR-1, FR-4, FR-5, FR-11). Çalıştırma: python -m pytest

Ollama çalışmadan koşar: `ollama` paketi sahte bir modülle değiştirilir.
llm_client PR #21 ile geliyor; o birleşene kadar bu testler atlanır.
Kontrol edilen arayüz PR #21 inceleme yorumundan:
`stream_chat(model, system_prompt, messages, temperature)` modele yalnızca
`role` ve `content` gönderir ve temperature'ı `options` ile iletir.
"""

import importlib
import importlib.util
import sys
import types

import pytest

if importlib.util.find_spec("src.llm_client") is None:
    pytest.skip("llm_client henüz main'de değil (PR #21)", allow_module_level=True)


class FakeOllama(types.ModuleType):
    """ollama.list / ollama.chat çağrılarını kaydeden sahte modül."""

    def __init__(self, models=("gemma3:4b", "qwen3:8b"), chunks=("Mer", "ha", "ba!"), error=None):
        super().__init__("ollama")
        self.models = models
        self.chunks = chunks
        self.error = error
        self.chat_calls = []

    def list(self):
        if self.error:
            raise self.error
        return types.SimpleNamespace(models=[types.SimpleNamespace(model=m) for m in self.models])

    def chat(self, **kwargs):
        self.chat_calls.append(kwargs)
        if self.error:
            raise self.error
        return iter({"message": {"role": "assistant", "content": c}} for c in self.chunks)


@pytest.fixture
def fake_ollama(monkeypatch):
    fake = FakeOllama()
    monkeypatch.setitem(sys.modules, "ollama", fake)
    return fake


@pytest.fixture
def llm(fake_ollama):
    sys.modules.pop("src.llm_client", None)
    module = importlib.import_module("src.llm_client")
    yield module
    sys.modules.pop("src.llm_client", None)


HISTORY = [
    {"role": "user", "content": "Merhaba"},
    {"role": "assistant", "content": "Selam!", "model": "gemma3:4b", "duration": 0.8},
    {"role": "user", "content": "Nasılsın?"},
]


def test_list_local_models(llm):
    assert llm.list_local_models() == ["gemma3:4b", "qwen3:8b"]


def test_embedding_models_are_not_listed(llm, fake_ollama):
    # KK-1.2; test planı, bulunan hata #9
    fake_ollama.models = ("gemma3:4b", "nomic-embed-text:latest", "mxbai-embed-large", "qwen3:8b")
    assert llm.list_local_models() == ["gemma3:4b", "qwen3:8b"]


def test_only_embedding_model_installed_counts_as_no_model(llm, fake_ollama):
    fake_ollama.models = ("nomic-embed-text:latest",)
    models, error = llm.list_models_or_error()
    assert models == [] and "ollama pull" in error


def test_list_local_models_returns_empty_when_ollama_is_down(llm, fake_ollama):
    fake_ollama.error = ConnectionError("Failed to connect to Ollama")
    assert llm.list_local_models() == []


def test_stream_chat_yields_chunks_in_order(llm):
    parts = list(llm.stream_chat(model="gemma3:4b", system_prompt="Türkçe cevap ver.",
                                 messages=HISTORY, temperature=0.7))
    assert parts == ["Mer", "ha", "ba!"]
    assert "".join(parts) == "Merhaba!"


def test_stream_chat_sends_system_prompt_first_and_streams(llm, fake_ollama):
    list(llm.stream_chat(model="gemma3:4b", system_prompt="Türkçe cevap ver.",
                         messages=HISTORY, temperature=0.7))
    call = fake_ollama.chat_calls[0]
    assert call["model"] == "gemma3:4b"
    assert call["stream"] is True
    assert call["messages"][0] == {"role": "system", "content": "Türkçe cevap ver."}
    assert [m["content"] for m in call["messages"][1:]] == ["Merhaba", "Selam!", "Nasılsın?"]


def test_stream_chat_sends_only_role_and_content(llm, fake_ollama):
    # Yanıt bilgileri (model, duration) modele gitmemeli (PR #21 inceleme, madde 1)
    list(llm.stream_chat(model="gemma3:4b", system_prompt="s", messages=HISTORY, temperature=0.7))
    sent = fake_ollama.chat_calls[0]["messages"]
    assert all(set(m) == {"role", "content"} for m in sent)
    assert "model" in HISTORY[1]  # gelen liste değiştirilmez


@pytest.mark.parametrize("temperature", [0.0, 0.7, 1.5])
def test_stream_chat_passes_temperature(llm, fake_ollama, temperature):
    list(llm.stream_chat(model="gemma3:4b", system_prompt="s", messages=HISTORY,
                         temperature=temperature))
    assert fake_ollama.chat_calls[0]["options"]["temperature"] == temperature


def test_stream_chat_does_not_swallow_errors(llm, fake_ollama):
    # Hatalar arayüzde #9'daki user_message() ile Türkçe mesaja çevrilecek
    fake_ollama.error = ConnectionError("Failed to connect to Ollama")
    with pytest.raises(ConnectionError):
        list(llm.stream_chat(model="gemma3:4b", system_prompt="s", messages=HISTORY,
                             temperature=0.7))
