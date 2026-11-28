# Yerel Model Karşılaştırması (Issue #5)

## Test ortamı

| Bilgi | Değer |
|---|---|
| Bilgisayar / işlemci | _doldurulacak_ |
| RAM | _doldurulacak_ |
| Ekran kartı (varsa) | _doldurulacak_ |
| Ollama sürümü (`ollama --version`) | _doldurulacak_ |
| Tarih | _doldurulacak_ |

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

| Model | Boyut (disk) | RAM (`ollama ps`) | Ort. süre (sn/soru) | Token/sn | Ort. kalite (1-5) |
|---|---|---|---|---|---|
| llama3.2:3b | | | | | |
| gemma3:4b | | | | | |
| qwen3:8b | | | | | |

## Gözlemler

- Türkçe kalitesi: _doldurulacak_
- Uydurma (halüsinasyon) eğilimi: _doldurulacak_
- Hız ve kaynak kullanımı: _doldurulacak_

## Karar

Varsayılan model: **_doldurulacak_**

Gerekçe: _doldurulacak_
