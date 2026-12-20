# GHL+ Tasarımı: Gereksinimlerden Yüksek Seviyeli Test Üretiminde Elemeli Yöntem

Tarih: 2026-12-20 · Durum: ekip tarafından onaylandı (Eren)

## Amaç ve neden
Hocanın istediği, verilen makaledeki yöntemi (Sezai vd., ACDSA 2026, GHL / GHL-F) kendi iyileştirdiğimiz bir yöntemle uygulamak ve 6 bölümlük raporla teslim etmektir (`docs/hoca-maili.md`). Rapor, "makalenin zayıf noktasını şu yöntemle iyileştirdik ve kendi ölçümümüzle gösterdik" diyebilmelidir.

Makalenin kendi tablosunda en zayıf nokta precision'dır (Mozilla'da GHL-F 0,17): üretilen senaryoların çoğu insan yazımı testlerle eşleşmez, tekrarlar ve gereksinimde olmayan uydurmalar çoktur. Mevcut repodaki 2. hafta deneyi de aynı sorunu küçük ölçekte gösterdi (uydurma hata mesajı, yer imi yerine dosya taşıma).

## Hedefler
- **GHL+** yöntemi: GHL'nin iki adımı + yeni bir **eleme adımı** (3. adım).
- Aynı model ve aynı veriyle dört yöntemin karşılaştırılması: zero-shot, GHL, GHL-F, GHL+.
- Makaledeki ölçüm yönteminin uygulanması: embedding + kosinüs benzerliği, eşik 0,7.
- Eşik duyarlılığı: 0,60–0,80 arası (0,05 adım) sonuçların nasıl değiştiği.
- Her yöntem 3 kez çalıştırılır; precision, recall, F1, üretilen test sayısı, süre ve token ortalama ± sapma olarak raporlanır.
- 6 bölümlük rapor, yalnız kendi sonuçlarımız ve web'den doğrulanmış kaynaklarla.

