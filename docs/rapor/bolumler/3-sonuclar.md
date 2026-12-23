# Uygulama Sonuçları

Bu bölümde önce deneyin nasıl yürütüldüğü özetlenmekte, ardından yöntemlerin ana sonuçları, eşik duyarlılığı, GHL+ eleme adımının etkisi, test tasarım tekniklerinin katkısı, truth senaryoların karşılanma durumu, el kontrolü ve maliyet sırasıyla sunulmaktadır. Bölüm, Gemini ile yapılan ilk denemenin, geliştirilen web arayüzünün ve sonuçların geçerliliğini sınırlayan etkenlerin tartışılmasıyla sona ermektedir. Bu bölümdeki bütün sayılar deney kayıtlarından (`deney/claude/`) hesaplanmıştır.

## Deneyin Yürütülmesi

Deney, ikinci bölümde anlatılan düzenle {{turet.kosu_sayisi}} kez bağımsız olarak çalıştırılmıştır. Her koşuda altı yöntem biçimi aynı gereksinim belgesi ve aynı {{truth}} truth senaryoyla değerlendirilmiştir. Bütün üretim ve dayanak çağrıları Claude Haiku modeliyle yapılmış; model yanıtlarında bildirilen sürüm bilgisi bütün çağrılarda `claude-haiku-5-5` olmuştur. Embedding hesapları yerel `all-mpnet-base-v2` modeliyle yapılmıştır.

Model, istenen JSON şemasına uygun yanıtı bütün çağrılarda ilk denemede vermiştir; hiçbir çağrının yeniden gönderilmesi gerekmemiş ve hiçbir yöntem hata nedeniyle eksik kalmamıştır. Dayanak kontrolünde model, kendisine sorulan her senaryo için bir karar bildirmiştir; "karar yok" nedeniyle korunan senaryo sayısı toplam {{turet.karar_yok_toplam}} olmuştur. Bu durum, yanıt biçimini zorunlu tutan şema desteğinin binlerce çağrı içeren bir deneyde güvenilir biçimde çalıştığını göstermektedir.

GHL yönteminin ilk adımında model her koşuda ortalama {{turet.teknik_ort|1}} test tasarım tekniği listelemiştir (en az {{turet.teknik_min}}, en çok {{turet.teknik_max}}). Bu tekniklerden {{turet.teknik_ortak}} tanesi bütün koşularda aynı adla yer almıştır. Teknik başına ayrı istem gönderildiği için tek bir GHL koşusu yirmiden fazla model çağrısından oluşmuş ve binlerce senaryo üretmiştir. Bu ölçek, aşağıda tartışılan sonuçların büyük bölümünü belirleyen temel etkendir.

@@teknik_kosular, modelin her koşuda listelediği teknikleri ve her teknikten üretilen senaryo sayısını göstermektedir. Teknik listesinin koşular arasında büyük ölçüde aynı kalması, sıcaklık ayarlanamamasına karşın modelin teknik çıkarımı adımında tutarlı davrandığını göstermektedir. Teknik başına üretilen senaryo sayıları ise koşudan koşuya değişmektedir; bu da senaryo sayısındaki koşular arası farkın asıl kaynağıdır.

[[TABLO:teknik_kosular]]

## Ana Sonuçlar

@@ana, altı yöntem biçiminin makaledeki ana eşik olan θ = 0,7'deki sonuçlarını, koşuların ortalaması ve standart sapmasıyla vermektedir. @@metrikler precision, recall ve F1 değerlerini, @@sayilar ise yöntemlerin ürettiği senaryo sayılarını göstermektedir.

[[TABLO:ana]]

[[SEKIL:metrikler]]

İlk dikkat çeken sonuç, yöntemlerin ürettiği senaryo sayıları arasındaki büyük farktır. Zero-shot yöntemi ortalama {{yontem.zero_shot.B.ort}} senaryo üretirken GHL ortalama {{yontem.ghl.B.ort}} senaryo üretmiştir; yani teknik başına üretim, senaryo sayısını yaklaşık {{turet.ghl_zero_oran|0}} katına çıkarmıştır. GHL-F'nin fonksiyon kombinasyonu istemi buna ortalama {{turet.ghl_f_ek_senaryo}} senaryo daha eklemiştir. GHL-F'nin çıktısı, truth senaryo başına yaklaşık {{turet.okuma_ghl_f|0}} senaryo demektir. Başka bir deyişle, bir test mühendisinin bu çıktıyı kullanabilmesi için her gerçek test ihtiyacı başına yüz altmıştan fazla cümle okuması gerekir.

