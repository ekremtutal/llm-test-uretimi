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
import sys
import threading


APP = Path(__file__).resolve().parent
ROOT = APP.parent
sys.path.insert(0, str(ROOT / "src"))
from hafta2 import YONTEMLER, ozel_girdi, tekillestir, uret
from uret import atomik_yaz, json_metni

URETIM_KILIDI = threading.Lock()
YONTEM_ADI = {"zero_shot": "Doğrudan istem", "ghl": "GHL"}
KIMLIK = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


def json_oku(yol):
    return json.loads(yol.read_text(encoding="utf-8-sig"))


def gereksinimleri_oku(root):
    kayitlar = json_oku(root / "data" / "gereksinimler.json")
    if not isinstance(kayitlar, list) or not kayitlar:
        raise ValueError("Gereksinim listesi boş veya geçersiz.")
    kayitlar.extend(json_oku(yol) for yol in sorted((root / "runs/ozel").glob("OZ-*/girdi.json")))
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


def sonuc_oku(root, kimlik, ornek=False, yontem="zero_shot"):
    if not KIMLIK.fullmatch(kimlik):
        raise ValueError("Geçersiz gereksinim kimliği.")
    yol = root / "app" / "ornek_sonuc.json" if ornek else root / "runs" / kimlik / "sonuc.json"
    if yontem not in YONTEMLER:
        raise ValueError("Geçersiz yöntem.")
    if yontem == "ghl" and not ornek:
        yol = yol.parent / "ghl" / yol.name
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
    if not ornek and sonuc["yontem"] != yontem:
        raise ValueError("Kayıtlı sonuç seçilen yöntemle eşleşmiyor.")
    return sonuc


def test_karti(test):
    alanlar = (("Önkoşul", "on_kosul"), ("İşlem", "islem"), ("Beklenen sonuç", "beklenen_sonuc"))
    icerik = "".join(f"<dt>{baslik}</dt><dd>{escape(test[k])}</dd>" for baslik, k in alanlar)
    if test.get("teknik"):
        icerik = f'<dt>Test tekniği</dt><dd>{escape(test["teknik"])}</dd>' + icerik
    return f"<article><h3>{escape(test['test_id'])}</h3><dl>{icerik}</dl></article>"


def sayfa(kayitlar, kimlik, sonuc, ornek, hata="", yontem="zero_shot"):
    req = kayitlar[kimlik]
    secenekler = "".join(
        f'<option value="{i}"{" selected" if i == kimlik else ""}>{i}</option>' for i in kayitlar
    )
    yontemler = "".join(f'<option value="{k}"{" selected" if k == yontem else ""}>{v}</option>' for k, v in YONTEM_ADI.items())
    sorgu = urlencode({"id": kimlik, "yontem": yontem, **({"ornek": "1"} if ornek else {})})
    adres = req["kaynak"]
    kaynak = escape(adres)
    if urlsplit(adres).scheme in ("http", "https"):
        kaynak = f'<a href="{escape(adres, quote=True)}" target="_blank" rel="noopener">Kaynak belgeyi aç ↗</a>'
    if hata:
        icerik = f'<p class="uyari" role="alert">{escape(hata)}</p>'
    elif sonuc is None:
        icerik = '<p class="bos">Bu gereksinim için henüz test üretilmedi.</p>'
    else:
        sonuc_yontemi = escape(sonuc["yontem"])
        etiket = {"zero_shot": "Doğrudan istem", "elle_yazilmis_ornek": "Elle yazılmış örnek"}.get(sonuc_yontemi, YONTEM_ADI.get(sonuc_yontemi, sonuc_yontemi))
        kartlar = "".join(test_karti(t) for t in sonuc["testler"])
        korunan, ciftler = tekillestir(sonuc["testler"])
        eleme = "".join(f'<li>{escape(x["elenen"])} → {escape(x["korunan"])}</li>' for x in ciftler)
        onizleme = (f'<details><summary>Tekrar kontrolü · {len(ciftler)} tekrar</summary>'
                    f'<p>Önkoşul, işlem ve sonuç metinleri karşılaştırıldığında {len(korunan)} test kalıyor.</p>'
                    f'<ul>{eleme}</ul></details>')
        arama = '<label for="ara">Testlerde ara</label><input type="search" id="ara" placeholder="Senaryo, teknik veya sonuç">'
        kartlar = onizleme + arama + kartlar
        icerik = (f'<div class="ozet"><span>{len(sonuc["testler"])} senaryo · {etiket}</span>'
                  f'<a href="/indir?{escape(sorgu, quote=True)}">JSON indir</a></div>{kartlar}')
    baslik = "Elle yazılmış örnek" if ornek else "Modelin ürettiği senaryolar"
    gecis = (f'<a href="/?id={kimlik}">Model sonucuna dön</a>' if ornek
             else '<a href="/?id=BM-01&amp;ornek=1">Elle yazılmış örneği aç</a>' if "BM-01" in kayitlar else '')
    return (SABLON.replace("{{GOVDE}}", f"""
      <form action="/" method="get"><label for="req">Gereksinim seç</label>
        <div><select id="req" name="id">{secenekler}</select> <select name="yontem" aria-label="Yöntem">{yontemler}</select> <button type="submit">Göster</button></div>
      </form>
      <details><summary>Yeni test üret</summary><form action="/uret" method="post">
        <input type="hidden" name="id" value="{kimlik}">
        <label for="ozel">Gereksinim metni</label>
        <textarea id="ozel" name="metin" required maxlength="2500">{escape(req["metin"])}</textarea>
        <label for="metot">Üretim yöntemi</label><select id="metot" name="yontem">{yontemler}</select>
        <button type="submit">Modelle üret</button><p>Yerel model çalışırken üretim tamamlanana kadar bu sayfayı açık bırakın.</p>
      </form></details>
      <section><h2>{kimlik}</h2><p class="gereksinim">{escape(req["metin"])}</p>{kaynak}</section>
      <section><div class="bolum"><h2>{baslik}</h2>{gecis}</div>{icerik}</section>
    """))


