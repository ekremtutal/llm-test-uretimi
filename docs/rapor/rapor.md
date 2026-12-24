# Gereksinimlerden Yüksek Seviyeli Test Senaryosu Üretiminde Elemeli Bir Yöntem: GHL+

Dijital Dönüşüm Temelleri dersi projesi · Ekip: Eren Yığmatepe, Ekrem Tutal · Aralık 2026

## 1. Özet

<!-- DENEY SONUÇLARINDAN SONRA YAZILACAK: amaç, yöntem, veri, ana sayılar (ozet.json), sonuç. -->

## 2. Giriş

Sistem ve kabul testleri gibi yüksek seviyeli (high-level) test senaryoları, çoğunlukla gereksinim belgelerinden elle türetilir ve doğal dille yazılır. Bu iş hem zaman alır hem de test mühendisinin deneyimine bağlı olduğu için eksik senaryolara yol açabilir [1]. Büyük dil modelleri (LLM) yazılım testinin pek çok aşamasında kullanılmaya başlanmıştır; Wang ve arkadaşlarının taramasında test senaryosu hazırlama, LLM'lerin en sık uygulandığı test görevleri arasındadır [3].

LLM'ler yaygınlaşmadan önce de gereksinimlerden test üretimi üzerine çalışılmıştır. Wang ve arkadaşlarının UMTG yaklaşımı, kullanım senaryosu (use case) belirtimlerini doğal dil işleme ve anlamsal rol etiketleme ile biçimsel kısıtlara çevirerek çalıştırılabilir kabul testleri üretir [4]. Bu yaklaşım belirli bir belge yapısını (yapılandırılmış use case şablonu) gerektirir.

LLM tabanlı çalışmaların bir bölümü doğruluğu artırmak için erişimle zenginleştirilmiş üretim (RAG) kullanır. RAG, modele dış bir bilgi kaynağından bulunan belgeleri ekleyerek yanıt ürettirir [7]. Arora, Herda ve Homm, RAG kullanan RAGTAG yöntemiyle doğal dil gereksinimlerinden test senaryoları üretmiş ve yöntemi iki endüstriyel projede değerlendirmiştir [2]. RAG'in güçlü yanı alana özgü bilgiyi kullanabilmesidir; zayıf yanı ise her uygulama alanı için bilgi tabanının ayrıca hazırlanması gerekmesidir [1].

Hasan ve arkadaşları, kullanım senaryolarından yüksek seviyeli test senaryosu üretimini GPT-4o, Gemini, LLaMA 3.1 ve Mistral gibi farklı modellerle karşılaştırmış ve bu iş için bir veri kümesi yayımlamıştır [5]. Bhatia ve arkadaşları da gereksinim belirtimlerinden sistem testi tasarımında ChatGPT kullanımının olanaklarını ve güçlüklerini incelemiştir [6].

Bu projenin temel aldığı çalışma Masuda ve arkadaşlarınındır [1]. Yazarlar RAG kurmadan, yalnızca istemlerle (prompt) çalışan GHL yöntemini önerir. GHL iki adımlıdır: önce model, gereksinim belgesine uygun test tasarım tekniklerini ISO/IEC/IEEE 29119-4 [8] çerçevesinde çıkarır; sonra her teknik için ayrı ayrı yüksek seviyeli test senaryosu üretir. GHL-F çeşidi buna fonksiyon kombinasyonlarından üretilen senaryoları ekler. Değerlendirmede üretilen ve insan yazımı senaryolar embedding vektörlerine çevrilir; kosinüs benzerliği 0,7 ve üzeri olan çiftler eşleşme sayılır ve precision, recall ve F1 hesaplanır [1]. Makalede yazarlar recall'u öne çıkarır ve düşük precision'ı, testlerin ileride otomatik çalıştırılacağı varsayımıyla ikinci planda tutar [1]. Ancak düşük precision, bir test mühendisinin üretilen listeyi okuyup ayıklaması gerektiği anlamına gelir; bu da yöntemin sağladığı zaman kazancını azaltır.

Tablo 1 bu çalışmaları karşılaştırır.

**Tablo 1.** Gereksinimlerden test üretimi üzerine çalışmalar

