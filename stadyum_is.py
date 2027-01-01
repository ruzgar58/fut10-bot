"""3B 'stadyum' videolari: python stadyum_is.py yap [konu]  |  yukle  |  reklam"""
import json,os,subprocess,sys,time
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
import fut10 as F
KOK=os.path.dirname(os.path.abspath(__file__)); S=os.path.join(KOK,'stadyum'); DUR=os.path.join(KOK,'stadyum_durum.json'); ETIKET='stadyum'
def oku():
    try: return json.load(open(DUR))
    except Exception: return {}
def guncelle(fn):
    """durum dosyasini depodaki SON haliyle birlestirip hemen kaydeder (dakika basi calisan botla cakismasin)"""
    g=lambda *a,**k: subprocess.run(['git','-c','user.name=fut10-bot','-c','user.email=fut10-bot@users.noreply.github.com',*a],cwd=KOK,capture_output=True,text=True,**k)
    if not os.environ.get('GITHUB_ACTIONS'):
        d=oku(); fn(d); json.dump(d,open(DUR,'w'),ensure_ascii=False,indent=1); return d
    for _ in range(5):
        g('fetch','-q','origin','main'); g('reset','-q','--hard','origin/main'); d=oku(); fn(d); json.dump(d,open(DUR,'w'),ensure_ascii=False,indent=1); g('add','stadyum_durum.json')
        if g('diff','--cached','--quiet').returncode==0: return d
        g('commit','-q','-m','stadyum durum')
        if g('push','-q','origin','HEAD:main').returncode==0: return d
        time.sleep(4)
    raise RuntimeError('durum kaydedilemedi')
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
def reklam(d,g):
    """futjeton.net reklami yalnız pazar günü (seri.REKLAM_GUN); digerleri reklamsiz"""
    import seri; print('reklam:',g.weekday() in seri.REKLAM_GUN); return F.reklam_dosyasi(d.get('ses',F.SES_ADI)) if g.weekday() in seri.REKLAM_GUN else None
def baslik_cevir(v):
    """YouTube'a ayni yuklemede verilecek Ingilizce ve Arapca baslik + aciklama; olmazsa video yine cikar"""
    try:
        import ceviri; o={}
        for dil in ('en','ar'):
            if ceviri.var(v['id'],dil): c=ceviri.C[v['id']][dil]; o[dil]={'title':c[0],'description':c[2]+(ceviri.EK[dil] if v['id'].startswith('tek-') else '')}
        if len(o)==2: return o
        p="Asagidaki Turkce EA SPORTS FC 27 YouTube Shorts baslik ve aciklamasini dogal Ingilizceye ve sade Arapcaya cevir; oyuncularin kullandigi terimleri kullan, yeni bilgi ekleme, baslik en cok 80 harf. Yalniz JSON: {\"en\":{\"title\":\"\",\"description\":\"\"},\"ar\":{\"title\":\"\",\"description\":\"\"}}\n"+json.dumps({'baslik':v.get('baslik'),'aciklama':str(v.get('aciklama','')).split('\n\n📅')[0]},ensure_ascii=False)
        r=F.gemini_istek(F.model_sec('text'),{"contents":[{"role":"user","parts":[{"text":p}]}],"generationConfig":{"responseMimeType":"application/json","temperature":.3}}); y=json.loads("".join(x.get("text","") for x in r["candidates"][0]["content"]["parts"]))
        return {k:{'title':str(y[k]['title'])[:95],'description':str(y[k]['description'])[:1500]} for k in ('en','ar')}
    except Exception as e: print('baslik cevirisi atlandi:',str(e)[:150]); return None
def dub_hazirla(yol,gun,rk):
    """Turkce zaman cizgisini saklar ve ek dil seslerini (Ingilizce, Arapca) ayri is olarak siraya koyar"""
    try:
        import dublaj; ad=f"dub-{gun}-{json.load(open(yol))['id']}.zip"; z=os.path.join(F.CIKTI,ad); dublaj.paket(yol,z,rk); depo_koy(z,ad); return ad
    except Exception as e: print('dublaj paketi:',str(e)[:200])
def dub_sirala(x,ad,sonra=0):
    if ad: x.setdefault('planli',[]).append({'islem':'dublaj','konu':ad,'sonra':sonra or time.time()+7200})
