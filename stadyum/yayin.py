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


def ekran(f,im,cam,t,an,rp,bas,spr):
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
    cue=[(0,'SON ATAK   /   2’YE 1','ŞUT MU, PAS MI?',BUZ),
         (a,'01   /   ZAMANLAMA','HEMEN PAS VERME',TUR),
         (a+(b-a)*.4,'01   /   ZAMANLAMA','STOPERİ ÜZERİNE ÇEK',TUR),
         (b,'02   /   BOŞ ALAN','ŞİMDİ PASI BIRAK',BUZ),
         (b+1.04,'03   /   BİTİRİŞ','TEK VURUŞ!',BUZ),
         (gol+.28,'FUT10   /   90+2','GOL!   2–1',BUZ),
         (c,'TEKRAR   /   DURDUR VE BAK','STOPER SANA DÖNÜNCE',TUR),
         (c+(f.TOP-c)*.34,'TEKRAR   /   PAS AÇISI','PAS YOLU AÇILIYOR',BUZ),
         (c+(f.TOP-c)*.65,'KARAR SENİN','SEN NE YAPARDIN?',BUZ)]
    start,ust,ana,col=next(k for k in reversed(cue) if k[0]<=t)
    k=eo((t-start)/.19) if start else 1
    bas(im,spr(('a','karar',ana),lambda:alt(ust,ana,col)),526-32*(1-k),1490,k)
    # Kesitler ilerledikçe dolan ince, kesintisiz çizgi.
    w=im.shape[1]/1080
    y=int(1632*w)
    im[y:y+max(2,int(w*6)),int(58*w):int(963*w)]=GECE
    im[y:y+max(2,int(w*6)),int(58*w):int((58+905*t/f.TOP)*w)]=BUZ
    return im
