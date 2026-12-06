"""Kaynak gereksinime dayalı tek istem ve iki aşamalı GHL üretimi."""
import hashlib
import http.client
import json
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic
from uuid import uuid4

from uret import atomik_yaz, json_metni

MODEL = "qwen2.5-1.5b-instruct-q4_k_m"
PORT = 18197
TEKNIKLER = ["Kullanım senaryosu testi", "Durum geçişi testi", "Eşdeğer bölümlendirme", "Sınır değer analizi", "Karar tablosu"]
ALANLAR = ("on_kosul", "islem", "beklenen_sonuc")
YONTEMLER = ("zero_shot", "ghl")


def nesne(alanlar):
    return {"type": "object", "properties": alanlar, "required": list(alanlar), "additionalProperties": False}


def dizi(oge, ust):
    return {"type": "array", "items": oge, "minItems": 1, "maxItems": ust}


SECIM = nesne({"teknikler": dizi({"type": "string", "enum": TEKNIKLER}, 2)})
TESTLER = nesne({"testler": dizi(nesne({a: {"type": "string", "minLength": 1, "maxLength": 150} for a in ALANLAR}), 2)})


def model_cagir(istem, sema):
    istek = {"model": MODEL, "messages": [{"role": "user", "content": istem}], "temperature": 0,
             "seed": 42, "repeat_penalty": 1.12, "max_tokens": 1400, "response_format": {"type": "json_schema",
             "json_schema": {"name": "yanit", "strict": True, "schema": sema}}}
    bag = http.client.HTTPConnection("127.0.0.1", PORT, timeout=240)
    try:
        bag.request("POST", "/v1/chat/completions", json_metni(istek).encode(), {"Content-Type": "application/json"})
        yanit = bag.getresponse()
        veri = json.loads(yanit.read())
        if yanit.status != 200:
            raise ValueError(f"Model HTTP {yanit.status}: {str(veri.get('error', ''))[:300]}")
        secim = veri["choices"][0]
        if secim["finish_reason"] != "stop":
            raise ValueError("Model yanıtı tamamlanamadı.")
        return secim["message"]["content"], veri.get("usage", {})
    except (OSError, http.client.HTTPException) as exc:
        raise ValueError("Yerel model sunucusuna erişilemedi. Önce tools/model_baslat.py çalıştırın.") from exc
    finally:
        bag.close()


def ayni_test_anahtari(test):
    return tuple(" ".join(test[k].translate(str.maketrans("Iİ", "ıi")).lower().split()).rstrip(".") for k in ALANLAR)


def tekillestir(testler):
    korunan, tekrarlar, ilk = [], [], {}
    for test in testler:
        anahtar = ayni_test_anahtari(test)
        if anahtar in ilk:
            tekrarlar.append({"elenen": test["test_id"], "korunan": ilk[anahtar]})
        else:
            ilk[anahtar] = test["test_id"]
            korunan.append(test)
    return korunan, tekrarlar


def uret(kok, girdi, yontem):
    if yontem not in YONTEMLER:
        raise ValueError("Bilinmeyen yöntem.")
    kimlik, metin = girdi["id"], girdi["metin"]
    ana = kok / "runs" / kimlik
    if yontem == "ghl":
        ana = ana / "ghl"
    klasor = ana / "gecmis" / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8])
    klasor.mkdir(parents=True)
    kayit = {"gereksinim_id": kimlik, "gereksinim": metin, "yontem": yontem, "model": MODEL, "seed": 42,
             "temperature": 0, "max_tokens": 1400, "repeat_penalty": 1.12, "motor": "llama.cpp b13032", "cagrilar": []}
    basla = monotonic()

    def cagir(ad, talimat, sema):
        istem = talimat + "\n\nGereksinim metni\n" + metin
        atomik_yaz(klasor / (ad + "-istem.txt"), istem)
        bas = monotonic()
        ham, kullanim = model_cagir(istem, sema)
        atomik_yaz(klasor / (ad + "-yanit.txt"), ham)
        kayit["cagrilar"].append({"ad": ad, "saniye": round(monotonic()-bas, 3), "token": kullanim})
        return json.loads(ham)

    try:
        teknikler = [None]
        if yontem == "ghl":
            ham = cagir("secim", "Bir test analistisin. Gereksinimi sınamak için en uygun bir veya iki farklı test tekniğini seç. Yalnız şu listeden seç: " + ", ".join(TEKNIKLER), SECIM)
            teknikler = list(dict.fromkeys(ham["teknikler"]))
            if not teknikler or len(teknikler) > 2 or any(t not in TEKNIKLER for t in teknikler):
                raise ValueError("Teknik seçimi geçersiz.")
        testler = []
        for sira, teknik in enumerate(teknikler, 1):
            talimat = ("Firefox masaüstünde aşağıdaki gereksinimi kontrol eden bir veya iki kısa ve farklı üst düzey işlevsel test yaz. "
                        "Türkçe yaz. Her testte önkoşulu, kullanıcının eylemini ve gözlenebilir beklenen sonucu belirt. "
                        "Gereksinimde bulunmayan özellik, hata mesajı veya sınır uydurma. Normal ya da istisnai durumu yalnızca metin destekliyorsa ekle.")
            if teknik:
                talimat += " Şu test tekniğini uygula: " + teknik
            parca = cagir(f"uretim-{sira}", talimat, TESTLER)["testler"]
            if not isinstance(parca, list) or not 1 <= len(parca) <= 2:
                raise ValueError("Beklenen test sayısı 1 ile 2 arasındadır.")
            for t in parca:
                if not isinstance(t, dict) or any(not isinstance(t.get(k), str) or not t[k].strip() for k in ALANLAR):
                    raise ValueError("Test alanı boş veya eksik.")
                testler.append({"test_id": f"{kimlik}-T{len(testler)+1:02}", **{k:t[k] for k in ALANLAR},
                                **({"teknik":teknik} if teknik else {})})
        sonuc = {"gereksinim_id":kimlik, "yontem":yontem, "testler":testler, "deneme":klasor.name}
        kayit.update(durum="basarili", saniye=round(monotonic()-basla,3))
        atomik_yaz(klasor / "sonuc.json", json_metni(sonuc))
        atomik_yaz(klasor / "oturum.json", json_metni(kayit))
        atomik_yaz(ana / "sonuc.json", json_metni(sonuc))
        return sonuc
    except Exception as exc:
        kayit.update(durum="hata", hata=str(exc), saniye=round(monotonic()-basla,3))
        atomik_yaz(klasor / "oturum.json", json_metni(kayit))
        raise


def ozel_girdi(metin):
    metin = metin.strip()
    if not 1 <= len(metin) <= 2500:
        raise ValueError("Gereksinim metni 1–2500 karakter olmalıdır.")
    return {"id": "OZ-" + hashlib.sha256(metin.encode()).hexdigest()[:16], "metin": metin, "kaynak": "Kullanıcı girdisi"}
