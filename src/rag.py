"""PDF yükleyip belgeye göre soru-cevap: RAG (Issue #12, FR-20…FR-24).

Akış:
    PDF -> sayfa sayfa metin -> örtüşmeli parçalar (chunk) -> yerel embedding
    (Ollama, nomic-embed-text) -> ChromaDB (diskte, chroma_db/) -> soruya en
    yakın parçalar -> kaynaklı prompt -> sohbet modeli

Bu modül Streamlit'e bağımlı değildir. Ollama ve ChromaDB yalnızca
`ollama_embedder()` ve `open_collection()` çağrılınca içe aktarılır; geri kalan
her şey (PDF okuma, parçalama, arama mantığı, prompt) Ollama çalışmadan test
edilebilir. `DocumentIndex` embedding fonksiyonunu ve koleksiyonu dışarıdan alır.

Hızlı deneme (app.py'ye bağlanmadan önce):
    ollama pull nomic-embed-text
    python -m src.rag belge.pdf "Belgede ne anlatılıyor?"
"""

from __future__ import annotations

import hashlib
import io
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Any, BinaryIO

from src.config import (
    CHROMA_DIR,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    EMBED_MODEL,
    MAX_PDF_MB,
    RAG_TEMPERATURE,
)
from src.config import RAG_TOP_K as TOP_K

# --- Ayarlar ---------------------------------------------------------------
# Kullanıcının değiştirebileceği ayarlar src/config.py'dedir.

COLLECTION_NAME = "belgeler"
EMBED_BATCH_SIZE = 32

# Cümle sonu: nokta/ünlem/soru + boşluk. Rakamdan sonraki nokta sayılmaz, çünkü
# Türkçede sıra sayıları noktayla yazılır ("3. madde", "2. sayfa").
SENTENCE_END = r"(?<!\d)[.!?…]\s+"

# nomic-embed-text, belge ve soru metinlerinin önüne görev öneki konmasını
# bekler; bu önekler arama kalitesini belirgin şekilde artırır.
DOC_PREFIX = "search_document: "
QUERY_PREFIX = "search_query: "

NOT_FOUND_ANSWER = "Bu bilgi yüklenen belgede bulunamadı."
SOURCES_HEADING = "**Kaynaklar**"

# Embedding fonksiyonu: metin listesi -> vektör listesi (aynı sırada).
Embedder = Callable[[list[str]], list[list[float]]]
Progress = Callable[[float, str], None]


# --- Hatalar ---------------------------------------------------------------


class RagError(Exception):
    """Kullanıcıya olduğu gibi gösterilebilecek, Türkçe mesajlı RAG hatası."""


class InvalidFileError(RagError):
    """Dosya PDF değil veya boyut sınırını aşıyor (KK-20.1, KK-20.2)."""


class PdfReadError(RagError):
    """PDF açılamadı ya da içinden metin çıkarılamadı (KK-20.3)."""


class EmbeddingError(RagError):
    """Embedding modeli çalıştırılamadı (Ollama kapalı, model yüklü değil)."""


# --- Veri tipleri ----------------------------------------------------------


@dataclass(frozen=True)
class Page:
    number: int  # 1'den başlar
    text: str


@dataclass(frozen=True)
class Chunk:
    text: str
    page: int
    index: int  # belgedeki sıra numarası


@dataclass(frozen=True)
class Source:
    """Aramada bulunan bir parça ve kaynağı (FR-23)."""

    doc_id: str
    doc_name: str
    page: int
    text: str
    distance: float  # 0 = aynı anlam; küçük olan daha ilgili (kosinüs uzaklığı)


@dataclass(frozen=True)
class DocumentInfo:
    """İndekslenmiş bir belgenin özeti (KK-24.1)."""

    doc_id: str
    name: str
    pages: int
    chunks: int
    added_at: str  # ISO 8601
    already_indexed: bool = False


# --- 1) Dosya kontrolü ve PDF'den metin çıkarma -------------------------------


def validate_upload(name: str, size_bytes: int, max_mb: float = MAX_PDF_MB) -> None:
    """Dosya adının .pdf olduğunu ve boyut sınırını kontrol eder."""
    if not name.lower().endswith(".pdf"):
        raise InvalidFileError(
            f"'{name}' bir PDF dosyası değil. Yalnızca .pdf uzantılı dosyalar yüklenebilir."
        )
    if size_bytes > max_mb * 1024 * 1024:
        raise InvalidFileError(
            f"'{name}' {size_bytes / 1024 / 1024:.1f} MB; en fazla {max_mb:g} MB "
            "boyutunda PDF yüklenebilir."
        )