[[SEKIL:sayilar]]

Recall açısından GHL ve GHL-F, zero-shot yöntemine göre daha yüksek değer almıştır (@@ana). GHL ortalama {{yontem.ghl.C.ort|1}}, GHL-F ortalama {{yontem.ghl_f.C.ort|1}}, zero-shot ise ortalama {{yontem.zero_shot.C.ort|1}} truth senaryoyu karşılamıştır. Fonksiyon kombinasyonu istemi, GHL'nin karşıladığı truth senaryolara bu deneyde yeni bir senaryo eklememiştir. Recall değerlerinin hiçbir yöntemde 0,5'e ulaşmaması, 0,7 eşiğinde truth senaryoların yarıdan fazlasının hiçbir üretilen senaryoyla eşleşmediğini göstermektedir; bu durumun nedenleri Bölüm 3.7'de truth senaryo bazında incelenmektedir.

Precision değerleri bütün yöntemlerde düşüktür. Zero-shot'ın precision değeri ({{yontem.zero_shot.precision.ort|3}}) GHL ve GHL-F'den biraz yüksektir; çünkü az sayıda ve daha genel senaryo üretmekte, bu da truth senaryoların genel ifadelerine daha çok benzemektedir. GHL ve GHL-F'de ise teknik başına üretilen ayrıntılı senaryoların büyük çoğunluğu hiçbir truth senaryoyla 0,7 düzeyinde benzeşmemektedir.

GHL+ biçimlerine bakıldığında, eleme adımının senaryo sayısını önemli ölçüde azalttığı görülmektedir. Tekilleştirme tek başına GHL-F çıktısını ortalama {{turet.azalma_tekil|%1}}, dayanak kontrolü tek başına {{turet.azalma_dayanak|%1}}, ikisi birlikte ise {{turet.azalma_ghl_plus|%1}} oranında küçültmüştür. Bu azalmaya karşın recall değeri GHL-F ile aynı kalmıştır: GHL+, GHL-F'nin karşıladığı truth senaryoların tamamını, çok daha kısa bir senaryo listesiyle karşılamaya devam etmiştir. Buna göre truth senaryo başına düşen üretilen senaryo sayısı GHL-F'de {{turet.okuma_ghl_f|0}}, GHL+'da ise {{turet.okuma_ghl_plus|0}} olmuştur.

Ancak makalenin tanımıyla hesaplanan precision değeri, beklentimizin aksine, eleme adımıyla artmamıştır: GHL-F'de {{yontem.ghl_f.precision.ort|3}} olan precision, GHL+'da {{yontem.ghl_plus.precision.ort|3}} olmuştur. Bu sonucun nedeni precision tanımında yatmaktadır. Precision, en az bir truth senaryoyla eşleşen *üretilen* senaryoların oranıdır (D/B). Bir truth senaryoyla eşleşen bir senaryonun on farklı tekrarı varsa, on tekrarın her biri D'ye ayrı ayrı katkı yapar. Tekilleştirme bu tekrarları elediğinde B ile birlikte D de azalır. Eşleşen her truth senaryoya düşen eşleşen üretilen senaryo sayısı (D/C) GHL-F'de ortalama {{turet.d_c_ghl_f|1}}, GHL+'da ise {{turet.d_c_ghl_plus|1}} olmuştur. Yani eleme adımı, eşleşen senaryoların tekrarlarını da eşleşmeyen senaryolarla yaklaşık aynı oranda elemiş ve oran değişmemiştir. Bu bulgu, makaledeki precision ölçütünün tekrarlı senaryoları cezalandırmadığını, hatta bir anlamda ödüllendirdiğini göstermektedir; tekrarların azaltılmasının yarattığı değer bu ölçütle görünür olmamaktadır.

## Koşular Arasındaki Değişkenlik

Kullanılan komut satırı arayüzünde sıcaklık ayarlanamadığından her koşuda model farklı senaryolar üretmiştir. @@kosular her koşunun sonuçlarını ayrı ayrı vermektedir.

[[TABLO:kosular]]

