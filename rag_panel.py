"""Arayüz: PDF yükleme, belge listesi ve belge modu (Issue #12, FR-20…FR-24).

app.py bu dosyadaki üç fonksiyonu çağırır:
    doc_ids = render_sidebar()                      # kenar çubuğu; belge modu kapalıysa None
    sources, model_messages = prepare(doc_ids, store.messages)   # soru gönderilince
    answer = show_sources(answer, sources)          # cevap bitince

RAG mantığının tamamı src/rag.py'dedir (Streamlit'e bağımlı değil, test edilir);
bu dosya yalnızca onu ekrana bağlar.
"""

import streamlit as st

from src.config import EMBED_MODEL, MAX_PDF_MB
from src.rag import DocumentIndex, RagError, Source, answer_with_sources, rag_messages


@st.cache_resource(show_spinner=False)
def _index() -> DocumentIndex:
    """ChromaDB bağlantısı uygulama boyunca bir kez açılır."""
    return DocumentIndex.open()


def render_sidebar() -> list[str] | None:
    """PDF yükleme alanını, belge listesini ve belge modu anahtarını çizer.

    Belge modu açıksa seçili belgelerin kimliklerini, kapalıysa None döndürür.
    """
    st.header("📄 Belgeyle soru-cevap")
    try:
        index = _index()
    except Exception as exc:  # chromadb kurulu değil, klasör açılamadı vb.
        st.warning(
            "Belge özelliği başlatılamadı. `pip install -r requirements.txt` "
            f"komutunu çalıştırdığınızdan emin olun.\n\n`{exc}`"
        )
        return None

    _upload(index)

    try:
        docs = index.list_documents()
    except Exception as exc:
        st.error(f"Belge listesi okunamadı: {exc}")
        return None
    if not docs:
        st.caption("Henüz belge yok. Bir PDF yükleyip içeriği hakkında soru sorabilirsiniz.")
        return None

    # Varsayılan kapalı: açık gelince genel sorular da belgede aranıyor ve kullanıcı
    # fark etmeden "belgede bulunamadı" cevabı alıyordu (test planı, bulunan hata #5).
    doc_mode = st.toggle(
        "Belgelere göre cevapla",
        value=False,
        key="doc_mode",
        help="Açıkken sorular seçili belgelere dayanarak cevaplanır ve kaynak gösterilir.",
    )
    if not doc_mode:
        st.caption("Belge hakkında soru sormak için anahtarı açın.")
    selected = []
    for doc in docs:
        check_col, delete_col = st.columns([5, 1])
        label = f"{doc.name} · {doc.pages} sayfa"
        if check_col.checkbox(label, value=True, key=f"doc_{doc.doc_id}", disabled=not doc_mode):
            selected.append(doc.doc_id)
        if delete_col.button("🗑️", key=f"deldoc_{doc.doc_id}", help="Belgeyi sil"):
            index.delete_document(doc.doc_id)
            st.rerun()

    if doc_mode and not selected:
        st.caption("Hiç belge seçili değil; sorular normal sohbet olarak cevaplanır.")
        return None
    return selected if doc_mode else None


def _upload(index: DocumentIndex) -> None:
    files = st.file_uploader(
        f"PDF yükle (en fazla {MAX_PDF_MB} MB)",
        type=["pdf"],
        accept_multiple_files=True,
        help=f"Belgeler yalnızca bu bilgisayarda işlenir. Gerekli model: `{EMBED_MODEL}`",
    )
    # Yükleme alanı dosyaları her etkileşimde yeniden verir; her dosya bir kez işlenir.
    done: set[str] = st.session_state.setdefault("processed_uploads", set())
    for file in files or []:
        if file.file_id in done:
            continue
        done.add(file.file_id)
        bar = st.progress(0.0, text=f"{file.name} işleniyor…")
        try:
            info = index.add_pdf(
                file.getvalue(),
                file.name,
                progress=lambda ratio, msg: bar.progress(ratio, text=f"{file.name}: {msg}"),
            )
        except RagError as exc:
            bar.empty()
            st.error(f"**{file.name}**: {exc}")
            continue
        bar.empty()
        if info.already_indexed:
            st.info(f"**{info.name}** zaten yüklü; yeniden işlenmedi.")
        else:
            st.success(f"**{info.name}** hazır: {info.pages} sayfa, {info.chunks} parça.")


def prepare(doc_ids: list[str] | None, history: list[dict]) -> tuple[list[Source] | None, list[dict]]:
    """Belge modu açıksa soruya en yakın parçaları bulur.

    (kaynaklar, modele gidecek mesajlar) döndürür. Belge modu kapalıysa veya
    arama başarısız olursa (None, history): soru normal sohbet olarak gider.
    """
    if not doc_ids:
        return None, history
    try:
        with st.spinner("Belgelerde aranıyor…"):
            sources = _index().search(history[-1]["content"], doc_ids=doc_ids)
    except RagError as exc:
        st.error(f"{exc}\n\nSoru belgeler kullanılmadan cevaplanacak.")
        return None, history
    return sources, rag_messages(history, sources)


def show_sources(answer: str, sources: list[Source] | None) -> str:
    """Cevabın altında kullanılan kaynakları gösterir; kaydedilecek metni döndürür.

    Kaynak listesi mesaj metnine eklenir, böylece sohbet geri yüklendiğinde ve
    dışa aktarıldığında da görünür. Parçaların metni açılır bir alanda gösterilir.
    """
    if sources is None:
        return answer
    text, block = answer_with_sources(answer, sources)
    if block:
        st.markdown(block)
        with st.expander("Kullanılan belge parçaları"):
            for i, src in enumerate(sources, start=1):
                st.markdown(f"**Kaynak {i}** – {src.doc_name}, sayfa {src.page}")
                st.caption(src.text)
    return text
