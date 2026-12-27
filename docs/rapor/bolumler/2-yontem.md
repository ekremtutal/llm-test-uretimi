# Önerilen Yöntem

Bu bölümde önce sistemin genel yapısını anlatıyoruz. Ardından kullandığımız veriyi, temel aldığımız yöntemleri, önerdiğimiz GHL+ eleme adımını, değerlendirme ölçütlerini ve uygulamanın teknik ayrıntılarını sırayla açıklıyoruz.

## Genel Yapı

Geliştirdiğimiz sistem dört ana parçadan oluşuyor (@@mimari). *Üretim bileşeni* gereksinim belgesini alıp, seçilen yönteme göre dil modelinden yüksek seviyeli test senaryoları istiyor. *Eleme bileşeni*, GHL-F'nin ürettiği senaryolara önerdiğimiz iki aşamalı elemeyi uyguluyor. *Ölçüm bileşeni* üretilen senaryoları insanların yazdığı senaryolarla embedding benzerliği üzerinden karşılaştırıyor. *Deney ve arayüz bileşeni* ise bütün yöntemleri aynı veride tekrar tekrar çalıştırıyor, sonuçları dosyaya yazıyor ve bir web sayfasında gösteriyor.

[[SEKIL:mimari]]

Parçaları birbirinden bağımsız modüller olarak yazdık. Üretimde kullanılan model, istemci adını verdiğimiz küçük bir arayüzün arkasında duruyor. İstemcinin iki işi var: `uret(istem, sema)` ile metin üretmek ve `gom(metinler)` ile metinleri vektöre çevirmek. Bu sayede aynı yöntem kodu Gemini, Claude ya da testlerde kullandığımız sahte bir istemciyle hiç değiştirilmeden çalışabiliyor. Nitekim Gemini ile başladığımız deneyi, kodun mantığına dokunmadan Claude'a taşıyabildik.

## Veri Kümesi

Sonuçlarımızı temel aldığımız makaleyle aynı zeminde yorumlayabilmek için makalenin kullandığı Mozilla verilerinden yer imleri (Bookmarks) özelliğini seçtik [@masuda2026; @mozilla]. Bu seçimin üç nedeni var. Birincisi, veri herkese açık; ekip dışından biri deneyi aynı veriyle tekrarlayabilir. İkincisi, makalede Mozilla verisinde recall değerinin Bluetooth verisine göre çok daha düşük kaldığı bildiriliyor; yani iyileştirmeye en çok ihtiyaç duyulan yer burası [@masuda2026]. Üçüncüsü, yer imleri özelliği ekleme, silme, taşıma, klasörleme, içe ve dışa aktarma gibi birbiriyle etkileşen pek çok fonksiyon içeriyor. Bu da fonksiyon kombinasyonlarını kullanan GHL-F'yi denemek için uygun bir ortam.

*Gereksinim belgesi* olarak Mozilla wiki'sindeki "Bookmarks Use Cases" sayfasını kullandık. Sayfanın HTML içeriğini indirdik, gezinme menüleri ve sayfa altlıkları gibi içerikle ilgisi olmayan kısımları çıkardık ve kalan ana metni düz metne çevirdik (`tools/mozilla_veri.py`). Ortaya 8.146 kelimelik bir metin çıktı. Makale aynı sayfa için 4.078 kelime bildiriyor [@masuda2026]. Wiki sayfaları zamanla değiştiği ve makale hangi tarihteki sürümü kullandığını belirtmediği için sayfanın bugünkü halini kullandık. Belgenin uzun olması, modelin bütün belgeyi tek bir istemde işlemesi gerektiği anlamına geliyor. Bu da özellikle zero-shot yöntemini zorluyor.

