"""Tek videoya ek dil sesi: Turkce videonun zaman cizgisine birebir oturan Ingilizce/Arapca ses dosyasi (goruntu yeniden cizilmez)."""
import json,os,re,shutil,subprocess,sys,wave,zipfile
KOK=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[KOK,os.path.dirname(KOK)]
REK={'en':['Need FC 27 coins? You know the place.','WL boost and div boost, all here.','Seven years of experience, order on WhatsApp. Futjeton dot net!'],
     'ar':['تحتاج كوينز إف سي سبعة وعشرين؟ العنوان معروف.','ويكند ليغ وترقية الديفيجن هنا أيضاً.','خبرة سبع سنوات، والطلب عبر واتساب. فوت جيتون دوت نت!']}
def sure(y):
    w=wave.open(y); return w.getnframes()/w.getframerate()
def paket(yol,hedef,reklam):
    """Turkce senaryo + sesleri saklar; dublaj isi sonra bunu kullanir"""
    v=json.load(open(yol)); d=os.path.join(KOK,'ses',v['id'])
    with zipfile.ZipFile(hedef,'w',zipfile.ZIP_DEFLATED) as z:
        z.write(yol,'bolum.json'); z.writestr('ek.json',json.dumps({'reklam':bool(reklam)}))
        for i in range(len(v['bolumler'])): z.write(os.path.join(d,f's{i}.wav'),f's{i}.wav')
def metinler(v,dil):
    """hazir sahnede elle yazilmis ceviri; digerlerinde Gemini cevirir"""
    import ceviri
    if ceviri.var(v['id'],dil): b,_,a,S=ceviri.C[v['id']][dil]; return [x[0] for x in S],b,a
    import fut10 as F
    p=f"""Asagidaki Turkce EA SPORTS FC 27 videosunun seslendirmesini {'akici, dogal Ingilizceye' if dil=='en' else 'sade, dogal, her ulkede anlasilan Arapcaya'} cevir. Oyuncularin gercekten kullandigi terimleri kullan.
Kurallar: her bolum ayri; bolum sayisi ayni kalsin; her ceviri Turkcesinden UZUN OLMASIN (ayni surede okunacak, gerekirse kisalt); anlam ve tuslar degismesin (Daire={'Circle' if dil=='en' else 'دائرة'}, Carpi={'Cross' if dil=='en' else 'إكس'}, Kare={'Square' if dil=='en' else 'مربع'}, Ucgen={'Triangle' if dil=='en' else 'مثلث'}, L1/R1/L2/R2 aynen kalir); yeni bilgi ekleme.
Yalniz JSON: {{"baslik":"en cok 70 harf","aciklama":"2 cumle","bolumler":["..."]}}
{json.dumps({'baslik':v.get('baslik'),'aciklama':str(v.get('aciklama',''))[:400],'bolumler':[b['metin'] for b in v['bolumler']]},ensure_ascii=False)}"""
    r=F.gemini_istek(F.model_sec('text'),{"contents":[{"role":"user","parts":[{"text":p}]}],"generationConfig":{"responseMimeType":"application/json","temperature":.3}}); y=json.loads("".join(x.get("text","") for x in r["candidates"][0]["content"]["parts"]))
    assert len(y['bolumler'])==len(v['bolumler']),'ceviri bolum sayisi tutmadi'; return [str(x) for x in y['bolumler']],y['baslik'],y['aciklama']
