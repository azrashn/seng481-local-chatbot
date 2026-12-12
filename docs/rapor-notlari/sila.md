# Final raporu notları: Sıla Yıldırım (Issue #14)

Rapordaki dört bölüm için taslak: **katmanlı mimari (#7)**, **sohbetlerin SQLite'a kaydı (#8)**,
**bağlam penceresi yönetimi (#9)** ve **hata yönetimi (#9)**. Ayrıntılar ilgili dokümanlarda;
buradaki metin rapora kısaltılarak alınabilir.

---

## 1. Katmanlı mimari (#7)

**Ne yapıldı** (PR #21)
- Tek dosyalık `app.py` katmanlara ayrıldı: `src/llm_client.py` (Ollama çağrıları),
  `src/chat_store.py` (sohbet kaydı), `src/config.py` (ayarlar), arayüz `app.py`'de kaldı.
- Sonradan eklenen modüller aynı yapıya oturdu: `src/context.py`, `src/errors.py`, `src/rag.py`.
- Ollama'ya yalnızca `role` ve `content` gider; yanıt bilgileri (model, süre) arayüze aittir.

**Mimari kararlar**
- `llm_client`, `chat_store`, `context` ve `errors` Streamlit'e bağımlı değildir → Ollama ve arayüz
  olmadan birim testle denenebilir (NFR-26, NFR-28). `app.py` Ollama'ya ve SQLite'a doğrudan erişmiyor.
- Varsayılan model, sıcaklık, veritabanı yolu, bağlam bütçesi gibi sabitler `src/config.py`'de (NFR-27).
- `ChatStore` arayüzü (`add_message`, `messages`, `clear`) baştan sabit tutuldu: #7'de bellekte,
  #8'de SQLite'ta çalıştı; arayüz kodu değişmedi.

**Zorluk:** #7'nin PR'ı açıkken Fatih'in #19 (arayüz) ve #20 (dışa aktarma) PR'ları `app.py`'ye girdi
ve çakışma çıktı. Esma'nın incelemesindeki listeye göre `main` birleştirilip temperature, yanıt bilgileri
ve dışa aktarma yeni katmanlara taşındı. Öğrenilen: ortak dosyaya dokunan PR'ların birleşme sırası
önceden konuşulmalı.

---

## 2. Sohbetlerin SQLite'a kaydı (#8)

**Ne yapıldı** (PR #26)
- `data/chats.db` (yerel SQLite, `.gitignore`'da): `conversations` ve `messages` tabloları,
  `ON DELETE CASCADE`. Mesajlarda rol, içerik, zaman damgası ve asistan mesajlarında model adı ile
  yanıt süresi saklanır (KK-7.2).
- Yeni sohbet, sohbet listesi (en son kullanılan üstte), eski sohbeti açma, sohbet silme.
  Sohbet ilk mesajla oluşur; başlık ilk kullanıcı mesajının ilk ~40 karakterinden gelir (KK-8.1).
- Sayfa yenilenince ya da uygulama yeniden başlatılınca son sohbet geri yüklenir (KK-7.1).

**Mimari kararlar**
- Bütün sorgular parametreli (`?`), yazmalar `with self._db:` ile transaction içinde (NFR-23, NFR-24).
- `ChatStore()` varsayılan olarak bellekte (`:memory:`) çalışır → testler diske dokunmaz.
- Sohbet kaydı ilk mesajla oluşturulur: boş "Yeni sohbet" kayıtları listeyi doldurmaz.
- Veritabanı klasörü ilk çalıştırmada kendiliğinden oluşur (KK-7.4).

**Zorluklar ve çözümler**
| Sorun | Nasıl bulundu | Çözüm |
|---|---|---|
| İlk mesajdan sonra yeni sohbet listede hemen görünmüyordu | Esma'nın PR #26 incelemesi | Yeni sohbette ilk cevap bitince `st.rerun()` ile liste yenileniyor |
| Sohbet sıralama testi ara sıra düşüyordu | Birleştirme sonrası test çalıştırma | İki güncelleme aynı milisaniyeye düşünce `updated_at` eşitti; sıralama son mesajın sırasına (`MAX(messages.id)`) göre yapıldı |

**Sonuçlar**
- 14 birim test (`tests/test_chat_store_sqlite.py`): kalıcılık, başlık, açma, silme, sıralama,
  `ON DELETE CASCADE`.
- Elle (9 Aralık, test planı): TS-14 (kapat-aç, mesajlar eksiksiz), TS-15 (geri yüklenen sohbette model
  eski mesajları hatırlıyor), TS-16 (silme) ✅.
- NFR-5 (200 mesajlık sohbet ≤ 1 sn): 200 mesajlık sohbet **0,3 ms** ortalamada geri yüklendi
  (5 denemede 0,2–0,5 ms; geliştirme ortamı, Linux, dosya tabanlı SQLite). Hedefin çok altında;
  Windows'ta ölçülmedi, ölçüm ek betikle değil, `ChatStore` ile doğrudan yapıldı.

**Eksikler (Should/Could, raporda belirtilecek)**
- Sohbet başlığını değiştirme (KK-8.2) yok.
- Silmeden önce onay (KK-10.1) yok; sohbet 🗑️ ile hemen siliniyor.

---

## 3. Bağlam penceresi yönetimi (#9, FR-13)

**Ne yapıldı** (PR #22, #28)
- `src/context.py` içinde `trim_history`: sohbet uzayınca modele gönderilen içerik bağlam bütçesine
  (`CONTEXT_TOKENS` = 4096, cevaba ayrılan `REPLY_RESERVE_TOKENS` = 512) sığacak şekilde en eski
  mesajlardan başlayarak kırpılır.
- Kırpma olunca cevabın üstünde "Sohbet uzun olduğu için en eski mesajlar modele gönderilmedi." notu çıkar (KK-13.3).
- Belgeyle soru-cevapta (RAG) bulunan parçalar da bütçeye dahildir (KK-22.3).

**Mimari kararlar**
- Yalnızca **modele giden liste** kısalır; ekrandaki ve veritabanındaki geçmiş eksiksiz kalır (KK-13.4).
- Sistem promptu bütçeden düşülür, hiç kırpılmaz; son kullanıcı mesajı tek başına bütçeyi aşsa da her zaman
  gönderilir (KK-13.2). Kırpma sonrası listenin başında yetim asistan cevabı bırakılmaz; sohbet kullanıcı mesajıyla başlar.
- Token sayısı model bilmeden **karakterden tahmin edilir** (Türkçe için 3 karakter ≈ 1 token; İngilizce
  ~4, yani tahmin güvenli tarafta kalır). Ollama'nın gerçek token sayımı kullanılmadı: ek bağımlılık ve
  istek gerektirir.
- Sınırlar `src/config.py`'de; daha büyük bağlamlı bir modelle çalışırken değiştirilebilir.

**Sonuçlar**
- 12 birim test (`tests/test_context.py`): son mesajı koruma, sırayı bozmama, girişi değiştirmeme,
  yetim asistan cevabını atma, ek bütçe.
- Örnek (birim denemesi): 41 mesajlık sohbette modele 13 mesaj gider, ilk mesaj kullanıcıya aittir, son
  kullanıcı mesajı korunur.
- Elle test (TS-19, ~40 mesajlık sohbet) **yapılmadı**; mantık birim testlerle doğrulandı. Esma'nın PR #28
  incelemesinde 8 uzun soruluk sohbette modele 17 yerine 12 mesaj gittiği, notun çıktığı ve kayıtlı geçmişin
  16 mesaj kaldığı görüldü.

**Sınırlar:** Bütçe sabit (4096); seçilen modelin gerçek `num_ctx` değeri okunmuyor. Tahmin kaba olduğu için
bütçe sınırına çok yakın isteklerde küçük sapmalar olabilir.

---

## 4. Hata yönetimi (#9, FR-14…FR-17)

**Ne yapıldı** (PR #22, #28, #32)
- `src/errors.py` içinde `user_message(hata, model)`: Ollama hatalarını **sorunun nedenini ve çözüm adımını**
  söyleyen Türkçe mesajlara çevirir; kullanıcıya traceback gösterilmez (NFR-18).
  - Ollama kapalı → "Ollama uygulamasını başlatın veya terminalde `ollama serve` çalıştırın" (FR-14).
  - Model yok → `ollama pull <model>` (FR-15, FR-16).
  - Bellek yetersiz → daha küçük model önerisi (FR-15).
  - Zaman aşımı, bağlantı kopması ve beklenmeyen hata için ayrı mesajlar (FR-17).
- Açılışta `list_models_or_error`: Ollama kapalı ile "hiç model yok" durumu ayrı mesajlarla anlatılır.
- Cevap sırasında hata olursa uygulama çökmez; o ana kadar gelen kısım "⚠️ Cevap yarıda kesildi." etiketiyle
  kaydedilir (KK-17.1).

**Mimari kararlar**
- Hata türleri `ollama` ve `httpx` içe aktarılmadan, **sınıf adına ve mesaja bakılarak** tanınır → Ollama
  çalışmadan test edilebilir.
- Hata olunca `st.rerun()` yapılmaz; aksi hâlde hata mesajı ekrandan silinirdi.

**Zorluklar ve çözümler**
| Sorun | Nasıl bulundu | Çözüm |
|---|---|---|
| Yarım kalan cevap süre bilgisi olmadan kaydediliyordu; sonraki mesajda ve sayfa yenilenince `KeyError: 'duration'`, uygulama o sohbet yüklüyken açılmıyordu. Dışa aktarma da bozuluyordu | Esma'nın PR #28 incelemesi (sahte Ollama ile) | Yarım cevap da süreyle kaydediliyor; `export.py` süre yoksa onu atlıyor (md/txt/json); 5 yeni test |
| Cevap sırasında Ollama kapanınca mesaj "Beklenmeyen bir hata… peer closed connection" idi, Ollama'nın kapandığı anlaşılmıyordu (test planı bulgu #11) | Elle test TS-18 | `errors.py` bu bağlantı kopmalarını "Ollama kapalı" mesajına çeviriyor (PR #32) |
| Ollama'yı gerçekten kapatmak güçlüydü (arka plan servisi yeniden açılıyor) | Elle deneme | Streamlit `OLLAMA_HOST` ile kapalı bir adrese yönlendirilerek açılış hatası güvenle denendi |

**Sonuçlar**
- 13 birim test (`tests/test_errors.py`), 4 test `list_models_or_error` için, 5 test süresiz mesajlar için.
- Elle (9 Aralık): TS-17 (Ollama kapalıyken açılış: traceback yok, `ollama serve` önerisi) ✅; TS-18
  (cevap yazılırken Ollama kapanır: çökme yok, gelen kısım etiketle korunuyor) ✅. TS-18'deki genel hata
  mesajı (bulgu #11) PR #32 ile düzeltildi; düzeltme birim testle doğrulandı, elle yeniden denenmedi.
- Bu çalışmada elle de denendi: `OLLAMA_HOST` kapalı bir adrese verildiğinde kenar çubuğunda
  "Ollama'ya bağlanılamadı. Ollama uygulamasını başlatın veya terminalde `ollama serve` komutunu çalıştırın…" görüldü.

**Eksik:** Tek tıkla "Tekrar dene" (KK-17.2) ve hata günlüğü dosyası (KK-17.3) yok; kullanıcı mesajı tekrar yazar
ya da sayfayı yeniler.

---

## Öğrenilenler (kısa)

- Katmanlı yapı sayesinde dört kişi aynı anda çalıştı; `ChatStore` arayüzünü sabit tutmak sayesinde #8'in
  çekirdeği `chat_store.py`'de kaldı; `app.py`'ye yalnızca sohbet listesi eklendi.
- Hatanın bir kısmını birim testler, bir kısmını yalnızca gerçek kullanım yakaladı (kayıt sırasının
  zaman damgası eşitliği, yarım cevabın süresiz kaydı). Hata yollarını elle de denemek gerekiyor.
- Kod incelemesi gerçek hata buldu (yarım cevap çökmesi): PR'ı yazan kişi bu senaryoyu kendi denemesinde
  kaçırmıştı.

## Demo adımları (kendi bölümüm)

1. Bir sohbet yap, sayfayı yenile → sohbet geri geliyor (SQLite).
2. "Yeni sohbet" → eski sohbet listede kalıyor; ona tıkla → mesajlar ve model/süre bilgisi geri geliyor.
3. 🗑️ ile bir sohbeti sil → listeden gidiyor.
4. (İsteğe bağlı, Ollama kapalıyken) uygulamayı aç → `ollama serve` önerili Türkçe mesaj.
