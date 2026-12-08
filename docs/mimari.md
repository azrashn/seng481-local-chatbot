# Sistem Mimarisi (Issue #4)

Uygulama, açık kaynak bir büyük dil modelini (LLM) kullanıcının kendi bilgisayarında çalıştıran bir sohbet arayüzüdür. Bu belge [`app.py`](../app.py) ve [`prompts.py`](../prompts.py) dosyalarındaki mevcut kodu anlatır.

## 1. Bileşen diyagramı

```mermaid
flowchart LR
    user(["Kullanıcı"])

    subgraph pc["Kullanıcının bilgisayarı"]
        ui["Arayüz<br/>Streamlit, tarayıcıda localhost:8501"]

        subgraph app["Uygulama katmanı (Python)"]
            main["app.py<br/>ayarlar, sohbet akışı"]
            prompts["prompts.py<br/>personalar ve ortak kurallar"]
            history[("st.session_state.messages<br/>sohbet geçmişi, bellekte")]
        end

        ollama["Ollama sunucusu<br/>localhost:11434"]
        llm["Yerel LLM<br/>varsayılan: gemma3:4b"]
    end

    user <--> ui
    ui <--> main
    prompts -->|"PERSONAS, DEFAULT_PERSONA"| main
    main <--> history
    main <-->|"ollama Python kütüphanesi<br/>list ve chat, HTTP"| ollama
    ollama <--> llm
```

### Bileşenlerin sorumlulukları

| Bileşen | Sorumluluk |
|---|---|
| **Arayüz (Streamlit)** | Kenar çubuğunda model seçimi, persona seçimi, düzenlenebilir sistem promptu ve "Sohbeti temizle" düğmesi. Ana alanda sohbet balonları, mesaj kutusu ve akan cevap. |
| **Uygulama katmanı (`app.py`)** | Yüklü modelleri `get_local_models()` ile listeler; `gemma3:4b` yüklüyse onu, değilse listedeki ilk modeli seçili getirir. Sohbet geçmişini tutar, Ollama'ya gidecek mesaj listesini oluşturur ve gelen cevabı ekrana aktarır. |
| **Promptlar (`prompts.py`)** | Üç personayı ("Genel asistan", "Ders asistanı", "Kod asistanı") tanımlar. Her sistem promptu = rol tanımı + ortak kurallar (`BASE_RULES`) + role özel yönergeler. |
| **Sohbet geçmişi (`st.session_state.messages`)** | `{"role", "content"}` sözlüklerinden oluşan liste. Yalnızca kullanıcı ve asistan mesajlarını tutar; sistem promptu buraya yazılmaz. |
| **Ollama** | Modelleri bilgisayarda saklar ve çalıştırır; yerel bir HTTP API sunar. Mümkünse ekran kartını (GPU), değilse işlemciyi kullanır. |
| **Yerel LLM** | Kendisine verilen mesaj listesine göre cevabı parça parça üretir. İstekler arasında sohbeti hatırlamaz; bağlam her istekte yeniden gönderilir. |

Arayüz ile uygulama katmanı ayrı servisler değildir: ikisi de aynı Streamlit sürecinde, `app.py` içinde çalışır. Ayrım mantıksaldır.

## 2. Bir mesajın akışı

```mermaid
sequenceDiagram
    autonumber
    actor U as Kullanıcı
    participant UI as Arayüz (Streamlit)
    participant A as Uygulama (app.py)
    participant H as Geçmiş (session_state)
    participant O as Ollama
    participant M as Yerel LLM

    U->>UI: Mesajı yazar ve gönderir (st.chat_input)
    UI->>A: Betik baştan çalışır, prompt değişkeni dolu gelir
    A->>O: ollama.list()
    O-->>A: Yüklü modeller
    A->>UI: Kenar çubuğunu ve önceki mesajları çizer
    A->>H: Kullanıcı mesajını ekler
    A->>UI: Kullanıcı mesajını gösterir
    A->>A: full_history = sistem promptu + tüm geçmiş
    A->>O: ollama.chat(model, messages=full_history, stream=True)
    O->>M: Mesajları modele verir

    loop Cevap tamamlanana kadar
        M-->>O: Yeni token'lar
        O-->>A: chunk
        A-->>UI: stream() parçayı st.write_stream'e verir
        UI-->>U: Cevap ekranda büyür
    end

    UI-->>A: st.write_stream cevabın tam metnini döndürür
    A->>H: Cevabı "assistant" rolüyle ekler
```

### Adımların açıklaması

