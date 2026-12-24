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



def _referans_tekillestir(vektorler, esik):
    """Hızlandırmadan önceki saf Python tanımı: sonuçlar bununla aynı kalmalı."""
    from olcum import kosinus
    korunan, elenen = [], []
    for i, v in enumerate(vektorler):
        en_iyi = max(((kosinus(v, vektorler[j]), j) for j in korunan), default=(-1.0, None))
        if en_iyi[0] >= esik:
            elenen.append({"elenen": i, "benzer": en_iyi[1], "skor": round(en_iyi[0], 4)})
        else:
            korunan.append(i)
    return korunan, elenen


class HizliTekillestirmeTesti(unittest.TestCase):
    def _vektorler(self, adet, boyut, tohum=7):
        import random
        r = random.Random(tohum)
        temel = [[r.gauss(0, 1) for _ in range(boyut)] for _ in range(max(1, adet // 3))]
        # Her temel vektörün etrafında gürültülü kopyalar: gerçek tekrarlara benzer
        return [[x + r.gauss(0, 0.25) for x in temel[i % len(temel)]] for i in range(adet)]

    def test_sonuc_referansla_ayni(self):
        vek = self._vektorler(150, 24)
        testler = [{"aciklama": str(i)} for i in range(len(vek))]
        korunan, elenen = anlamsal_tekillestir(testler, vek, 0.9)
        r_korunan, r_elenen = _referans_tekillestir(vek, 0.9)
        self.assertEqual(korunan, r_korunan)
        self.assertEqual([(e["elenen"], e["benzer"]) for e in elenen], [(e["elenen"], e["benzer"]) for e in r_elenen])
        for e, r in zip(elenen, r_elenen):
            self.assertAlmostEqual(e["skor"], r["skor"], places=3)

    def test_binlerce_test_hizli(self):
        import time
        vek = self._vektorler(3000, 64)
        bas = time.monotonic()
        anlamsal_tekillestir([{"aciklama": str(i)} for i in range(len(vek))], vek, 0.9)
        self.assertLess(time.monotonic() - bas, 10)

    def test_benzerlik_matrisi_hizli_ve_dogru(self):
        import time
        from olcum import benzerlik_matrisi, kosinus
        vek = self._vektorler(4000, 768)
        truth = vek[:21]
        bas = time.monotonic()
        m = benzerlik_matrisi(vek, truth)
        self.assertLess(time.monotonic() - bas, 5)
        self.assertAlmostEqual(m[37][5], kosinus(vek[37], truth[5]), places=5)



class ParalelDayanakTesti(unittest.TestCase):
    def test_gruplar_paralel_kararlar_dogru_siralanir(self):
        import threading
        import time

        class YavasHakem(Hakem):
            def __init__(self):
                super().__init__()
                self.kilit, self.anlik, self.en_cok = threading.Lock(), 0, 0

            def uret(self, istem, sema=None):
                with self.kilit:
                    self.anlik += 1
                    self.en_cok = max(self.en_cok, self.anlik)
                time.sleep(0.2)
                try:
                    with self.kilit:
                        return super().uret(istem, sema)
                finally:
                    with self.kilit:
                        self.anlik -= 1

        testler = [t(f"Verify invented thing {i}." if i % 7 == 0 else f"Verify feature {i}.") for i in range(65)]
        hakem = YavasHakem()
        with tempfile.TemporaryDirectory() as d:
            korunan, kararlar = dayanak_kontrol(testler, "Gereksinim", hakem, Kayit(Path(d)))
        self.assertGreater(hakem.en_cok, 1)
        self.assertEqual(korunan, [i for i in range(65) if i % 7 != 0])
        self.assertEqual(len(kararlar), 65)


if __name__ == "__main__":
    unittest.main()
