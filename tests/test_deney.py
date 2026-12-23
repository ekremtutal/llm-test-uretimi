"""Deney koşucusunun sahte istemciyle uçtan uca testi."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
from deney import YONTEMLER, deney_calistir


class SahteGemini:
    """Üretim için sabit yanıtlar, embedding için metinden türetilen vektörler verir."""

    def __init__(self, bozuk_zero_shot=False):
        self.uretim, self.gomme, self.bozuk_zero_shot = 0, 0, bozuk_zero_shot

    def uret(self, istem, sema=None):
        self.uretim += 1
        kullanim = {"totalTokenCount": 5, "modelVersion": "sahte-1"}
        if "candidate test design techniques" in istem:
            return json.dumps({"teknikler": ["Equivalence Partitioning", "Decision Table Testing"]}), kullanim
        if "grounded in the requirements" in istem:
            satirlar = [s for s in istem.splitlines() if s[:1].isdigit() and ". " in s]
            return json.dumps({"kararlar": [{"no": int(s.split(".")[0]), "dayanak": "crash" not in s,
                                             "gerekce": "g"} for s in satirlar]}), kullanim
        if self.bozuk_zero_shot and "You are software testing expert" in istem:
            return "bozuk", kullanim
        return json.dumps({"testler": [{"aciklama": "Verify that a bookmark is added."},
                                       {"aciklama": "Verify that a bookmark is added."},
                                       {"aciklama": "Verify that the browser does not crash."}]}), kullanim

    def gom(self, metinler):
        self.gomme += len(metinler)
        return [[(b - 127.5) / 127.5 for b in hashlib.sha256(m.encode()).digest()[:16]] for m in metinler]


class DeneyTesti(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        kok = Path(self.gecici.name)
        self.veri, self.cikti = kok / "veri", kok / "cikti"
        self.veri.mkdir()
        (self.veri / "gereksinim.txt").write_text("Users can add bookmarks.\n", encoding="utf-8")
        (self.veri / "truth.json").write_text(json.dumps({"testler": [
            {"ad": "add", "ozellik": "Add", "aciklama": "Verify that a bookmark is added."},
            {"ad": "del", "ozellik": "Delete", "aciklama": "Verify that bookmarks are deleted."}]}), encoding="utf-8")

    def tearDown(self):
        self.gecici.cleanup()

    def test_uctan_uca_sahte_istemci(self):
        istemci = SahteGemini()
        ozet = deney_calistir(self.cikti, 2, istemci, self.veri)
        self.assertEqual(set(ozet["yontemler"]), set(YONTEMLER))
        for yontem in YONTEMLER:
            ortalama = ozet["yontemler"][yontem]["ortalama"]
            for olcu in ("precision", "recall", "f1"):
                self.assertIn(olcu, ortalama)
        # Aynı truth ile birebir aynı cümle eşleşir: zero-shot recall 1/2
        self.assertAlmostEqual(ozet["yontemler"]["zero_shot"]["ortalama"]["recall"], 0.5)
        # Tekilleştirme yinelenen cümleyi atar, dayanak kontrolü 'crash' testini atar
        self.assertLess(ozet["yontemler"]["ghl_plus"]["ortalama"]["B"], ozet["yontemler"]["ghl_f"]["ortalama"]["B"])
        self.assertEqual(ozet["yontemler"]["ghl_plus"]["ortalama"]["precision"], 1.0)
        for dosya in ("ozet.json", "ozet.md", "esik_egrisi.csv", "esik_civari.md"):
            self.assertTrue((self.cikti / dosya).is_file(), dosya)
        with open(self.cikti / "esik_egrisi.csv", encoding="utf-8") as f:
            satirlar = list(csv.DictReader(f))
        self.assertEqual(len(satirlar), len(YONTEMLER) * 5)

    def test_ozet_istemcinin_model_adini_yazar(self):
        istemci = SahteGemini()
        istemci.model_adi = "claude-haiku"
        ozet = deney_calistir(self.cikti, 1, istemci, self.veri)
        self.assertEqual(ozet["uretim_modeli"], "claude-haiku")
        self.assertIn("claude-haiku", (self.cikti / "ozet.md").read_text(encoding="utf-8"))

    def test_her_embedding_modeli_kendi_onbellegini_kullanir(self):
        istemci = SahteGemini()
        istemci.gom_modeli = "yerel-model"
        ozet = deney_calistir(self.cikti, 1, istemci, self.veri)
        self.assertEqual(ozet["embedding_modeli"], "yerel-model")
        self.assertTrue((self.cikti / "vektorler-yerel-model.json").is_file())
        self.assertFalse((self.cikti / "vektorler.json").exists())

    def test_ikinci_calistirma_onbellekten(self):
        deney_calistir(self.cikti, 2, SahteGemini(), self.veri)
        ikinci = SahteGemini()
        deney_calistir(self.cikti, 2, ikinci, self.veri)
        self.assertEqual((ikinci.uretim, ikinci.gomme), (0, 0))

    def test_ghl_f_ghl_cagrilarini_yeniden_kullanir(self):
        istemci = SahteGemini()
        deney_calistir(self.cikti, 1, istemci, self.veri)
        oturum = json.loads((self.cikti / "kosu-ghl-1" / "oturum.json").read_text(encoding="utf-8"))
        adlar = [c["ad"] for c in oturum["cagrilar"]]
        self.assertEqual(adlar.count("ghl-adim1"), 1)
        self.assertIn("ghl-f", adlar)

    def test_bozuk_json_kosuyu_hatali_isaretler_digerleri_surer(self):
        ozet = deney_calistir(self.cikti, 1, SahteGemini(bozuk_zero_shot=True), self.veri)
        self.assertEqual(len(ozet["hatalar"]), 1)
        self.assertEqual(ozet["hatalar"][0]["yontem"], "zero_shot")
        self.assertNotIn("zero_shot", ozet["yontemler"])
        self.assertIn("ghl_plus", ozet["yontemler"])


class CagriOzetiTesti(unittest.TestCase):
    def test_claude_kullanim_bilgisinden_token_sayar(self):
        from deney import _cagri_ozeti
        kullanim = {"input_tokens": 2, "cache_creation_input_tokens": 100, "cache_read_input_tokens": 30,
                    "output_tokens": 50, "modelVersion": "claude-haiku-5-5"}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "oturum.json").write_text(json.dumps({"cagrilar": [
                {"ad": "a", "saniye": 1.5, "kullanim": kullanim},
                {"ad": "b", "saniye": 2.0, "kullanim": {"totalTokenCount": 7, "modelVersion": "gemini"}}]}), encoding="utf-8")
            ozet = _cagri_ozeti(Path(d), lambda ad: True)
        self.assertEqual(ozet["token"], 182 + 7)
        self.assertEqual(ozet["cagri"], 2)


if __name__ == "__main__":
    unittest.main()
