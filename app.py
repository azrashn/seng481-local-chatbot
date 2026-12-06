"""SENG 481 - P02: Yerelde çalışan açık kaynak LLM ile basit chatbot.

Çalıştırmak için:
    1. Ollama kurulu ve çalışıyor olmalı (https://ollama.com)
    2. ollama pull gemma3:4b
    3. pip install -r requirements.txt
    4. streamlit run app.py
"""

import streamlit as st

from prompts import DEFAULT_PERSONA, PERSONAS
from src.chat_store import ChatStore
from src.config import DEFAULT_MODEL, PAGE_ICON, PAGE_TITLE
from src.llm_client import list_local_models, stream_chat

st.set_page_config(page_title=PAGE_TITLE, page_icon=PAGE_ICON)
st.title("💬 Yerel LLM Chatbot")

# --- Kenar çubuğu: ayarlar ---
if "store" not in st.session_state:
    st.session_state.store = ChatStore()

with st.sidebar:
    st.header("Ayarlar")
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
    # key persona'ya bağlı: persona değişince metin kutusu yeni promptla yenilenir
    system_prompt = st.text_area(
        "Sistem promptu", PERSONAS[persona], height=260, key=f"prompt_{persona}"
    )

    if st.button("Sohbeti temizle"):
        st.session_state.store.clear()
        st.rerun()

# --- Sohbet geçmişi ---
store: ChatStore = st.session_state.store

for msg in store.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# --- Yeni mesaj ---
if prompt := st.chat_input("Mesajınızı yazın..."):
    store.add_message("user", prompt)
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        answer = st.write_stream(stream_chat(model, system_prompt, store.messages))

    store.add_message("assistant", answer)
