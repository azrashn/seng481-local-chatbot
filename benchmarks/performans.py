"""Test planı bölüm 6: performans ölçümleri (Issue #13, NFR-2…NFR-7).

Kullanım (Ollama açıkken, proje klasöründe, venv aktifken):
    python benchmarks/performans.py

Ölçülenler (her biri 3 kez, ortalama alınır):
  - Modelin belleğe ilk yüklenmesi (NFR-3): model bellekten çıkarılıp yeniden yüklenir
  - Kısa bir soruda ilk token süresi (NFR-2) ve üretim hızı, token/sn (NFR-4)
  - 21 sayfalık PDF'i indeksleme (NFR-6): örnek belgenin sayfaları çoğaltılır
  - RAG araması, model cevabı hariç (NFR-7)

Sonuç, test planındaki tabloya yapıştırılacak Markdown olarak ekrana yazılır.
Geçici ChromaDB klasörü kullanılır; uygulamadaki belgeler etkilenmez.
"""

import importlib.metadata
import io
import platform
import statistics
import sys
import tempfile
import time
from pathlib import Path

import ollama
from pypdf import PdfReader, PdfWriter

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from src.config import DEFAULT_MODEL, EMBED_MODEL  # noqa: E402
from src.rag import DocumentIndex, ollama_embedder, open_collection  # noqa: E402

TEKRAR = 3
SORU = "Türkiye'nin başkenti neresidir? Tek cümleyle cevapla."
ORNEK_PDF = KOK / "tests" / "data" / "ornek-belge.pdf"
PDF_KOPYA = 7  # 3 sayfa x 7 = 21 sayfa
RAG_SORULARI = [
    "Günlük gecikme bedeli ne kadar?",
    "Kütüphane cumartesi kaçta kapanıyor?",
    "Grup çalışma odası en fazla kaç saat rezerve edilebilir?",
]
NS = 1e9


def bosalt(model: str) -> None:
    """Modeli bellekten çıkarır; bir sonraki istek modeli yeniden yükler."""
    ollama.generate(model=model, prompt="", keep_alive=0)
    time.sleep(1)


def sor(model: str) -> dict:
    baslangic = time.perf_counter()
    ilk = None
    son = {}
    for parca in ollama.chat(
        model=model,
        messages=[{"role": "user", "content": SORU}],
        stream=True,
        options={"temperature": 0},
    ):
        if ilk is None and parca["message"]["content"]:
            ilk = time.perf_counter() - baslangic
        if parca.get("done"):
            son = parca
    eval_count = son.get("eval_count") or 0
    eval_ns = son.get("eval_duration") or 0
    return {
        "ilk_token": ilk or 0.0,
        "yukleme": (son.get("load_duration") or 0) / NS,
        "token_sn": eval_count / (eval_ns / NS) if eval_ns else 0.0,
    }


def buyuk_pdf() -> bytes:
    writer = PdfWriter()
    sayfalar = PdfReader(ORNEK_PDF).pages
    for _ in range(PDF_KOPYA):
        for sayfa in sayfalar:
            writer.add_page(sayfa)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def ort(degerler: list[float]) -> str:
    return f"{statistics.mean(degerler):.2f}"


def main() -> None:
    model = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_MODEL
    print(f"Model: {model} · Embedding: {EMBED_MODEL} · {TEKRAR} tekrar\n")

    print("1/3 Model yükleme, ilk token ve üretim hızı…")
    yukleme, ilk_token, hiz = [], [], []
    for i in range(TEKRAR):
        bosalt(model)
        soguk = sor(model)  # model bellekte değilken: yükleme süresi
        sicak = sor(model)  # model bellekteyken: ilk token ve hız
        yukleme.append(soguk["yukleme"])
        ilk_token.append(sicak["ilk_token"])
        hiz.append(sicak["token_sn"])
        print(f"   {i + 1}. ölçüm: yükleme {soguk['yukleme']:.2f} sn, ilk token "
              f"{sicak['ilk_token']:.2f} sn, {sicak['token_sn']:.1f} token/sn")

    print("2/3 21 sayfalık PDF indeksleme…")
    veri = buyuk_pdf()
    embed = ollama_embedder()
    embed(["ısınma"])  # embedding modeli belleğe yüklensin
    indeksleme = []
    # Windows'ta ChromaDB dosyaları açık kaldığı için geçici klasör silinirken hata verebilir.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as gecici:
        for i in range(TEKRAR):
            index = DocumentIndex(open_collection(Path(gecici) / f"db{i}"), embed)
            t = time.perf_counter()
            bilgi = index.add_pdf(veri, "performans-21-sayfa.pdf")
            indeksleme.append(time.perf_counter() - t)
            print(f"   {i + 1}. ölçüm: {indeksleme[-1]:.2f} sn ({bilgi.pages} sayfa, {bilgi.chunks} parça)")

        print("3/3 RAG araması…")
        arama = []
        for soru in RAG_SORULARI:
            t = time.perf_counter()
            index.search(soru)
            arama.append(time.perf_counter() - t)
        print(f"   {', '.join(f'{a:.3f}' for a in arama)} sn")

    print("\n=== Test planı bölüm 6'ya yapıştırın ===")
    print(f"Ortam: {platform.platform()} · Python {platform.python_version()} · "
          f"ollama paketi {importlib.metadata.version('ollama')}\n")
    print("| Ölçüm | Hedef | Sonuç |")
    print("|---|---|---|")
    print(f"| Modelin ilk yüklenmesi (NFR-3) | ≤ 30 sn | {ort(yukleme)} sn |")
    print(f"| Kısa soruda ilk token (NFR-2) | ≤ 5 sn | {ort(ilk_token)} sn |")
    print(f"| Üretim hızı (NFR-4) | ≥ 5 token/sn | {statistics.mean(hiz):.1f} token/sn |")
    print(f"| 21 sayfalık PDF indeksleme (NFR-6) | ≤ 60 sn | {ort(indeksleme)} sn |")
    print(f"| RAG arama, model hariç (NFR-7) | ≤ 1 sn | {ort(arama)} sn |")


if __name__ == "__main__":
    main()
