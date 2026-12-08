"""Arayüz cilası: stil (CSS), başlık ve boş sohbet için karşılama ekranı.

Mantık içermez; yalnızca görünümle ilgilidir. app.py bu dosyadaki üç fonksiyonu çağırır:
    inject_css()                      # sayfa stili
    header(icon, title, subtitle)     # başlık
    welcome(model)                    # boş sohbette karşılama; seçilen örnek soruyu döndürür
"""

import html

import streamlit as st

# Streamlit sürümleri arasında test kimlikleri (data-testid) değişebilir; stil bozulursa
# sohbet yine çalışır, yalnızca görünüm sadeleşir.
CSS = """
<style>
.block-container { max-width: 760px; padding-top: 2.4rem; padding-bottom: 7rem; }

/* Başlık */
.app-header { display: flex; align-items: center; gap: 0.95rem; margin-bottom: 1.1rem; }
.app-logo {
    width: 52px; height: 52px; border-radius: 15px; display: grid; place-items: center;
    font-size: 1.6rem; flex: none;
    background: #EEF2FF; border: 1px solid #C7D2FE;
    box-shadow: 0 6px 16px rgba(79, 70, 229, 0.18);
}
.app-title { font-size: 1.7rem; font-weight: 700; line-height: 1.15; color: #1E1B4B; }
.app-sub { color: #6B7280; font-size: 0.92rem; margin-top: 0.2rem; }

/* Sohbet balonları */
[data-testid="stChatMessage"] {
    border-radius: 16px; padding: 0.95rem 1.1rem; margin-bottom: 0.6rem;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background: #EEF2FF;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
    background: #FFFFFF; border: 1px solid #E5E7EB;
    box-shadow: 0 1px 3px rgba(17, 24, 39, 0.05);
}
[data-testid="stChatInput"] { border-radius: 16px; }

/* Kenar çubuğu */
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 { font-size: 1.05rem; padding-top: 0.4rem; }
[data-testid="stSidebar"] .stButton > button { border-radius: 10px; }
[data-testid="stSidebar"] [data-testid="stColumn"] .stButton > button { padding-left: 0.35rem; padding-right: 0.35rem; }
[data-testid="stSidebar"] [data-testid="stExpander"] { border-radius: 12px; background: #FFFFFF; }

/* Karşılama ekranı */
.welcome { text-align: center; padding: 2.6rem 0 1.4rem; }
.welcome h2 { font-size: 1.9rem; font-weight: 700; color: #1E1B4B; margin: 0 0 0.4rem; padding: 0; }
.welcome p { color: #6B7280; margin: 0 0 1.1rem; }
.chips { display: flex; gap: 0.5rem; justify-content: center; flex-wrap: wrap; }
.chip {
    font-size: 0.82rem; color: #4338CA; background: #EEF2FF;
    border: 1px solid #C7D2FE; border-radius: 999px; padding: 0.28rem 0.8rem;
}
.suggest-label { color: #6B7280; font-size: 0.85rem; margin: 1.6rem 0 0.5rem; }
.main .stButton > button, [data-testid="stMain"] .stButton > button {
    border-radius: 14px; text-align: left; padding: 0.8rem 1rem; height: auto;
    justify-content: flex-start; min-height: 3.4rem;
}
</style>
"""

# (emoji, örnek soru)
SUGGESTIONS = [
    ("✍️", "Kısa ve nazik bir e-posta taslağı yazar mısın?"),
    ("🐍", "Python'da liste ile sözlük farkını örnekle anlat."),
    ("📚", "Bir konuyu sade bir dille, adım adım anlatır mısın?"),
    ("🗓️", "Bu hafta için gerçekçi bir çalışma planı öner."),
]

FEATURES = ["🔒 Veriler bilgisayarda kalır", "💬 Sohbetler kaydedilir", "📄 PDF'e soru sorabilirsin"]


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def header(icon: str, title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="app-header"><div class="app-logo">{html.escape(icon)}</div>'
        f'<div><div class="app-title">{html.escape(title)}</div>'
        f'<div class="app-sub">{html.escape(subtitle)}</div></div></div>',
        unsafe_allow_html=True,
    )


def welcome(model: str) -> str | None:
    """Boş sohbette karşılama ve örnek sorular gösterir; tıklanan soruyu döndürür."""
    chips = "".join(f'<span class="chip">{html.escape(f)}</span>' for f in FEATURES)
    st.markdown(
        f'<div class="welcome"><h2>Bugün ne konuşalım?</h2>'
        f"<p>Şu an <b>{html.escape(model)}</b> modeliyle konuşuyorsun.</p>"
        f'<div class="chips">{chips}</div></div>'
        '<div class="suggest-label">Bir örnekle başla:</div>',
        unsafe_allow_html=True,
    )
    clicked = None
    columns = st.columns(2)
    for i, (emoji, text) in enumerate(SUGGESTIONS):
        if columns[i % 2].button(f"{emoji}  {text}", key=f"suggest_{i}", use_container_width=True):
            clicked = text
    return clicked
