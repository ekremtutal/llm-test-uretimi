"""Makaledeki Mozilla Bookmarks verisini indirir ve ayıklar.

Gereksinim: Bookmarks Use Cases wiki sayfası. Truth: Mozilla arşivindeki
yer imi test matrisi. Ham sayfalar da kaydedilir ki ayıklama yeniden yapılabilsin.
Kullanım: python3 tools/mozilla_veri.py
"""
from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import urllib.request

KOK = Path(__file__).resolve().parents[1]
CIKTI = KOK / "data/mozilla/bookmarks"
GEREKSINIM_URL = "https://wiki.mozilla.org/Bookmarks_Use_Cases"
TESTLER_URL = "https://www-archive.mozilla.org/quality/browser/front-end/testcases/bookmarks/"
KURAL = ("Test matrisindeki her veri satırı bir truth testidir; Description hücresi boşsa veya "
         "alt işlev adında 'not implemented' geçiyorsa satır dışlanır. Makale bu özellik için 22 truth "
         "testi bildirir; sayım farkı ayıklama kuralından kaynaklanabilir ve raporda belirtilir.")


def _sade(metin: str) -> str:
    return " ".join(unescape(metin).split())


class _Tablo(HTMLParser):
    """Tablo satırlarını hücre metinleri listesi olarak toplar (yalnız <td> satırları)."""

    def __init__(self):
        super().__init__()
        self.satirlar, self._satir, self._hucre = [], None, None

    def handle_starttag(self, etiket, nitelikler):
        if etiket == "tr":
            self._satir = []
        elif etiket == "td" and self._satir is not None:
            self._hucre = []
        elif etiket == "br" and self._hucre is not None:
            self._hucre.append(" ")

    def handle_endtag(self, etiket):
        if etiket == "td" and self._hucre is not None:
            self._satir.append(_sade("".join(self._hucre)))
            self._hucre = None
        elif etiket == "tr" and self._satir is not None:
            if self._satir:
                self.satirlar.append(self._satir)
            self._satir = None

    def handle_data(self, veri):
        if self._hucre is not None:
            self._hucre.append(veri)


def truth_ayikla(html: str) -> dict:
    """Test matrisinden truth testlerini ve dışlanan satırları çıkarır."""
    ayristirici = _Tablo()
    ayristirici.feed(html)
    testler, dislanan = [], []
    for hucreler in ayristirici.satirlar:
        if len(hucreler) < 4:
            continue
        ozellik, aciklama, ad = hucreler[1], hucreler[2], hucreler[3]
        if "not implemented" in ozellik.lower():
            dislanan.append({"ad": ad, "neden": "not implemented"})
        elif not aciklama:
            dislanan.append({"ad": ad, "neden": "açıklama boş"})
        else:
            testler.append({"ad": ad, "ozellik": ozellik, "aciklama": aciklama})
    return {"testler": testler, "dislanan": dislanan}


class _Metin(HTMLParser):
    """Görünür metni blok sınırlarında satır kırarak toplar; betik ve düzenleme bağlantılarını atar."""

    BLOK = {"p", "li", "h1", "h2", "h3", "h4", "h5", "tr", "dd", "dt", "pre", "div", "br"}
    BOS = {"br", "img", "hr", "input", "meta", "link", "wbr", "area", "source"}  # kapanışı olmayan etiketler

    def __init__(self):
        super().__init__()
        self.parcalar, self._atla = [], 0

    def handle_starttag(self, etiket, nitelikler):
        sinif = dict(nitelikler).get("class") or ""
        if self._atla or etiket in ("script", "style") or "mw-editsection" in sinif:
            self._atla += 0 if etiket in self.BOS else 1
            return
        if etiket in self.BLOK:
            self.parcalar.append("\n")

    def handle_endtag(self, etiket):
        if self._atla and etiket not in self.BOS:
            self._atla -= 1
        elif etiket in self.BLOK:
            self.parcalar.append("\n")

    def handle_data(self, veri):
        if not self._atla:
            self.parcalar.append(veri)


def gereksinim_metni(html: str) -> str:
    """Wiki sayfasının yalnız ana içeriğini düz metne çevirir."""
    bas = html.find('id="mw-content-text"')
    son = html.find('class="printfooter"')
    if bas < 0:
        raise ValueError("Wiki sayfasında ana içerik bölümü bulunamadı.")
    govde = html[html.find(">", bas) + 1: son if son > bas else len(html)]
    ayristirici = _Metin()
    ayristirici.feed(govde)
    satirlar = (_sade(s) for s in "".join(ayristirici.parcalar).split("\n"))
    return "\n".join(s for s in satirlar if s)


def _indir(url: str) -> str:
    with urllib.request.urlopen(url, timeout=60) as yanit:
        return yanit.read().decode("utf-8", "replace")


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    gereksinim_html, testler_html = _indir(GEREKSINIM_URL), _indir(TESTLER_URL)
    (CIKTI / "gereksinim.html").write_text(gereksinim_html, encoding="utf-8")
    (CIKTI / "testler.html").write_text(testler_html, encoding="utf-8")
    metin = gereksinim_metni(gereksinim_html)
    (CIKTI / "gereksinim.txt").write_text(metin + "\n", encoding="utf-8")
    truth = {"kaynak_url": TESTLER_URL, "gereksinim_url": GEREKSINIM_URL,
             "indirme_tarihi": datetime.now(timezone.utc).date().isoformat(), "kural": KURAL,
             **truth_ayikla(testler_html)}
    (CIKTI / "truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Gereksinim: {len(metin.split())} kelime")
    print(f"Truth testi: {len(truth['testler'])}, dışlanan: {len(truth['dislanan'])}")
    for satir in truth["dislanan"]:
        print(f"  - {satir['ad']}: {satir['neden']}")


if __name__ == "__main__":
    main()
