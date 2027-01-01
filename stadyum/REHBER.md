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
- CALIM: top listesine {"t":"son-1.8","kim":"b10","calim":"cek"} yaz; oyuncu hareketi gercekten yapar, top ayaginda kalir. "cek" top cekme (0.62 sn, SAĞ ANALOG yana basili tut), "makas" (0.72 sn, SAĞ ANALOG ileriden yana cevir), "sahte" sahte sut (0.78 sn, DAİRE sonra hemen ÇARPI). Ters yon icin sonuna eksi: "cek-". Calim aninda oyuncu yavas ilerlesin, savunmaci 2 birim onde "hamle" yapsin, hareketin sonunda oyuncu 1-1.5 birim yana cikip hizlansin. Yalniz bu uc calim cizilebilir, baskasini yazma. Kamera "omuz" uzak 9.5.
- kamera: ANA KAMERA mac yayinidir: {"t":0,"tip":"oyun","uzak":27,"yuk":15,"kay":-2.5} yandan ve yuksekten topu izler (uzak 22-31, yuk 11-18). Taktik cizim ya da kale gerekiyorsa "genis" kullan. Gol/kacis aninda {"tip":"omuz","kim":"k9","hedef":"kale","uzak":13,"yuk":5.2,"yan":1,"ileri":7,"fov":1.0}. Ayri bir secenek: [{"t":0,"tip":"genis","kim":["b10","b7","k4"],"egim":45,"kale":true}] herkesi kadraja alir (en cok bunu kullan); {"tip":"omuz","kim":"b10","hedef":"k4","uzak":7.6,"yan":1} sirtindan; {"tip":"yan","kim":["b10","k4"],"uzak":11,"yuk":3.4,"aci":0.15} yandan yakin; {"tip":"kale"} gol ani.
- cizim: {"tur":"ok","a":"b10" ya da [x,z],"b":...,"renk":"yesil|beyaz|kirmizi|sari","kesik":true,"egri":-1.5,"t":..,"bit":..}; {"tur":"bolge","yer":[x,z],"r":[5,4],"renk":"yesil","yazi":"BOŞLUK"}; {"tur":"halka","kim":"b4"}; {"tur":"cizgi","a":"k9","b":"kale"}.
- tus: {"t":"@Üçgen-0.05","bit":"son","tuslar":["ÜÇGEN"],"basili":false,"sol":[dx,dy],"sag":[dx,dy],"ad":"ÜÇGEN","alt":"Ara pas"}. Tuslar: L1 L2 R1 R2 ÜÇGEN DAİRE ÇARPI KARE "SOL ANALOG" "SAĞ ANALOG" YÖN. Tus gecen HER bolumde bu panel olmali. alt en fazla 20 harf.
- skor (en ustte, bolum disinda): "skor":{"dakika":78,"saniye":12,"skor":"1 - 1","gol":"1 - 2"}; damgada GOL yazinca tabela "gol" degerine doner.
- halka: kontrol edilen oyuncunun ustunde ok ve ayaginda halka gosterir; her bolumde "biz" hangi oyuncuysak ona koy.
- damga: {"t":"@geçer","yazi":"GEÇİLDİN","renk":"kirmizi|yesil","y":455} kisa sonuc yazisi. Tus paneli ekrandayken y 455, degilken 1290 olabilir.
- soru: {"t":0.05,"yazi":"forumdaki soru","y":440} yalniz ilk bolumde. cip: [["@Bir",0,"aktif"]] ustteki adim seridi (cipler listesindeki sira; durum bos|aktif|dogru|yanlis).
- secim: {"t":"@Sen","yazi":"KISA SORU","sik":[["A","ÇALIM"],["B","ARA PAS"]]} yalniz son bolumde.

- yuz kamerasi: {"tip":"yuz","kim":"k9","aci":2.15,"uzak":7,"yuk":2.2,"by":2.1} oyuncunun yuzunu ve kosusunu yakindan gosterir. aci: b takimi icin 0.35 / -0.55, k takimi icin 2.15 / -2.15. Videonun ILK 1.5-2 saniyesi yuz ile acilir, sonra "oyun" kamerasina gecilir; ortada 1-2 kez daha en fazla 1.5 sn kullanilir. Cizim olan anda kullanma.
- tekrar: [{"t":"@Kendi","bit":"son","kaynak":["@açıldığı","@Daire+0.8"],"kamera":{"tip":"yan","kim":["k9","b4"],"uzak":11,"yuk":2.6,"aci":-0.35,"by":1.3}}] ayni bolumdeki kilit ani yavas cekimle yakindan tekrar gosterir. Bolum basina en fazla bir, videoda 1-2 tane. Tekrarda gorunecek cizime "tekrarda":true yaz.
- cizim tur "sonraki": {"tur":"sonraki","kim":"b4"} sirada secilecek oyuncunun ustunde gri ok.
- adlar (en ustte): "adlar":{"b4":"STOPER"} kontrol edilen oyuncunun alt soldaki plakasinda yazar.


## Mekanik V3 (yeni senaryolar)
En üstte mekanik_v3:true. Top olayında stil: "pas" (takım arkadaşı hedefi), "normal", "plase", "asirtma", "sert", "yerden" (koordinat hedefi); ayak:"sol" veya "sag". Plase, kavisli top ve iç ayak; aşırtma, kısa süpürme ve yükselen/alçalan top; yerden şut alçak gider. falso yönü uçuş doğrultusuna göre yanal. Top sahibi olayında surus:"kontrollu" veya "depar"; kontrollü sprint R1, depar R2 (klasik PS düzeni). Deparı 5–8 birim/sn, kontrollü sürüşü 2.5–4.5 birim/sn tasarla. Profiller: {"b7":"patlayici","b9":"uzun_forvet","b10":"teknik","k4":"guclu_stoper"}; özgün vücut, tercih edilen ayak ve adım uzunluğu. KKG iddiaları doğrulanmış kaynak olmadan kullanılmaz.
