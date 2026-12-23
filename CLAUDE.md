# Dijital Dönüşüm Temelleri Dersi Projesi: LLM ile Test Senaryosu Üretimi

## Amaç
Hocanın verdiği makaledeki yöntemi (GHL / GHL-F) temel alıp **kendi iyileştirdiğimiz yöntemle** çalışan bir uygulama yapmak ve bunu 6 bölümlük bir raporla teslim etmek. Hocanın isteği: `docs/hoca-maili.md`. Makale: `docs/makale.pdf`.

Teslim tarihi: (DOLDURULACAK)
Ekip: Eren Yığmatepe, Ekrem Tutal (ve varsa diğerleri: DOLDURULACAK)

## Makalenin özeti (kısa)
- Problem: Gereksinim dokümanından yüksek seviyeli (high-level) test senaryolarını elle yazmak yavaş ve eksik kalıyor. RAG kurmak ise her alan için emek istiyor.
- GHL yöntemi, yalnızca prompt ile iki adımda çalışır: (1) LLM gereksinimlerden uygun test tasarım tekniklerini çıkarır (ISO/IEC/IEEE 29119-4: eşdeğerlik sınıfları, sınır değer analizi, durum geçişi, karar tablosu vb.), (2) her teknik için ayrı ayrı test senaryosu üretir. GHL-F ek olarak fonksiyon kombinasyonlarını da kullanır.
- Değerlendirme: Üretilen senaryolar ile insan yazımı gerçek senaryolar embedding (text-embedding-3-small) + kosinüs benzerliğiyle karşılaştırılır; eşik 0.7. Metrikler: recall, precision, F1, süre.
- Veri: Bluetooth (AVRCP, BAP, HFP, VDP) ve Mozilla (Bookmarks, Theme, PasswordManager, Browser History).
- Makalenin sonuçları: recall Bluetooth 0.84, Mozilla 0.37; precision düşük (Mozilla 0.17, Bluetooth 0.60). Model: GPT-4o mini, temperature 0.
- Zayıf noktalar (iyileştirme alanı): düşük precision, tekrarlayan/gereksiz senaryolar, tek model, sabit eşik, çalışma süresi (~20 dk).

## Kurallar
- Açıklamaları ve kod yorumlarını **Türkçe** yaz, sade anlat. Her işin sonunda kısa bir "neden böyle yaptım" özeti ver.
- `main` branch'ine doğrudan commit atma. Ayrı branch'te çalış, değişiklik ekibe gösterilsin.
- Mevcut çalışan kodu bozma. Büyük değişiklikten önce ne yapılacağını söyle.
- API anahtarlarını kodun veya repo'nun içine **asla** yazma. Ortam değişkeni (`.env`, `.gitignore`'da) kullan.
- Rapordaki **tüm atıflar gerçek olmalı**. Her kaynak (yazar, yıl, başlık, yayın yeri, DOI/URL) web'den doğrulanmadan rapora girmez. Doğrulanamayan kaynak yazılmaz.
- Makaledeki sonuç sayıları rapora kopyalanmaz, kendi çalıştırmamızın sonuçları yazılır. Uydurma sonuç yok.
- Ödev başka yerde kullanılmayacak (hocanın şartı).
- Hocaya e-posta gönderme işi sadece ekibin açık onayıyla yapılır; Claude kendiliğinden göndermez.

## Rapor bölümleri
1. Özet
2. Giriş (mevcut uygulamalar ve makalelerin özeti + karşılaştırma, metin içi atıflı)
3. Önerilen Yöntem
4. Uygulama Sonuçları
5. Sonuçlar
6. Kaynaklar

## Durum
- Bitenler: GHL, GHL-F ve GHL+ (tekilleştirme + dayanak kontrolü) kodu ve testleri; Mozilla Bookmarks verisi; Claude Haiku + yerel Sentence-BERT ile 3 koşuluk deney (`deney/claude/`); web arayüzünde deney sayfası; Fırat şablonuna göre rapor (`docs/rapor/rapor.docx`, sayılar `tools/rapor/sonuclar.py` ile deney kayıtlarından üretilir).
- Kalanlar: eşik civarı el kontrolü tablosunun ekipçe doldurulması (`deney/claude/esik_civari.md`); kapaktaki danışman adı ve teslim tarihi; bölüm adının (Yazılım Mühendisliği varsayıldı) teyidi; önsözün ekipçe yazılması; raporun ekipçe okunup kendi anlatımlarıyla düzenlenmesi; debsis'e yükleme ve hocaya gönderim (ekip onayıyla).
