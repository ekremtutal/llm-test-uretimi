# İkinci hafta deneyini yeniden çalıştırma

Üç geliştirme gereksinimi için aynı yerel dil modeli, sıcaklık (0), tohum (42) ve JSON biçimi kullanıldı. Her gereksinim ve yöntem için bir başarılı koşu kaydedildi. Doğrudan istemde gereksinim tek kez verildi. GHL'de önce aday teknikler arasından seçim yapıldı, sonra seçilen her teknik için ayrı çağrı çalıştırıldı. Modlardan hiçbirine referans testler verilmedi. Pilot denemenin teknik sınırları ve kesilen çağrı ../pilot/NOT.txt içinde açıklanmıştır.

| Yöntem | Test satırı | Eşleşen satır | Kapsanan referans | Tam tekrar | Model çağrısı |
| --- | ---: | ---: | ---: | ---: | ---: |
| Doğrudan istem | 6 | 2 | 1/3 | 2 | 3 |
| GHL | 12 | 0 | 0/3 | 3 | 9 |

Puanlama tek bir Codex içerik incelemesine dayanır. Her test, önceden hazırlanmış aynı kimlikteki referansla karşılaştırıldı. Üç alan birlikte okunduğunda istenen davranış ve sonucu gözlemleme ölçütü belirginse eşleşme verildi. BM-01 için ilgili sayfanın yer imlerinde bulunması, BM-02 için değiştirilen adın yer imleri menüsünde görünmesi, BM-03 için yer iminin hedef klasörde görülüp kaynak klasörden kalkması arandı. Eş anlamlı ifadeler kabul edildi. Referansta kullanılan örnek ad, klasör veya URL'nin aynısını yazma şartı konmadı. Koşu başına test kimlikleri ve karar gerekçeleri `kararlar.json` içindedir. İnsan uzman doğrulaması yapılmadı.

Precision, eşleşen test satırı sayısının üretilen satır sayısına bölümüdür. Recall, kapsanan farklı referans sayısının üçe bölümüdür. F1 bu iki oranın harmonik ortalamasıdır. Doğrudan istemde iki eşleşme aynı yeniden adlandırma senaryosunun tekrarıdır. Tam tekrar sayacı, aynı gereksinim ve yöntem içinde önkoşul, işlem ve beklenen sonuç üçlüsünü karşılaştırır. Büyük/küçük harf, boşluk ve son nokta farklarını giderir. Anlamca benzer testler farklı yazılmışsa sayaç bunları kaçırabilir.

BM-01 GHL çıktısındaki ikinci test kaynağın belirtmediği bir hata mesajı bekledi. BM-03'te model yer imi yerine dosya taşımayı veya kullanıcı oluşturmayı önerdi. Bu nedenle bir sonraki geliştirmede hedef, tekrar sayısını azaltırken kaynaktaki nesne ve gözlenebilir sonucun korunmasını ölçmektir. Sonuçlar bu üç gereksinimle ve bu küçük modelle sınırlıdır. Makaledeki anlamsal benzerlik tablosuyla doğrudan sayısal karşılaştırma yapılmaz.

`kosular.json` deneyde kullanılan arşiv klasörlerini sabitler. Yeni canlı üretim mevcut özetin dayandığı çıktıları değiştirmez. `olcum.json` ayrıca sunucunun bildirdiği girdi ve çıktı token toplamını ve programın ölçtüğü duvar saati süresini içerir. Süreler bu bilgisayarda gözlenen tek çalıştırmaya aittir ve model sunucusundaki beklemeyi içerebilir. Yerel model için API kullanım ücreti oluşmadı; enerji maliyeti ölçülmedi.

Depo kökünde kayıtlı koşuları yeniden puanlamak için:

```powershell
.\.venv\Scripts\python.exe tools/hafta2_olc.py
```

Yerel model sunucusu açıkken yeni bir deneyi ayrı, henüz var olmayan bir dizine yazmak için:

```powershell
.\.venv\Scripts\python.exe tools/hafta2_dene.py --cikti deney/yeni_kosu
```

Yeni sonuçları inceledikten sonra o çalışmanın koşu yollarıyla kendi `kararlar.json` dosyanızı hazırlayın ve `tools/hafta2_olc.py deney/yeni_kosu` komutunu çalıştırın.
