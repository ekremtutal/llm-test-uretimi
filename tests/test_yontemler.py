"""Makaledeki yöntemlerin sahte Gemini istemcisiyle testleri."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from yontemler import Kayit, calistir


def testler(*aciklamalar):
    return json.dumps({"testler": [{"aciklama": a} for a in aciklamalar]})


class SahteIstemci:
    """İstem içeriğine göre yanıt seçer ve çağrıları sayar."""

    def __init__(self, teknikler=("Equivalence Partitioning", "Boundary Value Analysis", "State Transition Testing"),
                 bozuk_ilk=False):
        self.teknikler = list(teknikler)
        self.istemler = []
        self.bozuk_ilk = bozuk_ilk

    def uret(self, istem, sema=None):
        self.istemler.append(istem)
        kullanim = {"totalTokenCount": 10, "modelVersion": "sahte"}
        if self.bozuk_ilk and len(self.istemler) == 1:
            return '{"testler": [', kullanim
        if "candidate test design techniques" in istem:
            return json.dumps({"teknikler": self.teknikler + [self.teknikler[0]]}), kullanim
        if "combinations of the functions" in istem:
            return testler("Verify combination of add and delete."), kullanim
        for teknik in self.teknikler:
            if f"the {teknik} technique" in istem:
                return testler(f"Verify by {teknik}."), kullanim
        return testler("Verify that a bookmark can be added.", "Verify that a bookmark can be deleted."), kullanim


class YontemTesti(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        self.klasor = Path(self.gecici.name) / "kosu"

    def tearDown(self):
        self.gecici.cleanup()

    def test_zero_shot_tek_cagri(self):
        istemci = SahteIstemci()
        sonuc = calistir("zero_shot", "Users can add bookmarks.", istemci, Kayit(self.klasor))
        self.assertEqual(len(istemci.istemler), 1)
        self.assertIn("Users can add bookmarks.", istemci.istemler[0])
        self.assertEqual([t["kaynak"] for t in sonuc], ["zero_shot", "zero_shot"])

    def test_ghl_teknik_basina_cagri(self):
        istemci = SahteIstemci()
        sonuc = calistir("ghl", "Req", istemci, Kayit(self.klasor))
        # 1 teknik çıkarımı + yinelenen ad atıldıktan sonra 3 teknik
        self.assertEqual(len(istemci.istemler), 4)
        self.assertEqual([t["kaynak"] for t in sonuc],
                         ["Equivalence Partitioning", "Boundary Value Analysis", "State Transition Testing"])

    def test_ghl_f_fonksiyon_testlerini_ekler(self):
        istemci = SahteIstemci()
        sonuc = calistir("ghl_f", "Req", istemci, Kayit(self.klasor))
        self.assertEqual(len(istemci.istemler), 5)
        self.assertEqual(sonuc[-1], {"aciklama": "Verify combination of add and delete.", "kaynak": "fonksiyon"})

    def test_onbellekten_okur_modeli_cagirmaz(self):
        calistir("ghl", "Req", SahteIstemci(), Kayit(self.klasor))
        ikinci = SahteIstemci()
        sonuc = calistir("ghl", "Req", ikinci, Kayit(self.klasor))
        self.assertEqual(ikinci.istemler, [])
        self.assertEqual(len(sonuc), 3)
        oturum = json.loads((self.klasor / "oturum.json").read_text(encoding="utf-8"))
        self.assertEqual(len(oturum["cagrilar"]), 4)

    def test_istem_degistiyse_onbellek_kullanilmaz(self):
        calistir("zero_shot", "Req A", SahteIstemci(), Kayit(self.klasor))
        with self.assertRaises(ValueError):
            calistir("zero_shot", "Req B", SahteIstemci(), Kayit(self.klasor))

    def test_bozuk_json_bir_kez_tekrar(self):
        istemci = SahteIstemci(bozuk_ilk=True)
        sonuc = calistir("zero_shot", "Req", istemci, Kayit(self.klasor))
        self.assertEqual(len(istemci.istemler), 2)
        self.assertEqual(len(sonuc), 2)
        self.assertTrue((self.klasor / "zero_shot-2-yanit.txt").is_file())

    def test_bozuk_json_iki_kez_hata(self):
        class HepBozuk(SahteIstemci):
            def uret(self, istem, sema=None):
                self.istemler.append(istem)
                return "bozuk", {}
        with self.assertRaises(ValueError) as hata:
            calistir("zero_shot", "Req", HepBozuk(), Kayit(self.klasor))
        self.assertIn("JSON", str(hata.exception))

    def test_bilinmeyen_yontem(self):
        with self.assertRaises(ValueError):
            calistir("rag", "Req", SahteIstemci(), Kayit(self.klasor))


class YavasIstemci(SahteIstemci):
    """Her çağrı 0,2 sn sürer; aynı anda kaç çağrı yapıldığını ölçer."""

    def __init__(self, *a, **k):
        import threading
        super().__init__(*a, **k)
        self._kilit, self.anlik, self.en_cok = threading.Lock(), 0, 0

    def uret(self, istem, sema=None):
        import time
        with self._kilit:
            self.anlik += 1
            self.en_cok = max(self.en_cok, self.anlik)
        time.sleep(0.2)
        try:
            with self._kilit:
                return super().uret(istem, sema)
        finally:
            with self._kilit:
                self.anlik -= 1


class ParalelTesti(unittest.TestCase):
    def test_teknik_cagrilari_paralel_sira_korunur(self):
        teknikler = [f"Teknik {i}" for i in range(8)]
        with tempfile.TemporaryDirectory() as d:
            istemci = YavasIstemci(teknikler=teknikler)
            sonuc = calistir("ghl", "Gereksinim", istemci, Kayit(Path(d)))
            self.assertGreater(istemci.en_cok, 1)
            self.assertEqual([t["kaynak"] for t in sonuc], teknikler)
            oturum = json.loads((Path(d) / "oturum.json").read_text(encoding="utf-8"))
            self.assertEqual(len(oturum["cagrilar"]), 9)


class ParalelHataTesti(unittest.TestCase):
    def test_ilk_hatada_bekleyen_cagrilar_baslatilmaz(self):
        # Kota hatası gibi bir hata çıkınca sıradaki çağrılar boşuna yapılmamalı
        import time
        import yontemler
        baslayan = []

        def islev(i):
            baslayan.append(i)
            if i == 0:
                raise RuntimeError("kota doldu")
            time.sleep(0.2)
            return i

        with self.assertRaises(RuntimeError):
            yontemler.paralel(islev, list(range(20)))
        self.assertLess(len(baslayan), 20)

    def test_hata_yoksa_sira_korunur(self):
        import yontemler
        self.assertEqual(yontemler.paralel(lambda i: i * 2, list(range(10))), [i * 2 for i in range(10)])


if __name__ == "__main__":
    unittest.main()
