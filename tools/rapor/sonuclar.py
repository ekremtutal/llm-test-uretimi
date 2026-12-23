"""Deney çıktılarından (deney/claude/) raporun Uygulama Sonuçları bölümü için tablo, grafik ve sayı dosyaları üretir.

Bütün sayılar deneyin ham dosyalarından (testler-*.json, eleme.json, oturum.json, vektör önbelleği) ve
deneyin kendi ölçüm kodundan (src/olcum.py) hesaplanır. deney/claude/ozet.json varsa precision, recall,
F1 ve senaryo sayıları onunla karşılaştırılır; fark varsa betik durur.

Çalıştırma: python3 tools/rapor/sonuclar.py
Çıktılar:   docs/rapor/varliklar/sonuclar.json, docs/rapor/sayilar.json, docs/rapor/sekiller/sonuc-*.png
"""
from collections import Counter
import json
from pathlib import Path
import statistics
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "src"))
sys.path.insert(0, str(KOK / "tools"))
from deney import (ESIKLER, GHL_PLUS_MODU, TEKRAR_DUYARLILIGI, _cagri_ozeti, _ghl_cagrisi,  # noqa: E402
                   _ghl_f_cagrisi)
from olcum import benzerlik_matrisi, matristen_degerlendir  # noqa: E402

DENEY = KOK / "deney" / "claude"
VERI = KOK / "data" / "mozilla" / "bookmarks"
RAPOR = KOK / "docs" / "rapor"
SEKIL = RAPOR / "sekiller"
ANA_ESIK = 0.7
YONTEMLER = ["zero_shot", "ghl", "ghl_f", "ghl_plus_tekil", "ghl_plus_dayanak", "ghl_plus"]
AD = {"zero_shot": "Zero-shot", "ghl": "GHL", "ghl_f": "GHL-F", "ghl_plus_tekil": "GHL+ (yalnız tekilleştirme)",
      "ghl_plus_dayanak": "GHL+ (yalnız dayanak)", "ghl_plus": "GHL+"}
KISA = {"zero_shot": "Zero-shot", "ghl": "GHL", "ghl_f": "GHL-F", "ghl_plus_tekil": "GHL+ tekil",
        "ghl_plus_dayanak": "GHL+ dayanak", "ghl_plus": "GHL+"}
RENK = {"zero_shot": "#7F7F7F", "ghl": "#9DC3E6", "ghl_f": "#2E75B6", "ghl_plus_tekil": "#F4B183",
        "ghl_plus_dayanak": "#C9A0DC", "ghl_plus": "#C55A11"}
plt.rcParams.update({"font.family": "Liberation Serif", "font.size": 10.5, "axes.spines.top": False,
                     "axes.spines.right": False})


def oku(yol: Path):
    return json.loads(yol.read_text(encoding="utf-8"))


def virgul(x, basamak=3):
    return f"{x:.{basamak}f}".replace(".", ",")


def ort_sapma(degerler, basamak=3):
    o = statistics.fmean(degerler)
    s = statistics.stdev(degerler) if len(degerler) > 1 else 0.0
    return f"{virgul(o, basamak)} ± {virgul(s, basamak)}", o, s


def kaynak_adi(kaynak):
    return "fonksiyon kombinasyonu" if kaynak == "fonksiyon" else kaynak


def tamam_kosular():
    """Bütün yöntemlerin test dosyası bulunan koşu numaraları."""
    n, kosular = 1, []
    while all((DENEY / f"testler-{y}-{n}.json").is_file() for y in YONTEMLER):
        kosular.append(n)
        n += 1
    return kosular


def kosulari_dogrula(ozet, kosular):
    """Diskteki tamam koşular, deneyin son özetindekilerle birebir aynı olmalı.

    Böylece hata almış bir yeniden çalıştırmadan kalan eski test dosyaları rapora sızmaz."""
    if ozet is None:
        raise SystemExit("deney/claude/ozet.json yok: deney bitmeden rapor sayıları üretilmez.")
    if ozet["hatalar"]:
        raise SystemExit(f"Deney özetinde hatalı koşular var: {ozet['hatalar']}")
    for y in YONTEMLER:
        ozettekiler = sorted(s["kosu"] for s in ozet["yontemler"][y]["kosular"])
        if ozettekiler != list(kosular):
            raise SystemExit(f"{y}: diskteki koşular {list(kosular)}, özetteki koşular {ozettekiler}")


