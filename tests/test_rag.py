"""src/rag.py birim testleri (Issue #12, FR-20…FR-24). Çalıştırma: python -m pytest

Ollama ve ChromaDB gerekmez: embedding için kelime tabanlı sahte bir fonksiyon,
koleksiyon için ChromaDB'nin kullandığımız metotlarını taklit eden bellek içi bir
sınıf kullanılır. Gerçek ChromaDB ile çalışan test, chromadb kuruluysa koşar.

tests/data/ornek-belge.pdf: 3 sayfalık kurgusal bir kütüphane yönergesi
(1: çalışma saatleri, 2: ödünç alma ve gecikme bedeli, 3: grup çalışma odaları).
"""

import io
import math
import re
import sys
import types
import zlib
from pathlib import Path

import pytest
from pypdf import PdfReader, PdfWriter

from src import rag
from src.rag import (
    answer_with_sources,
    rag_messages,
    BROKEN_MSG,
    ENCRYPTED_MSG,
    NO_TEXT_MSG,
    NOT_FOUND_ANSWER,
    Chunk,
    DocumentIndex,
    EmbeddingError,
    InvalidFileError,
    Page,
    PdfReadError,
    Source,
    build_rag_prompt,
    chunk_pages,
    cited_sources,
    clean_text,
    document_id,
    extract_pages,
    format_sources,
    ollama_embedder,
    read_pdf,
    split_text,
    validate_upload,
)

SAMPLE_PDF = Path(__file__).parent / "data" / "ornek-belge.pdf"


# --- Yardımcılar -------------------------------------------------------------