def dublaj_is(ad):
    """tek video, uc ses: videoyla ayni uzunlukta Ingilizce ve Arapca ses dosyalarini yapip Telegram'a yollar"""
    F.fontlari_hazirla(); F.ffmpeg_hazirla(); os.makedirs(F.CIKTI,exist_ok=True); sys.path.insert(0,S); import dublaj; d=F.durum_oku(); ad,_,kalan=ad.partition(':'); z=os.path.join(F.CIKTI,ad); depo_al(ad,z); gun=ad[4:14]
    def al(a,y):
        try: depo_al(a,y); return True
        except Exception: return False
    for dil in (kalan or 'en,ar').split(','):
        isim={'en':'INGILIZCE','ar':'ARAPCA'}[dil]; y=os.path.join(F.CIKTI,f'{gun}-{isim.lower()}.mp3')
        try: b,a,tr=dublaj.yap(z,dil,d.get('ses',F.SES_ADI),y,al,depo_koy)
        except Exception as e:
            if 'GEMINI_YOGUN' not in str(e): raise
            if (datetime.now()-datetime.strptime(gun,'%Y-%m-%d')).days>3: F.mesaj(f'{gun} videosunun {isim} sesi yapilamadi, ses hakki yetmiyor.'); return
            la=datetime.now(ZoneInfo('America/Los_Angeles')); t=(la+timedelta(days=1)).replace(hour=2,minute=30,second=0,microsecond=0); k=ad+':'+('en,ar' if dil=='en' else 'ar') if not kalan else ad+':'+kalan[kalan.index(dil):]
            guncelle(lambda x:dub_sirala(x,k,t.timestamp())); print('ses hakki dolu, yarin denenecek'); return
        F.belge_gonder(y,f"{isim} SES | {gun[8:]}.{gun[5:7]} videosu\n{tr}\n\nBaslik: {b}\n\nAciklama: {a}"[:1000])
    try: rel=F._gh('GET',f'/releases/tags/{ETIKET}').json(); [F._gh('DELETE',f"/releases/assets/{q['id']}") for q in rel['assets'] if q['name']==ad]
    except Exception as e: print('temizlik:',e)
def olc(g=None):
    """Ölçümü hazırlama gününe kaydet, ileri tarihli seri için de bugünü kullan."""
    import xml.etree.ElementTree as ET
    from stadyum import olcum
    sd = oku()
    yayinlar = sd.get('yayinlar') or {}
    kanal = sd.get('kanal')
    gun = olcum._simdi().date()
    def olculdu(d):
        takip = d.get('abone_takip') or {}
        return takip.get('kanal') == kanal and takip.get('son', '') >= gun.isoformat()
    if not kanal or olculdu(sd):
        return yayinlar
    rss = {}
    try:
        cevap = F.requests.get('https://www.youtube.com/feeds/videos.xml',
                               params={'channel_id': kanal}, timeout=12)
        cevap.raise_for_status()
        for e in ET.fromstring(cevap.content).findall('{*}entry'):
            vid = e.findtext('{*}videoId')
            n = e.find('.//{*}statistics')
            if vid and n is not None and n.get('views', '').isdigit():
                rss[vid] = (int(n.get('views')), e.findtext('{*}title', ''))
    except Exception:
        print('YouTube RSS alınamadı, veri API’si deneniyor.')
    try:
        patch, rapor = olcum.guncel(sd, gun, rss, ozel=True)
        if not patch:
            return yayinlar
        yazildi = False
        def koy(x):
            nonlocal yazildi
            # guncelle, eşzamanlı bir push sonrasında bu işlemi tekrar çağırabilir.
            yazildi = False
            if x.get('kanal') != kanal or olculdu(x):
                return
            for vid, yeni in patch['yayinlar'].items():
                kayit = (x.get('yayinlar') or {}).get(vid)
                if kayit is None:
                    continue
                eski = yayinlar[vid]
                for alan in ('izl', 'begeni', 'yorum', 'ertesi'):
                    if kayit.get(alan) != eski.get(alan) or yeni.get(alan) == eski.get(alan):
                        continue
                    if alan in yeni:
                        kayit[alan] = yeni[alan]
                    else:
                        kayit.pop(alan, None)
            x['abone_takip'] = patch['abone_takip']
            yazildi = True
        yayinlar = guncelle(koy).get('yayinlar') or {}
        if yazildi and rapor:
            F.mesaj(rapor, gizli=True)
    except Exception:
        print('Ölçüm kaydı veya haftalık bildirim tamamlanamadı.')
    return yayinlar
_KALITE={}
def kalite_raporu(uret):
    ses=getattr(uret,'SON_SENKRON',None)
    return {**_KALITE,**(ses if isinstance(ses,dict) else {})}

def cizim_oncesi(yol):
    """gercek ses surelerine gore son kez denetler"""
    import kontrol,seslendir,kalite
    from oynat import Film
    _KALITE.clear()
    film=Film(yol)
    h=kontrol.senaryo(yol,film)
    _KALITE.update(film.kalite)
    print('Sahne ölçümleri',_KALITE,flush=True)
    print('sahne denetimi:',h or 'temiz')
    engel=kalite.icerik(film.v)+kalite.aksiyon(film)+kalite.mekanik_kontrol(film)
    if engel:
        raise RuntimeError('İçerik/aksiyon denetimi başarısız: ' + ' | '.join(engel[:5]))
    if film.kalite.get('fizik_hata') or film.kalite.get('mekanik_temas_hata'):
        raise RuntimeError('Fizik denetimi başarısız: ' + ' | '.join(h[:5]))
    return h + list(seslendir.SORUN)
def cizim_sonrasi(mp4,v,h):
    """bitmis videoyu olcer ve gozle denetler; donen liste bossa kendiliginden yuklenebilir"""
    import kontrol
    h=h+kontrol.video(mp4); g=kontrol.goz(mp4,v)
    if g is None:
        g=['Görsel denetim tamamlanamadı, elle kontrol gerekli.']
    elif g:
        tekrar=kontrol.goz(mp4,v)
        if tekrar is not None: g=tekrar
    h=h+(g or []); print('KALITE:',h or 'temiz'); return h
