"""Firefox yer imi gereksinimlerini ve seçili gereksinimin kayıtlı çıktısını gösterir."""

import argparse
from functools import partial
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlencode, urlsplit
import webbrowser


APP = Path(__file__).resolve().parent
ROOT = APP.parent
KIMLIK = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


def json_oku(yol):
    return json.loads(yol.read_text(encoding="utf-8-sig"))


def gereksinimleri_oku(root):
    kayitlar = json_oku(root / "data" / "gereksinimler.json")
    if not isinstance(kayitlar, list) or not kayitlar:
        raise ValueError("Gereksinim listesi boş veya geçersiz.")
    gereksinimler = {}
    for kayit in kayitlar:
        if not isinstance(kayit, dict) or not all(
            isinstance(kayit.get(k), str) and kayit[k].strip() for k in ("id", "metin", "kaynak")
        ):
            raise ValueError("Her gereksinimde id, metin ve kaynak alanları dolu olmalı.")
        kimlik = kayit["id"]
        if not KIMLIK.fullmatch(kimlik) or kimlik in gereksinimler:
            raise ValueError("Gereksinim listesinde geçersiz veya yinelenen kimlik var.")
        gereksinimler[kimlik] = kayit
    return gereksinimler


def sonuc_oku(root, kimlik, ornek=False):
    if not KIMLIK.fullmatch(kimlik):
        raise ValueError("Geçersiz gereksinim kimliği.")
    yol = root / "app" / "ornek_sonuc.json" if ornek else root / "runs" / kimlik / "sonuc.json"
    try:
        sonuc = json_oku(yol)
    except FileNotFoundError:
        if ornek:
            raise
        return None
    if not isinstance(sonuc, dict) or sonuc.get("gereksinim_id") != kimlik:
        raise ValueError("Sonuç dosyası seçilen gereksinimle eşleşmiyor.")
    if not isinstance(sonuc.get("yontem"), str) or not sonuc["yontem"].strip():
        raise ValueError("Sonuç dosyasında yöntem eksik.")
    testler = sonuc.get("testler")
    if not isinstance(testler, list) or not testler:
        raise ValueError("Sonuç dosyasında test senaryosu bulunamadı.")
    for test in testler:
        if not isinstance(test, dict) or not all(
            isinstance(test.get(k), str) and test[k].strip()
            for k in ("test_id", "on_kosul", "islem", "beklenen_sonuc")
        ):
            raise ValueError("Bir test senaryosunda zorunlu alan eksik.")
    return sonuc


def test_karti(test):
    alanlar = (("Önkoşul", "on_kosul"), ("İşlem", "islem"), ("Beklenen sonuç", "beklenen_sonuc"))
    icerik = "".join(f"<dt>{baslik}</dt><dd>{escape(test[k])}</dd>" for baslik, k in alanlar)
    return f"<article><h3>{escape(test['test_id'])}</h3><dl>{icerik}</dl></article>"


def sayfa(kayitlar, kimlik, sonuc, ornek, hata=""):
    req = kayitlar[kimlik]
    secenekler = "".join(
        f'<option value="{i}"{" selected" if i == kimlik else ""}>{i}</option>' for i in kayitlar
    )
    sorgu = urlencode({"id": kimlik, **({"ornek": "1"} if ornek else {})})
    adres = req["kaynak"]
    kaynak = escape(adres)
    if urlsplit(adres).scheme in ("http", "https"):
        kaynak = f'<a href="{escape(adres, quote=True)}" target="_blank" rel="noopener">Kaynak belgeyi aç ↗</a>'
    if hata:
        icerik = f'<p class="uyari" role="alert">{escape(hata)}</p>'
    elif sonuc is None:
        icerik = '<p class="bos">Bu gereksinim için henüz test üretilmedi.</p>'
    else:
        yontem = escape(sonuc["yontem"])
        etiket = {"zero_shot": "Doğrudan istem", "elle_yazilmis_ornek": "Elle yazılmış örnek"}.get(yontem, yontem)
        kartlar = "".join(test_karti(t) for t in sonuc["testler"])
        icerik = (f'<div class="ozet"><span>{len(sonuc["testler"])} senaryo · {etiket}</span>'
                  f'<a href="/indir?{escape(sorgu, quote=True)}">JSON indir</a></div>{kartlar}')
    baslik = "Elle yazılmış örnek" if ornek else "Modelin ürettiği senaryolar"
    gecis = (f'<a href="/?id={kimlik}">Model sonucuna dön</a>' if ornek
             else '<a href="/?id=BM-01&amp;ornek=1">Elle yazılmış örneği aç</a>' if "BM-01" in kayitlar else '')
    return (SABLON.replace("{{GOVDE}}", f"""
      <form action="/" method="get"><label for="req">Gereksinim seç</label>
        <div><select id="req" name="id">{secenekler}</select> <button type="submit">Göster</button></div>
      </form>
      <section><h2>{kimlik}</h2><p class="gereksinim">{escape(req["metin"])}</p>{kaynak}</section>
      <section><div class="bolum"><h2>{baslik}</h2>{gecis}</div>{icerik}</section>
    """))