GEMINI_ADI = {"zero_shot": "zero-shot", "ghl": "GHL", "ghl_f": "GHL-F", "ghl_plus_tekil": "GHL+ (yalnız tekilleştirme)",
              "ghl_plus_dayanak": "GHL+ (yalnız dayanak)", "ghl_plus": "GHL+"}


def gemini_sayfasi(root, yontem=None):
    """GHL+ deneyinin özet tablosu ve seçili yöntemin 1. koşu testleri (elenenler gerekçesiyle).

    Ana deney Claude ile yapıldı (deney/claude); o yoksa Gemini denemesi (deney/gemini) gösterilir."""
    dizin = root / "deney" / "claude"
    if not (dizin / "ozet.json").is_file():
        dizin = root / "deney" / "gemini"
    try:
        ozet = json_oku(dizin / "ozet.json")
    except FileNotFoundError:
        return SABLON.replace("{{GOVDE}}", '<section><h2>GHL+ deneyi</h2><p class="bos">Deney henüz çalıştırılmadı. '
                              'Depo kökünde <code>python3 tools/deney.py</code> komutunu çalıştırın.</p></section>')
    yontemler = [y for y in GEMINI_ADI if y in ozet["yontemler"]]
    if yontem not in yontemler:
        yontem = yontemler[0]
    satirlar = ""
    for y in yontemler:
        o, s = ozet["yontemler"][y]["ortalama"], ozet["yontemler"][y]["sapma"]
        satirlar += (f'<tr><td>{escape(GEMINI_ADI[y])}</td><td>{o["B"]:.1f}</td><td>{o["precision"]:.3f} ± {s["precision"]:.3f}</td>'
                     f'<td>{o["recall"]:.3f} ± {s["recall"]:.3f}</td><td>{o["f1"]:.3f}</td><td>{o["saniye"]:.0f}</td></tr>')
    secenekler = "".join(f'<option value="{y}"{" selected" if y == yontem else ""}>{escape(GEMINI_ADI[y])}</option>'
                         for y in yontemler)

    def oku(ad, varsayilan):
        try:
            return json_oku(dizin / ad)
        except FileNotFoundError:
            return varsayilan

    testler = oku(f"testler-{yontem}-1.json", [])
    kartlar = "".join(f'<article><h3>{escape(t["kaynak"])}</h3><p>{escape(t["aciklama"])}</p></article>' for t in testler)
    elenenler = ""
    if yontem.startswith("ghl_plus"):
        kaynak = oku("testler-ghl_f-1.json", [])
        eleme = oku(f"kosu-{yontem}-1/eleme.json", {})
        satir = []
        for x in eleme.get("tekrarlar", []):
            if x["elenen"] < len(kaynak):
                satir.append((kaynak[x["elenen"]]["aciklama"], f'Tekrar (benzerlik {x["skor"]:.2f})'))
        for k in eleme.get("dayanak_kararlari", []):
            if not k["dayanak"] and k["test"] < len(kaynak):
                satir.append((kaynak[k["test"]]["aciklama"], "Dayanak yok: " + k["gerekce"]))
        elenenler = (f'<details><summary>Elenen testler · {len(satir)}</summary><ul>'
                     + "".join(f"<li>{escape(a)} <em>({escape(n)})</em></li>" for a, n in satir) + "</ul></details>")
    govde = (f'<section><h2>GHL+ deneyi · Mozilla Bookmarks</h2><p>Model: {escape(ozet["uretim_modeli"])} · '
             f'Embedding: {escape(ozet["embedding_modeli"])} · Eşik: {ozet["esik"]} · Truth: {ozet["truth_sayisi"]} · '
             f'Değerler koşu ortalamasıdır.</p><table><tr><th>Yöntem</th><th>Üretilen</th><th>Precision</th>'
             f'<th>Recall</th><th>F1</th><th>Süre (sn)</th></tr>{satirlar}</table></section>'
             f'<form action="/gemini" method="get"><label for="gy">Testlerini göster (1. koşu)</label>'
             f'<div><select id="gy" name="yontem">{secenekler}</select> <button type="submit">Göster</button></div></form>'
             f'<section><h2>{escape(GEMINI_ADI[yontem])} · {len(testler)} test</h2>{elenenler}{kartlar}'
             f'<p><a href="/">Testlere dön</a></p></section>')
    return SABLON.replace("{{GOVDE}}", govde)


