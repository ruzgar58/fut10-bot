"""Haftalik seri: her gune ayri video turu. Konuyu internetten (forumlar, FUT.GG, EA duyurulari) arastirip not hazirlar."""
import json,os,re,sys,datetime
KOK=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[KOK,os.path.dirname(KOK)]
import fut10 as F
GUN=['seviye','forum','kart','totw','wl','etkinlik','sbc']      # pazartesi -> pazar
AD={'seviye':'SEVİYE DERSİ','oynanis':'OYNANIŞ DERSİ','forum':'FORUM SORUSU','kart':'KART DERSİ','totw':'HAFTANIN TAKIMI','wl':'WEEKEND LEAGUE','etkinlik':'YENİ ETKİNLİK','sbc':'KADRO KURMA GÖREVİ'}
KARTLI={'kart','totw','etkinlik','sbc'}
SEVIYE=['Division 10-8 (yeni başlayan): en temel hata ve çözümü','Division 7-5 (orta seviye): bir üst seviyeye çıkaran alışkanlık','Division 4-2 (ileri seviye): rakibi okuma ve tempo','Division 1 ve Elite: üst seviyede fark yaratan ince detay']
KARTK=['bir oyun tarzı özelliği (PlayStyle) hangi mevkide gerçekten işe yarar, oyunda nasıl kullanılır','aynı mevkide iki farklı kart tipi: hızlı kart mı, güçlü kart mı; hangisiyle nasıl oynanır','bir mevki için en önemli kart özellikleri (hız, çeviklik, fizik, pas) ve maçtaki karşılığı','fiyatına göre çok iyi oynayan, çok konuşulan bir kart ve onu maçta kullanma yolu']
HAVUZ=['Kontra atakta ne zaman sürmeli, ne zaman pas vermeli','Kanattan gelen ortaya karşı ikinci direği savunma','Ceza sahası önünde plase şut için doğru an','Ara pasını savunma arkasına zamanlama','Baskı altında kaleciden oyun kurma','Kornerde ön direk koşusunu kullanma','Bire birde kaleciye karşı soğukkanlı bitiriş','Orta sahada pas yolunu kapatma','Skor önündeyken topu koruma ve tempoyu düşürme','Duvar pasıyla sıkışık savunmayı açma','Rakip ceza sahasına çok adamla gelince geri dönüş','Beki öne çıkarmanın ne zaman tehlikeli olduğu','Son dakikada beraberlik golü ararken risk yönetimi','Top kaybından sonraki ilk üç saniye']
ORTAK="""Bugunun tarihi: {tarih}. Sen EA SPORTS FC 27 Ultimate Team uzerine Turkce OGRETICI YouTube Shorts kanalinin arastirmacisisin. Google aramasini kullan.
Bakilacak yerler: FUT.GG, EA resmi haber ve oyun notlari, EA forumlari, Reddit (r/EASportsFC, r/fut), taninmis oyun rehberleri. Birden cok kaynagi karsilastir.
BUGUNKU TUR: {tur}
{gorev}
Kanalin son videolari (ayni konuyu, ayni oyuncuyu SECME):
{gecmis}
KURALLAR: Yalniz aramada gercekten gecen bilgiyi yaz. Emin olmadigin reyting, tarih, sayi, tus yazma. Sizinti/leak kullanma. FUTBIN adini anma. Oyunu FC 27 olmayan bilgiyi alma.
Cozumler macta hemen denenebilir olsun: hangi durumda, PlayStation'da hangi tus, neden ise yarar.
{kartkural}
Uygun ve guvenilir bir sey yoksa "bulunamadi": true dondur. Yalniz su JSON'u yaz:
{{"konu":"kisa","ozet":"2-3 cumle","bulunamadi":false,"bilgiler":["dogrulanmis bilgi"],"cozumler":["adim: durum, tus, neden"],"kaynaklar":["site adi"],"oyuncular":[{{"ad":"kartta yazan ad","kart":"kart turu","reyting":"91","mevki":"STP","statlar":[["HIZ","80"]]}}]}}"""
GOREV={
'seviye':'Su seviyedeki oyuncularin en cok zorlandigi TEK oynanis sorununu ve cozumunu bul: {ek}',
'oynanis':'Su oynanis konusunda en ise yarayan 2-3 somut cozumu bul: {ek}',
'forum':'Son 10 gunde forumlarda en cok sorulan TEK somut oynanis sorusunu ve deneyimli oyuncularin onerdigi 2-3 cozumu bul.',
'kart':'Kart ozellikleri dersi. Aci: {ek}. Bunu en iyi gosteren 1-2 guncel kart sec ve ozelligin macta nasil kullanilacagini anlat.',
'totw':'Bu haftanin guncel Haftanin Takimi (TOTW) kadrosundan en dikkat ceken 2-3 karti bul: neden iyi, macta nasil kullanilir.',
'wl':'Weekend League (Champions) icin mac kazandiran TEK konu: hazirlik, dizilis, mac yonetimi, son dakika, art arda maglubiyet gibi. {ek}',
'etkinlik':'Son 5 gunde gelen en yeni etkinlik/promosyon/oyun notunu bul: ne geldi, oyuncunun isine yarayan ne var, 1-3 one cikan kart ve macta kullanimi.',
'sbc':'Su an acik, one cikan TEK kadro kurma gorevini (SBC) bul: ne istiyor, ne zaman bitiyor (kaynakta varsa), yapmaya deger mi, istenen kadro nasil akilli kurulur, odul karti macta nasil kullanilir. Yaklasik toplam maliyeti yalniz kaynakta varsa K/milyon olarak yukari yuvarla.'}
def bugun_tur(gun):
    h=gun.isocalendar()[1]; t=GUN[gun.weekday()]
    return 'oynanis' if t=='seviye' and h%2 else t
