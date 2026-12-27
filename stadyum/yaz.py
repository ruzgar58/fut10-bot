"""Konudan senaryo yazar ve denetler. Hata varsa modele geri gonderir."""
import json,os,re,sys
KOK=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[KOK,os.path.dirname(KOK)]
import fut10 as F
TALIMAT="""Sen Fut10 adli Turkce FC 27 YouTube Shorts kanalinin yonetmenisin. gercek insan oyuncularla mac yayini gibi gorunen 3B sahada gecen OGRETICI bir bolum yazacaksin.
Izleyici 25-30 yas arasi, oyunu bilen yetiskin. Ton: Turk FC YouTuberlarinin konusmasi gibi: izleyiciye "siz" diye, TAM ve AKICI cumlelerle, hizli ve bilgi vererek anlat. Sirasi: hareketin/konunun adi ya da ne ise yaradigi, nasil yapildigi, nerede kullanilacagi. SLOGAN, kopuk iki uc kelimelik cumle, yapmacik unlem ("Oh be", "Vay be", "hazir misin", "iste bu"), alay ve ukalalik YASAK; unlem isareti kullanma. Ornek: "Yapmaniz gereken sadece sag analogu gitmek istediginiz yana basili tutmak.", "Vurmasi biraz uzun suruyor, o yuzden onunuz bosken kullanmaniz lazim."; bilgi ve tus YINE dogru ve acik soylensin. Cocukca espri, "kanka", hakaret, kufur yok. Kusursuz Turkce.
KURALLAR
1. Goruntu soylenen sozle BIREBIR ayni olsun: "sag kanada pas" diyorsan top o an sag kanattaki oyuncuya gitsin. Hareketleri @kelime ile bagla.
2. Yapi: {yapi} 3-4 bolum, TOPLAM 28-44 KELIME (video 12-18 saniye surecek; her bolum tek akici cumle). TEK teknik ya da tek fikir; giris, aciklama, ozet cumlesi yok. Ikinci bolumde cozum baslamis olsun.
3. Her cozum adiminda PlayStation tusu soyle ve tus paneliyle goster. YALNIZ su tuslar: sol analog yon; R2 kosu; Çarpı kisa pas; Üçgen ara pas; L1+Üçgen havadan ara pas; Kare orta; Daire sut; R1+Daire plase sut; L2 topu koruma, savunmada onunde kalma; Daire savunmada mudahale; Kare kayarak mudahale; L1 oyuncu degistirme; sag analog oyuncu secme / yetenek hareketi; R1 basili takim arkadasi baskisi; Üçgen basili kaleci cikarma; FC 27: L1 dokun arkadasini kosuya gonder; L1+R1 kivrimli kosu; L1+R1+Çarpı pas ver ve kos; L2+R2 savunmada hizli kayma; kornerde nisandan sonra R1 basili kalabaliktan siyrilma; L1+R1+Daire sert sut. KONU NOTUNDA dogrulanmis yazan tuslar da kullanilabilir. Emin olmadigin tusu yazma.
4. Uydurma rakam, istatistik, yama bilgisi yazma. Yalniz verilen notta olan bilgiyi soyle. FUTBIN adini kullanma. EA kurali, ban, risk yazma.
5. Eski bolumlere benzemesin: {gecmis}
6. ILK CUMLE KANCA: izleyicinin yasadigi somut ani ya da sonucu en fazla 12 kelimelik tam cumleyle soyle; ilk goruntude top hareket halinde olsun (sut, calim ya da gol ani), oyuncular durmasin; "merhaba", "bu videoda", "bugun" ile baslama. Her bolum yeni bir bilgi versin, tekrar etme.
   BASLIK (tek teknigi acikca soyle, or. "FC 27 Kornerden Direkt Gol Nasıl Atılır"): 28-50 harf, "FC 27" gecsin, somut fayda ya da soru icersin, aranan kelimeyle baslasin (or. "FC 27 Ara Pası: ..."). Tarih, tamami buyuk harf, yalan vaat yok.
   ACIKLAMA: 2-3 dolu cumle, aranacak kelimeler dogal gecsin. ETIKETLER: 8-12 adet, Turkce arama kaliplari.
   DUYGU: her bolume "duygu" yaz, spiker oyle soyler. Yalniz: heyecan, net, gulerek, kahkaha, saskin, kuru, gergin, isyan, merak. Tus anlatilan bolum "net"; ayni duygu ust uste gelmesin; "kahkaha" en fazla bir kez ve yalniz son iki bolumden birinde.
7. Seslendirmede "FC 27" yerine "FC yirmi yedi" yaz; sayilari yaziyla yaz.
SENARYO DILI
{rehber}
ORNEK BOLUM (bicimi ornek al, konuyu ve kareografiyi KOPYALAMA):
{ornek}
{kartlar}KONU VE NOT
{konu}
Sadece JSON dondur: ayni alanlarla {{"id","baslik"(en fazla 60 harf),"aciklama","etiketler","ust":[en fazla 9 harf, en fazla 16 harf],"pano"(en fazla 14 harf, BUYUK),"skor","adlar","cipler","vurgu","bolumler"}}."""
TUS={'L1','L2','R1','R2','ÜÇGEN','DAİRE','ÇARPI','KARE','SOL ANALOG','SAĞ ANALOG','YÖN'}
def denetle(v,yol,kartlar=None,komik=False,tussuz=False):
    h=[]; B=v.get('bolumler') or []
    if not 3<=len(B)<=6: h.append(f'bolum sayisi {len(B)}, 4-5 olmali')
    kel=sum(len(str(b.get('metin','')).split()) for b in B)
    if not (15<=kel<=45 if komik else 24<=kel<=50): h.append(f"toplam {kel} kelime, {'20-38' if komik else '28-44'} olmali")
    if B and len(str(B[0].get('metin','')).split())>14: h.append('ilk cumle en fazla 12 kelime olmali')
    t=json.dumps(v,ensure_ascii=False)
    if re.search('futbin',t,re.I): h.append('FUTBIN gecmesin')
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
    if h: return h
    json.dump(v,open(yol,'w'),ensure_ascii=False,indent=1)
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
                if c.get('tip') not in('genis','omuz','yan','kale','serbest','yuz','oyun'): h.append(f'bolum {i}: kamera tipi {c.get("tip")}')
    except Exception as e: h.append(f'{type(e).__name__}: {e}')
    if not h:
        import kontrol; h+=kontrol.senaryo(yol,f)
    return list(dict.fromkeys(h))[:14]
