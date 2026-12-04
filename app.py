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

import ollama
import streamlit as st

from export import EXPORT_FORMATS, export_chat, format_response_info
from prompts import DEFAULT_PERSONA, PERSONAS

# Model karşılaştırmasına göre seçilen varsayılan model (bkz. docs/model-karsilastirma.md)
DEFAULT_MODEL = "gemma3:4b"
DEFAULT_TEMPERATURE = 0.7

# Renk teması .streamlit/config.toml dosyasındadır
APP_TITLE = "Yerel LLM Chatbot"
APP_ICON = "🤖"


def get_local_models() -> list[str]:
    """Bilgisayarda yüklü Ollama modellerini listeler."""
    try:
        response = ollama.list()
        return [m.model for m in response.models]
    except Exception:
        return []


st.set_page_config(page_title=APP_TITLE, page_icon=APP_ICON)
st.title(f"{APP_ICON} {APP_TITLE}")
st.caption("Model tamamen kendi bilgisayarınızda çalışır; verileriniz dışarı çıkmaz.")

# --- Kenar çubuğu: ayarlar ---
with st.sidebar:
    st.header("⚙️ Ayarlar")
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
        st.session_state.messages = []
        st.rerun()

# --- Sohbet geçmişi ---
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "model" in msg:
            st.caption(format_response_info(msg))

# --- Yeni mesaj ---
if prompt := st.chat_input("Mesajınızı yazın..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Ollama'ya yalnızca rol ve içerik gider; yanıt bilgileri arayüze aittir
    full_history = [{"role": "system", "content": system_prompt}] + [
        {"role": m["role"], "content": m["content"]} for m in st.session_state.messages
    ]

    with st.chat_message("assistant"):
        timing = {}

        def stream():
            start = time.perf_counter()
            for chunk in ollama.chat(
                model=model,
                messages=full_history,
                stream=True,
                options={"temperature": temperature},
            ):
                yield chunk["message"]["content"]
            timing["duration"] = time.perf_counter() - start

        tokens = stream()
        # İlk parça gelene kadar (model yüklenirken uzun sürebilir) gösterge döner
        with st.spinner("Düşünüyor..."):
            first_token = next(tokens, "")

        answer = st.write_stream(chain([first_token], tokens))
        reply = {"role": "assistant", "content": answer, "model": model, **timing}
        st.caption(format_response_info(reply))

    st.session_state.messages.append(reply)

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
        data=export_chat(st.session_state.messages, fmt),
        file_name=f"sohbet_{datetime.now():%Y%m%d_%H%M%S}.{fmt}",
        mime=EXPORT_FORMATS[fmt],
        disabled=not st.session_state.messages,
    )
