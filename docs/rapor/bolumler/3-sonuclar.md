# Uygulama Sonuçları

Bu bölümde önce deneyi nasıl yürüttüğümüzü özetliyoruz. Ardından sırasıyla yöntemlerin ana sonuçlarını, eşik seçiminin etkisini, GHL+ eleme adımının ne yaptığını, test tasarım tekniklerinin katkısını, truth senaryoların ne ölçüde karşılandığını, el kontrolünü ve maliyeti anlatıyoruz. Bölümü Gemini ile yaptığımız ilk denemeyle, geliştirdiğimiz web arayüzüyle ve sonuçların geçerliliğini sınırlayan etkenlerle bitiriyoruz. Bu bölümdeki bütün sayıları deney kayıtlarından (`deney/claude/`) hesapladık.

## Deneyin Yürütülmesi

Deneyi ikinci bölümde anlattığımız düzenle {{turet.kosu_sayisi}} kez bağımsız olarak çalıştırdık. Her koşuda altı yöntem biçimini aynı gereksinim belgesi ve aynı {{truth}} truth senaryoyla değerlendirdik. Bütün üretim ve dayanak çağrılarını Claude Haiku modeliyle yaptık. Model yanıtlarında bildirilen sürüm bilgisi bütün çağrılarda `claude-haiku-5-5` çıktı. Embedding hesaplarını ise yerel `all-mpnet-base-v2` modeliyle yaptık.

Model, istediğimiz JSON şemasına uygun yanıtı bütün çağrılarda ilk denemede verdi. Hiçbir çağrıyı yeniden göndermemiz gerekmedi ve hiçbir yöntem hata yüzünden eksik kalmadı. Dayanak kontrolünde de model kendisine sorulan her senaryo için bir karar bildirdi; "karar yok" nedeniyle korunan senaryo sayısı toplam {{turet.karar_yok_toplam}} oldu. Buradan, yanıt biçimini zorunlu tutan şema desteğinin binlerce çağrılık bir deneyde güvenilir şekilde çalıştığını söyleyebiliriz.

GHL'nin ilk adımında model her koşuda ortalama {{turet.teknik_ort|1}} test tasarım tekniği listeledi (en az {{turet.teknik_min}}, en çok {{turet.teknik_max}}). Bu tekniklerden {{turet.teknik_ortak}} tanesi bütün koşularda aynı adla yer aldı. Her teknik için ayrı istem gönderildiğinden tek bir GHL koşusu yirmiden fazla model çağrısı yaptı ve binlerce senaryo üretti. Aşağıda tartıştığımız sonuçların büyük kısmını belirleyen temel etken bu ölçek.

@@teknik_kosular, modelin her koşuda listelediği teknikleri ve her teknikten kaç senaryo geldiğini gösteriyor. Teknik listesinin büyük bir kısmı koşular arasında aynı kaldı. Ama birleşimsel test teknikleri her koşuda farklı adlarla ve farklı sayıda alt tekniğe bölünerek listelendi. Bazı koşularda kullanıcı öyküsü testi ya da metamorfik test gibi ek teknikler de eklendi. Sıcaklık ayarlanamadığı için model teknik çıkarma adımında da tam tutarlı davranmıyor. Koşular arasında senaryo sayısının değişmesinin asıl nedeni de listelenen teknik sayısındaki bu fark.

[[TABLO:teknik_kosular]]

## Ana Sonuçlar

@@ana, altı yöntem biçiminin makaledeki ana eşik olan θ = 0,7'deki sonuçlarını koşuların ortalaması ve standart sapmasıyla veriyor. @@metrikler precision, recall ve F1 değerlerini, @@sayilar ise yöntemlerin ürettiği senaryo sayılarını gösteriyor.

[[TABLO:ana]]

[[SEKIL:metrikler]]

İlk göze çarpan şey, yöntemlerin ürettiği senaryo sayıları arasındaki büyük fark. Zero-shot ortalama {{yontem.zero_shot.B.ort}} senaryo üretirken GHL ortalama {{yontem.ghl.B.ort}} senaryo üretti. Yani teknik başına üretim senaryo sayısını yaklaşık {{turet.ghl_zero_oran|0}} katına çıkardı. GHL-F'nin fonksiyon kombinasyonu istemi buna ortalama {{turet.ghl_f_ek_senaryo}} senaryo daha ekledi. GHL-F'nin çıktısı, truth senaryo başına yaklaşık {{turet.okuma_ghl_f|0}} senaryo demek. Başka bir deyişle, bir test mühendisinin bu çıktıyı kullanabilmesi için her gerçek test ihtiyacı başına yüz altmıştan fazla cümle okuması gerekiyor.

[[SEKIL:sayilar]]