def sigdir(f,d):
    """cumleleri videonun suresine oturtur: once hafif hizlandirir, yetmezse sonraki cumleyi biraz geriye kaydirir"""
    n=len(f.B); U=[sure(os.path.join(d,f's{i}.wav')) for i in range(n)]; son=f.TOP-.12
    for taban in (1.,1.08,1.16,1.24,1.32,1.4,1.5):
        SK=[];K=[];t=0.
        for i in range(n):
            b=max(f.S[i],t+.07 if i else 0.); yer=(f.S[i+1] if i+1<n else son)-b-.07; k=max(taban if U[i]>yer else 1.,min(max(1.,U[i]/max(.2,yer)),max(1.22,taban))); SK.append(b);K.append(k);t=b+U[i]/k
        kay=max(x-y for x,y in zip(SK,f.S))
        if t<=son+.02 and kay<=.7: break
    else: raise RuntimeError(f'dublaj sigmadi: kayma {kay:.2f} sn, tasma {t-son:.2f} sn')
    for i,k in enumerate(K):
        if k>1.005: y=os.path.join(d,f's{i}.wav'); h=y[:-4]+'_h.wav'; subprocess.run(['ffmpeg','-y','-loglevel','error','-i',y,'-af',f'atempo={k:.4f}','-c:a','pcm_s16le',h],check=True); os.replace(h,y)
    print('hiz',[round(k,2) for k in K],'kayma',[round(x-y,2) for x,y in zip(SK,f.S)],flush=True); f.SK=SK; f.ses=[_oku(os.path.join(d,f's{i}.wav')) for i in range(n)]
def _oku(y):
    import numpy as np
    w=wave.open(y); return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype('f4')/32768,w.getframerate()
def kur(yol,trses,dilses,cikti):
    """Turkce zaman cizgisi + diger dilin sesi -> ayni uzunlukta karisim (wav)"""
    from oynat import Film
    from seskur import karistir
    f=Film(yol,trses); sigdir(f,dilses); karistir(f,cikti+'.ham.wav'); n=f.N/30
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',cikti+'.ham.wav','-af',f'loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000,asetpts=N/SR/TB,apad,atrim=end_sample={round(n*48000)}','-ar','48000','-ac','2','-c:a','pcm_s16le',cikti],check=True); os.remove(cikti+'.ham.wav'); return cikti
def oku(ad,mt,dil,ses_adi):
    """metinleri o dilde seslendirir -> klasor"""
    import seslendir
    v={'id':f'{ad}-{dil}-dub','dil':dil,'bolumler':[{'metin':m} for m in mt]}; y=os.path.join(KOK,'ses',v['id']+'.json'); os.makedirs(os.path.dirname(y),exist_ok=True); json.dump(v,open(y,'w'),ensure_ascii=False); return seslendir.seslendir(y,ses_adi)
def reklam_wav(dil,ses_adi,cikti,al=None,koy=None):
    """reklamin o dildeki sesi: bir kez uretilir, sonra saklanan kopya kullanilir"""
    if al and al(f'reklam-{dil}.wav',cikti): return cikti
    d=os.path.join(KOK,'ses','reklam')
    kur(os.path.join(KOK,'bolumler','reklam.json'),d,oku('reklam',REK[dil],dil,ses_adi),cikti)
    if koy: koy(cikti,f'reklam-{dil}.wav')
    return cikti
def yap(zip_,dil,ses_adi,cikti,al=None,koy=None):
    d=zip_+'.d'; shutil.rmtree(d,ignore_errors=True); zipfile.ZipFile(zip_).extractall(d); yol=os.path.join(d,'bolum.json'); v=json.load(open(yol)); mt,b,a=metinler(v,dil)
    P=[kur(yol,d,oku(v['id'],mt,dil,ses_adi),cikti+'.1.wav')]
    if json.load(open(os.path.join(d,'ek.json')))['reklam']: P.append(reklam_wav(dil,ses_adi,cikti+'.2.wav',al,koy))
    g=[]; [g.extend(['-i',p]) for p in P]
    subprocess.run(['ffmpeg','-y','-loglevel','error',*g,'-filter_complex',''.join(f'[{i}:a]' for i in range(len(P)))+f'concat=n={len(P)}:v=0:a=1[a]','-map','[a]','-c:a','libmp3lame','-b:a','256k',cikti],check=True)
    [os.remove(p) for p in P]; return b,a,v.get('baslik','')
