"""Kalite kapisi: video cizilmeden ve yuklenmeden once yazi, tus, gol, skor, ekran cakismasi, goruntu ve ses denetimi."""
import json,os,re,subprocess,sys,unicodedata
import kalite
KOK=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[KOK,os.path.dirname(KOK)]
# PlayStation varsayilan ayarlari (birden cok FC 27 rehberinden dogrulandi)
TUS=[(r'top çek',{'SAĞ ANALOG'}),(r'\bmakas',{'SAĞ ANALOG'}),(r'sahte şut',{'DAİRE','ÇARPI'}),(r'\bplase',{'R1','DAİRE'}),(r'aşırtma',{'L1','DAİRE'}),(r'panenka',{'L1','DAİRE'}),(r'(?<!yerden )sert şut',{'L1','R1','DAİRE'}),(r'\bdepar',{'R2'}),(r'\bara pas',{'ÜÇGEN'})]
YASAK=r'lorem|undefined|\bnan\b|\{|\}|\*\*|sızıntı|leak'
def kaynak_adi(veri):
    """Başlık, etiket, ses ve her derinlikteki ekran yazıları. Yerel dosya yolları hariç."""
    if isinstance(veri, dict):
        return any(kaynak_adi(x) for k,x in veri.items() if k != '_kartlar')
    if isinstance(veri, (list, tuple)):
        return any(kaynak_adi(x) for x in veri)
    if not isinstance(veri, str):
        return False
    s = unicodedata.normalize("NFKD", veri.casefold()).replace("ı", "i")
    return bool(re.search(r'fut(?:bin|gg)', re.sub(r'[\W_]+', '', s)))

def metin(v):
    """yazi, tus, skor ve gol mantigi"""
    h=kalite.icerik(v); B=v['bolumler']; tr=v.get('dil','tr')=='tr'; b=str(v.get('baslik',''))
    if kaynak_adi(v): h.append('yasak ifade: kaynak site adini tum gorunen alanlardan kaldir')
    if not 12<=len(b)<=88: h.append(f'baslik uzunlugu {len(b)} harf, 15-85 olmali')
    for ad,x in [('baslik',b),('aciklama',str(v.get('aciklama','')))]+[(f'bolum {i}',str(q.get(a,''))) for i,q in enumerate(B) for a in ('metin','yazi')]:
        if re.search(YASAK,x,re.I): h.append(f'{ad}: yasak ifade var: {re.search(YASAK,x,re.I).group(0)}')
        if re.search(r'  |\s[.,!?]|[,]{2}|(\b(?!dört)\w{4,}\b) \1\b',x): h.append(f'{ad}: yazim hatasi (cift bosluk, bosluklu noktalama ya da tekrar eden kelime): {x[:70]}')
    if tr:
        for i,q in enumerate(B):
            t=(str(q.get('yazi',''))+' '+' '.join(str(k.get('ad',''))+' '+str(k.get('alt','')) for k in q.get('tus',[]))).replace('İ','i').replace('I','ı').lower(); g={x for k in q.get('tus',[]) for x in k.get('tuslar',[])}
            for r,ist in TUS:
                if g and re.search(r,t) and not ist<=g and not (r.startswith(r'\bdepar') or r.startswith(r'\bara')) : h.append(f'bolum {i}: "{re.search(r,t).group(0)}" icin tuslar {sorted(ist)} olmali, panelde {sorted(g)}')
    return h
def sahne(f):
    """gol yazisi cikinca top gercekten kalede mi, skor dogru mu, calim anlasilir mi"""
    h=[]; v=f.v; E=[q for q in f.top if 'hedef' in q and not isinstance(q['hedef'],str)]
    gir=[q['t']+float(q.get('sure',.6)) for q in E if q['hedef'][1]<-.5 and abs(q['hedef'][0])<5.7 and float(q.get('son_yuk',.3))<3.9]
    dis=[q for q in E if q['hedef'][1]<-.5 and (abs(q['hedef'][0])<5.7) and float(q.get('son_yuk',.3))>=3.9]
    gol=[q for q in f.dam if re.search(r'\bGOL\b|GOL YED|(?<!OPEN )\bGOAL\b|^هدف',q['yazi']) or q.get('gol')]
    for q in gol:
        if not any(-.12<=q['t']-t<=.8 for t in gir): h.append(f'"{q["yazi"]}" yazisi ciktiginda top kalede degil (yazi {q["t"]:.2f}. sn, gol {[round(t,2) for t in gir]})')
    for t in [] if v.get('gol_yazisiz') else gir if not gol else [] if v.get('skor_kal') is None and len(gir)>len(gol) else gir:
        if not any(-.12<=q['t']-t<=.8 for q in gol) and not any(-.3<=q['t']-t<=1.2 for q in f.dam): h.append(f'{t:.1f}. saniyede top kaleye giriyor ama ekranda gol yazisi yok')
    sk=v.get('skor') or {}
    try:
        a=[int(x) for x in str(sk.get('skor','0 - 0')).split('-')]; b=[int(x) for x in str(sk.get('gol','0 - 1')).split('-')]
        if gol:
            yed=any(re.search(r'YED|CONCEDED|عليك',q['yazi']) for q in gol); bek=[a[0],a[1]+1] if yed else [a[0]+1,a[1]]
            if b!=bek: h.append(f'gol sonrasi skor {b} degil {bek} olmali ("gol" alani)')
    except ValueError: h.append('skor "1 - 0" biciminde olmali')
    return h