Recall açısından GHL ve GHL-F zero-shot'tan daha iyi sonuç verdi (@@ana). GHL ortalama {{yontem.ghl.C.ort|1}}, GHL-F ortalama {{yontem.ghl_f.C.ort|1}}, zero-shot ise ortalama {{yontem.zero_shot.C.ort|1}} truth senaryoyu karşıladı. Fonksiyon kombinasyonu istemi bu deneyde GHL'nin karşıladıklarına yeni bir truth senaryo eklemedi. Hiçbir yöntemde recall değerinin 0,5'e ulaşmaması, 0,7 eşiğinde truth senaryoların yarısından fazlasının hiçbir üretilen senaryoyla eşleşmediği anlamına geliyor. Bunun nedenlerine Bölüm 3.7'de truth senaryo bazında bakıyoruz.

Precision değerleri bütün yöntemlerde düşük. Zero-shot'ın precision değeri ({{yontem.zero_shot.precision.ort|3}}) GHL ve GHL-F'den biraz daha yüksek. Bunun nedeni, zero-shot'ın az sayıda ve daha genel senaryo üretmesi; bu genel cümleler de truth senaryoların genel ifadelerine daha çok benziyor. GHL ve GHL-F'de ise teknik başına üretilen ayrıntılı senaryoların büyük çoğunluğu hiçbir truth senaryoya 0,7 düzeyinde benzemiyor.

GHL+ biçimlerine bakınca eleme adımının senaryo sayısını ciddi şekilde azalttığını görüyoruz. Tekilleştirme tek başına GHL-F çıktısını ortalama {{turet.azalma_tekil|%1}}, dayanak kontrolü tek başına {{turet.azalma_dayanak|%1}}, ikisi birlikte ise {{turet.azalma_ghl_plus|%1}} oranında küçülttü. Bu kadar azalmaya rağmen recall çok az düştü: GHL-F ortalama {{yontem.ghl_f.C.ort|2}}, GHL+ ise ortalama {{yontem.ghl_plus.C.ort|2}} truth senaryoyu karşıladı. Üç koşunun toplamında GHL+, GHL-F'nin karşıladığı truth senaryolardan yalnızca birini, tek bir koşuda kaybetti. Bu kayıp dayanak kontrolünden geliyor (Bölüm 3.5.3). Tekilleştirme tek başına hiçbir koşuda recall değerini düşürmedi. Sonuç olarak truth senaryo başına düşen üretilen senaryo sayısı GHL-F'de {{turet.okuma_ghl_f|0}}, GHL+'da ise {{turet.okuma_ghl_plus|0}} oldu.

Ancak makaledeki tanımla hesaplanan precision, beklediğimizin aksine eleme adımıyla artmadı: GHL-F'de {{yontem.ghl_f.precision.ort|3}} olan precision GHL+'da {{yontem.ghl_plus.precision.ort|3}} oldu. Bunun nedeni precision tanımının kendisi. Precision, en az bir truth senaryoyla eşleşen *üretilen* senaryoların oranı (D/B). Bir truth senaryoyla eşleşen bir senaryonun on farklı tekrarı varsa, bu on tekrarın her biri D'ye ayrı ayrı katkı yapıyor. Tekilleştirme bu tekrarları elediğinde B ile birlikte D de azalıyor. GHL-F'den GHL+'a geçerken D, B'den biraz daha hızlı azaldı ve precision hafifçe düştü. Eşleşen her truth senaryoya düşen eşleşen üretilen senaryo sayısı (D/C) GHL-F'de ortalama {{turet.d_c_ghl_f|1}}, GHL+'da ise {{turet.d_c_ghl_plus|1}} oldu. Yani eleme adımı, eşleşen senaryoların tekrarlarını da eşleşmeyenlerle benzer, hatta biraz daha yüksek bir oranda eledi. Bunun sebebi, truth senaryolarla eşleşen senaryoların çoğunlukla yer imi ekleme ve silme gibi temel işlevlerle ilgili olması ve modelin bu temel işlevler için çok sayıda tekrar üretmesi. Bu bulgu bize şunu gösteriyor: makaledeki precision ölçütü tekrarlı senaryoları cezalandırmıyor, hatta bir bakıma ödüllendiriyor. Tekrarları azaltmanın sağladığı fayda bu ölçütle görünmüyor.

## Koşular Arasındaki Değişkenlik

Kullandığımız komut satırı arayüzünde sıcaklık ayarlanamadığı için model her koşuda farklı senaryolar üretti. @@kosular her koşunun sonuçlarını ayrı ayrı veriyor.

[[TABLO:kosular]]

