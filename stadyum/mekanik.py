"""Original football motion/ball model. No game assets, game code or live data.

All distances are simulator field units. Authoring controls the lesson outcome;
this module does not pretend to be a competitive match simulator.
"""
from dataclasses import dataclass
import math
import numpy as np

@dataclass(frozen=True)
class Profil:
    boy: float = 1.0
    genislik: float = 1.0
    derinlik: float = 1.0
    adim: float = 1.0
    hizlanma: float = 1.0
    kontrol: float = 1.0
    ayak: str = 'sag'

# Original generic athletes. Geometry and movement profile are separate.
PROFILLER={
    'patlayici': Profil(.975,1.035,1.04,.94,1.15,1.08),
    'uzun_forvet': Profil(1.065,1.055,1.045,1.10,.94,.98),
    'teknik': Profil(.96,.965,.97,.91,1.06,1.18,'sol'),
    'guclu_stoper': Profil(1.075,1.12,1.10,1.09,.88,.94),
    # Animation constants for the local rig. Not card ratings.
    'ilk_adim': Profil(1.047,1.045,1.055,.982,1.23,1.09),
    'uzun_adim': Profil(1.05,1.058,1.052,1.075,.92,1.03),
    'kisa_pas': Profil(.998,.97,.98,.928,1.07,1.23),
    'takip': Profil(1.022,1.06,1.042,1.045,.95,.99),
    'dengeli': Profil(),
}
DEFAULT={'b7':'patlayici','b9':'uzun_forvet','b10':'teknik','k4':'guclu_stoper','k5':'guclu_stoper'}
def profil(k,secimler=None):
    return PROFILLER.get((secimler or {}).get(k,DEFAULT.get(k,'dengeli')),PROFILLER['dengeli'])

STILLER={'pas','normal','plase','asirtma','sert','yerden'}
def stil(q):
    return q.get('stil') or ('pas' if isinstance(q.get('hedef'),str) else 'normal')

def yumusak(u):
    u=float(np.clip(u,0,1)); return u*u*(3-2*u)

def ucus(a,b,u,tur='normal',yuk=None,falso=None):
    """Ballistic height + perpendicular curve. Endpoints exact; no x-only bending."""
    a,b=np.asarray(a,float),np.asarray(b,float); u=float(np.clip(u,0,1))
    d=b[[0,2]]-a[[0,2]]; mes=float(np.linalg.norm(d))
    # Low ground shot rolls, finesse curves, chips climb and fall.
    if tur=='plase': tepe=max(.65,float(yuk or 0)); egri=float(falso if falso is not None else 2.4); direnc=.07
    elif tur=='asirtma': tepe=max(2.0,float(yuk or 0)); egri=float(falso or 0)*.25; direnc=.015
    elif tur=='yerden': tepe=min(.08,max(0.,float(yuk or 0))); egri=float(falso or 0)*.25; direnc=.22
    elif tur=='sert': tepe=max(.14,float(yuk or 0)); egri=float(falso or 0)*.35; direnc=.035
    elif tur=='pas': tepe=max(0.,float(yuk or 0)); egri=float(falso or 0); direnc=.18 if tepe<.1 else .035
    else: tepe=max(.12,float(yuk or 0)); egri=float(falso or 0); direnc=.06
    ilerleme=u+direnc*u*(1-u)
    p=a+(b-a)*ilerleme
    p[1]=a[1]+(b[1]-a[1])*u+4*tepe*u*(1-u)
    if mes>1e-8:
        yan=np.array([-d[1],d[0]])/mes
        # Accumulated spin: modest early bend, stronger mid/late flight.
        w=16*u*u*(1-u)*(.75-.25*u)
        # Peak normalized near mid-flight; endpoints unaffected.
        p[[0,2]]+=yan*egri*w
    return p

def tempo(pr,hiz,zaman):
    """Shorter launch steps under acceleration, full extension at speed.
    Only the stride clock changes. Scripted contact times stay fixed."""
    hiz=np.asarray(hiz)
    if len(hiz)<2: return np.ones_like(hiz)
    art=np.gradient(hiz,zaman[:-1])
    hizlan=np.clip(art/7.,0,1)*np.clip(hiz/2.,0,1)
    adim=1.-.55*(pr.hizlanma-1.)*hizlan
    return adim-.25*(pr.kontrol-1.)*np.clip(1.-hiz/6.,0.,1.)

