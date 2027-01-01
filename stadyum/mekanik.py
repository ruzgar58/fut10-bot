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
    return a+(b-a)*(u+.16*u*(1-u))

def temas_stili(q):
    if not q or 'hedef' not in q:return 'normal'
    return stil(q)