Senaryo sayıları koşudan koşuya değişmekle birlikte, yöntemlerin sıralaması bütün koşularda aynı kalmıştır: zero-shot en az, GHL-F en çok senaryo üretmiş; GHL+ biçimleri GHL-F çıktısını her koşuda benzer oranlarda küçültmüştür. Recall değerleri ise koşular arasında az değişmiştir; bu, karşılanan truth senaryoların büyük ölçüde aynı senaryolar olduğunu gösterir (Bölüm 3.7). Standart sapmaların ortalamalara göre küçük olması, @@ana'deki yöntem farklarının rastlantıdan çok yöntemlerin kendisinden kaynaklandığına işaret etmektedir. Ancak yalnızca {{turet.kosu_sayisi}} koşu yapıldığı için istatistiksel anlamlılık testi uygulanmamıştır.

## Eşik Duyarlılığı

Eşleşme eşiği θ, sonuçları en çok etkileyen parametredir. @@esik recall ve precision değerlerinin eşiğe göre değişimini, @@esik_recall, @@esik_precision ve @@esik_f1 ise bu değerleri sayısal olarak vermektedir.

[[SEKIL:esik]]

[[TABLO:esik_recall]]

[[TABLO:esik_precision]]

[[TABLO:esik_f1]]

GHL-F'nin recall değeri θ = 0,7'de {{egri.ghl_f.e70.recall|3}} iken θ = 0,6'da {{egri.ghl_f.e60.recall|3}} olmakta, precision değeri ise aynı değişiklikle {{egri.ghl_f.e70.precision|3}} düzeyinden {{egri.ghl_f.e60.precision|3}} düzeyine çıkmaktadır. Eşik 0,8'e yükseltildiğinde GHL-F'nin recall değeri {{egri.ghl_f.e80.recall|3}} düzeyine inmektedir. Yani 0,05'lik bir eşik değişikliği bile sonuçları kat kat değiştirebilmektedir. Bunun nedeni, @@dagilim'te görüleceği gibi, üretilen senaryoların truth senaryolara benzerliklerinin büyük bölümünün 0,5–0,75 aralığında yoğunlaşmasıdır. Eşik bu yoğun bölgenin tam ortasına denk geldiğinde, küçük bir kaydırma çok sayıda senaryonun eşleşme durumunu değiştirir.

Yöntemlerin birbirine göre sıralaması ise eşikten büyük ölçüde bağımsızdır: her eşik değerinde GHL ve GHL-F'nin recall değeri zero-shot'a eşit veya ondan yüksek, GHL+ biçimlerinin recall değeri ise GHL-F'ye eşit veya ona çok yakındır. Bu nedenle yöntemler arası karşılaştırmanın sonucu eşik seçimine duyarlı değildir; ancak mutlak değerlerin (örneğin "recall 0,38'dir" gibi bir ifadenin) tek başına yorumlanması yanıltıcı olur. Bu bulgu, farklı embedding modelleri kullanan çalışmaların aynı sayısal eşikle elde ettikleri değerlerin doğrudan karşılaştırılamayacağını da göstermektedir.

## GHL+ Eleme Adımının Etkisi

### Alt Adımların Katkısı

@@ana'deki üç GHL+ biçimi, eleme adımının iki bileşeninin katkısını ayrı ayrı göstermektedir. Tekilleştirme, senaryo sayısını en çok azaltan bileşendir ve bunu ek bir model çağrısı yapmadan, yalnızca embedding hesabıyla gerçekleştirir. Dayanak kontrolü tek başına uygulandığında daha az senaryo eler, ancak her 20 senaryo için bir model çağrısı gerektirdiğinden çok daha maliyetlidir. İki bileşen birlikte uygulandığında dayanak kontrolü yalnızca tekilleştirmeden sonra kalan senaryolara uygulanır; böylece hem en kısa senaryo listesi elde edilir hem de dayanak kontrolünün maliyeti yaklaşık yarıya iner. Üç biçimin hiçbiri recall değerini düşürmemiştir.

@@eleme her koşuda eleme adımlarının kaç senaryoyu elediğini göstermektedir. Tekilleştirme, GHL-F çıktısındaki senaryoların ortalama {{turet.tekrar_orani|%1}} kadarını tekrar olarak bulmuştur. Bu oran, teknik başına ayrı istem kullanmanın çok sayıda anlamca aynı senaryoya yol açtığına dair Bölüm 1'de dile getirdiğimiz beklentiyi doğrulamaktadır. Dayanak kontrolü, gereksinim belgesinde dayanağı olmayan senaryo olarak tek başına uygulandığında GHL-F senaryolarının ortalama {{turet.dayanak_yalniz_orani|%1}} kadarını, tekilleştirmeden sonra uygulandığında ise kalan senaryoların ortalama {{turet.ikisi_red_orani|%1}} kadarını işaretlemiştir.

