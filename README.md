# llm-test-uretimi

Yazılım gereksinimlerinden büyük dil modelleriyle test senaryoları üreten ekip projesi.

İlk hafta uygulaması, Firefox masaüstü yer imleri için tek bir gereksinimi modele verir. Üretilen üst düzey testin önkoşulu, işlemi ve beklenen sonucu tarayıcıda okunabilir. Kaydedilmiş BM-01 örneğini açmak için Python yeterlidir. Uygulama Python 3.14 ile denenmiştir ve yalnızca standart kütüphaneyi kullanır.

## İkinci hafta uygulaması

Windows x64'te bu bilgisayara indirilmiş yerel modelle uygulamayı başlatın:

```powershell
.\.venv\Scripts\python.exe tools/baslat.py
```

İlk kez başka bir bilgisayara kurarken önce `py -m venv .venv` ve ardından `.\tools\model_indir.ps1` çalıştırın. İndirme betiği, sabitlenmiş llama.cpp CPU sürümünü ve yaklaşık 1,1 GB Qwen2.5-1.5B-Instruct Q4_K_M dosyasını proje içindeki `.yerel-model` dizinine indirir ve SHA-256 özetlerini karşılaştırır. Model ağırlıkları Git deposuna eklenmez. [Model kaynağı](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9) · [Çalıştırıcı](https://github.com/ggml-org/llama.cpp/releases/tag/b13032)

Tarayıcıda bir gereksinim ve yöntem seçip **Göster** düğmesiyle kayıtlı sonuçları inceleyin. **Yeni test üret** bölümünde metni girebilir veya değiştirebilir, yöntemi seçip **Modelle üret** düğmesine basabilirsiniz. Özel metin ayrı kimlikle saklanır. Doğrudan istem tek çağrı yapar. GHL, yüksek seviyeli test tasarımında önce en uygun bir veya iki tekniği seçer ve her teknik için ayrı çağrı yapar. JSON dosyasında her GHL senaryosunun tekniği bulunur. **Tekrar kontrolü** aynı önkoşul, işlem ve sonuç üçlüsünü paylaşan testleri işaretler. **JSON indir** tüm özgün senaryoları verir. Üretimi durdurmadan önce açık terminalde Ctrl+C kullanın.

Model sunucusunu ayrıca başlatmak ve komut satırından üretmek için:

```powershell
.\.venv\Scripts\python.exe tools/model_baslat.py
# Ayrı bir PowerShell penceresinde
.\.venv\Scripts\python.exe src/uret.py BM-01 --saglayici yerel --yontem zero_shot
.\.venv\Scripts\python.exe src/uret.py BM-01 --saglayici yerel --yontem ghl
```

Her çalıştırma için istemler, ham yanıtlar, süre ve token sayıları kaydedilir. Sonuçlar doğrudan istem için `runs/<kimlik>/sonuc.json`, GHL için `runs/<kimlik>/ghl/sonuc.json` altındadır. **İkinci hafta karşılaştırması** ekranı kayıtlı deney özetini açar. [Deney verisi ve puanlama](deney/hafta2/)

## Gemini ile deney (GHL+)

Makaledeki yöntemleri (zero-shot, GHL, GHL-F) ve bizim GHL+ yöntemimizi Gemini API ile çalıştırmak için bir API anahtarı gerekir. Gemini Pro üyeliği API erişimi vermez; anahtar ayrı ve ücretsiz katmanla alınır.

1. https://aistudio.google.com adresine Google hesabınızla girin, **Get API key** sayfasından **Create API key** ile anahtar oluşturun. Faturalandırma açmanız gerekmez.
2. Depo kökünde `.env.ornek` dosyasını `.env` adıyla kopyalayın ve `GEMINI_API_KEY=` satırının sonuna anahtarı yazın. `.env` Git'e eklenmez; anahtarı başka hiçbir dosyaya, sohbete veya commit'e yazmayın.
3. Claude Code bulut oturumunda anahtar dosyada değil, ortamın **Ağ gizli anahtarları** ayarındadır: izin verilen site `generativelanguage.googleapis.com`, başlık adı `x-goog-api-key`, ön ek boş. Programı orada `GEMINI_API_KEY=proxy` ile çalıştırın; bu değer anahtar başlığını göndermez, proxy kendisi ekler.

### Claude ile üretim ve yerel embedding (ana deney)

Ana deneyde test senaryolarını **Claude Haiku**, benzerlik ölçümünü (embedding) ise bilgisayarda çalışan **all-mpnet-base-v2** (Sentence-BERT) modeli yapar. Bu düzenin nedenleri:
- Gemini'nin ücretsiz katmanı yetmedi: üretimde günde 20 istek, embedding'de günde 1000 metin sınırı var. Haiku tek koşuda 4.000'den fazla senaryo üretiyor.
- Claude'a API anahtarı gerekmez. Program, giriş yapılmış Claude Code komut satırını (`claude -p`) çağırır ve abonelik kullanım hakkını kullanır. Komut satırında sıcaklık (temperature) ayarlanamadığı için koşular arasında fark olabilir; bu fark 3 koşunun ortalama ± sapmasıyla raporlanır.

Kurulum (bir kez):

```bash
pip install -r requirements-deney.txt
mkdir -p modeller/all-mpnet-base-v2
curl -L -o modeller/all-mpnet-base-v2/model.onnx https://huggingface.co/sentence-transformers/all-mpnet-base-v2/resolve/main/onnx/model.onnx
curl -L -o modeller/all-mpnet-base-v2/tokenizer.json https://huggingface.co/sentence-transformers/all-mpnet-base-v2/resolve/main/tokenizer.json
```

`modeller/` klasörü yaklaşık 440 MB'tır ve Git'e eklenmez.

Çalıştırma:

```bash
python3 tools/deney.py --uretici claude --kosu 3
```

- Çıktılar `deney/claude/` klasörüne yazılır.
- Yarıda kalan deney aynı komutla kaldığı yerden sürer: kayıtlı yanıtlar yeniden istenmez. Bu yüzden model, sistem istemi veya üretici değiştirildiğinde eski yanıtlar karışmasın diye `--cikti` ile **yeni bir klasör** verin.
- Rapor sayıları deney bittikten sonra `python3 tools/rapor/sonuclar.py` ile üretilir; betik `ozet.json` olmadan veya hatalı koşu varsa çalışmaz.
- Bağımsız model çağrıları aynı anda 4'er 4'er yapılır.
- Yarıda kalırsa aynı komut kaldığı yerden devam eder.
- `deney/gemini/` klasöründe, Gemini ile başlanıp kotaya takılan ilk denemenin ham kayıtları durur.

Ayrıntılı tasarım: `docs/superpowers/specs/2026-12-20-ghl-plus-tasarim.md`.

## Kayıtlı örnekleri model indirmeden açma

Windows PowerShell'de depo klasöründen çalıştırın. İlk komut yalnızca sanal ortamı henüz oluşturmamış ekip üyeleri içindir.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe app/arayuz.py
```

Yerel adres terminale yazılır ve tarayıcı açılır. BM-01'i seçip **Göster** düğmesine basın. **JSON indir** aynı testleri dosya olarak verir. BM-04'ü seçince henüz sonuç üretilmediğini görebilirsiniz. **Elle yazılmış örneği aç** bağlantısı, arayüz geliştirmesinde kullanılan örnek veriyi gösterir. Sunucuyu kapatmak için terminalde Ctrl+C kullanın.

## Yeni model çıktısı üretme

Giriş yapılmış bir Codex CLI kurulumuyla aşağıdaki komutu çalıştırın. Program kimliği gereksinimler dosyasında arar, istemi modele gönderir ve JSON yapısını kontrol eder.

```powershell
.\.venv\Scripts\python.exe src/uret.py BM-01 --saglayici codex
```

Yerel Ollama kullanan ekip üyeleri, servis çalışırken ve ilgili model önceden indirilmişken aşağıdaki komutu kullanabilir.

```powershell
.\.venv\Scripts\python.exe src/uret.py BM-01 --saglayici ollama --model llama3.2:3b
```

Bir model sohbetiyle çalışanlar aşağıdaki ilk komutla istemi çıkarabilir. Dosyanın içeriğini yeni sohbete verin. Modelin JSON yanıtını düzenlemeden UTF-8 olarak `yanit.txt` dosyasına kaydedin. İkinci komuttaki model adını kullandığınız modelle değiştirin.

```powershell
.\.venv\Scripts\python.exe src/uret.py BM-01 --istem-yaz istem.txt
.\.venv\Scripts\python.exe src/uret.py BM-01 --saglayici dosya --model "Kullandığınız model" --kullanilan-istem istem.txt --yanit-dosyasi yanit.txt
```

Son geçerli çıktı `runs/BM-01/sonuc.json` dosyasındadır. Program denemeleri `runs/BM-01/gecmis/` altında ayrı klasörlere yazar. Burada gönderilen istem, sağlanan ham yanıt, doğrulama durumu ve model bilgisi yer alır. Şema doğrulaması kimliği, sıra numaralarını ve zorunlu alanları kontrol eder. Bir senaryonun gereksinimi doğru sınayıp sınamadığı ayrıca değerlendirilir.

## İlk hafta verisi ve kontrolü

Eren'in veri bölümünde beş kaynak bağlantılı gereksinim ve ayrı bir dosyada ekibin kendi referans senaryoları vardır. BM-01 (kaydetme), BM-02 (yeniden adlandırma), BM-03 (taşıma) geliştirme örnekleridir. BM-04 (sıralama) ve BM-05 (silme) sonraki değerlendirmeye ayrılmıştır. Ekrem'in üretim programı modele yalnız seçili kaydın kimliğini ve gereksinim metnini verir. Samet'in arayüzü seçili kaydın sonucunu ve kaynak bağlantısını gösterir.

İlk BM-01 çalıştırmasında istem ayrı bir Codex oturumuna verilmiş, ham yanıt dosya yoluyla içe aktarılmıştır. Oluşan test, kaydın ardından görünen yer iminin adresini açık sayfayla karşılaştırır. Bu kontrol referans senaryosundaki beklenen davranışı karşılar. Referans somut bir örnek adres (`https://example.org/`) verirken model testi herhangi bir açık sayfaya uygulanabilir. Testte ek bir ürün kuralı yoktur. Bu gözlem tek gereksinime aittir. Firefox üzerinde tarayıcı ürün testi yürütülmemiştir.

## Doğrulama

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

İkinci hafta sonunda BM-01, BM-02 ve BM-03 her iki yöntemle çalıştırıldı. BM-04 ve BM-05 sonraki değerlendirme için ayrıldı.
