# Stadyum senaryo dili
Saha: x yatay (-30..30), z kaleye uzaklik. Kale z=0, direkler x=-6 ve 6. Ceza sahasi cizgisi z=16.5, penalti noktasi z=11, orta saha z=52. Oyun hep z 3..40 arasinda gecer. Hucum eden takim z'yi KUCULTEREK kaleye gider.
Oyuncular: "b10","b7","b11","b4","b5","b9","b3","b6","b8" = BIZIM takim (beyaz). "k..." = rakip (kirmizi). Kaleci: biz savunuyorsak "bgk", rakip savunuyorsa "gk" (yaklasik [0,2.6]). Sadece hikayede is yapan 3-6 oyuncuyu yaz; iki takimin geri kalanini motor kendisi sahaya koyar ve topla birlikte hareket ettirir. Iki oyuncu arasinda en az 1.6 birim olsun. HICBIR OYUNCU DURMASIN: her bolumde her oyuncuya en az 2-4 yol noktasi ver (cekilme, kosu, kayma).
ZAMAN degeri: saniye (bolum basindan), "%40" (bolumun yuzdesi), "son", ya da "@kelime" / "@kelime+0.3" / "@kelime-0.2" (o kelime SOYLENDIGI an; kelime bolumun "yazi" alaninda aynen gecmeli, basi yeter). Gorsel olaylari hep @kelime ile bagla ki ses ve goruntu ayni anda olsun.
Bolum alanlari:
- metin: seslendirilecek cumle. yazi: ekrandaki hali (ayni kelimeler; yalniz "yirmi yedi" yerine "27" gibi rakam olabilir).
- kes: true ise sahne sifirdan kurulur (kamera kesmesi). Kesme varsa ve ilk bolumde "oyuncular" tum figurleri [0,x,z] ile baslatmali. Kesme yoksa figurler son yerinden devam eder.
- oyuncular: {"b10":[[zaman,x,z],...]} yol noktalari. Kosu hizi saniyede 3-7 birim.
- poz (istege bagli): {"b4":[[zaman,"hamle"]]}; hamle, sut, sevinc, dur, dus, ucus (kaleci topun gittigi yone ucar), ucussol (ters koseye ucar). null = otomatik.
- bak (istege bagli): {"b4":[[zaman,"top"]]} yuzunu topa/oyuncuya cevir.
- top: [{"t":0,"kim":"b10"}] top o oyuncuda; {"t":"@pas","hedef":"b7" ya da [x,z],"sure":0.7,"yuk":0} pas/sut (yuk: havadan pasin yuksekligi 3-5); pas alan icin hemen ardindan {"t":"@pas+0.7","kim":"b7"}. Gol: hedef [-4.6,-2.3], "sure":0.55, "son_yuk":0.8.
- CALIM: top listesine {"t":"son-1.8","kim":"b10","calim":"cek"} yaz; oyuncu hareketi gercekten yapar, top ayaginda kalir. "cek" top cekme (0.62 sn, SAĞ ANALOG yana basili tut), "makas" (0.72 sn, SAĞ ANALOG ileriden yana cevir), "sahte" sahte sut (0.78 sn, DAİRE sonra hemen ÇARPI). Ters yon icin sonuna eksi: "cek-". Calim aninda oyuncu yavas ilerlesin, savunmaci 2 birim onde "hamle" yapsin, hareketin sonunda oyuncu 1-1.5 birim yana cikip hizlansin. Yalniz bu uc calim cizilebilir, baskasini yazma. Çalım boyunca savunmacı da kadrajda kalsın.
- kamera: Yeni maçın ve her yeni pozisyonun ana planı [{"t":0,"tip":"yayin_genis"}]. Pası, koşuyu, savunmayı ve kaleyi tek geniş açıdan izle. Top kaleye girene veya pozisyon bitene kadar açıyı koru. Kamera saha oyuncularını ve kaleyi kendisi kadraja alır. Ek yakınlaştırma yazma. "oyun" ve "genis" eski bölümler için kullanılabilir.
- cizim: {"tur":"ok","a":"b10" ya da [x,z],"b":...,"renk":"yesil|beyaz|kirmizi|sari","kesik":true,"egri":-1.5,"t":..,"bit":..}; {"tur":"bolge","yer":[x,z],"r":[5,4],"renk":"yesil","yazi":"BOŞLUK"}; {"tur":"halka","kim":"b4"}; {"tur":"cizgi","a":"k9","b":"kale"}.
- tus: {"t":"@Üçgen-0.05","bit":"son","tuslar":["ÜÇGEN"],"basili":false,"sol":[dx,dy],"sag":[dx,dy],"ad":"ÜÇGEN","alt":"Ara pas"}. Tuslar: L1 L2 R1 R2 ÜÇGEN DAİRE ÇARPI KARE "SOL ANALOG" "SAĞ ANALOG" YÖN. Tus gecen HER bolumde bu panel olmali. alt en fazla 20 harf.
- skor (en ustte, bolum disinda): "skor":{"dakika":78,"saniye":12,"skor":"1 - 1","gol":"1 - 2"}; damgada GOL yazinca tabela "gol" degerine doner.
- halka: kontrol edilen oyuncunun ustunde ok ve ayaginda halka gosterir; her bolumde "biz" hangi oyuncuysak ona koy.
- damga: {"t":"@geçer","yazi":"GEÇİLDİN","renk":"kirmizi|yesil"} kısa sonuç yazısı. Geniş yayında sonuç, skora yakın gösterilir. Sonuç veya tuş dizisi varken abone çağrısı bu alanı kapatmaz.
- soru: {"t":0.05,"yazi":"forumdaki soru","y":440} yalniz ilk bolumde. cip: [["@Bir",0,"aktif"]] ustteki adim seridi (cipler listesindeki sira; durum bos|aktif|dogru|yanlis).
- secim: {"t":"@Sen","yazi":"KISA SORU","sik":[["A","ÇALIM"],["B","ARA PAS"]]} yalniz son bolumde.

