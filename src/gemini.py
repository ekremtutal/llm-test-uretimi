"""Gemini REST API için küçük istemci (yalnız Python standart kitaplığı).

Anahtar ortam değişkeninden veya depo kökündeki .env dosyasından okunur;
hiçbir dosyaya ya da kayda yazılmaz.
"""
import http.client
import json
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.request

# Model adları tek yerde. Değerler 2026-12-20'de Gemini model listesinden seçildi.
# Yanıtı veren gerçek sürüm (modelVersion) her çağrının kullanım bilgisine eklenir.
URETIM_MODELI = "gemini-3.5-flash"
EMBEDDING_MODELI = "gemini-embedding-2"
SUNUCU = "generativelanguage.googleapis.com"
DENEME_SAYISI = 5
TEKRAR_DURUMLARI = {429, 500, 502, 503, 504}
PROXY_DEGERI = "proxy"
# Sunucu bundan uzun bekleme isterse (ör. günlük kota) beklemeden durulur.
EN_UZUN_BEKLEME = 300


def anahtar_oku(kok: Path, ortam=os.environ) -> str:
    """GEMINI_API_KEY değerini önce ortamdan, sonra kok/.env dosyasından okur."""
    anahtar = (ortam.get("GEMINI_API_KEY") or "").strip()
    env = Path(kok) / ".env"
    if not anahtar and env.is_file():
        for satir in env.read_text(encoding="utf-8-sig").splitlines():
            ad, esit, deger = satir.partition("=")
            if esit and ad.strip() == "GEMINI_API_KEY":
                anahtar = deger.strip().strip('"').strip("'")
    if not anahtar:
        raise ValueError("GEMINI_API_KEY tanımlı değil; README'deki 'Gemini ile deney' adımlarına bakın.")
    return anahtar


def _kota_bilgisi(govde: dict) -> str:
    """Kota hatasındaki ihlalleri 'kotaId model sınır N' biçiminde döndürür (yoksa boş)."""
    parcalar = []
    for ayrinti in (govde.get("error") or {}).get("details") or []:
        for ihlal in ayrinti.get("violations") or []:
            model = (ihlal.get("quotaDimensions") or {}).get("model", "")
            parcalar.append(f"{ihlal.get('quotaId', '')} {model} sınır {ihlal.get('quotaValue', '?')}")
    return "; ".join(parcalar)


def _bekleme_suresi(deneme: int, govde: dict) -> int:
    """Sunucu RetryInfo ile süre bildirdiyse ona bir saniye ekler, yoksa 2, 4, 8, 16 sn."""
    for ayrinti in (govde.get("error") or {}).get("details") or []:
        eslesme = re.fullmatch(r"(\d+)(?:\.\d+)?s", str(ayrinti.get("retryDelay", "")))
        if eslesme:
            return int(eslesme.group(1)) + 1
    return 2 ** (deneme + 1)


class Istemci:
    gom_modeli = EMBEDDING_MODELI

    def __init__(self, anahtar: str, gonder=None, bekle=time.sleep):
        self._anahtar = anahtar
        self._gonder = gonder or self._https_gonder
        self._bekle = bekle

    def basliklar(self) -> dict:
        """İstek başlıkları. 'proxy' değerinde anahtarı bulut oturumunun ağ proxy'si ekler."""
        basliklar = {"Content-Type": "application/json"}
        if self._anahtar != PROXY_DEGERI:
            basliklar["x-goog-api-key"] = self._anahtar
        return basliklar

    def _https_gonder(self, yol: str, govde: dict) -> tuple:
        # urllib, HTTPS_PROXY ortam değişkenini kendiliğinden kullanır (bulut oturumu);
        # proxy yoksa doğrudan bağlanır (ekip bilgisayarı).
        istek = urllib.request.Request(f"https://{SUNUCU}{yol}", method="POST", headers=self.basliklar(),
                                       data=json.dumps(govde, ensure_ascii=False).encode("utf-8"))
        try:
            with urllib.request.urlopen(istek, timeout=180) as yanit:
                return yanit.status, json.loads(yanit.read() or b"{}")
        except urllib.error.HTTPError as hata:
            ham = hata.read()
            try:
                return hata.code, json.loads(ham or b"{}")
            except ValueError:
                return hata.code, {"error": {"message": ham[:300].decode("utf-8", "replace")}}

    def _istek(self, yol: str, govde: dict) -> dict:
        son_hata = ""
        for deneme in range(DENEME_SAYISI):
            try:
                durum, yanit = self._gonder(yol, govde)
            except (OSError, http.client.HTTPException) as hata:  # TimeoutError da OSError'dur
                durum, yanit, son_hata = None, {}, f"bağlantı hatası: {hata}"
            else:
                if durum == 200:
                    return yanit
                son_hata = f"HTTP {durum}: {str((yanit.get('error') or {}).get('message', ''))[:300]}"
                if durum not in TEKRAR_DURUMLARI:
                    break
            if deneme < DENEME_SAYISI - 1:
                sure = _bekleme_suresi(deneme, yanit)
                if sure > EN_UZUN_BEKLEME:
                    raise RuntimeError(f"Gemini kotası doldu [{_kota_bilgisi(yanit)}], sunucu {sure} sn sonra "
                                       f"yeniden denemeyi istiyor ({son_hata}).")
                self._bekle(sure)
        raise RuntimeError(f"Gemini çağrısı başarısız ({son_hata}).")

    def uret(self, istem: str, sema: dict | None = None) -> tuple[str, dict]:
        """Metin üretir; şema verilirse yanıt JSON olarak istenir. (metin, kullanım) döner."""
        ayar = {"temperature": 0, "seed": 42}
        if sema is not None:
            ayar.update(responseMimeType="application/json", responseSchema=sema)
        yanit = self._istek(f"/v1beta/models/{URETIM_MODELI}:generateContent",
                            {"contents": [{"role": "user", "parts": [{"text": istem}]}], "generationConfig": ayar})
        try:
            aday = yanit["candidates"][0]
            metin = "".join(p.get("text", "") for p in aday["content"]["parts"] if not p.get("thought"))
        except (KeyError, IndexError, TypeError) as hata:
            raise RuntimeError(f"Gemini yanıtında metin yok: {str(yanit)[:300]}") from hata
        kullanim = dict(yanit.get("usageMetadata") or {})
        kullanim["modelVersion"] = yanit.get("modelVersion", URETIM_MODELI)
        kullanim["finishReason"] = aday.get("finishReason")
        return metin, kullanim

    def gom(self, metinler: list[str]) -> list[list[float]]:
        """Her metnin embedding vektörünü sırayla döndürür (model toplu çağrıyı desteklemiyor)."""
        vektorler = []
        for metin in metinler:
            yanit = self._istek(f"/v1beta/models/{EMBEDDING_MODELI}:embedContent",
                                {"content": {"parts": [{"text": metin}]}})
            gomme = yanit.get("embedding") or (yanit.get("embeddings") or [{}])[0]
            if not gomme.get("values"):
                raise RuntimeError("Embedding yanıtında vektör yok.")
            vektorler.append(gomme["values"])
        return vektorler
