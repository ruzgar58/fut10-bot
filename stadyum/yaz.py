"""Konudan senaryo yazar ve denetler. Hata varsa modele geri gonderir."""
import json,os,re,sys
from pathlib import Path
KOK=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[KOK,os.path.dirname(KOK)]
import fut10 as F
import kontrol, kalite
TALIMAT="""Sen Fut10 adli Turkce FC 27 YouTube Shorts kanalinin yonetmenisin. gercek insan oyuncularla mac yayini gibi gorunen 3B sahada gecen OGRETICI bir bolum yazacaksin.
Izleyici 25-30 yas arasi, oyunu bilen yetiskin. Ton: Turk FC YouTuberlarinin konusmasi gibi: izleyiciye "siz" diye, TAM ve AKICI cumlelerle, hizli ve bilgi vererek anlat. Sirasi: hareketin/konunun adi ya da ne ise yaradigi, nasil yapildigi, nerede kullanilacagi. SLOGAN, kopuk iki uc kelimelik cumle, yapmacik unlem ("Oh be", "Vay be", "hazir misin", "iste bu"), alay ve ukalalik YASAK; unlem isareti kullanma. Ornek: "Yapmaniz gereken sadece sag analogu gitmek istediginiz yana basili tutmak.", "Vurmasi biraz uzun suruyor, o yuzden onunuz bosken kullanmaniz lazim."; bilgi ve tus YINE dogru ve acik soylensin. Cocukca espri, "kanka", hakaret, kufur yok. Kusursuz Turkce.
KURALLAR
1. Goruntu soylenen sozle BIREBIR ayni olsun: "sag kanada pas" diyorsan top o an sag kanattaki oyuncuya gitsin. Hareketleri @kelime ile bagla.
2. Yapi: {yapi} 3-4 bolum, TOPLAM 28-44 KELIME (video 12-18 saniye surecek; her bolum tek akici cumle). TEK teknik ya da tek fikir; giris, aciklama, ozet cumlesi yok. Ikinci bolumde cozum baslamis olsun.
3. Her cozum adiminda PlayStation tusu soyle ve tus paneliyle goster. YALNIZ su tuslar: sol analog yon; R2 kosu; Çarpı kisa pas; Üçgen ara pas; L1+Üçgen havadan ara pas; Kare orta; Daire sut; R1+Daire plase sut; L1+Daire asirtma sut; R1 kontrollu sprint; Daire sonra Daire (guc sonrasi) yerden sut; L2 topu koruma, savunmada onunde kalma; Daire savunmada mudahale; Kare kayarak mudahale; L1 oyuncu degistirme; sag analog oyuncu secme / yetenek hareketi; R1 basili takim arkadasi baskisi; Üçgen basili kaleci cikarma; FC 27: L1 dokun arkadasini kosuya gonder; L1+R1 kivrimli kosu; L1+R1+Çarpı pas ver ve kos; L2+R2 savunmada hizli kayma; kornerde nisandan sonra R1 basili kalabaliktan siyrilma; L1+R1+Daire sert sut. KONU NOTUNDA dogrulanmis yazan tuslar da kullanilabilir. Emin olmadigin tusu yazma.
4. KKG/SBC ÖDÜLÜ: Bu botun doğrulanmış canlı görev-ödül akışı yok. KKG'den alınan stoper/forvet/oyuncu gibi cümleler, isimsiz kart iddiaları ve KKG tavsiyeleri YASAK. Sadece maç içi doğrulanabilir genel taktiği anlat.
   OYUNCU KARARLARI: Pas alan oyuncunun ilk dokunuşu anında boş yöne hareket etsin, en geç 0.8 saniyede pas/şut/koşu yapsın. Top yaklaşırken omuz kontrolü ve vücut açısı; yakın rakip pas kanalını kapatsın, uzak rakip alanı korusun. Müdahale ancak ayak topa ulaşabiliyorsa; rastgele hamle, boşluğa tekme, topa sırt dönüp donma yok. Topla koşu yönü aynı. Pasın hedefi, varış zamanı ve alıcının hareketi birbirine bağlı olsun. Ekranda gereksiz büyük paneller yok; tuş ve saha aynı anda okunabilsin.
   KAMERA: Normal maçta ana açı "yayin_genis" olsun. Koşu, pas, müdahale ve şut sırasında topu, savunmayı ve kaleyi birlikte göster. Örnekte eski açı varsa yeni açıya öncelik ver. Yakın planı sonuçtan sonra kısa bir tepki için kullan. Normal akışta tekrar ekleme.
   İKİLİ MÜCADELE: Topu alan oyuncuyu dengede tut. Baskı altındayken kısa dokun, boş alana çıkarken topu ileri it. Bekleyen savunmacı önce açıyı daraltsın. Omuz temasında iki koşu paralel olsun ve oyuncuların merkezleri üst üste binmesin. Top kazanma anlatıyorsan yalnızca açık topa erişen ayakta müdahalede kazan alanını kullan. Başarısız hamlede top hücumcuda kalsın.
   MEKANIK V3: Vurus olayinda stil alanini kullan: pas, normal, plase, asirtma, sert, yerden. Plase dendiginde stil:plase, falso:-2.0 veya +2.0 ve yandan hedef; asirtma dendiginde stil:asirtma ve yuk:2.5-4.5, kaleci ileride olmalı. Hedef ve sureyi gercekci sec; top havadayken alici hemen sahip olmasin. Kontrollu sprint: top sahipligi olayinda surus:kontrollu, 2.5-4.5 birim/sn; depar: surus:depar, 5-8 birim/sn, ilk 1 saniyede ivmelenme. Saha hareketi gercekten anlatilan hareket olsun. Vurus ayagi sol veya sag olabilir. Profil (profiller) yalniz patlayici, uzun_forvet, teknik, guclu_stoper, dengeli; gercek kisiye benzetme iddiasi yapma.
   Uydurma rakam, istatistik, yama bilgisi yazma. Yalniz verilen notta olan bilgiyi soyle. FUTBIN ve FUT.GG dahil kaynak adlarini baslik, aciklama, etiketler, ses ve ekrandaki hicbir alana yazma. EA kurali, ban, risk yazma.
5. Eski bolumlere benzemesin: {gecmis}
6. ILK CUMLE KANCA: izleyicinin yasadigi somut ani ya da sonucu en fazla 12 kelimelik tam cumleyle soyle; ilk goruntude top hareket halinde olsun (sut, calim ya da gol ani), oyuncular durmasin; "merhaba", "bu videoda", "bugun" ile baslama. Her bolum yeni bir bilgi versin, tekrar etme.
   BASLIK (tek teknigi acikca soyle, or. "FC 27 Kornerden Direkt Gol Nasıl Atılır"): 28-50 harf, "FC 27" gecsin, somut fayda ya da soru icersin, aranan kelimeyle baslasin (or. "FC 27 Ara Pası: ..."). Tarih, tamami buyuk harf, yalan vaat yok.
   ACIKLAMA: 2-3 dolu cumle, aranacak kelimeler dogal gecsin. ETIKETLER: 8-12 adet, Turkce arama kaliplari.
   DUYGU: her bolume "duygu" yaz, spiker oyle soyler. Yalniz: heyecan, net, gulerek, kahkaha, saskin, kuru, gergin, isyan, merak. Tus anlatilan bolum "net"; ayni duygu ust uste gelmesin; "kahkaha" en fazla bir kez ve yalniz son iki bolumden birinde.
7. Seslendirmede "FC 27" yerine "FC yirmi yedi" yaz; sayilari yaziyla yaz.
SENARYO DILI
{rehber}
YERLESIM: Damga, tus, soru, secim VE kart her zaman liste. Ayni ogeyi iki kez ekleme.
Soru yalniz ilk bolumde y=440, bit="son-0.3". O bolumde damga gerekirse y=840.
Damga hep BUYUK, varsayilan y=720, bit="son". Golde t = sut zamani + topun ucus suresi.
Iki damga gerekiyorsa ilkini ikinciden once bitir. Bir anda tek tus paneli olsun.
Son bolumde secim varsa tus paneli olmasin. Son iki saniyeyi abone etiketi icin ustte bos birak.
Kart gorunurken soru, damga veya kombo koyma. Ozellikle "GOL" ve "GOL YEDİN" yazimini koru.

ORNEK BOLUM (bicimi ornek al, konuyu ve kareografiyi KOPYALAMA):
{ornek}
{kartlar}KONU VE NOT
{konu}
Sadece JSON dondur: ayni alanlarla {{"id","baslik"(en fazla 60 harf),"aciklama","etiketler","ust":[en fazla 9 harf, en fazla 16 harf],"pano"(en fazla 14 harf, BUYUK),"skor","adlar","cipler","vurgu","bolumler"}}."""
TUS={'L1','L2','R1','R2','ÜÇGEN','DAİRE','ÇARPI','KARE','SOL ANALOG','SAĞ ANALOG','YÖN'}
_TUS_ADI = {F._sade(t):t for t in TUS}