def ayak_nokta(yaw,merkez,adim,pr,sc=1.62):
    """Alternating contacts: grounded ball centre lies in front of the active foot."""
    h=np.array([math.sin(yaw),math.cos(yaw)])
    r=np.array([math.cos(yaw),-math.sin(yaw)])
    taraf=1. if adim%2 else -1.
    return np.asarray(merkez,float)+h*(.72*pr.boy)+r*(.16*taraf*pr.genislik)

def dribbling(f,k,t):
    """Ball travels on the pitch from touch to touch, not welded to the pelvis.
    The timeline and the pose use the same distance-driven gait phase.
    """
    if f.v.get('mekanik_v5'):
        return _surus_v5(f,k,t)
    times,_,faz=f._adimlar(k,t)
    pr=profil(k,f.v.get('profiller'))
    p=float(np.interp(t,times,faz))*2
    i=math.floor(p); u=p-i
    # End of a run: stationary phases can have repeated values. Keep exact time.
    uniq,idx=np.unique(faz*2,return_index=True)
    if len(uniq)<2: return ayak_nokta(f._surus(k,t),f.yer(k,t),i,pr)
    def contact(j):
        if j<uniq[0] or j>uniq[-1]:
            # Extrapolate at most half a step, and never predict across a cut.
            tt=times[0] if j<uniq[0] else times[-1]
            return ayak_nokta(f._surus(k,tt),f.yer(k,tt),j,pr)
        tt=float(np.interp(j,uniq,times[idx]))
        return ayak_nokta(f._surus(k,tt),f.yer(k,tt),j,pr)
    a,b=contact(i),contact(i+1)
    itis=.16
    if f.v.get('karakter_v4'):
        v=float(np.linalg.norm(f.hiz(k,t)))
        itis=float(np.clip(.14+.16*min(v/7.,1.)-.40*(pr.kontrol-1.),.08,.32))
    return a+(b-a)*(u+itis*u*(1-u))


def _itme(u, guc):
    """Önce kısa temas, ardından sabit yavaşlama. Uçlarda konum ve eğim sabit."""
    # Hız, temasın ilk ve son %8'inde taban hızına bağlanır. Arada
    # 1+guc'ten 1-guc'e iner. guc < 1 olduğundan top geriye dönmez.
    e = .08
    s = min(u,1.-u)
    ek = s*s/(2*e) if s<e else e*.5+(s-e)*(1.-(s-e)/(1.-2*e))
    return u + guc*ek


def _temaslar(f,k,zaman,yol,faz):
    """Her kesitte iskeletin basış fazlarını bir kere dünya uzayına taşı."""
    pr = profil(k,f.v.get('profiller'))
    # Duraklamalar aynı fazı birkaç kez üretir. İlk geçişi kullan.
    adim, ilk = np.unique(2*faz,return_index=True)
    an = np.interp(np.arange(math.floor(adim[-1])+1),adim,zaman[ilk])
    d = np.interp(an,zaman,yol)
    p = np.array([f.yer(k,t) for t in an])
    aci = np.array([f._surus(k,t) for t in an])
    yon = np.column_stack((np.sin(aci),np.cos(aci)))
    hiz = np.array([np.linalg.norm(f.hiz(k,t)) for t in an])
    olay = [f.sahip(t) or {} for t in an]
    surus = [q.get('surus') if q.get('kim')==k else None for q in olay]
    depar = np.array([s!='kontrollu' and (v>=5.1 or s=='depar' and v>=3.8)
                      for v,s in zip(hiz,surus)])
    al = [0]
    while al[-1]+1<len(an):
        i = al[-1]
        # Düz depar sırasında güçlü ayağın iki basışı arasını tek itişte
        # koş. Virajda, yavaşlarken veya pas yaklaşınca kısa dokun.
        uzun = (i+2<len(an) and (i%2==0)==(pr.ayak=='sol')
                and olay[i].get('kim')==k and olay[i]==olay[i+2]
                and depar[i:i+3].all() and an[i+2]-an[i]<.78
                and min(yon[i:i+3]@yon[i])>.91)
        al.append(i+(2 if uzun else 1))
    nokta = []
    for i in al:
        poz = 'depar_top' if depar[i] else 'kontrollu' if surus[i]=='kontrollu' or hiz[i]<2.5 else 'sur_v3'
        # İskeletin 17 ve 21 numaralı parmak uçları sırasıyla tam ve
        # yarım fazlarda topa değer. Aynı ölçek ve eksenleri kullan.
        nokta.append(f.kemik_temasi(k,an[i],poz,i*.5,i%2==0,aci[i]))
    guc = []
    for i,j in zip(al,al[1:]):
        itis = .78 if j-i==2 else .17 if surus[i]=='kontrollu' else .49 if depar[i] else .29
        guc.append(min(.81,itis/pr.kontrol))
    temas = d[al]
    # Yarım kalan adımda karşı ayak için yapay temas üretme.
    if yol[-1]-temas[-1]>1.e-6:
        nokta.append(nokta[-1] + (f.yer(k,zaman[-1])-p[-1]))
        temas = np.append(temas,yol[-1])
        guc.append(.12)
    nokta = np.asarray(nokta)
    v = np.diff(nokta,axis=0)
    boy = np.linalg.norm(v,axis=1)
    # İki dokunuş arasında top, oyuncunun kalça hareketini takip etmez.
    # Bitişik kirişlere ortak teğet vererek her adımda zikzak yapmayı önle.
    birim = v/np.maximum(1.e-9,boy[:,None])
    teget = np.zeros_like(nokta)
    if len(v):
        teget[0],teget[-1] = birim[0],birim[-1]
        teget[1:-1] = .5*(birim[:-1]+birim[1:])
    return temas,nokta,teget,boy,guc


