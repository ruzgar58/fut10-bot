"""Tribün önünde metal bariyer ve hava akımında dönen ince konfeti."""
from math import cos, sin, tau
from random import Random
import numpy as np
import eng

# İki sabit ağ da bir kez tanımlanır. Kareler yalnız dönüşüm ve renk taşır.
def _aglar():
    v,n,p,t=[],[],[],[]
    def dort(a,b,c,d,renk):
        j=len(v)
        norm=np.cross(np.subtract(b,a),np.subtract(d,a))
        v.extend((a,b,c,d))
        n.extend([norm/np.linalg.norm(norm)]*4)
        p.extend([renk]*4)
        t.extend(((j,j+1,j+2),(j,j+2,j+3)))
    def kaydet(slot):
        eng.put(slot,np.asarray(v),np.asarray(n),np.asarray(t),np.asarray(p),np.ones(len(v)))
        v.clear(); n.clear(); t.clear(); p.clear()
    def serit(alt,ust,z,renk):
        dort((-3,alt,z),(3,alt,z),(3,ust,z),(-3,ust,z),renk)
    serit(0,2.33,0,0)
    dort((-3,2.33,0),(3,2.33,0),(3,2.33,-.071),(-3,2.33,-.071),1)
    serit(2.300,2.313,.002,2)
    serit(2.274,2.281,.002,3)
    serit(2.317,2.330,.002,1)
    for x in (-2.4,-1.2,0.,1.2,2.4):
        dort((x-.021,2.33,-.011),(x+.021,2.33,-.011),
             (x+.021,2.40,-.011),(x-.021,2.40,-.011),1)
    # Yuvarlak borunun üst yüzü ışığı yakalar.
    def ray(x,j):
        a=j*tau/24
        return x,2.40+.033*sin(a),.033*cos(a)
    for j in range(24):
        dort(ray(-3,j),ray(3,j),ray(3,j+1),ray(-3,j+1),4)
    kaydet(77)
    # Çift yüzlü, hafif katlı folyo. Dönüşte iki yüz ayrı ışık alır.
    for a,b in (((-.025,.004),(0.,0.)),((0.,0.),(.025,.006))):
        q=[(x,y,z) for x,(y,z) in ((-.007,a),(.007,a),(.007,b),(-.007,b))]
        dort(*q,6)
        dort(*q[::-1],6)
    kaydet(78)

_aglar()
_RENK=eng.pal('0a172e','203955','ffbe39','12ded4','2c4562','ffffff','ffffff','ffffff','ffffff')
_FOLYO=[eng.lin(c) for c in ('ffbd26','11e7cf','fffbef','ffac16','0ed9c5')]
_R=Random(627)
_TANELER=[(_R.uniform(-1.8,1.8),_R.uniform(-9.6,-6.2),_R.uniform(0.,4.3),
           _R.uniform(.64,1.21),_R.uniform(0.,tau),_R.uniform(.68,1.22))
          for _ in range(43)]

def ciz(t):
    """Saniye cinsinden mutlak plan zamanında bağımsız çizim nesneleri."""
    ray=eng.Inst()
    ray.mesh=77; ray.scale=1.; ray.num=-1; ray.mat=.31
    ray.M[:]=np.eye(3).ravel(); ray.pos[:]=(0.,0.,-6.93)
    ray.pal[:]=_RENK
    plan=[ray]
    for j,(x,z,h,v,f,boy) in enumerate(_TANELER):
        faz=f+v*t*2.8
        d=(h+v*t+.052*sin(faz*2))%4.3
        k=eng.Inst()
        k.mesh=78; k.num=-1; k.mat=.27
        k.pos[:]=(x+.19*sin(faz),5.8-d,z+.15*cos(faz*.77))
        k.M[:]=eng.rot(faz*1.7,.64*sin(faz+f),faz*2.15+f).ravel()
        k.scale=boy*min(1.,d/.28,(4.3-d)/.28)*(.66 if z>-7.8 else 1.)
        k.pal[18:21]=_FOLYO[j%len(_FOLYO)]
        plan.append(k)
    return plan
