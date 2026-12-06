import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

PROJE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJE / "src"))
import uret


class UretimTesti(unittest.TestCase):
    def setUp(self):
        gecici = TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name)
        (self.kok / "data").mkdir()
        (self.kok / "prompts").mkdir()
        (self.kok / "prompts/zero_shot.txt").write_text("Gereksinim: {{GEREKSINIM}}", encoding="utf-8")
        kayitlar = [{"id": "BM-01", "metin": "Örnek A"}, {"id": "BM-02", "metin": "Gizli B"}]
        (self.kok / "data/gereksinimler.json").write_text(uret.json_metni(kayitlar), encoding="utf-8")
        self.sonuc = {"gereksinim_id": "BM-01", "yontem": "zero_shot", "testler": [
            {"test_id": "BM-01-T01", "on_kosul": "Önkoşul", "islem": "İşlem", "beklenen_sonuc": "Sonuç"}]}
        self.istem = self.kok / "dis-istem.txt"
        self.ham = self.kok / "dis-yanit.json"
        self.uret("--istem-yaz", self.istem)
        self.ham.write_text(uret.json_metni(self.sonuc), encoding="utf-8")

    def uret(self, *argumanlar):
        return uret.calistir(uret.ayarlar(["BM-01", *map(str, argumanlar)]), self.kok)

    def aktar(self):
        return self.uret("--saglayici", "dosya", "--model", "birim testi", "--yanit-dosyasi", self.ham,
                         "--kullanilan-istem", self.istem)

    def test_istem_sadece_secilen_girdiyi_icerir(self):
        icerik = self.istem.read_text(encoding="utf-8")
        self.assertIn("Örnek A", icerik)
        self.assertNotIn("Gizli B", icerik)
        self.assertFalse((self.kok / "runs").exists())
        with self.assertRaisesRegex(ValueError, "bulunan: 0"):
            uret.istem_hazirla("BM-99", self.kok)

    def test_dosya_dogrulama_ve_basarisiz_deneme_arsivi(self):
        yol = self.aktar()
        self.assertEqual(json.loads(yol.read_text(encoding="utf-8")), self.sonuc)
        self.ham.write_text("geçersiz yanıt", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "geçerli JSON değil"):
            self.aktar()
        arsiv = yol.parent / "gecmis"
        bilgiler = [json.loads(p.read_text(encoding="utf-8")) for p in arsiv.glob("*/oturum.json")]
        self.assertCountEqual([b["durum"] for b in bilgiler], ["hata", "basarili"])
        self.assertTrue(all(b["saglayici"] == "dosya" and b["model"] == "birim testi" for b in bilgiler))
        self.assertEqual(json.loads(yol.read_text(encoding="utf-8")), self.sonuc)
        self.assertCountEqual([p.read_text(encoding="utf-8") for p in arsiv.glob("*/ham_yanit.txt")],
                              [uret.json_metni(self.sonuc), "geçersiz yanıt"])

    def test_farkli_donmus_istemi_reddeder(self):
        self.istem.write_text("Farklı istem", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "eşleşmiyor"):
            self.aktar()

    def test_model_yaniti_kimlik_tur_ve_alan_denetimi(self):
        for degisiklik in ({"gereksinim_id": "BM-03"}, {"yontem": "ghl"}, {"testler": []},
                           {"testler": ["abc"]}, {"testler": [{}]}):
            with self.subTest(degisiklik=degisiklik), self.assertRaises(ValueError):
                uret.sonucu_dogrula(uret.json_metni({**self.sonuc, **degisiklik}), "BM-01")

    def test_ollama_akisi(self):
        with patch.object(uret, "ollama_yaniti", return_value=(uret.json_metni(self.sonuc), "test-modeli")) as cagri:
            yol = self.uret("--saglayici", "ollama", "--model", "test-modeli")
        cagri.assert_called_once_with(self.istem.read_text(encoding="utf-8"), "test-modeli")
        self.assertTrue(yol.is_file())


if __name__ == "__main__":
    unittest.main()