def _duzenle(v):
    """Sadece üretilen senaryo için biçim onarımı. Tuş ve hareket uydurulmaz."""
    for b in v.get("bolumler", []):
        for alan in ("damga", "soru", "secim", "kombo", "kart", "tus"):
            if alan not in b:
                continue
            katmanlar = b[alan]
            if isinstance(katmanlar, dict):
                katmanlar = [katmanlar]
            temiz = []
            for q in katmanlar:
                if alan in ("tus", "kombo") and isinstance(q.get("tuslar"), list):
                    q["tuslar"] = [_TUS_ADI.get(F._sade(t), t) if re.fullmatch(r"[\w ]+", t) else t
                                   for t in q["tuslar"]]
                if alan == "damga":
                    q["yazi"] = F.tr_upper(q["yazi"].strip())
                    if "renk" in q:
                        q["renk"] = F._sade(q["renk"])
                if q not in temiz:
                    temiz.append(q)
            b[alan] = temiz


def _damga_duzelt(v, hatalar):
    """Yalnız yerleşim hatasında tekrar dene. Vuruş, gol ve skor zamanını değiştirme."""
    if not hatalar or not all("damga" in h and ("ust uste" in h or "tasiyor" in h) for h in hatalar):
        return False
    degisti = False
    for b in v.get("bolumler", []):
        y = 840 if b.get("soru") else 720
        for q in b.get("damga", []):
            if q.get("y") != y:
                q["y"] = y
                degisti = True
    return degisti


