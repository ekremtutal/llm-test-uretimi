"""GHL+ eleme adımı (bizim iyileştirmemiz).

3a. Anlamsal tekilleştirme: birbirine çok benzeyen testlerden yalnız ilki kalır.
3b. Dayanak kontrolü: model, her testin gereksinimde dayanağı olup olmadığına karar verir;
    dayanağı olmayan test atılır. Kararı eksik kalan test korunur (temkinli davranış).
"""
import json

from olcum import kosinus
from yontemler import istem_oku, json_cagri

TEKRAR_ESIGI = 0.90
GRUP = 20
MODLAR = ("tekil", "dayanak", "ikisi")
KARAR_SEMASI = {"type": "object", "properties": {"kararlar": {"type": "array", "items": {
    "type": "object", "properties": {"no": {"type": "integer"}, "dayanak": {"type": "boolean"},
                                     "gerekce": {"type": "string"}},
    "required": ["no", "dayanak", "gerekce"]}}}, "required": ["kararlar"]}


def anlamsal_tekillestir(testler: list[dict], vektorler: list, esik: float = TEKRAR_ESIGI):
    """(korunan indeksler, [{"elenen", "benzer", "skor"}]) döndürür."""
    korunan, elenen = [], []
    for i, vektor in enumerate(vektorler):
        en_iyi = max(((kosinus(vektor, vektorler[j]), j) for j in korunan), default=(-1.0, None))
        if en_iyi[0] >= esik:
            elenen.append({"elenen": i, "benzer": en_iyi[1], "skor": round(en_iyi[0], 4)})
        else:
            korunan.append(i)
    return korunan, elenen


def dayanak_kontrol(testler: list[dict], gereksinim: str, istemci, kayit, onek: str = "dayanak"):
    """(korunan indeksler, her test için karar) döndürür; testler 20'lik gruplarla sorulur."""
    kararlar = []
    for grup_no, bas in enumerate(range(0, len(testler), GRUP), 1):
        grup = testler[bas:bas + GRUP]
        liste = "\n".join(f"{n}. {t['aciklama']}" for n, t in enumerate(grup, 1))
        istem = (f"{istem_oku('dayanak')}\n\nTest cases:\n{liste}\n\n"
                 f"Attached file (requirements):\n{gereksinim}\n")
        yanit = json_cagri(kayit, f"{onek}-{grup_no:02}", istem, istemci, KARAR_SEMASI)
        gelen = {k.get("no"): k for k in yanit["kararlar"] if isinstance(k, dict)}
        for n in range(1, len(grup) + 1):
            k = gelen.get(n)
            if k is None or not isinstance(k.get("dayanak"), bool):
                kararlar.append({"no": n, "dayanak": True, "gerekce": "karar yok (korundu)"})
            else:
                kararlar.append({"no": n, "dayanak": k["dayanak"], "gerekce": str(k.get("gerekce", ""))})
    korunan = [i for i, k in enumerate(kararlar) if k["dayanak"]]
    return korunan, kararlar


def ghl_plus(testler: list[dict], vektorler: list, gereksinim: str, istemci, kayit, mod: str) -> list[int]:
    """GHL-F çıktısına eleme uygular; korunan test indekslerini döndürür ve eleme.json yazar."""
    if mod not in MODLAR:
        raise ValueError(f"Bilinmeyen GHL+ modu: {mod}")
    adaylar, tekrarlar, kararlar = list(range(len(testler))), [], []
    if mod in ("tekil", "ikisi"):
        secilen, tekrarlar = anlamsal_tekillestir(testler, vektorler)
        adaylar = [adaylar[i] for i in secilen]
    if mod in ("dayanak", "ikisi"):
        secilen, kararlar = dayanak_kontrol([testler[i] for i in adaylar], gereksinim, istemci, kayit)
        kararlar = [dict(k, test=adaylar[i]) for i, k in enumerate(kararlar)]
        adaylar = [adaylar[i] for i in secilen]
    (kayit.klasor / "eleme.json").write_text(json.dumps(
        {"mod": mod, "tekrar_esigi": TEKRAR_ESIGI, "girdi": len(testler), "korunan": adaylar,
         "tekrarlar": tekrarlar, "dayanak_kararlari": kararlar}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    return adaylar