Senaryo sayıları koşudan koşuya değişse de yöntemlerin sıralaması bütün koşularda aynı kaldı: en az senaryoyu zero-shot, en çoğunu GHL-F üretti; GHL+ biçimleri de GHL-F çıktısını her koşuda benzer oranlarda küçülttü. Recall ise koşudan koşuya bir-iki truth senaryo kadar oynadı. Örneğin GHL-F ikinci koşuda 6, diğer iki koşuda 8 truth senaryoyu karşıladı. Karşılanan truth senaryolar büyük ölçüde hep aynı senaryolar (Bölüm 3.7). 21 senaryoluk bir truth kümesinde tek bir senaryonun recall değerini yaklaşık 0,05 değiştirdiğini düşünürsek, @@ana'deki zero-shot ile GHL arasındaki recall farkı koşular arasındaki oynamayla aşağı yukarı aynı büyüklükte. Öte yandan her koşuda GHL ve GHL-F zero-shot'tan en az bir truth senaryo fazla karşıladı; GHL+ ise her koşuda GHL-F ile aynı sayıda ya da bir eksik truth senaryo karşıladı. Yalnızca {{turet.kosu_sayisi}} koşu yaptığımız için istatistiksel anlamlılık testi uygulamadık.

## Eşik Duyarlılığı

Sonuçları en çok etkileyen parametre eşleşme eşiği θ. @@esik recall ve precision değerlerinin eşiğe göre nasıl değiştiğini gösteriyor; @@esik_recall, @@esik_precision ve @@esik_f1 ise aynı değerleri sayı olarak veriyor.

[[SEKIL:esik]]

[[TABLO:esik_recall]]

[[TABLO:esik_precision]]

[[TABLO:esik_f1]]

GHL-F'nin recall değeri θ = 0,7'de {{egri.ghl_f.e70.recall|3}} iken θ = 0,6'da {{egri.ghl_f.e60.recall|3}} oluyor. Precision da aynı değişiklikle {{egri.ghl_f.e70.precision|3}} düzeyinden {{egri.ghl_f.e60.precision|3}} düzeyine çıkıyor. Eşiği 0,8'e yükseltince GHL-F'nin recall değeri {{egri.ghl_f.e80.recall|3}} düzeyine iniyor. Yani 0,05'lik bir eşik değişikliği bile sonuçları kat kat değiştirebiliyor. Bunun nedeni, @@dagilim'te görüleceği gibi, üretilen senaryoların truth senaryolara benzerliklerinin büyük kısmının 0,5–0,75 aralığında toplanması. Eşik bu kalabalık bölgenin tam ortasına denk geldiğinde, küçük bir kaydırma bile çok sayıda senaryonun eşleşip eşleşmeme durumunu değiştiriyor.

Yöntemlerin birbirine göre sıralaması ise eşikten pek etkilenmiyor. Her eşik değerinde GHL ve GHL-F'nin recall değeri zero-shot'a eşit ya da ondan yüksek; GHL+ biçimlerinin recall değeri ise GHL-F'ye eşit ya da ondan biraz düşük. Fark en düşük eşikte (0,6) en belirgin. Dolayısıyla yöntemler arası karşılaştırmanın sonucu eşik seçimine bağlı değil. Ama mutlak değerleri tek başına yorumlamak (örneğin "recall 0,35'tir" demek) yanıltıcı olur. Bu bulgu, farklı embedding modelleri kullanan çalışmaların aynı sayısal eşikle elde ettiği değerlerin doğrudan karşılaştırılamayacağını da gösteriyor.

## GHL+ Eleme Adımının Etkisi

### Alt Adımların Katkısı

@@ana'deki üç GHL+ biçimi, eleme adımının iki parçasının katkısını ayrı ayrı gösteriyor. Senaryo sayısını en çok azaltan parça tekilleştirme ve bunu hiç model çağrısı yapmadan, sadece embedding hesabıyla yapıyor. Dayanak kontrolü tek başına uygulandığında daha az senaryo eliyor, ama her 20 senaryo için bir model çağrısı gerektirdiği için çok daha pahalı. İkisi birlikte uygulandığında dayanak kontrolü yalnızca tekilleştirmeden sonra kalan senaryolara uygulanıyor. Böylece hem en kısa senaryo listesi elde ediliyor hem de dayanak kontrolünün maliyeti yaklaşık yarıya iniyor. Tekilleştirme hiçbir koşuda recall değerini düşürmedi. Dayanak kontrolü içeren iki biçim ise üç koşunun birinde bir truth senaryoyu kaybetti.

@@eleme her koşuda eleme adımlarının kaç senaryo elediğini gösteriyor. Tekilleştirme, GHL-F çıktısındaki senaryoların ortalama {{turet.tekrar_orani|%1}} kadarını tekrar olarak buldu. Bu oran, teknik başına ayrı istem kullanmanın çok sayıda anlamca aynı senaryo doğuracağına dair Bölüm 1'deki beklentimizi doğruluyor. Dayanak kontrolü ise tek başına uygulandığında GHL-F senaryolarının ortalama {{turet.dayanak_yalniz_orani|%1}} kadarını, tekilleştirmeden sonra uygulandığında ise kalan senaryoların ortalama {{turet.ikisi_red_orani|%1}} kadarını belgede dayanağı olmayan senaryo olarak işaretledi.

[[TABLO:eleme]]

### Tekrar Eşiğinin Etkisi