SABLON = """<!doctype html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Firefox yer imi testleri</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f8fa;color:#172735;font:16px/1.5 Inter,"Segoe UI",sans-serif}
main{max-width:54rem;margin:auto;padding:2.7rem 1.2rem}h1{font-size:clamp(1.8rem,4vw,2.6rem);line-height:1.1;margin:0 0 1.7rem}
form,section{background:white;border:1px solid #d5dfe4;border-radius:.5rem;padding:1.2rem 1.4rem;margin-bottom:1rem}
label{display:block;font-weight:650;margin-bottom:.5rem}button,select{padding:.48rem .8rem;font:inherit;border:1px solid #758a91;border-radius:.3rem}
table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:.55rem;border-bottom:1px solid #d5dfe4}button{background:#164e54;color:white;border-color:#164e54;cursor:pointer}a{color:#115b62;text-underline-offset:.16em}
:focus-visible{outline:3px solid #ce7c12;outline-offset:3px}h2{margin:0;font-size:1.22rem}h3{margin:0;font-size:1.03rem}
.gereksinim{font-size:1.13rem}.bolum,.ozet{display:flex;justify-content:space-between;align-items:center;gap:.75rem;flex-wrap:wrap}
.ozet{font-size:.95rem;margin:1rem 0 0;color:#46616a}.bos,.uyari{padding:.75rem;background:#edf4f6;margin-bottom:0}
.uyari{color:#863d16;background:#fff1e2}article{margin-top:1.1rem;padding:1rem;background:#f6f8fa;border-left:3px solid #599594}
textarea{width:100%;min-height:5rem;font:inherit;padding:.5rem;box-sizing:border-box;margin-bottom:.8rem}summary{cursor:pointer;color:#164e54;font-weight:650;padding:.7rem}dl{margin:0}dt{margin-top:.7rem;font-weight:650}dd{margin:0;overflow-wrap:anywhere}
</style></head><body><main><h1>Firefox yer imi testleri</h1>{{GOVDE}}<a href="/deney">İkinci hafta karşılaştırması</a> · <a href="/gemini">GHL+ deneyi</a></main><script>
const arama = document.getElementById('ara');
if (arama) arama.addEventListener('input', () => {
 const terim = arama.value.toLocaleLowerCase('tr');
 for (const test of document.querySelectorAll('article')) test.hidden = !test.textContent.toLocaleLowerCase('tr').includes(terim);
});
</script></body></html>"""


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

    def do_POST(self):
        adres = f"127.0.0.1:{self.server.server_port}"
        if self.path != "/uret":
            return self.gonder(404, {"hata":"Adres bulunamadı."})
        if self.headers.get("Host") != adres or self.headers.get("Origin") not in (None, "http://" + adres):
            return self.gonder(403, {"hata":"Üretim yalnız yerel arayüzden başlatılabilir."})
        if self.headers.get_content_type() != "application/x-www-form-urlencoded":
            return self.gonder(415, {"hata":"Form verisi bekleniyor."})
        if not URETIM_KILIDI.acquire(blocking=False):
            return self.gonder(409, {"hata":"Başka bir üretim sürüyor."})
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= 32768:
                raise ValueError("Form boyutu geçersiz.")
            form = parse_qs(self.rfile.read(n).decode(), keep_blank_values=True)
            req = gereksinimleri_oku(self.root)[form["id"][0]]
            metin = form["metin"][0].strip()
            yontem = form["yontem"][0]
            if yontem not in YONTEMLER:
                raise ValueError("Geçersiz yöntem.")
            yeni = metin != req["metin"]
            if yeni:
                req = ozel_girdi(metin)
            uret(self.root, req, yontem)
            if yeni:
                atomik_yaz(self.root / "runs/ozel" / req["id"] / "girdi.json", json_metni(req))
            self.send_response(303)
            self.send_header("Location", "/?" + urlencode({"id":req["id"], "yontem":yontem}))
            self.end_headers()
        except (KeyError, ValueError, OSError) as hata:
            self.gonder(400, {"hata": str(hata)})
        finally:
            URETIM_KILIDI.release()

    def do_GET(self):
        adres = urlsplit(self.path)
        if adres.path == "/gemini":
            yontem = parse_qs(adres.query).get("yontem", [None])[0]
            try:
                return self.gonder(200, gemini_sayfasi(self.root, yontem), "text/html")
            except (OSError, ValueError, KeyError) as hata:
                return self.gonder(422, {"hata": f"Deney özeti okunamadı: {hata}"})
        if adres.path == "/deney":
            try:
                ozet = json_oku(self.root / "deney/hafta2/olcum.json")
            except FileNotFoundError:
                return self.gonder(404, {"hata":"Deney özeti henüz oluşturulmadı."})
            satirlar = "".join(f'<tr><td>{escape(YONTEM_ADI[k])}</td><td>{v["test"]}</td><td>{v["tam_tekrar"]}</td>'
                               f'<td>{v["kapsanan"]}/{v["referans"]}</td><td>{v["saniye"]}</td></tr>' for k,v in ozet.items())
            govde = ('<h2>İkinci hafta deneyi</h2><p>BM-01, BM-02 ve BM-03 için kaydedilmiş altı koşu.</p>'
                     '<table><tr><th>Yöntem</th><th>Test</th><th>Tam tekrar</th><th>Kapsanan hedef</th><th>Süre (sn)</th></tr>'
                     + satirlar + '</table><p>Tekrar, aynı önkoşul, işlem ve sonuç metnini paylaşan fazladan senaryodur. Kapsanan hedef sayısı, ekibin önceden tanımladığı referanslarla yapılan içerik karşılaştırmasına dayanır.</p><p><a href="/">Testlere dön</a></p>')
            return self.gonder(200, SABLON.replace("{{GOVDE}}", govde), "text/html")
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
                yontem = sorgu.get("yontem", ["zero_shot"])[0]
                sonuc = sonuc_oku(self.root, kimlik, ornek, yontem)
            except (OSError, ValueError) as hata:
                if adres.path != "/":
                    raise
                self.gonder(422, sayfa(kayitlar, kimlik, None, ornek, f"Sonuç okunamadı. {hata}"), "text/html")
                return
            if adres.path == "/":
                self.gonder(200, sayfa(kayitlar, kimlik, sonuc, ornek, yontem=yontem), "text/html")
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