[[TABLO:eleme]]

### Tekrar Eşiğinin Etkisi

Tekrar eşiği τ = 0,90 deneyden önce sabitlenmişti. @@tekrar_duyarlilik, aynı GHL-F çıktısına 0,85 ve 0,95 eşikleri uygulansaydı kaç senaryo kalacağını göstermektedir.

[[TABLO:tekrar_duyarlilik]]

Eşik düştükçe daha fazla senaryo tekrar sayılmakta ve kalan senaryo sayısı belirgin biçimde azalmaktadır. τ = 0,95 gibi yüksek bir eşikte bile GHL-F çıktısının önemli bir bölümü elenmektedir; bu da çıktıda neredeyse kelimesi kelimesine aynı olan çok sayıda senaryo bulunduğunu gösterir. Eşiğin hangi değerde tutulacağı, okuma yükünü azaltma ile farklı ayrıntıdaki senaryoları koruma arasındaki bir tercihtir. Bu çalışmada recall değerini koruyan ve önceden belirlenen 0,90 değeri kullanılmıştır.

### Elenen Senaryolardan Örnekler

@@tekrar_ornek, tekilleştirmenin elediği senaryolardan benzerlik değerine göre aralıklı seçilmiş örnekleri, köşeli parantez içinde senaryoyu üreten teknikle birlikte vermektedir.

[[TABLO:tekrar_ornek]]

Örneklerde görüldüğü gibi tekrarların önemli bir kısmı farklı tekniklerden gelmektedir: model "sınıflandırma ağacı yöntemi" ile "sınır değer analizi" istemlerinde, ya da "senaryo testi" ile "eşdeğerlik sınıfları" istemlerinde aynı davranışı sınayan cümleler üretmiştir. Benzerlik 0,95'in üzerindeki çiftler çoğunlukla sözcük sırası veya küçük ifade farklarıyla aynı cümlelerdir. 0,90 civarındaki çiftlerde ise iki senaryo aynı işlevi sınamakla birlikte ayrıntıları biraz farklı olabilmektedir; bu senaryoların elenmesi küçük bir bilgi kaybına yol açabilir, ancak recall değerinin değişmemesi bu kaybın truth senaryoların karşılanmasını etkilemediğini göstermektedir.

@@dayanak_ornek ise dayanak kontrolünün elediği senaryolardan örnekleri ve modelin bu kararlar için verdiği gerekçeleri göstermektedir.

[[TABLO:dayanak_ornek]]

Elenen senaryoların büyük bölümü, gereksinim belgesinde tanımlanmamış hata durumlarını, sınır değerleri veya kullanıcı arayüzü ayrıntılarını varsayan senaryolardır. Örneğin hiçbir yer imi seçili değilken bir kısayol tuşuna basıldığında ne olacağı ya da yedekleme hedefi yazılamaz olduğunda nasıl bir hata mesajı gösterileceği belgede yazmamaktadır. Bu senaryolar test mühendisi açısından tamamen değersiz değildir; bazıları belgedeki eksiklikleri ortaya çıkaran iyi sorulardır. Ancak bu senaryoların beklenen sonucu belgeden çıkarılamadığından, bir test senaryosu olarak doğrudan kullanılamazlar. Modelin gerekçeleri kısa ve anlaşılırdır; bu da test mühendisinin eleme kararını hızla gözden geçirebilmesini sağlar.

Dayanak kontrolünün kararlarının her zaman doğru olmadığı da görülmüştür. İlk koşuda dayanak kontrolünün elediği senaryolardan {{dayanak_red_esleseni}} tanesi, aslında bir truth senaryoyla 0,7 eşiğinde eşleşen senaryolardır. Bu senaryoların elenmesi recall değerini düşürmemiştir, çünkü aynı truth senaryoyu karşılayan başka senaryolar korunmuştur. Bununla birlikte bu durum, hakem olarak kullanılan modelin bazı geçerli senaryoları da reddedebildiğini göstermektedir.

## Test Tasarım Tekniklerinin Katkısı

@@teknik_dagilim, ilk koşuda GHL-F senaryolarının hangi teknik isteminden geldiğini, tekilleştirmeden sonra kaç tanesinin kaldığını, kaç tanesinin dayanak kontrolünde elendiğini ve kaç tanesinin bir truth senaryoyla eşleştiğini göstermektedir. @@teknik_grafik aynı bilgiyi en çok senaryo üreten on beş kaynak için görselleştirmektedir.

