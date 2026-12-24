"""Makaledeki test üretim yöntemleri: zero-shot, GHL ve GHL-F.

Her model çağrısı bir Kayit klasörüne istem ve yanıt olarak yazılır. Aynı
klasörde yeniden çalıştırınca yanıt diskten okunur; böylece kota bittiğinde
deney kaldığı yerden sürer ve sonuçlar sonradan yeniden üretilebilir.
"""
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
import json
import threading
from pathlib import Path
from time import monotonic

KOK = Path(__file__).resolve().parents[1]
ISTEMLER = KOK / "prompts/makale"
YONTEMLER = ("zero_shot", "ghl", "ghl_f")

TEST_SEMASI = {"type": "object", "properties": {"testler": {"type": "array", "items": {
    "type": "object", "properties": {"aciklama": {"type": "string"}}, "required": ["aciklama"]}}},
    "required": ["testler"]}
TEKNIK_SEMASI = {"type": "object", "properties": {"teknikler": {"type": "array", "items": {"type": "string"}}},
                 "required": ["teknikler"]}


def istem_oku(ad: str) -> str:
    return (ISTEMLER / f"{ad}.txt").read_text(encoding="utf-8").strip()


def istem_kur(govde: str, json_talimati: str, gereksinim: str) -> str:
    return f"{govde}\n\n{istem_oku(json_talimati)}\n\nAttached file (requirements):\n{gereksinim}\n"


class Kayit:
    """Bir koşunun çağrılarını klasöre yazar; aynı istem için yanıtı diskten okur."""

    def __init__(self, klasor: Path):
        self.klasor = Path(klasor)
        self.klasor.mkdir(parents=True, exist_ok=True)
        self._kilit = threading.Lock()  # paralel çağrılar oturum.json'u sırayla yazar
        self._oturum_yolu = self.klasor / "oturum.json"
        if self._oturum_yolu.is_file():
            self.oturum = json.loads(self._oturum_yolu.read_text(encoding="utf-8"))
        else:
            self.oturum = {"baslangic_utc": datetime.now(timezone.utc).isoformat(), "cagrilar": []}

    def _yaz(self, ad: str, metin: str):
        (self.klasor / ad).write_text(metin, encoding="utf-8", newline="\n")

    def cagri(self, ad: str, istem: str, istemci, sema: dict | None = None) -> str:
        istem_yolu, yanit_yolu = self.klasor / f"{ad}-istem.txt", self.klasor / f"{ad}-yanit.txt"
        if yanit_yolu.is_file():
            if istem_yolu.read_text(encoding="utf-8") != istem:
                raise ValueError(f"{self.klasor}/{ad}: kayıtlı istem bugünkü istemle aynı değil; "
                                 "yeni bir çıktı klasörü kullanın.")
            return yanit_yolu.read_text(encoding="utf-8")
        self._yaz(f"{ad}-istem.txt", istem)
        bas = monotonic()
        metin, kullanim = istemci.uret(istem, sema)
        self._yaz(f"{ad}-yanit.txt", metin)
        with self._kilit:
            self.oturum["cagrilar"].append({"ad": ad, "saniye": round(monotonic() - bas, 3), "kullanim": kullanim})
            self._yaz("oturum.json", json.dumps(self.oturum, ensure_ascii=False, indent=2) + "\n")
        return metin


ESZAMANLI = 4  # aynı anda en fazla bu kadar model çağrısı (sonuç sırası korunur)


def paralel(islev, girdiler: list) -> list:
    """islev'i girdilere aynı anda en fazla ESZAMANLI iş parçacığıyla uygular; sıra korunur."""
    if len(girdiler) <= 1 or ESZAMANLI <= 1:
        return [islev(g) for g in girdiler]
    with ThreadPoolExecutor(max_workers=ESZAMANLI) as havuz:
        return list(havuz.map(islev, girdiler))


def json_cagri(kayit: Kayit, ad: str, istem: str, istemci, sema: dict) -> dict:
    """Yanıt geçerli JSON değilse aynı istemi bir kez daha gönderir (yanıt ad-2 olarak saklanır)."""
    for deneme_adi in (ad, f"{ad}-2"):
        metin = kayit.cagri(deneme_adi, istem, istemci, sema)
        try:
            veri = json.loads(metin)
        except ValueError:
            continue
        if isinstance(veri, dict) and all(isinstance(veri.get(k), list) for k in sema["required"]):
            return veri
    raise ValueError(f"{kayit.klasor}/{ad}: model iki denemede de geçerli JSON döndürmedi.")


def _testler(veri: dict, kaynak: str) -> list[dict]:
    return [{"aciklama": " ".join(t["aciklama"].split()), "kaynak": kaynak}
            for t in veri["testler"] if isinstance(t, dict) and str(t.get("aciklama", "")).strip()]


def calistir(yontem: str, gereksinim: str, istemci, kayit: Kayit) -> list[dict]:
    """Seçilen yöntemle testleri üretir: [{"aciklama": str, "kaynak": str}]."""
    if yontem not in YONTEMLER:
        raise ValueError(f"Bilinmeyen yöntem: {yontem}")
    if yontem == "zero_shot":
        istem = istem_kur(istem_oku("zero_shot"), "json_test", gereksinim)
        return _testler(json_cagri(kayit, "zero_shot", istem, istemci, TEST_SEMASI), "zero_shot")

    istem = istem_kur(istem_oku("ghl_adim1"), "json_teknik", gereksinim)
    adlar = json_cagri(kayit, "ghl-adim1", istem, istemci, TEKNIK_SEMASI)["teknikler"]
    teknikler = list(dict.fromkeys(" ".join(str(a).split()) for a in adlar if str(a).strip()))
    if not teknikler:
        raise ValueError(f"{kayit.klasor}: model hiç test tasarım tekniği döndürmedi.")
    def teknik_cagrisi(sira_teknik):
        sira, teknik = sira_teknik
        govde = istem_oku("ghl_adim2").replace("{{TEKNIK}}", teknik)
        veri = json_cagri(kayit, f"ghl-adim2-{sira:02}", istem_kur(govde, "json_test", gereksinim), istemci, TEST_SEMASI)
        return _testler(veri, teknik)

    sonuc = [t for parca in paralel(teknik_cagrisi, list(enumerate(teknikler, 1))) for t in parca]
    if yontem == "ghl_f":
        istem = istem_kur(istem_oku("ghl_f"), "json_test", gereksinim)
        sonuc += _testler(json_cagri(kayit, "ghl-f", istem, istemci, TEST_SEMASI), "fonksiyon")
    return sonuc