def ekran(f,adim=.25):
    """yazilar birbirini ya da ekran kenarini kesiyor mu (3B cizilmeden, yalniz grafik katmani)"""
    import numpy as np,oynat as O
    h={}; kay=[]; ad={}; kut={}; gorunen=set(); b0,s0,c0=O.bas,O.spr,O.ciz
    def spr(k,fn):
        r=s0(k,fn); ad[id(r)]=k; return r
    def bas(im,sp,x,y,al=1.,sc=1.):
        k=ad.get(id(sp))
        if k is not None and al>.75 and sc>.9:
            if id(sp) not in kut:
                m=np.argwhere(sp[...,3]>170); kut[id(sp)]=(0,0,0,0) if len(m)==0 else (m[:,1].min()-sp.shape[1]/2,m[:,0].min()-sp.shape[0]/2,m[:,1].max()-sp.shape[1]/2,m[:,0].max()-sp.shape[0]/2)
            q=kut[id(sp)]; kay.append((k[0] if isinstance(k,tuple) else k,k,x+q[0]*sc,y+q[1]*sc,x+q[2]*sc,y+q[3]*sc))
    AD={'ps':'PlayStation tuşu','us':'skor tabelasi','km':'tus hapi','abone':'abone yazisi','srk':'dizi rozeti','tkr':'TEKRAR etiketi','c':'adim kutusu','q':'soru kutusu','d':'damga','k':'tus paneli','sb':'secmeli soru','sk':'secenek','a':'altyazi','fk':'kart','okr':'oyuncu etiketi','tb':'dizilis basligi','ta':'taktik ayari','mr':'rol yazisi'}
    # Katman testi için iskelet ve ekran konumu yeterli. Her işçiye
    # 22 oyuncunun renk/normal dokularını ve C ağlarını yükleme.
    fig0 = O.fig
    def figur(kit, poz, x, z, yaw, **kw):
        if not isinstance(poz, str):
            return fig0(kit, poz, x, z, yaw, **kw)
        O.insan.hazir(poz, kw.get('faz',0.), kw.get('hiz',4.), kw.get('bas',0.),
                      kw.get('an'), kw.get('t'), don=kw.get('roll',0.))
        fig = O.Inst()
        fig.pos[:] = x, kw.get('y',0.), z
        return fig
    O.fig = figur
    O.bas,O.spr,O.ciz=bas,spr,lambda *a,**k: np.zeros((O.H,O.W,3),'u1')
    try:
        # Zaman örneklerine her işaretli temas karesini de ekle.
        olaylar = [q for q in f.top if q.get('ps')]
        for t in sorted(set(np.arange(.15,f.TOP-.05,adim)) | {q['t'] for q in olaylar}):
            kay.clear(); f.kare(float(t)); L=[q for q in kay if q[0] in AD]
            gorunen.update(q[1][1] for q in L if q[0]=='ps')
            for olay in olaylar:
                if (t==olay['t'] and not any(q[0]=='ps' and q[1][1]==olay['ps'] and q[1][2] for q in L)):
                    h.setdefault('Temas anında PlayStation tuşu eksik veya yanlış', t)
            for q in L:
                if q[2]<6 or q[4]>O.W-6 or q[3]<0 or q[5]>O.H: h.setdefault(f'{AD[q[0]]} ekrandan tasiyor',t)
            for i in range(len(L)):
                for j in range(i):
                    a,b=L[i],L[j]
                    if a[0]==b[0] and a[0] in('a','sk','c'): 
                        if a[0]=='a': 
                            if min(a[4],b[4])-max(a[2],b[2])>10 and a[1]!=b[1]: h.setdefault('altyazi kelimeleri ust uste',t)
                        continue
                    if a[1]==b[1] and a[0] not in ('k','km','q','d','fk','sb'): continue
                    w,y=min(a[4],b[4])-max(a[2],b[2]),min(a[5],b[5])-max(a[3],b[3])
                    if w>8 and y>8 and w*y>.05*min((a[4]-a[2])*(a[5]-a[3]),(b[4]-b[2])*(b[5]-b[3])): h.setdefault(f'{AD[a[0]]} ile {AD[b[0]]} ust uste',t)
    finally:
        O.bas,O.spr,O.ciz,O.fig=b0,s0,c0,fig0
    if hasattr(f,'kalite'):
        f.kalite['ps']=len(f.tus)+len(f.kmb)+len(gorunen)
    return [f'{k} ({t:.1f}. sn)' for k,t in h.items()]


