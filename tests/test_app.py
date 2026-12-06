from pathlib import Path
import json
import tempfile
import unittest

from app.arayuz import gereksinimleri_oku, sayfa, sonuc_oku


class ArayuzTesti(unittest.TestCase):
    def setUp(self):
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.root = Path(gecici.name)
        self.veri_yaz("data/gereksinimler.json", [
            {"id": i, "metin": f"{i} için gereksinim", "kaynak": "https://example.org"}
            for i in ("BM-01", "BM-02")
        ])
        self.ornek = {
            "gereksinim_id": "BM-01", "yontem": "elle_yazilmis_ornek",
            "testler": [{"test_id": "T01", "on_kosul": "Sayfa açık", "islem": "Kaydet",
                         "beklenen_sonuc": "Yer imi listede görünür"}],
        }
        self.veri_yaz("app/ornek_sonuc.json", self.ornek)

    def veri_yaz(self, dosya, icerik):
        yol = self.root / dosya
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(json.dumps(icerik, ensure_ascii=False), encoding="utf-8")

    def test_ornek_kendiliginden_model_sonucuna_donusmez(self):
        self.assertIsNone(sonuc_oku(self.root, "BM-01"))
        self.assertEqual(sonuc_oku(self.root, "BM-01", ornek=True), self.ornek)

    def test_baska_kimligin_sonucu_gosterilmez(self):
        self.veri_yaz("runs/BM-02/sonuc.json", self.ornek)
        with self.assertRaisesRegex(ValueError, "eşleşmiyor"):
            sonuc_oku(self.root, "BM-02")

    def test_beklenen_sonuc_eksikse_gosterilmez(self):
        del self.ornek["testler"][0]["beklenen_sonuc"]
        self.veri_yaz("runs/BM-01/sonuc.json", self.ornek)
        with self.assertRaisesRegex(ValueError, "eksik"):
            sonuc_oku(self.root, "BM-01")

    def test_html_secili_ciktiyi_ve_dosya_eksikligini_gosterir(self):
        req = gereksinimleri_oku(self.root)
        self.veri_yaz("runs/BM-01/sonuc.json", {**self.ornek, "yontem": "zero_shot"})
        html = sayfa(req, "BM-01", sonuc_oku(self.root, "BM-01"), False)
        self.assertIn("Yer imi listede görünür", html)
        self.assertIn("Doğrudan istem", html)
        html = sayfa(req, "BM-02", sonuc_oku(self.root, "BM-02"), False)
        self.assertIn("Bu gereksinim için henüz test üretilmedi.", html)
        self.assertNotIn("Yer imi listede görünür", html)


if __name__ == "__main__":
    unittest.main()
