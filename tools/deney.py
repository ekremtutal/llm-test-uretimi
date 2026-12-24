"""Gemini deneyi: zero-shot, GHL, GHL-F ve GHL+ türlerini Mozilla Bookmarks verisinde karşılaştırır.

Her çağrının istemi ve ham yanıtı koşu klasörüne yazılır; aynı komut yeniden
çalıştırılınca model çağrılmadan diskten okunur (kota biterse kaldığı yerden sürer).

Kullanım (depo kökünde):
    python3 tools/deney.py --kosu 3 --cikti deney/gemini
Bulut oturumunda: GEMINI_API_KEY=proxy python3 tools/deney.py
"""
import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import statistics
import sys

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
from eleme import TEKRAR_ESIGI, anlamsal_tekillestir, ghl_plus
from claude_istemci import ClaudeIstemci
from gemini import EMBEDDING_MODELI, URETIM_MODELI, Istemci, anahtar_oku
from olcum import benzerlik_matrisi, matristen_degerlendir
from yontemler import Kayit, calistir

YONTEMLER = ("zero_shot", "ghl", "ghl_f", "ghl_plus_tekil", "ghl_plus_dayanak", "ghl_plus")
GHL_PLUS_MODU = {"ghl_plus_tekil": "tekil", "ghl_plus_dayanak": "dayanak", "ghl_plus": "ikisi"}
ANA_ESIK = 0.7
ESIKLER = (0.60, 0.65, 0.70, 0.75, 0.80)
TEKRAR_DUYARLILIGI = (0.85, 0.90, 0.95)
OLCULER = ("A", "B", "C", "D", "precision", "recall", "f1", "saniye", "cagri", "token")


