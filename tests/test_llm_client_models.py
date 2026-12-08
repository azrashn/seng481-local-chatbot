"""list_models_or_error testleri (Issue #9, FR-14). Çalıştırma: python -m pytest

Ollama çalışmadan koşar: `ollama` paketi sahte bir modülle değiştirilir.
"""

import importlib
import sys
import types

import pytest


def _load_llm_client(monkeypatch, models=None, error=None):
    fake = types.ModuleType("ollama")

    def list_():
        if error:
            raise error
        return types.SimpleNamespace(models=[types.SimpleNamespace(model=m) for m in models])

    fake.list = list_
    monkeypatch.setitem(sys.modules, "ollama", fake)
    sys.modules.pop("src.llm_client", None)
    module = importlib.import_module("src.llm_client")
    return module


@pytest.fixture(autouse=True)
def _cleanup():
    yield
    sys.modules.pop("src.llm_client", None)


def test_returns_models_without_error(monkeypatch):
    llm = _load_llm_client(monkeypatch, models=["gemma3:4b"])
    assert llm.list_models_or_error() == (["gemma3:4b"], None)


def test_ollama_down_gives_start_ollama_message(monkeypatch):
    llm = _load_llm_client(monkeypatch, error=ConnectionError("Failed to connect to Ollama"))
    models, error = llm.list_models_or_error()
    assert models == []
    assert "ollama serve" in error


def test_no_models_installed_gives_pull_message(monkeypatch):
    llm = _load_llm_client(monkeypatch, models=[])
    models, error = llm.list_models_or_error()
    assert models == []
    assert "ollama pull" in error


def test_list_local_models_still_returns_empty_list_on_error(monkeypatch):
    llm = _load_llm_client(monkeypatch, error=RuntimeError("beklenmeyen"))
    assert llm.list_local_models() == []
