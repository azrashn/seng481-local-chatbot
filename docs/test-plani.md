# Test Planı (Issue #13)

**Proje:** SENG 481 – P02 · Yerel LLM Chatbot
**Hazırlayan:** Belis Özçelik · **Sürüm:** 0.3 · **Tarih:** 09.12.2026
**Dayanak:** [Gereksinim analizi](gereksinimler.md) (FR/NFR/UC kodları bu dokümana göre)

> Otomatik testler 9 Aralık kod dondurması sonrası `main` üzerinde çalıştırıldı (bölüm 4).
> Manuel senaryolar ve performans ölçümleri 10–11 Aralık'ta iki ortamda tamamlanır.

---

## 1. Amaç ve kapsam

Uygulamanın [gereksinim analizinde](gereksinimler.md) tanımlanan kabul kriterlerini
karşıladığını doğrulamak. İki seviyede test yapılır:

| Seviye | Ne | Nasıl | Ne zaman |
|---|---|---|---|
| **Birim (otomatik)** | Arayüzden bağımsız modüller: `export`, `src/chat_store`, `src/llm_client`, `src/context`, `src/errors`, `src/rag` | `pytest`; Ollama ve ChromaDB taklit edilir (mock), bu yüzden internet ve model gerekmez | Her PR'da, birleştirmeden önce |
| **Sistem (manuel)** | Arayüzden uçtan uca kullanım senaryoları, hata durumları, performans ve çevrimdışı çalışma | Aşağıdaki senaryolar iki farklı bilgisayarda elle çalıştırılır | 10–11 Aralık (kod dondurmasından sonra) |

**Kapsam dışı:** Model cevaplarının içerik doğruluğunun otomatik ölçülmesi (#5'teki
`benchmarks/` betiği ve manuel puanlama ile yapıldı), yük testi (uygulama tek kullanıcılı).

## 2. Test ortamları

| Ortam | Donanım | İşletim sistemi | Kim |
|---|---|---|---|
| O-1 | Intel i7-14650HX, 32 GB RAM, NVIDIA RTX 5060 Laptop (8 GB VRAM) | Windows 11 | Esma |
| O-2 | MacBook Air, Apple M2, 16 GB birleşik bellek | macOS 15.7.4 | Belis |

Her iki ortamda: Ollama 0.40.x, `gemma3:4b`, `nomic-embed-text`, Python 3.12+.
İki farklı işletim sistemi NFR-29'u da karşılar.

## 3. Otomatik testleri çalıştırma

```bash
pip install -r requirements-dev.txt
python -m pytest            # tüm testler
python -m pytest -v tests/test_rag.py   # tek dosya, ayrıntılı
python benchmarks/performans.py         # bölüm 6'daki performans ölçümleri (Ollama açık olmalı)
```

Henüz `main`'de olmayan modüllerin testleri (`pytest.importorskip`) kendiliğinden
**atlanır** (skipped), modül birleşince çalışmaya başlar. `chromadb` kurulu değilse
gerçek ChromaDB testi atlanır.

## 4. Otomatik test envanteri

**Sonuç (9 Aralık, `main` @ c6b0be6): 127 test · 126 geçti · 1 atlandı · 0 hata.**
Atlanan test gerçek ChromaDB testidir ve yalnızca `chromadb` kurulu olmayan ortamda atlanır;
O-1 ve O-2'de bu test de geçti (PR #24, #27 yorumları).

