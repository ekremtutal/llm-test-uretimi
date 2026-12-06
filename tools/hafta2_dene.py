"""Üç geliştirme gereksiniminde Zero-Shot ve GHL'yi aynı modelle çalıştırır."""
import argparse
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
from hafta2 import YONTEMLER, uret
from uret import atomik_yaz, json_metni

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cikti", type=Path, required=True, help="Yeni deney dizini")
    hedef = cli.parse_args().cikti
    hedef.mkdir(parents=True, exist_ok=False)
    veri = json.loads((KOK / "data/gereksinimler.json").read_text(encoding="utf-8-sig"))
    kayitlar = []
    for req in veri:
        if req["id"] not in ("BM-01", "BM-02", "BM-03"):
            continue
        for yontem in YONTEMLER:
            print(req["id"], yontem, flush=True)
            sonuc = uret(KOK, req, yontem)
            ana = KOK / "runs" / req["id"]
            if yontem == "ghl":
                ana = ana / "ghl"
            run = ana / "gecmis" / sonuc["deneme"]
            kayitlar.append(run.relative_to(KOK).as_posix())
            atomik_yaz(hedef / "kosular.json", json_metni(kayitlar))
if __name__ == "__main__":
    main()
