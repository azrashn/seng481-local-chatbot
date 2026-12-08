"""Arayüz cilası: koyu tema üzerine stil (CSS), başlık ve boş sohbet için karşılama ekranı.

Mantık içermez; yalnızca görünümle ilgilidir. app.py bu dosyadaki üç fonksiyonu çağırır:
    inject_css()                      # sayfa stili
    header(icon, title, subtitle)     # başlık
    welcome(model)                    # boş sohbette karşılama; seçilen örnek soruyu döndürür

Renk teması .streamlit/config.toml'dadır. Aşağıdaki CSS Streamlit'in iç `data-testid`
değerlerine dayanır; sürüm değişirse görünüm sadeleşebilir ama sohbet bozulmaz.
"""

import html

import streamlit as st

CSS = """
<style>
:root {
    --accent: #D946EF;
    --accent-2: #22D3EE;
    --panel: rgba(255, 255, 255, 0.045);
    --line: rgba(255, 255, 255, 0.09);
    --muted: #BBAEE8;
}

/* Zemin: iki köşede yumuşak parıltı */
[data-testid="stApp"] {
    background:
        radial-gradient(900px 520px at 85% -8%, rgba(236, 72, 153, 0.32), transparent 62%),
        radial-gradient(800px 460px at 5% 0%, rgba(34, 211, 238, 0.20), transparent 58%),
        radial-gradient(900px 500px at 70% 105%, rgba(251, 146, 60, 0.16), transparent 60%),
        radial-gradient(700px 400px at 20% 95%, rgba(139, 92, 246, 0.22), transparent 60%),
        #0E0A1F;
}
[data-testid="stHeader"] { background: transparent; }
.block-container, [data-testid="stBottomBlockContainer"] { max-width: 780px; }
.block-container { padding-top: 2.2rem; padding-bottom: 8rem; }

/* Başlık */
.app-header { display: flex; align-items: center; gap: 1rem; margin-bottom: 1.8rem; }
.app-logo {
    width: 54px; height: 54px; border-radius: 17px; display: grid; place-items: center;
    font-size: 1.7rem; flex: none;
    background: linear-gradient(135deg, #F472B6 0%, #A855F7 50%, #22D3EE 110%);
    box-shadow: 0 10px 28px rgba(236, 72, 153, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.35);
}
.app-title {
    font-size: 1.75rem; font-weight: 800; line-height: 1.1; letter-spacing: -0.02em;
    background: linear-gradient(90deg, #FFFFFF 0%, #FBCFE8 50%, #67E8F9 100%);
    -webkit-background-clip: text; background-clip: text; color: transparent;
}
.app-sub { color: var(--muted); font-size: 0.9rem; margin-top: 0.25rem; }

/* Sohbet balonları: kullanıcı sağda degrade, asistan solda cam kart */
[data-testid="stChatMessage"] { border-radius: 20px; padding: 0.9rem 1.15rem; margin-bottom: 0.75rem; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    flex-direction: row-reverse; margin-left: auto; width: fit-content; max-width: 84%;
    background: linear-gradient(135deg, #EC4899 0%, #8B5CF6 100%);
    border-radius: 20px 20px 5px 20px;
    box-shadow: 0 10px 28px rgba(236, 72, 153, 0.38);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) * { color: #FFFFFF; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
    background: var(--panel); border: 1px solid var(--line);
    border-left: 3px solid #F472B6;
    border-radius: 5px 20px 20px 20px;
    backdrop-filter: blur(8px);
}
[data-testid="stChatMessageAvatarUser"], [data-testid="stChatMessageAvatarAssistant"] {
    border-radius: 50%;
}
[data-testid="stCaptionContainer"], .stCaption { color: var(--muted); }

/* Mesaj kutusu */
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: transparent; }
[data-testid="stChatInput"] {
    border-radius: 20px; background: #1A1236;
    border: 1px solid rgba(236, 72, 153, 0.45);
    box-shadow: 0 14px 40px rgba(0, 0, 0, 0.45);
}
[data-testid="stChatInput"]:focus-within {
    border-color: #F472B6; box-shadow: 0 0 0 3px rgba(236, 72, 153, 0.30), 0 14px 40px rgba(0, 0, 0, 0.45);
}

/* Kenar çubuğu */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1D1340 0%, #0E0A1F 100%);
    border-right: 1px solid var(--line);
}
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
    font-size: 0.74rem; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase;
    color: var(--muted); padding-top: 0.5rem;
}
[data-testid="stSidebar"] hr { border-color: var(--line); }
[data-testid="stSidebar"] [data-testid="stExpander"] {
    border-radius: 14px; background: var(--panel); border: 1px solid var(--line);
}
[data-testid="stSidebar"] .stButton > button { border-radius: 12px; }
[data-testid="stSidebar"] [data-testid="stColumn"] .stButton > button { padding-left: 0.35rem; padding-right: 0.35rem; }

/* Düğmeler */
.stButton > button, .stDownloadButton > button {
    border-radius: 14px; border: 1px solid var(--line); background: var(--panel);
    transition: transform 0.15s ease, border-color 0.15s ease, box-shadow 0.15s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    border-color: #F472B6; box-shadow: 0 8px 22px rgba(236, 72, 153, 0.30);
}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #EC4899, #8B5CF6); border: none; color: #fff;
    box-shadow: 0 8px 20px rgba(236, 72, 153, 0.35);
}

/* Karşılama ekranı */
.welcome { text-align: center; padding: 2.4rem 0 0.6rem; }
.welcome h2 {
    font-size: 2.7rem; font-weight: 800; letter-spacing: -0.03em; line-height: 1.1;
    margin: 0 0 0.6rem; padding: 0;
    background: linear-gradient(90deg, #F9A8D4 0%, #C4B5FD 50%, #67E8F9 100%);
    -webkit-background-clip: text; background-clip: text; color: transparent;
}
.welcome p { color: var(--muted); font-size: 1.02rem; margin: 0; }
.welcome p b { color: #E6E8FF; }
.features { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.8rem; margin: 1.8rem 0 0.4rem; }
.feature {
    background: var(--panel); border: 1px solid var(--line); border-radius: 18px;
    padding: 1rem 1rem 1.05rem; text-align: left; backdrop-filter: blur(8px);
}
.feature .ico {
    width: 38px; height: 38px; border-radius: 12px; display: grid; place-items: center; font-size: 1.15rem;
    background: linear-gradient(135deg, #EC4899, #8B5CF6);
    margin-bottom: 0.6rem;
}
.feature:nth-child(2) .ico { background: linear-gradient(135deg, #22D3EE, #3B82F6); }
.feature:nth-child(3) .ico { background: linear-gradient(135deg, #FB923C, #F43F5E); }
.feature b { display: block; font-size: 0.95rem; margin-bottom: 0.15rem; }
.feature span { color: var(--muted); font-size: 0.82rem; line-height: 1.35; }
.suggest-label {
    color: var(--muted); font-size: 0.74rem; font-weight: 700; letter-spacing: 0.14em;
    text-transform: uppercase; margin: 1.9rem 0 0.6rem;
}
[data-testid="stMain"] .stButton > button {
    border-radius: 16px; padding: 1rem 1.1rem; min-height: 4.1rem; height: auto;
}
[data-testid="stMain"] .stButton > button:hover { transform: translateY(-2px); }
</style>
"""