def uyar(h): return 'KONTROLDE TAKILDI, sen onaylamadan yuklenmeyecek:\n- '+'\n- '.join(h[:5])+'\n\nVideoya bak. Sorun yoksa: ozel onayla\nIstemiyorsan: ozel sil'
def numarala(v,sd):
    """dizi rozeti: TEK HAREKET / BOLUM n (izleyen sonrakini beklesin)"""
    if v['id'].startswith('tek-'):
        v['bitiris_kamera']=True
        v['seri']={'ad':'TEK HAREKET','no':len({k for k in sd.get('konular') or [] if k.startswith('tek-') and k!=v['id']})+1}
    y=os.path.join(F.CIKTI,'senaryo.json')
    with open(y,'w',encoding='utf-8') as dosya: json.dump(v,dosya,ensure_ascii=False,indent=1)
    return y
def yukselen():
    try:
        import kesif; k=dict(oku().get('kanal_kimlik') or {}); n=len(k); L=kesif.tara(k)
        if len(k)>n: guncelle(lambda x:x.update(kanal_kimlik=k))
        return L
    except Exception as e: print('kesif atlandi:',str(e)[:150]); return []
def sorular():
    """Turk FC kanallarinin ve kendi videolarimizin altindaki gercek oyuncu sorulari (izin yoksa bos doner)"""
    an=os.environ.get('YT_API_KEY','').strip()
    if not an: print('YT_API_KEY yok, yorumlar okunmadi'); return []
    try:
        import kesif; k=dict(oku().get('kanal_kimlik') or {}); V=[]
        for h in kesif.TR_KANAL:
            i=kesif.kimlik(h,k)
            if i: V+=[q['id'] for q in kesif.coz(F.requests.get('https://www.youtube.com/feeds/videos.xml',params={'channel_id':i},timeout=30).text,h,datetime.now(ZoneInfo('UTC')),fut=True)[:4]]
        return kesif.yorum_sorulari(an,list(oku().get('yayinlar') or {})[-4:]+V)
    except Exception as e: print('sorular atlandi:',str(e)[:150]); return []
def fikir():
    sys.path.insert(0,S); import kesif; F.mesaj(kesif.rapor(yukselen()))