def words(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


class FakeEmbedder:
    """Kelime torbası vektörü üretir; ortak kelimesi çok olan metinler birbirine yakındır.

    Önekleri ("search_document: " vb.) ve Türkçe ekleri kabaca atar: her kelimenin
    ilk 5 harfi kullanılır ("gecikme"/"gecikmeli" -> "gecik").
    """

    DIM = 512
    PREFIX = re.compile(r"^search_(document|query): ")

    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def __call__(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(list(texts))
        return [self._vector(t) for t in texts]

    def _vector(self, text: str) -> list[float]:
        vec = [0.0] * self.DIM
        for w in words(self.PREFIX.sub("", text)):
            if len(w) > 2:
                vec[zlib.crc32(w[:5].encode()) % self.DIM] += 1.0
        return vec


def cosine_distance(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return 1.0 if na == 0 or nb == 0 else 1.0 - dot / (na * nb)


class FakeCollection:
    """ChromaDB Collection'ın rag.py'de kullanılan kısmını taklit eder."""

    def __init__(self) -> None:
        self.rows: dict[str, dict] = {}

    @staticmethod
    def _match(meta: dict, where: dict | None) -> bool:
        if not where:
            return True
        (key, cond), = where.items()
        if isinstance(cond, dict):
            return meta[key] in cond["$in"]
        return meta[key] == cond

    def add(self, ids, documents, embeddings, metadatas):
        assert len(ids) == len(documents) == len(embeddings) == len(metadatas)
        for meta in metadatas:  # ChromaDB yalnızca bu türleri kabul eder
            assert all(isinstance(v, (str, int, float, bool)) for v in meta.values())
        for i, d, e, m in zip(ids, documents, embeddings, metadatas):
            assert i not in self.rows, "aynı id iki kez eklendi"
            self.rows[i] = {"document": d, "embedding": e, "metadata": m}

    def count(self) -> int:
        return len(self.rows)

    def get(self, where=None, limit=None, include=None):
        rows = [r for r in self.rows.values() if self._match(r["metadata"], where)]
        if limit is not None:
            rows = rows[:limit]
        return {"ids": [], "metadatas": [r["metadata"] for r in rows]}

    def delete(self, where):
        for key in [k for k, r in self.rows.items() if self._match(r["metadata"], where)]:
            del self.rows[key]

    def query(self, query_embeddings, n_results, where=None, include=None):
        assert n_results <= self.count(), "ChromaDB'de n_results kayıt sayısını aşmamalı"
        q = query_embeddings[0]
        rows = [r for r in self.rows.values() if self._match(r["metadata"], where)]
        scored = sorted(rows, key=lambda r: cosine_distance(q, r["embedding"]))[:n_results]
        return {
            "documents": [[r["document"] for r in scored]],
            "metadatas": [[r["metadata"] for r in scored]],
            "distances": [[cosine_distance(q, r["embedding"]) for r in scored]],
        }


def make_pdf(*, blank_pages: int = 0, password: str | None = None, owner_only: bool = False) -> bytes:
    """Örnek PDF'ten türetilmiş test PDF'i üretir (boş sayfalı veya şifreli)."""
    writer = PdfWriter()
    if blank_pages:
        for _ in range(blank_pages):
            writer.add_blank_page(width=200, height=200)
    else:
        for page in PdfReader(SAMPLE_PDF).pages:
            writer.add_page(page)
    if password is not None:
        writer.encrypt(user_password="" if owner_only else password, owner_password=password)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


@pytest.fixture
def sample_bytes() -> bytes:
    return SAMPLE_PDF.read_bytes()


@pytest.fixture
def embedder() -> FakeEmbedder:
    return FakeEmbedder()


@pytest.fixture
def index(embedder) -> DocumentIndex:
    return DocumentIndex(FakeCollection(), embedder)


# --- Dosya kontrolü (KK-20.1, KK-20.2) ----------------------------------------


def test_validate_upload_accepts_pdf_case_insensitive():
    validate_upload("Ders Notu.PDF", 1024)


def test_validate_upload_rejects_non_pdf():
    with pytest.raises(InvalidFileError, match="PDF dosyası değil"):
        validate_upload("notlar.docx", 1024)


def test_validate_upload_rejects_too_big():
    with pytest.raises(InvalidFileError, match="en fazla 20 MB"):
        validate_upload("buyuk.pdf", 21 * 1024 * 1024)
    validate_upload("sinirda.pdf", 20 * 1024 * 1024)


# --- Metin çıkarma (FR-21, KK-20.3) -----------------------------------------


def test_clean_text_joins_hyphenated_words_and_spaces():
    assert clean_text("bağ-\nlam  penceresi\n\nve   token") == "bağlam penceresi ve token"
    assert clean_text("  \n ") == ""


def test_read_sample_pdf_keeps_page_numbers_and_turkish_letters():
    pages, total = read_pdf(SAMPLE_PDF)
    assert total == 3
    assert [p.number for p in pages] == [1, 2, 3]
    assert "cumartesi" in pages[0].text
    assert "15 gündür" in pages[1].text
    assert "Grup Çalışma Odaları" in pages[2].text
    assert all("\n" not in p.text for p in pages)


def test_extract_pages_accepts_bytes(sample_bytes):
    assert [p.number for p in extract_pages(sample_bytes)] == [1, 2, 3]


def test_pdf_without_text_gives_clear_error():
    with pytest.raises(PdfReadError) as err:
        read_pdf(make_pdf(blank_pages=2))
    assert str(err.value) == NO_TEXT_MSG


def test_broken_pdf_gives_clear_error():
    with pytest.raises(PdfReadError) as err:
        read_pdf(b"%PDF-1.4 bu bir pdf degil")
    assert str(err.value) == BROKEN_MSG


def test_password_protected_pdf_gives_clear_error():
    pytest.importorskip("cryptography", reason="pypdf AES şifrelemesi için gerekli")
    with pytest.raises(PdfReadError) as err:
        read_pdf(make_pdf(password="1234"))
    assert str(err.value) == ENCRYPTED_MSG


def test_pdf_with_only_owner_password_is_readable():
    pytest.importorskip("cryptography", reason="pypdf AES şifrelemesi için gerekli")
    pages, total = read_pdf(make_pdf(password="1234", owner_only=True))
    assert total == 3 and len(pages) == 3


# --- Parçalara bölme -----------------------------------------------------


LONG_TEXT = " ".join(
    f"Bu {i}. cümle parçalama testinde kullanılan örnek bir cümledir." for i in range(60)
)


def test_split_text_empty_and_short():
    assert split_text("   ") == []
    assert split_text("Kısa bir metin.") == ["Kısa bir metin."]


@pytest.mark.parametrize("size,overlap", [(800, 150), (200, 50), (120, 0)])
def test_split_text_respects_size_and_covers_text(size, overlap):
    pieces = split_text(LONG_TEXT, size, overlap)
    assert len(pieces) > 1
    assert all(len(p) <= size for p in pieces)
    assert pieces[0] == LONG_TEXT[: len(pieces[0])]
    assert LONG_TEXT.endswith(pieces[-1])
    # Hiçbir kelime kaybolmaz ve kelimeler ortadan bölünmez
    joined = set(words(" ".join(pieces)))
    assert joined == set(words(LONG_TEXT))


def test_split_text_prefers_sentence_end():
    pieces = split_text(LONG_TEXT, 200, 0)
    assert all(p.endswith(".") for p in pieces)


def test_split_text_overlap_repeats_end_of_previous_piece():
    pieces = split_text(LONG_TEXT, 200, 50)
    for prev, nxt in zip(pieces, pieces[1:]):
        first_word = nxt.split()[0]
        assert first_word in prev[-60:]


def test_split_text_does_not_end_sentences_at_ordinal_numbers():
    pieces = split_text(LONG_TEXT, 200, 0)
    assert not any(re.search(r"\d\.$", p) for p in pieces)  # "Bu 3." gibi bitmez


def test_split_text_overlap_starts_at_sentence_start():
    pieces = split_text(LONG_TEXT, 200, 80)
    assert all(p.startswith("Bu ") for p in pieces)  # her parça tam bir cümleyle başlar
    for prev, nxt in zip(pieces, pieces[1:]):
        first_sentence = re.split(r"(?<!\d)\. ", nxt)[0] + "."
        assert prev.endswith(first_sentence)  # önceki parçanın son cümlesi tekrarlanır


def test_split_text_hard_cuts_text_without_spaces():
    pieces = split_text("a" * 250, 100, 10)
    assert all(len(p) <= 100 for p in pieces)
    assert pieces[-1].endswith("a")


@pytest.mark.parametrize("size,overlap", [(0, 0), (100, 100), (100, -1)])
def test_split_text_rejects_bad_arguments(size, overlap):
    with pytest.raises(ValueError):
        split_text("metin", size, overlap)


def test_chunk_pages_keeps_page_of_each_chunk():
    pages = [Page(1, "Birinci sayfa."), Page(4, LONG_TEXT)]
    chunks = chunk_pages(pages, size=300, overlap=50)
    assert chunks[0] == Chunk("Birinci sayfa.", page=1, index=0)
    assert {c.page for c in chunks[1:]} == {4}
    assert [c.index for c in chunks] == list(range(len(chunks)))


def test_document_id_depends_only_on_content(sample_bytes):
    assert document_id(sample_bytes) == document_id(bytes(sample_bytes))
    assert document_id(sample_bytes) != document_id(sample_bytes + b" ")
    assert len(document_id(b"x")) == 16


# --- İndeksleme (FR-21, FR-24) -------------------------------------------------


def test_add_pdf_indexes_all_chunks_with_metadata(index, embedder, sample_bytes):
    progress = []
    info = index.add_pdf(sample_bytes, "kutuphane.pdf", progress=lambda r, m: progress.append(r))

    assert info.name == "kutuphane.pdf"
    assert info.pages == 3
    assert info.chunks == index.collection.count() > 3  # 2. sayfa iki parçaya bölünür
    assert info.already_indexed is False
    assert progress[0] == 0.0 and progress[-1] == 1.0
    assert progress == sorted(progress)

    metas = [r["metadata"] for r in index.collection.rows.values()]
    assert {m["page"] for m in metas} == {1, 2, 3}
    assert {m["doc_id"] for m in metas} == {info.doc_id}
    # Belge parçalarına embedding modelinin belge öneki eklenir
    assert all(t.startswith("search_document: ") for t in embedder.calls[0])


def test_adding_same_pdf_twice_does_not_duplicate(index, embedder, sample_bytes):
    first = index.add_pdf(sample_bytes, "kutuphane.pdf")
    calls = len(embedder.calls)
    again = index.add_pdf(sample_bytes, "baska-ad.pdf")
    assert again.already_indexed is True
    assert again.doc_id == first.doc_id and again.name == "kutuphane.pdf"
    assert index.collection.count() == first.chunks
    assert len(embedder.calls) == calls  # yeniden embedding üretilmez


def test_invalid_upload_adds_nothing(index):
    with pytest.raises(InvalidFileError):
        index.add_pdf(b"metin", "notlar.txt")
    with pytest.raises(PdfReadError):
        index.add_pdf(make_pdf(blank_pages=1), "taranmis.pdf")
    assert index.collection.count() == 0


def test_embedder_returning_wrong_count_is_reported(sample_bytes):
    broken = DocumentIndex(FakeCollection(), lambda texts: [[1.0]])
    with pytest.raises(EmbeddingError):
        broken.add_pdf(sample_bytes, "kutuphane.pdf")
    assert broken.collection.count() == 0


def test_list_and_delete_documents(index, sample_bytes):
    a = index.add_pdf(sample_bytes, "kutuphane.pdf")
    b = index.add_pdf(sample_bytes + b"\n", "kopya.pdf")  # farklı içerik
    listed = index.list_documents()
    assert {d.doc_id for d in listed} == {a.doc_id, b.doc_id}
    assert all(d.pages == 3 for d in listed)

    index.delete_document(a.doc_id)
    assert [d.doc_id for d in index.list_documents()] == [b.doc_id]
    assert index.collection.count() == b.chunks


# --- Arama (FR-22) ------------------------------------------------------------


@pytest.mark.parametrize(
    "question,page",
    [
        ("Kitabı geç getirirsem günlük gecikme bedeli ne kadar?", 2),
        ("Kütüphane cumartesi günleri saat kaça kadar açık?", 1),
        ("Grup çalışma odası rezervasyonu en fazla kaç saat?", 3),
    ],
)
def test_search_finds_the_right_page(index, sample_bytes, question, page):
    index.add_pdf(sample_bytes, "kutuphane.pdf")
    sources = index.search(question, k=2)
    assert len(sources) == 2
    assert sources[0].page == page
    assert sources[0].doc_name == "kutuphane.pdf"
    assert sources[0].distance <= sources[1].distance


def test_search_uses_query_prefix(index, embedder, sample_bytes):
    index.add_pdf(sample_bytes, "kutuphane.pdf")
    index.search("gecikme bedeli")
    assert embedder.calls[-1] == ["search_query: gecikme bedeli"]


def test_search_never_asks_for_more_than_stored(index, sample_bytes):
    index.add_pdf(sample_bytes, "kutuphane.pdf")
    assert len(index.search("kütüphane", k=50)) == index.collection.count()


def test_search_can_be_limited_to_selected_documents(index, sample_bytes):
    a = index.add_pdf(sample_bytes, "kutuphane.pdf")
    b = index.add_pdf(sample_bytes + b"\n", "kopya.pdf")
    assert {s.doc_id for s in index.search("gecikme", k=10, doc_ids=[b.doc_id])} == {b.doc_id}
    both = index.search("gecikme", k=10, doc_ids=[a.doc_id, b.doc_id])
    assert {s.doc_id for s in both} == {a.doc_id, b.doc_id}
    assert index.search("gecikme", doc_ids=[]) == []


def test_search_edge_cases_return_empty(index, embedder, sample_bytes):
    assert index.search("herhangi bir soru") == []  # boş koleksiyon
    index.add_pdf(sample_bytes, "kutuphane.pdf")
    assert index.search("   ") == []
    assert index.search("gecikme", k=0) == []
    # Hiçbir parça yeterince yakın değilse (ilgisiz soru) kaynak dönmez
    assert index.search("kuantum fiziği ve kara delikler", max_distance=0.5) == []


# --- Prompt ve kaynaklar (KK-22.2, FR-23) ------------------------------------


SOURCES = [
    Source("d1", "kutuphane.pdf", 2, "Gün başına 2 TL gecikme bedeli uygulanır.", 0.1),
    Source("d1", "kutuphane.pdf", 1, "Kütüphane cumartesi 10:00-18:00 açıktır.", 0.4),
]


def test_build_rag_prompt_contains_sources_question_and_rules():
    prompt = build_rag_prompt("  Gecikme bedeli ne kadar?  ", SOURCES)
    assert "[Kaynak 1 – kutuphane.pdf, sayfa 2]" in prompt
    assert "[Kaynak 2 – kutuphane.pdf, sayfa 1]" in prompt
    assert "Gün başına 2 TL" in prompt
    assert prompt.endswith("### Soru\nGecikme bedeli ne kadar?")
    assert NOT_FOUND_ANSWER in prompt  # bilgi yoksa uydurmama talimatı


def test_build_rag_prompt_without_sources_tells_model_nothing_was_found():
    prompt = build_rag_prompt("Rektör kim?", [])
    assert "bulunamadı" in prompt
    assert "[Kaynak" not in prompt


def test_build_rag_prompt_drops_least_relevant_sources_when_too_long():
    long_sources = [Source("d", "a.pdf", i, "x" * 500, i / 10) for i in range(1, 6)]
    prompt = build_rag_prompt("soru", long_sources, max_chars=1200)
    assert "[Kaynak 1" in prompt and "[Kaynak 2" in prompt
    assert "[Kaynak 3" not in prompt
    # Tek parça bile sınırı aşsa en ilgili parça her zaman gönderilir
    assert "[Kaynak 1" in build_rag_prompt("soru", long_sources, max_chars=10)


def test_cited_sources_keeps_only_sources_named_in_answer():
    three = SOURCES + [Source("d1", "kutuphane.pdf", 3, "...", 0.5)]
    assert cited_sources("2 TL (Kaynak 1)", three) == [three[0]]
    assert cited_sources("Kaynak 1 ve Kaynak3'e göre", three) == [three[0], three[2]]
    assert cited_sources("Kaynak 9", three) == three  # geçersiz numara: hepsi
    assert cited_sources("Cumartesi 18:00'e kadar açık.", three) == three  # atıf yok: hepsi
    assert cited_sources(NOT_FOUND_ANSWER, three) == []


def test_rag_messages_replaces_only_last_question():
    history = [
        {"role": "user", "content": "Merhaba"},
        {"role": "assistant", "content": "Selam!", "model": "gemma3:4b", "duration": 1.0},
        {"role": "user", "content": "Gecikme bedeli ne kadar?"},
    ]
    sent = rag_messages(history, SOURCES)
    assert sent[:2] == history[:2]
    assert sent[2]["role"] == "user"
    assert "[Kaynak 1 – kutuphane.pdf, sayfa 2]" in sent[2]["content"]
    assert sent[2]["content"].endswith("Gecikme bedeli ne kadar?")
    assert history[2]["content"] == "Gecikme bedeli ne kadar?"  # kayıtlı soru değişmez


def test_rag_messages_drops_earlier_not_found_turns():
    # Bulunan hata #10: geçmişteki "bulunamadı" cevapları modeli yanıltıyordu
    history = [
        {"role": "user", "content": "Türkiye'nin başkenti neresi?"},
        {"role": "assistant", "content": NOT_FOUND_ANSWER, "model": "m", "duration": 1.0},
        {"role": "user", "content": "Benim adım Belis."},
        {"role": "assistant", "content": "Merhaba Belis!"},
        {"role": "user", "content": "Grup odası en fazla kaç saat?"},
    ]
    sent = rag_messages(history, SOURCES)
    assert [m["content"] for m in sent[:2]] == ["Benim adım Belis.", "Merhaba Belis!"]
    assert sent[-1]["content"].endswith("Grup odası en fazla kaç saat?")
    assert len(history) == 5  # kayıtlı sohbet değişmez


def test_rag_messages_needs_a_question_last():
    with pytest.raises(ValueError):
        rag_messages([{"role": "assistant", "content": "x"}], SOURCES)
    with pytest.raises(ValueError):
        rag_messages([], SOURCES)


def test_answer_with_sources_appends_only_cited_sources():
    text, block = answer_with_sources("Gün başına 2 TL. (Kaynak 1)\n", SOURCES)
    assert block == "**Kaynaklar**\n- 📄 **kutuphane.pdf** – sayfa 2"
    assert text == "Gün başına 2 TL. (Kaynak 1)\n\n" + block


def test_answer_with_sources_adds_nothing_when_not_found():
    assert answer_with_sources(NOT_FOUND_ANSWER, SOURCES) == (NOT_FOUND_ANSWER, "")


def test_format_sources_groups_pages_by_document():
    sources = SOURCES + [
        Source("d1", "kutuphane.pdf", 2, "...", 0.5),
        Source("d2", "ders.pdf", 7, "...", 0.6),
    ]
    text = format_sources(sources)
    assert text.splitlines() == [
        "- 📄 **kutuphane.pdf** – sayfalar 1, 2",
        "- 📄 **ders.pdf** – sayfa 7",
    ]
    assert format_sources([]) == ""


# --- Ollama embedding hataları ---------------------------------------------


class FakeResponseError(Exception):
    def __init__(self, message: str, status_code: int):
        super().__init__(message)
        self.status_code = status_code


def install_fake_ollama(monkeypatch, embed):
    module = types.ModuleType("ollama")
    module.embed = embed
    monkeypatch.setitem(sys.modules, "ollama", module)


def test_ollama_embedder_returns_vectors(monkeypatch):
    seen = {}

    def embed(model, input):
        seen.update(model=model, input=input)
        return {"embeddings": [[0.1, 0.2], [0.3, 0.4]]}

    install_fake_ollama(monkeypatch, embed)
    assert ollama_embedder()(["a", "b"]) == [[0.1, 0.2], [0.3, 0.4]]
    assert seen == {"model": "nomic-embed-text", "input": ["a", "b"]}


@pytest.mark.parametrize(
    "exc,expected",
    [
        (FakeResponseError('model "nomic-embed-text" not found', 404), "ollama pull nomic-embed-text"),
        (ConnectionError("Failed to connect to Ollama"), "ollama serve"),
        (RuntimeError("beklenmeyen"), "embedding üretilemedi"),
    ],
)
def test_ollama_embedder_errors_are_explained(monkeypatch, exc, expected):
    def embed(model, input):
        raise exc

    install_fake_ollama(monkeypatch, embed)
    with pytest.raises(EmbeddingError, match=re.escape(expected)):
        ollama_embedder()(["metin"])


# --- Komut satırı ----------------------------------------------------------


def test_cli_can_show_chunks_without_ollama(capsys):
    assert rag._main(["--parcalar", str(SAMPLE_PDF)]) == 0
    out = capsys.readouterr().out
    assert "parça 0 (sayfa 1" in out and "sayfa 3" in out


# --- Gerçek ChromaDB ile (chromadb kuruluysa) ------------------------------


def test_real_chromadb_roundtrip(tmp_path, sample_bytes):
    pytest.importorskip("chromadb")
    from src.rag import open_collection

    index = DocumentIndex(open_collection(tmp_path / "chroma"), FakeEmbedder())
    info = index.add_pdf(sample_bytes, "kutuphane.pdf")
    assert index.search("gecikme bedeli günlük", k=1)[0].page == 2

    # Diskten yeniden açınca belge hâlâ orada (KK-21.5)
    reopened = DocumentIndex(open_collection(tmp_path / "chroma"), FakeEmbedder())
    assert [d.doc_id for d in reopened.list_documents()] == [info.doc_id]
    reopened.delete_document(info.doc_id)
    assert reopened.list_documents() == []