## Hedef olmayanlar
- Testlerin Firefox üzerinde otomatik çalıştırılması (makale de kapsam dışı bırakıyor).
- RAG kurmak (makalenin çıkış noktası RAG'sız yöntemdir).
- Bluetooth veri seti (yüzlerce sayfalık PDF'ler; süre ve kota açısından ağır). Raporda gerekçesiyle belirtilir.

## Başarısızlık sayılacak durumlar (anti-hedefler)
- Makalenin sayılarını kendi sonucumuz gibi yazmak ya da sonuç uydurmak.
- Precision'ı, recall'u çökerterek artırmak (her şeyi silip "precision yükseldi" demek). GHL+ ancak recall'u GHL'ye yakın tutarken precision'ı artırırsa başarılı sayılır; sonuç ne çıkarsa dürüstçe yazılır.
- Mevcut çalışan kodu (yerel model yolu, arayüz, testler) bozmak.
- API anahtarını repoya yazmak.

## Kısıtlar
- Model: Gemini API, ücretsiz katman (Flash ailesi). Üyelik API vermez; anahtar Google AI Studio'dan alınır. Pro modelinin API'de ücretsiz katmanı yok, kullanılmaz.
- Embedding: Gemini embedding modeli (belge tarihinde `gemini-embedding-2`). Kesin model adları uygulama günü resmi belgeden kontrol edilir ve her koşu kaydına yazılır.
- Ücretsiz katmanın dakika/gün kotası vardır: çağrılar arası bekleme ve yeniden deneme gerekir; tüm ham yanıtlar diske kaydedilir ki tekrar ücretsiz çalıştırma gerekmesin.
- Anahtar: bulut oturumunda ortamın "network secret" ayarında, ekip bilgisayarında `.env` içinde `GEMINI_API_KEY` (git dışı).
- Proje yalnızca Python standart kitaplığını kullanıyor; bu korunur (HTTP çağrıları `http.client`/`urllib` ile, SDK yok).
- temperature 0 ve sabit seed (makaleyle aynı ayar).

## Veri
- **Ana deney:** Makaledeki Mozilla Bookmarks verisi.
  - Gereksinim: https://wiki.mozilla.org/Bookmarks_Use_Cases
  - İnsan yazımı testler (truth): https://www-archive.mozilla.org/quality/browser/front-end/testcases/bookmarks/
  - Sayfada 32 test satırı var, makale 22 diyor. Kural: açıklaması (Description) dolu olan satırlar truth kabul edilir; sayımın makaleyle farkı ve kural raporda açıkça yazılır.
  - İndirilen ham sayfalar ve ayıklanmış JSON repoya kaydedilir (kaynak URL ve indirme tarihiyle).
- **Arayüz örneği:** Mevcut 5 Türkçe Firefox gereksinimi (BM-01…05) arayüzde kalır; ana ölçüme girmez.
- Diğer Mozilla özellikleri (Theme, PasswordManager, History) zaman kalırsa ek deney olarak eklenebilir.

## Yaklaşımlar (değerlendirilen)
1. **GHL+ (seçilen): üretim sonrası eleme.** GHL/GHL-F aynen çalışır, ardından (a) embedding ile anlamca çok benzer senaryolar tek senaryoda birleştirilir, (b) bir kontrol istemi her senaryonun gereksinimde dayanağı olup olmadığına karar verir, dayanağı olmayanlar atılır. Artı: makalenin yöntemini bozmadan doğrudan precision sorununa vurur; her alt adımın katkısı ayrı ölçülebilir (ablasyon). Eksi: ek çağrı → biraz daha fazla süre/token.
2. **Daha iyi istem (prompt) tasarımı.** Üretim istemine "uydurma, tekrar etme" kuralları eklemek. Artı: ucuz. Eksi: mevcut repo deneyinde benzer kurallar küçük modelde işe yaramadı; ölçülebilir katkısı zayıf, rapor için "yöntem" olarak ince kalır.
3. **Teknik seçimini sınırlamak.** Sadece gereksinime uyan az sayıda teknik seçtirmek. Artı: süre kısalır. Eksi: recall düşer; makalenin GHL'yi tercih etme nedeni (çok bakış açısı) kaybolur.

Seçim: 1. Gerekçe: rapora net bir "iyileştirme" ve ölçülebilir katkı verir; 2. ve 3. kısmen GHL+ içinde kullanılabilir.

## GHL+ yöntemi (ayrıntı)
1. **Adım 1 – Teknik çıkarımı:** Makaledeki istem (ISO/IEC/IEEE 29119-4 teknikleri).
2. **Adım 2 – Üretim:** Her teknik için makaledeki istem + GHL-F'nin fonksiyon kombinasyonu istemi. Çıktı yapılandırılmış JSON.
3. **Adım 3a – Anlamsal tekilleştirme:** Üretilen senaryoların embedding'leri alınır; kosinüs ≥ τ_tekrar olan çiftlerden biri atılır (τ_tekrar başlangıç değeri 0,90; değer geliştirme verisinde seçilir ve sabitlenir, truth testlerine bakılarak ayarlanmaz).
4. **Adım 3b – Dayanak kontrolü:** Her senaryo, gereksinim metniyle birlikte modele verilir; model "gereksinimde dayanağı var / yok" ve kısa gerekçe döndürür. "Yok" olanlar atılır. Gerekçeler kaydedilir.
5. Ablasyon: GHL+ yalnız 3a, yalnız 3b ve ikisi birlikte olarak ölçülür.

## Ölçüm
- Makaledeki tanımlar: A = truth sayısı, B = üretilen, C = eşleşen benzersiz truth, D = eşleşen benzersiz üretilen; precision = D/B, recall = C/A, F1.
- Eşleşme: kosinüs ≥ 0,7 (ana sonuç) + 0,60–0,80 duyarlılık eğrisi.
- Embedding modeli üretimden ayrı ve tüm yöntemlerde aynıdır.
- Küçük bir el kontrolü: eşik civarındaki (0,65–0,75) eşleşmelerden örnekler ekip tarafından okunup raporda tablo olarak verilir (makalenin Tablo II benzeri).
- Süre, çağrı sayısı ve token her koşuda kaydedilir.

## Uygulamada korunanlar
- Mevcut `src/uret.py`, `src/hafta2.py`, `app/arayuz.py` ve testler çalışmaya devam eder; Gemini yeni bir sağlayıcı olarak eklenir.
- Arayüze GHL+ yöntemi ve Gemini sağlayıcısı seçeneği eklenir.
- Her koşunun istemleri, ham yanıtları, model adı, ayarları ve süresi `runs/` düzeninde saklanır.

## Rapor
Bölümler hocanın listesine göre: Özet, Giriş (ilgili çalışmalar + karşılaştırma tablosu, metin içi atıf), Önerilen Yöntem, Uygulama Sonuçları, Sonuçlar, Kaynaklar. Her kaynak web'den doğrulanır; doğrulanamayan yazılmaz. Biçim: Markdown taslak, sonra ekibin istediği teslim biçimi (Word/PDF).

## Uygulayıcıya bırakılanlar
- Dosya ve modül adları, JSON şeması ayrıntıları, kota bekleme süreleri.
- τ_tekrar'ın geliştirme verisinde seçimi (yöntemi belgelemek şartıyla).
- Rapordaki grafiklerin biçimi.
