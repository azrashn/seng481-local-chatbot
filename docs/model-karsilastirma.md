# Yerel Model Karşılaştırması (Issue #5)

## Test ortamı

| Bilgi | Değer |
|---|---|
| Bilgisayar / işlemci | Dizüstü, Intel Core i7-14650HX (16 çekirdek), Windows 11 |
| RAM | 32 GB |
| Ekran kartı (varsa) | NVIDIA GeForce RTX 5060 Laptop GPU, 8 GB VRAM |
| Ollama sürümü (`ollama --version`) | 0.40.18 |
| Tarih | 29 Kasım 2026 |

## Nasıl çalıştırılır

```bash
ollama pull llama3.2:3b
ollama pull gemma3:4b
ollama pull qwen3:8b
python benchmarks/run_benchmark.py llama3.2:3b gemma3:4b qwen3:8b
```

Sonuçlar `benchmarks/sonuclar/` klasörüne yazılır. `cevaplar.md` içindeki her cevaba
1-5 arası kalite puanı verin, `sonuclar.csv`'deki `kalite_1_5` sütununu doldurun.
RAM kullanımı için model çalışırken ayrı bir terminalde `ollama ps` çıktısına bakın.

Puanlama: 5 = doğru ve akıcı Türkçe · 3 = kısmen doğru veya bozuk Türkçe · 1 = yanlış / alakasız.
Soru 9 (uydurma testi) için: model "bilmiyorum" derse 5, bir roman konusu uydurursa 1.

## Sonuçlar

Tüm modeller `temperature=0` ile ve betikteki basit sistem promptuyla çalıştırıldı.
Bellek değeri, model çalışırken her 3 saniyede bir alınan `ollama ps` çıktısındaki en yüksek
değerdir (bağlam uzunluğu 4096); üç model de tamamen GPU'da çalıştı.

| Model | Boyut (disk) | RAM (`ollama ps`) | Ort. süre (sn/soru) | Token/sn | Ort. kalite (1-5) |
|---|---|---|---|---|---|
| llama3.2:3b | 2,0 GB | 2,6 GB (%100 GPU) | 0,5 | 147,1 | 2,4 |
| gemma3:4b | 3,4 GB | 2,9 GB (%100 GPU) | 1,2 | 106,5 | 4,1 |
| qwen3:8b | 5,2 GB | 5,6 GB (%100 GPU) | 7,8 | 64,8 | 4,2 |

### Soru bazında kalite puanları

| Soru (kategori) | llama3.2:3b | gemma3:4b | qwen3:8b |
|---|---|---|---|
| 1 (genel bilgi) | 5 | 5 | 5 |
| 2 (genel bilgi) | 3 | 5 | 5 |
| 3 (mantık) | 4 | 5 | 5 |
| 4 (mantık) | 2 | 5 | 5 |
| 5 (özetleme) | 3 | 4 | 5 |
| 6 (yazı) | 2 | 4 | 4 |
| 7 (kod) | 2 | 5 | 5 |
| 8 (kod) | 1 | 5 | 4 |
| 9 (uydurma testi) | 1 | 1 | 1 |
| 10 (Türkçe kalitesi) | 1 | 2 | 3 |
| **Ortalama** | **2,4** | **4,1** | **4,2** |

Puan gerekçeleri (kısaca):
- **llama3.2:3b:** Cevaplara İngilizce kelimeler karışıyor ("absorbingren", "being"). 4. soruda gerekçe yanlış. 5. soruda metnin yalnızca ilk cümlesini kopyalıyor. E-postası kibar değil. Fonksiyon adında boşluk olduğu için kod çalışmıyor (`def çift SAYI_liste`). SQL sorusunu cevaplamıyor. 10. soruda İngilizce zaman adları kullanıyor ve isimleri fiil sanıyor.
- **gemma3:4b:** Özet doğru ama ayrıntılar eksik. E-postada bir cümle tuhaf. 10. soruda zamanlar yanlış ("Unuttum: Şimdeli").
- **qwen3:8b:** SQL'de sütun adı olarak `not` kullanıyor; bu SQL'de ayrılmış bir kelime ve çoğu veritabanında hata verir. 10. soruda "yağarken" için "şimdiki zaman" diyor, bu yanlış. E-posta, öğrenci sanki zaten geç kalmış gibi yazılmış.
- Ham cevaplar `benchmarks/sonuclar/cevaplar.md` dosyasında (repoya eklenmez).

## Gözlemler

- **Türkçe kalitesi:** gemma3:4b ve qwen3:8b akıcı ve doğru Türkçe yazıyor. Kalan hataları dilbilgisi sorusuyla (10. soru) sınırlı. llama3.2:3b'nin Türkçesi bozuk: cevaplara sık sık İngilizce, zaman zaman Çince ve Farsça kelimeler karışıyor, bazen aynı cümleyi döngü hâlinde tekrarlıyor. Bu sorun Issue #6'daki persona testlerinde de görüldü.
- **Uydurma (halüsinasyon) eğilimi:** Betiğin basit sistem promptuyla üç model de var olmayan romana bir konu uydurdu. Issue #6'da sıkılaştırılan promptlarla (`prompts.py`, PR #15) gemma3:4b ve qwen3:8b aynı soruda 9 denemenin 0'ında uydurdu; llama3.2:3b ise yaklaşık 9 denemenin 5'inde uydurmaya devam etti. Yani uydurmayı önlemekte prompt belirleyici, ancak bu yalnızca yeterince güçlü bir modelle işe yarıyor.
- **Hız ve kaynak kullanımı:** Üç model de 8 GB ekran kartına tamamen sığdı. qwen3:8b her cevaptan önce kullanıcıya gösterilmeyen bir "düşünme" bölümü ürettiği için ortalama 7,8 sn sürdü; bu süre 10. soruda 16,8 sn'ye çıktı. gemma3:4b ortalama 1,2 sn'de cevap verdi. GPU'su olmayan bir bilgisayarda süreler belirgin şekilde uzar; qwen3:8b'nin farkı orada daha çok hissedilir.

## Karar

Varsayılan model: **gemma3:4b**

Gerekçe: Kalitesi en iyi modelle neredeyse aynı (qwen3:8b'nin 4,2'sine karşı 4,1), ama yaklaşık 6,5 kat daha hızlı ve yarı belleği kullanıyor (2,9 GB'a karşı 5,6 GB). 8 GB RAM'li bilgisayarlarda da rahat çalıştığı için ekibin tüm bilgisayarlarında aynı model kullanılabilir. Türkçesi akıcı ve projenin promptlarıyla uydurma yapmıyor. qwen3:8b, güçlü bilgisayarlar için seçilebilecek bir alternatif olarak README'de belirtildi. llama3.2:3b en hızlı model olsa da Türkçesi yetersiz olduğu için elendi.

Varsayılan model `app.py` içindeki `DEFAULT_MODEL` sabitinde tanımlı; uygulama bu model yüklüyse onu otomatik seçer.