| Çalışma | Girdi | Yöntem | RAG | Değerlendirme |
| --- | --- | --- | --- | --- |
| Wang vd. [4] | Yapılandırılmış use case belirtimi | NLP + anlamsal rol etiketleme, kısıt çözümü | Yok | İki endüstriyel vaka çalışması |
| Arora vd. [2] | Doğal dil gereksinimleri | LLM + RAG (RAGTAG) | Var | İki endüstriyel proje |
| Hasan vd. [5] | Use case belgeleri | Birden çok LLM'nin karşılaştırılması | Yok | Yayımlanan veri kümesi üzerinde |
| Bhatia vd. [6] | Gereksinim belirtimi | ChatGPT ile sistem testi tasarımı | Yok | Olanak ve güçlüklerin incelenmesi |
| Masuda vd. [1] | Doğal dil gereksinimleri (+ test stratejisi) | İki adımlı istem: teknik çıkarımı → teknik başına üretim (GHL, GHL-F) | Yok | Embedding kosinüs benzerliği, eşik 0,7 |
| Bu çalışma (GHL+) | Doğal dil gereksinimleri | GHL-F + eleme adımı (anlamsal tekilleştirme, dayanak kontrolü) | Yok | Aynı ölçüm + eşik duyarlılığı + ablasyon |

Bu projede makaledeki yöntemi Claude Haiku ile yeniden uyguladık ve precision sorununa yönelik bir eleme adımı ekledik. Amacımız, recall'u GHL-F düzeyinde tutarken üretilen senaryoların gereksiz ve uydurma olanlarını ayıklamaktır.

## 3. Önerilen Yöntem

### 3.1 Temel yöntemler

Karşılaştırmada makaledeki üç yöntem kullanıldı [1]:

- **Zero-shot:** Gereksinim belgesi tek bir istemle verilir ve olabildiğince çok test senaryosu istenir.
- **GHL:** (1) Model, belgeye uygun test tasarım tekniklerini ISO/IEC/IEEE 29119-4:2021 [8] çerçevesinde listeler. (2) Her teknik için ayrı bir istemle senaryolar üretilir.
- **GHL-F:** GHL'nin çıktısına, belgedeki fonksiyonların kombinasyonlarından üretilen senaryolar eklenir.

İstemler makaledeki metinlerin aynısıdır. İki fark vardır. Makale ikinci girdi olarak bir test stratejisi belgesi kullanır, ancak Mozilla verisi için böyle bir belge yayımlanmadığından bu kısım çıkarılmıştır. Ayrıca çıktının otomatik işlenebilmesi için her isteme yanıtın JSON biçiminde verilmesini isteyen bir cümle eklenmiştir (`prompts/makale/`).

### 3.2 GHL+: eleme adımı

GHL+, GHL-F'nin ürettiği senaryolara üçüncü bir adım ekler (Şekil 1):

1. **Anlamsal tekilleştirme (3a):** Her senaryonun embedding vektörü alınır. Daha önce korunan bir senaryoyla kosinüs benzerliği τ = 0,90 veya üzerinde olan senaryo, onun tekrarı sayılıp atılır. τ deneyden önce sabitlendi; insan yazımı testlere bakılarak ayarlanmadı. 0,85 ve 0,95 değerleri yalnızca duyarlılık için raporlanır.
2. **Dayanak kontrolü (3b):** Kalan senaryolar 20'lik gruplar halinde gereksinim belgesiyle birlikte modele verilir. Model her senaryo için, sınadığı davranışın belgede tanımlı olup olmadığını (veya belgeden doğrudan çıkıp çıkmadığını) evet/hayır olarak ve kısa gerekçesiyle bildirir. Dayanağı olmayan senaryo atılır. Model bir senaryo için karar vermezse senaryo korunur; böylece eleme recall'u yanlışlıkla düşürmez.

Her alt adımın katkısını ayrı görmek için GHL+ üç biçimde ölçüldü: yalnız tekilleştirme, yalnız dayanak kontrolü ve ikisi birlikte (önce 3a, sonra 3b).

