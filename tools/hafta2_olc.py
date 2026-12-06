"""Kaydedilmiş model çıktıları ile gözden geçirilmiş davranış eşleşmelerini sayar."""
import argparse
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
from hafta2 import tekillestir
from uret import atomik_yaz, json_metni

def oku(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def hesapla(dizin):
    kararlar = oku(dizin / "kararlar.json")
    referans = {r["gereksinim_id"] for r in oku(KOK / "data/referans_testler.json")}
    ozet = {}
    incelenen = set()
    for yol in oku(dizin / "kosular.json"):
        run = KOK / yol
        sonuc, meta = oku(run / "sonuc.json"), oku(run / "oturum.json")
        req, yontem = sonuc["gereksinim_id"], sonuc["yontem"]
        if req not in referans or (req,yontem) in incelenen:
            raise ValueError("Bilinmeyen veya yinelenen deney girdisi.")
        incelenen.add((req,yontem))
        testler = sonuc["testler"]
        karar = kararlar[yol]
        eslesen = set(karar["eslesen_testler"])
        if not eslesen <= {t["test_id"] for t in testler}:
            raise ValueError("Eşleşme, bu koşuda bulunmayan bir teste işaret ediyor.")
        say = ozet.setdefault(yontem, dict(test=0, referans=0, kapsanan=0, eslesen=0, tam_tekrar=0,
                                           cagri=0, token=0, saniye=0, kacirilan=[]))
        say["test"] += len(testler)
        say["referans"] += 1
        say["kapsanan"] += int(bool(eslesen))
        say["eslesen"] += len(eslesen)
        say["tam_tekrar"] += len(tekillestir(testler)[1])
        say["cagri"] += len(meta["cagrilar"])
        say["token"] += sum(c["token"]["total_tokens"] for c in meta["cagrilar"])
        say["saniye"] += meta["saniye"]
        if not eslesen:
            say["kacirilan"].append(req)
    if incelenen != {(r,y) for r in ("BM-01","BM-02","BM-03") for y in ("zero_shot","ghl")}:
        raise ValueError("İki yöntem için üçer koşu gerekir.")
    for say in ozet.values():
        p, r = say["eslesen"]/say["test"], say["kapsanan"]/say["referans"]
        say.update(precision=round(p,3),recall=round(r,3),f1=round(2*p*r/(p+r),3) if p+r else 0,
                   saniye=round(say["saniye"],2))
    return ozet

if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dizin",type=Path,nargs="?",default=KOK/"deney/hafta2")
    dizin=cli.parse_args().dizin
    ozet=hesapla(dizin)
    atomik_yaz(dizin / "olcum.json",json_metni(ozet))
    print(json_metni(ozet))