def _surus_v5(f,k,t):
    zaman,yol,faz = f._adimlar(k,t)
    if not hasattr(f,'_top_temaslari'):
        f._top_temaslari = {}
    key = (k,zaman[0])
    if key not in f._top_temaslari:
        f._top_temaslari[key] = _temaslar(f,k,zaman,yol,faz)
    temas,p,teget,boy,guc = f._top_temaslari[key]
    d = np.interp(t,zaman,yol)
    if d>=temas[-1]:
        return p[-1].copy()
    i = max(0,int(np.searchsorted(temas,d,side='right'))-1)
    u = _itme((d-temas[i])/(temas[i+1]-temas[i]),guc[i])
    # Kübik Hermite, temas noktalarından tam geçer. Mesafe saati
    # oyuncu durduğunda durur, tekrar oynatımında da aynı yolu izler.
    return (p[i] + (p[i+1]-p[i])*(u*u*(3.-2.*u))
            + boy[i]*u*(1.-u)*((1.-u)*teget[i]-u*teget[i+1]))


def temas_stili(q):
    if not q or 'hedef' not in q:return 'normal'
    return stil(q)

def takip_ekle(iz,top,kes,son):
    """A pass can open a curved supporting run. Never move another contact."""
    for i,pas in enumerate(top):
        if not i or not isinstance(pas.get('hedef'),str) or 'takip' not in pas: continue
        k=top[i-1].get('kim')
        a=pas['t']
        if not k or k[0]!=pas['hedef'][0] or any(top[i-1]['t']<t<=a for t in kes):
            raise ValueError('Takip koşusu aynı sahnede takım arkadaşına pas gerektirir')
        bit=min([x for x in kes if x>a]+[son])
        sure,x,z,yay=map(float,pas['takip'])
        if not (.65<=sure<=5 and a+sure<bit and abs(yay)<=3 and abs(x)<32 and 1<z<50):
            raise ValueError('Takip koşusu saha veya sahne dışında')
        if any(q['t']<=a+sure+.2 and (q.get('kim')==k or q.get('hedef')==k) for q in top[i+1:]):
            raise ValueError('Takip koşusu sonraki top temasıyla çakışıyor')
        rota=iz[k]
        t0=max([t for t in kes if t<=a])
        bol=[p for p in rota if t0<=p[0]<bit]
        ilk=np.array([np.interp(a,[r[0] for r in bol],[r[j] for r in bol]) for j in (1,2)])
        d=np.array([x,z])-ilk
        yan=np.array([d[1],-d[0]])/max(1e-6,np.linalg.norm(d))
        noktalar=[]
        for u in np.linspace(0.,1.,19):
            p=ilk+u*d+yan*(yay*4*u*(1-u))
            if abs(p[0])>=33 or not 0<p[1]<51: raise ValueError('Koşu çizgiyi aşıyor')
            noktalar.append((a+sure*u,*p))
        iz[k]=sorted([p for p in rota if p[0]<a or p[0]>a+sure]+noktalar)

def markaj(p,top,hiz,yaw):
    """Goal-side cover: open the hips, then turn and chase once beaten."""
    d=top-p
    uzunluk=math.hypot(*d)
    w=yumusak((9.-uzunluk)/4.8)*yumusak((6.7-hiz)/3.)
    w*=yumusak((d[1]+1.9)/2.85)
    fark=(math.atan2(d[0],d[1])-yaw+math.pi)%(2*math.pi)-math.pi
    return yaw+w*max(-1.85,min(1.85,fark))
