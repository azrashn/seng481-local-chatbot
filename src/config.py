"""Uygulama ayarları (Issue #7).

Varsayılan model ve diğer sabitler tek yerde tutulur; app.py ve diğer
katmanlar buradan okur. Sistem promptları için bkz. prompts.py.
"""

# Model karşılaştırmasına göre seçilen varsayılan model (bkz. docs/model-karsilastirma.md)
DEFAULT_MODEL = "gemma3:4b"
DEFAULT_TEMPERATURE = 0.7

# Sohbetlerin kaydedildiği SQLite dosyası (*.db .gitignore'da)
DB_PATH = "data/chats.db"

# Arayüz (renk teması .streamlit/config.toml dosyasındadır)
APP_TITLE = "Yerel LLM Chatbot"
APP_ICON = "🤖"