YAPI={'oyun':'1) sorun, sahnede yasanirken (soru kutusu "ust": "{ad}"), 2-3) dogru teknik, tusuyla, 4) ayni teknik gol ya da top kazandirirken, istersen 5) 4-5 kelimelik soru.',
'uclu':'1) pozisyonu tanit (soru kutusu "ust": "{ad}"), 2) KOTU tercih sahnede oynanir ve basarisiz olur (damga "KÖTÜ" kirmizi), 3) AYNI pozisyon bastan, idare eder tercih (damga "İDARE EDER"), 4) AYNI pozisyon bastan, en iyi tercih ve gol (damga "EN İYİSİ" yesil), her birinde tusu goster, son bolumde 3-4 kelimelik soru. 2-3-4. bolumlerde kes:true ve ayni baslangic yerleri.',
'komik':'KOMIK CANLANDIRMA, 4-5 bolum, TOPLAM 20-38 KELIME, tus ve ogretme YOK. 1) tanidik an (soru kutusu "ust": "{ad}"), 2-4) beklenti yukselir, sonra ters koseye yatiran sonuc; kisa, kuru, yetiskin mizahi; cocukca espri, hakaret, kufur yok, 5) kisa secmeli soru. Pozlar: "yikil" (eller basta), "diz" (diz coker), "sevinc", "yerde" (yatan kaleci), "hamle". Hayal kirikligi aninda yuz kamerasi kullan.',
'meydan':'MEYDAN OKUMA, 5-6 bolum, TOPLAM 25-45 KELIME, tus ve ogretme YOK. Her bolum yeni ve bir oncekinden zor bir deneme: kes:true, damga "SEVİYE n" sonra "GOL" (ya da "KAÇTI"), her bolumde kamera ve sut yeri FARKLI. "skor" icine "say":true koy. Son bolum: tekrar ve izleyiciye tam cumleyle soru.',
'kart':'1) merak uyandiran giris (soru kutusu "ust": "{ad}", kart YOK), 2) karti adini soyleyerek goster, tek cumlede neden iyi, 3) sahada o ozelligin tusuyla kullanimi (varsa ikinci kart ayni sekilde), 4) kime uygun degil ya da kisa soru.'}
def yaz(konu,gecmis,yol,kartlar=None,oyuncular=None,etiket='FORUM SORUSU',tur=''):
    ornek=open(os.path.join(KOK,'bolumler','bos-kale.json' if tur=='komik' else 'seviye-gol.json' if tur=='meydan' else 'stoper-izliyor.json')).read(); ornek=json.dumps(json.loads(ornek),ensure_ascii=False)
    kt='' if not kartlar else 'KARTLAR (ekranda gercek kart gorseli cikar; yalniz bunlar): '+'; '.join(f"{o['ad']} | {o.get('kart','')} | {o.get('reyting','')} | {o.get('mevki','')}" for o in oyuncular if o['ad'] in kartlar)+'\nBolume su alani ekle: "kart":[{"t":"@Oyuncuadi","bit":"son","ad":"listedeki ad aynen","yer":"orta"}] (iki kart yan yanaysa sol/sag). Kart ekrandayken cizim koyma; cumlede oyuncunun adini soyle.\n'
    p=TALIMAT.format(yapi=YAPI['kart' if kartlar else tur if tur in YAPI else 'oyun'].replace('{ad}',etiket),kartlar=kt,gecmis='; '.join(gecmis[-25:]) or '-',rehber=open(os.path.join(KOK,'REHBER.md')).read(),ornek=ornek,konu=konu); ic=[{"role":"user","parts":[{"text":p}]}]; h=[]
    for d in range(4):
        r=F.gemini_istek(F.model_sec('metin'),{"contents":ic,"generationConfig":{"responseMimeType":"application/json","temperature":.7 if d==0 else .3}})
        y="".join(x.get("text","") for x in r["candidates"][0]["content"]["parts"])
        try:
            v=json.loads(re.search(r"\{.*\}",y,re.S).group(0)); v['id']=re.sub(r'[^a-z0-9-]','',F._sade(str(v.get('id') or 'bolum')).replace(' ','-'))[:40] or 'bolum'; h=denetle(v,yol,kartlar,tur in ('komik','meydan'),tur=='oyunici')
        except Exception as e: v=None; h=[f'JSON okunamadi: {e}']
        print('senaryo denemesi',d+1,'hata:',h,flush=True)
        if not h: return v
        ic+= [{"role":"model","parts":[{"text":y}]},{"role":"user","parts":[{"text":"Su hatalari duzelt, TAM JSON'u yeniden ver:\n- "+"\n- ".join(h)}]}]
    raise RuntimeError('Senaryo denetimden gecmedi: '+'; '.join(h[:3]))
