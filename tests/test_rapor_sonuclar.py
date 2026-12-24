"""Rapor sayılarını üreten betiğin, deney özetiyle tutarlılık denetimlerinin testleri."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "rapor"))
from sonuclar import YONTEMLER, kosulari_dogrula, vektor_yolu  # noqa: E402


def ozet(kosular, hatalar=()):
    return {"embedding_modeli": "all-mpnet-base-v2", "hatalar": list(hatalar),
            "yontemler": {y: {"kosular": [{"kosu": n} for n in kosular]} for y in YONTEMLER}}


class KosuDogrulamaTesti(unittest.TestCase):
    def test_ozetle_ayni_kosular_gecer(self):
        kosulari_dogrula(ozet([1, 2, 3]), [1, 2, 3])

    def test_ozette_olmayan_eski_kosu_reddedilir(self):
        # Diskte 3. koşunun eski dosyaları var ama son deney 3. koşuyu özetlemedi
        with self.assertRaises(SystemExit):
            kosulari_dogrula(ozet([1, 2]), [1, 2, 3])

    def test_hatali_kosu_varsa_reddedilir(self):
        with self.assertRaises(SystemExit):
            kosulari_dogrula(ozet([1, 2, 3], hatalar=[{"yontem": "ghl", "kosu": 2, "hata": "x"}]), [1, 2, 3])

    def test_ozet_yoksa_reddedilir(self):
        with self.assertRaises(SystemExit):
            kosulari_dogrula(None, [1])


class VektorYoluTesti(unittest.TestCase):
    def test_ozetteki_embedding_modelinin_dosyasi_secilir(self):
        with tempfile.TemporaryDirectory() as d:
            for ad in ("vektorler-gemini-embedding-2.json", "vektorler-all-mpnet-base-v2.json"):
                (Path(d) / ad).write_text("{}", encoding="utf-8")
            self.assertEqual(vektor_yolu(Path(d), ozet([1])).name, "vektorler-all-mpnet-base-v2.json")

    def test_dosya_yoksa_reddedilir(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(SystemExit):
            vektor_yolu(Path(d), ozet([1]))


if __name__ == "__main__":
    unittest.main()