def clean_text(text: str) -> str:
    """PDF'den gelen metni sadeleştirir.

    Satır sonunda tireyle bölünmüş kelimeleri birleştirir ("kelime-\\nler" ->
    "kelimeler"), satır sonlarını ve fazla boşlukları tek boşluğa indirir.
    """
    text = text.replace("\x00", "")
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)
    return re.sub(r"\s+", " ", text).strip()


ENCRYPTED_MSG = "Bu PDF şifreli olduğu için okunamadı. Şifresiz bir kopyasını yükleyin."
BROKEN_MSG = "Bu PDF açılamadı; dosya bozuk olabilir. Başka bir kopyasını deneyin."
NO_TEXT_MSG = (
    "Bu PDF'den metin çıkarılamadı. Taranmış (resim olarak kaydedilmiş) "
    "belgeler desteklenmiyor."
)


def read_pdf(pdf: bytes | str | Path | BinaryIO) -> tuple[list[Page], int]:
    """PDF'in metin içeren sayfalarını ve toplam sayfa sayısını döndürür.

    Şifreli, bozuk veya hiç metin içermeyen (taranmış) PDF'lerde PdfReadError
    fırlatır; uygulama çökmez (KK-20.3).
    """
    from pypdf import PdfReader

    source = io.BytesIO(pdf) if isinstance(pdf, bytes) else pdf
    try:
        reader = PdfReader(source)
        # Yalnızca açma şifresi olmayan (izin kısıtlı) şifreli PDF'ler okunabilir.
        if reader.is_encrypted and not reader.decrypt(""):
            raise PdfReadError(ENCRYPTED_MSG)
        pages = [
            Page(number=i, text=clean_text(page.extract_text() or ""))
            for i, page in enumerate(reader.pages, start=1)
        ]
    except PdfReadError:
        raise
    except Exception as exc:  # pypdf bozuk dosyalarda çok farklı hatalar atabiliyor
        encrypted = "crypt" in f"{type(exc).__name__} {exc}".lower()
        raise PdfReadError(ENCRYPTED_MSG if encrypted else BROKEN_MSG) from exc

    with_text = [p for p in pages if p.text]
    if not with_text:
        raise PdfReadError(NO_TEXT_MSG)
    return with_text, len(pages)


def extract_pages(pdf: bytes | str | Path | BinaryIO) -> list[Page]:
    """PDF'in metin içeren sayfalarını, sayfa numaralarıyla döndürür."""
    return read_pdf(pdf)[0]


# --- 2) Parçalara bölme ----------------------------------------------------


def _cut_point(text: str, start: int, limit: int) -> int:
    """[start, limit) aralığında, mümkünse cümle, değilse kelime sonunda bir kesim noktası."""
    if limit >= len(text):
        return len(text)
    window = text[start:limit]
    min_len = (limit - start) // 2  # parçalar çok kısalmasın
    for pattern in (SENTENCE_END, r"\s"):
        ends = [m.end() for m in re.finditer(pattern, window) if m.end() >= min_len]
        if ends:
            return start + ends[-1]
    return limit  # boşluksuz çok uzun metin: sert kes


def _next_start(text: str, start: int, end: int, overlap: int) -> int:
    """Bir sonraki parçanın başlangıcı: bitişten en fazla `overlap` geri.

    Mümkünse bir cümle başında, değilse bir kelime başında başlar; böylece
    önceki parçanın sonundaki cümle bir sonraki parçada bütün olarak yer alır.
    """
    if not overlap:
        return end
    lower = max(end - overlap, start + 1)
    for m in re.finditer(SENTENCE_END, text[lower:end]):
        if lower + m.end() < end:
            return lower + m.end()
        break
    space = text.find(" ", lower, end)
    return space + 1 if space != -1 else lower


