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
from src.config import APP_ICON, APP_TITLE, DEFAULT_MODEL, DEFAULT_TEMPERATURE
from src.llm_client import list_local_models, stream_chat

import rag_panel
from src.config import RAG_TEMPERATURE

st.set_page_config(page_title=APP_TITLE, page_icon=APP_ICON)
st.title(f"{APP_ICON} {APP_TITLE}")
st.caption("Model tamamen kendi bilgisayarınızda çalışır; verileriniz dışarı çıkmaz.")

if "store" not in st.session_state:
    st.session_state.store = ChatStore()
store: ChatStore = st.session_state.store

# --- Kenar çubuğu: ayarlar ---
with st.sidebar:
    st.header("⚙️ Ayarlar")
    models = list_local_models()
    if not models:
        st.error(
            "Ollama'ya bağlanılamadı veya yüklü model yok.\n\n"
            "Ollama'nın çalıştığından emin olun ve örneğin "
            f"`ollama pull {DEFAULT_MODEL}` komutunu çalıştırın."
        )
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
    # key persona'ya bağlı: persona değişince metin kutusu yeni promptla yenilenir
    system_prompt = st.text_area(
        "Sistem promptu", PERSONAS[persona], height=260, key=f"prompt_{persona}"
    )

    if st.button("🗑️ Sohbeti temizle"):
        store.clear()
        st.rerun()

# --- Kenar çubuğu: PDF ile soru-cevap (#12) ---
with st.sidebar:
    st.divider()
    # Belge modu açıksa seçili belgelerin kimlikleri, kapalıysa None
    doc_ids = rag_panel.render_sidebar()

# --- Sohbet geçmişi ---
for msg in store.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "model" in msg:
            st.caption(format_response_info(msg))

# --- Yeni mesaj ---
if prompt := st.chat_input("Mesajınızı yazın..."):
    store.add_message("user", prompt)
    with st.chat_message("user"):
        st.markdown(prompt)

    # Belge modunda soru, bulunan belge parçalarıyla birlikte modele gider
    sources, model_messages = rag_panel.prepare(doc_ids, store.messages)
    chat_temperature = temperature if sources is None else RAG_TEMPERATURE

    with st.chat_message("assistant"):
        timing = {}

        def stream():
            start = time.perf_counter()
            yield from stream_chat(model, system_prompt, model_messages, chat_temperature)
            timing["duration"] = time.perf_counter() - start

        tokens = stream()
        # İlk parça gelene kadar (model yüklenirken uzun sürebilir) gösterge döner
        with st.spinner("Düşünüyor..."):
            first_token = next(tokens, "")

        answer = st.write_stream(chain([first_token], tokens))
        answer = rag_panel.show_sources(answer, sources)
        reply = store.add_message("assistant", answer, model=model, **timing)
        st.caption(format_response_info(reply))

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
