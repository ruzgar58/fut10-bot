"""Haftalik seri: her gune ayri video turu. Konuyu internetten (forumlar, FUT.GG, EA duyurulari) arastirip not hazirlar."""
import json,os,re,sys,datetime
KOK=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[KOK,os.path.dirname(KOK)]
import fut10 as F,kesif,kalite
from stadyum import performans
# Pazartesiden pazara birer yayın. Dış kaynak yoksa planlı seri içinde yedek seçilir.
TAKVIM=('forum','arama','kart','soru','taktik','komik','oyunici')
MEYDAN=['seviye-gol']   # elle yazilmis hazir meydan okuma sahneleri
KOMIK=['kaleci-duvar','tekrar-izleten','pas-vermeyen']   # elle yazilmis hazir komik sahneler; bitince senaryoyu bot yazar
# elle yazilmis 'tek hareket' sahneleri (tek hareket, ustte tuslar, ~10 sn): en cok izlenen bicim
TEK=['tek-top-cekme','tek-asirtma','tek-makas','tek-sert-sut','tek-sahte-sut','tek-panenka','tek-yerden-plase','tek-karsi-karsiya','tek-plase','tek-frikik-fuze','tek-yerden-sert','tek-frikik-falso']   # ayni aile art arda gelmez
TAKTIK=['taktik-433-defansif','taktik-4312','taktik-433-rolanti','taktik-4213','taktik-41212','taktik-442','taktik-433-atak','taktik-4231']   # taktik.py yazar
SORU=['soru-iki-sifir']
OYUNICI=['ic-kivrimli-kosu','ic-kamera-ayari','ic-pas-ver-kos','ic-savunma-sende']   # oyunici.py yazar
HAZIR={'komik':KOMIK,'tek':TEK,'meydan':MEYDAN,'taktik':TAKTIK,'soru':SORU,'oyunici':OYUNICI}
REKLAM_GUN=(6,)   # futjeton.net reklam klibi haftada bir (pazar)
AD={'oyunici':'OYUNUN İÇİNDEN','taktik':'TAKTİK','soru':'OYUNCU SORUSU','tek':'TEK HAREKET','meydan':'MEYDAN OKUMA','komik':'TANIDIK GELDİ Mİ?','uclu':'KÖTÜ / İYİ / EN İYİ','seviye':'SEVİYE DERSİ','oynanis':'OYNANIŞ DERSİ','calim':'ÇALIM DERSİ','dizilis':'DİZİLİŞ DERSİ','duran':'DURAN TOP DERSİ','dogruyanlis':'DOĞRU MU YANLIŞ MI','forum':'FORUM SORUSU','kart':'KART DERSİ','turk':'BİZİM OYUNCULAR','totw':'HAFTANIN TAKIMI','wl':'WEEKEND LEAGUE','etkinlik':'YENİ ETKİNLİK','sbc':'KADRO KURMA GÖREVİ'}
AD.update(forum='FORUM SORUSU',arama='ARAMA REHBERİ',soru='SORU CEVAP')
with open(os.path.join(KOK,'konular.json'), encoding='utf-8') as _dosya:
    KONU=json.load(_dosya)
