"""İkiye bir karar anı. Skor ve altyazı dışında bilgi sahaya sabitlenir."""
from PIL import Image, ImageDraw
import numpy as np
from grafik import anton, mont, cl, ss, eo, tr_up

BUZ=(71,248,221)
TUR=(255,146,49)
BEY=(251,252,249)
GECE=(5,15,29)


def zemin(f,z,t,an,rp):
    # Pas çizgisi ve gölge oyuncuyla birlikte hareket eder.
    pas = f.S[2]
    q = ss(f.S[1]*.49,f.S[1]*.49+.22,an)*(1-ss(pas+.12,pas+.6,an))
    if q<=0: return
    for ad,renk in (('b7',BUZ),('k4',TUR)):
        x,y=f.yer(ad,an)
        z.daire(x,y,1.18,renk,.92*q,kal=.16)
    b = f.yer('b7',an)
    z.yol([b,b+[.4,-2.6],b+[-.18,-5.1]],BUZ,cl(q),.22,kes=True,al=.96*q)
    if an>=f.S[1]:
        stop = f.yer('k4',an)
        x = f.yer('b10',an)
        c = ss(f.S[1]+.15,pas-.35,an)
        if c<.96:
            z.yol([stop,x],TUR,c,.19,kes=True,al=.93*(1-c**6))
        if rp or c>.84:
            z.yol([x,b+[-.5,-2.7]],BUZ,ss(pas-1,pas-.08,an),.21,al=q)


def saat(skor,tekrar,sure='90+2'):
    im=Image.new('RGBA',(552,84))
    d=ImageDraw.Draw(im)
    d.polygon([(0,0),(552,0),(533,82),(0,82)],fill=(*GECE,243))
    d.rectangle((0,0,132,81),fill=BUZ)
    d.text((65,42),sure,font=mont(39 if len(sure)<5 else 32,900),fill=GECE,anchor='mm')
    d.text((203,42),'F10',font=mont(40,900),fill=BEY,anchor='mm')
    d.rectangle((258,0,378,82),fill=BEY)
    d.text((318,43),skor.replace(' - ','–'),font=mont(44,900),fill=GECE,anchor='mm')
    d.text((455,42),'RKP',font=mont(40,900),fill=BEY,anchor='mm')
    d.rectangle((139,72,256,81),fill=BUZ)
    d.rectangle((378,72,512,81),fill=TUR)
    return im


def rozet(rp):
    im=Image.new('RGBA',(258,82))
    d=ImageDraw.Draw(im)
    d.polygon([(18,0),(258,0),(258,82),(0,82)],fill=(*GECE,225))
    for i in (26,42,58):
        d.polygon([(i,58),(i+9,24),(i+19,24),(i+10,58)],fill=BUZ)
    d.text((160,43),'TEKRAR' if rp else 'FUT10',font=anton(36),fill=BEY,anchor='mm')
    return im


def alt(ust,ana,renk):
    im=Image.new('RGBA',(936,252))
    d=ImageDraw.Draw(im)
    w=int(mont(31,900).getlength(ust))+68
    d.polygon([(0,4),(w,4),(w-16,69),(0,69)],fill=renk)
    d.text((23,37),ust,font=mont(31,900),fill=GECE,anchor='lm')
    boy=116
    while anton(boy).getlength(ana)>878: boy-=2
    f=anton(boy)
    en=int(f.getlength(ana))+50
    d.polygon([(0,69),(en+12,69),(en-22,237),(0,237)],fill=(*GECE,234))
    d.text((13,149),ana,font=f,fill=BEY,anchor='lm')
    return im


def isaret():
    im=Image.new('RGBA',(60,45));d=ImageDraw.Draw(im)
    d.polygon([(0,3),(59,3),(30,44)],fill=GECE)
    d.polygon([(5,6),(54,6),(30,37)],fill=BUZ)
    return im


_PS_RENK = {"ÇARPI": (109, 185, 255), "DAİRE": (255, 100, 109), "SOL ANALOG": BUZ}
_PS_ETIKET = {"ÇARPI": "KISA PAS", "DAİRE": "ŞUT", "SOL ANALOG": "TOP SÜR"}


