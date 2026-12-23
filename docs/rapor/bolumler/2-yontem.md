# Önerilen Yöntem

Bu bölümde önce sistemin genel yapısı, ardından kullanılan veri, temel alınan yöntemler, önerdiğimiz GHL+ eleme adımı, değerlendirme ölçütleri ve uygulamanın teknik ayrıntıları anlatılmaktadır.

## Genel Yapı

Geliştirilen sistem dört ana bileşenden oluşur (Şekil 2.1). *Üretim bileşeni*, gereksinim belgesini alıp seçilen yönteme göre büyük dil modelinden yüksek seviyeli test senaryoları ister. *Eleme bileşeni*, GHL-F'nin ürettiği senaryolara önerdiğimiz iki aşamalı eleme adımını uygular. *Ölçüm bileşeni*, üretilen senaryoları insan yazımı senaryolarla embedding benzerliği üzerinden karşılaştırır. *Deney ve arayüz bileşeni* ise bütün yöntemleri aynı veride tekrar tekrar çalıştırır, sonuçları dosyaya yazar ve bir web sayfasında gösterir.

[[SEKIL:mimari]]

Bileşenler birbirinden bağımsız modüller olarak yazılmıştır. Üretim için kullanılan model, istemci adını verdiğimiz küçük bir arayüzün arkasındadır: istemci `uret(istem, sema)` çağrısıyla metin üretir ve `gom(metinler)` çağrısıyla metinleri vektöre çevirir. Böylece aynı yöntem kodu Gemini, Claude veya testlerde kullanılan sahte bir istemciyle değişiklik yapılmadan çalışabilir. Bu tasarım sayesinde Gemini ile başlayan deney, kod mantığına dokunulmadan Claude'a taşınabilmiştir.

## Veri Kümesi

Sonuçlarımızın temel aldığımız makaleyle aynı ölçekte yorumlanabilmesi için makalenin kullandığı Mozilla verilerinden yer imleri (Bookmarks) özelliği seçilmiştir [@masuda2026; @mozilla]. Bu seçimin üç nedeni vardır. Birincisi, veri herkese açıktır; ekip dışından biri deneyi aynı veriyle tekrarlayabilir. İkincisi, makalede Mozilla verisinde recall değerinin Bluetooth verisine göre çok daha düşük kaldığı bildirilmiştir; bu, iyileştirmeye en çok ihtiyaç duyulan durumdur [@masuda2026]. Üçüncüsü, yer imleri özelliği ekleme, silme, taşıma, klasörleme, içe ve dışa aktarma gibi birbiriyle etkileşen pek çok fonksiyon içerir; bu da fonksiyon kombinasyonlarını kullanan GHL-F için uygun bir sınama ortamı oluşturur.

*Gereksinim belgesi* olarak Mozilla wiki'sindeki "Bookmarks Use Cases" sayfası kullanılmıştır. Sayfanın HTML içeriği indirilmiş, gezinme menüleri ve sayfa altlıkları gibi içerik dışı bölümler çıkarılmış ve geriye kalan ana metin düz metne dönüştürülmüştür (`tools/mozilla_veri.py`). Ortaya çıkan metin 8.146 kelimedir. Makale aynı sayfa için 4.078 kelime bildirmektedir [@masuda2026]; wiki sayfaları zamanla değiştiği ve makale kullandığı sürümün tarihini vermediği için sayfanın bugünkü sürümü kullanılmıştır. Belgenin uzun olması, modelin bütün belgeyi tek istemde işlemesi gerektiği anlamına gelir; bu durum özellikle zero-shot yöntemi için zorlayıcıdır.

