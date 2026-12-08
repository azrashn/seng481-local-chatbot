"""Uygulama ayarları (Issue #7).

Varsayılan model ve diğer sabitler tek yerde tutulur; app.py ve diğer
katmanlar buradan okur. Sistem promptları için bkz. prompts.py.
"""

# Model karşılaştırmasına göre seçilen varsayılan model (bkz. docs/model-karsilastirma.md)
DEFAULT_MODEL = "gemma3:4b"
DEFAULT_TEMPERATURE = 0.7

# Bağlam penceresi (Issue #9): modele gönderilen geçmiş bu bütçeye sığacak şekilde
# kırpılır. Ollama'nın varsayılan pencere boyutu; daha büyük bir modelle
# çalışırken buradan artırılabilir.
CONTEXT_TOKENS = 4096
REPLY_RESERVE_TOKENS = 512  # cevaba ayrılan pay

# Sohbetlerin kaydedildiği SQLite dosyası (*.db .gitignore'da)
DB_PATH = "data/chats.db"

# Arayüz (renk teması .streamlit/config.toml dosyasındadır)
APP_TITLE = "Yerel LLM Chatbot"
APP_ICON = "🤖"

# PDF ile soru-cevap / RAG (Issue #12, bkz. docs/gereksinimler.md Ek 9.2)
EMBED_MODEL = "nomic-embed-text"  # ollama pull nomic-embed-text
CHROMA_DIR = "chroma_db"  # .gitignore'da
CHUNK_SIZE = 800  # karakter
CHUNK_OVERLAP = 150  # karakter
RAG_TOP_K = 4  # soruya en yakın kaç parça modele gönderilir
MAX_PDF_MB = 20
# Belgeye dayalı cevaplarda rastgelelik istenmez: aynı soru hep aynı cevabı almalı.
# Varsayılan temperature ile model bazen bilgi parçada olduğu hâlde "bulunamadı"
# diyebiliyor (Mac'te gözlendi, PR #24).
RAG_TEMPERATURE = 0.0
