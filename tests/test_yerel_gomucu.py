from pathlib import Path
import math
import sys
import unittest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))

try:
    import numpy as np
except ImportError:  # numpy yalnız deney için gerekir
    np = None

MODEL_KLASORU = KOK / "modeller" / "all-mpnet-base-v2"


@unittest.skipIf(np is None, "numpy kurulu değil")
class HavuzlamaTesti(unittest.TestCase):
    def test_maskeli_ortalama_ve_birim_uzunluk(self):
        from yerel_gomucu import ortalama_havuzla
        cikti = np.array([[[1.0, 0.0], [3.0, 0.0], [100.0, 100.0]]])  # 3. belirteç dolgu
        maske = np.array([[1, 1, 0]])
        sonuc = ortalama_havuzla(cikti, maske)
        self.assertEqual(sonuc.shape, (1, 2))
        self.assertAlmostEqual(float(sonuc[0, 0]), 1.0)  # (2, 0) normalleşince (1, 0)
        self.assertAlmostEqual(float(sonuc[0, 1]), 0.0)

    def test_her_satir_birim_uzunlukta(self):
        from yerel_gomucu import ortalama_havuzla
        cikti = np.array([[[3.0, 4.0]], [[0.5, 0.5]]])
        sonuc = ortalama_havuzla(cikti, np.ones((2, 1)))
        for satir in sonuc:
            self.assertAlmostEqual(math.hypot(*satir), 1.0)


@unittest.skipUnless(np is not None and (MODEL_KLASORU / "model.onnx").is_file(), "yerel model indirilmemiş")
class GercekModelTesti(unittest.TestCase):
    def test_anlamca_yakin_cumleler_daha_benzer(self):
        from olcum import kosinus
        from yerel_gomucu import YerelGomucu
        a, b, c = YerelGomucu(MODEL_KLASORU).gom([
            "Verify that a bookmark can be added to the toolbar.",
            "Check that the user is able to add a bookmark to the bookmarks toolbar.",
            "The printer runs out of paper during a long print job."])
        self.assertEqual(len(a), 768)
        self.assertGreater(kosinus(a, b), kosinus(a, c) + 0.3)


if __name__ == "__main__":
    unittest.main()
