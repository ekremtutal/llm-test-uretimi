from pathlib import Path
import json
import tempfile
import unittest

from app.arayuz import gemini_sayfasi, gereksinimleri_oku, sayfa, sonuc_oku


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


    def gemini_ozeti_yaz(self):
        olcu = {"A": 21, "B": 4, "C": 2, "D": 3, "precision": 0.75, "recall": 0.095, "f1": 0.17,
                "saniye": 12.0, "cagri": 5, "token": 900}
        yontem = {"kosu_sayisi": 1, "ortalama": olcu, "sapma": {k: 0.0 for k in olcu}}
        self.veri_yaz("deney/gemini/ozet.json", {"tarih": "2026-12-20", "uretim_modeli": "m", "embedding_modeli": "e",
                                                 "esik": 0.7, "truth_sayisi": 21, "hatalar": [],
                                                 "yontemler": {"ghl_f": yontem, "ghl_plus": yontem}})
        self.veri_yaz("deney/gemini/testler-ghl_plus-1.json", [{"aciklama": "Verify <b>add</b>.", "kaynak": "Equivalence Partitioning"}])
        self.veri_yaz("deney/gemini/kosu-ghl_plus-1/eleme.json", {
            "tekrarlar": [], "dayanak_kararlari": [{"no": 1, "dayanak": False, "gerekce": "Uydurma sınır", "test": 1}]})
        self.veri_yaz("deney/gemini/testler-ghl_f-1.json", [
            {"aciklama": "Verify <b>add</b>.", "kaynak": "Equivalence Partitioning"},
            {"aciklama": "Verify a 100 item limit.", "kaynak": "Boundary Value Analysis"}])

    def test_gemini_deney_sayfasi(self):
        self.gemini_ozeti_yaz()
        html = gemini_sayfasi(self.root, "ghl_plus")
        self.assertIn("GHL+", html)
        self.assertIn("Precision", html)
        self.assertIn("0.750", html)
        self.assertIn("Verify &lt;b&gt;add&lt;/b&gt;.", html)
        self.assertNotIn("<b>add</b>", html)
        self.assertIn("Verify a 100 item limit.", html)
        self.assertIn("Uydurma sınır", html)

    def test_claude_deneyi_varsa_o_gosterilir(self):
        self.gemini_ozeti_yaz()
        ozet = json.loads((self.root / "deney/gemini/ozet.json").read_text(encoding="utf-8"))
        ozet["uretim_modeli"] = "claude-haiku"
        self.veri_yaz("deney/claude/ozet.json", ozet)
        self.veri_yaz("deney/claude/testler-ghl_f-1.json", [{"aciklama": "Verify claude test.", "kaynak": "fonksiyon"}])
        html = gemini_sayfasi(self.root, "ghl_f")
        self.assertIn("claude-haiku", html)
        self.assertIn("Verify claude test.", html)
        self.assertNotIn("Verify a 100 item limit.", html)

    def test_gemini_deney_yoksa_mesaj(self):
        self.assertIn("Deney henüz çalıştırılmadı", gemini_sayfasi(self.root, None))

    def test_gemini_bilinmeyen_yontem_ilk_yonteme_duser(self):
        self.gemini_ozeti_yaz()
        self.assertIn("GHL-F", gemini_sayfasi(self.root, "../../etc"))


if __name__ == "__main__":
    unittest.main()
