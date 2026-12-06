# llm-test-uretimi

Yazılım gereksinimlerinden büyük dil modelleriyle test senaryoları üreten ekip projesi.

İlk hafta uygulaması, Firefox masaüstü yer imleri için tek bir gereksinimi modele verir. Üretilen üst düzey testin önkoşulu, işlemi ve beklenen sonucu tarayıcıda okunabilir. Kaydedilmiş BM-01 örneğini açmak için Python yeterlidir. Uygulama Python 3.14 ile denenmiştir ve yalnızca standart kütüphaneyi kullanır.

## Uygulamayı açma

Windows PowerShell'de depo klasöründen çalıştırın. İlk komut yalnızca sanal ortamı henüz oluşturmamış ekip üyeleri içindir.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe app/arayuz.py
```

Yerel adres terminale yazılır ve tarayıcı açılır. BM-01'i seçip **Göster** düğmesine basın. **JSON indir** aynı testleri dosya olarak verir. BM-02'yi seçince henüz sonuç üretilmediğini görebilirsiniz. **Elle yazılmış örneği aç** bağlantısı, arayüz geliştirmesinde kullanılan örnek veriyi gösterir. Sunucuyu kapatmak için terminalde Ctrl+C kullanın.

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

İkinci haftada doğrudan istemle üretime karşılaştırma olarak GHL eklenecektir. Önce gereksinime uygun test tasarım tekniği seçilecek, ardından bu teknikle senaryo üretilecektir.
