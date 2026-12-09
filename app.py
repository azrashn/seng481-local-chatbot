"""SENG 481 - P02: Yerelde çalışan açık kaynak LLM ile basit chatbot.

Çalıştırmak için:
    1. Ollama kurulu ve çalışıyor olmalı (https://ollama.com)
    2. ollama pull gemma3:4b
    3. pip install -r requirements.txt
    4. streamlit run app.py
"""

import time
from datetime import datetime
from itertools import chain

import streamlit as st

from export import EXPORT_FORMATS, export_chat, format_response_info
from prompts import DEFAULT_PERSONA, PERSONAS
from src.chat_store import ChatStore
from src.config import APP_ICON, APP_TITLE, DB_PATH, DEFAULT_MODEL, DEFAULT_TEMPERATURE
from src.context import TRIM_NOTICE, trim_history
from src.errors import user_message
from src.llm_client import list_models_or_error, stream_chat

import rag_panel
import ui
from src.config import RAG_TEMPERATURE

st.set_page_config(page_title=APP_TITLE, page_icon=APP_ICON)
ui.inject_css()
ui.header(APP_ICON, APP_TITLE, "Model tamamen kendi bilgisayarınızda çalışır; verileriniz dışarı çıkmaz.")

if "store" not in st.session_state:
    st.session_state.store = ChatStore(DB_PATH)
    # Sayfa yenilenince en son sohbet geri yüklenir
    st.session_state.store.open_latest()
store: ChatStore = st.session_state.store

# --- Kenar çubuğu: sohbet listesi ---
with st.sidebar:
    st.header("💬 Sohbetler")
    if st.button("➕ Yeni sohbet", use_container_width=True):
        store.new_conversation()
        st.rerun()
    for conv in store.list_conversations():
        open_col, delete_col = st.columns([5, 1])
        is_current = conv["id"] == store.current_id
        if open_col.button(
            conv["title"],
            key=f"open_{conv['id']}",
            type="primary" if is_current else "secondary",
            use_container_width=True,
        ):
            store.open_conversation(conv["id"])
            st.rerun()
        if delete_col.button("×", key=f"delete_{conv['id']}", help="Sohbeti sil"):
            store.delete_conversation(conv["id"])
            st.rerun()
    st.divider()

# --- Kenar çubuğu: ayarlar ---
with st.sidebar:
    st.header("⚙️ Ayarlar")
    models, models_error = list_models_or_error()
    if not models:
        st.error(models_error)
        st.stop()

    # Varsayılan model yüklüyse onu seç, değilse listedeki ilk modeli
    model = st.selectbox(
        "Model", models, index=models.index(DEFAULT_MODEL) if DEFAULT_MODEL in models else 0
    )
    persona = st.selectbox(
        "Persona", list(PERSONAS), index=list(PERSONAS).index(DEFAULT_PERSONA)
    )
    temperature = st.slider(
        "Temperature",
        min_value=0.0,
        max_value=1.5,
        value=DEFAULT_TEMPERATURE,
        step=0.1,
        format="%.1f",
        help="Düşük değer daha tutarlı, yüksek değer daha yaratıcı cevaplar üretir.",
    )
    # Uzun olduğu için kapalı gelir. key persona'ya bağlı: persona değişince
    # metin kutusu yeni promptla yenilenir
    with st.expander("🧠 Sistem promptu"):
        system_prompt = st.text_area(
            "Sistem promptu",
            PERSONAS[persona],
            height=240,
            key=f"prompt_{persona}",
            label_visibility="collapsed",
        )

    if st.button("🗑️ Sohbeti temizle", help="Geçerli sohbeti siler"):
        store.clear()
        st.rerun()

# --- Kenar çubuğu: PDF ile soru-cevap (#12) ---
with st.sidebar:
    st.divider()
    # Belge modu açıksa seçili belgelerin kimlikleri, kapalıysa None
    doc_ids = rag_panel.render_sidebar()

# Mesaj kutusu sayfanın altında çizilir; yazılan ya da karşılama ekranından seçilen soru
prompt = st.chat_input("Mesajınızı yazın...") or st.session_state.pop("pending_prompt", None)
# Yalnızca boşluktan oluşan mesaj gönderilmez (KK-4.3; test planı, bulunan hata #6)
prompt = prompt.strip() if prompt and prompt.strip() else None

# --- Sohbet geçmişi ---
for msg in store.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "model" in msg:
            st.caption(format_response_info(msg))

# Boş sohbette karşılama ve örnek sorular
if not store.messages and not prompt:
    suggestion = ui.welcome(model)
    if suggestion:
        st.session_state.pending_prompt = suggestion
        st.rerun()

# --- Yeni mesaj ---
if prompt:
    is_new_chat = store.current_id is None
    store.add_message("user", prompt)
    with st.chat_message("user"):
        st.markdown(prompt)

    # Belge modunda soru, bulunan belge parçalarıyla birlikte modele gider
    sources, model_messages = rag_panel.prepare(doc_ids, store.messages)
    chat_temperature = temperature if sources is None else RAG_TEMPERATURE

    # Uzun sohbetlerde en eski mesajlar modele gönderilmez; kayıtlı geçmiş değişmez (#9)
    model_messages, was_trimmed = trim_history(model_messages, system_prompt)

    with st.chat_message("assistant"):
        if was_trimmed:
            st.caption(TRIM_NOTICE)
        timing = {}
        partial: list[str] = []  # hata olursa yarım kalan cevap
        start = time.perf_counter()

        def stream():
            for piece in stream_chat(model, system_prompt, model_messages, chat_temperature):
                partial.append(piece)
                yield piece
            timing["duration"] = time.perf_counter() - start

        try:
            tokens = stream()
            # İlk parça gelene kadar (model yüklenirken uzun sürebilir) gösterge döner
            with st.spinner("Düşünüyor..."):
                first_token = next(tokens, "")

            answer = st.write_stream(chain([first_token], tokens))
        except Exception as exc:
            answer = None
            # Ollama kapalı, model yok, bellek yetersiz vb.: traceback yerine çözüm önerisi
            st.error(user_message(exc, model))
            if "".join(partial).strip():
                store.add_message(
                    "assistant",
                    "".join(partial) + "\n\n⚠️ _Cevap yarıda kesildi._",
                    model=model,
                    duration=time.perf_counter() - start,
                )

        if answer is not None:
            answer = rag_panel.show_sources(answer, sources)
            reply = store.add_message("assistant", answer, model=model, **timing)
            st.caption(format_response_info(reply))

    if is_new_chat and answer is not None:
        # Sohbet ilk mesajla kaydedilir; kenar çubuğu listesi yeni sohbeti göstersin
        # (hata olduysa yeniden çizilmez, aksi hâlde hata mesajı silinirdi)
        st.rerun()

# --- Dışa aktarma ---
# En sonda çizilir ki indirilen dosya son cevabı da içersin
with st.sidebar:
    st.divider()
    st.subheader("Sohbeti dışa aktar")
    fmt = st.radio(
        "Dosya biçimi", list(EXPORT_FORMATS), format_func=lambda f: f".{f}", horizontal=True
    )
    st.download_button(
        "Sohbeti indir",
        data=export_chat(store.messages, fmt),
        file_name=f"sohbet_{datetime.now():%Y%m%d_%H%M%S}.{fmt}",
        mime=EXPORT_FORMATS[fmt],
        disabled=not store.messages,
    )