*Gerçek (truth) senaryoları* Mozilla arşivindeki "Test Case Matrix for Bookmarks" sayfasından aldık. Sayfada 30 satırlık bir test matrisi var; her satırda bir test adı, ilgili özellik ve bir açıklama bulunuyor. Senaryoları ayıklarken önceden belirlediğimiz tek bir kural uyguladık: açıklaması boş olan ve "not implemented" (gerçekleştirilmedi) diye işaretlenmiş satırları dışarıda bıraktık. Bu kuralla geriye 21 senaryo kaldı. Makale bu özellik için 22 senaryo bildiriyor ama nasıl saydığını açıklamıyor. Açıklaması olan "Rename bookmark inline - not implemented" satırını da sayarsak sayı 22 oluyor. Henüz yapılmamış bir işlevi doğru cevap kabul etmek mantıklı gelmediği için bu satırı dışarıda bıraktık ve gerekçesini ayrıca kaydettik (`data/mozilla/bookmarks/NOT.md`). @@veri kullandığımız veriyi özetliyor.

[[TABLO:veri]]

Truth senaryolar oldukça kısa ve genel cümleler. Örneğin: "Verify that bookmarks are properly added to bookmarks file and appear in all access points." Dil modelinin teknik başına ürettiği senaryolar ise genellikle çok daha ayrıntılı. Bu fark, eşleştirmede çıkan benzerlik değerlerini doğrudan etkiliyor. Değerlendirme kısmında eşik eğrisini neden ayrıca verdiğimizin bir nedeni de bu.

## Temel Yöntemler

Karşılaştırma için makaledeki üç yöntemi yeniden uyguladık [@masuda2026]. Üçünde de istem metinleri makaledeki İngilizce metinlerin aynısı. Bu metinler `prompts/makale/` klasöründe duruyor (@@istemler).

*Zero-shot yöntemi* tek bir model çağrısından oluşuyor. Gereksinim belgesi isteme ekleniyor ve modelden normal ve hatalı durumları da kapsayan, olabildiğince çok test senaryosu çıkarması isteniyor. Bu yöntem, hiçbir test tasarım bilgisi verilmediğinde modelin neler üretebildiğini gösteren bir başlangıç noktası.

*GHL yöntemi* iki adımlı. Birinci adımda modelden, belgeye uygun aday test tasarım tekniklerini ISO/IEC/IEEE 29119-4:2021'e göre olabildiğince çok listelemesi isteniyor [@iso29119_4]. Model belgeye uygun bir teknik bulamazsa standarttaki yaygın teknikleri listelemesi isteniyor. Model bazen aynı tekniği iki kez ya da fazladan boşluklarla yazabildiği için, gelen listedeki boşlukları düzeltip tekrarları atıyor ve sırayı koruyoruz. İkinci adımda listedeki her teknik için ayrı bir istem hazırlanıyor: "Gereksinim belgesinden, normal ve hatalı durumlar dahil, *X* tekniğine göre olabildiğince çok test senaryosu çıkar." Her senaryoyu, hangi teknikten geldiği bilgisiyle birlikte saklıyoruz.

*GHL-F yöntemi* GHL'nin bütün çıktısına ek olarak bir istem daha gönderiyor. Bu istemde modelden belgenin her bölümündeki fonksiyonları bulması ve bu fonksiyonların kombinasyonlarını test senaryosu olarak yazması isteniyor. GHL-F'nin çıktısı, GHL senaryolarıyla fonksiyon kombinasyonu senaryolarının birleşimi. Deneyde GHL ve GHL-F aynı model çağrılarını paylaşıyor. Böylece ikisi arasındaki fark yalnızca fonksiyon kombinasyonu isteminin katkısını gösteriyor.

[[SEKIL:istemler]]