Tekrar eşiğini (τ = 0,90) deneyden önce sabitlemiştik. @@tekrar_duyarlilik, aynı GHL-F çıktısına 0,85 ve 0,95 eşikleri uygulansaydı kaç senaryo kalacağını gösteriyor.

[[TABLO:tekrar_duyarlilik]]

Eşik düştükçe daha çok senaryo tekrar sayılıyor ve kalan senaryo sayısı belirgin şekilde azalıyor. τ = 0,95 gibi yüksek bir eşikte bile GHL-F çıktısının önemli bir kısmı eleniyor. Bu da çıktıda neredeyse kelimesi kelimesine aynı olan çok sayıda senaryo olduğunu gösteriyor. Eşiği hangi değerde tutacağımız, okuma yükünü azaltmakla farklı ayrıntıdaki senaryoları korumak arasında bir tercih. Biz deneyden önce belirlediğimiz 0,90'ı kullandık ve bu değerde tekilleştirme hiçbir koşuda recall değerini düşürmedi.

### Elenen Senaryolardan Örnekler

@@tekrar_ornek, tekilleştirmenin elediği senaryolardan benzerlik değerine göre aralıklı seçtiğimiz örnekleri, köşeli parantez içinde senaryoyu üreten teknikle birlikte veriyor.

[[TABLO:tekrar_ornek]]

Örneklere bakınca tekrarların önemli bir kısmının farklı tekniklerden geldiği görülüyor. Model "sınıflandırma ağacı yöntemi" ile "sınır değer analizi" istemlerinde ya da "senaryo testi" ile "eşdeğerlik sınıfları" istemlerinde aynı davranışı test eden cümleler üretmiş. Benzerliği 0,95'in üstündeki çiftler çoğunlukla kelime sırası ya da küçük ifade farkları dışında aynı cümleler. 0,90 civarındaki çiftlerde ise iki senaryo aynı işlevi test etse de ayrıntıları biraz farklı olabiliyor. Bunların elenmesi küçük bir bilgi kaybına yol açabilir. Ancak tekilleştirmeden sonra recall değerinin değişmemesi, bu kaybın truth senaryoların karşılanmasını etkilemediğini gösteriyor.

@@dayanak_ornek ise dayanak kontrolünün elediği senaryolardan örnekleri ve modelin bu kararlar için verdiği gerekçeleri gösteriyor.

[[TABLO:dayanak_ornek]]

Elenen senaryoların çoğu, gereksinim belgesinde tanımlanmamış hata durumlarını, sınır değerleri ya da arayüz ayrıntılarını varsayan senaryolar. Örneğin hiçbir yer imi seçili değilken bir kısayol tuşuna basılınca ne olacağı ya da yedekleme hedefine yazılamadığında nasıl bir hata mesajı çıkacağı belgede yazmıyor. Bu senaryolar test mühendisi için tamamen değersiz değil; bazıları belgedeki eksikleri ortaya çıkaran iyi sorular. Ama beklenen sonuçları belgeden çıkarılamadığı için doğrudan test senaryosu olarak kullanılamıyorlar. Modelin gerekçeleri kısa ve anlaşılır; bu da test mühendisinin eleme kararlarını hızlıca gözden geçirmesini kolaylaştırıyor.

Dayanak kontrolünün kararlarının her zaman doğru olmadığını da gördük. İlk koşuda dayanak kontrolünün elediği senaryolardan {{dayanak_red_esleseni}} tanesi aslında bir truth senaryoyla 0,7 eşiğinde eşleşen senaryolardı. İlk koşuda bunların elenmesi recall değerini düşürmedi, çünkü aynı truth senaryoyu karşılayan başka senaryolar korunmuştu. Üçüncü koşuda ise durum farklı. Klasörlerin silinmesiyle ilgili truth senaryoyu (Truth 11) karşılayan tek GHL-F senaryosu ("bir klasör silindiğinde alt klasörlerinin ve yer imlerinin de silindiğini ve silme işleminin iptal edilebildiğini doğrula"), "alt klasörleriyle birlikte silme ve silmeyi iptal etme seçeneği gereksinimlerde anlatılmıyor" gerekçesiyle elendi ve GHL+ bu truth senaryoyu kaybetti. Alt klasörlerle birlikte silme ve iptal seçeneği gerçekten belgede anlatılmıyor. Ama belge Yer İmi Yöneticisi'nde yer imlerinin ve klasörlerin silinmesinden bahsettiği için senaryonun ana davranışı belgeye dayanıyor. Bu örnek, belgenin ötesine geçen tek bir ayrıntının bütün senaryonun elenmesine yol açabildiğini gösteriyor. Yani hakem olarak kullandığımız model bazı geçerli senaryoları da reddedebiliyor ve dayanak kontrolü küçük de olsa bir recall riski taşıyor.

## Test Tasarım Tekniklerinin Katkısı