def yap(konu):
    F.fontlari_hazirla(); F.ffmpeg_hazirla(); os.makedirs(F.CIKTI,exist_ok=True); d=F.durum_oku(); sd=oku(); gec=list(d.get('gecmis') or [])+list(sd.get('gecmis') or []); sys.path.insert(0,S); import yaz,seslendir,uret,seri
    gun=None; oy=[]; kr={}; et='FORUM SORUSU'; tur=''; hz=None
    otomatik=konu.startswith(('seri:oto:', 'seri:arama:'))
    kaynak=''
    yol=os.path.join(F.CIKTI,'senaryo.json')
    if otomatik:
        import program
        gun=konu.split(':')[2]
        g=datetime.strptime(gun,'%Y-%m-%d').date()
        yayin=olc(g)
        from stadyum import olcum
        simdi = olcum._simdi().date()
        olcum_gunu = min(g, simdi)
        oranlar = olcum.tutma(sd.get('kanal'), yayin, olcum_gunu) if konu.startswith('seri:oto:') else {}
        model = seri.performans.hesapla(olcum_gunu, yayin, oranlar)
        plan = 'arama' if konu.startswith('seri:arama:') else None
        v,tur,kn,kaynak=program.hazirla(g,sd,gec,yol,yukselen,sorular,plan=plan,model=model)
        et=seri.AD[tur]
        yarin_tur = seri.bugun_tur(g+timedelta(days=1), model=model, ek=[(g, tur)],
                                  kullanilan=[*(sd.get('konular') or []), kn])
        v['yarin']=program.yarin(g,d.get('saat',19),yarin_tur)
        if kn=='karar-erken-pas':
            v['yarin']=f"YARIN {d.get('saat',19):02d}.00 • PASIN ZAMANI"
        yol=numarala(v,sd)
        print('SERI',tur,kaynak)
    elif konu.startswith('seri:'):      # açıkça istenen seri
        _,tur,gun=konu.split(':'); g=datetime.strptime(gun,'%Y-%m-%d').date(); yayin=olc(g); tur=tur if tur in seri.AD else seri.bugun_tur(g,yayin)
        not_,oy,tur,kn=seri.arastir(tur,g,gec,sd.get('konular') or [],yukselen(),sorular() if tur=='soru' else None); et=seri.AD[tur]; kr=seri.kart_resimleri(oy); print('SERI',tur,kn,list(kr)); gd=[o['gercek'] for o in oy if o.get('gercek')]; not_+='\nKARTIN FUT.GG\'DEKI GERCEK DEGERLERI (kartla ilgili sayi soyleyeceksen YALNIZ bunlari kullan, baska deger yazma):\n'+'\n'.join('- '+x for x in gd) if gd else ''
        hz=next((k for k in seri.HAZIR.get(tur,[]) if k not in (sd.get('konular') or [])),None)
        if tur in seri.KARTLI and not kr: raise RuntimeError('kart gorseli hazirlanamadi')
    elif konu: not_=konu
    else:
        k=F.forum_is({'gecmis':gec},True)
        if not k: raise RuntimeError('Forumlarda uygun yeni konu bulunamadi, konuyu sen yazabilirsin: ozel <konu>')
        not_=k['not']
    if not otomatik and hz: yol=os.path.join(S,'bolumler',hz+'.json'); v=json.load(open(yol)); kn=hz; print('hazir sahne:',hz); yol=numarala(v,sd)
    elif not otomatik:
        try: v=yaz.yaz(not_,gec,yol,kr,oy,et,tur)
        except RuntimeError as e:      # yazilan sahne denetimden gecmediyse elle yazilmis hazir sahneye gec
            hz=next((k for k in seri.TEK if k not in (sd.get('konular') or [])),None) if gun and 'denetim' in str(e) else None
            if not hz: raise
            print('yedek hazir sahne:',hz,'|',e); tur='tek'; et=seri.AD[tur]; kn=hz; v=json.load(open(os.path.join(S,'bolumler',hz+'.json'))); yol=numarala(v,sd)
    if gun:
        import sinyal
        if not sinyal.yayin_uygun(v):
            raise RuntimeError('FUT kapsamı dışında bir konu engellendi.')
    seslendir.seslendir(yol,d.get('ses',F.SES_ADI)); sorun=cizim_oncesi(yol)
    if gun:
        if not otomatik:
            yarin_tur = seri.bugun_tur(g+timedelta(days=1), yayin, ek=[(g, tur)],
                                      kullanilan=[*(sd.get('konular') or []), kn])
        sonraki='Aynı atakta doğru pas zamanı' if kn=='karar-erken-pas' else seri.AD[yarin_tur]
        v['aciklama']=str(v.get('aciklama',''))+f"\n\n📅 Seri: {et}\n▶️ Yarın: {sonraki}. Her gün {d.get('saat',19):02d}.00."
    v_=os.path.join(F.CIKTI,'stadyum.mp4'); rk=reklam(d,g) if gun else None; uret.uret(yol,v_,rk); sorun=cizim_sonrasi(v_,v,sorun); v['diller']=baslik_cevir(v)
    import kontrol
    if kontrol.kaynak_adi(v['diller']): v['diller']=None
    kucuk=os.path.join(F.CIKTI,'stadyum_tg.mp4'); subprocess.run(['ffmpeg','-y','-loglevel','error','-i',v_,'-vf','scale=1080:-2:flags=lanczos','-c:v','libx264','-preset','medium','-crf','20','-maxrate','12M','-bufsize','24M','-c:a','copy','-movflags','+faststart',kucuk],check=True)
    uret.senkron(yol,kucuk)
    ad='seri.mp4' if gun else 'video.mp4'; yuva='seri_onay' if gun else 'onay'; depo_koy(v_,ad); veri={k:v.get(k) for k in('baslik','aciklama','etiketler','diller')}
    if gun: veri['_tanitim']=bool(rk)
    kalite=kalite_raporu(uret)
    def koy(x): x[yuva]={'dosya':ad,'kalite':kalite,'veri':veri,**({'gun':gun,'tur':tur} if gun else {}),**({'bekle':sorun[:5]} if sorun else {})}; x['konular']=((x.get('konular') or [])+([kn] if gun else []))[-220:]; x.pop('bekleyen',None)
    guncelle(koy)
    if gun:
        saat=d.get('saat',19); oto=not d.get('taslak_mod'); F.video_gonder(kucuk,f"{et} | {gun[8:]}.{gun[5:7]} videosu (henuz yuklenmedi)\n{v['baslik']}" + (f"\nKonu seçimi · {kaynak}" if kaynak else ''))
        F.mesaj(uyar(sorun) if sorun else (f"Kontroller temiz. Bu video {gun[8:]}.{gun[5:7]} saat {saat}:00'da kendiliginden yuklenecek.\nHemen yukle: ozel onayla\nYuklenmesin: ozel sil" if oto else "Yuklemek icin: ozel onayla\nYuklenmesin: ozel sil"))
    else: F.video_gonder(kucuk,f"TASLAK 3B VIDEO (yuklenmedi)\n{v['baslik']}"); F.mesaj("Begendiysen: ozel onayla\nBegenmediysen: ozel sil\nBaska konu icin: ozel <konu>")