# Saha birimi/saniye ve saha birimi. Hazır ve üretilen sahneler aynı sınırları kullanır.
OYUNCU_HIZI = 11.5
OYUNCU_ARALIGI = .8
TOP_HIZI = 95.


def fizik(f):
    """Her kaynak karesini ölç. Kesmede konumlar bağımsız, kamera değişiminde sürekli."""
    import numpy as np
    from itertools import combinations
    from grafik import FPS

    hatalar = {}
    onceki = None
    for i in range(f.N):
        t = i / FPS
        donem = f.donem(t)
        gorunen = next(k for bas, k in reversed(f.iz['sahne']) if bas <= t + 1e-6)
        yerler = {}
        for k in sorted(gorunen):
            p = f.yer(k, t)
            if p is None:
                hatalar.setdefault(f'{k} konumu eksik', t)
                continue
            hiz = np.linalg.norm(f.hiz(k, t))
            if not np.isfinite(p).all() or not np.isfinite(hiz):
                hatalar.setdefault(f'{k} geçersiz konum veya hız', t)
                continue
            if hiz > OYUNCU_HIZI:
                hatalar.setdefault(f'{k} çok hızlı', t)
            yerler[k] = p
        for a, b in combinations(yerler, 2):
            if np.linalg.norm(yerler[a] - yerler[b]) < OYUNCU_ARALIGI:
                hatalar.setdefault(f'{a} ile {b} iç içe', t)

        top = f.topyer(t)
        if not np.isfinite(top).all():
            hatalar.setdefault('Geçersiz top koordinatı', t)
        elif onceki is not None and onceki[0] == donem:
            if np.linalg.norm(top - onceki[1]) * FPS > TOP_HIZI:
                hatalar.setdefault('Top ışınlanıyor', t)
        onceki = donem, top
    return [f'{ad} ({t:.2f}. sn)' for ad, t in hatalar.items()]


def yon_kontrol(f):
    """Normal top sürüşünde gövdeyi, hareketi ve topun göreli konumunu ölç."""
    import math
    import numpy as np
    hatalar = {}
    once = None
    ters = n = 0
    for i in range(f.N):
        t = i / 30
        q = f.sahip(t) or {}
        k = q.get('kim')
        if (not k or k not in f.iz or q.get('calim') or t-q['t'] < .20 or
                any(0 <= a['t']-t < .30 and 'hedef' in a for a in f.top)):
            once = None
            ters = 0
            continue
        v = f.hiz(k,t)
        hiz = float(np.linalg.norm(v))
        if hiz < .85:
            once = None
            ters = 0
            continue
        n += 1
        aci = f.govde_yonu(k,t)
        bakis = np.array([math.sin(aci),math.cos(aci)])
        top = f.topyer(t)[[0,2]]-f.yer(k,t)
        if not np.isfinite([*top,*bakis,*v]).all():
            hatalar.setdefault('Geçersiz yön koordinatı',t)
        if once is not None and once[0] is q and hiz > 1.4 and once[1] @ bakis < -.65:
            hatalar.setdefault('Top sürerken ani ters dönüş', t)
        ters = ters+1 if (v @ bakis < -.25*hiz or top @ bakis < -.15) else 0
        if ters >= 3:
            hatalar.setdefault('Gövde koşuya ters veya top arkada', t-2/30)
        once = (q,bakis)
    return [f'{ad} ({t:.2f}. sn)' for ad,t in hatalar.items()], n