def _yayin_ayarla(v):
    """Yalnız yeni maç senaryolarının ana planını değiştir."""
    bolumler = v.get('bolumler', [])
    if (v.get('reklam') or v.get('yayin') or v.get('bitiris_kamera') or v.get('_kartlar')
            or any(b.get('tekrar') or b.get('tahta') or b.get('kart') for b in bolumler)
            or not any(b.get('oyuncular') for b in bolumler)
            or not any(b.get('top') for b in bolumler)):
        return
    v['karakter_v4'] = True
    v['mekanik_v5'] = True
    v['tribun_v6'] = True
    v['tribun_yakin_v6'] = False
    v['pano'] = 'Futjeton'
    # Renderer-owned bindings only. Do not accept an identity supplied by a text model.
    v.pop('kadro_portre',None)
    if os.environ.get('FUT10_YUZ_ATLASI') and v.get('rakip_savunur'):
        import karakter
        ids={k for b in bolumler for k in b.get('oyuncular',{})}
        secilen=[k for k,o in karakter.KADRO.items() if k in ids
                 and v.get('adlar',{}).get(k,o.ad)==o.ad
                 and v.get('profiller',{}).get(k,o.stil)==o.stil]
        if secilen:
            v['kadro_portre']=secilen
            karakter.sec(v)
    for i, b in enumerate(bolumler):
        planlar = b.get('kamera', [])
        if (i == 0 or b.get('kes')) and not any(c.get('t', 0) == 0 for c in planlar):
            b.setdefault('kamera', []).insert(0, {'t':0, 'tip':'yayin_genis'})
        for c in planlar:
            if c.get('tip') in ('oyun', 'genis'):
                c['tip'] = 'yayin_genis'