def hazir(konu):
    """elle yazilmis hazir bolum: <id>:<gun>:<saat> -> seslendir, ciz, taslagi gonder, o gun o saatte yayinla"""
    ad,gun,saat,dil=(konu.split(':')+['tr'])[:4]; F.fontlari_hazirla(); F.ffmpeg_hazirla(); os.makedirs(F.CIKTI,exist_ok=True); d=F.durum_oku(); sys.path.insert(0,S); import seslendir,uret,ceviri
    if dil=='tr': yol=os.path.join(S,'bolumler',ad+'.json'); v=json.load(open(yol))
    else: yol=os.path.join(F.CIKTI,f'{ad}-{dil}.json'); v=ceviri.bolum(ad,dil,yol)
    seslendir.seslendir(yol,d.get('ses',F.SES_ADI)); sorun=cizim_oncesi(yol); v_=os.path.join(F.CIKTI,'hazir.mp4'); rk=None; uret.uret(yol,v_,rk); sorun=cizim_sonrasi(v_,v,sorun)
    if dil=='tr': v['diller']=baslik_cevir(v)
    kucuk=os.path.join(F.CIKTI,'hazir_tg.mp4'); subprocess.run(['ffmpeg','-y','-loglevel','error','-i',v_,'-vf','scale=1080:-2:flags=lanczos','-c:v','libx264','-preset','medium','-crf','20','-maxrate','12M','-bufsize','24M','-c:a','copy','-movflags','+faststart',kucuk],check=True)
    uret.senkron(yol,kucuk)
    if dil!='tr': dil_ver(v,v_,kucuk,gun,int(saat),dil); return
    depo_koy(v_,ad+'.mp4')
    import seri; tur_=next((t for t,L in seri.HAZIR.items() if ad in L),'komik')
    def koy(x): x['konular']=[k for k in x.get('konular') or [] if k!=ad]+[ad]; x.update(ek_onay={'dosya':ad+'.mp4','kalite':kalite_raporu(uret),'tur':tur_,'veri':{k:v.get(k) for k in('baslik','aciklama','etiketler','diller')},'gun_saat':f'{gun} {int(saat):02d}',**({'bekle':sorun[:5]} if sorun else {})})
    guncelle(koy)
    F.video_gonder(kucuk,f"EK VIDEO | {gun[8:]}.{gun[5:7]} saat {saat}:00 (henuz yuklenmedi)\n{v['baslik']}"); F.mesaj(uyar(sorun).replace('ozel onayla','ek onayla').replace('ozel sil','ek sil') if sorun else f"Bu video {gun[8:]}.{gun[5:7]} saat {saat}:00'da kendiliginden yuklenecek.\nYuklenmesin: ek sil")
def dil_ver(v,v_,kucuk,gun,saat,dil):
    """kanali bagliysa o kanala zamanli yukler; bagli degilse videoyu yazilariyla birlikte Telegram'a yollar"""
    adi={'en':'INGILIZCE','ar':'ARAPCA'}[dil]; veri={k:v.get(k) for k in('baslik','aciklama','etiketler')}; veri['dil']=dil
    if F.yt_izin(dil):
        z=datetime.now(ZoneInfo('Europe/Istanbul')); t=datetime.strptime(f'{gun} {saat}','%Y-%m-%d %H').replace(tzinfo=z.tzinfo)
        while t<z+timedelta(minutes=30): t+=timedelta(days=1)
        depo_koy(v_,dil+'.mp4'); guncelle(lambda x:x.update({dil+'_onay':{'dosya':dil+'.mp4','veri':veri,'gun_saat':f'{t:%Y-%m-%d %H}'}}))
        F.video_gonder(kucuk,f"{adi} VIDEO (henuz yuklenmedi)\n{v['baslik']}"); F.mesaj(f"Bu video {t:%d.%m} saat {t:%H}:00'da {adi} kanala kendiliginden yuklenecek.\nYuklenmesin: ek sil {dil}")
    else: F.video_gonder(v_ if os.path.getsize(v_)<45_000_000 else kucuk,f"{adi} VIDEO\n{v['baslik']}"); F.mesaj(f"{adi} kanal henuz bagli degil, video yuklenmedi.\n\nBaslik:\n{v['baslik']}\n\nAciklama:\n{v['aciklama']}")
def seri_bos(x,konu):
    g=konu.split(':')[2]; x.pop('bekleyen',None)
    if g==datetime.now(ZoneInfo('Europe/Istanbul')).strftime('%Y-%m-%d'): x['seri_bos']=g
def ornek(konu):
    """Kayıtlı anlatıcı ve mevcut sahneyle tek seferlik özel Telegram önizlemesi."""
    if konu!='karar-ikiye-bir':
        raise ValueError('Bilinmeyen örnek')
    sys.path.insert(0,S)
    import seslendir,uret
    d=F.durum_oku()
    F.fontlari_hazirla()
    F.ffmpeg_hazirla()
    os.makedirs(F.CIKTI,exist_ok=True)
    yol=os.path.join(S,'bolumler',konu+'.json')
    with open(yol,encoding='utf-8') as dosya:
        v=json.load(dosya)
    seslendir.seslendir(yol,d.get('ses',F.SES_ADI))
    sorun=cizim_oncesi(yol)
    video=os.path.join(F.CIKTI,'ornek.mp4')
    # Özel önizleme, Telegram teslim boyutunda çizilir. Asıl yayın 1440x2560 kalır.
    eski=os.environ.get('OLCEK')
    try:
        os.environ['OLCEK']='1'
        uret.uret(yol,video)
    finally:
        if eski is None: os.environ.pop('OLCEK',None)
        else: os.environ['OLCEK']=eski
    sorun=cizim_sonrasi(video,v,sorun)
    kucuk=os.path.join(F.CIKTI,'ornek_tg.mp4')
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',video,'-vf','scale=1080:-2:flags=lanczos',
                    '-c:v','libx264','-crf','19','-maxrate','12M','-bufsize','24M','-c:a','copy',
                    '-movflags','+faststart',kucuk],check=True)
    # Telegram'a gidecek yeniden kodlanmış kopyayı da ses kaydıyla eşleştir.
    uret.senkron(yol,kucuk)
    rapor=kalite_raporu(uret)
    baslik="Fut10 • İkiye bir • PlayStation\nSol analogla stoperi çek, ✕ ile pas ver, ○ ile bitir.\nÖzel önizleme. YouTube yayınına eklenmedi."
    if 'ses_ms' in rapor:
        baslik+=f"\nEn yüksek ses kayması {rapor['ses_ms']:.1f} ms."
    if sorun: baslik+="\nKontrol uyarısı · "+' / '.join(sorun[:3])
    if not F.video_gonder(kucuk,baslik):
        raise RuntimeError("Telegram örneği teslim almadı.")
    print('Örnek Telegram’a teslim edildi.',flush=True)