def vektor_yolu(dizin, ozet):
    """Deneyin kullandığı embedding modelinin vektör dosyası (rastgele bir dosya değil)."""
    yol = dizin / f"vektorler-{ozet['embedding_modeli']}.json"
    if not yol.is_file():
        raise SystemExit(f"Vektör dosyası yok: {yol}")
    return yol


def main():
    truth_kayit = oku(VERI / "truth.json")["testler"]
    truth = [t["aciklama"] for t in truth_kayit]
    ozet_yolu = DENEY / "ozet.json"
    ozet = oku(ozet_yolu) if ozet_yolu.is_file() else None
    kosular = tamam_kosular()
    kosulari_dogrula(ozet, kosular)
    vektor = oku(vektor_yolu(DENEY, ozet))
    truth_vek = [vektor[t] for t in truth]

    olcum, matrisler, testler = {}, {}, {}
    for y in YONTEMLER:
        for n in kosular:
            tl = oku(DENEY / f"testler-{y}-{n}.json")
            m = benzerlik_matrisi([vektor[t["aciklama"]] for t in tl], truth_vek)
            if y == "zero_shot":
                cagri = _cagri_ozeti(DENEY / f"kosu-zero_shot-{n}", lambda a: True)
            elif y in ("ghl", "ghl_f"):
                cagri = _cagri_ozeti(DENEY / f"kosu-ghl-{n}", _ghl_cagrisi if y == "ghl" else _ghl_f_cagrisi)
            else:
                temel = _cagri_ozeti(DENEY / f"kosu-ghl-{n}", _ghl_f_cagrisi)
                ek = _cagri_ozeti(DENEY / f"kosu-{y}-{n}", lambda a: True)
                cagri = {k: temel[k] + ek[k] for k in ("saniye", "cagri", "token")}
            olcum[(y, n)] = {**matristen_degerlendir(m, len(truth), ANA_ESIK), **cagri,
                             "egri": {e: matristen_degerlendir(m, len(truth), e) for e in ESIKLER}}
            matrisler[(y, n)], testler[(y, n)] = m, tl

    # Deneyin kendi özetiyle karşılaştır
    for y in YONTEMLER:
        for satir in ozet["yontemler"][y]["kosular"]:
            benim = olcum[(y, satir["kosu"])]
            for k in ("B", "C", "D", "precision", "recall", "f1"):
                if abs(benim[k] - satir[k]) > 1e-9:
                    raise SystemExit(f"ozet.json ile fark: {y} koşu {satir['kosu']} {k}: {benim[k]} != {satir[k]}")
    print("ozet.json ile karşılaştırıldı: aynı.")

    tablolar, sekiller, sayilar = {}, {}, {"kosular": kosular, "truth": len(truth), "yontem": {}}

    # ---- Ana tablo ----
    satirlar = []
    for y in YONTEMLER:
        s = [olcum[(y, n)] for n in kosular]
        hucre = {k: ort_sapma([x[k] for x in s], 3 if k in ("precision", "recall", "f1") else 1) for k in
                 ("B", "C", "D", "precision", "recall", "f1")}
        oran = statistics.fmean(x["B"] for x in s) / len(truth)
        satirlar.append([AD[y]] + [hucre[k][0] for k in ("B", "C", "D")] + [virgul(oran, 1)] +
                        [hucre[k][0] for k in ("precision", "recall", "f1")])
        sayilar["yontem"][y] = {k: {"ort": hucre[k][1], "sapma": hucre[k][2]} for k in hucre}
        sayilar["yontem"][y]["oran"] = oran
        sayilar["yontem"][y]["kosu"] = {n: {k: olcum[(y, n)][k] for k in ("B", "C", "D", "precision", "recall", "f1",
                                                                          "saniye", "cagri", "token")} for n in kosular}
    tablolar["ana"] = {"baslik": f"Yöntemlerin θ = 0,7 eşiğindeki sonuçları ({len(kosular)} koşunun ortalaması ± standart sapma, A = {len(truth)})",
                       "sutunlar": ["Yöntem", "B (üretilen)", "C (eşleşen truth)", "D (eşleşen üretilen)", "B/A",
                                    "Precision", "Recall", "F1"],
                       "genislik": [3.2, 1.7, 1.7, 1.7, 1, 1.7, 1.7, 1.7], "satirlar": satirlar}

    # ---- Koşu ayrıntısı ----
    satirlar = []
    for y in YONTEMLER:
        for n in kosular:
            o = olcum[(y, n)]
            satirlar.append([AD[y], str(n), str(o["B"]), str(o["C"]), str(o["D"]), virgul(o["precision"]),
                             virgul(o["recall"]), virgul(o["f1"])])
    tablolar["kosular"] = {"baslik": "Her koşunun ayrı sonuçları (θ = 0,7)",
                           "sutunlar": ["Yöntem", "Koşu", "B", "C", "D", "Precision", "Recall", "F1"],
                           "genislik": [3.4, 1, 1.2, 1.2, 1.2, 1.6, 1.6, 1.6], "satirlar": satirlar}

    # ---- Maliyet ----
    satirlar = []
    for y in YONTEMLER:
        s = [olcum[(y, n)] for n in kosular]
        cagri = statistics.fmean(x["cagri"] for x in s)
        dk = statistics.fmean(x["saniye"] for x in s) / 60
        tok = statistics.fmean(x["token"] for x in s) / 1e6
        b = statistics.fmean(x["B"] for x in s)
        satirlar.append([AD[y], virgul(cagri, 1), virgul(dk, 1), virgul(tok, 2),
                         virgul(statistics.fmean(x["saniye"] for x in s) / b, 2) if b else "–"])
        sayilar["yontem"][y].update({"cagri": cagri, "dakika": dk, "milyon_token": tok})
    tablolar["maliyet"] = {"baslik": "Yöntemlerin model çağrısı sayısı, toplam çağrı süresi ve token kullanımı (koşu ortalaması)",
                           "sutunlar": ["Yöntem", "Model çağrısı", "Çağrı süresi (dk)", "Token (milyon)", "Senaryo başına süre (sn)"],
                           "genislik": [3.4, 1.8, 1.8, 1.8, 2],
                           "satirlar": satirlar,
                           "not": "Süre, model çağrılarının kendi sürelerinin toplamıdır; paralel çalıştırma nedeniyle duvar saati süresi daha kısadır. GHL+ biçimlerine GHL-F'nin çağrıları da dahildir. Embedding süresi dahil değildir."}

    # ---- Eşik eğrisi tabloları ----
    for olcut, ad in (("recall", "Recall"), ("precision", "Precision"), ("f1", "F1")):
        satirlar = []
        for y in YONTEMLER:
            satirlar.append([AD[y]] + [virgul(statistics.fmean(olcum[(y, n)]["egri"][e][olcut] for n in kosular))
                                       for e in ESIKLER])
        tablolar[f"esik_{olcut}"] = {"baslik": f"Eşleşme eşiğine (θ) göre {ad} değerleri (koşu ortalaması)",
                                     "sutunlar": ["Yöntem"] + [f"θ = {virgul(e, 2)}" for e in ESIKLER],
                                     "genislik": [3.4, 1.4, 1.4, 1.4, 1.4, 1.4], "satirlar": satirlar}
    sayilar["egri"] = {y: {f"e{round(e * 100)}": {o: statistics.fmean(olcum[(y, n)]["egri"][e][o] for n in kosular)
                                        for o in ("precision", "recall", "f1")} for e in ESIKLER} for y in YONTEMLER}

    # ---- Eleme istatistikleri ----
    from eleme import anlamsal_tekillestir  # noqa: E402
    satirlar, eleme_sayi = [], {}
    for n in kosular:
        girdi = len(testler[("ghl_f", n)])
        e_tek = oku(DENEY / f"kosu-ghl_plus_tekil-{n}" / "eleme.json")
        e_day = oku(DENEY / f"kosu-ghl_plus_dayanak-{n}" / "eleme.json")
        e_iki = oku(DENEY / f"kosu-ghl_plus-{n}" / "eleme.json")
        red_day = sum(1 for k in e_day["dayanak_kararlari"] if not k["dayanak"])
        red_iki = sum(1 for k in e_iki["dayanak_kararlari"] if not k["dayanak"])
        yok = sum(1 for k in e_day["dayanak_kararlari"] + e_iki["dayanak_kararlari"] if k["gerekce"] == "karar yok (korundu)")
        eleme_sayi[n] = {"girdi": girdi, "tekrar": len(e_tek["tekrarlar"]), "dayanak_yalniz_red": red_day,
                         "ikisi_tekrar": len(e_iki["tekrarlar"]), "ikisi_red": red_iki, "son": len(e_iki["korunan"]),
                         "karar_yok": yok}
        satirlar.append([str(n), str(girdi), f"{len(e_tek['tekrarlar'])} (%{virgul(100 * len(e_tek['tekrarlar']) / girdi, 1)})",
                         f"{red_day} (%{virgul(100 * red_day / girdi, 1)})",
                         f"{red_iki} (%{virgul(100 * red_iki / max(1, girdi - len(e_iki['tekrarlar'])), 1)})",
                         f"{len(e_iki['korunan'])} (%{virgul(100 * len(e_iki['korunan']) / girdi, 1)})", str(yok)])
    tablolar["eleme"] = {"baslik": "GHL+ eleme adımlarının her koşuda elediği senaryo sayıları",
                         "sutunlar": ["Koşu", "GHL-F çıktısı", "Tekilleştirme ile elenen", "Yalnız dayanak ile elenen",
                                      "GHL+'da dayanak ile elenen*", "GHL+ sonunda kalan", "Karar verilmeyen"],
                         "genislik": [0.8, 1.4, 1.9, 1.9, 1.9, 1.9, 1.4], "satirlar": satirlar,
                         "not": "* Yüzde, tekilleştirmeden sonra kalan senaryolara göredir. Diğer yüzdeler GHL-F çıktısına göredir."}
    sayilar["eleme"] = eleme_sayi

    # ---- Tekrar eşiği duyarlılığı ----
    satirlar, duyar = [], {}
    for n in kosular:
        vek = [vektor[t["aciklama"]] for t in testler[("ghl_f", n)]]
        kalan = {e: len(anlamsal_tekillestir(testler[("ghl_f", n)], vek, e)[0]) for e in TEKRAR_DUYARLILIGI}
        duyar[n] = kalan
        satirlar.append([str(n), str(len(vek))] + [str(kalan[e]) for e in TEKRAR_DUYARLILIGI])
    tablolar["tekrar_duyarlilik"] = {"baslik": "Tekrar eşiği τ'nun tekilleştirmeden sonra kalan senaryo sayısına etkisi (GHL-F çıktısı)",
                                     "sutunlar": ["Koşu", "GHL-F çıktısı"] + [f"τ = {virgul(e, 2)}" for e in TEKRAR_DUYARLILIGI],
                                     "genislik": [1, 1.6, 1.6, 1.6, 1.6], "satirlar": satirlar}
    sayilar["tekrar_duyarlilik"] = duyar

    # ---- Teknikler ----
    teknik_sayilari = {}
    for n in kosular:
        teknik_sayilari[n] = oku(DENEY / f"kosu-ghl-{n}" / "ghl-adim1-yanit.txt")["teknikler"]
    n1 = kosular[0]
    gf = testler[("ghl_f", n1)]
    korunan_tekil = set(oku(DENEY / f"kosu-ghl_plus_tekil-{n1}" / "eleme.json")["korunan"])
    e_iki = oku(DENEY / f"kosu-ghl_plus-{n1}" / "eleme.json")
    red_iki = {k["test"] for k in e_iki["dayanak_kararlari"] if not k["dayanak"]}
    eslesen = {i for i, satir in enumerate(matrisler[("ghl_f", n1)]) if max(satir) >= ANA_ESIK}
    sayac = {}
    for i, t in enumerate(gf):
        k = t["kaynak"]
        s = sayac.setdefault(k, [0, 0, 0, 0])
        s[0] += 1
        s[1] += i in korunan_tekil
        s[2] += i in red_iki
        s[3] += i in eslesen
    sira = sorted(sayac.items(), key=lambda kv: -kv[1][0])
    tablolar["teknik_dagilim"] = {"baslik": f"{n1}. koşuda GHL-F senaryolarının kaynağa (teknik) göre dağılımı",
                             "sutunlar": ["Kaynak (model tarafından adlandırılan teknik)", "Üretilen", "Tekilleştirmeden sonra",
                                          "Dayanak ile elenen", "Truth ile eşleşen (θ = 0,7)"],
                             "genislik": [4.6, 1.3, 1.6, 1.5, 1.7],
                             "satirlar": [[("Fonksiyon kombinasyonları (GHL-F istemi)" if k == "fonksiyon" else k)] + [str(x) for x in v]
                                          for k, v in sira]}
    sayilar["teknikler"] = {"kosu_basina": {n: len(v) for n, v in teknik_sayilari.items()},
                            "ortak": sorted(set.intersection(*[set(v) for v in teknik_sayilari.values()])),
                            "dagilim_kosu1": {k: v for k, v in sira}}

    # ---- Tekniklerin koşulara göre seçimi ----
    tum_teknik = []
    for n in kosular:
        for t in teknik_sayilari[n]:
            if t not in tum_teknik:
                tum_teknik.append(t)
    uretilen_sayi = {n: Counter(t["kaynak"] for t in testler[("ghl", n)]) for n in kosular}
    tablolar["teknik_kosular"] = {"baslik": "GHL'nin ilk adımında modelin listelediği teknikler ve her koşuda bu teknikten üretilen senaryo sayısı (– : o koşuda listelenmedi)",
                                  "sutunlar": ["Teknik (modelin yazdığı adıyla)"] + [f"{n}. koşu" for n in kosular],
                                  "genislik": [5.5] + [1.3] * len(kosular),
                                  "satirlar": [[t] + [str(uretilen_sayi[n][t]) if t in teknik_sayilari[n] else "–" for n in kosular]
                                               for t in tum_teknik]}

    # ---- Senaryo uzunlukları ----
    def kelime(metin):
        return len(metin.split())
    satirlar = [["Truth (insan yazımı)", str(len(truth)), virgul(statistics.fmean(kelime(t) for t in truth), 1),
                 virgul(statistics.median(kelime(t) for t in truth), 1)]]
    uzunluk = {"truth": statistics.fmean(kelime(t) for t in truth)}
    for y in YONTEMLER:
        tum = [kelime(t["aciklama"]) for n in kosular for t in testler[(y, n)]]
        uzunluk[y] = statistics.fmean(tum)
        satirlar.append([AD[y], str(len(tum)), virgul(statistics.fmean(tum), 1), virgul(statistics.median(tum), 1)])
    tablolar["uzunluk"] = {"baslik": "Senaryo açıklamalarının kelime sayısı (bütün koşular)",
                           "sutunlar": ["Küme", "Senaryo sayısı", "Ortalama kelime", "Ortanca kelime"],
                           "genislik": [4, 2, 2, 2], "satirlar": satirlar}
    sayilar["uzunluk"] = uzunluk

    # ---- Truth kapsaması ----
    satirlar, kapsama = [], {}
    secilen = ["zero_shot", "ghl", "ghl_f", "ghl_plus"]
    for j, t in enumerate(truth_kayit):
        hucreler = []
        for y in secilen:
            kac = sum(1 for n in kosular if any(satir[j] >= ANA_ESIK for satir in matrisler[(y, n)]))
            en_iyi = max(max((satir[j] for satir in matrisler[(y, n)]), default=0) for n in kosular)
            kapsama.setdefault(t["ad"], {})[y] = {"kosu": kac, "en_iyi": en_iyi}
            hucreler.append(f"{kac}/{len(kosular)} ({virgul(en_iyi, 2)})")
        satirlar.append([str(j + 1), t["aciklama"]] + hucreler)
    tablolar["truth_kapsama"] = {"baslik": "Truth senaryoların yöntemlere göre karşılanması: eşleşilen koşu sayısı ve (parantez içinde) koşulardaki en yüksek kosinüs benzerliği",
                                 "sutunlar": ["No", "Truth senaryo (Mozilla arşivi)"] + [KISA[y] for y in secilen],
                                 "genislik": [0.6, 5.4, 1.4, 1.4, 1.4, 1.4], "satirlar": satirlar}
    sayilar["truth_kapsama"] = kapsama

    # ---- Örnek truth senaryolar için en yakın üretilen senaryolar ----
    def en_yakin(y, j):
        m = matrisler[(y, n1)]
        i = max(range(len(m)), key=lambda k: m[k][j])
        return testler[(y, n1)][i]["aciklama"], m[i][j]
    en_iyi = {j: max(kapsama[truth_kayit[j]["ad"]]["ghl_f"]["en_iyi"], 0) for j in range(len(truth))}
    sirali_j = sorted(range(len(truth)), key=lambda j: -en_iyi[j])
    ornek_j = [sirali_j[0], sirali_j[len(sirali_j) // 2], sirali_j[-1]]
    satirlar = []
    for j in ornek_j:
        satirlar.append([f"Truth {j + 1}", truth[j], ""])
        for y in ("zero_shot", "ghl_f", "ghl_plus"):
            metin, skor = en_yakin(y, j)
            satirlar.append([KISA[y], metin, virgul(skor, 3)])
    tablolar["en_yakin"] = {"baslik": f"Üç truth senaryo için yöntemlerin {n1}. koşuda ürettiği en yakın senaryolar (en iyi, ortanca ve en kötü karşılanan truth senaryo)",
                            "sutunlar": ["", "Senaryo", "Benzerlik"], "genislik": [1.8, 7.4, 1.3], "satirlar": satirlar}
    sayilar["en_yakin_truth"] = [j + 1 for j in ornek_j]

    # ---- Eleme örnekleri ----
    e_tek = oku(DENEY / f"kosu-ghl_plus_tekil-{n1}" / "eleme.json")
    ornek = sorted(e_tek["tekrarlar"], key=lambda r: -r["skor"])
    adim = max(1, len(ornek) // 6)
    secim = [ornek[i] for i in range(0, len(ornek), adim)][:6]
    tablolar["tekrar_ornek"] = {"baslik": f"{n1}. koşuda anlamsal tekilleştirmenin elediği senaryolardan örnekler (benzerliğe göre aralıklı seçilmiştir)",
                                "sutunlar": ["Benzerlik", "Elenen senaryo", "Korunan benzer senaryo"],
                                "genislik": [1.2, 5, 5],
                                "satirlar": [[virgul(r["skor"], 3), f"{gf[r['elenen']]['aciklama']} [{kaynak_adi(gf[r['elenen']]['kaynak'])}]",
                                              f"{gf[r['benzer']]['aciklama']} [{kaynak_adi(gf[r['benzer']]['kaynak'])}]"] for r in secim]}
    red = [k for k in e_iki["dayanak_kararlari"] if not k["dayanak"]]
    adim = max(1, len(red) // 8)
    tablolar["dayanak_ornek"] = {"baslik": f"{n1}. koşuda dayanak kontrolünün elediği senaryolardan örnekler ve modelin gerekçesi",
                                 "sutunlar": ["Elenen senaryo", "Modelin gerekçesi"], "genislik": [5, 5],
                                 "satirlar": [[gf[k["test"]]["aciklama"], k["gerekce"]] for k in red[::adim][:8]]}
    sayilar["dayanak_red_esleseni"] = sum(1 for i in red_iki if i in eslesen)

    # ---- Eşik civarı (ekip kontrolü) ----
    ec = DENEY / "esik_civari.md"
    if ec.is_file():
        rows = [r.split("|")[1:-1] for r in ec.read_text(encoding="utf-8").splitlines() if r.startswith("| 0") or r.startswith("| –")]
        tablolar["esik_civari"] = {"baslik": f"Eşik civarındaki (0,65–0,75) eşleşmelerden örnekler (GHL+, {n1}. koşu) ve ekibin el kontrolü",
                                   "sutunlar": ["Benzerlik", "Üretilen senaryo", "En yakın truth senaryo", "Aynı test mi? (ekip)"],
                                   "genislik": [1.1, 4.2, 4.2, 1.5],
                                   "satirlar": [[c.strip().replace(".", ",") if i == 0 else c.strip() for i, c in enumerate(r)] for r in rows]}

    # ---- Grafikler ----
    SEKIL.mkdir(parents=True, exist_ok=True)
    x = range(len(YONTEMLER))
    fig, ax = plt.subplots(figsize=(8, 3.8), dpi=200)
    gen = 0.26
    for i, (olcut, renk, etiket) in enumerate((("precision", "#2E75B6", "Precision"), ("recall", "#C55A11", "Recall"),
                                               ("f1", "#548235", "F1"))):
        o = [sayilar["yontem"][y][olcut]["ort"] for y in YONTEMLER]
        s = [sayilar["yontem"][y][olcut]["sapma"] for y in YONTEMLER]
        ax.bar([k + (i - 1) * gen for k in x], o, gen, yerr=s, capsize=3, color=renk, label=etiket)
    ax.set_xticks(list(x), [KISA[y] for y in YONTEMLER])
    ax.set_ylabel("Değer (θ = 0,7)")
    ax.set_ylim(0, 1.05)
    ax.legend(frameon=False, ncol=3, loc="upper left")
    fig.tight_layout()
    fig.savefig(SEKIL / "sonuc-metrikler.png")
    plt.close(fig)

    fig, eksen = plt.subplots(1, 2, figsize=(9, 3.6), dpi=200)
    for ax, olcut, ad in ((eksen[0], "recall", "Recall"), (eksen[1], "precision", "Precision")):
        for y in YONTEMLER:
            ax.plot(ESIKLER, [sayilar["egri"][y][f"e{round(e * 100)}"][olcut] for e in ESIKLER], marker="o", ms=3.5,
                    color=RENK[y], label=KISA[y], lw=1.6)
        ax.axvline(ANA_ESIK, color="#999999", ls="--", lw=0.9)
        ax.set_xlabel("Eşleşme eşiği θ")
        ax.set_ylabel(ad)
        ax.set_ylim(0, 1.02)
        ax.set_xticks(ESIKLER, [virgul(e, 2) for e in ESIKLER])
    eksen[1].legend(frameon=False, fontsize=8.5, loc="upper right")
    fig.tight_layout()
    fig.savefig(SEKIL / "sonuc-esik.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 3.2), dpi=200)
    o = [sayilar["yontem"][y]["B"]["ort"] for y in YONTEMLER]
    s = [sayilar["yontem"][y]["B"]["sapma"] for y in YONTEMLER]
    cub = ax.bar(list(x), o, 0.6, yerr=s, capsize=3, color=[RENK[y] for y in YONTEMLER])
    for c, v in zip(cub, o):
        ax.text(c.get_x() + c.get_width() / 2, v * 1.02 + 20, f"{v:.0f}", ha="center", va="bottom", fontsize=9)
    ax.set_xticks(list(x), [KISA[y] for y in YONTEMLER])
    ax.set_ylabel("Üretilen senaryo sayısı (B)")
    fig.tight_layout()
    fig.savefig(SEKIL / "sonuc-sayilar.png")
    plt.close(fig)

    ilk = sira[:15]
    fig, ax = plt.subplots(figsize=(8, 5), dpi=200)
    adlar = [("Fonksiyon kombinasyonları" if k == "fonksiyon" else k)[:55] for k, _ in ilk][::-1]
    toplam = [v[0] for _, v in ilk][::-1]
    kalan = [v[1] for _, v in ilk][::-1]
    ax.barh(adlar, toplam, color="#BDD7EE", label="Üretilen")
    ax.barh(adlar, kalan, color="#2E75B6", label="Tekilleştirmeden sonra kalan")
    ax.set_xlabel("Senaryo sayısı")
    ax.tick_params(axis="y", labelsize=8)
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(SEKIL / "sonuc-teknikler.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 3.4), dpi=200)
    for y in ("ghl_f", "ghl_plus"):
        enler = [max(satir) for satir in matrisler[(y, n1)]]
        ax.hist(enler, bins=40, range=(0, 1), alpha=0.6, color=RENK[y], label=f"{KISA[y]} ({len(enler)} senaryo)")
    ax.axvline(ANA_ESIK, color="#404040", ls="--", lw=1)
    ax.set_xlabel("Her üretilen senaryonun en yakın truth senaryoyla kosinüs benzerliği")
    ax.set_ylabel("Senaryo sayısı")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(SEKIL / "sonuc-dagilim.png")
    plt.close(fig)

    sekiller = {
        "metrikler": {"baslik": f"Yöntemlerin precision, recall ve F1 değerleri (θ = 0,7; çubuklar {len(kosular)} koşunun ortalaması, çizgiler standart sapma)",
                      "dosya": "sekiller/sonuc-metrikler.png", "genislik_cm": 15.5},
        "esik": {"baslik": "Eşleşme eşiğine (θ) göre recall ve precision (koşu ortalaması; kesikli çizgi ana eşik 0,7)",
                 "dosya": "sekiller/sonuc-esik.png", "genislik_cm": 15.5},
        "sayilar": {"baslik": "Yöntemlerin ürettiği ortalama senaryo sayısı (B)", "dosya": "sekiller/sonuc-sayilar.png",
                    "genislik_cm": 14.5},
        "teknik_grafik": {"baslik": f"{n1}. koşuda en çok senaryo üreten 15 kaynak ve tekilleştirmeden sonra kalan senaryolar",
                      "dosya": "sekiller/sonuc-teknikler.png", "genislik_cm": 15.5},
        "dagilim": {"baslik": f"{n1}. koşuda üretilen senaryoların en yakın truth senaryoya benzerlik dağılımı (kesikli çizgi θ = 0,7)",
                    "dosya": "sekiller/sonuc-dagilim.png", "genislik_cm": 15},
    }
    # ---- Metinde kullanılan türetilmiş sayılar (koşu ortalamaları) ----
    Y = sayilar["yontem"]
    def ort(y, k):
        return Y[y][k]["ort"]
    em = list(eleme_sayi.values())
    sayilar["turet"] = {
        "azalma_ghl_plus": 1 - ort("ghl_plus", "B") / ort("ghl_f", "B"),
        "azalma_tekil": 1 - ort("ghl_plus_tekil", "B") / ort("ghl_f", "B"),
        "azalma_dayanak": 1 - ort("ghl_plus_dayanak", "B") / ort("ghl_f", "B"),
        "ghl_f_ek_senaryo": ort("ghl_f", "B") - ort("ghl", "B"),
        "ghl_zero_oran": ort("ghl", "B") / ort("zero_shot", "B"),
        "ek_cagri_ghl_plus": Y["ghl_plus"]["cagri"] - Y["ghl_f"]["cagri"],
        "ek_dakika_ghl_plus": Y["ghl_plus"]["dakika"] - Y["ghl_f"]["dakika"],
        "ek_token_ghl_plus": Y["ghl_plus"]["milyon_token"] - Y["ghl_f"]["milyon_token"],
        "ek_cagri_dayanak": Y["ghl_plus_dayanak"]["cagri"] - Y["ghl_f"]["cagri"],
        "token_kat_ghl_plus": Y["ghl_plus"]["milyon_token"] / Y["ghl_f"]["milyon_token"],
        "tekrar_orani": statistics.fmean(e["tekrar"] / e["girdi"] for e in em),
        "dayanak_yalniz_orani": statistics.fmean(e["dayanak_yalniz_red"] / e["girdi"] for e in em),
        "ikisi_red_orani": statistics.fmean(e["ikisi_red"] / (e["girdi"] - e["ikisi_tekrar"]) for e in em),
        "karar_yok_toplam": sum(e["karar_yok"] for e in em),
        "d_c_ghl_f": ort("ghl_f", "D") / ort("ghl_f", "C") if ort("ghl_f", "C") else 0.0,
        "d_c_ghl_plus": ort("ghl_plus", "D") / ort("ghl_plus", "C") if ort("ghl_plus", "C") else 0.0,
        "okuma_ghl_f": ort("ghl_f", "B") / sayilar["truth"],
        "okuma_ghl_plus": ort("ghl_plus", "B") / sayilar["truth"],
        "teknik_ort": statistics.fmean(sayilar["teknikler"]["kosu_basina"].values()),
        "teknik_min": min(sayilar["teknikler"]["kosu_basina"].values()),
        "teknik_max": max(sayilar["teknikler"]["kosu_basina"].values()),
        "teknik_ortak": len(sayilar["teknikler"]["ortak"]),
        "kosu_sayisi": len(kosular),
        "truth_hic_yok": sum(1 for v in kapsama.values() if all(m["kosu"] == 0 for m in v.values())),
        "truth_hep_var_ghl_plus": sum(1 for v in kapsama.values() if v["ghl_plus"]["kosu"] == len(kosular)),
        "truth_en_iyi_ort_ghl_f": statistics.fmean(v["ghl_f"]["en_iyi"] for v in kapsama.values()),
    }

    (RAPOR / "varliklar" / "sonuclar.json").write_text(json.dumps({"tablolar": tablolar, "sekiller": sekiller},
                                                                   ensure_ascii=False, indent=1), encoding="utf-8")
    (RAPOR / "sayilar.json").write_text(json.dumps(sayilar, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(f"Koşular: {kosular}; tablolar: {len(tablolar)}; şekiller: {len(sekiller)}")


if __name__ == "__main__":
    main()
