# Mozilla Bookmarks verisi: makaleyle farklar

Veri `python3 tools/mozilla_veri.py` ile 2026-12-20'de indirildi. Kaynaklar makalenin Tablo I'indeki adreslerdir (R-5, T-5).

- **Truth sayısı:** Test matrisinde 30 veri satırı var. Ayıklama kuralımız (açıklaması boş veya "not implemented" olan satırlar dışlanır) 21 truth testi bırakır; dışlananlar `truth.json` içinde nedenleriyle listelidir. Makale bu özellik için 22 truth testi bildirir ama sayım kuralını vermez. Açıklaması olan "Rename bookmark inline - not implemented" satırı sayılsaydı sayı 22 olurdu. Henüz gerçekleştirilmemiş bir işlevi truth saymamak için bu satırı dışarıda bıraktık.
- **Gereksinim metni:** Wiki sayfasının bugünkü ana içeriği 8.146 kelimedir; makale 4.078 kelime bildirir. Sayfa makaledeki deneyden sonra değişmiş olabilir; makalenin kullandığı sürümün tarihi verilmediği için bugünkü sürüm kullanıldı.

Bu farklar nedeniyle sonuçlarımız makaledeki sayılarla birebir karşılaştırılmaz; raporda yalnızca eğilim olarak yan yana konur.