*Gerçek (truth) senaryolar* Mozilla'nın arşivindeki "Test Case Matrix for Bookmarks" sayfasından alınmıştır. Bu sayfada 30 satırlık bir test matrisi bulunur; her satırda bir test adı, ilgili özellik ve bir açıklama yer alır. Senaryoları ayıklarken önceden belirlenmiş tek bir kural uygulanmıştır: açıklaması boş olan satırlar ve "not implemented" (gerçekleştirilmedi) olarak işaretlenmiş satırlar dışarıda bırakılır. Bu kural sonucunda 21 senaryo kalmıştır. Makale bu özellik için 22 senaryo bildirir ancak sayım kuralını vermez. Açıklaması bulunan "Rename bookmark inline - not implemented" satırı da sayılsaydı sayı 22 olurdu. Henüz gerçekleştirilmemiş bir işlevi doğru cevap olarak kabul etmek mantıklı olmadığından bu satır dışarıda bırakılmış ve gerekçesiyle birlikte kayda geçirilmiştir (`data/mozilla/bookmarks/NOT.md`). Tablo 2.1 kullanılan veriyi özetlemektedir.

[[TABLO:veri]]

Truth senaryolar oldukça kısa ve genel cümlelerdir; örneğin "Verify that bookmarks are properly added to bookmarks file and appear in all access points." Buna karşılık bir dil modelinin teknik başına ürettiği senaryolar çoğunlukla daha ayrıntılıdır. Bu fark, eşleştirmede kullanılan benzerlik değerlerini doğrudan etkiler ve değerlendirme bölümünde eşik eğrisinin neden raporlandığını açıklar.

## Temel Yöntemler

Karşılaştırmada makaledeki üç yöntem yeniden uygulanmıştır [@masuda2026]. Üç yöntemde de istem metinleri makaledeki İngilizce metinlerin aynısıdır; bu metinler `prompts/makale/` klasöründe saklanmaktadır (Şekil 2.2).

*Zero-shot yöntemi* tek bir model çağrısından oluşur. Gereksinim belgesi isteme eklenir ve modelden normal ve hatalı durumları da kapsayan, olabildiğince çok test senaryosu çıkarması istenir. Bu yöntem, herhangi bir test tasarım bilgisi kullanılmadığında modelin ne üretebildiğini gösteren bir taban çizgisidir.

*GHL yöntemi* iki adımdan oluşur. Birinci adımda modelden, belgeye uygun aday test tasarım tekniklerini ISO/IEC/IEEE 29119-4:2021 çerçevesinde olabildiğince çok listelemesi istenir [@iso29119_4]. Model belge için uygun bir teknik bulamazsa standarttaki yaygın teknikleri listelemesi istenir. Model zaman zaman aynı tekniği iki kez ya da fazladan boşluklarla yazabildiği için, gelen liste boşluklar normalleştirilerek tekilleştirilir ve sırası korunur. İkinci adımda listedeki her teknik için ayrı bir istem hazırlanır: "Gereksinim belgesinden, normal ve hatalı durumlar dahil, *X* tekniğine göre olabildiğince çok test senaryosu çıkar." Her senaryo, hangi teknikten geldiği bilgisiyle birlikte saklanır.

*GHL-F yöntemi*, GHL'nin bütün çıktısına ek olarak tek bir istem daha gönderir. Bu istemde modelden belgenin her bölümündeki fonksiyonları çıkarması ve bu fonksiyonların kombinasyonlarını test senaryosu olarak oluşturması istenir. GHL-F'nin çıktısı GHL senaryoları ile fonksiyon kombinasyonu senaryolarının birleşimidir. Deneyde GHL ile GHL-F aynı model çağrılarını paylaşır; böylece aralarındaki fark yalnızca fonksiyon kombinasyonu isteminin katkısını gösterir.

[[SEKIL:istemler]]