@@teknik_dagilim, ilk koşuda GHL-F senaryolarının hangi teknik isteminden geldiğini, tekilleştirmeden sonra kaçının kaldığını, kaçının dayanak kontrolünde elendiğini ve kaçının bir truth senaryoyla eşleştiğini gösteriyor. @@teknik_grafik aynı bilgiyi en çok senaryo üreten on beş kaynak için grafikle veriyor.

[[TABLO:teknik_dagilim]]

[[SEKIL:teknik_grafik]]

Bu tablodan üç önemli gözlem çıkıyor. Birincisi, model gereksinim belgesi için yalnızca belirtim tabanlı ve deneyim tabanlı teknikleri değil, deyim testi, dal testi, MC/DC ve veri akışı testi gibi *yapı tabanlı* teknikleri de listeledi. Yapı tabanlı teknikler kaynak kodunun yapısına dayanıyor [@iso29119_4]. Elimizde yalnızca bir gereksinim belgesi olduğu için bu teknikler gerçek anlamda uygulanamaz. Buna rağmen model bu teknikler için de yüzlerce senaryo üretti. Bu senaryolar çoğunlukla belirtim tabanlı tekniklerin ürettiği davranışları başka kelimelerle anlatıyor. Modelin teknik çıkarma adımında ISO/IEC/IEEE 29119-4'teki bütün teknikleri listeleme eğilimi, senaryo sayısındaki büyük artışın ve tekrarların temel nedeni.

İkincisi, tekniklerin tekrar üretme eğilimleri ve truth senaryolarla eşleşme oranları birbirinden çok farklı. Deyim testi, dal testi ve MC/DC gibi yapı tabanlı tekniklerin ve keşif testinin senaryolarının yaklaşık üçte ikisi tekilleştirmede elendi; bunlar büyük ölçüde başka tekniklerin ürettiklerinin tekrarı. Eşdeğerlik sınıfları ve sınır değer analizi gibi klasik belirtim tabanlı tekniklerin senaryolarının ise çoğu tekilleştirmeden sonra da kaldı; yani bu teknikler daha özgün senaryolar üretiyor. Ancak bu özgün senaryolar belirli girdi değerlerine ve sınırlara odaklandığı için genel ifadeli truth senaryolarla daha az eşleşti. En çok eşleşme ise keşif testi, deyim testi ve MC/DC senaryolarından geldi. Bu tekniklerin adları farklı olsa da model bunlar için yer imi ekleme ve silme gibi temel işlevleri genel cümlelerle anlatan senaryolar üretmiş; bu da hem tekrarlarını hem de truth senaryolarla eşleşmelerini artırmış.

Üçüncüsü, fonksiyon kombinasyonu isteminin ürettiği senaryoların neredeyse hiçbiri dayanak kontrolünde elenmedi. Bu senaryolar doğrudan belgedeki fonksiyon adlarından türetildiği için belgeye sıkı sıkıya bağlı. Teknik istemlerinden gelen senaryolarda ise dayanak kontrolünün eleme oranı teknikten tekniğe pek değişmedi: tekilleştirmeden sonra kalan senaryoların çoğu teknikte yaklaşık beşte biri ile üçte biri arası "dayanağı yok" diye işaretlendi. Yani dayanaksız senaryo üretme eğilimi belli bir teknikten değil, modelin "olabildiğince çok senaryo" isteğine karşılık belgede yazmayan durumları da tahmin etmesinden kaynaklanıyor.

## Truth Senaryoların Karşılanması

Recall değerinin neden düşük kaldığını anlamak için her truth senaryonun ayrı ayrı karşılanıp karşılanmadığına baktık. @@truth_kapsama, her truth senaryo için her yöntemin kaç koşuda eşleşme sağladığını ve koşulardaki en yüksek benzerlik değerini veriyor.

[[TABLO:truth_kapsama]]

{{truth}} truth senaryodan {{turet.truth_hic_yok}} tanesi hiçbir yöntemde ve hiçbir koşuda 0,7 eşiğinde karşılanamadı. Bu senaryolara bakınca iki ortak özellik dikkat çekiyor. Birincisi, bazı truth senaryolar gereksinim belgesindeki kullanım senaryolarına doğrudan karşılık gelmeyen, test matrisini yazan kişinin deneyiminden gelen ayrıntılar. Sütunların yeniden boyutlandırılması, sütunların gösterilip gizlenmesi, sütuna göre sıralama ya da bir öğenin kendi üzerine bırakılamaması gibi. Bu ayrıntılar belgede ya hiç geçmiyor ya da yalnızca dolaylı olarak geçiyor. İkincisi, bazı truth senaryolar çok kısa ve özel terimler içeriyor ("disclosure triangles", "custom keyword" gibi). Kısa bir cümle ile ayrıntılı bir üretilen senaryo aynı davranışı anlatsa bile embedding benzerlikleri düşük kalabiliyor.