Makaledeki uygulamadan iki noktada ayrıldık. Birincisi, makale ikinci bir girdi olarak şirketin test stratejisi belgesini kullanıyor [@masuda2026]. Mozilla için böyle bir belge yayımlanmadığından biz bu girdiyi kullanmadık. İkincisi, model yanıtlarını programla güvenilir şekilde işleyebilmek için her istemin sonuna, yanıtın belirli bir JSON şemasına uygun verilmesini isteyen bir cümle ekledik. Şemada her senaryo, doğrulanan davranışı anlatan tek bir İngilizce cümle olarak tanımlı. Yanıt geçerli JSON değilse aynı istemi bir kez daha gönderiyoruz. İki denemede de geçerli yanıt gelmezse o yöntem için hata kaydediliyor ve deney diğer yöntemlerle devam ediyor.

## GHL+: Önerilen Eleme Adımı

GHL+ yöntemi, GHL-F'nin ürettiği senaryolara üçüncü bir adım ekliyor. Amacımız, GHL-F'nin yüksek recall değerini olabildiğince koruyup test mühendisinin okumak zorunda kalacağı gereksiz senaryoları azaltmaktı. Eleme iki alt adımdan oluşuyor ve bu sırayla uygulanıyor: önce anlamsal tekilleştirme (3a), sonra dayanak kontrolü (3b). @@akis GHL+ akışını gösteriyor.

[[SEKIL:akis]]

### Anlamsal Tekilleştirme

GHL her teknik için ayrı istem kullandığından, farklı tekniklerden birbirine çok benzeyen senaryolar geliyor. Örneğin "eşdeğerlik sınıfları" ve "sınır değer analizi" istemleri, geçerli bir yer imi adının kabul edildiğini test eden neredeyse aynı cümleleri üretebiliyor. Bu tekrarlar recall değerine bir şey katmıyor, ama precision değerini düşürüyor ve okuma yükünü artırıyor.

Anlamsal tekilleştirme bu tekrarları embedding benzerliğiyle buluyor. Abbas ve arkadaşlarının büyük veri kümelerinde anlamca aynı örnekleri bulmak için kullandığı yaklaşıma benzer şekilde [@abbas2023], her senaryonun embedding vektörünü hesaplıyor ve senaryoları üretildikleri sırayla tek tek ele alıyoruz. İlk senaryo her zaman korunuyor. Sonraki her senaryo için, o ana kadar korunan senaryolarla arasındaki en yüksek kosinüs benzerliğine bakıyoruz. Bu değer tekrar eşiği τ'ya eşit ya da ondan büyükse senaryoyu en çok benzediği korunan senaryonun tekrarı sayıp eliyoruz; değilse koruyoruz. Elenen her senaryo için hangi senaryonun tekrarı olduğunu ve benzerlik değerini kaydediyoruz. Böylece eleme kararlarına sonradan bakılabiliyor.

Tekrar eşiğini deneyden önce τ = 0,90 olarak sabitledik. Eşiği bilerek truth senaryolara bakmadan seçtik. Eşiği truth senaryolara göre ayarlasaydık, sonuçları ölçtüğümüz veriye uydurmuş olurduk. 0,90, eşleşme için kullanılan 0,7'den belirgin şekilde yüksek; yani yalnızca anlamca neredeyse aynı olan senaryolar birleştiriliyor. Eşiğin etkisini görmek için 0,85 ve 0,95 değerlerinde kaç senaryonun kaldığını da raporladık, ama bu değerler yöntemin bir parçası değil.

Senaryo sayısı *n* olduğunda algoritma en kötü durumda O(n²) benzerlik hesabı yapıyor. GHL-F tek bir koşuda binlerce senaryo üretebildiği için benzerlik matrisini tek bir matris çarpımıyla önceden hesapladık. Vektörler birim uzunluğa getirildiğinden iki vektörün iç çarpımı doğrudan kosinüs benzerliğini veriyor. Bu hızlı yolun sonucunun basit Python uygulamasıyla aynı çıktığını birim testleriyle doğruladık. 4.100 senaryo ve 768 boyutlu vektörlerle tekilleştirme yaklaşık 0,6 saniye sürüyor.

### Dayanak Kontrolü

