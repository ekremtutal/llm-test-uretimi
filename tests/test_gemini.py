"""Gemini istemcisinin ağsız testleri: HTTP katmanı sahte fonksiyonla verilir."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from gemini import EMBEDDING_MODELI, URETIM_MODELI, Istemci, anahtar_oku


def metin_yaniti(metin, surum="gemini-test-surum"):
    return 200, {"candidates": [{"content": {"parts": [{"text": metin}]}, "finishReason": "STOP"}],
                 "usageMetadata": {"totalTokenCount": 7}, "modelVersion": surum}


class Kaydedici:
    """Gönderilen istekleri sırayla saklar ve hazır yanıtları döndürür."""

    def __init__(self, *yanitlar):
        self.yanitlar = list(yanitlar)
        self.istekler = []

    def __call__(self, yol, govde):
        self.istekler.append((yol, govde))
        yanit = self.yanitlar.pop(0)
        if isinstance(yanit, BaseException):
            raise yanit
        return yanit


class AnahtarTesti(unittest.TestCase):
    def test_anahtar_ortamdan(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(anahtar_oku(Path(d), {"GEMINI_API_KEY": "ortam-degeri"}), "ortam-degeri")

    def test_anahtar_env_dosyasindan(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / ".env").write_text("# yorum\nGEMINI_API_KEY= dosya-degeri \n", encoding="utf-8")
            self.assertEqual(anahtar_oku(Path(d), {}), "dosya-degeri")

    def test_anahtar_yoksa_acik_hata(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / ".env").write_text("GEMINI_API_KEY=\n", encoding="utf-8")
            with self.assertRaises(ValueError) as hata:
                anahtar_oku(Path(d), {})
            self.assertIn("GEMINI_API_KEY", str(hata.exception))


class UretimTesti(unittest.TestCase):
    def test_uret_istek_govdesi(self):
        gonder = Kaydedici(metin_yaniti('{"a": 1}'))
        metin, kullanim = Istemci("k", gonder=gonder, bekle=lambda s: None).uret("Merhaba", {"type": "object"})
        yol, govde = gonder.istekler[0]
        self.assertEqual(yol, f"/v1beta/models/{URETIM_MODELI}:generateContent")
        ayar = govde["generationConfig"]
        self.assertEqual((ayar["temperature"], ayar["seed"]), (0, 42))
        self.assertEqual(ayar["responseMimeType"], "application/json")
        self.assertEqual(ayar["responseSchema"], {"type": "object"})
        self.assertEqual(govde["contents"][0]["parts"][0]["text"], "Merhaba")
        self.assertEqual(metin, '{"a": 1}')
        self.assertEqual(kullanim["totalTokenCount"], 7)
        self.assertEqual(kullanim["modelVersion"], "gemini-test-surum")

    def test_semasiz_uretimde_json_istenmez(self):
        gonder = Kaydedici(metin_yaniti("düz"))
        Istemci("k", gonder=gonder, bekle=lambda s: None).uret("x")
        self.assertNotIn("responseSchema", gonder.istekler[0][1]["generationConfig"])

    def test_429_sonra_basari(self):
        beklemeler = []
        gonder = Kaydedici((429, {"error": {"message": "kota"}}), metin_yaniti("tamam"))
        metin, _ = Istemci("k", gonder=gonder, bekle=beklemeler.append).uret("x")
        self.assertEqual(metin, "tamam")
        self.assertEqual(beklemeler, [2])

    def test_429_sunucunun_bildirdigi_sure_kadar_bekler(self):
        beklemeler = []
        kota = {"error": {"message": "kota", "details": [
            {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "37s"}]}}
        gonder = Kaydedici((429, kota), metin_yaniti("tamam"))
        Istemci("k", gonder=gonder, bekle=beklemeler.append).uret("x")
        self.assertEqual(beklemeler, [38])

    def test_gunluk_kota_uzun_bekleme_yerine_hemen_hata(self):
        # Ücretsiz katmanda günlük kota dolunca sunucu saatler sonrasını bildirir
        # (2026-12-20 gerçek yanıt: "29606s"). Saatlerce sessizce beklemek yerine durulur.
        beklemeler = []
        kota = {"error": {"message": "Generate content requests per day limit exceeded", "details": [
            {"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [
                {"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier",
                 "quotaDimensions": {"model": "gemini-3.6-flash"}, "quotaValue": "20"}]},
            {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "29606s"}]}}
        gonder = Kaydedici((429, kota))
        with self.assertRaises(RuntimeError) as hata:
            Istemci("k", gonder=gonder, bekle=beklemeler.append).uret("x")
        self.assertEqual(beklemeler, [])
        self.assertEqual(len(gonder.istekler), 1)
        self.assertIn("per day", str(hata.exception))
        self.assertIn("29607 sn", str(hata.exception))
        # Mesaj 300 karakterde kesilse de hangi kotanın hangi modelde dolduğu görünmeli.
        self.assertIn("GenerateRequestsPerDayPerProjectPerModel-FreeTier gemini-3.6-flash sınır 20",
                      str(hata.exception))

    def test_zaman_asimi_sonra_basari(self):
        gonder = Kaydedici(TimeoutError("zaman aşımı"), metin_yaniti("tamam"))
        metin, _ = Istemci("k", gonder=gonder, bekle=lambda s: None).uret("x")
        self.assertEqual(metin, "tamam")

    def test_surekli_429_hata(self):
        beklemeler = []
        gonder = Kaydedici(*[(429, {"error": {"message": "kota"}})] * 5)
        with self.assertRaises(RuntimeError) as hata:
            Istemci("k", gonder=gonder, bekle=beklemeler.append).uret("x")
        self.assertIn("429", str(hata.exception))
        self.assertEqual(beklemeler, [2, 4, 8, 16])

    def test_400_hemen_hata(self):
        gonder = Kaydedici((400, {"error": {"message": "bozuk istek"}}))
        with self.assertRaises(RuntimeError) as hata:
            Istemci("k", gonder=gonder, bekle=lambda s: None).uret("x")
        self.assertIn("bozuk istek", str(hata.exception))
        self.assertEqual(len(gonder.istekler), 1)


class BaslikTesti(unittest.TestCase):
    def test_gercek_anahtar_basliga_eklenir(self):
        self.assertEqual(Istemci("gizli").basliklar()["x-goog-api-key"], "gizli")

    def test_proxy_degerinde_anahtar_basligi_gonderilmez(self):
        # Bulut oturumunda anahtarı ağ proxy'si ekler; program başlık göndermemelidir.
        self.assertNotIn("x-goog-api-key", Istemci("proxy").basliklar())


class EmbeddingTesti(unittest.TestCase):
    def test_gom_her_metin_icin_cagri(self):
        gonder = Kaydedici(*[(200, {"embedding": {"values": [float(i), 1.0]}}) for i in range(3)])
        vektorler = Istemci("k", gonder=gonder, bekle=lambda s: None).gom(["a", "b", "c"])
        self.assertEqual(vektorler, [[0.0, 1.0], [1.0, 1.0], [2.0, 1.0]])
        self.assertEqual(gonder.istekler[1][0], f"/v1beta/models/{EMBEDDING_MODELI}:embedContent")
        self.assertEqual(gonder.istekler[1][1]["content"]["parts"][0]["text"], "b")


if __name__ == "__main__":
    unittest.main()