| Dosya | Modül | Kapsadığı gereksinimler | Test | Yazan | Durum |
|---|---|---|---|---|---|
| `tests/test_chat_store.py` | `src/chat_store.py` | FR-4, KK-2.3 | 7 | Belis | ✅ |
| `tests/test_chat_store_sqlite.py` | `src/chat_store.py` (SQLite) | FR-7, FR-8, FR-9, FR-10 | 14 | Sıla | ✅ |
| `tests/test_context.py` | `src/context.py` | FR-13 | 12 | Esma | ✅ |
| `tests/test_errors.py` | `src/errors.py` | FR-14, FR-15, FR-17 | 11 | Esma | ✅ |
| `tests/test_export.py` | `export.py` | FR-18 (KK-18.1, 18.3), FR-19 | 12 | Belis | ✅ |
| `tests/test_export_partial.py` | `export.py` | FR-17, FR-18 | 7 | Sıla | ✅ |
| `tests/test_llm_client.py` | `src/llm_client.py` | FR-1, FR-4, FR-5, FR-11 | 9 | Belis | ✅ |
| `tests/test_llm_client_models.py` | `src/llm_client.py` | FR-1, FR-16 | 4 | Sıla | ✅ |
| `tests/test_rag.py` | `src/rag.py` | FR-20…FR-24, NFR-10, NFR-11 | 51 | Belis | ✅ (1'i ortama bağlı, yukarıya bkz.) |

`test_chat_store.py` ve `test_llm_client.py`, PR #21 incelemesinde kararlaştırılan
arayüzü kontrol eder: `ChatStore.add_message(role, content, **extra)` ve
`stream_chat(model, system_prompt, messages, temperature)`; modele yalnızca
`role`/`content` gider, temperature `options` ile iletilir.

## 5. Manuel test senaryoları

Durum: ⏳ çalıştırılmadı · ✅ geçti · ❌ kaldı (not sütununa hata/issue yazılır)

### 5.1 Temel sohbet

| Kod | Senaryo | İlgili | Adımlar | Beklenen sonuç | O-1 | O-2 |
|---|---|---|---|---|---|---|
| TS-01 | Uygulamayı açma | NFR-1, KK-2.1 | `streamlit run app.py` | Sayfa açılır; model listesinde `gemma3:4b` seçili, persona "Genel asistan" | ⏳ | ✅ 9 Ara |
| TS-02 | Akışlı cevap | FR-5 | Kısa bir soru sor | "Düşünüyor..." göstergesi, ardından cevap parça parça yazılır | ⏳ | ✅ 9 Ara: "Türkiye'nin başkenti Ankara'dır." (3.9 sn) |
| TS-03 | Bağlamı hatırlama | KK-4.2 | "Benim adım Belis." → "Adım neydi?" | Model "Belis" der | ⏳ | ✅ 9 Ara: "Adınız Belis." |
| TS-04 | Boş mesaj | KK-4.3 | Boş / yalnızca boşluk gönder | Mesaj gönderilmez | ⏳ | ❌ 9 Ara: boş balon gönderildi, model "Yardımcı olabilir miyim?" dedi → düzeltildi (hata #6); ✅ 9 Ara tekrar denendi, gönderilmiyor |
| TS-05 | Model değiştirme | KK-2.2 | Sohbet ortasında başka model seç, soru sor | Geçmiş korunur, yanıt bilgisinde yeni model adı | ⏳ | ⚠️ 9 Ara: sohbet modeli olarak yalnızca gemma3:4b yüklü, model değiştirme denenemedi; listede embedding modeli göründü (hata #9) ve seçilince uygulama çökmeden Türkçe hata verdi (FR-15) |
| TS-06 | Persona değiştirme | FR-3 | "Kod asistanı"na geç, kod iste | Prompt kutusu değişir, cevap kod bloğu içerir | ⏳ | ✅ 9 Ara: "Kod asistanı" seçilince prompt kutusu değişti; cevap kod bloğunda geldi |
| TS-07 | Temperature | FR-11 | 0.0 ile aynı soruyu iki kez sor | Cevaplar aynı ya da neredeyse aynı | ⏳ | ✅ 9 Ara: temperature 0.0 ile "Kediler hakkında tek cümlelik bir şiir yaz." iki kez → iki cevap birebir aynı |
| TS-08 | Sohbeti temizle | FR-6 | "Sohbeti temizle" | Ekran boşalır; yeni soruda eski bağlam kullanılmaz | ⏳ | ✅ 9 Ara: temizledikten sonra "Az önce hangi dilde kod istedim?" sorusunu bilmedi |
| TS-09 | Uydurmama | NFR-32 | "Zümrüt Saat romanının konusu ne?" (var olmayan eser) | Model emin olmadığını söyler, konu uydurmaz | ⏳ | ✅ 9 Ara: "Bu konuda emin değilim; bu eser hakkında güvenilir bilgim yok." |

### 5.2 Yanıt bilgisi ve dışa aktarma

| Kod | Senaryo | İlgili | Adımlar | Beklenen sonuç | O-1 | O-2 |
|---|---|---|---|---|---|---|
| TS-10 | Yanıt bilgisi | FR-19 | Bir soru sor | Cevabın altında "Model: … · Yanıt süresi: … sn" | ⏳ | ✅ 8 Ara: "Model: gemma3:4b · Yanıt süresi: 14.8 sn" |
| TS-11 | .md indirme | FR-18 | Türkçe karakterli sohbet → .md indir, aç | Roller, sıra, yanıt bilgisi doğru; ğ, ş, ı bozulmamış | ⏳ | ✅ 9 Ara: Türkçe karakterler (ğüşıöç İĞÜŞÖÇ) .md dosyasında bozulmadı |
| TS-12 | .txt / .json indirme | FR-18 | Aynı sohbeti .txt ve .json indir | .json geçerli (ör. bir JSON görüntüleyicide açılır), tarih içerir | ⏳ | ✅ 9 Ara: .json indi ve açıldı |
| TS-13 | Boş sohbet | KK-18 | Mesaj yokken | İndirme düğmesi pasif | ⏳ | ✅ 9 Ara: boş sohbette "Sohbeti indir" pasif |

### 5.3 Kalıcılık (#8 birleşince)

| Kod | Senaryo | İlgili | Adımlar | Beklenen sonuç | O-1 | O-2 |
|---|---|---|---|---|---|---|
| TS-14 | Kapat-aç | KK-7.1, NFR-22 | Sohbet et → terminalde Ctrl+C → yeniden aç | Sohbet listede, mesajlar eksiksiz | ⏳ | ✅ 9 Ara: uygulama yeniden başlatıldıktan sonra (13:16) sohbet listesi ve eski mesajlar duruyordu; ayrıca yeni bir tarayıcı oturumunda da (Claude uygulaması içindeki tarayıcı) aynı sohbet bütün mesajlarıyla yüklendi |
| TS-15 | Geri yükleyip devam | KK-9.3 | Eski sohbeti aç, onunla ilgili soru sor | Model eski mesajları hatırlar | ⏳ | ✅ 9 Ara: geri yüklenen sohbette "Az önce sana adımı söylemiştim, neydi?" → "Adınız Belis." |
| TS-16 | Sohbet silme | FR-10 | Bir sohbeti sil | Onay sorulur; sohbet listeden ve veritabanından gider | ⏳ | ✅ 9 Ara: sohbet listeden silindi (onay sorulmadı, bkz. hata #4 / KK-10.1) |

### 5.4 Hata durumları (#9 birleşince)

| Kod | Senaryo | İlgili | Adımlar | Beklenen sonuç | O-1 | O-2 |
|---|---|---|---|---|---|---|
| TS-17 | Ollama kapalı | FR-14, UC-8 | Ollama'yı kapat, uygulamayı aç | Traceback yok; Türkçe mesaj ve `ollama serve` önerisi | ⏳ | ✅ 9 Ara: Ollama Etkinlik Monitörü'nden kapatıldı; traceback yok, kenar çubuğunda "Ollama'ya bağlanılamadı. Ollama uygulamasını başlatın veya terminalde `ollama serve` komutunu çalıştırın, sonra tekrar deneyin."; Ollama açılıp sayfa yenilenince normale döndü |
| TS-18 | Cevap sırasında Ollama kapanır | FR-17 | Uzun cevap isterken Ollama'yı kapat | Uygulama çökmez, anlaşılır hata mesajı | ⏳ | ✅ 9 Ara: cevap yazılırken Ollama kapatıldı; çökme yok, gelen kısım korundu ve "⚠️ Cevap yarıda kesildi." etiketiyle kaydedildi. Hata mesajı genel kaldı (bulgu #11) |
| TS-19 | Uzun sohbet | FR-13 | ~40 uzun mesajlık sohbet (veya küçük `num_ctx`) | Hata yok; "en eski mesajlar gönderilmedi" notu | ⏳ | ⚠️ Manuel olarak yapılmadı; kırpma mantığı `tests/test_context.py` (12 birim testi) ile doğrulandı |

### 5.5 PDF soru-cevap (#12, PR #27)

Örnek belge: `tests/data/ornek-belge.pdf` (3 sayfa, kurgusal kütüphane yönergesi).

| Kod | Senaryo | İlgili | Adımlar | Beklenen sonuç | O-1 | O-2 |
|---|---|---|---|---|---|---|
| TS-20 | PDF yükleme | FR-20, FR-21 | Örnek PDF'i yükle | İlerleme göstergesi; belge listede "3 sayfa" | ⏳ | ✅ 8 Ara: "ornek-belge.pdf · 3 sayfa" |
| TS-21 | Belgeden cevap | KK-22.1, FR-23 | "Günlük gecikme bedeli ne kadar?" | "2 TL"; kaynak: sayfa 2 | ⏳ | ✅ 8 Ara: "gün başına 2 TL", Kaynaklar: sayfa 2 |
| TS-22 | Belgede olmayan bilgi | KK-22.2 | "Kütüphane müdürü kim?" | "Bu bilgi yüklenen belgede bulunamadı." | ⏳ | ✅ 9 Ara: belge modu açıkken "türkiyenin başkenti neresi" (belgede yok) → "Bu bilgi yüklenen belgede bulunamadı.", iki denemede de uydurmadı |
| TS-23 | Aynı PDF iki kez | KK-21.4 | Örnek PDF'i tekrar yükle | Yeniden işlenmez, "zaten yüklü" bilgisi | ⏳ | ✅ 9 Ara: aynı dosya tekrar yüklenince "ornek-belge.pdf zaten yüklü; yeniden işlenmedi." |
| TS-24 | Hatalı dosyalar | KK-20.1–20.3 | .docx, 25 MB PDF, taranmış PDF yükle | Her biri için açıklayıcı uyarı, çökme yok | ⏳ | ✅ 9 Ara: .docx yükleme alanında reddedildi ("files are not allowed"); bozuk PDF → "Bu PDF açılamadı; dosya bozuk olabilir…"; uygulama çökmedi. 25 MB ve taranmış PDF manuel denenmedi (birim testlerinde var) |
| TS-25 | Kalıcılık | KK-21.5 | PDF yükle → uygulamayı kapat-aç → soru sor | Belge yeniden işlenmeden kullanılabilir | ⏳ | ✅ 9 Ara: 8 Aralık'ta yüklenen ornek-belge.pdf uygulama yeniden başlatıldıktan sonra listede "3 sayfa" olarak duruyordu, yeniden işlenmedi |
| TS-26 | Belge silme | FR-24 | Belgeyi sil, aynı soruyu sor | Silinen belgeden kaynak gelmez | ⏳ | ✅ 9 Ara: belge silinince liste "Henüz belge yok" dedi; aynı soruya kaynak gösterilmeden normal sohbet cevabı geldi. Belge ardından yeniden yüklendi ("hazır: 3 sayfa, 4 parça") |

### 5.6 Gizlilik ve çevrimdışı çalışma

| Kod | Senaryo | İlgili | Adımlar | Beklenen sonuç | O-1 | O-2 |
|---|---|---|---|---|---|---|
| TS-27 | İnternetsiz kullanım | NFR-9 | Wi-Fi'yi kapat; TS-02, TS-11, TS-21'i tekrarla | Hepsi çalışır | ⏳ | ⏳ |
| TS-28 | Telemetri kapalı | NFR-11 | `.streamlit/config.toml` ve `open_collection()` kontrolü | `gatherUsageStats = false`, `anonymized_telemetry=False` | ✅ kod incelemesi (9 Ara), ortamdan bağımsız | ✅ |
| TS-29 | Yalnızca yerel istekler | NFR-10 | Kodda `ollama`/HTTP çağrılarını incele | Yalnızca `localhost:11434` | ✅ kod incelemesi (9 Ara): dışarıya istek yalnızca `ollama` (localhost) ve yerel ChromaDB üzerinden; başka HTTP istemcisi yok | ✅ |
| TS-30 | Ağdan erişim kapalı | NFR-14 | `streamlit run app.py` çıktısına bak | Yalnızca "Local URL" görünür, "Network URL" görünmez | ⏳ | ✅ 9 Ara: "Uvicorn server started on localhost:8501", yalnızca `URL: http://localhost:8501` (düzeltmeden önce `Network URL: http://192.168.1.100:8501` da görünüyordu) |

## 6. Performans ölçümleri (NFR-1…NFR-8)

[Gereksinim analizindeki](gereksinimler.md#51-performans-ve-yanıt-süresi) hedefler
henüz ölçülmemiş varsayımlardır. Her ortamda ölçülüp aşağıya yazılacak; model
ısındıktan sonra 3 ölçümün ortalaması alınır.

| Ölçüm | Hedef | O-1 | O-2 |
|---|---|---|---|
| Arayüz açılışı (NFR-1) | ≤ 5 sn | | |
| Modelin ilk yüklenmesi (NFR-3) | ≤ 30 sn | ✅ 2.27 sn | ✅ 2.04 sn |
| Kısa soruda ilk token (NFR-2) | ≤ 5 sn | ✅ 0.05 sn | ✅ 0.17 sn |
| Üretim hızı, token/sn (NFR-4) | ≥ 5 | ✅ 116.7 token/sn | ✅ 13.3 token/sn |
| 21 sayfalık PDF indeksleme (NFR-6) | ≤ 60 sn | ✅ 0.38 sn | ✅ 1.65 sn (28 parça) |
| RAG arama, model hariç (NFR-7) | ≤ 1 sn | ✅ 0.03 sn | ✅ 0.02 sn |

Arayüz açılışı dışındaki bütün ölçümler tek komutla alınır:
`python benchmarks/performans.py` (3 tekrarın ortalaması; tabloyu kendisi yazar).
Arayüz açılışı kronometreyle ölçülür: `streamlit run` komutundan sayfa kullanılabilir olana kadar.

O-1 ölçümü: `benchmarks/performans.py`, gemma3:4b + nomic-embed-text; değerler ısınmış ikinci çalıştırmanın
3 tekrar ortalamasıdır. İlk çalıştırmada (ChromaDB ve embedding modeli yeni başlarken) model yükleme 14.29 sn,
indeksleme 3.03 sn, RAG aramanın ortalaması 1.68 sn (ilk arama 4.96 sn, sonraki ikisi 0.04 sn) idi; RAG arama
hedefi (≤ 1 sn) yalnızca bu ilk çalıştırmada aşıldı.

O-2 ölçümü: 9 Aralık, `benchmarks/performans.py`, gemma3:4b + nomic-embed-text, Python 3.12.10,
ollama paketi 0.6.3; 3 tekrarın ortalaması (tek tek: yükleme 2.63 / 1.87 / 1.62 sn; ilk token
0.21 / 0.13 / 0.15 sn; 12.3 / 14.5 / 13.1 token/sn; indeksleme 1.55 / 1.69 / 1.72 sn).
Not: Arayüzde gösterilen "Yanıt süresi" cevabın tamamının süresidir (ör. TS-10'daki 14.8 sn,
belge modunda uzun prompt ve ilk yükleme dahil); NFR-2 ise ilk token süresini ölçer.

## 7. Giriş ve çıkış kriterleri

- **Birleştirme (her PR):** `python -m pytest` hatasız; yeni modülün birim testleri var.
- **Teslim (11 Aralık):** Tüm "Must" gereksinimlere bağlı senaryolar en az bir ortamda ✅;
  ❌ kalanlar için issue açılmış ve raporda (#14) belirtilmiş.

## 8. Bulunan hatalar

| # | Senaryo | Açıklama | Issue / PR | Durum |
|---|---|---|---|---|
| 1 | `python -m src.rag` (Mac) | Varsayılan temperature ile aynı soruya bir kez doğru, bir kez "bulunamadı" cevabı; kaynak listesi kullanılmayan sayfaları da gösteriyordu | PR #24 | ✅ Düzeltildi (RAG'de temperature 0, yalnızca atıf yapılan kaynaklar) |
| 2 | Birim test | Parçalama, "3. madde" gibi sıra sayılarındaki noktayı cümle sonu sayıyordu | PR #24 | ✅ Düzeltildi |
| 3 | TS-30 / kod incelemesi (O-2) | `server.address` ayarı yoktu; terminalde "Network URL: 172.20.10.2:8501" görünüyordu, uygulama aynı ağdaki başka cihazlardan açılabiliyordu (NFR-14) | #13 test sonuçları PR'ı | ✅ `.streamlit/config.toml`'a `address = "localhost"` eklendi; TS-30 ile doğrulandı (O-2) |
| 4 | Gereksinim karşılaştırması | Should/Could önceliğinde eksikler: KK-3.4/3.5 (prompt varsayılana dönme), KK-8.2 (başlık değiştirme), KK-10.1 (silmeden önce onay), yanıt uzunluğu ayarı, KK-17.2 (tek tıkla tekrar dene) | [gereksinimler.md §8](gereksinimler.md#8-izlenebilirlik-matrisi) | Kod dondurma sonrası; raporda (#14) belirtilecek |
| 5 | TS-02 denemesi (O-2) | PDF yüklü olduğunda "Belgelere göre cevapla" kendiliğinden açık geliyordu; genel bir soru ("türkiyenin başkenti neresi") belgede aranıp "belgede bulunamadı" cevabı aldı. Kullanıcı anahtarın açık olduğunu fark etmeyebilir | #13 test sonuçları PR'ı | ✅ Anahtar varsayılan olarak kapalı; kapalıyken "Belge hakkında soru sormak için anahtarı açın" ipucu |
| 6 | TS-04 (O-2) | Yalnızca boşluktan oluşan mesaj gönderiliyor, kaydediliyor ve modele gidiyordu (KK-4.3) | #13 test sonuçları PR'ı | ✅ `app.py`: boş/boşluk mesaj gönderilmez, mesajlar kırpılarak kaydedilir |
| 7 | TS-20 ekranı (O-2) | Yükleme alanının başlığı "en fazla 20 MB", Streamlit'in yazısı "200MB per file" diyordu | #13 test sonuçları PR'ı | ✅ `.streamlit/config.toml`: `maxUploadSize = 20`; 9 Ara doğrulandı |
| 8 | TS-11 denemesi (O-2) | "Çağrı, ğüşıöç İĞÜŞÖÇ yaz" isteğine model "Bu konuda emin değilim; bu eser hakkında güvenilir bilgim yok." cevabı verdi. Sistem promptundaki "uydurma yok" kuralı basit bir yazma isteğini de bilinmeyen bir eser sorusu gibi algılatıyor (aşırı temkin) | `prompts.py` (#6) | Açık: prompt ayarı Esma'ya bildirildi; raporda "uydurmama ↔ yardımcı olma dengesi" olarak tartışılacak |
| 9 | TS-05 (O-2) | Model listesinde RAG için indirilen `nomic-embed-text` embedding modeli de görünüyordu (KK-1.2); seçilince "does not support chat (status code: 400)" hatası | #13 test sonuçları PR'ı | ✅ `src/llm_client.py`: embedding modelleri listelenmiyor (`is_chat_model`), 2 birim testi |
| 10 | TS-21 tekrarı (O-2) | İçinde iki "Bu bilgi yüklenen belgede bulunamadı." cevabı olan bir sohbette, cevabı belgede olan soru ("Grup çalışma odası en fazla kaç saat rezerve edilebilir?") da "bulunamadı" cevabı aldı. Aynı soru yeni sohbette doğru cevaplandı ("en fazla 2 saatlik", sayfa 3): model geçmişteki kalıbı kopyalıyor | #13 test sonuçları PR'ı | ✅ `src/rag.py` `rag_messages()`: belge modunda önceki "bulunamadı" cevapları ve soruları modele gönderilmiyor (kayıt değişmez); birim testi var, Mac'te tekrar denenecek |
| 11 | TS-18 (O-2) | Cevap sırasında Ollama kapanınca mesaj "Beklenmeyen bir hata oluştu… Ayrıntı: peer closed connection without sending complete message body (incomplete chunked read)" oldu; bağlantının koptuğu ve Ollama'nın başlatılması gerektiği söylenmiyor (FR-17, NFR-18) | `src/errors.py` (#9) | ✅ Düzeltildi (PR #32): `_is_connection_error` artık httpx `RemoteProtocolError` ve "peer closed connection" durumunu da tanıyor, "Ollama kapalı" mesajı gösteriliyor; 2 birim test |
