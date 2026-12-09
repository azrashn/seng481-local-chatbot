# Gereksinim Analizi Dokümanı (SRS)

**Proje:** SENG 481 – P02 · Yerel LLM Chatbot
**Repo:** `azrashn/seng481-local-chatbot`
**İlgili issue:** #3 – Gereksinim analizi dokümanı
**Hazırlayan:** Belis Özçelik (RAG, test ve dokümantasyon)
**Sürüm:** 1.3 · **Tarih:** 09.12.2026 · **Durum:** Kod dondurma sonrası güncel

| Sürüm | Tarih | Değişiklik | Yazar |
|---|---|---|---|
| 1.0 | 20.11.2026 | İlk sürüm | Belis Özçelik |
| 1.1 | 29.11.2026 | Varsayılan model `gemma3:4b` (#5), persona seçimi (#6), proje takvimi ve cevap kalitesi gereksinimleri eklendi | Belis Özçelik |
| 1.2 | 30.11.2026 | PR #17 inceleme düzeltmeleri: FR referansları, FR-3 kabul kriterleri koda göre ayrıldı, performans hedeflerinin ölçülmemiş olduğu belirtildi, NFR-10/11 doğrulama notları | Belis Özçelik |
| 1.3 | 09.12.2026 | Kod dondurma (9 Ara) itibarıyla her gereksinimin uygulama durumu izlenebilirlik matrisine eklendi; NFR-11 notu güncellendi; NFR-14 için `server.address` ayarı eklendi | Belis Özçelik |

---

## İçindekiler

1. [Giriş](#1-giriş)
2. [Proje Özeti ve Kapsam](#2-proje-özeti-ve-kapsam)
3. [Kullanıcı Profilleri ve Aktörler](#3-kullanıcı-profilleri-ve-aktörler)
4. [Fonksiyonel Gereksinimler](#4-fonksiyonel-gereksinimler)
5. [Fonksiyonel Olmayan Gereksinimler](#5-fonksiyonel-olmayan-gereksinimler)
6. [Sistem Kısıtları ve Varsayımlar](#6-sistem-kısıtları-ve-varsayımlar)
7. [Kullanım Senaryoları (Use Cases)](#7-kullanım-senaryoları-use-cases)
8. [İzlenebilirlik Matrisi](#8-izlenebilirlik-matrisi)
9. [Ekler](#9-ekler)

---

## 1. Giriş

### 1.1 Amaç

Bu doküman, açık kaynak bir büyük dil modelini (LLM) Ollama üzerinden tamamen yerelde çalıştıran, Streamlit arayüzlü sohbet botunun gereksinimlerini tanımlar. Doküman; geliştirme ekibine ortak bir referans sağlamak, her özelliğin ne zaman "bitmiş" sayılacağını kabul kriterleriyle netleştirmek ve 10–11 Aralık'ta tamamlanacak test planına (#13) temel oluşturmak için hazırlanmıştır. Yapısı IEEE 830 / ISO/IEC/IEEE 29148 yaklaşımını temel alır.

### 1.2 Hedef okuyucular

| Okuyucu | Dokümanı nasıl kullanır |
|---|---|
| Geliştirme ekibi (Esma, Sıla, Fatih, Belis) | Issue'ları uygularken kapsam ve kabul kriterlerine bakar |
| Test sorumlusu (#13) | Test senaryolarını FR/NFR kodlarından türetir |
| Ders yürütücüsü / değerlendirici | Projenin hedeflerini ve tamamlanma ölçütlerini görür |

### 1.3 Tanımlar ve kısaltmalar

| Terim | Açıklama |
|---|---|
| **LLM** | Large Language Model – büyük dil modeli |
| **Ollama** | Açık kaynak LLM'leri yerelde indirip çalıştıran, `localhost:11434` üzerinden API sunan araç |
| **Streaming (akışlı yanıt)** | Modelin cevabının tamamlanmasını beklemeden, üretildikçe parça parça ekrana yazılması |
| **Bağlam penceresi (context window)** | Modelin tek seferde işleyebildiği en fazla token sayısı (Ollama'da `num_ctx`) |
| **Token** | Modelin metni işlerken kullandığı alt birim (yaklaşık kelime parçası) |
| **RAG** | Retrieval-Augmented Generation – soruyla ilgili belge parçalarının bulunup modele bağlam olarak verilmesi |
| **Embedding** | Bir metin parçasının anlamını temsil eden sayısal vektör |
| **Chunk** | PDF metninin RAG için bölündüğü küçük parça |
| **ChromaDB** | Embedding'leri saklayıp benzerlik araması yapan yerel vektör veritabanı |
| **SQLite** | Tek dosyalı, sunucusuz ilişkisel veritabanı |
| **Sistem promptu** | Modelin davranışını belirleyen, her sohbetin başına eklenen talimat metni |
| **FR / NFR** | Functional / Non-Functional Requirement |
| **UC** | Use Case – kullanım senaryosu |

### 1.4 Öncelik gösterimi (MoSCoW)

| Öncelik | Anlamı |
|---|---|
| **Must** | Olmazsa olmaz. Final teslimde mutlaka çalışıyor olmalı. |
| **Should** | Önemli. Zaman sıkışırsa sadeleştirilebilir ama çıkarılmamalı. |
| **Could** | İsteğe bağlı. Zaman kalırsa yapılır. |

### 1.5 Referanslar

- SENG 481 P02 – Proje Planı ve Görev Dağılımı (19.11.2026)
- `docs/model-karsilastirma.md` – Yerel model karşılaştırması (#5, PR #16)
- `prompts.py` – Sistem promptları ve personalar (#6, PR #15)
- Repo `README.md` ve `app.py` (main dalı, ilk iskelet commit'i)
- Ollama dokümantasyonu – https://ollama.com
- Streamlit dokümantasyonu – https://docs.streamlit.io
- ChromaDB dokümantasyonu – https://docs.trychroma.com

---

## 2. Proje Özeti ve Kapsam

### 2.1 Proje özeti

Ticari sohbet botları (ChatGPT, Gemini vb.) kullanıcı verisini uzak sunuculara gönderir, internet bağlantısı ve çoğu zaman ücretli abonelik/API anahtarı gerektirir. Bu proje, aynı temel deneyimi **tamamen kullanıcının kendi bilgisayarında** sunan bir sohbet uygulaması geliştirmeyi amaçlar:

- Model Ollama ile yerelde çalışır; hiçbir mesaj, belge veya sohbet kaydı bilgisayardan dışarı çıkmaz.
- Çalışma sırasında internet bağlantısı veya ücretli API gerekmez.
- Kullanıcı Streamlit tabanlı bir web arayüzünden (`http://localhost:8501`) sohbet eder.
- Sohbetler SQLite'a kaydedilir ve daha sonra geri yüklenebilir.
- Kullanıcı bir PDF yükleyip içeriğine dair soru sorabilir (ChromaDB ile RAG).

### 2.2 Mevcut durum (başlangıç noktası)

`main` dalındaki uygulama (`app.py`, `prompts.py`) PR #15 ve #16 birleştirildikten sonra şu özellikleri hâlihazırda sağlar:

- [x] Yüklü Ollama modellerini listeleme ve kenar çubuğundan seçme
- [x] Varsayılan model olarak `gemma3:4b`'nin otomatik seçilmesi (`DEFAULT_MODEL`, #5)
- [x] Persona seçimi (Genel asistan, Ders asistanı, Kod asistanı) ve düzenlenebilir sistem promptu (#6)
- [x] Türkçe cevap ve "uydurma yok" kurallarını içeren ortak sistem promptu (`prompts.py`)
- [x] Oturum içi sohbet geçmişi (`st.session_state`) ve bağlamı hatırlama
- [x] Akışlı (streaming) cevap
- [x] "Sohbeti temizle" butonu
- [x] Ollama'ya bağlanılamazsa veya model yoksa hata mesajı

Bu doküman hem mevcut özellikleri (regresyon testleri için) hem de planlanan özellikleri kapsar.

### 2.3 Sistem bağlamı ve hedef mimari

```mermaid
flowchart LR
    U([Kullanıcı]) -->|tarayıcı<br/>localhost:8501| UI[Streamlit arayüzü<br/>app.py]
    subgraph APP[Uygulama katmanı - #7]
        LC[llm_client]
        CS[chat_store]
        CFG[config]
        RAG[rag modülü - #12]
    end
    UI --> APP
    LC -->|HTTP localhost:11434| OL[(Ollama + yerel LLM)]
    CS --> DB[(SQLite<br/>sohbet geçmişi)]
    RAG --> CH[(ChromaDB<br/>vektör deposu)]
    RAG -->|embedding| OL
```

Tüm bileşenler aynı bilgisayarda çalışır. Ayrıntılı mimari ve diyagramlar #4 (Sistem mimarisi) dokümanında yer alır.

### 2.4 Kapsam dahilindeki özellikler

| Özellik grubu | İlgili issue |
|---|---|
| Model listeleme, seçimi ve sistem promptu | mevcut, #5, #6 |
| Sohbet, bağlamı hatırlama ve akışlı yanıt | mevcut |
| Katmanlı kod yapısı (`llm_client`, `chat_store`, `config`) | #7 |
| Bağlam sınırı yönetimi ve hata yönetimi | #9 |
| Sohbetleri SQLite'a kaydetme ve geri yükleme | #8 |
| Arayüz iyileştirmeleri: sohbet listesi, ayarlar, tema | #10 |
| Sohbeti dışa aktarma ve yanıt bilgileri | #11 |
| PDF yükleyip belgeye göre soru-cevap (RAG) | #12 |
| Birim testleri ve test planı | #13 |

### 2.5 Kapsam dışı

- Çok kullanıcılı kullanım, kullanıcı hesabı, giriş/şifre sistemi
- Bulut üzerinde barındırma veya uzak sunucuya dağıtım
- Ücretli / bulut LLM API'leri (OpenAI, Anthropic, Gemini vb.)
- Model eğitimi veya ince ayar (fine-tuning)
- Taranmış (görüntü tabanlı) PDF'ler için OCR
- PDF dışındaki belge formatları (DOCX, PPTX vb.)
- Sesli giriş/çıkış, görsel üretimi
- Mobil uygulama

---

## 3. Kullanıcı Profilleri ve Aktörler

### 3.1 Kullanıcı profilleri

| Profil | Tanım | Teknik bilgi | Temel beklenti |
|---|---|---|---|
| **Son kullanıcı** | Öğrenci, araştırmacı veya gizliliğe önem veren herhangi bir kişi | Düşük–orta. Uygulamayı açıp kullanabilir, terminal bilgisi sınırlı olabilir. | Hızlı ve anlaşılır cevap, verilerinin dışarı çıkmaması, eski sohbetlerine ulaşabilmek |
| **Belge ile çalışan kullanıcı** | Ders notu, makale, rapor gibi PDF'ler hakkında soru soran son kullanıcı | Düşük–orta | Belgeye dayalı, kaynağı gösterilen doğru cevaplar |
| **Kurulumu yapan kullanıcı / geliştirici** | Ollama'yı, modeli ve Python ortamını kuran, model değiştiren kişi (ekip üyeleri dahil) | Orta–yüksek | Kolay kurulum, açık hata mesajları, model karşılaştırma imkânı |

### 3.2 Aktörler

| Aktör | Tür | Açıklama |
|---|---|---|
| **Kullanıcı** | Birincil (insan) | Arayüz üzerinden sohbet eden, model/ayar seçen, sohbet kaydeden ve PDF yükleyen kişi |
| **Ollama sunucusu** | İkincil (dış sistem) | Yerel LLM'i ve embedding modelini çalıştıran, `localhost:11434` üzerinden API sunan süreç |
| **SQLite veritabanı** | İkincil (veri deposu) | Sohbetleri ve mesajları kalıcı olarak saklar |
| **ChromaDB** | İkincil (veri deposu) | PDF parçalarının embedding'lerini saklar ve benzerlik araması yapar |
| **Dosya sistemi** | İkincil | Yüklenen PDF'lerin ve dışa aktarılan dosyaların yazıldığı yer |

---

## 4. Fonksiyonel Gereksinimler

Her gereksinim şu biçimde verilmiştir: **kod – başlık**, öncelik, ilgili issue, açıklama ve kabul kriterleri (KK). Kabul kriterleri test planında (#13) doğrudan test senaryosuna dönüştürülecek şekilde yazılmıştır.

### 4.1 Model yönetimi

#### FR-1 – Yerel modelleri listeleme
**Öncelik:** Must · **Issue:** mevcut, #7
**Açıklama:** Sistem, açılışta Ollama'da yüklü olan sohbet modellerini sorgulamalı ve kenar çubuğunda bir seçim listesi olarak göstermelidir.
**Kabul kriterleri:**
- KK-1.1: `ollama list` çıktısındaki tüm sohbet modelleri listede görünür.
- KK-1.2: Yalnızca embedding amaçlı modeller (ör. `nomic-embed-text`) sohbet modeli listesinde gösterilmez.
- KK-1.3: Hiç model yüklü değilse FR-16'daki hata mesajı gösterilir ve sohbet alanı devre dışı kalır.

#### FR-2 – Model seçimi
**Öncelik:** Must · **Issue:** mevcut, #5
**Açıklama:** Kullanıcı listeden bir model seçebilmeli; sonraki tüm mesajlar seçilen modelle yanıtlanmalıdır. Varsayılan model, #5'teki karşılaştırma sonucunda **`gemma3:4b`** olarak belirlenmiştir; şu an `app.py` içindeki `DEFAULT_MODEL` sabitinde tutulur, #7 ile `config` modülüne taşınmalıdır.
**Kabul kriterleri:**
- KK-2.1: Uygulama ilk açıldığında, yüklüyse `config`'teki varsayılan model seçili gelir; yüklü değilse listedeki ilk model seçilir.
- KK-2.2: Sohbet ortasında model değiştirildiğinde mevcut sohbet geçmişi korunur ve bir sonraki yanıt yeni modelden gelir.
- KK-2.3: Her asistan mesajının hangi modelle üretildiği kayıtta (FR-7) ve yanıt bilgilerinde (FR-19) tutulur.

#### FR-3 – Persona seçimi ve sistem promptunu düzenleme
**Öncelik:** Should · **Issue:** mevcut, #6
**Açıklama:** Kullanıcı hazır personalardan (Genel asistan, Ders asistanı, Kod asistanı) birini seçebilmeli; seçilen personanın sistem promptunu görüntüleyip değiştirebilmelidir. Tüm personalar `prompts.py`'deki ortak kuralları (yalnızca Türkçe cevap, uydurmama, belirsiz soruda açıklayıcı soru sorma, kısa cevap) içerir.
**Kabul kriterleri:**
- KK-3.1: Değiştirilen sistem promptu bir sonraki mesajdan itibaren uygulanır. *(mevcut)*
- KK-3.2: Başka bir persona seçildiğinde metin kutusu o personanın promptunu gösterir; bir personada yapılan düzenleme, oturum boyunca o personaya geri dönüldüğünde korunur. *(mevcut)*
- KK-3.3: Uygulama ilk açıldığında "Genel asistan" personası seçili gelir. *(mevcut)*
- KK-3.4: Sistem promptu boş bırakılırsa personanın varsayılan promptu kullanılır. *(uygulanmadı – 9 Ara kod dondurmasına yetişmedi)*
- KK-3.5: Kullanıcı düzenlediği promptu tek tıkla personanın varsayılan promptuna döndürebilir. *(uygulanmadı – 9 Ara kod dondurmasına yetişmedi)*

### 4.2 Sohbet

#### FR-4 – Mesaj gönderme ve bağlamı hatırlayan yanıt
**Öncelik:** Must · **Issue:** mevcut
**Açıklama:** Kullanıcı metin kutusuna mesaj yazıp gönderebilmeli; sistem, sistem promptu ve önceki mesajlarla birlikte bu mesajı modele iletmeli ve yanıtı sohbet balonunda göstermelidir.
**Kabul kriterleri:**
- KK-4.1: Gönderilen mesaj anında kullanıcı balonu olarak görünür.
- KK-4.2: Model, aynı sohbette daha önce verilen bilgiyi hatırlar (ör. "Benim adım Belis." → "Adım neydi?" sorusuna doğru cevap).
- KK-4.3: Boş veya yalnızca boşluktan oluşan mesaj gönderilmez.
- KK-4.4: Yanıt üretilirken yeni mesaj gönderimi engellenir veya sıraya alınır; iki yanıt birbirine karışmaz.

#### FR-5 – Akışlı (streaming) yanıt
**Öncelik:** Must · **Issue:** mevcut
**Açıklama:** Model yanıtı, tamamlanmasını beklemeden üretildikçe parça parça ekrana yazılmalıdır.
**Kabul kriterleri:**
- KK-5.1: Yanıtın ilk kelimeleri, yanıtın tamamı bitmeden ekranda görünür.
- KK-5.2: Akış bittiğinde ekranda görünen metin ile geçmişe kaydedilen metin birebir aynıdır.
- KK-5.3: Akış sırasında hata oluşursa o ana kadar gelen kısım korunur ve yanıtın yarım kaldığı belirtilir (bkz. FR-17).

#### FR-6 – Yeni sohbet başlatma ve sohbeti temizleme
**Öncelik:** Must · **Issue:** mevcut, #10
**Açıklama:** Kullanıcı yeni, boş bir sohbet başlatabilmeli veya açık sohbetin ekranını temizleyebilmelidir.
**Kabul kriterleri:**
- KK-6.1: "Yeni sohbet" seçildiğinde ekran boşalır ve önceki sohbet kayıtlı olarak sohbet listesinde kalır (FR-9).
- KK-6.2: Yeni sohbetteki ilk soruya verilen yanıt, önceki sohbetin içeriğini bağlam olarak kullanmaz.

### 4.3 Sohbetlerin kalıcı olarak saklanması (SQLite)

#### FR-7 – Sohbetleri otomatik kaydetme
**Öncelik:** Must · **Issue:** #8
**Açıklama:** Her kullanıcı mesajı ve her tamamlanmış asistan yanıtı, ayrı bir işlem gerektirmeden yerel SQLite veritabanına kaydedilmelidir. Önerilen veri modeli Ek 9.1'dedir.
**Kabul kriterleri:**
- KK-7.1: Bir mesaj gönderilip yanıt alındıktan sonra uygulama kapatılıp açıldığında sohbet kaybolmaz.
- KK-7.2: Her mesaj için rol (`user`/`assistant`), içerik, zaman damgası ve (asistan mesajlarında) model adı saklanır.
- KK-7.3: Veritabanı dosyası proje klasöründe yerel bir yolda tutulur (ör. `data/chats.db`) ve `.gitignore` kapsamındadır.
- KK-7.4: Veritabanı dosyası yoksa ilk çalıştırmada tablolarla birlikte otomatik oluşturulur.

#### FR-8 – Sohbete başlık verme
**Öncelik:** Should · **Issue:** #8, #10
**Açıklama:** Her sohbete listede gösterilecek bir başlık atanmalıdır. Varsayılan başlık, ilk kullanıcı mesajının kısaltılmış hâlidir; kullanıcı başlığı değiştirebilir.
**Kabul kriterleri:**
- KK-8.1: Yeni sohbetin başlığı ilk mesajın ilk ~40 karakterinden otomatik oluşturulur.
- KK-8.2: Kullanıcı başlığı değiştirdiğinde yeni başlık kaydedilir ve listede görünür.

#### FR-9 – Sohbet listesi ve geri yükleme
**Öncelik:** Must · **Issue:** #8, #10
**Açıklama:** Kenar çubuğunda kayıtlı sohbetler en yeniden en eskiye doğru listelenmeli; kullanıcı bir sohbete tıkladığında tüm mesajları ekrana yüklenmeli ve sohbete kaldığı yerden devam edebilmelidir.
**Kabul kriterleri:**
- KK-9.1: Liste, son güncelleme zamanına göre en yeni sohbet en üstte olacak şekilde sıralanır.
- KK-9.2: Seçilen sohbetin mesajları doğru sırayla ve eksiksiz yüklenir.
- KK-9.3: Geri yüklenen sohbette yeni bir soru sorulduğunda model eski mesajları bağlam olarak kullanır.
- KK-9.4: Aktif sohbet listede görsel olarak ayırt edilir.

#### FR-10 – Sohbet silme
**Öncelik:** Should · **Issue:** #8, #10
**Açıklama:** Kullanıcı kayıtlı bir sohbeti onay alındıktan sonra kalıcı olarak silebilmelidir.
**Kabul kriterleri:**
- KK-10.1: Silme işleminden önce kullanıcıdan onay istenir.
- KK-10.2: Silinen sohbet ve tüm mesajları veritabanından kaldırılır, listeden kaybolur.
- KK-10.3: Aktif sohbet silinirse ekran yeni, boş bir sohbete geçer.

### 4.4 Arayüz ve ayarlar

#### FR-11 – Model parametreleri ayarları
**Öncelik:** Should · **Issue:** #10
**Açıklama:** Ayarlar bölümünde en az *temperature* (yaratıcılık) ve en fazla yanıt uzunluğu gibi temel model parametreleri, anlaşılır Türkçe açıklamalarla değiştirilebilmelidir. Varsayılan değerler `config` içinde tutulur.
**Kabul kriterleri:**
- KK-11.1: Değiştirilen parametre bir sonraki istekte Ollama'ya gönderilir.
- KK-11.2: Geçersiz değer girilemez (ör. temperature 0–2 aralığıyla sınırlı kaydırıcı).

#### FR-12 – Tema seçimi
**Öncelik:** Could · **Issue:** #10
**Açıklama:** Kullanıcı açık ve koyu tema arasında geçiş yapabilmelidir.
**Kabul kriterleri:**
- KK-12.1: Tema değiştirildiğinde tüm arayüz (sohbet balonları, kenar çubuğu) yeni temaya uyar.
- KK-12.2: Her iki temada metin okunabilir kalır.

### 4.5 Bağlam sınırı ve hata yönetimi

#### FR-13 – Bağlam penceresi sınırının yönetimi
**Öncelik:** Must · **Issue:** #9
**Açıklama:** Sohbet uzadıkça modele gönderilen toplam içerik (sistem promptu + geçmiş + yeni mesaj + varsa RAG bağlamı) modelin bağlam penceresini (`num_ctx`) aşabilir. Sistem gönderilecek içeriğin token sayısını tahmin etmeli ve sınır aşılacaksa **sistem promptunu ve son mesajları koruyarak** en eski mesajları modele gönderilen içerikten çıkarmalıdır. Kırpma yalnızca modele gönderilen içeriği etkiler; kayıtlı geçmiş silinmez.
**Kabul kriterleri:**
- KK-13.1: Sohbet ne kadar uzarsa uzasın uygulama bağlam taşması nedeniyle hata vermez.
- KK-13.2: Kırpma yapıldığında sistem promptu ve en son kullanıcı mesajı her zaman modele gönderilir.
- KK-13.3: Kırpma yapıldığında kullanıcıya göze batmayan bir bilgi notu gösterilir (ör. "Sohbet uzun olduğu için en eski mesajlar modele gönderilmedi.").
- KK-13.4: Ekranda ve veritabanında tüm sohbet geçmişi eksiksiz kalır.
- KK-13.5: Kırpma mantığı birim testlerle doğrulanır (#13).

#### FR-14 – Ollama bağlantı hatası
**Öncelik:** Must · **Issue:** mevcut, #9
**Açıklama:** Ollama çalışmıyorsa veya `localhost:11434` adresine ulaşılamıyorsa uygulama çökmemeli; kullanıcıya sorunun ne olduğunu ve nasıl çözüleceğini anlatan Türkçe bir mesaj göstermelidir.
**Kabul kriterleri:**
- KK-14.1: Ollama kapalıyken uygulama açıldığında Python hata çıktısı (traceback) yerine açıklayıcı bir mesaj görünür.
- KK-14.2: Mesaj çözüm adımı içerir (ör. "Ollama uygulamasını başlatın veya terminalde `ollama serve` çalıştırın.").
- KK-14.3: Ollama sonradan başlatıldığında sayfa yenilenerek veya "Tekrar dene" butonuyla uygulama normal çalışmaya döner.

#### FR-15 – Model bulunamadı / model hatası
**Öncelik:** Must · **Issue:** #9
**Açıklama:** Seçilen model silinmişse, yüklenemiyorsa (ör. yetersiz bellek) veya Ollama hata dönerse kullanıcıya anlaşılır bir mesaj gösterilmeli ve uygulama kullanılabilir kalmalıdır.
**Kabul kriterleri:**
- KK-15.1: Model bulunamazsa mesaj, modelin nasıl indirileceğini gösterir (ör. `ollama pull <model>`).
- KK-15.2: Bellek yetersizliği kaynaklı hatalarda daha küçük bir model denenmesi önerilir.
- KK-15.3: Hatadan sonra kullanıcı başka bir model seçip sohbete devam edebilir.

#### FR-16 – Model yüklü değil durumu
**Öncelik:** Must · **Issue:** mevcut, #9
**Açıklama:** Ollama çalışıyor ancak hiç sohbet modeli yüklü değilse kullanıcı yönlendirilmelidir.
**Kabul kriterleri:**
- KK-16.1: Mesaj, önerilen modeli indirme komutunu içerir (ör. `ollama pull gemma3:4b`).
- KK-16.2: Model yüklenene kadar mesaj gönderme alanı devre dışıdır.

#### FR-17 – Yanıt sırasında kesinti ve zaman aşımı
**Öncelik:** Should · **Issue:** #9
**Açıklama:** Akışlı yanıt sırasında bağlantı koparsa veya yapılandırılabilir bir süre boyunca hiç yanıt gelmezse sistem durumu kullanıcıya bildirmeli ve tekrar denemeye izin vermelidir.
**Kabul kriterleri:**
- KK-17.1: Yarım kalan yanıt "yanıt tamamlanamadı" etiketiyle gösterilir.
- KK-17.2: Kullanıcı aynı mesajı tek tıkla yeniden gönderebilir.
- KK-17.3: Hata durumları uygulama günlüğüne (log) yazılır; log yalnızca yerel dosyada tutulur.

### 4.6 Dışa aktarma ve yanıt bilgileri

#### FR-18 – Sohbeti dışa aktarma
**Öncelik:** Should · **Issue:** #11
**Açıklama:** Kullanıcı açık sohbeti dosya olarak indirebilmelidir. En az **Markdown (.md)** ve **JSON** formatları desteklenmelidir; düz metin (.txt) isteğe bağlıdır.
**Kabul kriterleri:**
- KK-18.1: Markdown çıktısında sohbet başlığı, tarih, kullanılan model(ler) ve tüm mesajlar rol etiketleriyle ("Kullanıcı" / "Asistan") sırasıyla yer alır.
- KK-18.2: JSON çıktısı makinece okunabilir, geçerli JSON'dur ve her mesaj için rol, içerik, zaman damgası ve model alanlarını içerir.
- KK-18.3: Türkçe karakterler (ç, ğ, ı, ö, ş, ü) dışa aktarılan dosyada bozulmaz (UTF-8).
- KK-18.4: Dosya adı sohbet başlığı ve tarihten türetilir, dosya sisteminde geçersiz karakter içermez.
- KK-18.5: Dışa aktarma internet bağlantısı gerektirmez; dosya doğrudan tarayıcıdan indirilir.

#### FR-19 – Yanıt bilgileri
**Öncelik:** Could · **Issue:** #11
**Açıklama:** Her asistan yanıtının altında, isteğe bağlı olarak açılabilen bir bilgi alanında yanıtı üreten model, yanıt süresi ve (Ollama'nın döndürdüğü verilerden) üretilen token sayısı / saniyedeki token hızı gösterilmelidir.
**Kabul kriterleri:**
- KK-19.1: Model adı, toplam yanıt süresi ve token sayısı her yanıt için görüntülenebilir.
- KK-19.2: Bilgi alanı varsayılan olarak kapalıdır ve sohbet akışını kalabalıklaştırmaz.

### 4.7 PDF yükleyip belgeye göre soru-cevap (RAG)

#### FR-20 – PDF yükleme
**Öncelik:** Must · **Issue:** #12 (yükleme alanı Fatih ile ortak)
**Açıklama:** Kullanıcı arayüzden bir veya birden fazla PDF dosyası yükleyebilmelidir.
**Kabul kriterleri:**
- KK-20.1: Yalnızca `.pdf` uzantılı dosyalar kabul edilir; başka türde dosya seçilirse açıklayıcı uyarı gösterilir.
- KK-20.2: Yapılandırılabilir bir boyut sınırı uygulanır (varsayılan: 20 MB); sınırı aşan dosya reddedilir.
- KK-20.3: Şifreli, bozuk veya metin içermeyen (taranmış) PDF'lerde uygulama çökmez; "Bu PDF'den metin çıkarılamadı" türünde bir mesaj gösterilir.
- KK-20.4: Yükleme ve işleme sırasında ilerleme göstergesi görünür.

#### FR-21 – Belgeyi işleme ve indeksleme
**Öncelik:** Must · **Issue:** #12
**Açıklama:** Yüklenen PDF'in metni sayfa bilgisiyle birlikte çıkarılmalı, örtüşmeli parçalara (chunk) bölünmeli, her parça **yerel bir Ollama embedding modeli** (ör. `nomic-embed-text`) ile vektöre dönüştürülmeli ve kalıcı bir yerel ChromaDB koleksiyonunda saklanmalıdır.
**Kabul kriterleri:**
- KK-21.1: Her chunk için kaynak dosya adı ve sayfa numarası meta veri olarak saklanır.
- KK-21.2: Embedding üretimi için hiçbir dış servis çağrılmaz; yalnızca yerel Ollama kullanılır.
- KK-21.3: ChromaDB verisi proje klasöründe yerel bir dizinde (ör. `chroma_db/`) tutulur ve `.gitignore` kapsamındadır.
- KK-21.4: Aynı dosya ikinci kez yüklendiğinde mükerrer kayıt oluşmaz (dosya içeriğinin özetine/hash'ine göre kontrol edilir).
- KK-21.5: Uygulama yeniden başlatıldığında daha önce indekslenen belgeler yeniden işlemeye gerek kalmadan kullanılabilir.

#### FR-22 – Belgeye göre soru-cevap
**Öncelik:** Must · **Issue:** #12
**Açıklama:** Kullanıcı "belge modu"nu açtığında (veya bir belge seçtiğinde) soruları seçili belge(ler)e dayanarak yanıtlanmalıdır. Sistem soruya en benzer *k* parçayı (varsayılan k = 4) ChromaDB'den getirmeli, bunları modele bağlam olarak vermeli ve modelden yalnızca bu bağlama dayanarak cevap vermesini istemelidir.
**Kabul kriterleri:**
- KK-22.1: Belgede açıkça yer alan bir bilgiye dair soru doğru cevaplanır (test için hazırlanan örnek PDF'lerle doğrulanır).
- KK-22.2: Belgede bulunmayan bir bilgi sorulduğunda model uydurmak yerine "Bu bilgi yüklenen belgede bulunamadı" anlamında cevap verir.
- KK-22.3: RAG bağlamı eklenmiş istek de bağlam sınırı kuralına (FR-13) uyar.
- KK-22.4: Belge modu kapalıyken normal sohbet RAG bağlamı olmadan çalışır.

#### FR-23 – Kaynak gösterme
**Öncelik:** Should · **Issue:** #12
**Açıklama:** Belgeye dayalı her cevabın altında, cevapta kullanılan parçaların kaynağı (dosya adı ve sayfa numarası) gösterilmeli; kullanıcı isterse ilgili metin parçasını açıp görebilmelidir.
**Kabul kriterleri:**
- KK-23.1: Her RAG cevabında en az bir kaynak (dosya adı + sayfa) listelenir.
- KK-23.2: Kaynak parçalarının metni açılır/kapanır bir alanda görüntülenebilir.

#### FR-24 – Belge yönetimi
**Öncelik:** Should · **Issue:** #12
**Açıklama:** Kullanıcı indekslenmiş belgeleri listeleyebilmeli ve istemediği belgeyi silebilmelidir.
**Kabul kriterleri:**
- KK-24.1: Yüklenen belgeler adı, sayfa sayısı ve yüklenme tarihiyle listelenir.
- KK-24.2: Silinen belgenin tüm parçaları ChromaDB'den kaldırılır ve sonraki sorularda kullanılmaz.

---

## 5. Fonksiyonel Olmayan Gereksinimler

> **Önemli:** Bu bölümdeki süre ve hız değerleri **henüz ölçülmemiş hedef varsayımlardır.** Ekipte referans yapılandırmada bir makine yoktur (ör. Esma: 32 GB RAM + RTX 5060 Laptop GPU, Windows 11; Belis: MacBook Air M2, 16 GB). Hedefler #13 kapsamında ekip makinelerinde ölçülecek ve sonuçlara göre güncellenecektir.
>
> **Referans donanım:** Aksi belirtilmedikçe performans hedefleri, projenin desteklemeyi amaçladığı en düşük yapılandırma olan **8 GB RAM, ayrık GPU'su olmayan, 4+ çekirdekli bir dizüstü bilgisayar** ve varsayılan model `gemma3:4b` için verilmiştir. Karşılaştırma için: 8 GB VRAM'li bir GPU'da `gemma3:4b` soru başına ortalama 1,2 sn'de ve ~106 token/sn hızla cevap vermiştir (`docs/model-karsilastirma.md`); GPU'suz makinelerde süreler belirgin şekilde uzar. Ölçümler model belleğe yüklendikten sonra (ısınmış durumda) yapılır.

### 5.1 Performans ve yanıt süresi

| Kod | Gereksinim | Ölçüt / Hedef | Öncelik |
|---|---|---|---|
| NFR-1 | Arayüz açılış süresi | `streamlit run app.py` sonrası sayfa ≤ 5 sn içinde etkileşime hazır olmalı | Should |
| NFR-2 | İlk token süresi | Kısa bir soruda (≤ 50 kelime) ilk token ≤ 5 sn içinde ekranda görünmeli | Must |
| NFR-3 | Model ilk yükleme süresi | Modelin belleğe ilk yüklenmesi ≤ 30 sn sürmeli; bu sürede kullanıcıya "Model yükleniyor…" göstergesi sunulmalı | Should |
| NFR-4 | Üretim hızı | Referans donanımda en az ~5 token/sn (okunabilir akış hızı) | Should |
| NFR-5 | Sohbet geri yükleme | 200 mesajlık bir sohbet ≤ 1 sn içinde ekrana yüklenmeli | Should |
| NFR-6 | PDF indeksleme | 20 sayfalık metin tabanlı bir PDF ≤ 60 sn içinde sorgulanabilir hâle gelmeli | Should |
| NFR-7 | RAG arama süresi | İlgili parçaların ChromaDB'den getirilmesi ≤ 1 sn sürmeli (model yanıt süresi hariç) | Should |
| NFR-8 | Arayüz tepkiselliği | Yanıt üretilirken arayüz donmamalı; akış kesintisiz ekrana yansımalı | Must |

### 5.2 Gizlilik ve %100 yerellik

| Kod | Gereksinim | Doğrulama yöntemi | Öncelik |
|---|---|---|---|
| NFR-9 | Kurulum tamamlandıktan sonra uygulama **internet bağlantısı olmadan** tüm özellikleriyle (sohbet, kayıt, dışa aktarma, RAG) çalışmalıdır. | Wi-Fi/ağ kapatılarak tüm UC'ler tekrar çalıştırılır. | Must |
| NFR-10 | Kullanıcı mesajları, yanıtlar, yüklenen PDF'ler ve embedding'ler hiçbir dış sunucuya gönderilmemelidir. Tüm LLM ve embedding çağrıları yalnızca `localhost` üzerindeki Ollama'ya yapılır. | Kod incelemesi: tüm ağ çağrılarının yalnızca `localhost`'a yapıldığı kontrol edilir; ayrıca NFR-9'daki çevrimdışı test. Ağ trafiği izleme (ör. işletim sistemi ağ monitörü) zaman kalırsa yapılacak ek kontroldür. | Must |
| NFR-11 | Üçüncü parti kütüphanelerin telemetrisi kapatılmalıdır: Streamlit için `.streamlit/config.toml` içinde `[browser] gatherUsageStats = false`, ChromaDB için `anonymized_telemetry=False`. | Yapılandırma dosyaları kod incelemesinde kontrol edilir. ✅ İkisi de uygulandı (`.streamlit/config.toml` – PR #23; `src/rag.py` `open_collection()` – PR #24). | Must |
| NFR-12 | Ücretli API anahtarı, hesap veya bulut servisi gerekmemelidir. | Kurulum adımları gözden geçirilir. | Must |
| NFR-13 | Veritabanı, vektör deposu, yüklenen dosyalar ve loglar yalnızca proje klasöründe tutulmalı ve `.gitignore` ile repoya eklenmesi engellenmelidir. | `.gitignore` ve `git status` kontrolü. | Must |
| NFR-14 | Streamlit sunucusu varsayılan olarak yalnızca yerel makineden erişilebilir şekilde (`server.address = "localhost"`) çalışmalıdır. | Aynı ağdaki başka cihazdan erişim denenir; erişilememelidir. *Testte bulundu: ayar eksikti, terminalde "Network URL" görünüyordu; `.streamlit/config.toml`'a eklendi (test planı, bulunan hata #3).* | Should |

### 5.3 Kullanılabilirlik

| Kod | Gereksinim | Ölçüt | Öncelik |
|---|---|---|---|
| NFR-15 | Arayüzdeki tüm metinler, butonlar ve hata mesajları Türkçe olmalıdır. | Arayüzde İngilizce kullanıcı metni kalmaz (model adları ve teknik komutlar hariç). | Must |
| NFR-16 | Yeni bir kullanıcı, kurulumdan sonra herhangi bir yardım almadan ilk sorusunu ≤ 1 dakika içinde sorabilmelidir. | En az 2 ekip dışı kişiyle kullanılabilirlik denemesi. | Should |
| NFR-17 | Temel işlemler (yeni sohbet, eski sohbeti açma, model değiştirme, PDF yükleme, dışa aktarma) ana ekrandan en fazla 2 tıklamayla erişilebilir olmalıdır. | Arayüz incelemesi. | Should |
| NFR-18 | Hata mesajları teknik ayrıntı (traceback) yerine sorunun nedenini ve çözüm adımını içermelidir. | Hata senaryoları testinde kontrol edilir (FR-14…17). | Must |
| NFR-19 | Uzun süren işlemlerde (model yükleme, yanıt üretme, PDF indeksleme) ilerleme veya bekleme göstergesi bulunmalıdır. | Arayüz incelemesi. | Must |
| NFR-20 | Arayüz 1280×720 ve üzeri ekran çözünürlüklerinde yatay kaydırma gerektirmeden kullanılabilmelidir. | Farklı çözünürlüklerde görsel kontrol. | Could |

### 5.4 Güvenilirlik

| Kod | Gereksinim | Ölçüt | Öncelik |
|---|---|---|---|
| NFR-21 | Uygulama, beklenen hata durumlarında (Ollama kapalı, model yok, bozuk PDF, bağlam taşması) çökmemeli ve kullanılabilir kalmalıdır. | FR-14…17 ve FR-20 hata testlerinin tamamı geçer. | Must |
| NFR-22 | Tamamlanmış bir mesaj veya yanıt, uygulama ya da tarayıcı beklenmedik şekilde kapansa bile kaybolmamalıdır. | Yanıt tamamlandıktan hemen sonra süreç sonlandırılır; yeniden açılışta mesaj mevcuttur. | Must |
| NFR-23 | Veritabanı yazma işlemleri transaction içinde yapılmalı; yarım kalmış yazma veritabanını bozmamalıdır. | Kod incelemesi + birim testi. | Must |
| NFR-24 | Tüm SQL sorguları parametreli olmalıdır (SQL injection'a karşı). | Kod incelemesi. | Must |
| NFR-25 | Uygulama en az 50 mesajlık kesintisiz bir sohbet boyunca hatasız çalışmalıdır. | Dayanıklılık testi. | Should |

### 5.5 Bakım kolaylığı ve taşınabilirlik

| Kod | Gereksinim | Ölçüt | Öncelik |
|---|---|---|---|
| NFR-26 | Kod katmanlı olmalıdır: arayüz (`app.py`), LLM erişimi (`llm_client`), veri erişimi (`chat_store`), RAG (`rag`) ve ayarlar (`config`) ayrı modüllerde bulunmalıdır. Arayüz katmanı Ollama veya SQLite'a doğrudan erişmemelidir. | Kod incelemesi (#7). | Must |
| NFR-27 | Varsayılan model, Ollama adresi, dosya yolları, boyut sınırları ve RAG parametreleri tek bir `config` modülünde tutulmalıdır. | Kodda sabit (hard-coded) değer aranır. | Must |
| NFR-28 | `llm_client`, `chat_store` ve `rag` modüllerinin çekirdek fonksiyonları birim testlerle kapsanmalı; testler Ollama çalışmadan da (mock ile) koşabilmelidir. | `pytest` raporu (#13). | Must |
| NFR-29 | Uygulama Windows 10/11, macOS 13+ ve güncel bir Linux dağıtımında Python 3.10+ ile çalışmalıdır. | En az iki farklı işletim sisteminde kurulum denemesi (ekipte Windows 11 ve macOS mevcut). | Should |
| NFR-30 | Tüm Python bağımlılıkları sürüm alt sınırlarıyla `requirements.txt` dosyasında listelenmelidir. | Temiz bir `venv`'de `pip install -r requirements.txt` sorunsuz çalışır. | Must |

### 5.6 Cevap kalitesi

| Kod | Gereksinim | Ölçüt | Öncelik |
|---|---|---|---|
| NFR-31 | Varsayılan model, Türkçe cevaplarda akıcı ve doğru olmalıdır. | `benchmarks/run_benchmark.py` test sorularında ortalama kalite puanı ≥ 4/5 (#5'te `gemma3:4b`: 4,1). | Must |
| NFR-32 | Model, tanımadığı kişi, eser veya olaylar hakkında bilgi uydurmamalıdır. | `prompts.py` promptlarıyla uydurma testi (#5, soru 9) tekrarlandığında varsayılan model uydurmaz (#6'da 9 denemenin 0'ında). | Must |
| NFR-33 | Cevaplara İngilizce veya başka dilde kelime karışmamalıdır (teknik terimler ve kod hariç). | Test sorularının cevaplarında manuel kontrol. | Should |

---

## 6. Sistem Kısıtları ve Varsayımlar

### 6.1 Donanım gereksinimleri

| Bileşen | En düşük | Önerilen |
|---|---|---|
| RAM | 8 GB (varsayılan `gemma3:4b`, çalışırken ~2,9 GB bellek kullanır) | 16 GB ve üzeri (≈7–8B modeller, ör. `qwen3:8b`) |
| İşlemci | 64-bit, 4 çekirdek | 8 çekirdek veya Apple Silicon (M1+) |
| GPU | Gerekmez (CPU ile çalışır, daha yavaş) | NVIDIA (CUDA) / AMD GPU veya Apple Silicon – üretim hızını belirgin şekilde artırır |
| Disk | ~10 GB boş alan (Ollama + 1 sohbet modeli + embedding modeli + Python ortamı) | 20 GB+ (birden fazla modeli karşılaştırmak için, #5) |
| Ekran | 1280×720 | 1920×1080 |

> Not: Model, çalışırken RAM/VRAM'de yaklaşık dosya boyutu kadar ve buna ek olarak bağlam penceresi için yer kaplar. 8 GB RAM'li bir makinede aynı anda tarayıcı ve başka uygulamalar da açık olacağından 7B+ modeller önerilmez.

### 6.2 Yazılım kısıtları

- **K-1:** Programlama dili Python 3.10 veya üzeri olmalıdır (iskelet `list[str]` gibi yeni tip gösterimleri kullanmaktadır).
- **K-2:** LLM çalıştırma ortamı olarak yalnızca **Ollama** kullanılır; model dosyaları (`.gguf` vb.) repoya eklenmez.
- **K-3:** Arayüz **Streamlit** ile geliştirilir. Streamlit'in her etkileşimde betiği yeniden çalıştırma modeli nedeniyle durum (`st.session_state`) yönetimine dikkat edilmelidir.
- **K-4:** Sohbet geçmişi **SQLite**, vektör deposu **ChromaDB** ile tutulur; harici bir veritabanı sunucusu kullanılmaz.
- **K-5:** Yalnızca açık kaynak lisanslı modeller ve kütüphaneler kullanılır; proje MIT lisanslıdır.
- **K-6:** Model kalitesi ve Türkçe yetkinliği seçilen açık kaynak modelle sınırlıdır; ticari modellerle aynı cevap kalitesi beklenmez.
- **K-7:** Bağlam penceresi seçilen modele ve `num_ctx` ayarına bağlıdır; çok uzun sohbetlerde en eski mesajlar modele gönderilmez (FR-13).

### 6.3 Çevrimdışı çalışma kısıtı

| Aşama | İnternet gerekir mi? | Açıklama |
|---|---|---|
| İlk kurulum | **Evet** | Ollama kurulumu, model indirme (`ollama pull`), `pip install`, repo klonlama |
| Model ekleme / güncelleme | **Evet** | Yeni model indirmek için |
| Günlük kullanım | **Hayır** | Sohbet, kayıt, geri yükleme, dışa aktarma ve RAG tamamen çevrimdışı çalışır (NFR-9) |

### 6.4 Süreç kısıtları

- **K-8:** Proje 4 kişilik ekiple ve 14 issue ile, aşağıdaki takvime göre tamamlanır:

  | Tarih | Kilometre taşı |
  |---|---|
  | 1 Ara | Herkesin geliştirme ortamı hazır (#1) |
  | 2 Ara | Gereksinim analizi (#3) ve mimari (#4) dokümanları |
  | 3 Ara | Temel altyapı hazır: model seçimi (#5), promptlar (#6), katmanlı kod (#7) |
  | 9 Ara | **Kod dondurma** – bu tarihten sonra yeni özellik eklenmez |
  | 11 Ara | Ekip hedefi: testler (#13), final raporu, sunum ve demo (#14) bitmiş |
  | 12–17 Ara | Tampon: gecikmeler ve son düzeltmeler |
  | 18 Ara | Resmî teslim |

- **K-9:** `main` dalına doğrudan push yapılmaz; her iş `feature/<issue-no>-kisa-aciklama` dalında geliştirilir ve en az bir ekip arkadaşının onayladığı PR ile birleştirilir.
- **K-10:** Bağımlılıklar: #8 (SQLite) ve #13 (testler), #7'deki katmanlı kod yapısını bekler; #10'daki sohbet listesi #8 ile birlikte yapılır; #12'deki PDF yükleme alanı Belis ve Fatih'in ortak işidir.

### 6.5 Varsayımlar

- **V-1:** Uygulamayı tek bir kullanıcı, kendi bilgisayarında kullanır; eşzamanlı çoklu kullanıcı desteği gerekmez.
- **V-2:** Ollama, uygulama kullanılırken arka planda çalışır ve varsayılan adres olan `http://localhost:11434` üzerinden erişilebilirdir.
- **V-3:** Kullanıcı en az bir sohbet modelini ve RAG için bir embedding modelini önceden indirmiştir.
- **V-4:** Yüklenen PDF'ler metin katmanı olan (seçilebilir metin içeren) belgelerdir.
- **V-5:** Kullanıcının bilgisayarında güncel bir web tarayıcısı (Chrome, Firefox, Edge, Safari) bulunur.
- **V-6:** Kullanıcı sohbetlerin ve yüklenen belgelerin kendi diskinde şifrelenmeden saklanmasını kabul eder (disk şifrelemesi işletim sisteminin sorumluluğundadır).
- **V-7:** Varsayılan sohbet modeli `gemma3:4b`'dir (#5). Güçlü bilgisayarlarda `qwen3:8b` alternatif olarak kullanılabilir; `llama3.2:3b` Türkçesi yetersiz olduğu için önerilmez.

---

## 7. Kullanım Senaryoları (Use Cases)

### 7.1 Kullanım senaryosu diyagramı

```mermaid
flowchart LR
    K([👤 Kullanıcı])
    O[(Ollama)]
    subgraph Sistem[Yerel LLM Chatbot]
        UC1((UC-1<br/>Sohbet et))
        UC2((UC-2<br/>Model ve ayarları değiştir))
        UC3((UC-3<br/>Eski sohbeti geri yükle))
        UC4((UC-4<br/>Sohbeti dışa aktar))
        UC5((UC-5<br/>PDF yükle))
        UC6((UC-6<br/>Belgeye soru sor))
        UC7((UC-7<br/>Sohbet sil))
    end
    K --- UC1
    K --- UC2
    K --- UC3
    K --- UC4
    K --- UC5
    K --- UC6
    K --- UC7
    UC1 --- O
    UC5 --- O
    UC6 --- O
    UC6 -. include .-> UC5
```

### 7.2 Senaryo listesi

| Kod | Ad | Birincil aktör | İlgili FR |
|---|---|---|---|
| UC-1 | Sohbet etme | Kullanıcı | FR-4, FR-5, FR-7, FR-13 |
| UC-2 | Model ve ayarları değiştirme | Kullanıcı | FR-1, FR-2, FR-3, FR-11, FR-12 |
| UC-3 | Önceki sohbeti geri yükleme | Kullanıcı | FR-8, FR-9 |
| UC-4 | Sohbeti dışa aktarma | Kullanıcı | FR-18 |
| UC-5 | PDF yükleme ve indeksleme | Kullanıcı | FR-20, FR-21, FR-24 |
| UC-6 | Belgeye göre soru sorma | Kullanıcı | FR-22, FR-23 |
| UC-7 | Sohbet silme | Kullanıcı | FR-10 |
| UC-8 | Ollama erişilemezken uygulamayı kullanma | Kullanıcı | FR-14, FR-15, FR-16, FR-17 |

---

### UC-1 – Sohbet etme

| Alan | İçerik |
|---|---|
| **Aktörler** | Kullanıcı (birincil), Ollama (ikincil) |
| **Ön koşullar** | Ollama çalışıyor; en az bir sohbet modeli yüklü; uygulama tarayıcıda açık. |
| **Tetikleyici** | Kullanıcı mesaj kutusuna bir soru yazar ve Enter'a basar. |
| **Son koşul (başarılı)** | Soru ve yanıt ekranda görünür ve SQLite'a kaydedilmiştir. |

**Ana akış:**
1. Kullanıcı mesajını yazar ve gönderir.
2. Sistem mesajı kullanıcı balonu olarak gösterir ve veritabanına kaydeder.
3. Sistem; sistem promptu, sohbet geçmişi ve yeni mesajdan oluşan isteği hazırlar, bağlam sınırını kontrol eder.
4. Sistem isteği seçili modelle Ollama'ya akışlı olarak gönderir.
5. Ollama yanıtı parça parça döndürür; sistem her parçayı anında ekrana yazar.
6. Akış bittiğinde sistem yanıtı, model adı ve yanıt bilgileriyle birlikte veritabanına kaydeder.
7. Kullanıcı yeni bir mesaj yazarak sohbete devam eder (adım 1'e dönülür).

**Alternatif akışlar:**
- **3a. Bağlam sınırı aşılıyor:** Sistem en eski mesajları modele gönderilen içerikten çıkarır, kullanıcıya bilgi notu gösterir, akış adım 4'ten devam eder (FR-13).
- **1a. Boş mesaj:** Sistem mesajı göndermez, hiçbir işlem yapmaz.
- **5a. Akış yarıda kesilir:** Sistem gelen kısmı "yanıt tamamlanamadı" etiketiyle gösterir ve "Tekrar dene" seçeneği sunar (FR-17).
- **4a. Ollama erişilemiyor:** UC-8'e gidilir.

---

### UC-2 – Model ve ayarları değiştirme

| Alan | İçerik |
|---|---|
| **Aktörler** | Kullanıcı |
| **Ön koşullar** | Ollama çalışıyor; en az bir model yüklü. |
| **Tetikleyici** | Kullanıcı kenar çubuğunda model listesini veya ayarlar bölümünü açar. |
| **Son koşul (başarılı)** | Sonraki yanıtlar yeni model/ayarlarla üretilir. |

**Ana akış:**
1. Sistem yüklü sohbet modellerini listeler; aktif model seçili görünür.
2. Kullanıcı listeden farklı bir model seçer.
3. Kullanıcı isterse personayı, sistem promptunu, temperature değerini veya temayı değiştirir.
4. Sistem yeni ayarları oturum boyunca uygular.
5. Kullanıcı mesaj gönderdiğinde yanıt yeni modelle üretilir; mevcut sohbet geçmişi korunur.

**Alternatif akışlar:**
- **5a. Seçilen model belleğe sığmıyor / yüklenemiyor:** Sistem açıklayıcı hata gösterir ve daha küçük bir model seçilmesini önerir (FR-15).
- **3a. Kullanıcı farklı bir persona seçer:** Sistem promptu seçilen personanın promptuyla yenilenir (FR-3).

---

### UC-3 – Önceki sohbeti geri yükleme

| Alan | İçerik |
|---|---|
| **Aktörler** | Kullanıcı |
| **Ön koşullar** | Veritabanında en az bir kayıtlı sohbet var. |
| **Tetikleyici** | Kullanıcı kenar çubuğundaki sohbet listesinden bir sohbete tıklar. |
| **Son koşul (başarılı)** | Seçilen sohbetin tüm mesajları ekranda; kullanıcı kaldığı yerden devam edebilir. |

**Ana akış:**
1. Sistem kayıtlı sohbetleri en yeniden en eskiye başlıklarıyla listeler.
2. Kullanıcı bir sohbet seçer.
3. Sistem sohbetin mesajlarını veritabanından sırayla okur ve ekrana yükler.
4. Kullanıcı yeni bir mesaj gönderir; sistem eski mesajları bağlam olarak kullanarak yanıt üretir (UC-1).

**Alternatif akışlar:**
- **1a. Kayıtlı sohbet yok:** Liste alanında "Henüz kayıtlı sohbet yok" mesajı gösterilir.
- **3a. Veritabanı okunamıyor:** Sistem hata mesajı gösterir, yeni ve boş bir sohbetle devam etmeye izin verir.
- **2a. Kullanıcı başlığı düzenler:** Sistem yeni başlığı kaydeder (FR-8).

---

### UC-4 – Sohbeti dışa aktarma

| Alan | İçerik |
|---|---|
| **Aktörler** | Kullanıcı |
| **Ön koşullar** | Açık sohbette en az bir mesaj var. |
| **Tetikleyici** | Kullanıcı "Dışa aktar" seçeneğine tıklar. |
| **Son koşul (başarılı)** | Sohbet seçilen formatta kullanıcının bilgisayarına indirilmiştir. |

**Ana akış:**
1. Kullanıcı dışa aktarma seçeneğini açar.
2. Sistem desteklenen formatları (Markdown, JSON) sunar.
3. Kullanıcı bir format seçer.
4. Sistem sohbet başlığı, tarih, model bilgisi ve mesajlardan dosyayı UTF-8 olarak oluşturur.
5. Tarayıcı dosyayı indirir.

**Alternatif akışlar:**
- **1a. Sohbet boş:** Dışa aktarma butonu devre dışıdır veya "Dışa aktarılacak mesaj yok" uyarısı gösterilir.

---

### UC-5 – PDF yükleme ve indeksleme

| Alan | İçerik |
|---|---|
| **Aktörler** | Kullanıcı (birincil), Ollama (embedding için) |
| **Ön koşullar** | Ollama çalışıyor; embedding modeli yüklü. |
| **Tetikleyici** | Kullanıcı PDF yükleme alanından bir dosya seçer. |
| **Son koşul (başarılı)** | Belge ChromaDB'de indekslenmiş ve belge listesinde görünür. |

**Ana akış:**
1. Kullanıcı bir veya daha fazla PDF seçer.
2. Sistem dosya türünü ve boyutunu doğrular.
3. Sistem metni sayfa sayfa çıkarır.
4. Sistem metni örtüşmeli parçalara böler.
5. Sistem her parçanın embedding'ini yerel Ollama embedding modeliyle üretir.
6. Sistem parçaları, embedding'leri ve meta verileri (dosya adı, sayfa) ChromaDB'ye kaydeder; bu sırada ilerleme göstergesi görünür.
7. Sistem "Belge hazır" mesajı verir ve belgeyi listeye ekler.

**Alternatif akışlar:**
- **2a. Dosya PDF değil veya boyut sınırını aşıyor:** Sistem dosyayı reddeder ve nedenini belirtir.
- **3a. Metin çıkarılamıyor (taranmış/şifreli/bozuk PDF):** Sistem "Bu PDF'den metin çıkarılamadı" mesajı gösterir, indeksleme yapılmaz.
- **2b. Aynı dosya daha önce yüklenmiş:** Sistem tekrar indekslemez ve belgenin zaten hazır olduğunu bildirir.
- **5a. Embedding modeli yüklü değil:** Sistem `ollama pull nomic-embed-text` komutunu öneren bir mesaj gösterir.

---

### UC-6 – Belgeye göre soru sorma

| Alan | İçerik |
|---|---|
| **Aktörler** | Kullanıcı (birincil), Ollama (ikincil) |
| **Ön koşullar** | En az bir belge indekslenmiş (UC-5); belge modu açık. |
| **Tetikleyici** | Kullanıcı belge moduna geçip bir soru sorar. |
| **Son koşul (başarılı)** | Belgeye dayalı yanıt ve kaynakları ekranda; soru-cevap sohbet geçmişine kaydedilmiş. |

**Ana akış:**
1. Kullanıcı belge modunu açar ve sorgulanacak belge(ler)i seçer.
2. Kullanıcı sorusunu yazar.
3. Sistem sorunun embedding'ini üretir ve ChromaDB'den en benzer *k* parçayı getirir.
4. Sistem parçaları ve "yalnızca verilen bağlama dayanarak cevap ver" talimatını içeren istemi hazırlar; bağlam sınırını kontrol eder.
5. Sistem isteği Ollama'ya gönderir ve yanıtı akışlı olarak gösterir.
6. Sistem yanıtın altında kaynakları (dosya adı + sayfa) listeler.

**Alternatif akışlar:**
- **3a. İlgili parça bulunamadı / benzerlik düşük:** Model "Bu bilgi yüklenen belgede bulunamadı" anlamında yanıt verir.
- **4a. Parçalar + geçmiş bağlam sınırını aşıyor:** Sistem önce sohbet geçmişini kırpar, gerekirse getirilen parça sayısını azaltır (FR-13).
- **1a. Hiç belge yüklenmemiş:** Belge modu devre dışıdır ve kullanıcı PDF yüklemeye yönlendirilir.

---

### UC-7 – Sohbet silme

| Alan | İçerik |
|---|---|
| **Aktörler** | Kullanıcı |
| **Ön koşullar** | Silinecek sohbet listede mevcut. |
| **Tetikleyici** | Kullanıcı bir sohbetin yanındaki silme seçeneğine tıklar. |
| **Son koşul (başarılı)** | Sohbet ve mesajları veritabanından kaldırılmış. |

**Ana akış:**
1. Kullanıcı silme seçeneğine tıklar.
2. Sistem onay ister.
3. Kullanıcı onaylar.
4. Sistem sohbeti ve mesajlarını siler, listeyi günceller.

**Alternatif akışlar:**
- **3a. Kullanıcı vazgeçer:** Hiçbir değişiklik yapılmaz.
- **4a. Silinen sohbet aktif sohbetse:** Sistem yeni ve boş bir sohbete geçer.

---

### UC-8 – Ollama erişilemezken uygulamayı kullanma (hata senaryosu)

| Alan | İçerik |
|---|---|
| **Aktörler** | Kullanıcı (birincil), Ollama (ikincil – yanıt vermiyor) |
| **Ön koşullar** | Ollama kapalı, çökmüş veya hiç model yüklü değil. |
| **Tetikleyici** | Kullanıcı uygulamayı açar veya mesaj gönderir. |
| **Son koşul (başarılı)** | Kullanıcı sorunun nedenini ve çözümünü öğrenir; sorun giderilince uygulama normal çalışır. |

**Ana akış:**
1. Sistem Ollama'ya bağlanmaya çalışır ve başarısız olur.
2. Sistem traceback yerine Türkçe, çözüm odaklı bir hata mesajı gösterir ("Ollama'ya bağlanılamadı. Ollama uygulamasını başlatın veya terminalde `ollama serve` çalıştırın.").
3. Kullanıcı Ollama'yı başlatır.
4. Kullanıcı "Tekrar dene"ye tıklar veya sayfayı yeniler.
5. Sistem bağlantıyı kurar, modelleri listeler ve normal kullanıma döner.

**Alternatif akışlar:**
- **1a. Ollama çalışıyor ama hiç model yok:** Sistem `ollama pull gemma3:4b` komutunu öneren mesaj gösterir; mesaj alanı devre dışı kalır (FR-16).
- **1b. Ollama mesaj gönderildikten sonra kapanıyor:** Yarım yanıt korunur, hata mesajı ve "Tekrar dene" gösterilir (FR-17).

---

## 8. İzlenebilirlik Matrisi

| Gereksinim | Öncelik | Issue | Use case | Test (#13) | Uygulama durumu (9 Ara) |
|---|---|---|---|---|---|
| FR-1 Modelleri listeleme | Must | mevcut, #7 | UC-2 | Birim (mock) + manuel | ✅ |
| FR-2 Model seçimi | Must | mevcut, #5 | UC-2 | Manuel | ✅ |
| FR-3 Sistem promptu | Should | mevcut, #6 | UC-2 | Manuel | ⚠️ Kısmi: KK-3.4, KK-3.5 yok |
| FR-4 Mesaj ve bağlam | Must | mevcut | UC-1 | Manuel + entegrasyon | ✅ |
| FR-5 Streaming | Must | mevcut | UC-1 | Manuel | ✅ |
| FR-6 Yeni sohbet | Must | mevcut, #10 | UC-1 | Manuel | ✅ |
| FR-7 SQLite kayıt | Must | #8 | UC-1 | Birim (`chat_store`) | ✅ |
| FR-8 Sohbet başlığı | Should | #8, #10 | UC-3 | Birim | ⚠️ Kısmi: otomatik başlık var, yeniden adlandırma (KK-8.2) yok |
| FR-9 Sohbet listesi / geri yükleme | Must | #8, #10 | UC-3 | Birim + manuel | ✅ |
| FR-10 Sohbet silme | Should | #8, #10 | UC-7 | Birim | ⚠️ Kısmi: silmeden önce onay (KK-10.1) sorulmuyor |
| FR-11 Model parametreleri | Should | #10 | UC-2 | Manuel | ⚠️ Kısmi: temperature var, yanıt uzunluğu ayarı yok |
| FR-12 Tema | Could | #10 | UC-2 | Manuel | ⏳ PR #29'da (koyu tema) |
| FR-13 Bağlam sınırı | Must | #9 | UC-1, UC-6 | Birim | ✅ |
| FR-14 Bağlantı hatası | Must | mevcut, #9 | UC-8 | Birim (mock) + manuel | ✅ |
| FR-15 Model hatası | Must | #9 | UC-2, UC-8 | Birim (mock) | ✅ |
| FR-16 Model yok | Must | mevcut, #9 | UC-8 | Manuel | ✅ |
| FR-17 Kesinti / zaman aşımı | Should | #9 | UC-1, UC-8 | Birim (mock) | ✅ Yarım cevap korunuyor; tek tıkla tekrar dene (KK-17.2) yok |
| FR-18 Dışa aktarma | Should | #11 | UC-4 | Birim | ✅ .md, .txt, .json |
| FR-19 Yanıt bilgileri | Could | #11 | UC-1 | Manuel | ✅ |
| FR-20 PDF yükleme | Must | #12 | UC-5 | Birim + manuel | ✅ |
| FR-21 İndeksleme | Must | #12 | UC-5 | Birim | ✅ |
| FR-22 Belgeye göre cevap | Must | #12 | UC-6 | Entegrasyon (örnek PDF) | ✅ |
| FR-23 Kaynak gösterme | Should | #12 | UC-6 | Manuel | ✅ |
| FR-24 Belge yönetimi | Should | #12 | UC-5 | Birim | ✅ |

Durum, 9 Aralık kod dondurması anındaki `main` dalına göredir. ✅ tamamı, ⚠️ bir kısmı uygulandı, ⏳ açık PR'da. Bütün **Must** gereksinimler uygulandı; eksik kalanlar **Should/Could** önceliklidir ve final raporunda (#14) belirtilecektir.

---

## 9. Ekler

### 9.1 Önerilen veri modeli (SQLite)

Kesin şema #7 ve #8 kapsamında belirlenecektir; aşağıdaki yapı gereksinimleri karşılayan bir öneridir.

```sql
CREATE TABLE conversations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT    NOT NULL,
    created_at  TEXT    NOT NULL,   -- ISO 8601
    updated_at  TEXT    NOT NULL
);

CREATE TABLE messages (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id  INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role             TEXT    NOT NULL CHECK (role IN ('user', 'assistant')),
    content          TEXT    NOT NULL,
    model            TEXT,              -- yalnızca asistan mesajlarında
    created_at       TEXT    NOT NULL,
    duration_ms      INTEGER,           -- FR-19 yanıt bilgileri
    token_count      INTEGER
);

CREATE INDEX idx_messages_conversation ON messages(conversation_id, id);
```

### 9.2 Önerilen RAG parametreleri (başlangıç değerleri)

| Parametre | Başlangıç değeri | Not |
|---|---|---|
| Embedding modeli | `nomic-embed-text` (Ollama) | Yerel, hafif; #12'de Türkçe başarımı denenecek |
| Chunk boyutu | ~800 karakter | Deneyle ayarlanacak |
| Chunk örtüşmesi | ~150 karakter | Cümlelerin bölünmesini telafi eder |
| Getirilen parça sayısı (*k*) | 4 | Bağlam sınırına göre azaltılabilir |
| PDF boyut sınırı | 20 MB | `config` içinden değiştirilebilir |

### 9.3 Açık sorular

| # | Soru | Sorumlu | Bağlı issue |
|---|---|---|---|
| ~~S-1~~ | ~~Varsayılan sohbet modeli hangisi olacak?~~ → **Çözüldü:** `gemma3:4b` (#5, PR #16) | Esma | #5 |
| S-2 | Bağlam sınırı için token sayısı nasıl tahmin edilecek (karakter tabanlı yaklaşık hesap mı, Ollama'nın döndürdüğü `prompt_eval_count` mı)? | Sıla | #9 |
| S-3 | Belge modu arayüzde ayrı bir sekme mi, sohbet içinde bir anahtar (toggle) mı olacak? | Fatih, Belis | #10, #12 |
| S-4 | RAG soru-cevapları normal sohbet geçmişiyle aynı tabloda mı tutulacak? | Sıla, Belis | #8, #12 |