def _ps_levha(tus, temas):
    """Fut10'un özgün tuş grafiği. Simgeler yazı tipi veya harici varlık gerektirmez."""
    renk = _PS_RENK[tus]
    im = Image.new("RGBA", (680, 236))
    d = ImageDraw.Draw(im)
    d.polygon([(0,0),(680,0),(646,236),(0,236)], fill=(*GECE,244))
    d.polygon([(0,0),(12,0),(12,236),(0,236)], fill=renk)
    d.ellipse((44,26,228,210), fill=renk if temas else (27,43,64), outline=renk, width=6)
    c = GECE if temas else renk
    if tus == "ÇARPI":
        for y in (76,160):
            d.line((94,y,178,236-y), fill=c, width=19)
            for u,v in ((94,y),(178,236-y)):
                d.ellipse((u-9,v-9,u+9,v+9), fill=c)
    elif tus == "DAİRE":
        d.ellipse((76,58,196,178), outline=c, width=18)
    else:
        # Analog hareketi. L3 basışıyla karıştırılmaması için yön oku.
        d.ellipse((87,98,185,196), fill=c)
        d.ellipse((97,108,175,186), outline=GECE, width=5)
        d.line((97,86,136,54,175,86), fill=c, width=14, joint="curve")
    ad = "PS  /  " + tus
    boy = min(44, int(44*365/mont(44,900).getlength(ad)))
    d.text((264,62), ad, fill=renk, font=mont(boy,900), anchor="lm")
    d.text((262,146), _PS_ETIKET[tus], fill=BEY, font=anton(82), anchor="lm")
    return im.resize((340,118), Image.Resampling.LANCZOS)


def _ps_olay(f, an):
    """Maç zamanını kullan. Tekrarda ağır çekim oranı değişse de temas aynı karede."""
    karar = f.v.get("id") == "karar-ikiye-bir" and f.v.get("yayin") == "karar"
    if f.kmb or f.tus or not f.top or f.v.get("dil","tr") != "tr":
        return None
    aday = []
    for onceki,q in zip(f.top,f.top[1:]):
        hedef = q.get("hedef")
        kim = onceki.get("kim","")
        dt = an-q["t"]
        if not -.49 < dt < .27 or not isinstance(kim,str) or not kim.startswith("b") or kim not in f.iz:
            continue
        if not f.donem(an) == f.donem(q["t"]) == f.donem(onceki["t"]):
            continue
        if q.get("hafif") or q.get("calim") or q.get("vuran",kim)!=kim or q.get("sure",.6)<=0:
            continue
        tus = q.get("ps")
        if karar and tus is None:
            if kim == "b10" and hedef == "b7":
                tus = "ÇARPI"
            elif kim == "b7" and isinstance(hedef, list):
                tus = "DAİRE"
        # Başka bölümlerde hedeften tuş tahmin etme. Özel paslar ve
        # vuruşlar yalnızca kendi açık kombo/kol panellerinden gösterilir.
        if tus == "ÇARPI":
            # Erken verilen kısa pası stoper kesebilir. Tuş pası verene ait.
            if not (isinstance(hedef,str) and hedef in f.iz and hedef.startswith(("b","k"))
                    and hedef != kim and 0 <= q.get("yuk",0) <= .35):
                continue
        elif tus == "DAİRE":
            if not (isinstance(hedef,list) and len(hedef)==2 and hedef[1]<-.5):
                continue
        else:
            continue
        aday.append((abs(dt),tus,dt))
    if aday:
        _,tus,dt = min(aday)
        al = ss(-.49,-.35,dt)*(1-ss(.15,.27,dt))
        vurgu = 1-ss(0.,.19,abs(dt))
        return tus,al,vurgu
    if karar and len(f.kam)>1:
        dt = an-f.kam[1]["t"]
        if 0 < dt < 1.35 and (f.sahip(an) or {}).get("kim")=="b10":
            return "SOL ANALOG",ss(0,.16,dt)*(1-ss(1.12,1.35,dt)),0.
    return None


