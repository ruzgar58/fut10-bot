"""Bir bolum dosyasini bolum bolum seslendirir: ses/<id>/s0.wav ... (fut10.py'deki ses ayariyla)."""
import json, os, sys, time, wave
KOK=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(KOK))
import fut10 as F
DIL_AD={'tr':'Turkish','en':'English','ar':'Arabic'}
SPIKER="deep low relaxed voice, ordinary everyday talk, calmly explaining something to a friend, sentences flow into each other, not excited, not acted, not announcer-like"
ILK={'Puck'}   # kanalin ilk spikeri: hicbir tarif eklenmeden, cumle cumle, ilk videolardaki gibi okunur
KALIN={"Charon":115}   # sesin orta perdesi (Hz) bunu gecerse ince sayilir, bir kez daha okutulur
DUYGU={'heyecan':'interested, a little excited','net':'plain and clear','gulerek':'slight smile','kahkaha':'amused','saskin':'mildly surprised','kuru':'dry, matter of fact','gergin':'quiet, focused','isyan':'fed up, sighing','merak':'curious','reklam':'plain and trustworthy'}
MODEL='gemini-3.8-flash-lite-tts'   # secilen spikerin (Charon) ilk tercih edilecek ses motoru
def sessizler(pcm,hiz,esik=.018,en_az=.14):
    """[(bas,son)] ornek: konusma icindeki sessiz araliklar"""
    import numpy as np
    x=np.abs(np.frombuffer(pcm,'<i2').astype('f4'))/32768; N=int(hiz*.02); m=len(x)//N; q=x[:m*N].reshape(m,N).max(1)<esik; L=[]; i=0
    while i<m:
        if q[i]:
            j=i
            while j<m and q[j]: j+=1
            if i>0 and j<m and (j-i)*N>=en_az*hiz: L.append((i*N,j*N))
            i=j
        else: i+=1
    return L
def sik(pcm,hiz,en=.20):
    """cumle icindeki uzun duraklari kisaltir (robot gibi bekleme olmasin)"""
    o=b''; p=0
    for a,b in sessizler(pcm,hiz):
        if b-a>en*hiz: k=int(en*hiz/2); o+=pcm[p*2:(a+k)*2]; p=b-k
    return o+pcm[p*2:]
