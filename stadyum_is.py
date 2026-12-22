"""3B 'stadyum' videolari: python stadyum_is.py yap [konu]  |  yukle  |  reklam"""
import json,os,subprocess,sys
import fut10 as F
KOK=os.path.dirname(os.path.abspath(__file__)); S=os.path.join(KOK,'stadyum'); DUR=os.path.join(KOK,'stadyum_durum.json'); ETIKET='stadyum'
def oku():
    try: return json.load(open(DUR))
    except Exception: return {}
def yaz_(d): json.dump(d,open(DUR,'w'),ensure_ascii=False,indent=1)
def depo_koy(yol,ad):
    r=F._gh('GET',f'/releases/tags/{ETIKET}')
    if r.status_code==404: r=F._gh('POST','/releases',json={'tag_name':ETIKET,'name':ETIKET,'prerelease':True})
    r.raise_for_status(); rel=r.json()
    for a in rel.get('assets',[]):
        if a['name']==ad: F._gh('DELETE',f"/releases/assets/{a['id']}")
    with open(yol,'rb') as f: F._gh('POST',rel['upload_url'].split('{')[0]+'?name='+ad,data=f,headers={'Content-Type':'video/mp4'}).raise_for_status()
def depo_al(ad,yol):
    rel=F._gh('GET',f'/releases/tags/{ETIKET}').json(); a=next(a for a in rel['assets'] if a['name']==ad)
    r=F._gh('GET',f"/releases/assets/{a['id']}",headers={'Accept':'application/octet-stream'}); r.raise_for_status(); open(yol,'wb').write(r.content)
def yap(konu):
    F.fontlari_hazirla(); F.ffmpeg_hazirla(); os.makedirs(F.CIKTI,exist_ok=True); d=F.durum_oku(); sd=oku(); gec=list(d.get('gecmis') or [])+list(sd.get('gecmis') or [])
    if konu: not_=konu
    else:
        k=F.forum_is({'gecmis':gec})
        if not k: raise RuntimeError('Forumlarda uygun yeni konu bulunamadi, konuyu sen yazabilirsin: ozel <konu>')
        not_=k['not']
    sys.path.insert(0,S); import yaz,seslendir,uret
    yol=os.path.join(F.CIKTI,'senaryo.json'); v=yaz.yaz(not_,gec,yol); seslendir.seslendir(yol,d.get('ses',F.SES_ADI))
    v_=os.path.join(F.CIKTI,'stadyum.mp4'); uret.uret(yol,v_,F.reklam_dosyasi(d.get('ses',F.SES_ADI)))
    kucuk=os.path.join(F.CIKTI,'stadyum_tg.mp4'); subprocess.run(['ffmpeg','-y','-loglevel','error','-i',v_,'-vf','scale=720:-2','-c:v','libx264','-preset','veryfast','-crf','25','-maxrate','4M','-bufsize','8M','-c:a','copy','-movflags','+faststart',kucuk],check=True)
    depo_koy(v_,'video.mp4'); sd['onay']={'dosya':'video.mp4','veri':{k:v.get(k) for k in('baslik','aciklama','etiketler')}}; yaz_(sd)
    F.video_gonder(kucuk,f"TASLAK 3B VIDEO (yuklenmedi)\n{v['baslik']}"); F.mesaj("Begendiysen: ozel onayla\nBegenmediysen: ozel sil\nBaska konu icin: ozel <konu>")
def yukle():
    sd=oku(); o=sd.get('onay')
    if not o: F.mesaj('Onay bekleyen 3B video yok.'); return
    os.makedirs(F.CIKTI,exist_ok=True); y=os.path.join(F.CIKTI,'st_onay.mp4'); d=F.durum_oku()
    if o.get('dal'):   # sohbetten hazirlanan video ayri dalda durur
        subprocess.run(['git','fetch','-q','--depth','1','origin',o['dal']],check=True); open(y,'wb').write(subprocess.run(['git','show','FETCH_HEAD:'+o['dosya']],check=True,capture_output=True).stdout)
    else: depo_al(o['dosya'],y)
    boy=os.path.getsize(y); print('dosya',boy); assert boy>3_000_000,'video dosyasi bozuk'
    vid=F.yt_yukle(y,o['veri'],d.get('gizlilik','public')); sd['onay']=None; sd['gecmis']=(sd.get('gecmis') or [])[-40:]+[o['veri'].get('baslik','')]; sd['son']=vid; yaz_(sd)
    F.mesaj(f"3B video YouTube'a yuklendi:\n{o['veri'].get('baslik','')}\nhttps://youtube.com/shorts/{vid}"); print('YUKLENDI',vid)
def gizle(vid):
    """videoyu silmeden yayindan kaldirir (ozel yapar)"""
    h={'Authorization':'Bearer '+F.yt_token()}; u='https://www.googleapis.com/youtube/v3/videos'
    r=F.requests.put(u,params={'part':'status'},headers=h,json={'id':vid,'status':{'privacyStatus':'private','selfDeclaredMadeForKids':False}},timeout=60); print('gizle',r.status_code,r.text[:400])
    if r.status_code!=200: raise RuntimeError(f'Video gizlenemedi ({r.status_code}): {r.text[:200]}')
    F.mesaj(f'Video yayindan kaldirildi (ozel yapildi): https://youtube.com/shorts/{vid}')
if __name__=='__main__':
    m=sys.argv[1] if len(sys.argv)>1 else 'yap'
    try: yukle() if m=='yukle' else gizle(sys.argv[2]) if m=='gizle' else yap(' '.join(sys.argv[2:]).strip())
    except Exception as e:
        F.mesaj(('Gemini su an yogun ya da gunluk kota dolu. Biraz sonra yeniden yaz: ozel' if 'GEMINI_YOGUN' in str(e) else f'3B video hatasi: {str(e)[:500]}')); raise