[[TABLO:teknik_dagilim]]

[[SEKIL:teknik_grafik]]

Bu tablodan üç önemli gözlem çıkmaktadır. Birincisi, model gereksinim belgesi için yalnızca belirtim tabanlı ve deneyim tabanlı teknikleri değil, deyim testi, dal testi, MC/DC ve veri akışı testi gibi *yapı tabanlı* teknikleri de listelemiştir. Yapı tabanlı teknikler kaynak kodunun yapısına dayanır [@iso29119_4]; elimizde yalnızca bir gereksinim belgesi bulunduğundan bu teknikler gerçek anlamıyla uygulanamaz. Buna karşın model bu teknikler için de yüzlerce senaryo üretmiştir. Bu senaryolar çoğunlukla belirtim tabanlı tekniklerin ürettikleriyle aynı davranışları farklı sözcüklerle anlatmaktadır. Teknik çıkarımı adımında modelin ISO/IEC/IEEE 29119-4'teki bütün teknikleri listeleme eğiliminde olması, senaryo sayısındaki büyük artışın ve tekrarların temel nedenidir.

İkincisi, en çok senaryo üreten teknikler en çok eşleşme sağlayan teknikler değildir. Bazı tekniklerin senaryolarının çoğu tekilleştirmede elenirken, eşdeğerlik sınıfları ve sınır değer analizi gibi tekniklerin senaryolarının büyük bölümü tekilleştirmeden sonra da kalmıştır. Bu, söz konusu tekniklerin diğerlerine göre daha özgün senaryolar ürettiğini göstermektedir.

Üçüncüsü, fonksiyon kombinasyonu isteminin ürettiği senaryoların neredeyse hiçbiri dayanak kontrolünde elenmemiştir. Bu senaryolar doğrudan belgedeki fonksiyon adlarından türetildiği için belgeye sıkı sıkıya bağlıdır. Teknik istemlerinden gelen senaryolarda ise dayanak kontrolünün eleme oranı teknikten tekniğe çok farklılaşmamıştır: tekilleştirmeden sonra kalan senaryoların kabaca beşte biri ile üçte biri arası her teknikte "dayanağı yok" olarak işaretlenmiştir. Yani dayanaksız senaryo üretme eğilimi belirli bir teknikten değil, modelin "olabildiğince çok senaryo" isteğine karşı belgede yazmayan durumları da tahmin etmesinden kaynaklanmaktadır.

## Truth Senaryoların Karşılanması

Recall değerinin neden düşük kaldığını anlamak için her truth senaryonun ayrı ayrı karşılanıp karşılanmadığı incelenmiştir. @@truth_kapsama, her truth senaryo için her yöntemin kaç koşuda eşleşme sağladığını ve koşulardaki en yüksek benzerlik değerini vermektedir.

[[TABLO:truth_kapsama]]

{{truth}} truth senaryodan {{turet.truth_hic_yok}} tanesi hiçbir yöntemde ve hiçbir koşuda 0,7 eşiğinde karşılanamamıştır. Bu senaryolar incelendiğinde iki ortak özellik göze çarpmaktadır. Birincisi, bazı truth senaryolar gereksinim belgesindeki kullanım senaryolarına doğrudan karşılık gelmeyen, test matrisini yazan kişinin deneyimine dayanan ayrıntılardır: sütunların yeniden boyutlandırılması, sütunların gösterilip gizlenmesi, sütuna göre sıralama ya da bir öğenin kendi üzerine bırakılamaması gibi. Bu ayrıntılar gereksinim belgesinde ya hiç geçmemekte ya da yalnızca dolaylı olarak geçmektedir. İkincisi, bazı truth senaryolar çok kısa ve özel terimler içermektedir ("disclosure triangles", "custom keyword" gibi). Kısa bir cümle ile ayrıntılı bir üretilen senaryo aynı davranışı anlatsa bile embedding benzerlikleri düşük kalabilmektedir.

Bu ikinci durumun etkisi @@dagilim'te de görülmektedir. Şekil, ilk koşuda GHL-F ve GHL+ senaryolarının en yakın truth senaryoya benzerliklerinin dağılımını göstermektedir. Senaryoların çok büyük bölümü 0,7 eşiğinin altında kalmaktadır. GHL-F için truth senaryoların en iyi eşleşme değerlerinin ortalaması {{turet.truth_en_iyi_ort_ghl_f|2}} olarak hesaplanmıştır; yani ortalama bir truth senaryo, binlerce üretilen senaryo arasında bile eşiğin hemen altında kalan bir en iyi eşleşmeye sahiptir. Bu da eşik civarındaki eşleşmelerin elle incelenmesini önemli kılmaktadır.