# (emoji, örnek soru)
SUGGESTIONS = [
    ("✍️", "Kısa ve nazik bir e-posta taslağı yazar mısın?"),
    ("🐍", "Python'da liste ile sözlük farkını örnekle anlat."),
    ("📚", "Bir konuyu sade bir dille, adım adım anlatır mısın?"),
    ("🗓️", "Bu hafta için gerçekçi bir çalışma planı öner."),
]

# (emoji, başlık, açıklama)
FEATURES = [
    ("🔒", "Gizli", "Model ve veriler yalnızca bu bilgisayarda kalır."),
    ("💾", "Hatırlar", "Sohbetler kaydedilir, istediğin zaman geri açarsın."),
    ("📄", "Belgeni okur", "PDF yükle, kaynaklı cevaplar al."),
]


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
    cards = "".join(
        f'<div class="feature"><div class="ico">{html.escape(ico)}</div>'
        f"<b>{html.escape(title)}</b><span>{html.escape(desc)}</span></div>"
        for ico, title, desc in FEATURES
    )
    st.markdown(
        f'<div class="welcome"><h2>Bugün ne konuşalım?</h2>'
        f"<p>Şu an <b>{html.escape(model)}</b> modeliyle konuşuyorsun.</p>"
        f'<div class="features">{cards}</div></div>'
        '<div class="suggest-label">Bir örnekle başla</div>',
        unsafe_allow_html=True,
    )
    clicked = None
    columns = st.columns(2)
    for i, (emoji, text) in enumerate(SUGGESTIONS):
        if columns[i % 2].button(f"{emoji}  {text}", key=f"suggest_{i}", use_container_width=True):
            clicked = text
    return clicked