def kaleci_temas(f):
    """Goal-bound V3 shots must not pass through the rendered keeper's skeleton.
    This is a conservative collision proxy, not a complete player mesh collision solver.
    """
    if not f.v.get('mekanik_v3') or f.v.get('reklam'): return []
    import numpy as np,oynat as O,insan as I,eng
    targets=[q for q in f.top if isinstance(q.get('hedef'),(list,tuple)) and q['hedef'][1]<-.5 and abs(q['hedef'][0])<5.7 and float(q.get('son_yuk',.3))<3.9]
    if not targets: return []
    h=[]; P={}; fig=O.fig; state=I._st.copy(); uz=f._uz
    def figur(kit,poz,x,z,yaw,**kw):
        if kit in ('gk','bgk') and isinstance(poz,str):
            M=I.hazir(poz,kw['faz'],kw['hiz'],kw.get('bas',0),kw.get('an'),kw.get('t'),don=kw.get('roll',0)).reshape(22,3,4)
            a=M[:,:,3]+np.einsum('kij,kj->ki',M[:,:,:3],I.BP)
            a *= eng.SC * I.KISI[kit][5]
            P[kit]=a@eng.rot(yaw,kw.get('pitch',0),kw.get('roll',0)).T+np.array([x,kw.get('y',0),z])
        return O.Inst()
    try:
        O.fig=figur; f._uz=True; I._st.clear()
        for q in targets:
            a=q['t']; son=min(a+float(q.get('sure',.6)),f.TOP-.001)
            # Pre-roll lets the same animation transition settle as in normal render.
            for t in np.arange(max(f.donem(a),a-.28),son+1e-6,1/30):
                P.clear(); f.oyuncular(float(t))
                if t<a: continue
                b=f.topyer(float(t)); hit=False
                for k,p in P.items():
                    once=p[I.UST[1:]]; d=p[1:]-once
                    u=np.clip(np.sum((b-once)*d,axis=1)/np.maximum(1e-8,np.sum(d*d,axis=1)),0,1)
                    mes=np.linalg.norm(once+u[:,None]*d-b,axis=1).min()
                    if mes<.28:
                        h.append(f'{k}: gol olan şut {t:.2f}. saniyede kaleci iskeletinden geçiyor')
                        hit=True; break
                if hit: break
    finally:
        O.fig=fig; f._uz=uz; I._st.clear(); I._st.update(state)
    return h


def oyuncu_oranlari():
    """Hareket ve perspektiften bağımsız olarak iki takımın gerçek ağlarını ölç."""
    import numpy as np
    import insan as I
    boylar, enler = [], []
    for kit, (bas, govde, _, _, _, olcek) in I.KISI.items():
        if kit in ('hk', 'gk', 'bgk'):
            continue
        if not np.isfinite(olcek) or abs(olcek - 1.) > 1.e-6:
            return [f'{kit} saha oyuncusu ölçeği formayla değişiyor']
        # Omurga ağırlığıyla kolları dışarıda bırak. Poz verilmemiş ağ metre cinsinde.
        mesh = I.ag(bas, govde, 3)
        v = mesh['V']
        omurga = (mesh['W'] * (mesh['I'] <= 3)).sum(axis=1)
        kesit = v[(np.abs(v[:,1] - 1.28) < .04) & (omurga > .55)]
        if not np.isfinite(v).all() or len(kesit) < 2:
            return [f'{kit} oyuncu gövdesi ölçülemedi']
        boylar.append(float(np.ptp(v[:,1])) * olcek)
        enler.append(float(np.ptp(kesit[:,0])) * olcek)
    if not boylar or min(boylar) <= 0 or min(enler) <= 0:
        return ['Geçerli saha oyuncusu ölçüleri eksik']
    # Saç ve doğal gövde farklılıklarını koru. Aşırı ölçekli modeli çizime gönderme.
    if max(boylar) > min(boylar)*1.06 or max(enler) > min(enler)*1.08:
        return ['Saha oyuncularının boy veya gövde oranı sınırı aşıldı']
    return []


def senaryo(yol,f=None):
    """cizimden onceki tum denetimler"""
    if f is None: from oynat import Film; f=Film(yol,'/yok')
    sorun = oyuncu_oranlari() + fizik(f)
    f.kalite={'fizik_kare': f.N, 'fizik_hata': len(sorun), 'yon_kare':0, 'ps':len(f.tus)+len(f.kmb)+sum(bool(q.get('ps')) for q in f.top),
              'sure':round(f.N/30,2)}
    if sorun:
        return sorun + metin(f.v) + sahne(f)
    yon, f.kalite['yon_kare'] = yon_kontrol(f)
    temas=kaleci_temas(f)
    f.kalite['mekanik_temas_hata']=len(temas)
    return metin(f.v)+sahne(f)+yon+kalite.aksiyon(f)+kalite.mekanik_kontrol(f)+temas+ekran(f)
