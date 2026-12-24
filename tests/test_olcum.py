"""Makaledeki ölçümün (kosinüs + eşik) testleri."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from olcum import degerlendir, kosinus


class OlcumTesti(unittest.TestCase):
    def test_kosinus_ayni_vektor_1(self):
        self.assertAlmostEqual(kosinus([3.0, 4.0], [3.0, 4.0]), 1.0)

    def test_kosinus_dik_0(self):
        self.assertAlmostEqual(kosinus([1.0, 0.0], [0.0, 2.0]), 0.0)

    def test_degerlendir_bilinen_ornek(self):
        truth = [[1.0, 0.0], [0.0, 1.0]]
        uretilen = [[1.0, 0.0], [0.9, 0.1], [-1.0, 0.0]]
        sonuc = degerlendir(uretilen, truth, 0.7)
        self.assertEqual((sonuc["A"], sonuc["B"], sonuc["C"], sonuc["D"]), (2, 3, 1, 2))
        self.assertAlmostEqual(sonuc["precision"], 2 / 3)
        self.assertAlmostEqual(sonuc["recall"], 0.5)
        self.assertAlmostEqual(sonuc["f1"], 2 * (2 / 3) * 0.5 / (2 / 3 + 0.5))
        self.assertFalse(sonuc["bos_cikti"])

    def test_esik_tam_sinirda_eslesir(self):
        # kosinüs tam eşiğe eşitse eşleşme sayılır (makale: "0.7 or higher")
        self.assertEqual(degerlendir([[0.7, 0.71414284]], [[1.0, 0.0]], 0.7)["C"], 1)

    def test_degerlendir_bos_cikti(self):
        sonuc = degerlendir([], [[1.0, 0.0]], 0.7)
        self.assertEqual((sonuc["precision"], sonuc["recall"], sonuc["f1"]), (0.0, 0.0, 0.0))
        self.assertTrue(sonuc["bos_cikti"])


if __name__ == "__main__":
    unittest.main()