def denetle(v,yol,kartlar=None,komik=False,tussuz=False):
    h=[]; B=v.get('bolumler') or []
    if not 3<=len(B)<=6: h.append(f'bolum sayisi {len(B)}, 4-5 olmali')
    kel=sum(len(str(b.get('metin','')).split()) for b in B)
    if not (15<=kel<=45 if komik else 24<=kel<=50): h.append(f"toplam {kel} kelime, {'20-38' if komik else '28-44'} olmali")
    if B and len(str(B[0].get('metin','')).split())>14: h.append('ilk cumle en fazla 12 kelime olmali')
    if kontrol.kaynak_adi(v): h.append('yasak ifade: FUTBIN ve FUT.GG hicbir alanda gecmesin')
    if not komik and not tussuz and not any(b.get('tus') for b in B): h.append('hic tus paneli yok')
    ad={'L2':r'\bL2','R2':r'\bR2','R1':r'\bR1','L1':r'\bL1','ÜÇGEN':r'üçgen','DAİRE':r'daire','ÇARPI':r'çarpı','KARE':r'\bkare','SAĞ ANALOG':r'sağ analog'}
    for i,b in enumerate(B):
        for q in b.get('tus',[]):
            for x in q.get('tuslar',[]):
                if x not in TUS: h.append(f'bolum {i}: bilinmeyen tus {x}')
            if len(q.get('alt',''))>24 or not q.get('ad') or not q.get('alt'): h.append(f'bolum {i}: tus ad/alt eksik ya da uzun')
        soy=[k for k,r in ad.items() if re.search(r,b.get('yazi',''),re.I)]; gos={x for q in b.get('tus',[]) for x in q.get('tuslar',[])}
        for k in soy:
            if k not in gos: h.append(f'bolum {i}: "{k}" soyleniyor ama tus panelinde yok')
        if abs(len(str(b.get('yazi','')).split())-len(str(b.get('metin','')).split()))>3: h.append(f'bolum {i}: yazi ile metin ayni degil')
        if b.get('secim') and not isinstance(b['secim'],list): b['secim']=[b['secim']]
    K=[(i,q) for i,b in enumerate(B) for q in b.get('kart',[]) or []]
    for i,q in K:
        if q.get('ad') not in (kartlar or {}): h.append(f"bolum {i}: kart adi '{q.get('ad')}' listede yok; izinli: {list(kartlar or {})}")
        if q.get('yer','orta') not in('sol','sag','orta'): h.append(f'bolum {i}: kart yeri sol/sag/orta olmali')
        elif B[i].get('soru') and not kartlar: h.append(f'bolum {i}: kart ile soru ayni bolumde olmaz')
        if B[i].get('soru'): h.append(f'bolum {i}: soru kutusu olan bolume kart koyma')
        if q.get('ad') in (kartlar or {}) and not any(p in F._sade(B[i].get('yazi','')).split() for p in F._sade(q['ad']).split() if len(p)>2): h.append(f"bolum {i}: ekranda {q['ad']} karti var ama cumlede adi soylenmiyor")
    for a in (kartlar or {}):
        if not any(q.get('ad')==a for _,q in K): h.append(f"{a} kartini en az bir bolumde goster (kart alani)")
    if kartlar: v['_kartlar']=kartlar
    h += kalite.icerik(v)
    if h: return h
    v['hareket_v2'] = True
    v['mekanik_v3'] = True
    _yayin_ayarla(v)
    Path(yol).write_text(json.dumps(v,ensure_ascii=False,indent=1), encoding="utf-8")
    try:
        from oynat import Film,np; f=Film(yol,sesdizin='/yok'); n=0
        for t in np.arange(.1,f.TOP-.1,.4):
            i=max(k for k in range(len(f.B)) if t>=f.SS[k] or k==0); vis=[q for q in f.iz['sahne'] if q[0]<=t+1e-6][-1][1]; P={}
            for k in vis:
                p=f.yer(k,t); s_=np.linalg.norm(f.hiz(k,t))
                if p is None: continue
                if abs(p[0])>31 or not -1<p[1]<48: h.append(f'bolum {i}: {k} saha disinda {p.round(1).tolist()}')
                if s_>11: h.append(f'bolum {i}: {k} cok hizli ({s_:.0f} birim/sn)')
                P[k]=p
            ks=list(P)
            for a in range(len(ks)):
                for c in range(a):
                    if np.linalg.norm(P[ks[a]]-P[ks[c]])<.85: h.append(f'bolum {i}: {ks[a]} ile {ks[c]} ic ice')
            f.kamera(t); f.topyer(t)
            if n%6==0: f._uz=True; f.oyuncular(t)
            n+=1
        for i,b in enumerate(f.B):
            for c in b.get('kamera',[]):
                if c.get('tip') not in('genis','omuz','yan','kale','serbest','yuz','oyun','yayin_genis'): h.append(f'bolum {i}: kamera tipi {c.get("tip")}')
    except Exception as e: h.append(f'{type(e).__name__}: {e}')
    if not h:
        h+=kontrol.senaryo(yol,f)
    return list(dict.fromkeys(h))[:14]
