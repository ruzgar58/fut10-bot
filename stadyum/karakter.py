"""Kişisel kadro paketi. Sabit baş geometrisi, bağımsız yüz UV'si ve koşu profili."""
from dataclasses import dataclass
from pathlib import Path
import os
import numpy as np

@dataclass(frozen=True)
class Kimlik:
    ad: str
    rol: str
    kafa: str
    stil: str
    # Dört portreli kişisel atlasın göz orta noktası, göz yarı açıklığı,
    # burun, ağız, çene altı (1254 referans uzayında).
    merkez: tuple
    # çene/yanak genişliği, burun derinliği (cm), çene, tepe, omuz, göğüs
    form: tuple

KADRO={
 'b9':Kimlik('RONALDO','Santrfor','b10','ilk_adim',(324,247,70,337,414,533),(.11,.05,-.32,.32,-.5,.036,.05)),
 'b11':Kimlik('GULLIT','Orta saha','b11','uzun_adim',(951,259,70,345,411,524),(.08,.03,.14,.21,.35,.045,.05)),
 'b10':Kimlik('PEDRI','Oyun kurucu','b9','kisa_pas',(322,893,71,977,1040,1144),(-.065,-.01,-.10,-.06,.55,-.035,-.025)),
 'k6':Kimlik('THURAM','Stoper','k6','takip',(946,875,73,951,1032,1149),(.075,.04,.18,.40,-.25,.05,.05)),
}

def yol():
    return os.environ.get('FUT10_YUZ_ATLASI','')

def sec(v):
    if not v.get('kadro_portre'): return ()
    if not v.get('karakter_v4') or not Path(yol()).is_file():
        raise ValueError('Özel kadro için FUT10_YUZ_ATLASI gerekli')
    secim=tuple(v['kadro_portre'])
    for kit in secim:
        k=KADRO[kit]
        ad=v.setdefault('adlar',{}).setdefault(kit,k.ad)
        stil=v.setdefault('profiller',{}).setdefault(kit,k.stil)
        if ad!=k.ad or stil!=k.stil:
            raise ValueError('Forma ile yüz / profil eşleşmiyor: '+kit)
    return secim

def gec(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)

def _bicim(p,n,form):
    x,y,z=p.T
    j,w,d,c,h,om,g=form
    # Santimetre. Omuz ve gövdeye yerel etki, topa değen kemikler sabit.
    govde=np.arange(len(x))<n
    omuz=np.exp(-((y-137)/17)**2)*np.exp(-(x/32)**4)*govde
    kafa=gec(152,158,y)*(~govde)
    on=kafa*gec(1,9,z)
    cene=np.exp(-((y-159)/3.3)**2)*on
    yanak=np.exp(-((y-165)/3.4)**2)*on
    burun=np.exp(-(x/1.85)**2-((y-165.0)/2.1)**2)*on
    tepe=gec(172,180,y)*kafa
    return np.column_stack((x*(1+j*cene+w*yanak+om*omuz),y+h*tepe-c*cene,
                             z*(1+g*omuz)+d*burun+c*cene))

def isle(m,kit,n):
    k=KADRO[kit]
    p=m['V'].astype(float)*100
    m['V']=(_bicim(p,n,k.form)/100).astype('f4')
    # Inverse transpose of the local Jacobian. UV seams keep separate normals.
    J=np.stack([(_bicim(p+a,n,k.form)-_bicim(p-a,n,k.form))/.02 for a in .01*np.eye(3)],1)
    N=np.linalg.solve(J,m['N'][:,:,None])[:,:,0]
    m['N']=(N/np.maximum(1e-7,np.linalg.norm(N,axis=1,keepdims=True))).astype('f4')
    x,y,z=p[n:].T
    cx,eye,dx,nose,mouth,chin=k.merkez
    u=cx+np.clip(x,-6.9,6.9)*dx/3.27
    v=np.interp(y,[155,160.95,164.2,168.32,179.8],[chin,mouth,nose,eye,eye-222])
    alpha=gec(3.5,8.7,z)*gec(7.4,5.65,abs(x))*gec(154,157,y)*gec(178,173,y)
    alpha*=gec(8.1,5.7,abs(x)+np.maximum(0.,159-y)*.45)
    if kit in ('b9','k6'):
        # Blend the buzz cut over the crown, narrowing the projected cap near its pole.
        pole=gec(172.,179.,y)
        u=(1.-pole)*u+pole*(cx+x*10.5)
        v+=pole*16.
        alpha=np.maximum(alpha,gec(171.8,175.8,y)*gec(-4.,5.,z))
    m['face']=np.zeros((len(p),3),'f4')
    m['face'][n:]=np.column_stack((u/1254,v/1254,alpha))
    m['head']=n
    m['A']=np.ones(len(p),'f4')
    if kit=='b9':
        m['A'][n:]=1-.40*gec(173,179,y)*alpha
    # Mimikler yalnızca baş üzerinde. Göz kapakları, kaş ve alt çene.
    eye_mask=gec(9,11,z)*np.exp(-((abs(x)-3.24)/1.54)**4)
    lid=eye_mask*np.exp(-((y-168.32)/.96)**2)
    brow=eye_mask*np.exp(-((y-170.0)/.95)**2)
    jaw=gec(154,158,y)*gec(161.2,160.0,y)*gec(7,11,z)
    m['kas']=np.column_stack(((168.32-y)*lid,-.19*brow,-.26*jaw)).astype('f4')*.01

def ifade(m,t):
    import math
    x=m['V'].copy()
    # Solunum ve göz kırpma, tüm işçilerde aynı mutlak zaman çizgisi.
    u=(t+.23)%3.25
    agirlik=(.95*math.exp(-((u-.94)/.058)**2),.5+.37*math.sin(t*3.3),.4+.38*math.sin(t*4.3))
    x[m['head']:,1]+=m['kas']@np.asarray(agirlik,'f4')
    return x
