"""Bir bolum dosyasini bolum bolum seslendirir: ses/<id>/s0.wav ... (fut10.py'deki ses ayariyla)."""
import json, os, sys, time, wave
KOK=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(KOK))
import fut10 as F
DIL_AD={'tr':'Turkish','en':'English','ar':'Arabic'}
SPIKER="lively, spontaneous live football commentator with a sense of humour, quick pace, big pitch changes, audible smile; {duygu}"
DUYGU={'heyecan':'bursting with excitement, as if the goal is happening right now, voice rising','net':'quick, confident and playful, stressing the button names clearly','gulerek':'amused and teasing, barely holding back a laugh','kahkaha':'cracking up, letting out a short genuine laugh at the end','saskin':'stunned disbelief, voice jumping up','kuru':'dry deadpan humour, tired of it all, a tiny pause before the punchline','gergin':'hushed and tense, building suspense','isyan':'comic outrage, pleading and exasperated','merak':'warm and curious, chatting to the viewer','reklam':'friendly, upbeat and trustworthy'}
def oku(v,i,ses_adi,sade=False):
    """bolumu duygusuyla seslendirir. Tarif sesli okunursa (sure cok uzar) duz okumaya doner."""
    b=v['bolumler'][i]; dil=v.get('dil','tr'); n=len(v['bolumler']); dy=b.get('duygu') or ('reklam' if v['id'].startswith('reklam') else 'heyecan' if i==0 else 'gulerek' if i==n-1 else 'net')
    if not sade:
        m=b['metin']+(' <laugh>' if dy=='kahkaha' else '')
        try:
            pcm,hiz=F.ses_uret(m,ses_adi,dil,SPIKER.format(duygu=DUYGU.get(dy,dy)),v.get('_model','')); sn=len(pcm)/2/hiz; v['_model']=F.SON_MODEL
            if sn<len(b['metin'].split())*.75+4.5: return pcm,hiz
            print('tarif sesli okunmus olabilir',round(sn,1),'sn; duz okunuyor')
        except (KeyError,IndexError,AttributeError) as e: print('duygulu okuma olmadi, duz okunuyor',type(e).__name__)
        except RuntimeError as e:
            if 'Gemini hatasi' not in str(e): raise
            print('duygulu okuma kabul edilmedi, duz okunuyor',str(e)[:160])
    return F.ses_uret(b['metin'],ses_adi,dil,'',v.get('_model',''))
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
        p=[{"text":f"Asagida sirayla {len(v['bolumler'])} {DA} ses kaydi var. Her birinde soyleneni kelimesi kelimesine yaz; duzeltme, tahmin ekleme; gulme ve nefes seslerini yazma. Sayilari rakamla degil YAZIYLA yaz (90 yerine doksan gibi, o dilde); L1, R2 gibi tus adlari aynen kalsin. Yalniz JSON dizi: [\"kayit 1\",...]"}]
        for i in range(len(v['bolumler'])): p.append({"inlineData":{"mimeType":"audio/wav","data":base64.b64encode(open(os.path.join(d,f's{i}.wav'),'rb').read()).decode()}})
        r=F.gemini_istek(F.model_sec('text'),{"contents":[{"role":"user","parts":p}],"generationConfig":{"responseMimeType":"application/json","temperature":0}}); y=json.loads("".join(x.get("text","") for x in r["candidates"][0]["content"]["parts"]))
        if isinstance(y,dict): y=next((q for q in y.values() if isinstance(q,list)),list(y.values()))
        y=[' '.join(map(str,q.values())) if isinstance(q,dict) else str(q) for q in y]; assert len(y)==len(v['bolumler']),f'{len(y)} kayit dondu'; break
      except Exception as e: y=None; print('ses dinleme denemesi',d_+1,type(e).__name__,str(e)[:120]); d_<2 and time.sleep(45)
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
                yeni=False
    if yeni: dinle(v,d,ses_adi,1)
def seslendir(yol, ses_adi="Puck"):
    v=json.load(open(yol)); d=os.path.join(KOK,'ses',v['id']); os.makedirs(d,exist_ok=True)
    for i,b in enumerate(v['bolumler']):
        kelime=len(b['metin'].split())
        for deneme in range(3):
            pcm,hiz=oku(v,i,ses_adi,sade=deneme==2); pcm=F.sessizlik_kirp(pcm); sn=len(pcm)/2/hiz
            if kelime*.22<sn<kelime*.75+2.6: break     # yonerge okuma ya da eksik okuma varsa yeniden
            print('sure supheli',i,round(sn,1),'sn',kelime,'kelime')
        F.wav_yaz(os.path.join(d,f's{i}.wav'),pcm,hiz); print('ses',i,round(sn,2))
    SORUN.clear(); dinle(v,d,ses_adi); return d
if __name__=='__main__':
    for y in sys.argv[1:]: seslendir(y)