KARTLI={'kart','turk','totw','etkinlik','sbc'}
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
'oyunici':'FC 27 oyununun kendi mekanigi, guncellemesi ya da ayari: {ek}. || sonrasi EA oyun notlarindan dogrulanmis bilgidir, AYNEN gecerli say, celisen bir sey yazma. Arama ile yalniz daha yeni bir guncellemenin bunu degistirip degistirmedigine bak. Ilk bolumde oyuncunun yasadigi sorun, sonra oyunun nasil calistigi, sonra macta ne yapilacagi.',
'uclu':'Ayni pozisyonda uc farkli tercihi karsilastir: {ek}. Kotu tercih, idare eder tercih, en iyi tercih; her birinin tusu ve nedeni.',
'seviye':'Su seviyedeki oyuncularin en cok zorlandigi TEK oynanis sorununu ve cozumunu bul: {ek}',
'oynanis':'Su oynanis konusunda en ise yarayan 2-3 somut cozumu bul: {ek}',
'soru':'Gercek oyuncularin (EA forumlari, Reddit r/EASportsFC ve r/fut, X, Turk FC topluluklari) son haftalarda sordugu TEK somut soruyu ve Elite/ust siralardaki deneyimli oyuncularin verdigi 2-3 cevabi bul. Hazir aday (|| oncesi soru, sonrasi deneyimli oyuncu cevabi): {ek}. Daha guncel ve cok sorulan baska soru bulamazsan ADAYI kullan. "konu" alanina soruyu oyuncunun agzindan, tek cumle, kisi adi olmadan yaz. Ilk bolumde bu soru aynen soru kutusunda gorunsun ve sorun sahnede yasansin; sonraki bolumler cevap.',
'forum':'Son 10 gunde forumlarda en cok sorulan TEK somut oynanis sorusunu ve deneyimli oyuncularin onerdigi 2-3 cozumu bul.',
'calim':'Su calim / yetenek hareketi konusunu arastir: {ek}. Tus kombinasyonunu en az iki kaynaktan dogrula; kombinasyondan emin degilsen yalniz sol analogla yapilan yontemi anlat.',
'dizilis':'Su dizilis / taktik konusunu arastir: {ek}. Kime uygun, zayif yani ne, macta ilk ne yapilir.',
'duran':'Su duran top konusunu arastir: {ek}. Adim adim, tuslariyla.',
'dogruyanlis':'Oyuncular arasinda yaygin su inanisi arastir: {ek}. Dogru mu, yanlis mi, hangi durumda; macta ne yapmali.',
'turk':'Turk oyuncular / Super Lig kartlari: {ek}. Guncel ve dogru kart(lar)i bul; neden iyi, macta hangi hareketle kullanilir.',
'kart':'Kart ozellikleri dersi. Aci: {ek}. Bunu en iyi gosteren 1-2 guncel kart sec ve ozelligin macta nasil kullanilacagini anlat.',
'totw':'Bu haftanin guncel Haftanin Takimi (TOTW) kadrosundan en dikkat ceken 2-3 karti bul: neden iyi, macta nasil kullanilir.',
'wl':'Weekend League (Champions) icin mac kazandiran TEK konu: hazirlik, dizilis, mac yonetimi, son dakika, art arda maglubiyet gibi. {ek}',
'etkinlik':'Son 5 gunde gelen en yeni etkinlik/promosyon/oyun notunu bul: ne geldi, oyuncunun isine yarayan ne var, 1-3 one cikan kart ve macta kullanimi.',
'sbc':'Su an acik, one cikan TEK kadro kurma gorevini (SBC) bul: ne istiyor, ne zaman bitiyor (kaynakta varsa), yapmaya deger mi, istenen kadro nasil akilli kurulur, odul karti macta nasil kullanilir. Yaklasik toplam maliyeti yalniz kaynakta varsa K/milyon olarak yukari yuvarla.'}
ILK, DEVAM = 'karar-erken-pas', 'karar-ikiye-bir'


def ikili(gun, model, kullanilan, ek=()):
    """Yarın devam bölümüne yer yoksa bugün iki parçalı hikâyeyi başlatma."""
    if ILK in kullanilan or DEVAM in kullanilan:
        return False
    if not model.etkin:
        return True
    yakin = [(g, t) for g,t in (*model.gecmis, *ek)
             if t in (*TAKVIM, 'tek') and 0 <= (gun - g).days <= 5]
    oyun = [(gun - g).days for g,t in yakin if t == 'oyunici']
    turler = {t for _,t in yakin} | {'komik'}
    sayi = len(set(yakin) | {(gun, 'komik')})
    return not oyun or (len(oyun) == 1 and oyun[0] >= 2 and len(turler) >= 5
                        and sayi - len(turler) < 2)


def bugun_tur(gun, yayin=None, *, model=None, ek=(), kullanilan=()):
    model = model or performans.hesapla(gun, yayin)
    if model.etkin and kullanilan and kullanilan[-1] == ILK and DEVAM not in kullanilan:
        once = gun - datetime.timedelta(days=1)
        if (once, 'komik') in (*model.gecmis, *ek):
            return 'oyunici'
    return performans.sec(gun, TAKVIM, model, ek, tek=any(k not in kullanilan for k in TEK))


def hafta(gun, sd, model=None):
    """Aynı ölçümle yedi gün. Yeni izlenme veya yayın kaydı uydurmaz."""
    model = model or performans.hesapla(gun, sd.get('yayinlar'))
    ek = []
    kullanilan = list(sd.get('konular') or [])
    for i in range(7):
        g = gun + datetime.timedelta(days=i)
        tur = bugun_tur(g, model=model, ek=ek, kullanilan=kullanilan)
        ek.append((g, tur))
        if tur == 'tek':
            kullanilan.append(next(k for k in TEK if k not in kullanilan))
        elif tur == 'komik' and ikili(g, model, kullanilan, ek):
            kullanilan.append(ILK)
        elif tur == 'oyunici' and ILK in kullanilan and DEVAM not in kullanilan:
            kullanilan.append(DEVAM)
    return ek


def sec(tur,gun,kullanilan):
    """havuzdan daha once islenmemis konu (liste en cok izlenene gore sirali); hepsi bittiyse en eskisinden baslar"""
    h=KONU.get(tur) or []; k=[x for x in h if x not in kullanilan]
    if not h: return ''
    return k[0] if k else min(h,key=lambda x:max(i for i,y in enumerate(kullanilan) if y==x))