[[SEKIL:dagilim]]

@@truth_kapsama ayrıca GHL+'ın karşıladığı truth senaryoların GHL-F'ninkilerle aynı olduğunu göstermektedir; eleme adımı hiçbir truth senaryonun karşılanmasını engellememiştir. Zero-shot yönteminin karşılayıp GHL'nin karşılayamadığı ya da tersi durumdaki senaryolar ise, iki yaklaşımın birbirini tamamlayabileceğine işaret etmektedir.

Embedding benzerliğinin bir eşleşmeyi gerçekten yakalayıp yakalamadığını görmek için @@en_yakin, en iyi, ortanca ve en kötü karşılanan üç truth senaryo için her yöntemin ürettiği en yakın senaryoyu göstermektedir. Tablo üç önemli durumu örneklemektedir. En iyi karşılanan truth senaryo olan "birden fazla yer iminin aynı anda silinmesi" için GHL-F'nin en yakın senaryosu, hiçbir öğe seçili değilken silme kısayolunun hiçbir şey yapmadığını sınayan bir senaryodur. Bu iki senaryo aynı işlevden (silme) söz etmekle birlikte farklı davranışları sınamaktadır; buna karşın benzerlikleri eşiğin belirgin biçimde üstündedir ve ölçümde eşleşme sayılmıştır. Yani embedding benzerliği, ortak sözcükler ve ortak konu nedeniyle *yanlış eşleşmeler* de üretebilmektedir. Ortanca durumdaki truth senaryo için yöntemlerin en yakın senaryoları konu bakımından ilgili, ancak doğrudan aynı testi anlatmamaktadır. En kötü durumdaki "sütunları gösterme ve gizleme" senaryosu için ise yöntemlerin hiçbiri ilgili bir senaryo üretmemiştir; en yakın senaryolar yer imlerinin menüde birden çok sütunda gösterilmesiyle ilgilidir ve yalnızca "sütun" sözcüğü ortaktır.

[[TABLO:en_yakin]]

Benzerlik değerlerinin genel olarak düşük kalmasının bir nedeni de senaryo uzunlukları arasındaki farktır. @@uzunluk, truth senaryoların ortalama {{uzunluk.truth|1}} kelimeden oluştuğunu, üretilen senaryoların ise ortalama {{uzunluk.ghl_f|1}} kelime uzunluğunda olduğunu göstermektedir. Üretilen senaryolar, sınanan davranışın yanında koşulları ve beklenen sonucu da anlattığı için daha uzundur. Kısa ve genel bir truth cümlesi ile uzun ve ayrıntılı bir üretilen cümle aynı davranışı anlatsa bile, ayrıntılar embedding vektörünü farklı yönlere çektiğinden benzerlik değeri düşer.

[[TABLO:uzunluk]]

## Eşik Civarındaki Eşleşmelerin El ile Kontrolü

Embedding benzerliğine dayalı eşleşmenin gerçekte aynı testi bulup bulmadığını görmek için ilk koşudaki GHL+ senaryolarından benzerliği 0,65–0,75 aralığında, yani eşiğe en yakın olan on eşleşme seçilmiştir (@@esik_civari). Son sütun, iki senaryonun aynı davranışı sınayıp sınamadığına ilişkin ekip kararını göstermektedir.

[[TABLO:esik_civari]]

Bu kontrol, otomatik ölçümün hem yanlış eşleşme (benzer sözcükler kullanan ama farklı davranışları sınayan çiftler) hem de kaçırılmış eşleşme (aynı davranışı farklı sözcüklerle anlatan çiftler) üretebileceğini göstermek için yapılmıştır. Örnekler, 0,7 eşiğinin hemen üstünde ve altında kalan çiftlerin anlamca birbirinden çok farklı olmadığını, dolayısıyla eşleşme kararının bu bölgede büyük ölçüde rastlantısal olduğunu göstermektedir.

## Maliyet

@@maliyet, her yöntemin koşu başına ortalama model çağrısı sayısını, çağrıların toplam süresini ve token kullanımını vermektedir.

[[TABLO:maliyet]]