1. **Betiğin yeniden çalışması:** Streamlit her etkileşimde `app.py` dosyasını baştan sona yeniden çalıştırır. Mesajların kaybolmaması için geçmiş `st.session_state` içinde tutulur. Ollama'ya ulaşılamazsa veya yüklü model yoksa kenar çubuğunda hata gösterilir ve `st.stop()` ile çalışma durur.
2. **Sohbet geçmişi:** Yeni mesaj `{"role": "user", "content": ...}` olarak listeye eklenir ve ekrana yazılır.
3. **Prompt oluşturma:** Kenar çubuğundaki sistem promptu listenin başına eklenir:
   ```python
   full_history = [{"role": "system", "content": system_prompt}] + st.session_state.messages
   ```
   Sistem promptu her istekte güncel metin kutusundan alınır. Bu yüzden persona veya prompt değiştirildiğinde geçmiş silinmez, yeni prompt sonraki mesajdan itibaren uygulanır.
4. **Ollama'ya istek:** `ollama.chat` seçili model, `full_history` ve `stream=True` ile çağrılır.
5. **Akan (streaming) cevap:** `stream()` üreteci her parçanın `chunk["message"]["content"]` alanını verir; `st.write_stream` bunları geldikçe ekrana yazar.
6. **Geçmişe kaydetme:** Akış bitince tam cevap `"assistant"` rolüyle geçmişe eklenir ve sonraki isteğin bağlamı olur.

### Mevcut sınırlamalar

- Geçmiş yalnızca bellektedir; sayfa yenilenince veya uygulama kapanınca kaybolur. README'deki SQLite ile kaydetme özelliği henüz eklenmemiştir.
- Geçmiş kısaltılmadan gönderilir. Çok uzun sohbetlerde modelin bağlam penceresi aşılırsa eski mesajlar dikkate alınmayabilir.
- `ollama.chat` çağrısında hata yakalama yoktur. İstek sırasında Ollama kapanırsa Streamlit hata ekranı gösterir ve kullanıcı mesajı geçmişte cevapsız kalır.

## 3. Teknoloji seçimleri ve gerekçeleri

### Neden Ollama?

- **Kolay kurulum:** Model tek komutla indirilir (`ollama pull gemma3:4b`); model dosyalarını ve çalışma ortamını elle ayarlamak gerekmez.
- **Hazır yerel API ve Python kütüphanesi:** Uygulamanın ihtiyacı olan iki işlem (`ollama.list`, `ollama.chat`) ve streaming doğrudan desteklenir.
- **Model değiştirmek kolay:** Yüklenen her model kenar çubuğundaki listede görünür; kod değişikliği gerekmez. [Model karşılaştırması](model-karsilastirma.md) da bu sayede yapıldı.
- **Platform desteği:** Windows, macOS ve Linux'ta çalışır.

### Neden Streamlit?

- **Yalnızca Python:** Ayrı bir HTML/CSS/JavaScript ön yüzü ve ayrı bir backend API'si yazmak gerekmez; ekip tek dille çalışır.
- **Hazır sohbet bileşenleri:** `st.chat_input`, `st.chat_message` ve `st.write_stream` sohbet arayüzünü ve akan cevabı birkaç satırda sağlar.
- **Basit durum yönetimi:** Sohbet geçmişi için `st.session_state` yeterlidir.
- **Bedeli:** Arayüz üzerinde özelleştirme sınırlıdır ve her etkileşimde betiğin tamamı yeniden çalışır. Bu projenin ölçeğinde kabul edilebilir.

### Neden yerel model?

- **Veri gizliliği:** Mesajlar ve cevaplar, varsayılan ayarlarda aynı bilgisayardaki Ollama'ya gider; üçüncü taraf bir LLM servisine gönderilmez.
- **İnternet gerektirmez:** Kurulum ve model indirme tamamlandıktan sonra sohbet çevrimdışı çalışır.
- **API anahtarı ve ücret yok:** Kullanım başına maliyet, kota veya anahtar yönetimi yoktur.
- **Kontrol:** Kullanılan model sürümüne ekip karar verir; bir servis sağlayıcının modeli değiştirmesi veya kapatması projeyi etkilemez.
- **Bedeli:** Hız ve kalite bilgisayarın donanımına bağlıdır, modeller disk ve bellek kullanır, küçük modeller yanlış veya uydurma cevap verebilir.

**Gizlilik için dikkat edilecekler:**

- `OLLAMA_HOST` ortam değişkeni başka bir makineyi gösterirse mesajlar o makineye gider.
- Streamlit varsayılan olarak anonim kullanım istatistiği toplar. Kapatmak için: `streamlit run app.py --browser.gatherUsageStats false`
- Streamlit varsayılan olarak yerel ağdan da erişilebilir olabilir. Yalnızca bu bilgisayardan erişim için: `streamlit run app.py --server.address localhost`

### Neden gemma3:4b?

Test edilen üç model içinde kalite ve hız dengesi en iyi olanıdır: ortalama kalite 4,1/5 (qwen3:8b: 4,2), soru başına 1,2 sn (qwen3:8b: 7,8 sn) ve 2,9 GB bellek. Ölçümler test bilgisayarının donanımına özgüdür; ayrıntılar [model-karsilastirma.md](model-karsilastirma.md) dosyasındadır.
