"""3B 'stadyum' videolari: python stadyum_is.py yap [konu]  |  yukle  |  reklam"""
import json,os,subprocess,sys,time
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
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
        k=F.forum_is({'gecmis':gec},True)
        if not k: raise RuntimeError('Forumlarda uygun yeni konu bulunamadi, konuyu sen yazabilirsin: ozel <konu>')
        not_=k['not']
    sys.path.insert(0,S); import yaz,seslendir,uret
    yol=os.path.join(F.CIKTI,'senaryo.json'); v=yaz.yaz(not_,gec,yol); seslendir.seslendir(yol,d.get('ses',F.SES_ADI))
    sd.pop('bekleyen',None); v_=os.path.join(F.CIKTI,'stadyum.mp4'); uret.uret(yol,v_,F.reklam_dosyasi(d.get('ses',F.SES_ADI)))
    kucuk=os.path.join(F.CIKTI,'stadyum_tg.mp4'); subprocess.run(['ffmpeg','-y','-loglevel','error','-i',v_,'-vf','scale=720:-2','-c:v','libx264','-preset','veryfast','-crf','25','-maxrate','4M','-bufsize','8M','-c:a','copy','-movflags','+faststart',kucuk],check=True)
    depo_koy(v_,'video.mp4'); sd['onay']={'dosya':'video.mp4','veri':{k:v.get(k) for k in('baslik','aciklama','etiketler')}}; yaz_(sd)
    F.video_gonder(kucuk,f"TASLAK 3B VIDEO (yuklenmedi)\n{v['baslik']}"); F.mesaj("Begendiysen: ozel onayla\nBegenmediysen: ozel sil\nBaska konu icin: ozel <konu>")
def dene():
    F.fontlari_hazirla(); F.ffmpeg_hazirla(); os.makedirs(F.CIKTI,exist_ok=True); sys.path.insert(0,S); import uret
    uret.uret(os.path.join(S,'bolumler','reklam.json'),os.path.join(F.CIKTI,'dene.mp4'),F.reklam_dosyasi(F.SES_ADI)); print('DENEME TAMAM')
def sirala(konu):
    """ucretsiz gunluk hak bitince: hak yenilenince (Pasifik gece yarisi) bot kendisi yeniden dener, en cok 3 kez"""
    sd=oku(); n=int((sd.get('bekleyen') or {}).get('deneme',0))+1
    if n>3: sd.pop('bekleyen',None); yaz_(sd); F.mesaj('3B video 3 denemede de yapilamadi (Google gunluk hakki dolu). Yarin yeniden yaz: ozel'); return
    la=datetime.now(ZoneInfo('America/Los_Angeles')); z=(la+timedelta(days=1)).replace(hour=0,minute=8,second=0,microsecond=0); sd['bekleyen']={'konu':konu,'sonra':z.timestamp(),'deneme':n}; yaz_(sd)
    F.mesaj(f"Google'in ucretsiz gunluk hakki dolu. 3B videoyu siraya aldim, {z.astimezone(ZoneInfo('Europe/Istanbul')):%d.%m %H:%M} sonrasinda kendim yapacagim. Vazgecersen: ozel sil")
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
if __name__=='__main__':
    m=sys.argv[1] if len(sys.argv)>1 else 'yap'
    konu=' '.join(sys.argv[2:]).strip()
    try: {'yukle':yukle,'dene':dene}.get(m,lambda:yap(konu))()
    except Exception as e:
        if m=='yap' and 'GEMINI_YOGUN' in str(e): print(str(e)[:300]); sirala(konu)
        else: F.mesaj(f'3B video hatasi: {str(e)[:500]}'); raise
