"""Mozilla ayıklayıcısının ağsız testleri (küçük HTML parçalarıyla)."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from mozilla_veri import gereksinim_metni, truth_ayikla

TABLO = """
<table border="1"><tr><th>Feature/Function</th><th>sub-feature<br>sub-function</th>
<th>Description</th><th>Test Case Name</th></tr>
<tr class="basic"><th colspan="4">Bookmarks Basic Functional Tests</th></tr>
<tr><td>Bookmarks</td><td>Delete Bookmark</td><td>Verify that bookmarks are properly deleted from
 bookmarks file.</td><td><a href='x'>delete-bookmark</a></td></tr>
<tr><td>Manage Bookmarks</td><td>Import bookmarks</td><td></td><td><a href='y'>import-bookmarks</a></td></tr>
<tr><td>Manage Bookmarks</td><td>Rename bookmark inline - not implemented</td><td>Change the name.</td>
<td><a href='z'>rename-bookmark</a></td></tr>
</table>"""

WIKI = """<html><body><div id="mw-navigation">Menü Gezinti</div>
<div id="mw-content-text"><div class="mw-parser-output"><h2><span class="mw-headline">Add</span>
<span class="mw-editsection">[<a href="#">edit</a>]</span></h2><p>User adds a &amp; bookmark.</p>
<script>var x=1;</script><ul><li>Second case</li></ul></div></div>
<div class="printfooter">Retrieved from</div><div id="footer">Alt bilgi</div></body></html>"""


class TruthTesti(unittest.TestCase):
    def test_aciklamali_satir_alinir(self):
        testler = truth_ayikla(TABLO)["testler"]
        self.assertEqual(testler, [{"ad": "delete-bookmark", "ozellik": "Delete Bookmark",
                                    "aciklama": "Verify that bookmarks are properly deleted from bookmarks file."}])

    def test_aciklamasiz_satir_dislanir(self):
        dislanan = truth_ayikla(TABLO)["dislanan"]
        self.assertIn({"ad": "import-bookmarks", "neden": "açıklama boş"}, dislanan)

    def test_not_implemented_dislanir(self):
        dislanan = truth_ayikla(TABLO)["dislanan"]
        self.assertIn({"ad": "rename-bookmark", "neden": "not implemented"}, dislanan)


class GereksinimTesti(unittest.TestCase):
    def test_gereksinim_menuyu_atar(self):
        metin = gereksinim_metni(WIKI)
        self.assertIn("User adds a & bookmark.", metin)
        self.assertIn("Second case", metin)
        for istenmeyen in ("Menü", "Alt bilgi", "Retrieved", "edit", "var x"):
            self.assertNotIn(istenmeyen, metin)

    def test_atlanan_bolumdeki_img_sonraki_metni_yutmaz(self):
        html = ('<div id="mw-content-text"><h2>Başlık<span class="mw-editsection">'
                '<img src="x">[edit]</span> devamı</h2><p>Sonraki metin</p></div><div class="printfooter"></div>')
        metin = gereksinim_metni(html)
        self.assertIn("Başlık devamı", metin)
        self.assertIn("Sonraki metin", metin)


if __name__ == "__main__":
    unittest.main()