def _ps_yer(f,cam,t,an,rp,tus):
    # 1080 x 1920 tasarım uzayı. Yatay ve dikey sınırlar en büyük vurgu
    # ölçeği için ayrıldı. Oyuncu veya top yaklaşıyorsa boş köşeyi seç.
    engel = []
    x,y,z = cam.p(f.topyer(an))
    if z>0:
        r = max(48.,cam.k*.29/z+24.)
        engel.append((x-r,x+r,y-r,y+r))
    for k,p in getattr(f,"_nk",()):
        if p is None:
            continue
        x,y,z = cam.p((p[0],0,p[1]))
        u,v,h = cam.p((p[0],3.5,p[1]))
        if min(z,h) > .1:
            r = max(24.,cam.k*.7/min(z,h))
            engel.append((min(x,u)-r,max(x,u)+r,min(y,v)-40,max(y,v)+25))
    karar = f.v.get("yayin") == "karar" and f.v.get("id")=="karar-ikiye-bir"
    if not karar:
        if f.cipd or f.tahta(an) or f.v.get("seri") and t < 1.95:
            return None
        if any(q["t"]-.1<=t<=q["bit"]+.25 for q in f.kart+f.fkart+f.dam):
            return None
        if any(b.get("secim") for b in f.B):
            engel.append((0,1080,990,1400))
        if rp:
            engel.append((0,335,180,380))
        if t > f.TOP-2.1 or rp and rp["bit"] > f.TOP-2:
            engel.append((0,1080,245,465))
    elif f.v.get("yarin") and rp:
        engel.append((0,1080,265,395))
    sol,sag = (842,225) if tus=="ÇARPI" and (karar or not rp) else (225,842)
    for cy in (307,468,552,1244,820):
        for cx in (sol,sag):
            if all(cx+187<x0 or cx-187>x1 or cy+68<y0 or cy-68>y1 for x0,x1,y0,y1 in engel):
                return cx,cy
    return None


def tus_goster(f,im,cam,t,an,rp,bas,spr):
    """Klasik kontrol düzeni. t ekrandaki süre, an ise tekrarın kaynak zamanı."""
    olay = _ps_olay(f,an)
    if not olay:
        return
    tus,al,vurgu = olay
    yer = _ps_yer(f,cam,t,an,rp,tus)
    if yer and al > 0:
        temas = vurgu > .34
        sp = spr(("ps",tus,temas),lambda:_ps_levha(tus,temas))
        bas(im,sp,*yer,al,.96+.04*al+.065*vurgu)


def ekran(f,im,cam,t,an,rp,bas,spr):
    tus_goster(f,im,cam,t,an,rp,bas,spr)
    sk=f.v['skor']
    gol=f.dam[0]['t']
    skor=sk['gol'] if t>=gol else sk['skor']
    bas(im,spr(('us','karar',skor),lambda:saat(skor,rp)),337,156)
    bas(im,spr(('tkr','karar',bool(rp)),lambda:rozet(rp)),876,156)
    if (f.S[1]*.49<=t<f.S[2]+.68 or rp) and an<f.S[2]+.7:
        ad='b7' if an>f.S[2] else 'b10'
        p=f.yer(ad,an)
        x,y,z=cam.p((p[0],3.3,p[1]))
        if z>0 and 58<x<1022 and 272<y<1200:
            bas(im,spr('karar-ok',isaret),x,y-30)
    a,b,c=f.S[1:]
    cue=[(0,'CHAMPIONS   /   2’YE 1','ŞUT MU, PAS MI?',BUZ),
         (a,'01   /   ZAMANLAMA','HEMEN PAS VERME',TUR),
         (a+(b-a)*.4,'01   /   ZAMANLAMA','STOPERİ ÜZERİNE ÇEK',TUR),
         (b,'02   /   BOŞ ALAN','ŞİMDİ PASI BIRAK',BUZ),
         (b+1.04,'03   /   BİTİRİŞ','UZAK KÖŞE!',BUZ),
         (gol+.28,'FUT10   /   90+2','GOL!   2–1',BUZ),
         (c,'TEKRAR   /   DURDUR VE BAK','STOPER SANA DÖNÜNCE',TUR),
         (c+(f.TOP-c)*.34,'TEKRAR   /   PAS AÇISI','PAS YOLU AÇILIYOR',BUZ),
         (c+(f.TOP-c)*.65,'KARAR SENİN','ŞUT MU, PAS MI?',BUZ)]
    start,ust,ana,col=next(k for k in reversed(cue) if k[0]<=t)
    k=eo((t-start)/.19) if start else 1
    bas(im,spr(('a','karar',ust,ana),lambda:alt(ust,ana,col)),526-32*(1-k),1490,k)
    if t>c+(f.TOP-c)*.65 and f.v.get('yarin'):
        from grafik import aboneres
        yarin=f.v['yarin']
        bas(im,spr(('abone',yarin),lambda:aboneres(yarin)),530,334,
            eo((t-c-(f.TOP-c)*.65)/.22))
    # Kesitler ilerledikçe dolan ince, kesintisiz çizgi.
    w=im.shape[1]/1080
    y=int(1632*w)
    im[y:y+max(2,int(w*6)),int(58*w):int(963*w)]=GECE
    im[y:y+max(2,int(w*6)),int(58*w):int((58+905*t/f.TOP)*w)]=BUZ
    return im