```
Gereksinim belgesi
      │
      ▼
[Adım 1] Test tasarım tekniklerini çıkar (ISO/IEC/IEEE 29119-4)
      │
      ▼
[Adım 2] Her teknik için senaryo üret  +  fonksiyon kombinasyonu senaryoları (GHL-F)
      │
      ▼
[Adım 3a] Anlamsal tekilleştirme (embedding, kosinüs ≥ 0,90 → tekrar)
      │
      ▼
[Adım 3b] Dayanak kontrolü (model: belgede dayanağı var mı?)
      │
      ▼
GHL+ senaryoları
```

**Şekil 1.** GHL+ akışı

### 3.3 Değerlendirme

Ölçüm makaledeki tanımlarla yapıldı [1]. A, insan yazımı (truth) senaryo sayısıdır. B, üretilen senaryo sayısıdır. C, en az bir üretilen senaryoyla eşleşen truth senaryosu sayısıdır. D, en az bir truth senaryosuyla eşleşen üretilen senaryo sayısıdır. Buna göre precision = D/B, recall = C/A ve F1 bu ikisinin harmonik ortalamasıdır. Eşleşme ölçütü, embedding vektörleri arasındaki kosinüs benzerliğinin 0,7 veya üzerinde olmasıdır. Eşiğin sonuçları ne kadar etkilediğini görmek için 0,60–0,80 aralığı (0,05 adımla) da hesaplandı. Her yöntem 3 kez çalıştırıldı ve ortalama ± standart sapma raporlandı. Eşik civarındaki eşleşmelerden örnekler ekip tarafından elle de incelendi.

### 3.4 Uygulama ve deney ortamı

- **Dil ve bağımlılıklar:** Uygulama Python ile ve yalnızca standart kitaplık kullanılarak yazıldı.
- **Modeller:**
  - **Üretim:** Test senaryoları ve GHL+'ın dayanak kontrolü `claude-haiku-5-5` ile üretildi [11]. Haiku, makaledeki GPT-4o mini gibi küçük ve hızlı model sınıfındandır.
  - **Çağırma yolu:** Model, Claude Code komut satırının etkileşimsiz kipiyle (`claude -p`) çağrıldı [12]. Bu kipte araçlar kapatıldı, kısa bir sistem istemi verildi ve JSON şeması zorunlu tutuldu.
  - **Embedding:** `gemini-embedding-2` kullanıldı [9]. Claude'un embedding modeli yoktur.
  - **Makaleden ayrılan yanlar:** Makale GPT-4o mini ile text-embedding-3-small kullanmış ve temperature 0 ile sabit seed uygulamıştır [1]. Claude Code komut satırında temperature ayarlanamadığı için koşular arasında fark olabilir. Bu fark 3 koşunun standart sapmasıyla gösterilir. Bu nedenlerle sayısal sonuçlar makaleyle birebir karşılaştırılamaz.
- **İlk deneme:** Deneye önce `gemini-3.5-flash` ile başlandı. Ancak Gemini'nin ücretsiz katmanında model başına günde 20 istek sınırı vardır ve sunucu sık sık 503 (yoğun talep) yanıtı verdi. Bu yüzden deney tamamlanamadı. Yarım kalan kayıtlar `deney/gemini/` altında saklanıyor, sonuçlara katılmadı.
- **Kayıt:** Her çağrının istemi, ham yanıtı, süresi ve token sayısı `deney/claude/` altına kaydedilir. Deney yeniden çalıştırıldığında yanıtlar bu kayıtlardan okunur.
- **Uygulamanın parçaları:**
  - `src/claude_istemci.py` ve `src/gemini.py`: model istemcileri
  - `src/yontemler.py`: makaledeki yöntemler
  - `src/eleme.py`: GHL+
  - `src/olcum.py`: ölçüm
  - `tools/deney.py`: deney
  - Web arayüzündeki deney sayfası

**Veri.** Makaledeki Mozilla Bookmarks verisi kullanıldı [1], [10]:

- **Gereksinim:** "Bookmarks Use Cases" wiki sayfası. Sayfanın bugünkü sürümü 8.146 kelimedir; makale 4.078 kelime bildirir, yani sayfa sonradan değişmiş olabilir.
- **Truth senaryoları:** Mozilla arşivindeki "Test Case Matrix for Bookmarks" tablosundaki 30 satırdan, açıklaması boş olanlar ve "not implemented" olarak işaretlenenler çıkarıldıktan sonra kalan 21 senaryo. Makale bu özellik için 22 truth senaryosu bildirir.

## 4. Uygulama Sonuçları

<!-- DENEY SONUÇLARINDAN SONRA YAZILACAK: Tablo 2 (ozet.md), eşik eğrisi (esik_egrisi.csv), ablasyon, tekrar eşiği duyarlılığı, örnek elenen senaryolar, el kontrolü (esik_civari.md), süre/token. Yalnız deney/claude/ozet.json'daki sayılar. -->

## 5. Sonuçlar

<!-- DENEY SONUÇLARINDAN SONRA YAZILACAK. Sınırlılıklar: tek özellik (Bookmarks), tek model ailesi, embedding eşiği, LLM hakem önyargısı, wiki sayfasının değişmiş olması. -->

## 6. Kaynaklar

[1] S. Masuda, S. Kouzawa, K. Sezai, H. Suhara, Y. Hiruta, and K. Kudou, "Generating high-level test cases from requirements using LLM: An industry study," in *Proc. Int. Conf. Artificial Intelligence, Computer, Data Sciences and Applications (ACDSA 2026)*, Boracay Island, Philippines, Feb. 2026, doi: 10.1109/ACDSA67686.2026.11467785.

[2] C. Arora, T. Herda, and V. Homm, "Generating test scenarios from NL requirements using retrieval-augmented LLMs: An industrial study," in *Proc. 2024 IEEE 32nd Int. Requirements Engineering Conf. (RE)*, 2024, pp. 240–251, doi: 10.1109/RE59067.2024.00031.

[3] J. Wang, Y. Huang, C. Chen, Z. Liu, S. Wang, and Q. Wang, "Software testing with large language models: Survey, landscape, and vision," *IEEE Trans. Softw. Eng.*, vol. 50, no. 4, pp. 911–936, 2024, doi: 10.1109/TSE.2024.3368208.

[4] C. Wang, F. Pastore, A. Goknil, and L. C. Briand, "Automatic generation of acceptance test cases from use case specifications: An NLP-based approach," *IEEE Trans. Softw. Eng.*, vol. 48, no. 2, pp. 585–616, 2022, doi: 10.1109/TSE.2020.2998503.

[5] N. B. Hasan, M. A. Islam, J. Y. Khan, S. Senjik, and A. Iqbal, "Automatic high-level test case generation using large language models," in *Proc. 22nd Int. Conf. Mining Software Repositories (MSR 2025)*, 2025. [Online]. Available: https://arxiv.org/abs/2503.17998

[6] S. Bhatia, T. Gandhi, D. Kumar, and P. Jalote, "System test case design from requirements specifications: Insights and challenges of using ChatGPT," arXiv:2412.03693, 2024.

[7] P. Lewis *et al.*, "Retrieval-augmented generation for knowledge-intensive NLP tasks," in *Advances in Neural Information Processing Systems 33 (NeurIPS 2020)*, 2020.

[8] *Software and Systems Engineering — Software Testing — Part 4: Test Techniques*, ISO/IEC/IEEE 29119-4:2021, 2021.

[9] Google, "Gemini API documentation: Models and embeddings." [Online]. Available: https://ai.google.dev/gemini-api/docs/models (accessed Dec. 20, 2026).

[10] Mozilla, "Bookmarks Use Cases" and "Test Case Matrix for Bookmarks." [Online]. Available: https://wiki.mozilla.org/Bookmarks_Use_Cases ; https://www-archive.mozilla.org/quality/browser/front-end/testcases/bookmarks/ (accessed Dec. 20, 2026).

[11] Anthropic, "Models overview," Claude Platform Docs. [Online]. Available: https://platform.claude.com/docs/en/about-claude/models/overview (accessed Dec. 23, 2026).

[12] Anthropic, "Run Claude Code programmatically," Claude Code Docs. [Online]. Available: https://code.claude.com/docs/en/headless (accessed Dec. 23, 2026).