def ayir(pcm,hiz,B):
    """n-1 kesim yeri: uzun duraklar + metin uzunluguna gore beklenen yer birlikte tartilir"""
    import itertools
    n=len(B); S=sorted(sessizler(pcm,hiz),key=lambda q:q[0]-q[1])[:12]; S.sort(); top=sum(len(b['metin']) for b in B); bek=[]; t=0
    for b in B[:-1]: t+=len(b['metin']); bek.append(t/top)
    if len(S)<n-1: return None
    say=sum(b-a for a,b in S); net=max(1,len(pcm)//2-say); yer=[(a-sum(d-c for c,d in S if d<=a))/net for a,b in S]
    en=max(itertools.combinations(range(len(S)),n-1),key=lambda K:sum(min(1.2,(S[k][1]-S[k][0])/hiz)-6*abs(yer[k]-e) for k,e in zip(K,bek)))
    P=[0]+[(S[k][0]+S[k][1])//2 for k in en]+[len(pcm)//2]; return [pcm[P[i]*2:P[i+1]*2] for i in range(n)]
def perde(pcm,hiz):
    """sesin orta perdesi (Hz); olculemezse 0"""
    import numpy as np
    x=np.frombuffer(pcm,'<i2').astype('f4')/32768; N=int(hiz*.08); lo,hi=int(hiz/265),int(hiz/62); P=[]
    for i in range(0,len(x)-N,N//2):
        w=x[i:i+N]
        if np.sqrt((w*w).mean())<.03: continue
        w=w-w.mean(); f=np.fft.rfft(w,2*N); a=np.fft.irfft(f*np.conj(f))[:hi+1]; a=a/a[0]*N/(N-np.arange(hi+1)); k=lo+int(a[lo:].argmax())
        if a[k]>.6: P.append(hiz/k)
    return float(np.median(P)) if len(P)>5 else 0.
def toplu(v,ses_adi):
    """butun metni TEK istekte okutur (ayni nefes, ayni ton), duraklardan bolumlere ayirir; ayrilamazsa None"""
    B=v['bolumler']; dil=v.get('dil','tr'); EN=None; sinir=KALIN.get(ses_adi,999)
    for d in range(2):
        try: pcm,hiz=F.ses_uret(' <short pause> '.join(b['metin'] for b in B),ses_adi,dil,SPIKER,MODEL)
        except RuntimeError:
            if EN: break
            raise
        v['_model']=F.SON_MODEL; p_=perde(pcm,hiz)
        L=ayir(F.sessizlik_kirp(pcm),hiz,B); L=[sik(F.sessizlik_kirp(p),hiz) for p in L or []]; H=[round(len(p)/2/hiz/len(F._sade(F.okunus_duzelt(b['metin'])).replace(' ','')),3) for p,b in zip(L,B)]
        print('toplu okuma',F.SON_MODEL,'harf basina sn',H,'perde',round(p_))
        if L and all(.035<h<.135 for h in H):
            if EN is None or p_<EN[0]: EN=(p_,L,hiz)
            if p_<=sinir: break
    return EN and EN[1:]
def oku(v,i,ses_adi,sade=False):
    """bolumu duygusuyla seslendirir. Tarif sesli okunursa (sure cok uzar) duz okumaya doner."""
    b=v['bolumler'][i]; dil=v.get('dil','tr')
    if ses_adi in ILK:
        r=F.ses_uret(b['metin'],ses_adi,dil,'',v.get('_model','')); v.setdefault('_motor',{})[i]=v['_model']=F.SON_MODEL; return r
    n=len(v['bolumler']); dy=b.get('duygu') or ('reklam' if v['id'].startswith('reklam') else 'heyecan' if i==0 else 'gulerek' if i==n-1 else 'net')
    if not sade:
        m=b['metin']
        try:
            pcm,hiz=F.ses_uret(m,ses_adi,dil,SPIKER+'; '+DUYGU.get(dy,dy),v.get('_model') or MODEL); sn=len(pcm)/2/hiz; v['_model']=F.SON_MODEL
            if sn<len(b['metin'].split())*.75+4.5: return sik(F.sessizlik_kirp(pcm),hiz),hiz
            print('tarif sesli okunmus olabilir',round(sn,1),'sn; duz okunuyor')
        except (KeyError,IndexError,AttributeError) as e: print('duygulu okuma olmadi, duz okunuyor',type(e).__name__)
        except RuntimeError as e:
            if 'Gemini hatasi' not in str(e): raise
            print('duygulu okuma kabul edilmedi, duz okunuyor',str(e)[:160])
    return F.ses_uret(b['metin'],ses_adi,dil,'',v.get('_model') or MODEL)
SORUN=[]   # son seslendirmede cozulemeyen okuma hatalari (bos = temiz)
def dinle(v,d,ses_adi,tur=0):
    """Kayitlari yaziya doktururup metinle karsilastirir; yanlis okunan bolumu bir kez yeniden okutur."""
    import base64,re,difflib
    dil=v.get('dil','tr'); DA={'tr':'Turkce','en':'Ingilizce','ar':'Arapca'}[dil]
    def ar(s):
        import unicodedata
        s=''.join(c for c in unicodedata.normalize('NFKD',str(s).lower()) if not unicodedata.combining(c)); s=re.sub('[إأآا]ل وان|ال ون','l1',re.sub('[إأآا]ر وان|ار ون','r1',s)); return re.sub(r'[^\w ]+',' ',s.replace('ة','ه').replace('ى','ي').replace('ـ',''))
    gul=lambda s: re.sub(r'<.*?>|\[.*?\]|\(.*?\)|\b[ae]?h?(?:[hk][aeı]){2,}h?\b',' ',str(s),flags=re.I); n=lambda s: re.sub(r'\b(l|r) ?([123])\b',r'\1\2',ar(s) if dil=='ar' else F._sade(gul(s))).split()
    y=None; yeni=False
    for d_ in range(3):
      try:
        p=[{"text":f"{DA} ses kliplerini klip numarasına göre bire bir deşifre et. Her numara için sadece o sesin kelimeleri. Sayıları yazıyla yaz, L1 ve R2 gibi tuş adlarını koru. Açıklama, tamamlama, örnek ve tahmin ekleme. Boş klipte boş metin ver. Yalnızca sıralı JSON metin dizisi döndür."}]
        for i in range(len(v['bolumler'])):
            p.append({"text":f"Klip {i+1}"})
            with open(os.path.join(d,f's{i}.wav'),'rb') as wav:
                p.append({"inlineData":{"mimeType":"audio/wav","data":base64.b64encode(wav.read()).decode()}})
        r=F.gemini_istek(F.model_sec('text'),{"contents":[{"role":"user","parts":p}],"generationConfig":{"responseMimeType":"application/json","temperature":0}},150); y=json.loads("".join(x.get("text","") for x in r["candidates"][0]["content"]["parts"]))
        if isinstance(y,dict): y=next((q for q in y.values() if isinstance(q,list)),list(y.values()))
        y=[' '.join(map(str,q.values())) if isinstance(q,dict) else str(q) for q in y]; tum=difflib.SequenceMatcher(None,n(' '.join(b['metin'] for b in v['bolumler'])),n(' '.join(y))).ratio(); print('ses tamami uyum',round(tum,2))
        if tum>=.9: return      # model kayitlari birlestirip/kaydirip yazabiliyor; butunu dogruysa ses dogrudur
        if len(y)!=len(v['bolumler']) or any(difflib.SequenceMatcher(None,n(' '.join(b['metin'] for b in v['bolumler'])),n(q)).ratio()>=.9 for q in y):
            # Birleşik deşifreye fazladan satır eklenmişse ses parçalarını boş yere tekrar üretme.
            raise ValueError('Klip sınırları güvenilir değil')
        break
      except Exception as e: y=None; print('ses dinleme denemesi',d_+1,type(e).__name__,str(e)[:120]); d_<2 and time.sleep(20)
    if y is None: print('ses dinleme atlandi'); SORUN.append('ses kaydi dinlenip dogrulanamadi'); return
    for i,b in enumerate(v['bolumler']):
        o=difflib.SequenceMatcher(None,n(b['metin']),n(str(y[i]))).ratio(); print('ses',i,'uyum',round(o,2),'' if o>.7 else '| duyulan: '+str(y[i])[:160])
        if o<.7 and tur: SORUN.append(f'{i+1}. cumle yanlis okunmus olabilir: "{str(y[i])[:70]}"')
        if o<.8 and not tur:
            yeni=True
            try: pcm,hiz=oku(v,i,ses_adi,sade=True); F.wav_yaz(os.path.join(d,f's{i}.wav'),F.sessizlik_kirp(pcm),hiz); print('  yeniden okundu')
            except Exception as e:
                print('  yeniden okunamadi',str(e)[:80])
                if o<.7: SORUN.append(f'{i+1}. cumle yanlis okunmus olabilir: "{str(y[i])[:70]}"')
    if yeni: dinle(v,d,ses_adi,1)
def butun(v,d,ses_adi):
    """butun cumleleri TEK ses motoruna okutur. Motorun gunluk hakki yarida biterse siradaki motorla bastan baslar; hicbiri yetmezse is sonraya kalir."""
    B=v['bolumler']; M=F.model_sec('tts'); on=v.get('_model')
    if on in M: M=[on]+[m for m in M if m!=on]
    for m in M:
        L=[]
        for b in B:
            try: p,hz=F.ses_uret(b['metin'],ses_adi,v.get('dil','tr'),'',m,True)
            except RuntimeError as e: print('motor',m,'yetmedi:',len(L),'/',len(B),str(e)[:80]); break
            L.append((F.sessizlik_kirp(p),hz))
        if len(L)==len(B):
            for i,(p,hz) in enumerate(L): F.wav_yaz(os.path.join(d,f's{i}.wav'),p,hz); print('ses',i,round(len(p)/2/hz,2),m)
            v['_model']=m; v['_motor']={i:m for i in range(len(B))}; return
    raise RuntimeError('GEMINI_YOGUN: hicbir ses motorunda butun cumlelere yetecek hak kalmadi')
def seslendir(yol, ses_adi="Puck"):
    v=json.load(open(yol)); d=os.path.join(KOK,'ses',v['id']); os.makedirs(d,exist_ok=True)
    try: T=None if ses_adi in ILK else toplu(v,ses_adi)
    except (KeyError,IndexError,AttributeError) as e: T=None; print('toplu okuma olmadi',type(e).__name__)
    if T:
        for i,p in enumerate(T[0]): F.wav_yaz(os.path.join(d,f's{i}.wav'),p,T[1]); print('ses',i,round(len(p)/2/T[1],2),'(toplu)')
    def tek(i,b):
        kelime=len(b['metin'].split())
        for deneme in range(3):
            pcm,hiz=oku(v,i,ses_adi,sade=deneme==2); pcm=F.sessizlik_kirp(pcm); sn=len(pcm)/2/hiz
            if kelime*.22<sn<kelime*.75+2.6: break     # yonerge okuma ya da eksik okuma varsa yeniden
            print('sure supheli',i,round(sn,1),'sn',kelime,'kelime')
        F.wav_yaz(os.path.join(d,f's{i}.wav'),pcm,hiz); print('ses',i,round(sn,2))
    if not T and ses_adi in ILK: butun(v,d,ses_adi)
    elif not T:
        for i,b in enumerate(v['bolumler']): tek(i,b)
    SORUN.clear(); dinle(v,d,ses_adi)
    if len(set((v.get('_motor') or {}).values()))>1: SORUN.append('cumleler farkli ses motorlarindan cikti, ses tonu degisebilir')
    return d
if __name__=='__main__':
    for y in sys.argv[1:]: seslendir(y)