def dene(konu=''):
    if konu.startswith('kart:'):
        F.fontlari_hazirla(); os.makedirs(F.CIKTI,exist_ok=True)
        for k in konu[5:].split(';'): a,b,c=k.split('/'); print('KART',a,b,c,'->',F.futgg_kart(a,b,c),'|',(F.FUTGG_VERI.get(a) or {}).get('yazi'))
        return
    sys.path.insert(0,S)
    if konu=='kaynak':
        import kesif; print(kesif.rapor(yukselen(),25)); return
    if konu=='yorum':      # Turk FC kanallarinin yorumlarinda sorulan sorular
        for q in sorular(): print('SORU',q)
        return
    if konu=='kota':      # hangi ses motorunda bugun hak kaldi (motor basina 1 kisa istek) + kendi kanalimizin rakamlari
        for m in [q for q in F.gemini_modeller() if 'tts' in q]:
            r=F.requests.post(f'{F.GAPI}/models/{m}:generateContent',json={'contents':[{'role':'user','parts':[{'text':'Tamam.'}]}],'generationConfig':{'responseModalities':['AUDIO'],'speechConfig':{'voiceConfig':{'prebuiltVoiceConfig':{'voiceName':'Puck'}}}}},headers={'x-goog-api-key':F.GEMINI_KEY},timeout=90); print('KOTA',m,r.status_code,[v.get('quotaId') for x in (r.json().get('error',{}).get('details') or []) for v in x.get('violations',[])] if r.status_code!=200 else 'VAR')
        import re; i=oku().get('kanal'); t=F.requests.get('https://www.youtube.com/feeds/videos.xml',params={'channel_id':i},timeout=30).text
        for e in t.split('<entry>')[1:]: print('BIZ',re.search(r'views="(\d+)"',e).group(1),re.search(r'starRating count="(\d+)"',e).group(1),re.search(r'<published>(.{16})',e).group(1),re.search(r'<yt:videoId>(.*?)<',e).group(1),re.search(r'<title>(.*?)</title>',e).group(1))
        return
    if konu.startswith('duy:'):      # ses kaydini yaziya doker: duy:ses-Puck.wav
        import base64; os.makedirs(F.CIKTI,exist_ok=True); w=os.path.join(F.CIKTI,'d.wav'); depo_al(konu[4:],w)
        r=F.gemini_istek(F.model_sec('text'),{"contents":[{"role":"user","parts":[{"text":"Bu Turkce kayitta konusulani kelimesi kelimesine yaz; sayilari rakamla degil duydugun gibi YAZIYLA yaz (or. ellinci mi elli birinci mi, dikkatle dinle). Sonra ayri satirda cizirti, kesilme, yanlis okuma varsa saniyesiyle belirt; yoksa SORUN YOK yaz."},{"inlineData":{"mimeType":"audio/wav","data":base64.b64encode(open(w,'rb').read()).decode()}}]}],"generationConfig":{"temperature":0}}); print('DUYULAN:'," / ".join("".join(x.get("text","") for x in r["candidates"][0]["content"]["parts"]).split('\n'))); return
    if konu.startswith('duyv:'):      # hazir videonun bir parcasini 3 kez yaziya doker: duyv:<dosya.mp4>:<bas>:<sure>
        import base64; _,ad,bs,sr=konu.split(':'); os.makedirs(F.CIKTI,exist_ok=True); F.ffmpeg_hazirla(); m=os.path.join(F.CIKTI,'dv.mp4'); w=os.path.join(F.CIKTI,'dv.wav'); depo_al(ad,m)
        subprocess.run(['ffmpeg','-y','-loglevel','error','-ss',bs,'-t',sr,'-i',m,'-vn','-ac','1','-ar','24000',w],check=True)
        for n in range(3):
            try:
                r=F.gemini_istek(F.model_sec('text')[n:]+F.model_sec('text')[:n],{"contents":[{"role":"user","parts":[{"text":"Bu Turkce kayitta konusulani harfi harfine, sayilari rakamla degil duydugun gibi YAZIYLA yaz. Ozellikle 'yirmi' kelimesinden sonraki rakami heceleyerek dinle: dort mu, yedi mi, alti mi? Tahmin etme, yalniz duydugunu yaz."},{"inlineData":{"mimeType":"audio/wav","data":base64.b64encode(open(w,'rb').read()).decode()}}]}],"generationConfig":{"temperature":0}}); print('DUYV',"".join(x.get("text","") for x in r["candidates"][0]["content"]["parts"]).replace(chr(10),' '))
            except Exception as e: print('DUYV hata',str(e)[:120])
        return
    if konu.startswith('ham:'):      # kanallarin BUTUN son videolari, suzgecsiz: ham:<kanal,kanal>
        import kesif; kesif.KANAL=list(dict.fromkeys(kesif.KANAL+konu[4:].split(','))); L=[]; z=datetime.now(ZoneInfo('UTC'))
        for h in kesif.KANAL:
            try:
                i=kesif.kimlik(h,{}); q=kesif.coz(F.requests.get('https://www.youtube.com/feeds/videos.xml',params={'channel_id':i},timeout=30).text,h,z) if i else []; m=sorted(x['izl'] for x in q)[len(q)//2] if q else 0; print('KANAL',h,len(q),m)
                for x in q: x['k']=round(x['izl']/max(m,1),1)
                L+=q
            except Exception as e: print('KANAL',h,str(e)[:80])
        for x in sorted(L,key=lambda x:-x['izl']): print('HAM',x['izl'],x['k'],round(x['gun']),x['kanal'],'|',x['baslik'][:110])
        return
    if konu.startswith('sesler:'):      # ses secimi: butun metin tek istekte, her sahne ayri dosya. sesler:tek-top-cekme,tek-panenka:Charon
        os.makedirs(F.CIKTI,exist_ok=True); import seslendir; _,A,s_,*M=konu.split(':'); seslendir.MODEL=M[0] if M else seslendir.MODEL
        for ad in A.split(','):
            v=json.load(open(os.path.join(S,'bolumler',ad+'.json'))); T=seslendir.toplu(v,s_); print('SES',ad,F.SON_MODEL,[round(len(p)/2/T[1],2) for p in T[0]] if T else 'AYRILAMADI')
            if T: w=os.path.join(F.CIKTI,'ses-'+ad+'.wav'); F.wav_yaz(w,F.sessizlik(.32,T[1]).join(T[0]),T[1]); depo_koy(w,'ses-'+ad+'.wav')
        return
    if konu.startswith('ses:'):      # spiker denemesi: ses:tek-top-cekme:Puck,Fenrir
        import seslendir; os.makedirs(F.CIKTI,exist_ok=True); _,ad,L,*M=konu.split(':'); y_=os.path.join(S,'bolumler',ad+'.json'); v=json.load(open(y_ if os.path.exists(y_) else os.path.join(S,'metin',ad+'.json'))); v['_model']=M[0] if M else ''; v['bolumler']=[v['bolumler'][int(M[1])]] if len(M)>1 else v['bolumler']   # ses:<sahne>:<ses>:<motor>:<tek cumle no>
        for s_ in L.split(','):
            p=b''; hz=24000
            for i in range(len(v['bolumler'])): q,hz=seslendir.oku(v,i,s_); q=F.sessizlik_kirp(q); print('SES',F.SON_MODEL,s_,i,round(len(q)/2/hz,2),'sn',v['bolumler'][i]['metin']); p+=q+F.sessizlik(.3,hz)
            w=os.path.join(F.CIKTI,f'ses-{s_}.wav'); F.wav_yaz(w,p,hz); depo_koy(w,f'ses-{s_}.wav')
        dene(f'duy:ses-{s_}.wav'); return
    F.fontlari_hazirla(); F.ffmpeg_hazirla(); os.makedirs(F.CIKTI,exist_ok=True); import uret
    if konu.startswith('video:'):      # sohbette gosterilecek deneme: video:<sahne>[:ses motoru]  (hicbir siraya girmez, yuklenmez)
        import seslendir; _,ad,*M=konu.split(':'); y=os.path.join(F.CIKTI,'senaryo.json'); v=json.load(open(os.path.join(S,'bolumler',ad+'.json')))
        if M: v['_model']=M[0]
        json.dump(v,open(y,'w'),ensure_ascii=False,indent=1); seslendir.seslendir(y,F.durum_oku().get('ses',F.SES_ADI)); h=cizim_oncesi(y); o=os.path.join(F.CIKTI,'dene.mp4'); uret.uret(y,o); cizim_sonrasi(o,v,h); depo_koy(o,'deneme.mp4'); print('DENEME TAMAM',v['baslik']); return
    if konu.startswith('dinle:'):      # yuklenecek videonun sesini yaziya doker: dinle:seri.mp4
        import base64; a=konu.split(':')[1]; m=os.path.join(F.CIKTI,'d.mp4'); w=os.path.join(F.CIKTI,'d.wav'); depo_al(a,m); subprocess.run(['ffmpeg','-y','-loglevel','error','-i',m,'-ac','1','-ar','16000',w],check=True)
        r=F.gemini_istek(F.model_sec('text'),{"contents":[{"role":"user","parts":[{"text":"Bu Turkce videoda konusulani kelimesi kelimesine yaz. Sonra ayri satirda konusmada cizirti, kesilme, yanlis okuma varsa saniyesiyle belirt; yoksa SORUN YOK yaz."},{"inlineData":{"mimeType":"audio/wav","data":base64.b64encode(open(w,'rb').read()).decode()}}]}],"generationConfig":{"temperature":0}}); print('DUYULAN:',"".join(x.get("text","") for x in r["candidates"][0]["content"]["parts"])); return
    if konu.startswith('dil:'):
        import ceviri; _,ad,dil=konu.split(':'); y=os.path.join(F.CIKTI,'dene.json'); v=ceviri.bolum(ad,dil,y); uret.uret(y,os.path.join(F.CIKTI,'dene.mp4')); print('DENEME TAMAM',v['baslik']); return
    uret.uret(os.path.join(S,'bolumler','reklam.json'),os.path.join(F.CIKTI,'dene.mp4'),F.reklam_dosyasi(F.SES_ADI)); print('DENEME TAMAM')
def sirala(konu):
    """ucretsiz gunluk hak bitince: hak yenilenince (Pasifik gece yarisi) bot kendisi yeniden dener, en cok 3 kez"""
    n=int((oku().get('bekleyen') or {}).get('deneme',0))+1
    if konu.startswith('seri:'): guncelle(lambda x:seri_bos(x,konu)); print('seri: hak dolu, bugun eski tarz video cikar'); return
    if n>3: guncelle(lambda x:x.pop('bekleyen',None)); F.mesaj('3B video 3 denemede de yapilamadi (Google gunluk hakki dolu). Yarin yeniden yaz: ozel'); return
    la=datetime.now(ZoneInfo('America/Los_Angeles')); z=(la+timedelta(days=1)).replace(hour=0,minute=8,second=0,microsecond=0); guncelle(lambda x:x.update(bekleyen={'konu':konu,'sonra':z.timestamp(),'deneme':n}))
    F.mesaj(f"Google'in ucretsiz gunluk hakki dolu. 3B videoyu siraya aldim, {z.astimezone(ZoneInfo('Europe/Istanbul')):%d.%m %H:%M} sonrasinda kendim yapacagim. Vazgecersen: ozel sil")
def yukle(yuva):
    sd=oku(); yuva=yuva if yuva in('onay','seri_onay','ek_onay','ek2_onay','en_onay','ar_onay') else 'onay' if sd.get('onay') else 'seri_onay'; o=sd.get(yuva)
    if not o: F.mesaj('Onay bekleyen 3B video yok.'); return
    os.makedirs(F.CIKTI,exist_ok=True); y=os.path.join(F.CIKTI,'st_onay.mp4'); d=F.durum_oku()
    if o.get('dal'):   # sohbetten hazirlanan video ayri dalda durur
        subprocess.run(['git','fetch','-q','--depth','1','origin',o['dal']],check=True); open(y,'wb').write(subprocess.run(['git','show','FETCH_HEAD:'+o['dosya']],check=True,capture_output=True).stdout)
    else: depo_al(o['dosya'],y)
    boy=os.path.getsize(y); print('dosya',boy); assert boy>3_000_000,'video dosyasi bozuk'
    b=o['veri'].get('baslik','')
    if b in (sd.get('gecmis') or []): guncelle(lambda x:x.update({yuva:None})); F.mesaj('Bu video zaten yuklenmis, ikinci kez yuklemedim: '+b); return
    vid=F.yt_yukle(y,o['veri'],d.get('gizlilik','public')); print('YUKLENDI',vid)
    zaman = datetime.now(ZoneInfo('Europe/Istanbul'))
    def bit(x): x[yuva]=None; x['gecmis']=(x.get('gecmis') or [])[-40:]+[b]; x['son']=vid; x['yayin_gun']=o.get('gun') or x.get('yayin_gun'); x['kanal']=F.SON_KANAL or x.get('kanal'); Y=x.setdefault('yayinlar',{}); Y[vid]={'kalite':o.get('kalite',{}),'tur':o.get('tur') or ('komik' if yuva in('ek_onay','ek2_onay') else 'ozel'),'baslik':b,'gun':zaman.date().isoformat(),'yayin_zamani':zaman.isoformat(),'izl':0}; x['yayinlar']=dict(list(Y.items())[-80:])
    guncelle(bit); F.mesaj(f"3B video YouTube'a yuklendi:\n{b}\nhttps://youtube.com/shorts/{vid}")
if __name__=='__main__':
    m=sys.argv[1] if len(sys.argv)>1 else 'yap'
    konu=' '.join(sys.argv[2:]).strip()
    try: {'ornek':lambda:ornek(konu),'yukle':lambda:yukle(konu),'hazir':lambda:hazir(konu),'dublaj':lambda:dublaj_is(konu),'dene':lambda:dene(konu),'fikir':fikir}.get(m,lambda:yap(konu))()
    except Exception as e:
        if m=='yap' and 'GEMINI_YOGUN' in str(e): print(str(e)[:300]); sirala(konu)
        elif m=='hazir' and 'GEMINI_YOGUN' in str(e):
            la=datetime.now(ZoneInfo('America/Los_Angeles')); z=(la+timedelta(days=1)).replace(hour=0,minute=50,second=0,microsecond=0); guncelle(lambda x:x.setdefault('planli',[]).append({'islem':'hazir','konu':konu,'sonra':z.timestamp()})); F.mesaj('Google ses hakki dolu, ek videoyu hak yenilenince yapacagim.')
        elif m=='yap' and konu.startswith('seri:'):
            def durdur(x):
                x.pop('bekleyen',None)
                x['kalite_blok']=konu.split(':')[2]
            guncelle(durdur)
            F.mesaj('3B video tamamlanamadı. Bugün yedek video otomatik yayımlanmayacak. '+str(e)[:250],gizli=True)
            raise
        else: F.mesaj(f'3B video hatasi: {str(e)[:500]}'); raise