Makaledeki uygulamadan iki noktada ayrılınmıştır. Birincisi, makale ikinci bir girdi olarak kuruluşun test stratejisi belgesini kullanmaktadır [@masuda2026]. Mozilla verisi için böyle bir belge yayımlanmadığından bu girdi çıkarılmıştır. İkincisi, model yanıtlarının programla güvenilir biçimde işlenebilmesi için her istemin sonuna, yanıtın belirli bir JSON şemasına uygun verilmesini isteyen bir cümle eklenmiştir. Şemada her senaryo, doğrulanan davranışı anlatan tek bir İngilizce cümle olarak tanımlanır. Yanıt geçerli JSON değilse aynı istem bir kez daha gönderilir; iki denemede de geçerli yanıt alınamazsa o yöntem için hata kaydedilir ve deney diğer yöntemlerle devam eder.

## GHL+: Önerilen Eleme Adımı

GHL+ yöntemi, GHL-F'nin ürettiği senaryolara üçüncü bir adım ekler. Bu adımın amacı, GHL-F'nin yüksek recall değerini olabildiğince korurken, test mühendisinin okumak zorunda kalacağı gereksiz senaryoları azaltmaktır. Eleme iki alt adımdan oluşur ve bu sırayla uygulanır: önce anlamsal tekilleştirme (3a), sonra dayanak kontrolü (3b). Şekil 2.3 GHL+ akışını göstermektedir.

[[SEKIL:akis]]

### Anlamsal Tekilleştirme

GHL'nin teknik başına ayrı istem kullanması, farklı tekniklerden çok benzer senaryoların gelmesine neden olur. Örneğin "eşdeğerlik sınıfları" ve "sınır değer analizi" istemleri, geçerli bir yer imi adının kabul edildiğini sınayan neredeyse aynı cümleleri üretebilir. Bu tür tekrarlar recall değerine katkı sağlamaz, ancak precision değerini düşürür ve okuma yükünü artırır.

Anlamsal tekilleştirme adımı bu tekrarları embedding benzerliğiyle bulur. Abbas ve arkadaşlarının büyük veri kümelerinde anlamca aynı örnekleri bulmak için kullandığı yaklaşıma benzer biçimde [@abbas2023], her senaryonun embedding vektörü hesaplanır ve senaryolar üretildikleri sırayla tek tek ele alınır. İlk senaryo her zaman korunur. Sonraki her senaryo için, o ana kadar korunan senaryolarla arasındaki en yüksek kosinüs benzerliği hesaplanır. Bu değer tekrar eşiği τ'ya eşit veya ondan büyükse senaryo en çok benzediği korunan senaryonun tekrarı sayılır ve elenir; değilse korunur. Elenen her senaryo için hangi senaryonun tekrarı olduğu ve benzerlik değeri kaydedilir; böylece eleme kararı sonradan incelenebilir.

Tekrar eşiği deneyden önce τ = 0,90 olarak sabitlenmiştir. Eşik bilerek truth senaryolarına bakılmadan seçilmiştir: eşik truth senaryolarına göre ayarlansaydı, sonuçlar ölçtüğümüz veriye uydurulmuş olurdu. 0,90 değeri, eşleşme için kullanılan 0,7 eşiğinden belirgin biçimde yüksektir; yani yalnızca anlamca neredeyse aynı olan senaryolar birleştirilir. Eşiğin etkisini göstermek için 0,85 ve 0,95 değerlerinde kaç senaryonun kaldığı da raporlanmıştır, ancak bu değerler yöntemin parçası değildir.

Algoritmanın karmaşıklığı, senaryo sayısı *n* olmak üzere en kötü durumda O(n²) benzerlik hesabıdır. GHL-F tek bir koşuda binlerce senaryo üretebildiği için, benzerlik matrisi tek bir matris çarpımıyla önceden hesaplanmıştır. Vektörler birim uzunluğa getirildiğinden iki vektörün iç çarpımı doğrudan kosinüs benzerliğini verir. Bu hızlı yolun sonucunun basit Python uygulamasıyla aynı olduğu birim testleriyle doğrulanmıştır; 4.100 senaryo ve 768 boyutlu vektörlerle tekilleştirme yaklaşık 0,6 saniye sürmektedir.

### Dayanak Kontrolü