def arastir(tur,gun,gecmis):
    """(not, oyuncular, tur, konu) dondurur. Arama sonuc vermezse guvenli oynanis konusuna gecer."""
    h=gun.isocalendar()[1]; ek={'seviye':SEVIYE[(h//2)%4],'kart':KARTK[h%4],'oynanis':HAVUZ[h%len(HAVUZ)],'wl':['Odak: mac ici yonetim','Odak: savunma','Odak: hucum cesitliligi','Odak: zihinsel hazirlik ve tempo'][h%4]}.get(tur,'')
    kk='"oyuncular" listesinde 1-3 kart ver (ad, kart turu, reyting ve mevki dogru olsun).' if tur in KARTLI else '"oyuncular" bos liste olsun.'
    p=ORTAK.format(tarih=gun.strftime('%d.%m.%Y'),tur=AD[tur],gorev=GOREV[tur].format(ek=ek),gecmis='\n'.join(f'- {g}' for g in gecmis[-30:]) or '-',kartkural=kk); s={}
    try:
        r=F.gemini_istek(F.model_sec('text')[:3],{"contents":[{"role":"user","parts":[{"text":p}]}],"tools":[{"google_search":{}}],"generationConfig":{"temperature":.4}})
        y="".join(q.get("text","") for q in r["candidates"][0]["content"].get("parts",[])); m=re.search(r"\{.*\}",y,re.S); s=json.loads(m.group(0)) if m else {}
    except Exception as e: print('seri arastirma:',str(e)[:200])
    oy=[o for o in (s.get('oyuncular') or []) if o.get('ad') and re.search(r'\d\d',str(o.get('reyting','')))][:3]
    if not s or s.get('bulunamadi') or not s.get('konu') or not (s.get('cozumler') or s.get('bilgiler')) or (tur in KARTLI and not oy):
        k=[x for x in HAVUZ if not any(F._sade(x)[:18] in F._sade(g) for g in gecmis)] or HAVUZ; k=k[gun.toordinal()%len(k)]; print('seri: yedek konu',k)
        return f'KONU: {k}\nArastirma sonucu yok: yalniz herkesce bilinen genel oynanis bilgisini kullan, yenilik/yama/rakam iddia etme.',[],'oynanis',k
    n=f"KONU: {s['konu']}\n{s.get('ozet','')}\nDOGRULANMIS BILGILER:\n"+'\n'.join(f'- {x}' for x in (s.get('bilgiler') or [])[:6])+'\nCOZUMLER:\n'+'\n'.join(f'- {x}' for x in (s.get('cozumler') or [])[:4])+'\nKaynaklar: '+', '.join(map(str,(s.get('kaynaklar') or [])[:4]))
    return F.fiyat_sade(n),oy,tur,s['konu']
def kart_resimleri(oy):
    """once FUT.GG'deki kart gorseli; yoksa botun kendi cizdigi kart"""
    d={}
    for o in oy:
        y=F.futgg_kart(o['ad'],o.get('reyting',''),o.get('kart',''))
        if not y:
            try:
                k=F.kart_ciz({'tur':'oyuncu','ad':o['ad'],'reyting':str(o.get('reyting','')),'mevki':o.get('mevki',''),'kart':o.get('kart',''),'statlar':o.get('statlar') or []},F.kart_temasi(o.get('kart')))
                y=os.path.join(F.CIKTI,'kart_'+re.sub(r'\W+','_',F._sade(o['ad']))+'.png'); k.save(y); print('kart cizildi:',o['ad'])
            except Exception as e: print('kart yok:',o['ad'],e); continue
        d[o['ad']]=y
    return d
