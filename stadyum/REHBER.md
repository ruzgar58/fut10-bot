# Stadyum senaryo dili
Saha: x yatay (-30..30), z kaleye uzaklik. Kale z=0, direkler x=-6 ve 6. Ceza sahasi cizgisi z=16.5, penalti noktasi z=11, orta saha z=52. Oyun hep z 3..40 arasinda gecer. Hucum eden takim z'yi KUCULTEREK kaleye gider.
Oyuncular: "b10","b7","b11","b4","b5","b9","b3","b6","b8" = BIZIM takim (beyaz). "k..." = rakip (kirmizi). Kaleci: biz savunuyorsak "bgk", rakip savunuyorsa "gk" (yaklasik [0,2.6]). En fazla 7 figur. Figurler iri: iki oyuncu arasinda en az 2 birim olsun.
ZAMAN degeri: saniye (bolum basindan), "%40" (bolumun yuzdesi), "son", ya da "@kelime" / "@kelime+0.3" / "@kelime-0.2" (o kelime SOYLENDIGI an; kelime bolumun "yazi" alaninda aynen gecmeli, basi yeter). Gorsel olaylari hep @kelime ile bagla ki ses ve goruntu ayni anda olsun.
Bolum alanlari:
- metin: seslendirilecek cumle. yazi: ekrandaki hali (ayni kelimeler; yalniz "yirmi yedi" yerine "27" gibi rakam olabilir).
- kes: true ise sahne sifirdan kurulur (kamera kesmesi). Kesme varsa ve ilk bolumde "oyuncular" tum figurleri [0,x,z] ile baslatmali. Kesme yoksa figurler son yerinden devam eder.
- oyuncular: {"b10":[[zaman,x,z],...]} yol noktalari. Kosu hizi saniyede 3-7 birim.
- poz (istege bagli): {"b4":[[zaman,"hamle"]]}; hamle, sut, sevinc, dur, dus, ucus (kaleci +x'e bakinca -x yonune ucar), ucussol. null = otomatik.
- bak (istege bagli): {"b4":[[zaman,"top"]]} yuzunu topa/oyuncuya cevir.
- top: [{"t":0,"kim":"b10"}] top o oyuncuda; {"t":"@pas","hedef":"b7" ya da [x,z],"sure":0.7,"yuk":0} pas/sut (yuk: havadan pasin yuksekligi 3-5); pas alan icin hemen ardindan {"t":"@pas+0.7","kim":"b7"}. Gol: hedef [-4.6,-2.3], "sure":0.55, "son_yuk":0.8.
- kamera: [{"t":0,"tip":"genis","kim":["b10","b7","k4"],"egim":45,"kale":true}] herkesi kadraja alir (en cok bunu kullan); {"tip":"omuz","kim":"b10","hedef":"k4","uzak":7.6,"yan":1} sirtindan; {"tip":"yan","kim":["b10","k4"],"uzak":11,"yuk":3.4,"aci":0.15} yandan yakin; {"tip":"kale"} gol ani.
- cizim: {"tur":"ok","a":"b10" ya da [x,z],"b":...,"renk":"yesil|beyaz|kirmizi|sari","kesik":true,"egri":-1.5,"t":..,"bit":..}; {"tur":"bolge","yer":[x,z],"r":[5,4],"renk":"yesil","yazi":"BOŞLUK"}; {"tur":"halka","kim":"b4"}; {"tur":"cizgi","a":"k9","b":"kale"}.
- tus: {"t":"@Üçgen-0.05","bit":"son","tuslar":["ÜÇGEN"],"basili":false,"sol":[dx,dy],"sag":[dx,dy],"ad":"ÜÇGEN","alt":"Ara pas"}. Tuslar: L1 L2 R1 R2 ÜÇGEN DAİRE ÇARPI KARE "SOL ANALOG" "SAĞ ANALOG" YÖN. Tus gecen HER bolumde bu panel olmali. alt en fazla 20 harf.
- damga: {"t":"@geçer","yazi":"GEÇİLDİN","renk":"kirmizi|yesil","y":455} kisa sonuc yazisi. Tus paneli ekrandayken y 455, degilken 1290 olabilir.
- soru: {"t":0.05,"yazi":"forumdaki soru","y":440} yalniz ilk bolumde. cip: [["@Bir",0,"aktif"]] ustteki adim seridi (cipler listesindeki sira; durum bos|aktif|dogru|yanlis).
- secim: {"t":"@Sen","yazi":"KISA SORU","sik":[["A","ÇALIM"],["B","ARA PAS"]]} yalniz son bolumde.