def _json_yaz(yol: Path, veri):
    yol.write_text(json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


class VektorDeposu:
    """Metin → embedding önbelleği; aynı metin bir kez gömülür."""

    def __init__(self, yol: Path, istemci):
        self.yol, self.istemci = yol, istemci
        self.veri = json.loads(yol.read_text(encoding="utf-8")) if yol.is_file() else {}

    def al(self, metinler: list[str]) -> list[list[float]]:
        eksik = list(dict.fromkeys(m for m in metinler if m not in self.veri))
        if eksik:
            self.veri.update(zip(eksik, self.istemci.gom(eksik)))
            _json_yaz(self.yol, self.veri)
        return [self.veri[m] for m in metinler]


CLAUDE_TOKEN_ALANLARI = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")


def _token(kullanim: dict) -> int:
    """Bir çağrının toplam token sayısı: Gemini totalTokenCount verir, Claude parçaları ayrı verir."""
    if "totalTokenCount" in kullanim:
        return int(kullanim["totalTokenCount"] or 0)
    return sum(int(kullanim.get(alan) or 0) for alan in CLAUDE_TOKEN_ALANLARI)


def _cagri_ozeti(klasor: Path, dahil) -> dict:
    """Koşu klasöründeki çağrılardan seçilenlerin süre, sayı ve token toplamı."""
    oturum_yolu = klasor / "oturum.json"
    cagrilar = json.loads(oturum_yolu.read_text(encoding="utf-8"))["cagrilar"] if oturum_yolu.is_file() else []
    secilen = [c for c in cagrilar if dahil(c["ad"])]
    return {"saniye": round(sum(c["saniye"] for c in secilen), 3), "cagri": len(secilen),
            "token": sum(_token(c.get("kullanim") or {}) for c in secilen),
            "surumler": sorted({(c.get("kullanim") or {}).get("modelVersion") for c in secilen} - {None})}


def _ghl_cagrisi(ad: str) -> bool:
    return ad.startswith("ghl-adim")


def _ghl_f_cagrisi(ad: str) -> bool:
    return ad.startswith("ghl-adim") or ad.startswith("ghl-f")


def deney_calistir(cikti: Path, kosu: int, istemci, veri: Path) -> dict:
    cikti = Path(cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    gereksinim = (veri / "gereksinim.txt").read_text(encoding="utf-8").strip()
    truth = [t["aciklama"] for t in json.loads((veri / "truth.json").read_text(encoding="utf-8"))["testler"]]
    gom_modeli = getattr(istemci, "gom_modeli", EMBEDDING_MODELI)
    depo = VektorDeposu(cikti / f"vektorler-{gom_modeli}.json", istemci)
    truth_vek = depo.al(truth)
    kosular = {y: [] for y in YONTEMLER}
    hatalar, ornekler, tekrar_duyarlilik = [], [], {}

    def olc(yontem, n, testler, cagri, matris):
        satir = {"kosu": n, **matristen_degerlendir(matris, len(truth), ANA_ESIK), **cagri,
                 "egri": {f"{e:.2f}": matristen_degerlendir(matris, len(truth), e) for e in ESIKLER}}
        kosular[yontem].append(satir)
        _json_yaz(cikti / f"testler-{yontem}-{n}.json", testler)

    for n in range(1, kosu + 1):
        uretilen = {}
        for yontem, klasor_adi, dahil in (("zero_shot", f"kosu-zero_shot-{n}", lambda a: True),
                                          ("ghl", f"kosu-ghl-{n}", _ghl_cagrisi),
                                          ("ghl_f", f"kosu-ghl-{n}", _ghl_f_cagrisi)):
            klasor = cikti / klasor_adi
            try:
                testler = calistir(yontem, gereksinim, istemci, Kayit(klasor))
            except ValueError as hata:
                hatalar.append({"yontem": yontem, "kosu": n, "hata": str(hata)})
                continue
            vek = depo.al([t["aciklama"] for t in testler])
            matris = benzerlik_matrisi(vek, truth_vek)
            uretilen[yontem] = (testler, vek, matris, _cagri_ozeti(klasor, dahil))
            olc(yontem, n, testler, uretilen[yontem][3], matris)

        if "ghl_f" not in uretilen:
            continue
        testler, vek, matris, temel = uretilen["ghl_f"]
        tekrar_duyarlilik[str(n)] = {f"{e:.2f}": len(anlamsal_tekillestir(testler, vek, e)[0])
                                     for e in TEKRAR_DUYARLILIGI}
        for yontem, mod in GHL_PLUS_MODU.items():
            klasor = cikti / f"kosu-{yontem}-{n}"
            try:
                korunan = ghl_plus(testler, vek, gereksinim, istemci, Kayit(klasor), mod)
            except ValueError as hata:
                hatalar.append({"yontem": yontem, "kosu": n, "hata": str(hata)})
                continue
            ek = _cagri_ozeti(klasor, lambda a: True)
            cagri = {"saniye": round(temel["saniye"] + ek["saniye"], 3), "cagri": temel["cagri"] + ek["cagri"],
                     "token": temel["token"] + ek["token"], "surumler": sorted(set(temel["surumler"]) | set(ek["surumler"]))}
            olc(yontem, n, [testler[i] for i in korunan], cagri, [matris[i] for i in korunan])
            if yontem == "ghl_plus" and n == 1:
                ornekler = _esik_civari([testler[i]["aciklama"] for i in korunan], [matris[i] for i in korunan], truth)

    ozet = _ozetle(kosular, hatalar, tekrar_duyarlilik, len(truth),
                   getattr(istemci, "model_adi", URETIM_MODELI), gom_modeli)
    _json_yaz(cikti / "ozet.json", ozet)
    _egri_yaz(cikti / "esik_egrisi.csv", kosular)
    (cikti / "ozet.md").write_text(_tablo(ozet), encoding="utf-8", newline="\n")
    (cikti / "esik_civari.md").write_text(_esik_civari_md(ornekler), encoding="utf-8", newline="\n")
    return ozet


def _esik_civari(metinler, matris, truth, alt=0.65, ust=0.75, adet=10):
    """Eşik civarındaki en iyi eşleşmelerden örnekler (ekibin el kontrolü için)."""
    adaylar = []
    for metin, satir in zip(metinler, matris):
        j = max(range(len(truth)), key=lambda k: satir[k])
        if alt <= satir[j] <= ust:
            adaylar.append({"uretilen": metin, "truth": truth[j], "skor": round(satir[j], 3)})
    adaylar.sort(key=lambda o: abs(o["skor"] - ANA_ESIK))
    return adaylar[:adet]


def _esik_civari_md(ornekler) -> str:
    satirlar = ["# Eşik civarındaki eşleşmeler (GHL+, 1. koşu)", "",
                "Kosinüs 0,65–0,75 aralığındaki en yakın truth eşleşmeleri. Son sütunu ekip doldurur: "
                "iki test aynı davranışı mı sınıyor (evet/hayır)?", "",
                "| Skor | Üretilen test | En yakın truth | Aynı test mi? (ekip) |", "| ---: | --- | --- | --- |"]
    satirlar += [f"| {o['skor']:.3f} | {o['uretilen']} | {o['truth']} |  |" for o in ornekler]
    if not ornekler:
        satirlar.append("| – | Bu aralıkta eşleşme yok. | | |")
    return "\n".join(satirlar) + "\n"


def _ozetle(kosular, hatalar, tekrar_duyarlilik, truth_sayisi, uretim_modeli, gom_modeli) -> dict:
    yontemler = {}
    for yontem, satirlar in kosular.items():
        if not satirlar:
            continue
        ortalama = {o: statistics.fmean(s[o] for s in satirlar) for o in OLCULER}
        sapma = {o: statistics.stdev(s[o] for s in satirlar) if len(satirlar) > 1 else 0.0 for o in OLCULER}
        egri = {e: {o: statistics.fmean(s["egri"][e][o] for s in satirlar) for o in ("precision", "recall", "f1")}
                for e in satirlar[0]["egri"]}
        yontemler[yontem] = {"kosu_sayisi": len(satirlar), "ortalama": ortalama, "sapma": sapma, "egri": egri,
                             "bos_cikti_var": any(s["bos_cikti"] for s in satirlar),
                             "surumler": sorted({v for s in satirlar for v in s["surumler"]}),
                             "kosular": [{k: v for k, v in s.items() if k != "egri"} for s in satirlar]}
    return {"tarih": datetime.now(timezone.utc).date().isoformat(), "uretim_modeli": uretim_modeli,
            "embedding_modeli": gom_modeli, "esik": ANA_ESIK, "tekrar_esigi": TEKRAR_ESIGI,
            "truth_sayisi": truth_sayisi, "yontemler": yontemler, "hatalar": hatalar,
            "tekrar_esigi_duyarliligi": tekrar_duyarlilik,
            "not": "Süre yalnız üretim ve dayanak çağrılarının duvar saati toplamıdır; embedding süresi dahil değildir. "
                   "GHL-F, aynı koşudaki GHL çağrılarını yeniden kullanır; süresi bu çağrıları da içerir."}


def _egri_yaz(yol: Path, kosular):
    with open(yol, "w", encoding="utf-8", newline="") as dosya:
        yazici = csv.writer(dosya, lineterminator="\n")
        yazici.writerow(["yontem", "esik", "precision", "recall", "f1"])
        for yontem, satirlar in kosular.items():
            for e in (f"{x:.2f}" for x in ESIKLER):
                if satirlar:
                    yazici.writerow([yontem, e] + [round(statistics.fmean(s["egri"][e][o] for s in satirlar), 4)
                                                   for o in ("precision", "recall", "f1")])


def _tablo(ozet) -> str:
    adlar = {"zero_shot": "zero-shot", "ghl": "GHL", "ghl_f": "GHL-F", "ghl_plus_tekil": "GHL+ (yalnız tekilleştirme)",
             "ghl_plus_dayanak": "GHL+ (yalnız dayanak)", "ghl_plus": "GHL+"}
    satirlar = [f"# Deney özeti ({ozet['tarih']})", "",
                f"Üretim modeli: {ozet['uretim_modeli']} · Embedding: {ozet['embedding_modeli']} · "
                f"Eşik: {ozet['esik']} · Truth (A): {ozet['truth_sayisi']} · Değerler koşu ortalaması ± standart sapma.", "",
                "| Yöntem | Koşu | (B) üretilen | (C) eşleşen truth | (D) eşleşen üretilen | (B)÷(A) | Precision (D)÷(B) "
                "| Recall (C)÷(A) | F1 | Süre (sn) | Çağrı | Token |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for yontem, v in ozet["yontemler"].items():
        o, s = v["ortalama"], v["sapma"]
        satirlar.append(
            f"| {adlar[yontem]} | {v['kosu_sayisi']} | {o['B']:.1f} ± {s['B']:.1f} | {o['C']:.1f} ± {s['C']:.1f} "
            f"| {o['D']:.1f} ± {s['D']:.1f} | {o['B'] / o['A']:.2f} | {o['precision']:.3f} ± {s['precision']:.3f} "
            f"| {o['recall']:.3f} ± {s['recall']:.3f} | {o['f1']:.3f} ± {s['f1']:.3f} | {o['saniye']:.0f} "
            f"| {o['cagri']:.1f} | {o['token']:.0f} |")
    if ozet["hatalar"]:
        satirlar += ["", "Hatalı koşular:"] + [f"- {h['yontem']} {h['kosu']}: {h['hata']}" for h in ozet["hatalar"]]
    return "\n".join(satirlar) + "\n"


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--kosu", type=int, default=3)
    cli.add_argument("--uretici", choices=("gemini", "claude"), default="gemini", help="test üreten model")
    cli.add_argument("--gomucu", choices=("yerel", "gemini"),
                     help="embedding modeli; varsayılan: claude ile yerel, gemini ile gemini")
    cli.add_argument("--cikti", type=Path, help="varsayılan: deney/<uretici>")
    cli.add_argument("--veri", type=Path, default=KOK / "data/mozilla/bookmarks")
    secim = cli.parse_args()
    try:
        gomucu_adi = secim.gomucu or ("yerel" if secim.uretici == "claude" else "gemini")
        if gomucu_adi == "yerel":
            from yerel_gomucu import YerelGomucu
            gomucu = YerelGomucu(KOK / "modeller" / "all-mpnet-base-v2")
        else:
            gomucu = Istemci(anahtar_oku(KOK))
        if secim.uretici == "claude":
            istemci = ClaudeIstemci(gomucu)
        elif gomucu_adi == "gemini":
            istemci = gomucu
        else:
            raise ValueError("Gemini üretimi yalnız Gemini embedding ile çalışır (--gomucu gemini).")
        secim.cikti = secim.cikti or KOK / "deney" / secim.uretici
        ozet = deney_calistir(secim.cikti, secim.kosu, istemci, secim.veri)
    except (ValueError, RuntimeError) as hata:
        print(f"Hata: {hata}\nYanıtlar kaydedildi; kota açılınca aynı komutu yeniden çalıştırın.", file=sys.stderr)
        return 2
    print((secim.cikti / "ozet.md").read_text(encoding="utf-8"))
    return 1 if ozet["hatalar"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