def arastir(tur,gun,gecmis,kullanilan=(),yukselen=None,yorum=None):
    """(not, oyuncular, tur, konu) dondurur. Arama sonuc vermezse havuzdan guvenli oynanis konusuna gecer."""
    kullanilan=list(kullanilan)
    if tur=='taktik':
        k=next((x for x in TAKTIK if x not in kullanilan),None)
        if k: return '',[],'taktik',k
        tur='dizilis'   # hazir dizilisler bitti
    if tur=='soru':
        k=next((x for x in SORU if x not in kullanilan),None)
        if k: return '',[],'soru',k
    if tur=='oyunici':
        k=next((x for x in OYUNICI if x not in kullanilan),None)
        if k: return '',[],'oyunici',k
    if tur=='tek':
        k=next((x for x in TEK if x not in kullanilan),None)
        if k: return '',[],'tek',k
        tur='duran' if gun.weekday()<3 else 'calim'   # hazir sahneler bitti
    if tur == 'sbc':
        tur = 'oynanis'  # verified SBC rewards are not supplied to the video bot
    ek=sec(tur,gun,kullanilan)
    if kalite.kkg(ek):
        tur='oynanis'; ek='Baskı altında ilk dokunuşu boş alana yönlendir'
    if tur=='komik': return f'KONU: {ek}\nBu bir KOMIK canlandirma: FC 27 oynayan herkesin yasadigi tanidik ani sahnede canlandir. Bilgi, tavsiye, tus YOK.',[],'komik',ek
    if tur=='meydan': return f'KONU: {ek}\nBu bir MEYDAN OKUMA: ders degil, seyirlik. Gittikce zorlasan denemeler sahada oynanir. Tus, tavsiye, gercek oyuncu ya da kulup adi, rakamsal iddia YOK.',[],'meydan',ek
    kk='"oyuncular" listesinde 1-3 kart ver (ad, kart turu, reyting ve mevki dogru olsun).' if tur in KARTLI else '"oyuncular": konu bir kart ozelligini ya da oyuncu tipini anlatiyorsa bunu en iyi gosteren TEK guncel gercek karti ver (ad, kart turu, reyting, mevki FUT.GG ile ayni olsun); degilse bos liste.' if tur=='oyunici' else '"oyuncular" bos liste olsun.'
    if tur=='soru' and yorum: ek+='\nTURK KANALLARININ YORUMLARINDA BU ARALAR SORULANLAR (oynanisla ilgili, cevabi net olan birini secebilirsin; kisi adi yazma):\n'+'\n'.join('- '+q for q in yorum[:15])
    p=ORTAK.format(tarih=gun.strftime('%d.%m.%Y'),tur=AD[tur],gorev=GOREV[tur].format(ek=ek)+(kesif.ek_not(yukselen) if yukselen and tur in ('oyunici','oynanis','forum','soru','calim','duran','uclu','dizilis') else ''),gecmis='\n'.join(f'- {g}' for g in gecmis[-30:]) or '-',kartkural=kk); s={}
    try:
        r=F.gemini_istek(F.model_sec('text')[:3],{"contents":[{"role":"user","parts":[{"text":p}]}],"tools":[{"google_search":{}}],"generationConfig":{"temperature":.4}})
        y="".join(q.get("text","") for q in r["candidates"][0]["content"].get("parts",[])); m=re.search(r"\{.*\}",y,re.S); s=json.loads(m.group(0)) if m else {}
    except Exception as e: print('seri arastirma:',str(e)[:200])
    oy=[o for o in (s.get('oyuncular') or []) if o.get('ad') and re.search(r'\d\d',str(o.get('reyting','')))][:3]
    if not s or s.get('bulunamadi') or not s.get('konu') or not (s.get('cozumler') or s.get('bilgiler')) or (tur in KARTLI and not oy):
        t2=tur if tur in KONU and tur not in KARTLI and tur!='calim' else 'oynanis'; k=sec(t2,gun,kullanilan) or sec('oynanis',gun,kullanilan); print('seri: yedek konu',k)
        return f'KONU: {k}\nArastirma sonucu yok: yalniz herkesce bilinen genel oynanis bilgisini kullan, yenilik/yama/rakam iddia etme.',[],t2,k
    n=f"KONU: {s['konu']}\n{s.get('ozet','')}\nDOGRULANMIS BILGILER:\n"+'\n'.join(f'- {x}' for x in (s.get('bilgiler') or [])[:6])+'\nCOZUMLER:\n'+'\n'.join(f'- {x}' for x in (s.get('cozumler') or [])[:4])+'\nKaynaklar: '+', '.join(map(str,(s.get('kaynaklar') or [])[:4]))
    if kalite.kkg(n):
        return 'KONU: Baskıda ilk dokunuş ve boş alana pas. Yalnız maç içi hareketi göster; kart ve ödül iddiası yok.', [], 'oynanis', 'ilk-dokunus-baski'
    return F.fiyat_sade(n),oy,tur,ek.split('\n')[0] or s['konu']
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
        d[o['ad']]=y; g=F.FUTGG_VERI.get(o['ad'])
        if g: o.update(mevki=g['mevki'] or o.get('mevki',''),statlar=g['statlar'],gercek=g['yazi']); print('gercek deger:',g['yazi'])
    return d