YAPI={'oyun':'1) sorun, sahnede yasanirken (soru kutusu "ust": "{ad}"), 2-3) dogru teknik, tusuyla, 4) ayni teknik gol ya da top kazandirirken, istersen 5) 4-5 kelimelik soru.',
'uclu':'1) pozisyonu tanit (soru kutusu "ust": "{ad}"), 2) KOTU tercih sahnede oynanir ve basarisiz olur (damga "KÖTÜ" kirmizi), 3) AYNI pozisyon bastan, idare eder tercih (damga "İDARE EDER"), 4) AYNI pozisyon bastan, en iyi tercih ve gol (damga "EN İYİSİ" yesil), her birinde tusu goster, son bolumde 3-4 kelimelik soru. 2-3-4. bolumlerde kes:true ve ayni baslangic yerleri.',
'komik':'KOMIK CANLANDIRMA, 4-5 bolum, TOPLAM 20-38 KELIME, tus ve ogretme YOK. 1) tanidik an (soru kutusu "ust": "{ad}"), 2-4) beklenti yukselir, sonra ters koseye yatiran sonuc; kisa, kuru, yetiskin mizahi; cocukca espri, hakaret, kufur yok, 5) kisa secmeli soru. Pozlar: "yikil" (eller basta), "diz" (diz coker), "sevinc", "yerde" (yatan kaleci), "hamle". Hayal kirikligi aninda yuz kamerasi kullan.',
'meydan':'MEYDAN OKUMA, 5-6 bolum, TOPLAM 25-45 KELIME, tus ve ogretme YOK. Her bolum yeni ve bir oncekinden zor bir deneme: kes:true, damga "SEVİYE n" sonra "GOL" (ya da "KAÇTI"), her bolumde kamera ve sut yeri FARKLI. "skor" icine "say":true koy. Son bolum: tekrar ve izleyiciye tam cumleyle soru.',
'kart':'1) merak uyandiran giris (soru kutusu "ust": "{ad}", kart YOK), 2) karti adini soyleyerek goster, tek cumlede neden iyi, 3) sahada o ozelligin tusuyla kullanimi (varsa ikinci kart ayni sekilde), 4) kime uygun degil ya da kisa soru.'}
def yaz(konu,gecmis,yol,kartlar=None,oyuncular=None,etiket='FORUM SORUSU',tur=''):
    ad = 'bos-kale.json' if tur=='komik' else 'seviye-gol.json' if tur=='meydan' else 'stoper-izliyor.json'
    ornek=json.dumps(json.loads((Path(KOK)/'bolumler'/ad).read_text(encoding='utf-8')), ensure_ascii=False)
    kt='' if not kartlar else 'KARTLAR (ekranda gercek kart gorseli cikar; yalniz bunlar): '+'; '.join(f"{o['ad']} | {o.get('kart','')} | {o.get('reyting','')} | {o.get('mevki','')}" for o in oyuncular if o['ad'] in kartlar)+'\nBolume su alani ekle: "kart":[{"t":"@Oyuncuadi","bit":"son","ad":"listedeki ad aynen","yer":"orta"}] (iki kart yan yanaysa sol/sag). Kart ekrandayken cizim koyma; cumlede oyuncunun adini soyle.\n'
    p=TALIMAT.format(yapi=YAPI['kart' if kartlar else tur if tur in YAPI else 'oyun'].replace('{ad}',etiket),kartlar=kt,gecmis='; '.join(gecmis[-25:]) or '-',rehber=(Path(KOK)/'REHBER.md').read_text(encoding='utf-8'),ornek=ornek,konu=konu); ic=[{"role":"user","parts":[{"text":p}]}]; h=[]
    for d in range(4):
        r=F.gemini_istek(F.model_sec('metin'),{"contents":ic,"generationConfig":{"responseMimeType":"application/json","temperature":.7 if d==0 else .3}})
        y="".join(x.get("text","") for x in r["candidates"][0]["content"]["parts"])
        try:
            v=json.loads(re.search(r"\{.*\}",y,re.S).group(0)); v['id']=re.sub(r'[^a-z0-9-]','',F._sade(str(v.get('id') or 'bolum')).replace(' ','-'))[:40] or 'bolum'
            _duzenle(v)
            args = (v, yol, kartlar, tur in ('komik','meydan'), tur=='oyunici')
            h = denetle(*args)
            if _damga_duzelt(v, h):
                h = denetle(*args)
        except Exception as e: v=None; h=[f'JSON okunamadi: {e}']
        print('senaryo denemesi',d+1,'hata:',h,flush=True)
        if not h: return v
        ic+= [{"role":"model","parts":[{"text":y}]},{"role":"user","parts":[{"text":"Su hatalari duzelt, TAM JSON'u yeniden ver:\n- "+"\n- ".join(h)}]}]
    raise RuntimeError('Senaryo denetimden gecmedi: '+'; '.join(h[:3]))
