"""Yerel Ollama modellerini aynı sorularla karşılaştırır (Issue #5).

Kullanım:
    python benchmarks/run_benchmark.py llama3.2:3b gemma3:4b qwen3:8b

Her model için sorular sırayla sorulur; yanıt süresi, ilk token süresi ve
saniyedeki token sayısı ölçülür. Çıktılar benchmarks/sonuclar/ altına yazılır:
  - sonuclar.csv      : ölçümler (Excel'de açılabilir)
  - cevaplar.md       : tüm cevaplar; kalite puanını (1-5) elle verirsiniz
"""

import csv
import json
import sys
import time
from pathlib import Path

import ollama

KLASOR = Path(__file__).parent
CIKTI = KLASOR / "sonuclar"
SISTEM_PROMPTU = "Sen Türkçe konuşan, kibar ve yardımsever bir asistansın. Cevaplarını kısa ve anlaşılır tut."


def ask(model: str, soru: str) -> dict:
    """Tek bir soruyu sorar, cevabı ve ölçümleri döndürür."""
    baslangic = time.perf_counter()
    ilk_token = None
    parcalar = []
    son = {}
    for parca in ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": SISTEM_PROMPTU},
            {"role": "user", "content": soru},
        ],
        stream=True,
        options={"temperature": 0},  # tekrarlanabilir sonuç için
    ):
        if ilk_token is None and parca["message"]["content"]:
            ilk_token = time.perf_counter() - baslangic
        parcalar.append(parca["message"]["content"])
        if parca.get("done"):
            son = parca
    toplam = time.perf_counter() - baslangic
    token = son.get("eval_count") or 0
    gen_sn = (son.get("eval_duration") or 0) / 1e9
    return {
        "cevap": "".join(parcalar).strip(),
        "toplam_sn": round(toplam, 2),
        "ilk_token_sn": round(ilk_token or 0, 2),
        "token": token,
        "token_sn": round(token / gen_sn, 1) if gen_sn else 0,
    }


def main(modeller: list[str]) -> None:
    sorular = json.loads((KLASOR / "questions.json").read_text(encoding="utf-8"))
    CIKTI.mkdir(exist_ok=True)
    satirlar = []
    md = ["# Model cevapları\n", "Kalite puanını (1-5) her cevabın altına elle yazın.\n"]

    for model in modeller:
        print(f"\n=== {model} ===")
        ollama.chat(model=model, messages=[{"role": "user", "content": "merhaba"}])  # ısınma
        md.append(f"\n## {model}\n")
        for s in sorular:
            print(f"  soru {s['id']}/{len(sorular)}...", end=" ", flush=True)
            r = ask(model, s["soru"])
            print(f"{r['toplam_sn']} sn, {r['token_sn']} token/sn")
            satirlar.append({"model": model, "soru_id": s["id"], "kategori": s["kategori"],
                             **{k: v for k, v in r.items() if k != "cevap"}, "kalite_1_5": ""})
            md.append(f"### Soru {s['id']} ({s['kategori']})\n**{s['soru']}**\n\n{r['cevap']}\n\n**Puan:** _/5\n")

    with open(CIKTI / "sonuclar.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        w.writeheader()
        w.writerows(satirlar)
    (CIKTI / "cevaplar.md").write_text("\n".join(md), encoding="utf-8")

    print("\nOrtalamalar:")
    for model in modeller:
        r = [x for x in satirlar if x["model"] == model]
        print(f"  {model}: {sum(x['toplam_sn'] for x in r)/len(r):.1f} sn/soru, "
              f"{sum(x['token_sn'] for x in r)/len(r):.1f} token/sn")
    print(f"\nDosyalar: {CIKTI}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Kullanım: python benchmarks/run_benchmark.py model1 model2 ...")
    main(sys.argv[1:])