Bu ikinci durumun etkisi @@dagilim'te de görülüyor. Şekil, ilk koşuda GHL-F ve GHL+ senaryolarının en yakın truth senaryoya benzerliklerinin dağılımını gösteriyor. Senaryoların çok büyük kısmı 0,7 eşiğinin altında kalıyor. GHL-F için truth senaryoların en iyi eşleşme değerlerinin ortalaması {{turet.truth_en_iyi_ort_ghl_f|2}} çıktı. Yani ortalama bir truth senaryo, binlerce üretilen senaryo arasında bile en iyi eşleşmesini eşiğin hemen altında buluyor. Bu da eşiğe yakın eşleşmeleri elle incelemeyi önemli kılıyor.

[[SEKIL:dagilim]]

@@truth_kapsama ayrıca GHL+'ın karşıladığı truth senaryoların, Truth 11 dışında, GHL-F'ninkilerle aynı olduğunu gösteriyor. Truth 11'i GHL-F üç koşunun yalnızca birinde ve eşiğin hemen üstünde bir benzerlikle (0,72) karşıladı. Dayanak kontrolü bu tek eşleşmeyi de elediği için GHL+'da bu senaryo karşılanamadı (Bölüm 3.5.3). Zero-shot'ın karşılayıp GHL'nin karşılayamadığı ya da tersi durumdaki senaryolar ise iki yaklaşımın birbirini tamamlayabileceğini düşündürüyor.

Embedding benzerliğinin bir eşleşmeyi gerçekten yakalayıp yakalamadığını görmek için @@en_yakin, en iyi, ortanca ve en kötü karşılanan üç truth senaryo için her yöntemin ürettiği en yakın senaryoyu gösteriyor. Tablo üç önemli durumu örnekliyor. En iyi karşılanan truth senaryo "birden fazla yer iminin aynı anda silinmesi". GHL-F'nin buna en yakın senaryosu ise hiçbir öğe seçili değilken silme kısayolunun hiçbir şey yapmadığını test eden bir senaryo. İkisi aynı işlevden (silme) bahsetse de farklı davranışları test ediyor. Buna rağmen benzerlikleri eşiğin belirgin şekilde üstünde ve ölçümde eşleşme sayıldı. Yani embedding benzerliği, ortak kelimeler ve ortak konu yüzünden *yanlış eşleşmeler* de üretebiliyor. Ortanca durumdaki truth senaryo için yöntemlerin en yakın senaryoları konu olarak ilgili, ama doğrudan aynı testi anlatmıyor. En kötü durumdaki "sütuna göre sıralama ve ters sıralama" senaryosu için ise yöntemlerin en yakın senaryoları, ayırıcılarla bölünmüş bir klasörün bölüm bölüm sıralanmasını test ediyor. Bu senaryolar sıralamayla ilgili; ama truth senaryodaki "sütuna göre" ve "ters sıralama" ayrıntıları belgede olmadığı için model bu davranışı hiç üretmemiş ve benzerlik 0,5'in altında kalmış.

[[TABLO:en_yakin]]

Benzerlik değerlerinin genelde düşük kalmasının bir nedeni de senaryo uzunlukları arasındaki fark. @@uzunluk, truth senaryoların ortalama {{uzunluk.truth|1}} kelime olduğunu, üretilen senaryoların ise ortalama {{uzunluk.ghl_f|1}} kelime uzunluğunda olduğunu gösteriyor. Üretilen senaryolar test edilen davranışın yanında koşulları ve beklenen sonucu da anlattığı için daha uzun. Kısa ve genel bir truth cümlesi ile uzun ve ayrıntılı bir üretilen cümle aynı davranışı anlatsa bile, ayrıntılar embedding vektörünü farklı yönlere çektiği için benzerlik düşüyor.

[[TABLO:uzunluk]]

## Eşik Civarındaki Eşleşmelerin El ile Kontrolü

Embedding benzerliğine dayanan eşleşmenin gerçekten aynı testi bulup bulmadığını görmek için ilk koşudaki GHL+ senaryolarından benzerliği 0,65–0,75 aralığında, yani eşiğe en yakın on eşleşmeyi seçtik (@@esik_civari). Son sütun, iki senaryonun aynı davranışı test edip etmediğine dair ekip kararını gösteriyor.

[[TABLO:esik_civari]]

Bu kontrolü, otomatik ölçümün eşik bölgesinde ne kadar güvenilir olduğunu görmek için yaptık. Tablodaki on çiftin benzerliği 0,697 ile 0,703 arasında; yani yarısı ölçümde eşleşme sayılmış, diğer yarısı sayılmamış. Bizim ilk okumamıza göre on çiftin hiçbirinde üretilen senaryo truth senaryoyla aynı davranışı test etmiyor. Örneğin "bir yer imine klavye kısayolu atanabildiğini doğrula" senaryosu, "çift tıklanan yer iminin tarayıcı penceresinde açıldığını doğrula" truth senaryosuyla 0,703 benzerlikle eşleşmiş sayılmış. Aynı şekilde sunucuya otomatik dışa aktarma ve ziyaret edilmeyen yer imlerinin listelenmesi gibi farklı işlevler de "yeni yer imi oluşturulabildiğini doğrula" truth senaryosuna eşiğin hemen altında ya da üstünde benzemiş. Bu çiftlerin ortak noktası aynı nesneden (yer imi) ve benzer eylemlerden bahsetmeleri. Bu gözlem, eşiğin hemen üstündeki eşleşmelerin bir kısmının yanlış eşleşme olduğunu, dolayısıyla otomatik ölçümün bu bölgede recall ve precision değerlerini olduğundan yüksek gösterebileceğini düşündürüyor. Tablonun son sütununu ekip olarak bağımsız şekilde dolduracağız; bu kontrolün daha geniş bir örnekle tekrarlanması gerekiyor.