Dil modelleri kaynak metinde olmayan bilgiler üretebiliyor [@ji2023]. Test senaryosu üretiminde bu, gereksinim belgesinde tanımlanmamış bir sınır değer, hata mesajı ya da özellik içeren senaryolar olarak karşımıza çıkıyor. Dayanak kontrolü bu senaryoları ayıklamak için var. Manakul ve arkadaşları halüsinasyonun modelin kendi çıktılarına bakılarak bulunabileceğini göstermişti [@manakul2023]. Bizim durumumuzda kaynak belge zaten elimizde olduğu için, her senaryonun belgede bir dayanağı olup olmadığını doğrudan modele sormak hem daha basit hem de daha kolay açıklanabilir bir yol.

Tekilleştirmeden sonra kalan senaryoları 20'şerli gruplara ayırıyoruz. Her grup için hazırladığımız istemde gereksinim belgesi ve numaralanmış senaryo listesi birlikte veriliyor. Modelden her senaryo için, test ettiği davranışın belgede tanımlı olup olmadığını ya da belgeden doğrudan çıkıp çıkmadığını *evet* ya da *hayır* olarak, kısa bir gerekçeyle söylemesini istiyoruz (@@istemler). Yanıt burada da bir JSON şemasına bağlı: her karar bir senaryo numarası, doğru/yanlış biçiminde bir dayanak değeri ve bir gerekçe metninden oluşuyor. Dayanağı olmadığı söylenen senaryolar eleniyor.

Bu adımda iki tasarım kararı önemli. Birincisi grup boyutu. Her senaryo için ayrı çağrı yapmak binlerce çağrı demek ve çok yavaş. Bütün senaryoları tek çağrıda vermek ise modelin uzun listede bazı senaryoları atlamasına yol açabilir. 20'li grupları bu iki uç arasında bir denge olarak seçtik. İkincisi, eksik kararların ne olacağı. Model bir senaryo için karar vermezse ya da geçersiz bir değer döndürürse senaryoyu *koruyoruz*. Zheng ve arkadaşları, hakem olarak kullanılan dil modellerinin konum ve uzunluk yanlılığı gibi sistematik eğilimler gösterebildiğini bildirmişti [@zheng2023]. Kararsız kalınan durumda senaryoyu korumak, hakemin hatasının recall değerini düşürmesini engelliyor. Yani eleme adımı yalnızca modelin açıkça "dayanağı yok" dediği senaryoları atıyor.

### Alt Adımların Ayrı Ölçülmesi

İki alt adımın her birinin katkısını görebilmek için GHL+'ı üç şekilde çalıştırdık: yalnızca tekilleştirme (GHL+ tekil), yalnızca dayanak kontrolü (GHL+ dayanak) ve ikisi birlikte (GHL+). Bu tür bir *ablasyon* çalışması, iyileşmenin hangi parçadan geldiğini ve parçaların birbirini tamamlayıp tamamlamadığını gösteriyor. Üç biçim de aynı GHL-F çıktısı üzerinde çalışıyor; dolayısıyla aralarındaki fark yalnızca eleme kararlarından geliyor.

## Değerlendirme

Değerlendirmede makaledeki tanımları kullandık [@masuda2026]. Üretilen her senaryoyu ve her truth senaryoyu embedding vektörüne çevirip, her üretilen–truth çifti için kosinüs benzerliğini hesaplıyoruz. Benzerliği eşik değerine eşit ya da ondan büyük olan çiftleri eşleşme kabul ediyoruz. Buna göre dört sayı tanımlıyoruz:

- *A*: truth senaryo sayısı (bu çalışmada 21),
- *B*: üretilen senaryo sayısı,
- *C*: en az bir üretilen senaryoyla eşleşen truth senaryo sayısı,
- *D*: en az bir truth senaryoyla eşleşen üretilen senaryo sayısı.

Precision, recall ve F1 bu sayılardan şöyle hesaplanıyor:

[[DENKLEM:metrikler]]

Precision, üretilen senaryoların ne kadarının gerçek bir test ihtiyacına karşılık geldiğini; recall ise gerçek test ihtiyaçlarının ne kadarının üretilen senaryolarla karşılandığını gösteriyor. F1 bu ikisinin harmonik ortalaması ve biri çok düşükse o da düşük kalıyor. Makaledeki gibi üretim oranını (B/A) da verdik. Bu değer, bir test mühendisinin her truth senaryo başına kaç senaryo okuması gerektiğini gösteriyor.

Ana eşiği makaledeki gibi 0,7 aldık [@masuda2026]. Ancak biz farklı bir embedding modeli kullandığımız için aynı sayısal eşik aynı anlama gelmeyebilir. Bu yüzden sonuçları 0,60 ile 0,80 arasında 0,05 aralıklarla beş eşik değeri için ayrıca hesapladık ve bunu *eşik eğrisi* olarak verdik. Eşik değiştikçe yöntemlerin sıralaması değişmiyorsa, sonuç eşik seçimine bağlı değil demektir.

Embedding benzerliği ölçümü tamamen otomatik hale getiriyor, ama iki cümlenin gerçekten aynı testi anlatıp anlatmadığını her zaman doğru yakalayamıyor. Bunu kontrol etmek için ilk koşudaki GHL+ sonuçlarından benzerliği 0,65–0,75 arasında olan, yani eşiğe yakın on eşleşme seçtik ve ekip olarak elle incelemek üzere bir tabloya yazdık (`deney/claude/esik_civari.md`).

Dil modelleri aynı istem için her seferinde farklı yanıt verebiliyor. Makale sıcaklık (temperature) değerini 0 alarak bu değişkenliği azaltmış [@masuda2026]. Bizim kullandığımız komut satırı arayüzü sıcaklığı ayarlamaya izin vermediği için her yöntemi üç kez bağımsız olarak çalıştırdık ve sonuçları *ortalama ± standart sapma* olarak verdik. Bu sayede sonuçlardaki farkın yöntemden mi yoksa rastlantıdan mı geldiğini görebiliyoruz. Son olarak her yöntemin toplam model çağrısı sayısını, süresini ve token kullanımını da kaydettik.

## Modeller ve Uygulama Ayrıntıları

*Üretim modeli.* Test senaryolarını üretmek ve dayanak kontrolünü yapmak için Anthropic'in Claude Haiku modelini kullandık [@anthropic_models]. Haiku, makalede kullanılan GPT-4o mini gibi küçük ve hızlı model sınıfında. Modeli Claude Code komut satırının etkileşimsiz kipiyle (`claude -p`) çağırdık [@claude_code_docs]. Bu kipte yanıtın belirli bir JSON şemasına uyması zorunlu tutulabiliyor ve sonuç yapılandırılmış olarak geri dönüyor. Her çağrıda modelin araç kullanmasını kapattık, oturum geçmişinin kaydedilmesini engelledik ve çağrıları boş bir geçici klasörde çalıştırdık. Böylece model yalnızca istemde verdiğimiz bilgiyle yanıt verdi. Kısa bir sistem istemiyle de modelden yalnızca istenen JSON biçiminde yanıt vermesini istedik.

*Embedding modeli.* Benzerlik ölçümü ve tekilleştirme için Sentence-BERT ailesinden `all-mpnet-base-v2` modelini kullandık [@reimers2019]. Modeli ONNX biçiminde indirip bilgisayarda çalıştırdık; ağ üzerinden hiçbir hizmete istek gitmiyor. Her metnin en fazla 384 belirteci (token) alınıyor, modelin çıktısındaki belirteç vektörlerinin ortalaması (mean pooling) hesaplanıyor ve çıkan 768 boyutlu vektör birim uzunluğa getiriliyor. Makale OpenAI'nin text-embedding-3-small modelini kullanmıştı [@masuda2026]. Embedding modelimizin farklı olması, değerlendirme kısmında anlattığımız eşik eğrisini vermemizin başlıca nedeni.