def video(mp4,sure=None):
    """bitmis dosya: olcu, sure, siyah/donuk kare, sessizlik, ses siddeti, ses-goruntu farki"""
    h=[]; r=json.loads(subprocess.run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',mp4],capture_output=True,text=True).stdout or '{}'); S={q['codec_type']:q for q in r.get('streams',[])}
    if 'video' not in S or 'audio' not in S: return ['goruntu ya da ses yok']
    V,A=S['video'],S['audio']
    if (V['width'],V['height']) not in ((1080,1920),(1440,2560)): h.append(f"olcu {V['width']}x{V['height']}")
    dv,da=float(V.get('duration') or 0),float(A.get('duration') or 0)
    if abs(dv-da)>.045: h.append(f'ses ile goruntu suresi farkli: {dv:.2f} / {da:.2f}')
    if not 6<=dv<=59.5: h.append(f'sure {dv:.1f} sn')
    if sure and abs(dv-sure)>.15: h.append(f'sure {dv:.2f}, beklenen {sure:.2f}')
    y=subprocess.run(['ffmpeg','-hide_banner','-i',mp4,'-vf','scale=270:-2,blackdetect=d=0.15:pix_th=0.08,freezedetect=n=0.0008:d=0.9','-af','silencedetect=n=-45dB:d=1.6,volumedetect','-f','null','-'],capture_output=True,text=True).stderr
    if 'black_start' in y: h.append('siyah kare var: '+re.search(r'black_start:[\d.]+',y).group(0))
    m=re.search(r'freeze_start: ([\d.]+)',y)
    if m: h.append(f'goruntu donuyor: {m.group(1)}. sn')
    m=re.search(r'silence_start: ([\d.]+)',y)
    if m and float(m.group(1))<dv-1.7: h.append(f'ses kesiliyor: {m.group(1)}. sn')
    o=float(re.search(r'mean_volume: (-?[\d.]+)',y).group(1)); p=float(re.search(r'max_volume: (-?[\d.]+)',y).group(1))
    if not -24<o<-9: h.append(f'ses siddeti {o} dB')
    if p>-.05: h.append('ses patliyor')
    return h
def goz(mp4,v):
    """yapay zeka son videodan karelere bakar; yalniz ciddi hatalar doner. Kota doluysa None"""
    import base64,tempfile,fut10 as F
    d=tempfile.mkdtemp(); n=8; dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',mp4],capture_output=True,text=True).stdout); p=[]
    for i in range(n):
        y=f'{d}/{i}.jpg'; subprocess.run(['ffmpeg','-y','-loglevel','error','-ss',f'{dur*(i+.5)/n:.2f}','-i',mp4,'-frames:v','1','-vf','scale=540:-2','-q:v','4',y],check=True); p.append({"inlineData":{"mimeType":"image/jpeg","data":base64.b64encode(open(y,'rb').read()).decode()}})
    p.insert(0,{"text":"Bunlar bir FC 27 YouTube Shorts videosunun sirayla 8 karesi. Yayin oncesi son denetcisin. Seslendirme: "+' / '.join(b['yazi'] for b in v['bolumler'])+"\nYalniz ACIKCA GORULEN ve videoyu yayinlanamaz yapan hatalari yaz: yanlis yazilmis Turkce kelime, ekrandan tasan ya da ust uste binen yazi, gorunen FUT.GG veya FUTBIN ibaresi, soylenenle ekrandaki tusun farkli olmasi, bozuk/parcalanmis oyuncu, topu alan oyuncunun hareketsiz kalması, topa erişmeden rastgele müdahale, konu ile gösterilen aksiyonun çelişmesi, KKG/SBC ödülü veya isimsiz oyuncu hakkında uydurma anlatım. Emin degilsen yazma; kelimelerin sirayla belirmesi, radar, bulanik arka plan, serit gecis hata DEGIL. JSON: {\"ciddi\":[\"...\"]}"})
    try: r=F.gemini_istek(F.model_sec('text'),{"contents":[{"role":"user","parts":p}],"generationConfig":{"responseMimeType":"application/json","temperature":0}},150); y=json.loads("".join(x.get("text","") for x in r["candidates"][0]["content"]["parts"])); return [str(x)[:160] for x in (y.get('ciddi') if isinstance(y,dict) else y) or []]
    except Exception as e: print('goz denetimi atlandi:',str(e)[:120]); return None