## Maliyet

@@maliyet, her yöntemin koşu başına ortalama model çağrısı sayısını, çağrıların toplam süresini ve token kullanımını veriyor.

[[TABLO:maliyet]]

Zero-shot tek bir çağrıyla ve yaklaşık bir dakikada bitiyor. GHL ve GHL-F ise teknik başına bir çağrı gerektirdiği için yirmiden fazla çağrı yapıyor ve çok daha fazla token kullanıyor. GHL+ (iki parça birlikte), GHL-F'ye göre ortalama {{turet.ek_cagri_ghl_plus|0}} ek çağrı ve yaklaşık {{turet.ek_token_ghl_plus|1}} milyon ek token gerektirdi; bu, GHL-F'nin token kullanımının yaklaşık {{turet.token_kat_ghl_plus|1}} katı demek. Ek maliyetin tamamı dayanak kontrolünden geliyor. Tekilleştirme yerel embedding modeliyle birkaç saniyede bitiyor ve model çağrısı gerektirmiyor. Dayanak kontrolünü tek başına uygulamak ise tekilleştirilmemiş binlerce senaryo için çağrı gerektirdiğinden en pahalı biçim. Bu yüzden tekilleştirmeyi dayanak kontrolünden *önce* uygulamak hem maliyet hem de sonuç açısından doğru sıralama.

Çağrı süreleri, çağrıların sırayla yapıldığı varsayılarak hesaplanmış toplam süreler. Bağımsız çağrıları dörder dörder paralel çalıştırdığımız için gerçek bekleme süresi bunun yaklaşık dörtte biri kadar. Bir test mühendisinin tek bir senaryoyu yazmasının birkaç dakika sürdüğünü düşünürsek [@masuda2026], bütün yöntemlerin maliyeti elle yazmaya göre düşük. Ancak precision düşük olduğu için üretilen senaryoları okuyup ayıklamak da zaman alıyor. GHL+'ın okunacak senaryo sayısını azaltması bu açıdan pratik bir kazanç.

## Temel Alınan Çalışmayla Karşılaştırma

Kullandığımız model, embedding modeli, gereksinim belgesinin sürümü ve truth kümesi farklı olduğu için sonuçlarımızı makaledeki sayılarla doğrudan karşılaştıramayız. Bu yüzden burada yalnızca eğilimleri karşılaştırıyoruz [@masuda2026].

Makale, Mozilla verisinde teknik başına üretimin recall değerini zero-shot'a göre artırdığını ama precision değerinin düşük kaldığını bildiriyor. Biz de aynı eğilimi gördük: GHL ve GHL-F zero-shot'a göre daha fazla truth senaryo karşıladı, precision ise bütün yöntemlerde düşük kaldı. Makaleye göre GHL-F'nin fonksiyon kombinasyonu senaryoları recall değerini GHL'ye göre artırıyor; bizim deneyimizde ise fonksiyon kombinasyonu istemi recall değerine bir katkı yapmadı.

En belirgin fark üretilen senaryo sayısında. Makalede üretilen senaryo sayısı truth senaryo sayısının birkaç katı düzeyinde kalırken, bizim deneyimizde GHL-F truth senaryo sayısının yüz katından fazla senaryo üretti. Bunun iki olası nedeni var. Birincisi, kullandığımız model "olabildiğince çok senaryo" isteğine çok daha uzun yanıtlar verdi ve teknik başına yüzlerce senaryo üretti. İkincisi, model teknik çıkarma adımında yirmiden fazla teknik listeledi. Bu fark, istem tabanlı yöntemlerin davranışının kullanılan modele çok bağlı olduğunu gösteriyor: aynı istemler farklı bir modelle bambaşka ölçekte çıktılar doğurabiliyor. GHL+ gibi bir eleme adımının değeri de tam olarak böyle bir durumda ortaya çıkıyor.

## Gemini ile Yapılan İlk Deneme

