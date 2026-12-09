# Final raporu notları: Belis Özçelik (Issue #14)

Rapordaki üç bölüm için taslak: **gereksinim analizi**, **PDF ile soru-cevap (RAG)** ve
**test**. Ayrıntılar ilgili dokümanlarda; buradaki metin rapora kısaltılarak alınabilir.

---

## 1. Gereksinim analizi (#3)

**Ne yapıldı**
- [docs/gereksinimler.md](../gereksinimler.md): IEEE 830 / ISO 29148 yapısında gereksinim dokümanı.
- 24 fonksiyonel (FR-1…FR-24) ve 33 fonksiyonel olmayan (NFR-1…NFR-33) gereksinim; her FR için
  MoSCoW önceliği ve test edilebilir kabul kriterleri (KK).
- 8 kullanım senaryosu (UC-1…UC-8), use-case diyagramı, sistem bağlamı diyagramı.
- İzlenebilirlik matrisi: gereksinim ↔ issue ↔ use case ↔ test türü ↔ 9 Aralık itibarıyla uygulama durumu.

**Sonuç:** Bütün **Must** gereksinimler uygulandı. Eksik kalanlar Should/Could önceliğinde:
promptu varsayılana döndürme (KK-3.4/3.5), sohbet başlığını değiştirme (KK-8.2), silmeden önce
onay (KK-10.1), yanıt uzunluğu ayarı (FR-11), tek tıkla tekrar dene (KK-17.2), tema (FR-12, PR #29).

**Zorluklar / öğrenilenler**
- Performans hedefleri başta tahmindi; inceleme sırasında (PR #17) "ölçülmemiş varsayım" olarak
  işaretlendi ve ölçüm test planına bağlandı.
- "%100 yerel" iddiasını doğrulanabilir kılmak için kütüphanelerin telemetrisi ayrı gereksinim
  yapıldı (NFR-11). Bu sayede Streamlit'in varsayılan olarak kullanım istatistiği gönderdiği fark edildi.

---

## 2. PDF ile soru-cevap: RAG (#12)

**Ne yapıldı** (PR #24, #27)
- `src/rag.py`: PDF'den sayfa sayfa metin çıkarma (pypdf) → cümle sınırında, örtüşmeli parçalara
  bölme (800 karakter, 150 örtüşme) → yerel embedding (Ollama `nomic-embed-text`) → diskte
  ChromaDB → soruya en yakın 4 parça → kaynak etiketli prompt → cevap ve kaynak listesi.
- `rag_panel.py`: kenar çubuğunda PDF yükleme (ilerleme çubuğu), belge listesi/seçimi/silme,
  "Belgelere göre cevapla" anahtarı; cevabın altında kaynak sayfası ve kullanılan parçalar.
- Aynı PDF ikinci kez yüklenirse yeniden işlenmez (içerik hash'i). Şifreli, bozuk, taranmış
  PDF'lerde uygulama çökmez, Türkçe açıklama gösterir.
- `python -m src.rag belge.pdf "soru"`: arayüz olmadan komut satırından deneme.

**Mimari kararlar**
- Her parça tek bir sayfadan oluşturulur → cevaptaki sayfa numarası her zaman kesin.
- ChromaDB'nin kendi varsayılan embedding fonksiyonu kapatıldı: ilk kullanımda internetten model
  indiriyordu, bu da "tamamen yerel" gereksinimini (NFR-10) bozardı. Telemetri de kapalı (NFR-11).
- RAG mantığı Streamlit'ten bağımsız; arayüz yalnızca çağırıyor → Ollama ve ChromaDB olmadan
  51 birim testiyle test edilebiliyor (sahte embedding + bellek içi sahte koleksiyon).
- Kaynak listesi cevap metnine eklendi; sohbet SQLite'tan geri yüklendiğinde ve dışa
  aktarıldığında da görünüyor (şema değişikliği gerekmedi).

**Zorluklar ve çözümler**
| Sorun | Nasıl bulundu | Çözüm |
|---|---|---|
| Aynı soruya bir kez "2 TL", bir kez "belgede bulunamadı" cevabı | Mac'te gerçek modelle deneme | Belge modunda temperature 0 (`RAG_TEMPERATURE`) |
| Kaynak listesinde kullanılmayan sayfalar da çıkıyordu | Aynı deneme | Yalnızca cevapta "Kaynak N" diye anılan parçalar listeleniyor |
| "3. madde" gibi sıra sayılarındaki nokta cümle sonu sanılıyordu | Birim test | Rakamdan sonraki nokta cümle sonu sayılmıyor |
| `nomic-embed-text` Türkçe parçalar arasında uzaklık farkını küçük tutuyor (0.29–0.37) | Komut satırı denemesi | k=4 parça modele gidiyor; kısa belgelerde sorun yok. Uzun belgelerde Türkçe destekli bir embedding modeli ileride denenebilir |
| Sohbet geçmişinde "bulunamadı" cevapları varken, cevabı belgede olan soruya da "bulunamadı" dedi | Manuel test (TS-21 tekrarı) | Belge modunda önceki "bulunamadı" cevapları modele gönderilmiyor |
| ChromaDB geliştirme ortamında kurulamadı | — | Arayüzden bağımsız tasarım + sahte nesnelerle test; gerçek ChromaDB testi macOS ve Windows'ta çalıştırıldı |

**Ekran görüntüsü**

![PDF ile soru-cevap: cevap ve kaynak sayfası](../img/rag-demo.png)

*Örnek belge (`tests/data/ornek-belge.pdf`, 3 sayfalık kurgusal kütüphane yönergesi) yüklendi;
"günlük gecikme bedeli ne kadar" sorusuna "gün başına 2 TL" cevabı ve kaynak olarak sayfa 2
gösterildi. MacBook Air M2, gemma3:4b.*

---

## 3. Test (#13)

**Ne yapıldı** (PR #25, #13 test sonuçları PR'ı)
- `pytest` altyapısı (`pytest.ini`, `requirements-dev.txt`); Ollama ve ChromaDB taklit edildiği için
  testler internet ve model olmadan çalışıyor.
- [docs/test-plani.md](../test-plani.md): iki test ortamı (Windows 11 + RTX 5060, macOS M2),
  otomatik test envanteri, 30 manuel senaryo, performans ölçüm tablosu, bulunan hatalar.
- `benchmarks/performans.py`: NFR-2…NFR-7 ölçümlerini tek komutla yapan betik.

**Sonuçlar**
- Otomatik: 9 Aralık, `main` üzerinde **127 test, 126 geçti, 1 atlandı** (gerçek ChromaDB testi;
  yalnızca chromadb kurulu olmayan ortamda atlanıyor). Ekipteki herkesin modülünün testi var.
- Bulunan hatalar: 10 kayıt; 8'i düzeltildi (3'ü RAG, ağ erişimi/NFR-14, belge modu varsayılanı, boş mesaj gönderimi/KK-4.3, yükleme sınırı yazısı, embedding modelinin sohbet modeli listesinde görünmesi/KK-1.2), 1'i gereksinim eksikleri listesi, 1'i açık (model "uydurma yok" kuralı yüzünden basit bir yazma isteğini reddetti; prompt dengesi).
- Performans (O-2, MacBook Air M2, gemma3:4b): model yükleme 2.04 sn, ilk token 0.17 sn,
  13.3 token/sn, 21 sayfalık PDF indeksleme 1.65 sn, RAG arama 0.02 sn. Bütün hedefler karşılandı.
- Manuel senaryolar: *10–11 Aralık'ta tamamlanacak* (test planı bölüm 5).

**Öğrenilenler**
- Testleri, henüz birleşmemiş PR'ın kararlaştırılan arayüzüne göre önceden yazmak (#21) işe yaradı:
  Sıla'nın değişiklikleri için hazır bir kontrol listesi oldu.
- Bazı hatalar yalnızca gerçek modelle çıktı (temperature); birim testleri tek başına yetmedi.

---

## Demo adımları (canlı sunum, internet kapalı)

Hazırlık (sunumdan önce, internet açıkken): `ollama pull gemma3:4b`, `ollama pull nomic-embed-text`,
uygulamayı bir kez açıp örnek PDF'i yükle (belge diskte kalır).

1. Wi-Fi'yi kapat. Ollama uygulaması açık olsun.
2. `python -m streamlit run app.py` → terminalde yalnızca "Local URL" göründüğünü göster (NFR-14).
3. Sol tarafta **ornek-belge.pdf · 3 sayfa** hazır; **"Belgelere göre cevapla"** anahtarını aç.
4. Sor: **"Günlük gecikme bedeli ne kadar?"** → "2 TL", Kaynaklar: sayfa 2; "Kullanılan belge parçaları"nı aç.
5. Sor: **"Kütüphane müdürü kim?"** → "Bu bilgi yüklenen belgede bulunamadı." (uydurmuyor)
6. Anahtarı kapat, normal bir soru sor → model kendi bilgisiyle cevap veriyor.
7. Mesaj: internet hiç açılmadan belge okundu, arandı ve cevaplandı.
