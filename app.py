"""SENG 481 - P02: Yerelde çalışan açık kaynak LLM ile basit chatbot.

Çalıştırmak için:
    1. Ollama kurulu ve çalışıyor olmalı (https://ollama.com)
    2. ollama pull gemma3:4b
    3. pip install -r requirements.txt
    4. streamlit run app.py
"""

import ollama
import streamlit as st

from prompts import DEFAULT_PERSONA, PERSONAS

# Model karşılaştırmasına göre seçilen varsayılan model (bkz. docs/model-karsilastirma.md)
DEFAULT_MODEL = "gemma3:4b"


def get_local_models() -> list[str]:
    """Bilgisayarda yüklü Ollama modellerini listeler."""
    try:
        response = ollama.list()
        return [m.model for m in response.models]
    except Exception:
        return []


st.set_page_config(page_title="Yerel Chatbot", page_icon="💬")
st.title("💬 Yerel LLM Chatbot")

# --- Kenar çubuğu: ayarlar ---
with st.sidebar:
    st.header("Ayarlar")
    models = get_local_models()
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
        st.session_state.messages = []
        st.rerun()

# --- Sohbet geçmişi ---
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# --- Yeni mesaj ---
if prompt := st.chat_input("Mesajınızı yazın..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    full_history = [{"role": "system", "content": system_prompt}] + st.session_state.messages

    with st.chat_message("assistant"):
        def stream():
            for chunk in ollama.chat(model=model, messages=full_history, stream=True):
                yield chunk["message"]["content"]

        answer = st.write_stream(stream())

    st.session_state.messages.append({"role": "assistant", "content": answer})
