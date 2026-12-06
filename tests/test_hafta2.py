from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import json

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from hafta2 import uret, tekillestir, ozel_girdi
from app.arayuz import sonuc_oku

class HaftaIki(unittest.TestCase):
    def test_iki_teknik_ayri_cagri_ve_hata_sonrasi_koruma(self):
        test={"on_kosul":"Sayfa açık","islem":"Kaydet","beklenen_sonuc":"Menüde görünür"}
        secim=({"teknikler":["Kullanım senaryosu testi","Durum geçişi testi"]},{})
        yanit=({"testler":[test]}, {})
        with tempfile.TemporaryDirectory() as d:
            req={"id":"BM-01","metin":"Bir sayfa kaydedilebilir."}
            kok=Path(d)
            with patch("hafta2.model_cagir",side_effect=[(json.dumps(x),u) for x,u in (secim,yanit,yanit)]) as m:
                sonuc=uret(kok,req,"ghl")
                self.assertEqual(m.call_count,3)
                self.assertIn("Durum geçişi testi",m.call_args.args[0])
            self.assertEqual(len(tekillestir(sonuc["testler"])[1]),1)
            self.assertIsNone(sonuc_oku(kok,"BM-01"))
            with patch("hafta2.model_cagir",return_value=("{}",{})),self.assertRaises(KeyError):
                uret(kok,req,"ghl")
            self.assertEqual(sonuc_oku(kok,"BM-01",yontem="ghl"),sonuc)

    def test_karsi_sonuclar_ayri_kalir(self):
        a={"on_kosul":"İstek","islem":"Kaydet","beklenen_sonuc":"Kabul","test_id":"T1"}
        b=dict(a,beklenen_sonuc="Ret",test_id="T2")
        c=dict(a,beklenen_sonuc="kabul.",test_id="T3")
        self.assertEqual(tekillestir([a,b,c]),([a,b],[{"elenen":"T3","korunan":"T1"}]))
        with self.assertRaises(ValueError):
            ozel_girdi(" ")
        self.assertNotEqual(ozel_girdi("Bir")["id"],ozel_girdi("İki")["id"])
