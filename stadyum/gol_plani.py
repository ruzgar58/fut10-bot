"""Golün ardından saha seviyesinde 63 karelik kesintisiz sevinç planı."""
import math
import numpy as np
import eng

KARE=63
FPS=30

def plan(f,i):
    if not 0<=i<KARE:
        raise ValueError('Gol planı 0 ile 62 arasındadır')
    t=i/FPS
    u=i/(KARE-1)
    ilerle=.5-.5*math.cos(math.pi*u)
    # Köşe tribününe dönük bir oyuncu. Aynı yerel ekseni kamera ve üç
    # oyuncu için kullan. Ayakları ray hareketinden bağımsız kalır.
    aci=-.89
    R=eng.rot(aci)
    merkez=np.array([.2,0.,13.])
    def yer(x,y,z):
        return merkez+R@np.array([x,y,z])
    def oyuncu(k,ad,x,z,yon,faz):
        p=yer(x,0,z)
        return eng.fig(k,ad,p[0],p[2],aci+yon,halka=0.,hiz=0.,
                       profil=f.profil(k),portre=k in f.portre,
                       faz=faz,t=3.6+t)
    oyuncular=[
        oyuncu('b9','gol_kulak',0.,0.,-.15,u),
        oyuncu('b10','gol_alkis',-1.05,-2.65,.53,min(1.,u*.94+.056)),
        oyuncu('k6','gol_uzuntu',1.28,-5.4,-.38,.095+.89*u),
    ]
    # Yavaş yatay ray ve hafif yaklaşma. Mercek değişmez, netlik golcüde.
    goz=yer(.66-.98*ilerle,1.43-.22*ilerle,8.37-1.97*ilerle)
    bakis=yer(-.06+.066*ilerle,1.89+.206*ilerle,.0)
    kam=eng.Kam(goz,bakis,.565,roll=.0025*math.sin(7*u))
    odak=float(np.linalg.norm(goz-yer(-.09,2.53,.18)))
    return kam,oyuncular,odak

def kare(f,i):
    kam,oyuncular,odak=plan(f,i)
    return eng.ciz(kam,oyuncular,focus=odak,apert=.049,exposure=.93,
                   sat=1.04,lc=(0.,0.,13.),lext=23,bordt=(3.60+i/FPS)*.012,
                   cosku=2.+.72+i/FPS)

def onizleme(f,i):
    """Özel V6 klibi. İki yerel atlas gerekir. Genel reji tek kapanış seçer."""
    import taraftar
    if f.v.get('id')!='gol-v6-demo' or f.N!=108 or len(f.tr_golleri)!=1 or f.tr_golleri[0][1]!='b9':
        raise ValueError('Gol önizlemesi için doğrulanmış V6 pozisyonu gerekli')
    if not 0<=i<360:raise ValueError('Önizleme sınırı dışında')
    if i<f.N:return f.kare(i/FPS)
    i-=f.N
    if i<KARE:return kare(f,i)
    i-=KARE
    for j,n in enumerate(taraftar.SURE):
        if i<n:return taraftar.kare(j,i)
        i-=n
    raise ValueError('Kapanış süresi tutarsız')
