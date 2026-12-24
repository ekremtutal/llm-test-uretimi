# Makaledeki istemler

`zero_shot.txt`, `ghl_adim1.txt`, `ghl_adim2.txt` ve `ghl_f.txt`, Sezai vd. (ACDSA 2026) makalesinin IV-A bölümündeki istemlerdir. İki değişiklik vardır ve raporda belirtilir:

1. Makale ikinci girdi olarak bir test stratejisi dosyası verir. Mozilla verisi için böyle bir belge yayımlanmadığından "file2 / test strategy" ifadeleri çıkarıldı (zero-shot'taki "The attached file2 shows test strategy of the system." cümlesi ve "in the test strategy" ifadeleri).
2. Çıktıyı otomatik işleyebilmek için her isteme `json_test.txt` veya `json_teknik.txt` cümlesi eklendi; gereksinim metni istemin sonuna "Attached file (requirements)" başlığıyla konur.

`{{TEKNIK}}` yer tutucusu, makaledeki `<test design>` ifadesinin yerine adım 1'de bulunan teknik adıyla değiştirilir.