Deneye ilk olarak Google'ın Gemini modelleriyle başladık [@gemini_docs]. Bu denemenin ilk koşusunda zero-shot 51, GHL ise 229 senaryo üretti. Ancak ücretsiz katmanın üretim modeli için günde 20 istek sınırı, sunucunun yoğunluk yüzünden sık sık verdiği geçici hatalar ve yeniden denemelerin kotayı hızla tüketmesi nedeniyle GHL-F ve GHL+ adımlarına geçemedik; tek bir koşu bile tamamlanamadı. Bunun üzerine üretimi Claude Haiku'ya taşıdık. Gemini embedding modelinin günlük 1.000 metinlik sınırı da binlerce senaryoyu ölçmeye yetmediği için embedding hesabını yerel Sentence-BERT modeline taşıdık. İlk denemenin kayıtları `deney/gemini/` klasöründe duruyor; tamamlanmadığı için sonuçlara katmadık. Bu deneyim bize şunu gösterdi: ücretsiz API katmanları küçük denemeler için yeterli, ama teknik başına üretim gibi çok sayıda çağrı gerektiren yöntemleri değerlendirmede ciddi bir engel oluşturuyor.

## Web Arayüzü

Deney sonuçlarını projenin web arayüzüne eklediğimiz "GHL+ deneyi" sayfasında gösteriyoruz (@@arayuz_ozet). Sayfanın üst kısmında üç koşunun ortalama sonuçları, altında ise seçilen yöntemin ilk koşuda ürettiği senaryolar yer alıyor. GHL+ seçildiğinde sayfada açılıp kapanabilen bir "Elenen testler" listesi de çıkıyor (@@arayuz_eleme). Bu listede tekilleştirmede elenen her senaryonun yanında korunan benzer senaryoya olan benzerliği, dayanak kontrolünde elenen her senaryonun yanında ise modelin gerekçesi yazıyor. Böylece test mühendisi eleme kararlarını tek tek gözden geçirebiliyor ve hatalı bulduğu bir kararı, örneğin Bölüm 3.5.3'teki klasör silme örneğini, fark edebiliyor. Arayüz deney sırasında kaydedilen dosyaları okuduğu için model çağrısı yapmıyor ve API anahtarı gerektirmiyor.

[[SEKIL:arayuz_ozet]]

[[SEKIL:arayuz_eleme]]

## Geçerliliği Sınırlayan Etkenler

Sonuçları yorumlarken şu sınırlılıkları göz önünde bulundurmak gerekiyor.

*Tek veri kümesi.* Deneyi yalnızca Mozilla yer imleri verisiyle yaptık. Truth kümesi {{truth}} senaryodan oluşuyor; recall değerindeki tek bir senaryoluk fark yaklaşık 0,05'lik bir değişime karşılık geliyor. Farklı alanlarda ve daha büyük veri kümelerinde sonuçlar farklı çıkabilir.

*Truth kümesinin niteliği.* Truth senaryolar yaklaşık yirmi yıl önce yazılmış bir test matrisinden geliyor ve gereksinim belgesinin bugünkü haliyle birebir örtüşmüyor. Gereksinim belgesi de makaledekinin yaklaşık iki katı uzunlukta. Bu yüzden bazı truth senaryolar belgeden çıkarılması zor ayrıntılar içeriyor.

*Ölçüm yöntemi.* Eşleşme kararı embedding benzerliğine ve eşiğe bağlı. Eşik eğrisi yöntemlerin sıralamasının eşikten bağımsız olduğunu gösterse de mutlak değerler eşiğe çok duyarlı. Ayrıca el kontrolünde eşiğin hemen üstündeki bazı eşleşmelerin aslında farklı davranışları test eden senaryolar olduğunu gördük (Bölüm 3.8). Bu nedenle ölçtüğümüz recall değerleri gerçek kapsamadan yüksek olabilir. Bunlara ek olarak makaledeki embedding modeli (text-embedding-3-small) yerine `all-mpnet-base-v2` kullandığımız için sayısal değerler makaledekilerle doğrudan karşılaştırılamaz.

*Model ve rastlantısallık.* Bütün sonuçları tek bir modelle (Claude Haiku) elde ettik. Sıcaklık ayarlanamadığı için koşular arasında farklılık var. Bu farklılığı üç koşuyla ölçtük, ama istatistiksel anlamlılık testi için koşu sayısı yeterli değil.

*Hakem olarak dil modeli.* Dayanak kontrolünde aynı model hem senaryoları üretti hem de değerlendirdi. Dil modellerinin hakem olarak kullanıldığında sistematik yanlılıklar gösterebildiği biliniyor [@zheng2023]. Dayanak kararlarının doğruluğunu insan uzmanlara ayrıca değerlendirtmedik; yalnızca recall üzerindeki etkisini ölçtük.

*Precision ölçütü.* Bölüm 3.2'de gösterdiğimiz gibi makaledeki precision tanımı tekrarlı senaryoları cezalandırmıyor. Bu yüzden GHL+'ın okuma yükünde sağladığı azalma bu ölçütte görünmüyor. Tekrarları hesaba katan bir ölçüt (örneğin eşleşen benzersiz senaryo sayısı) GHL+'ın etkisini daha iyi gösterebilir. Ancak makaleyle karşılaştırılabilirliği korumak için biz makaledeki tanımı kullandık.