Dil modelleri kaynak metinde bulunmayan bilgileri üretebilir [@ji2023]. Test senaryosu üretiminde bu, gereksinim belgesinde tanımlanmamış bir sınır değer, hata mesajı ya da özellik içeren senaryolar biçiminde ortaya çıkar. Dayanak kontrolü adımı bu senaryoları ayıklamayı amaçlar. Manakul ve arkadaşları halüsinasyonun modelin kendi çıktıları üzerinden saptanabileceğini göstermiştir [@manakul2023]; bizim durumumuzda kaynak belge zaten elimizde olduğundan, her senaryonun belgede dayanağı olup olmadığını doğrudan modele sormak daha basit ve açıklanabilir bir yoldur.

Tekilleştirmeden sonra kalan senaryolar 20'şerli gruplara ayrılır. Her grup için hazırlanan istemde, gereksinim belgesi ve numaralandırılmış senaryo listesi birlikte verilir. Modelden her senaryo için, sınadığı davranışın belgede tanımlı olup olmadığını ya da belgeden doğrudan çıkıp çıkmadığını *evet* veya *hayır* olarak, kısa bir gerekçeyle bildirmesi istenir (Şekil 2.2). Yanıt da bir JSON şemasına bağlıdır: her karar senaryo numarası, mantıksal bir dayanak değeri ve gerekçe metninden oluşur. Dayanağı olmadığı bildirilen senaryolar elenir.

Bu adımda iki tasarım kararı önemlidir. Birincisi, grup boyutudur. Her senaryo için ayrı bir çağrı yapmak binlerce çağrı gerektirir ve çok yavaştır; bütün senaryoları tek çağrıda vermek ise modelin uzun listelerde bazı senaryoları atlamasına yol açabilir. 20'li gruplar bu iki uç arasında bir denge olarak seçilmiştir. İkincisi, eksik kararların nasıl ele alınacağıdır. Model bir senaryo için karar vermezse ya da geçersiz bir değer döndürürse senaryo *korunur*. Zheng ve arkadaşları, hakem olarak kullanılan dil modellerinin konum ve uzunluk yanlılığı gibi sistematik eğilimler gösterebildiğini bildirmiştir [@zheng2023]. Belirsiz durumda senaryoyu korumak, hakemin hatasının recall değerini düşürmesini önler; yani eleme adımı yalnızca modelin açıkça "dayanağı yok" dediği senaryoları atar.

### Alt Adımların Ayrı Ölçülmesi

Önerilen iki alt adımın her birinin katkısını görebilmek için GHL+ üç biçimde çalıştırılmıştır: yalnızca tekilleştirme (GHL+ tekil), yalnızca dayanak kontrolü (GHL+ dayanak) ve ikisi birlikte (GHL+). Bu tür bir *ablasyon* çalışması, iyileşmenin hangi bileşenden geldiğini ve bileşenlerin birbirini tamamlayıp tamamlamadığını gösterir. Üç biçim de aynı GHL-F çıktısı üzerinde çalışır; dolayısıyla aralarındaki fark yalnızca eleme kararlarından kaynaklanır.

## Değerlendirme

Değerlendirme, makaledeki tanımlarla yapılmıştır [@masuda2026]. Üretilen her senaryo ve her truth senaryo embedding vektörüne çevrilir ve her üretilen–truth çifti için kosinüs benzerliği hesaplanır. Benzerliği eşik değerine eşit veya ondan büyük olan çiftler eşleşme kabul edilir. Buna göre dört sayı tanımlanır:

- *A*: truth senaryo sayısı (bu çalışmada 21),
- *B*: üretilen senaryo sayısı,
- *C*: en az bir üretilen senaryoyla eşleşen truth senaryo sayısı,
- *D*: en az bir truth senaryoyla eşleşen üretilen senaryo sayısı.

Bu sayılardan precision, recall ve F1 değerleri şöyle hesaplanır:

[[DENKLEM:metrikler]]

