# SENG 481 – P02: Yerel LLM Chatbot

Açık kaynak bir büyük dil modelini (LLM) **tamamen kendi bilgisayarımızda** çalıştıran basit bir sohbet uygulaması. Model [Ollama](https://ollama.com) ile yerelde çalışır; internet bağlantısı veya ücretli API gerekmez, veriler bilgisayardan dışarı çıkmaz.

## Ekip

| Üye | Sorumluluk |
|---|---|
| Esma Azra Şahin | LLM entegrasyonu, model seçimi ve karşılaştırma, prompt tasarımı |
| Sıla Yıldırım | Backend: sohbet geçmişi, veritabanı |
| Fatih Oğuz Kaya | Frontend: arayüz tasarımı |
| Belis Özçelik | RAG (belge tabanlı soru-cevap), test, dokümantasyon |

## Mimari

```
[Streamlit arayüzü]  →  [Python uygulama katmanı]  →  [Ollama + yerel LLM]
                         sohbet geçmişi, prompt        localhost:11434
```

## Proje yapısı

```
app.py              # sadece arayüz (Streamlit)
prompts.py          # sistem promptları ve personalar
ui.py               # arayüz cilası: stil, başlık, karşılama ekranı
export.py           # sohbeti .md/.txt/.json olarak dışa aktarma
src/config.py       # varsayılan model ve sabitler
src/llm_client.py   # Ollama çağrıları (model listesi, akışlı sohbet)
src/context.py      # uzun sohbetlerde bağlam kırpma
src/errors.py       # Ollama hatalarını anlaşılır Türkçe mesaja çevirme
src/chat_store.py   # sohbetleri SQLite'a kaydeden katman (data/chats.db)
src/rag.py          # PDF soru-cevap: parçalama, embedding, ChromaDB araması
```

## Kurulum

1. **Ollama'yı kurun:** https://ollama.com/download
2. **Varsayılan modeli indirin** (8 GB RAM yeterli, yaklaşık 3,4 GB disk):
   ```bash
   ollama pull gemma3:4b
   ```
   Uygulama yüklüyse bu modeli otomatik seçer. Daha güçlü bilgisayarlarda (en az 16 GB RAM
   veya 8 GB ekran kartı) `qwen3:8b` de kullanılabilir; biraz daha iyi ama yaklaşık 6 kat yavaş.
   `llama3.2:3b` Türkçede zayıf kaldığı için önerilmez. Ayrıntılar: [docs/model-karsilastirma.md](docs/model-karsilastirma.md)

   PDF soru-cevap (RAG) için embedding modelini de indirin (~270 MB):
   ```bash
   ollama pull nomic-embed-text
   ```
   Arayüze bağlanmadan önce komut satırından denemek için:
   `python -m src.rag belge.pdf "Belgede ne anlatılıyor?"`
3. **Python bağımlılıklarını kurun** (Python 3.10+):
   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```
4. **Uygulamayı çalıştırın:**
   ```bash
   streamlit run app.py
   ```
   Tarayıcıda `http://localhost:8501` açılır.

## Özellikler

- [x] Yerel model ile sohbet
- [x] Sohbet geçmişi (bağlamı hatırlama)
- [x] Cevabın akarak gelmesi (streaming)
- [x] Model seçimi ve düzenlenebilir sistem promptu
- [x] Sohbeti `.md` / `.txt` / `.json` olarak indirme, her cevapta yanıt süresi ve model bilgisi
- [x] Sohbetleri kaydetme (SQLite), eski sohbetleri açma ve silme
- [x] PDF yükleyip belgeye göre soru sorma (RAG), kaynak sayfası gösterilir
- [x] Model karşılaştırma raporu

## Çalışma düzeni

- Her iş için bir **issue** açılır ve kişiye atanır.
- `main` dalına doğrudan push yapılmaz; her issue için ayrı dal açılır:
  `feature/<issue-no>-kisa-aciklama` (ör. `feature/7-sqlite-kayit`)
- İş bitince **Pull Request** açılır, en az bir ekip arkadaşı inceler, sonra birleştirilir.
- Commit mesajlarında issue numarası geçer: `Sohbet kaydı eklendi (#7)`

## Lisans

MIT