*İlk deneme.* Deneye önce Google'ın Gemini modeliyle ve Gemini embedding modeliyle başladık [@gemini_docs]. Ücretsiz katmanda üretim modeli için günlük istek sınırı 20, embedding için ise 1.000 metin. GHL tek bir koşuda yirmiden fazla teknik ve binlerce senaryo ürettiği için deneyi bu sınırlar içinde bitiremedik. Bu denemenin ham kayıtlarını silmedik, `deney/gemini/` klasöründe duruyor; ama sonuçlara katmadık.

*Kayıt ve tekrarlanabilirlik.* Her model çağrısının istemi, ham yanıtı, süresi, token kullanımı ve modelin bildirdiği sürüm bilgisi deney klasörüne yazılıyor. Deney yeniden çalıştırıldığında aynı istemin yanıtı diskten okunuyor ve modele tekrar sorulmuyor. Embedding vektörleri de model adına göre ayrı bir önbellek dosyasında tutuluyor. Bu sayede yarıda kalan bir deney kaldığı yerden devam edebiliyor ve bütün sonuçlar sonradan kontrol edilebiliyor.

*Paralel çalışma.* GHL'nin teknik başına çağrıları ve dayanak kontrolünün grupları birbirinden bağımsız. Bu çağrıları aynı anda en fazla dört iş parçacığıyla çalıştırdık ve sonuçların sırasını koruduk. Kayıt dosyasına yazma işlemi bir kilitle korunuyor; böylece paralel çağrılar birbirinin kaydını bozmuyor.

*Yazılım ve testler.* Uygulamayı Python ile yazdık. Yöntem, eleme, ölçüm ve deney modüllerinin her biri için birim testleri var. Testlerde gerçek model yerine, istemlere göre önceden belirlenmiş yanıtlar veren sahte istemciler kullanılıyor. Toplam 86 birim testinin hepsi başarıyla geçiyor. Deney sonuçlarını, mevcut web arayüzüne eklediğimiz bir sayfada yöntem yöntem gösteriyoruz. Bu sayfada her yöntemin ürettiği senaryolara, GHL+'ın elediği senaryolara ve eleme gerekçelerine bakılabiliyor.

## Deney Düzeni

Deneyi aşağıdaki sırayla üç kez bağımsız olarak çalıştırdık. Her koşuda önce zero-shot, sonra GHL ve GHL-F senaryoları üretiliyor. GHL-F çıktısının vektörleri hesaplanıyor ve tekrar eşiğinin etkisini görmek için 0,85, 0,90 ve 0,95 eşiklerinde kalan senaryo sayıları kaydediliyor. Ardından GHL+'ın üç biçimi aynı GHL-F çıktısı üzerinde çalıştırılıyor. Her yöntem için ana eşikte (0,7) ve eşik eğrisindeki beş değerde ölçüm yapılıyor. Böylece her koşuda altı yöntem biçimi (zero-shot, GHL, GHL-F, GHL+ tekil, GHL+ dayanak ve GHL+) aynı truth kümesiyle karşılaştırılıyor. Üç koşu bittiğinde bütün ölçüleri ortalama ve standart sapma olarak özetliyor; sonuç tablolarını, eşik eğrisi verisini ve eşiğe yakın eşleşme örneklerini ayrı dosyalara yazıyoruz.

GHL+ biçimlerinin süresini ve çağrı sayısını hesaplarken, üzerine kuruldukları GHL-F'nin süresini ve çağrı sayısını da ekledik. Bunu GHL+'ın gerçekte ne kadar ek maliyet getirdiğini adil şekilde göstermek için yaptık: GHL+'ı çalıştıran biri, GHL-F'nin bütün adımlarını da çalıştırmış oluyor.