Precision, üretilen senaryoların ne kadarının gerçek bir test ihtiyacına karşılık geldiğini; recall ise gerçek test ihtiyaçlarının ne kadarının üretilen senaryolarla karşılandığını gösterir. F1, ikisinin harmonik ortalamasıdır ve ikisinden biri çok düşükse düşük kalır. Ayrıca makaledeki gibi üretim oranı (B/A) da raporlanmıştır; bu değer, bir test mühendisinin her truth senaryo başına kaç senaryo okuması gerektiğini gösterir.

Ana eşik makaledeki gibi 0,7 alınmıştır [@masuda2026]. Ancak bu çalışmada farklı bir embedding modeli kullanıldığından, aynı sayısal eşik aynı anlama gelmeyebilir. Bu nedenle sonuçlar 0,60 ile 0,80 arasında 0,05 adımla beş eşik değeri için ayrıca hesaplanmış ve *eşik eğrisi* olarak raporlanmıştır. Yöntemler arasındaki sıralama eşik değiştikçe değişmiyorsa, sonuç eşik seçimine duyarlı değildir.

Embedding benzerliği ölçümün tamamen otomatik olmasını sağlar, ancak iki cümlenin gerçekten aynı testi anlatıp anlatmadığını her zaman doğru yakalamaz. Bunu kontrol etmek için ilk koşudaki GHL+ sonuçlarından benzerliği 0,65–0,75 aralığında olan, yani eşiğe yakın on eşleşme örneği seçilmiş ve ekip tarafından elle incelenmek üzere bir tabloya yazılmıştır (`deney/claude/esik_civari.md`).

Dil modelleri aynı istem için her seferinde farklı yanıt üretebilir. Makale sıcaklık (temperature) değerini 0 alarak bu değişkenliği azaltmıştır [@masuda2026]. Bu çalışmada kullanılan komut satırı arayüzü sıcaklık ayarına izin vermediğinden, her yöntem üç kez bağımsız olarak çalıştırılmış ve sonuçlar *ortalama ± standart sapma* olarak verilmiştir. Bu yaklaşım, sonuçlardaki farkın yöntemden mi yoksa rastlantıdan mı kaynaklandığını görmeyi sağlar. Son olarak her yöntemin toplam model çağrısı sayısı, süresi ve token kullanımı da kaydedilmiştir.

## Modeller ve Uygulama Ayrıntıları

*Üretim modeli.* Test senaryolarının üretimi ve dayanak kontrolü Anthropic'in Claude Haiku modeliyle yapılmıştır [@anthropic_models]. Haiku, makalede kullanılan GPT-4o mini gibi küçük ve hızlı model sınıfındandır. Model, Claude Code komut satırının etkileşimsiz kipi (`claude -p`) üzerinden çağrılmıştır [@claude_code_docs]. Bu kipte yanıtın belirli bir JSON şemasına uyması zorunlu tutulabilir ve sonuç yapılandırılmış biçimde döner. Her çağrıda modelin araç kullanması kapatılmış, oturum geçmişi kaydedilmemiş ve çağrılar boş bir geçici klasörde çalıştırılmıştır; böylece model yalnızca istemde verilen bilgiyle yanıt vermiştir. Kısa bir sistem istemiyle modelden yalnızca istenen JSON biçiminde yanıt vermesi istenmiştir.

*Embedding modeli.* Benzerlik ölçümü ve tekilleştirme için Sentence-BERT ailesinden `all-mpnet-base-v2` modeli kullanılmıştır [@reimers2019]. Model ONNX biçiminde indirilip bilgisayarda çalıştırılmıştır; ağ üzerinden bir hizmete istek gönderilmez. Her metin en fazla 384 belirtece (token) kadar alınır, modelin çıktısındaki belirteç vektörlerinin ortalaması (mean pooling) alınır ve elde edilen 768 boyutlu vektör birim uzunluğa getirilir. Makale OpenAI'nin text-embedding-3-small modelini kullanmıştır [@masuda2026]; kullanılan embedding modelinin farklı olması, değerlendirme bölümünde açıklanan eşik eğrisinin raporlanmasının başlıca nedenidir.