SABLON = """<!doctype html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Firefox yer imi testleri</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f8fa;color:#172735;font:16px/1.5 Inter,"Segoe UI",sans-serif}
main{max-width:54rem;margin:auto;padding:2.7rem 1.2rem}h1{font-size:clamp(1.8rem,4vw,2.6rem);line-height:1.1;margin:0 0 1.7rem}
form,section{background:white;border:1px solid #d5dfe4;border-radius:.5rem;padding:1.2rem 1.4rem;margin-bottom:1rem}
label{display:block;font-weight:650;margin-bottom:.5rem}button,select{padding:.48rem .8rem;font:inherit;border:1px solid #758a91;border-radius:.3rem}
button{background:#164e54;color:white;border-color:#164e54;cursor:pointer}a{color:#115b62;text-underline-offset:.16em}
:focus-visible{outline:3px solid #ce7c12;outline-offset:3px}h2{margin:0;font-size:1.22rem}h3{margin:0;font-size:1.03rem}
.gereksinim{font-size:1.13rem}.bolum,.ozet{display:flex;justify-content:space-between;align-items:center;gap:.75rem;flex-wrap:wrap}
.ozet{font-size:.95rem;margin:1rem 0 0;color:#46616a}.bos,.uyari{padding:.75rem;background:#edf4f6;margin-bottom:0}
.uyari{color:#863d16;background:#fff1e2}article{margin-top:1.1rem;padding:1rem;background:#f6f8fa;border-left:3px solid #599594}
dl{margin:0}dt{margin-top:.7rem;font-weight:650}dd{margin:0;overflow-wrap:anywhere}
</style></head><body><main><h1>Firefox yer imi testleri</h1>{{GOVDE}}</main></body></html>"""


class Arayuz(BaseHTTPRequestHandler):
    def __init__(self, *args, root, **kwargs):
        self.root = root
        super().__init__(*args, **kwargs)

    def gonder(self, durum, icerik, tur="application/json", indir=None):
        if tur == "application/json":
            icerik = json.dumps(icerik, ensure_ascii=False, indent=2)
        veri = icerik.encode("utf-8")
        self.send_response(durum)
        self.send_header("Content-Type", tur + "; charset=utf-8")
        self.send_header("Content-Length", str(len(veri)))
        self.send_header("Cache-Control", "no-store")
        if indir:
            self.send_header("Content-Disposition", f'attachment; filename="{indir}"')
        self.end_headers()
        self.wfile.write(veri)

    def do_GET(self):
        adres = urlsplit(self.path)
        if adres.path not in ("/", "/indir", "/api/gereksinimler", "/api/sonuc", "/api/ornek"):
            self.gonder(404, {"hata": "Adres bulunamadı."})
            return
        try:
            kayitlar = gereksinimleri_oku(self.root)
            if adres.path == "/api/gereksinimler":
                self.gonder(200, list(kayitlar.values()))
                return
            sorgu = parse_qs(adres.query)
            ornek = adres.path == "/api/ornek" or (
                adres.path in ("/", "/indir") and sorgu.get("ornek") == ["1"]
            )
            kimlik = "BM-01" if ornek else sorgu.get("id", [next(iter(kayitlar))])[0]
            if kimlik not in kayitlar:
                self.gonder(404, {"hata": "Gereksinim bulunamadı."})
                return
            try:
                sonuc = sonuc_oku(self.root, kimlik, ornek)
            except (OSError, ValueError) as hata:
                if adres.path != "/":
                    raise
                self.gonder(422, sayfa(kayitlar, kimlik, None, ornek, f"Sonuç okunamadı. {hata}"), "text/html")
                return
            if adres.path == "/":
                self.gonder(200, sayfa(kayitlar, kimlik, sonuc, ornek), "text/html")
            elif adres.path == "/indir":
                if sonuc is None:
                    self.gonder(404, {"hata": "İndirilecek sonuç yok."})
                else:
                    tur = "ornek" if ornek else "sonuc"
                    self.gonder(200, sonuc, indir=f"{kimlik}_{tur}.json")
            else:
                self.gonder(200, {"durum": "hazir", "sonuc": sonuc} if sonuc else {"durum": "bekliyor"})
        except (OSError, ValueError) as hata:
            self.gonder(422, {"hata": str(hata)})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--port", type=int, default=0, help="0 seçilirse boş bir port atanır.")
    cli.add_argument("--tarayicisiz", action="store_true")
    args = cli.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), partial(Arayuz, root=ROOT)) as sunucu:
        adres = f"http://127.0.0.1:{sunucu.server_port}/"
        print(adres, flush=True)
        if not args.tarayicisiz:
            webbrowser.open(adres)
        try:
            sunucu.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
