"""Kafa koordinatlarında kutlama gözlüğü, çerçeve ve bombeli camlar."""
from functools import lru_cache
import numpy as np
import eng

_PALET=eng.pal('fa6813','bb3a05','ff8211','ffc443','01cfd0','047e96','e6ffff','083440','62faff')


def _parca(slot):
    V,N,T,P=[],[],[],[]
    def ekle(p,q,r,renk):
        normal=np.cross(q-p,r-p)
        n=normal/max(1e-10,np.linalg.norm(normal))
        i=len(V)
        T.append([i,i+1,i+2])
        V.extend([p,q,r]); N.extend([n,n,n]); P.extend([renk]*3)
    def serit(a,b,renk):
        for j in range(len(a)):
            i=j-1
            ekle(a[i],b[i],b[j],renk)
            ekle(b[j],a[j],a[i],renk)
    def cubuk(a,b,yaricap,renk):
        a,b=np.array(a),np.array(b)
        d=(b-a)/np.linalg.norm(b-a)
        e=np.cross([0,1,0],d); e=e/np.linalg.norm(e)
        h=np.cross(d,e)
        bolum=np.arange(12)[:,None]*np.pi/6.
        y=yaricap*(e*np.cos(bolum)+h*np.sin(bolum))
        serit(b+y,a+y,renk)
        for j in range(12):
            ekle(b,b+y[j-1],b+y[j],renk)
            ekle(a,a+y[j],a+y[j-1],renk)
    for yon in (-1,1):
        x=yon*.0385
        aci=np.pi/2+np.arange(10)*np.pi/5
        r=np.array([.042,.023]*5)
        dx=np.cos(aci)*r
        dx=np.where(dx*yon<0,dx*.84,dx)
        dy=np.sin(aci)*r
        def halka(k,z):
            return np.stack([x+dx*k,dy*k,z-.095*yon*dx*k],axis=1)
        if slot==57:
            # Altın kenar, turuncu ana yüz ve gölgeli iç pervaz.
            profil=[(.71,.000),(.68,.003),(.73,.005),(.94,.005),(1.,.003),(1.,-.002),(.71,-.002),(.71,.000)]
            for a,b,c in zip(profil,profil[1:],(1,3,2,3,0,1,1)):
                serit(halka(*a),halka(*b),c)
            sap=[(yon*.064,.006,-.001),(yon*.081,.005,-.020),
                 (yon*.083,0.,-.100),(yon*.078,-.017,-.119)]
            for a,b in zip(sap,sap[1:]): cubuk(a,b,.0037,2)
        else:
            # Merceğin parlak yuvarlaklığı ve iki projektör yansıması.
            serit(halka(.42,.005),halka(.72,.002),4)
            serit(halka(.0,.006),halka(.42,.005),4)
            for j in (0,1):
                m=x-.011+j*.006
                v=np.array([[m,-.003,.0076],[m+.003,-.003,.0076],
                            [m+.010,.010,.0076],[m+.007,.010,.0076]])
                ekle(*v[:3],6 if j==0 else 8)
                ekle(*v[[0,2,3]],6 if j==0 else 8)
    if slot==57:
        cubuk((-.024,.002,.003),(0.,.006,.007),.0035,2)
        cubuk((0.,.006,.007),(.024,.002,.003),.0035,2)
    eng.put(slot,np.array(V),np.array(N),np.asarray(T),np.asarray(P),np.ones(len(V)))


@lru_cache(maxsize=1)
def _kur():
    _parca(57)
    _parca(58)


def ciz(merkez,rot,sc=1.62):
    """Gözlük köprüsü dünya konumunu ve kafanın dönüşünü izler. +Z öne bakar."""
    _kur()
    r=np.asarray(rot,float).reshape(3,3)
    m=np.asarray(merkez,float)
    liste=[]
    for slot in (57,58):
        i=eng.Inst()
        i.mesh=slot; i.scale=float(sc);i.num=-1
        i.pos[:]=m.tolist()
        i.M[:]=r.ravel().tolist()
        i.pal[:]=_PALET
        if slot==58:
            i.mat=.14
            i.glow[:]=(.15,.28,.26)
        liste.append(i)
    return liste