*İlk deneme.* Deneye önce Google'ın Gemini modeliyle ve Gemini embedding modeliyle başlanmıştır [@gemini_docs]. Ücretsiz katmanda üretim modeli için günlük istek sınırı 20, embedding için 1.000 metindir. GHL tek bir koşuda yirmiden fazla teknik ve binlerce senaryo ürettiğinden deney bu sınırlar içinde tamamlanamamıştır. Bu denemenin ham kayıtları silinmemiş, `deney/gemini/` klasöründe saklanmıştır; ancak sonuçlara katılmamıştır.

*Kayıt ve tekrarlanabilirlik.* Her model çağrısının istemi, ham yanıtı, süresi, token kullanımı ve modelin bildirdiği sürüm bilgisi deney klasörüne yazılır. Deney yeniden çalıştırıldığında aynı istem için yanıt diskten okunur ve modele tekrar sorulmaz. Embedding vektörleri de model adına göre ayrı bir önbellek dosyasında saklanır. Bu sayede yarıda kalan bir deney kaldığı yerden devam edebilir ve bütün sonuçlar sonradan denetlenebilir.

*Paralel çalışma.* GHL'nin teknik başına çağrıları ve dayanak kontrolünün grupları birbirinden bağımsızdır. Bu çağrılar aynı anda en fazla dört iş parçacığıyla çalıştırılmış, sonuçların sırası ise korunmuştur. Kayıt dosyasına yazma işlemi bir kilitle korunur; böylece paralel çağrılar birbirinin kaydını bozmaz.

*Yazılım ve testler.* Uygulama Python ile yazılmıştır. Yöntem, eleme, ölçüm ve deney modüllerinin her biri için birim testleri bulunur; testlerde gerçek model yerine istemlere göre önceden belirlenmiş yanıtlar veren sahte istemciler kullanılır. Toplam 77 birim testinin tamamı başarıyla geçmektedir. Deney sonuçları, mevcut web arayüzüne eklenen bir sayfada yöntem bazında gösterilir; bu sayfada her yöntemin ürettiği senaryolar, GHL+'ın elediği senaryolar ve eleme gerekçeleri incelenebilir.

## Deney Düzeni

Deney, aşağıdaki sırayla üç kez bağımsız olarak çalıştırılmıştır. Her koşuda önce zero-shot, ardından GHL ve GHL-F senaryoları üretilir. GHL-F çıktısının vektörleri hesaplanır ve tekrar eşiğinin duyarlılığı için 0,85, 0,90 ve 0,95 eşiklerinde kalan senaryo sayıları kaydedilir. Ardından GHL+'ın üç biçimi aynı GHL-F çıktısı üzerinde çalıştırılır. Her yöntem için ana eşikte (0,7) ve eşik eğrisindeki beş değerde ölçüm yapılır. Böylece her koşuda altı yöntem biçimi (zero-shot, GHL, GHL-F, GHL+ tekil, GHL+ dayanak ve GHL+) aynı truth kümesiyle karşılaştırılır. Üç koşunun sonunda bütün ölçüler ortalama ve standart sapma olarak özetlenir ve sonuç tabloları, eşik eğrisi verisi ve eşik civarındaki eşleşme örnekleri ayrı dosyalara yazılır.

GHL+ biçimlerinin süresi ve çağrı sayısı, üzerine kuruldukları GHL-F'nin süresi ve çağrı sayısı da eklenerek hesaplanmıştır. Bu, GHL+'ın gerçekte ne kadar ek maliyet getirdiğini adil biçimde göstermek içindir: bir kullanıcı GHL+'ı çalıştırdığında GHL-F'nin bütün adımlarını da çalıştırmış olur.