- yuz kamerası: {"tip":"yuz","kim":"k9","aci":2.15,"uzak":7,"yuk":2.2,"by":2.1} oyuncunun yüzünü gösterir. Sonuçtan sonra kısa bir tepki için kullan. Yeni pozisyonu geniş açıyla aç. Çizimler varken yakın plana geçme.
- tekrar: [{"t":"@Kendi","bit":"son","kaynak":["@açıldığı","@Daire+0.8"],"kamera":{"tip":"yan","kim":["k9","b4"],"uzak":11,"yuk":2.6,"aci":-0.35,"by":1.3}}] ayni bolumdeki kilit ani yavas cekimle yakindan tekrar gosterir. Yalnız ayrıca istenen tekrarlar için kullan. Tekrarda gorunecek cizime "tekrarda":true yaz.
- cizim tur "sonraki": {"tur":"sonraki","kim":"b4"} sirada secilecek oyuncunun ustunde gri ok.
- adlar (en ustte): "adlar":{"b4":"STOPER"} kontrol edilen oyuncunun alt soldaki plakasinda yazar.


## Mekanik V3 (yeni senaryolar)
En üstte mekanik_v3:true. Top olayında stil: "pas" (takım arkadaşı hedefi), "normal", "plase", "asirtma", "sert", "yerden" (koordinat hedefi); ayak:"sol" veya "sag". Plase, kavisli top ve iç ayak; aşırtma, kısa süpürme ve yükselen/alçalan top; yerden şut alçak gider. falso yönü uçuş doğrultusuna göre yanal. Top sahibi olayında surus:"kontrollu" veya "depar"; kontrollü sprint R1, depar R2 (klasik PS düzeni). Deparı 5–8 birim/sn, kontrollü sürüşü 2.5–4.5 birim/sn tasarla. Profiller: {"b7":"patlayici","b9":"uzun_forvet","b10":"teknik","k4":"guclu_stoper"}; özgün vücut, tercih edilen ayak ve adım uzunluğu. KKG iddiaları doğrulanmış kaynak olmadan kullanılmaz.

## Geniş maç yayını
Yeni üretilen normal maçlarda yaz.py, karakter_v4 seçeneğini açar ve ana planı yayin_genis olarak kaydeder. Özel çekimler kendi açılarını korur. Tekrar, taktik tahtası, reklam, kart veya özel yayın içeren bölümler otomatik dönüşüme girmez. Önceden kaydedilmiş senaryoların kamera seçimi korunur.

## Top kontrolü ve ayakta müdahale
Yeni maç sahnelerinde mekanik_v5 açılır. Kayıtlı V3 ve V4 dosyaları, bu seçenek yoksa kendi hareketlerini korur. Kısa kontrol için surus değerini kontrollu, boş alanda hızlanmak için depar seç. Birlikte koşan iki rakibin merkezlerini çakıştırma. Omuz tepkisi kalabalıktaki bütün oyunculara uygulanmaz. Top taşıyıcısı ve yanındaki rakip arasındaki mesafeye, yöne ve dengeye bağlıdır.

Savunmacı gerçekten topu kazanıyorsa taşıyıcı olayından sonra aynı sahnede rakip oyuncuya yeni bir top olayı ver. Örneğin `{"t":1.6,"kim":"k6","kazan":"ayak","aci":0.05,"ayak":"sag","surus":"kontrollu"}`. Yön, +z ekseninden +x yönüne radyanla ölçülür. Ayağı sag veya sol seç. Savunmacı temasın 0,6 saniye öncesinden 0,6 saniye sonrasına kadar konumunu korusun. Topa erişemeyen oyuncuya top devretme. Pas sonrası kavisli destek koşusu için pas olayına `"takip":[2.85,3.45,12.0,1.55]` eklenebilir. Değerler süre, hedef x, hedef z ve yanal kavis miktarıdır.

Kadronun özel yüz görselini depo dışında tut. FUT10_YUZ_ATLASI özel dosyanın yoludur. Bu değişken yoksa standart maçlarda mevcut modeller kullanılır. Özel kadro isteyen denemeler eksik dosyayla çalışmaz. Geniş açı denetimini 1080×1920 çözünürlükte `python -B stadyum/test_karakter_sahne.py --duello -v` ile çalıştır. İlk iki pozisyon için --duello seçeneğini kaldır.

Özel dosya hazır olduğunda `python -B stadyum/duello_tekrar.py 0 savunma.mp4` ve `python -B stadyum/duello_tekrar.py 1 omuz.mp4` ile 45'er karelik sessiz saha kamerası çekimleri üretilir. Bunlar kurgu için ayrı kliplerdir. Ses, ekran yazısı ve klip birleştirme bu komutlarda yoktur.
