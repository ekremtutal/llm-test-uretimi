"""GHL+ eleme adımının testleri."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from eleme import anlamsal_tekillestir, dayanak_kontrol, ghl_plus
from yontemler import Kayit


def t(metin):
    return {"aciklama": metin, "kaynak": "x"}


class Hakem:
    """Dayanak sorusuna sabit kararlar veren sahte istemci; 'invented' geçen testi reddeder."""

    def __init__(self, eksik_no=None):
        self.istemler, self.eksik_no = [], eksik_no

    def uret(self, istem, sema=None):
        self.istemler.append(istem)
        satirlar = [s for s in istem.splitlines() if s[:1].isdigit() and ". " in s]
        kararlar = []
        for satir in satirlar:
            no = int(satir.split(".")[0])
            if no != self.eksik_no:
                kararlar.append({"no": no, "dayanak": "invented" not in satir, "gerekce": f"gerekçe {no}"})
        return json.dumps({"kararlar": kararlar}), {}


class TekillestirmeTesti(unittest.TestCase):
    def test_tekillestir_esik_ustu_elenir(self):
        testler = [t("a"), t("b"), t("c")]
        vektorler = [[1.0, 0.0], [0.95, 0.312249], [0.8, 0.6]]  # b~a: 0.95, c~a: 0.80
        korunan, kayit = anlamsal_tekillestir(testler, vektorler, 0.90)
        self.assertEqual(korunan, [0, 2])
        self.assertEqual(kayit[0]["elenen"], 1)
        self.assertEqual(kayit[0]["benzer"], 0)
        self.assertAlmostEqual(kayit[0]["skor"], 0.95, places=3)


class DayanakTesti(unittest.TestCase):
    def test_dayanak_false_elenir_gerekce_kaydedilir(self):
        with tempfile.TemporaryDirectory() as d:
            testler = [t("Verify add."), t("Verify invented limit."), t("Verify delete.")]
            korunan, kararlar = dayanak_kontrol(testler, "Req", Hakem(), Kayit(Path(d)))
        self.assertEqual(korunan, [0, 2])
        self.assertEqual(kararlar[1], {"no": 2, "dayanak": False, "gerekce": "gerekçe 2"})

    def test_karari_eksik_test_korunur(self):
        with tempfile.TemporaryDirectory() as d:
            testler = [t("Verify add."), t("Verify delete.")]
            korunan, kararlar = dayanak_kontrol(testler, "Req", Hakem(eksik_no=2), Kayit(Path(d)))
        self.assertEqual(korunan, [0, 1])
        self.assertEqual(kararlar[1]["gerekce"], "karar yok (korundu)")

    def test_yirmilik_gruplar(self):
        with tempfile.TemporaryDirectory() as d:
            hakem = Hakem()
            korunan, _ = dayanak_kontrol([t(f"Verify {i}.") for i in range(45)], "Req", hakem, Kayit(Path(d)))
        self.assertEqual(len(hakem.istemler), 3)
        self.assertEqual(len(korunan), 45)


class GhlPlusTesti(unittest.TestCase):
    def test_ikisi_once_tekillestirir_sonra_dayanak_sorar(self):
        testler = [t("Verify add."), t("Verify add again."), t("Verify invented limit.")]
        vektorler = [[1.0, 0.0], [1.0, 0.0], [0.0, 1.0]]
        with tempfile.TemporaryDirectory() as d:
            hakem = Hakem()
            korunan = ghl_plus(testler, vektorler, "Req", hakem, Kayit(Path(d)), "ikisi")
            eleme = json.loads((Path(d) / "eleme.json").read_text(encoding="utf-8"))
        self.assertEqual(korunan, [0])
        self.assertNotIn("Verify add again.", hakem.istemler[0])
        self.assertEqual(eleme["mod"], "ikisi")

    def test_ikinci_gruptaki_karar_dogru_teste_baglanir(self):
        testler = [t(f"Verify {i}.") for i in range(25)]
        with tempfile.TemporaryDirectory() as d:
            ghl_plus(testler, [[1.0, 0.0]] * 25, "Req", Hakem(), Kayit(Path(d)), "dayanak")
            eleme = json.loads((Path(d) / "eleme.json").read_text(encoding="utf-8"))
        self.assertEqual([k["test"] for k in eleme["dayanak_kararlari"]], list(range(25)))

    def test_tekil_modu_model_cagirmaz(self):
        with tempfile.TemporaryDirectory() as d:
            hakem = Hakem()
            korunan = ghl_plus([t("a"), t("b")], [[1.0, 0.0], [1.0, 0.0]], "Req", hakem, Kayit(Path(d)), "tekil")
        self.assertEqual((korunan, hakem.istemler), ([0], []))

    def test_bilinmeyen_mod(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            ghl_plus([], [], "Req", Hakem(), Kayit(Path(d)), "hepsi")


if __name__ == "__main__":
    unittest.main()
