"""FUTJETON tribün atkısı. Ellere bağlı dalgalanan kumaş, iki uçta örgü püsküller."""
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import eng

_MESH, _DOKU = 56, 60
_EN, _BOY = 3072, 768
_ALTIN = (255, 172, 36)
_TURKUAZ = (19, 220, 210)
_BEYAZ = (251, 251, 248)
_LACI = (9, 21, 43)


@lru_cache(maxsize=1)
def bagla():
    """Yerel logoyu özgün boyutuyla kumaşa yerleştir, aynı dokuyu bayraklara aç."""
    logo = Path(eng.KOK).parent/'varlik'/'fj-logo.png'
    bez = Image.new('RGB', (_EN, _BOY), _LACI)
    d = ImageDraw.Draw(bez)
    for bordur, kalinlik, renk in ((0, 14, _TURKUAZ), (26, 26, _ALTIN), (66, 5, _BEYAZ)):
        for y in (bordur, _BOY-bordur-kalinlik):
            d.rectangle((0,y,_EN-1,y+kalinlik-1),fill=renk)
    for x in range(12, _EN-8, 19):
        for y in (87, _BOY-90):
            d.line((x,y,x+8,y), fill=(70,105,124),width=3)
    for taraf in (-1, 1):
        kenar = 0 if taraf == 1 else _EN-1
        for x,w,renk in ((15,34,_ALTIN),(66,18,_BEYAZ),(108,76,_TURKUAZ),(205,18,_ALTIN)):
            d.polygon([(kenar+taraf*(x+a),y) for a,y in
                       ((0,0),(w,0),(w+76,_BOY),(76,_BOY))],fill=renk)
    size = 367
    while True:
        font=eng.mont(size,900)
        width=font.getlength('FUTJETON')
        if width < 1850: break
        size -= 5
    x=round((_EN-width-512-33)/2)
    with Image.open(logo) as im:
        if im.size!=(512,512): raise ValueError('Futjeton logo boyutu 512×512 olmalı')
        bez.paste(im,(x,128),im.getchannel('A') if 'A' in im.getbands() else None)
    x+=545
    _,y0,_,y1=font.getbbox('FUTJETON')
    y=round((_BOY-y1-y0)/2)
    d.text((x,y),'FUT',font=font,fill=_BEYAZ)
    d.text((x+font.getlength('FUT'),y),'JETON',font=font,fill=_ALTIN)
    # Dördüncü kanal motorun kumaş malzeme numarasıdır.
    veri=np.empty((_BOY,_EN,4),dtype='u1')
    veri[:,:,:3]=np.asarray(bez)
    veri[:,:,3]=24
    eng.L.set_doku(_DOKU,_EN,_BOY,veri.ctypes.data,None,0,0)
    return veri


def _paneller(ny,nx):
    a=np.arange(ny*nx).reshape(ny,nx)[:-1,:-1].reshape(-1,1)
    return np.vstack((a+[0,nx,1],a+[1,nx,nx+1])).astype('i4')


def _yuzey(sag):
    return sag / np.maximum(1.e-8,np.linalg.norm(sag,axis=-1,keepdims=True))


@lru_cache(maxsize=1)
def _ag():
    # Tek, sabit bir ağ. Çizici bu dizilere doğrudan işaret eder.
    u,v=np.meshgrid(np.linspace(0,1,101),np.linspace(0,1,25))
    uc=np.linspace(0,1,7)[None,:,None]
    kok=np.linspace(.025,.975,24)[:,None,None]
    uv=np.stack((u,v),-1).reshape(-1,2)
    uc_uv=np.tile([[.01,.01],[.01,.05],[.01,.72],[.01,.89]],(12,1))
    uv=np.vstack((uv,np.repeat(uc_uv,14,axis=0))).astype('f4')
    t=_paneller(*u.shape)
    end=_paneller(7,2)
    t=np.vstack([t]+[end+u.size+i*14 for i in range(48)]).astype('i4')
    # Kanat ters döndüğünde arkadan da görülsün.
    t=np.ascontiguousarray(np.vstack((t,t[:,::-1])))
    p=np.empty((len(uv),3),'f4')
    n=np.empty_like(p)
    m=np.full(len(p),2.,'f4')
    a=np.ones(len(p),'f4')
    eng.L.set_mesh(_MESH,len(p),len(t),*[x.ctypes.data for x in (p,n,m,a,t)])
    eng.L.set_uv(_MESH,uv.ctypes.data,1.)
    return u,v,uc,kok,p,n,m,a,t,uv


def ciz(sol,sag,t,acilma=1.):
    """İki el merkezinin arasına tek bir atkı ger. +Z kameraya dönüktür."""
    bagla()
    u,v,uc,kok,p,n,*_=_ag()
    sol,sag=np.asarray(sol,float),np.asarray(sag,float)
    A=float(np.clip(acilma,0,1))
    if sol.shape!=(3,) or sag.shape!=(3,) or not np.isfinite([*sol,*sag,t,A]).all():
        raise ValueError('Geçersiz atkı konumu')
    x=_yuzey(sag-sol)
    z=_yuzey(np.cross(x,[0.,1.,0.]))
    if z[2]<0: z=-z
    if abs(z[2])<1.e-6: raise ValueError('Eller yatayda farklı konumlarda olmalı')
    y=np.cross(z,x)
    g=4*u*(1-u)
    kenar=np.exp(-g*7.)
    b=(.5-v)*(.455-.105*kenar)
    # Gerilme arttığında hem sarkma hem de buruşma azalır. İki el sabittir.
    sarkma=g*(.039+.235*(1-A)+.020*np.sin(5*t+3*u))
    burgu=(.043+.28*(1-A))*np.sin(8*u-4*t)+.18*kenar*np.sin(9*t+4*u)
    kat=g*((.013+.057*(1-A))*np.sin(18*u+3*v-4.1*t)+
           .007*np.sin(33*u+2*v+3.6*t)+.006*np.sin(7*u-8*t))
    b1=b*np.cos(burgu)-sarkma
    b2=b*np.sin(burgu)+kat
    govde=sol+u[...,None]*(sag-sol)+b1[...,None]*y+b2[...,None]*z
    p[:u.size]=govde.reshape(-1,3)
    n[:u.size]=_yuzey(np.cross(np.gradient(govde,axis=1),
                                -np.gradient(govde,axis=0))).reshape(-1,3)
    for i,yon in enumerate((-1,1)):
        ilk=u.size+i*336
        ip=govde[:,0 if i==0 else -1]
        s=24*kok
        j=np.floor(s).astype(int)[:,0,0]
        bas=ip[j,None,:]+(s-j[:,None,None])*(ip[j+1,None,:]-ip[j,None,:])
        faz=7*t+kok*12.1+uc*2.65+yon+np.sin(kok*40)
        boy=.091+.016*np.sin(kok*53+yon)
        mer=bas+uc*boy*x*yon+uc**2*((-.049+.025*np.sin(faz))*y+.034*np.cos(faz)*z)
        parca=np.stack((mer+.005*y,mer-.005*y),2)
        p[ilk:ilk+336]=parca.reshape(-1,3)
        n[ilk:ilk+336]=z
    a=eng.Inst()
    a.mesh=_MESH
    a.num=-1
    a.doku=_DOKU+1
    a.scale=1.
    a.M[:]=(1,0,0,0,1,0,0,0,1)
    return [a]