Zero-shot tek bir çağrıyla ve yaklaşık bir dakikada tamamlanırken, GHL ve GHL-F teknik başına bir çağrı gerektirdiği için yirmiden fazla çağrı ve çok daha fazla token kullanmaktadır. GHL+ (iki bileşen birlikte), GHL-F'ye göre ortalama {{turet.ek_cagri_ghl_plus|0}} ek çağrı ve yaklaşık {{turet.ek_token_ghl_plus|1}} milyon ek token gerektirmiştir; bu, GHL-F'nin token kullanımının yaklaşık {{turet.token_kat_ghl_plus|1}} katıdır. Ek maliyetin tamamı dayanak kontrolünden kaynaklanmaktadır: tekilleştirme yerel embedding modeliyle birkaç saniyede tamamlanmakta ve model çağrısı gerektirmemektedir. Dayanak kontrolünün yalnız başına uygulanması ise tekilleştirilmemiş binlerce senaryo için çağrı gerektirdiğinden en pahalı biçimdir. Bu nedenle tekilleştirmenin dayanak kontrolünden *önce* uygulanması hem maliyet hem de sonuç açısından doğru sıralamadır.

Çağrı süreleri, çağrıların sırayla yapıldığı varsayımıyla hesaplanmış toplam sürelerdir. Bağımsız çağrılar dörder dörder paralel çalıştırıldığından gerçek bekleme süresi bunun yaklaşık dörtte biri kadardır. Bir test mühendisinin bir senaryoyu yazması için gereken sürenin birkaç dakika olduğu düşünüldüğünde [@masuda2026], bütün yöntemlerin maliyeti elle yazıma göre düşüktür. Ancak düşük precision nedeniyle üretilen senaryoların okunup ayıklanması da zaman alır; GHL+'ın okunacak senaryo sayısını azaltması bu açıdan pratik bir kazanç sağlar.

## Temel Alınan Çalışmayla Karşılaştırma

Bu çalışmanın sonuçları, kullanılan model, embedding modeli, gereksinim belgesinin sürümü ve truth kümesi farklı olduğundan makaledeki sayılarla doğrudan karşılaştırılamaz; bu nedenle burada yalnızca eğilimler karşılaştırılmaktadır [@masuda2026].

Makalede Mozilla verisinde teknik başına üretimin zero-shot yöntemine göre recall değerini artırdığı, buna karşılık precision değerinin düşük kaldığı bildirilmiştir. Bu çalışmada da aynı eğilim gözlenmiştir: GHL ve GHL-F, zero-shot'a göre daha fazla truth senaryoyu karşılamış, precision ise bütün yöntemlerde düşük kalmıştır. Makalede GHL-F'nin fonksiyon kombinasyonu senaryolarının recall değerini GHL'ye göre artırdığı bildirilirken, bu çalışmada fonksiyon kombinasyonu istemi recall değerine bir katkı yapmamıştır.

En belirgin fark üretilen senaryo sayısındadır. Makalede üretilen senaryo sayısı truth senaryo sayısının birkaç katı düzeyinde kalırken, bu çalışmada GHL-F truth senaryo sayısının yüz katından fazla senaryo üretmiştir. Bunun iki olası nedeni vardır. Birincisi, kullanılan model "olabildiğince çok senaryo" isteğine çok daha uzun yanıtlarla karşılık vermiş ve teknik başına yüzlerce senaryo üretmiştir. İkincisi, model teknik çıkarımı adımında yirmiden fazla teknik listelemiştir. Bu fark, istem tabanlı yöntemlerin davranışının kullanılan modele çok bağlı olduğunu göstermektedir: aynı istemler farklı bir modelle bambaşka ölçekte çıktılar doğurabilmektedir. GHL+ gibi bir eleme adımının değeri de tam olarak bu durumda ortaya çıkmaktadır.

## Gemini ile Yapılan İlk Deneme

Deneye ilk olarak Google'ın Gemini modelleriyle başlanmıştır [@gemini_docs]. Bu denemenin ilk koşusunda zero-shot yöntemi 51, GHL ise 229 senaryo üretmiştir. Ancak ücretsiz katmanın üretim modeli için günde 20 istek sınırı, sunucunun yoğunluk nedeniyle sık sık verdiği geçici hatalar ve yeniden denemelerin kotayı hızla tüketmesi nedeniyle GHL-F ve GHL+ adımlarına geçilememiş, tek bir koşu bile tamamlanamamıştır. Ardından üretim Claude Haiku'ya taşınmış; Gemini embedding modelinin günlük 1.000 metinlik sınırı da binlerce senaryoyu ölçmeye yetmediğinden embedding hesabı yerel Sentence-BERT modeline taşınmıştır. İlk denemenin kayıtları `deney/gemini/` klasöründe saklanmaktadır; tamamlanmadığı için sonuçlara katılmamıştır. Bu deneyim, ücretsiz API katmanlarının küçük denemeler için yeterli olduğunu, ancak teknik başına üretim gibi çok sayıda çağrı gerektiren yöntemlerin değerlendirilmesinde ciddi bir kısıt oluşturduğunu göstermektedir.