def split_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Metni en fazla `size` karakterlik, `overlap` kadar örtüşen parçalara böler.

    Kesimler mümkün olduğunca cümle, değilse kelime sonunda yapılır; böylece
    kelimeler ortadan bölünmez.
    """
    if size <= 0:
        raise ValueError("size pozitif olmalı")
    if not 0 <= overlap < size:
        raise ValueError("overlap 0 ile size arasında olmalı")
    text = text.strip()
    if not text:
        return []

    pieces: list[str] = []
    start = 0
    while start < len(text):
        end = _cut_point(text, start, start + size)
        piece = text[start:end].strip()
        if piece:
            pieces.append(piece)
        if end >= len(text):
            break
        start = _next_start(text, start, end, overlap)
    return pieces


def chunk_pages(
    pages: Iterable[Page], size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP
) -> list[Chunk]:
    """Sayfaları parçalara böler. Her parça tek bir sayfadan gelir, böylece
    cevapta gösterilen sayfa numarası her zaman kesindir (KK-21.1)."""
    chunks: list[Chunk] = []
    for page in pages:
        for piece in split_text(page.text, size, overlap):
            chunks.append(Chunk(text=piece, page=page.number, index=len(chunks)))
    return chunks


def document_id(data: bytes) -> str:
    """Dosya içeriğinden kısa bir kimlik üretir; aynı dosya iki kez indekslenmez (KK-21.4)."""
    return hashlib.sha256(data).hexdigest()[:16]


# --- 3) Embedding ve ChromaDB ----------------------------------------------


def ollama_embedder(model: str = EMBED_MODEL, host: str | None = None) -> Embedder:
    """Yerel Ollama ile embedding üreten fonksiyon döndürür (KK-21.2).

    Hiçbir dış servis çağrılmaz; istekler yalnızca localhost'taki Ollama'ya gider.
    """
    import ollama

    client = ollama.Client(host=host) if host else ollama

    def embed(texts: list[str]) -> list[list[float]]:
        try:
            response = client.embed(model=model, input=texts)
        except Exception as exc:
            raise _embedding_error(exc, model) from exc
        return [list(v) for v in response["embeddings"]]

    return embed


def _embedding_error(exc: Exception, model: str) -> EmbeddingError:
    """Ollama hatasını çözüm önerili Türkçe mesaja çevirir."""
    status = getattr(exc, "status_code", None)
    text = str(exc).lower()
    if status == 404 or "not found" in text:
        return EmbeddingError(
            f"Embedding modeli '{model}' yüklü değil. Terminalde `ollama pull {model}` "
            "komutunu çalıştırın."
        )
    if isinstance(exc, ConnectionError) or "connect" in text:
        return EmbeddingError(
            "Ollama'ya bağlanılamadı. Ollama uygulamasını başlatın veya terminalde "
            "`ollama serve` çalıştırın."
        )
    return EmbeddingError(f"Belge işlenirken embedding üretilemedi: {exc}")


def open_collection(path: str | Path = CHROMA_DIR, name: str = COLLECTION_NAME) -> Any:
    """Diskteki ChromaDB koleksiyonunu açar, yoksa oluşturur (KK-21.3, KK-21.5).

    - Telemetri kapalıdır (NFR-11).
    - Koleksiyona ChromaDB'nin kendi embedding fonksiyonu verilmez: varsayılan
      fonksiyon ilk kullanımda internetten model indirdiği için gizlilik
      gereksinimini (NFR-10) bozardı. Vektörleri her zaman Ollama üretir.
    """
    import chromadb
    from chromadb.config import Settings

    client = chromadb.PersistentClient(
        path=str(path), settings=Settings(anonymized_telemetry=False)
    )
    return client.get_or_create_collection(
        name=name, embedding_function=None, metadata={"hnsw:space": "cosine"}
    )


class DocumentIndex:
    """İndekslenmiş PDF'leri yöneten sınıf: ekleme, listeleme, silme, arama.

    `collection` ChromaDB koleksiyonu (veya testlerde aynı metotlara sahip bir
    sahte nesne), `embed` ise metin listesini vektörlere çeviren fonksiyondur.
    """

    def __init__(
        self,
        collection: Any,
        embed: Embedder,
        doc_prefix: str = DOC_PREFIX,
        query_prefix: str = QUERY_PREFIX,
        chunk_size: int = CHUNK_SIZE,
        chunk_overlap: int = CHUNK_OVERLAP,
    ) -> None:
        self.collection = collection
        self.embed = embed
        self.doc_prefix = doc_prefix
        self.query_prefix = query_prefix
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    @classmethod
    def open(cls, path: str | Path = CHROMA_DIR, embed_model: str = EMBED_MODEL) -> DocumentIndex:
        """Varsayılan ayarlarla: diskteki ChromaDB + Ollama embedding."""
        return cls(open_collection(path), ollama_embedder(embed_model))

    # -- ekleme ------------------------------------------------------------

    def add_pdf(
        self, data: bytes, name: str, progress: Progress | None = None
    ) -> DocumentInfo:
        """PDF'i okur, parçalar, embedding'lerini üretip koleksiyona ekler (FR-20, FR-21).

        Aynı içerik daha önce eklendiyse yeniden işlemez; mevcut bilgiyi
        `already_indexed=True` ile döndürür. `progress(oran, mesaj)` 0–1 arası
        ilerleme bildirir (KK-20.4).
        """
        validate_upload(name, len(data))
        doc_id = document_id(data)
        existing = self._find(doc_id)
        if existing:
            return replace(existing, already_indexed=True)

        report = progress or (lambda _ratio, _msg: None)
        report(0.0, "PDF okunuyor…")
        pages, page_count = read_pdf(data)
        chunks = chunk_pages(pages, self.chunk_size, self.chunk_overlap)

        added_at = datetime.now().astimezone().isoformat(timespec="seconds")
        vectors: list[list[float]] = []
        for i in range(0, len(chunks), EMBED_BATCH_SIZE):
            batch = chunks[i : i + EMBED_BATCH_SIZE]
            report(0.1 + 0.8 * i / len(chunks), f"Parçalar işleniyor ({i}/{len(chunks)})…")
            batch_vectors = self.embed([self.doc_prefix + c.text for c in batch])
            if len(batch_vectors) != len(batch):
                raise EmbeddingError("Embedding modeli beklenen sayıda vektör döndürmedi.")
            vectors.extend(batch_vectors)

        report(0.9, "Kaydediliyor…")
        self.collection.add(
            ids=[f"{doc_id}-{c.index}" for c in chunks],
            documents=[c.text for c in chunks],
            embeddings=vectors,
            metadatas=[
                {
                    "doc_id": doc_id,
                    "doc_name": name,
                    "page": c.page,
                    "chunk": c.index,
                    "doc_pages": page_count,
                    "doc_chunks": len(chunks),
                    "added_at": added_at,
                }
                for c in chunks
            ],
        )
        report(1.0, "Belge hazır.")
        return DocumentInfo(doc_id, name, page_count, len(chunks), added_at)

    # -- listeleme ve silme ------------------------------------------------

    def list_documents(self) -> list[DocumentInfo]:
        """İndekslenmiş belgeleri, en son eklenen en üstte olacak şekilde listeler (KK-24.1)."""
        result = self.collection.get(include=["metadatas"])
        docs: dict[str, DocumentInfo] = {}
        for meta in result.get("metadatas") or []:
            if meta and meta["doc_id"] not in docs:
                docs[meta["doc_id"]] = _info_from_meta(meta)
        return sorted(docs.values(), key=lambda d: d.added_at, reverse=True)

    def delete_document(self, doc_id: str) -> None:
        """Belgenin bütün parçalarını koleksiyondan siler (KK-24.2)."""
        self.collection.delete(where={"doc_id": doc_id})

    def _find(self, doc_id: str) -> DocumentInfo | None:
        result = self.collection.get(where={"doc_id": doc_id}, limit=1, include=["metadatas"])
        metas = result.get("metadatas") or []
        return _info_from_meta(metas[0]) if metas else None

    # -- arama ---------------------------------------------------------------

    def search(
        self,
        question: str,
        k: int = TOP_K,
        doc_ids: Sequence[str] | None = None,
        max_distance: float | None = None,
    ) -> list[Source]:
        """Soruya anlamca en yakın `k` parçayı döndürür (FR-22).

        `doc_ids` verilirse yalnızca o belgelerde arar. `max_distance` verilirse
        bundan uzak (ilgisiz) parçalar elenir; hiç parça kalmazsa boş liste döner
        ve prompt modele "belgede yok" demesini söyler (KK-22.2).
        """
        question = question.strip()
        total = self.collection.count()
        if not question or total == 0 or k <= 0 or doc_ids == []:
            return []

        where = None
        if doc_ids:
            ids = list(doc_ids)
            where = {"doc_id": ids[0]} if len(ids) == 1 else {"doc_id": {"$in": ids}}

        query_vector = self.embed([self.query_prefix + question])[0]
        result = self.collection.query(
            query_embeddings=[query_vector],
            n_results=min(k, total),
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        sources = [
            Source(
                doc_id=meta["doc_id"],
                doc_name=meta["doc_name"],
                page=int(meta["page"]),
                text=doc,
                distance=float(dist),
            )
            for doc, meta, dist in zip(
                result["documents"][0], result["metadatas"][0], result["distances"][0]
            )
        ]
        if max_distance is not None:
            sources = [s for s in sources if s.distance <= max_distance]
        return sources


def _info_from_meta(meta: dict) -> DocumentInfo:
    return DocumentInfo(
        doc_id=meta["doc_id"],
        name=meta["doc_name"],
        pages=int(meta["doc_pages"]),
        chunks=int(meta["doc_chunks"]),
        added_at=meta["added_at"],
    )


# --- 4) Prompt ve kaynaklar ------------------------------------------------


def build_rag_prompt(question: str, sources: Sequence[Source], max_chars: int = 6000) -> str:
    """Bulunan parçalarla, modele gönderilecek kullanıcı mesajını hazırlar.

    Bu metin sohbetteki son kullanıcı mesajının yerine modele gönderilir;
    persona/sistem promptu değişmez. Model yalnızca verilen parçalara dayanmaya,
    bilgi yoksa uydurmamaya yönlendirilir (KK-22.2). Parçaların toplam uzunluğu
    `max_chars` ile sınırlanır; sığmayan en az ilgili parçalar çıkarılır (KK-22.3).
    Kalan payı #9'daki trim_history'ye `extra_tokens` olarak verin.
    """
    blocks: list[str] = []
    used = 0
    for i, src in enumerate(sources, start=1):
        block = f"[Kaynak {i} – {src.doc_name}, sayfa {src.page}]\n{src.text}"
        if blocks and used + len(block) > max_chars:
            break
        blocks.append(block)
        used += len(block)

    if not blocks:
        context = "(Yüklenen belgelerde bu soruyla ilgili bir bölüm bulunamadı.)"
    else:
        context = "\n\n".join(blocks)

    return (
        "Aşağıdaki soruyu yalnızca verilen belge parçalarını kullanarak Türkçe cevapla.\n"
        "- Önce bütün parçaları dikkatle oku; cevap herhangi birinde geçiyorsa kısa ve "
        "net yaz, sonunda kullandığın parçayı (Kaynak 2 gibi) belirt.\n"
        f"- Cevap parçaların hiçbirinde yoksa yalnızca şunu yaz: \"{NOT_FOUND_ANSWER}\" "
        "Tahmin yürütme, bilgi uydurma.\n\n"
        f"### Belge parçaları\n{context}\n\n"
        f"### Soru\n{question.strip()}"
    )


def rag_messages(history: Sequence[dict], sources: Sequence[Source]) -> list[dict]:
    """Modele gidecek mesaj listesi: son kullanıcı mesajı yerine kaynaklı prompt.

    Kayıtlı sohbet değişmez; kullanıcı ekranda ve geçmişte kendi sorusunu görür,
    model ise soruyu belge parçalarıyla birlikte alır.
    """
    if not history or history[-1]["role"] != "user":
        raise ValueError("Son mesaj kullanıcı mesajı olmalı")
    *earlier, last = history
    earlier = _drop_not_found_turns(earlier)
    return [*earlier, {"role": "user", "content": build_rag_prompt(last["content"], sources)}]


def _drop_not_found_turns(messages: Sequence[dict]) -> list[dict]:
    """Önceki "belgede bulunamadı" cevaplarını ve onlara ait soruları çıkarır.

    Küçük model, geçmişte bu cevabı gördüğünde kalıbı tekrarlıyor ve cevabı
    belgede olan soruya da "bulunamadı" diyordu (test planı, bulunan hata #10).
    Kayıtlı sohbet değişmez; yalnızca modele gönderilen liste kısalır.
    """
    kept: list[dict] = []
    for msg in messages:
        if msg["role"] == "assistant" and msg["content"].strip().startswith(NOT_FOUND_ANSWER):
            if kept and kept[-1]["role"] == "user":
                kept.pop()
            continue
        kept.append(msg)
    return kept


def answer_with_sources(answer: str, sources: Sequence[Source]) -> tuple[str, str]:
    """Cevabın sonuna, cevapta kullanılan kaynakların listesini ekler (FR-23).

    (kaydedilecek metin, kaynak bloğu) döndürür. Kaynak listesi mesaj metninin
    parçası olarak kaydedilir; böylece sohbet yeniden açıldığında ve dışa
    aktarıldığında da görünür. Cevap "bulunamadı" ise blok boştur.
    """
    used = cited_sources(answer, sources)
    if not used:
        return answer, ""
    block = f"{SOURCES_HEADING}\n{format_sources(used)}"
    return f"{answer.rstrip()}\n\n{block}", block


def cited_sources(answer: str, sources: Sequence[Source]) -> list[Source]:
    """Cevapta adı geçen kaynakları ("Kaynak 3") döndürür (FR-23).

    Model hiçbir kaynağa atıf yapmadıysa: cevap "bulunamadı" ise boş liste,
    değilse güvenli tarafta kalmak için bütün kaynaklar döner.
    """
    numbers = {int(n) for n in re.findall(r"Kaynak\s*(\d+)", answer)}
    cited = [s for i, s in enumerate(sources, start=1) if i in numbers]
    if cited:
        return cited
    if NOT_FOUND_ANSWER.rstrip(".").lower() in answer.lower():
        return []
    return list(sources)


def format_sources(sources: Sequence[Source]) -> str:
    """Cevabın altında gösterilecek kaynak listesini Markdown olarak döndürür (FR-23).

    Aynı belge ve sayfa bir kez yazılır, sayfalar küçükten büyüğe sıralanır.
    """
    pages: dict[str, set[int]] = {}
    for src in sources:
        pages.setdefault(src.doc_name, set()).add(src.page)
    lines = []
    for name, nums in pages.items():
        label = "sayfa" if len(nums) == 1 else "sayfalar"
        lines.append(f"- 📄 **{name}** – {label} {', '.join(map(str, sorted(nums)))}")
    return "\n".join(lines)


# --- Komut satırından deneme ------------------------------------------------


def _main(argv: list[str] | None = None) -> int:
    import argparse
    import sys

    parser = argparse.ArgumentParser(
        prog="python -m src.rag",
        description="Bir PDF'i indeksleyip ona soru sorar (app.py'ye bağlamadan deneme).",
    )
    parser.add_argument("pdf", nargs="?", help="İndekslenecek PDF dosyası")
    parser.add_argument("soru", nargs="?", help="Belgeye sorulacak soru")
    parser.add_argument("--model", default="gemma3:4b", help="Cevap veren sohbet modeli")
    parser.add_argument("--k", type=int, default=TOP_K, help="Getirilecek parça sayısı")
    parser.add_argument("--liste", action="store_true", help="İndekslenmiş belgeleri listele")
    parser.add_argument("--parcalar", action="store_true", help="Yalnızca PDF'i parçala ve göster")
    args = parser.parse_args(argv)

    try:
        if args.parcalar:
            if not args.pdf:
                parser.error("--parcalar için bir PDF verin")
            chunks = chunk_pages(extract_pages(Path(args.pdf)))
            for c in chunks:
                print(f"--- parça {c.index} (sayfa {c.page}, {len(c.text)} karakter)\n{c.text}\n")
            return 0

        index = DocumentIndex.open()
        if args.pdf:
            path = Path(args.pdf)
            info = index.add_pdf(
                path.read_bytes(),
                path.name,
                progress=lambda r, m: print(f"[{r:4.0%}] {m}", file=sys.stderr),
            )
            durum = "zaten indeksliydi" if info.already_indexed else "indekslendi"
            print(f"{info.name}: {info.pages} sayfa, {info.chunks} parça ({durum})")
        if args.liste or not args.pdf:
            for d in index.list_documents():
                print(f"{d.doc_id}  {d.name}  {d.pages} sayfa  {d.chunks} parça  {d.added_at}")
        if args.soru:
            import ollama

            sources = index.search(args.soru, k=args.k)
            for s in sources:
                print(f"\n[uzaklık {s.distance:.3f}] {s.doc_name} s.{s.page}: {s.text[:160]}…")
            print("\n=== Cevap ===")
            stream = ollama.chat(
                model=args.model,
                messages=[{"role": "user", "content": build_rag_prompt(args.soru, sources)}],
                stream=True,
                options={"temperature": RAG_TEMPERATURE},
            )
            answer = ""
            for part in stream:
                answer += part["message"]["content"]
                print(part["message"]["content"], end="", flush=True)
            used = cited_sources(answer, sources)
            print("\n\n=== Kaynaklar ===\n" + (format_sources(used) or "-"))
    except RagError as exc:
        print(f"Hata: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