## Web Arayüzü

Deney sonuçları, projenin web arayüzüne eklenen "GHL+ deneyi" sayfasında gösterilmektedir (@@arayuz_ozet). Sayfanın üst kısmında @@ana'deki ana sonuçlar, altında ise seçilen yöntemin ilk koşuda ürettiği senaryolar yer alır. GHL+ seçildiğinde tekilleştirmede elenen senaryolar hangi senaryonun tekrarı olduklarıyla, dayanak kontrolünde elenen senaryolar ise modelin gerekçesiyle birlikte listelenir (@@arayuz_eleme). Böylece test mühendisi eleme kararlarını tek tek inceleyebilir ve isterse elenen bir senaryoyu geri alabilir. Arayüz, deney sırasında kaydedilen dosyaları okuduğundan model çağrısı yapmaz ve herhangi bir API anahtarı gerektirmez.

[[SEKIL:arayuz_ozet]]

[[SEKIL:arayuz_eleme]]

## Geçerliliği Sınırlayan Etkenler

Sonuçlar yorumlanırken aşağıdaki sınırlılıklar göz önünde bulundurulmalıdır.

*Tek veri kümesi.* Deney yalnızca Mozilla yer imleri verisiyle yapılmıştır. Truth kümesi {{truth}} senaryodan oluşmaktadır; recall değerindeki tek bir senaryoluk fark yaklaşık 0,05'lik bir değişime karşılık gelir. Farklı alanlardaki ve daha büyük veri kümelerindeki sonuçlar farklı olabilir.

*Truth kümesinin niteliği.* Truth senaryolar yaklaşık yirmi yıl önce yazılmış bir test matrisinden alınmıştır ve gereksinim belgesinin bugünkü sürümüyle birebir örtüşmemektedir. Gereksinim belgesi makaledekinden yaklaşık iki kat uzundur. Bu nedenle bazı truth senaryolar belgeden türetilmesi zor ayrıntılar içermektedir.

*Ölçüm yöntemi.* Eşleşme kararı embedding benzerliğine ve eşiğe bağlıdır. Eşik eğrisi yöntemlerin sıralamasının eşikten bağımsız olduğunu göstermekle birlikte, mutlak değerler eşiğe çok duyarlıdır. Ayrıca makalede kullanılan embedding modeli (text-embedding-3-small) yerine `all-mpnet-base-v2` kullanılmıştır; bu nedenle sayısal değerler makaledekilerle doğrudan karşılaştırılamaz.

*Model ve rastlantısallık.* Bütün sonuçlar tek bir model (Claude Haiku) ile elde edilmiştir. Sıcaklık ayarlanamadığından koşular arasında farklılık vardır; bu farklılık üç koşuyla ölçülmüş, ancak istatistiksel anlamlılık testi için koşu sayısı yetersizdir.

*Hakem olarak dil modeli.* Dayanak kontrolünde aynı model hem senaryoları üretmiş hem de değerlendirmiştir. Dil modellerinin hakem olarak kullanıldığında sistematik yanlılıklar gösterebildiği bilinmektedir [@zheng2023]. Dayanak kararlarının doğruluğu insan uzmanlarca ayrıca değerlendirilmemiştir; bu çalışmada yalnızca recall üzerindeki etkisi ölçülmüştür.

*Precision ölçütü.* Bölüm 3.2'de gösterildiği gibi makaledeki precision tanımı tekrarlı senaryoları cezalandırmamaktadır. Bu nedenle GHL+'ın okuma yükündeki azalması bu ölçütle görünmemektedir. Tekrarları hesaba katan bir ölçüt (örneğin eşleşen benzersiz senaryo sayısı) GHL+'ın etkisini daha iyi gösterebilir; ancak makaleyle karşılaştırılabilirliği korumak için bu çalışmada makaledeki tanım kullanılmıştır.
