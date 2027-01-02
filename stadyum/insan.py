"""Gercek insan oyuncular: dokulu Rocketbox (MIT) govde/kafa + hareket yakalama + prosedurel futbol hareketleri."""
import numpy as np,os,math
from math import sin,cos,pi
from scipy.spatial.transform import Rotation
KOK=os.path.dirname(os.path.abspath(__file__)); Z=np.load(KOK+'/insan.npz')
KEM=['Pelvis','Spine','Spine1','Spine2','Neck','Head','L Clavicle','L UpperArm','L Forearm','L Hand','R Clavicle','R UpperArm','R Forearm','R Hand','L Thigh','L Calf','L Foot','L Toe0','R Thigh','R Calf','R Foot','R Toe0']
UST=[-1,0,1,2,3,4,3,6,7,8,3,10,11,12,0,14,15,16,0,18,19,20]
BP=Z['BP']/100.; OF=np.array([BP[k]-BP[u] if u>=0 else BP[k] for k,u in enumerate(UST)]); nz=lambda v: v/(np.linalg.norm(v)+1e-9)
def cer(d,b): z=nz(d); x=nz(b-z*(b@z)); return np.stack([x,np.cross(z,x),z],1)
ON=np.array([0,0,1.]); C_={k:cer(BP[k+1]-BP[k],ON).T for k in (7,8,11,12,14,15,18,19)}
def rv(v):
    a=np.linalg.norm(v)
    if a<1e-7: return np.eye(3)
    x,y,z=v/a; K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]]); return np.eye(3)+sin(a)*K+(1-cos(a))*(K@K)
def orto(D):
    x=D[...,0]/np.linalg.norm(D[...,0],axis=-1,keepdims=True); y=D[...,1]-x*(x*D[...,1]).sum(-1,keepdims=True); y/=np.linalg.norm(y,axis=-1,keepdims=True); return np.stack([x,y,np.cross(x,y)],-1)
def iv(R): return np.array([R[...,2,1]-R[...,1,2],R[...,0,2]-R[...,2,0],R[...,1,0]-R[...,0,1]]) 
# --- hareket yakalama ---
H={k[2:]:(Z[k].astype(float)[:-1],Z['r_'+k[2:]].astype(float)[:-1]/100) for k in Z.files if k.startswith('h_')}
def _faz(D):   # sol uyluk one en acik oldugu an = 0
    a=(D[:,14]@(BP[15]-BP[14]))[:,2]; n=len(a); f=np.fft.rfft(a); return -np.angle(f[1])/(2*pi)
FZ={k:_faz(v[0]) for k,v in H.items() if 'run' in k or 'walk' in k}
def klip(ad,p,dongu=True):
    D,R=H[ad]; n=len(D); x=(p%1)*n if dongu else min(max(p,0),n-1.001); i=int(x)%n; j=(i+1)%n; w=x-int(x); r=R[i]*(1-w)+R[j]*w; return D[i]*(1-w)+D[j]*w,np.array([r[0],r[1],0.])
def kos(p,v):
    """hiza gore yuru / kosu / depar karisimi, adimlar es zamanli"""
    L=((1.2,'m_walk_neutral_01'),(3.4,'m_run_slow_01'),(5.6,'m_run_neutral_01'),(9.,'m_run_fast_01')); v=min(max(v,1.2),8.99)
    for (a,x),(b,y) in zip(L,L[1:]):
        if v<=b:
            w=(v-a)/(b-a); D,r=klip(x,p+FZ[x]); E,q=klip(y,p+FZ[y]); return D*(1-w)+E*w,r*(1-w)+q*w
# --- prosedurel pozlar (eski iskelet noktalarindan gercek iskelete) ---
import mesh as M
AK={k:np.linalg.norm(OF[k]) for k in (15,16,19,20)}
def pro(d):
    """d: M.poz(...) ham parametreleri"""
    hipy,lean,fl,fr,al,ar,tl,tr,head=d; D=np.zeros((22,3,3)); D[:]=np.eye(3); kl=np.array([-lean[0],.5,lean[1]]); t=rv(np.cross([0,1,0],nz(kl))*1.0); a=np.arccos(np.clip(nz(kl)[1],-1,1)); ax=nz(np.cross([0,1,0],kl)) if a>1e-4 else np.array([1,0,0.]); tw=float(np.clip(-.24*(al[0]-ar[0]),-.5,.5))
    for k,w,q in ((0,.35,-.35),(1,.7,.2),(2,.95,.6),(3,1.1,1.),(4,.7,.4),(5,.15,0.)): D[k]=rv(np.array([0,tw*q,0]))@rv(ax*a*w)
    D[6]=D[10]=D[3]; R=np.array([0,hipy*.945,0.])
    def kol(k,p,yan):
        ust,dis,dir_=p; z=np.zeros(3); f=lambda q:M.kol(z,ust,dis,q,yan); e,h=f(dir_); _,h2=f(dir_+.3); d1,d2=e,h-e; b=(h2-e)-d2; D[k]=cer(d1,b)@C_[k]; D[k+1]=cer(d2,b)@C_[k+1]; D[k+2]=D[k+1]
    kol(7,al,1); kol(11,ar,-1)
    for k,f,tt,s in ((14,fl,tl,1),(18,fr,tr,-1)):
        h=R+D[0]@OF[k]; g=np.array([-f[0],f[1]+.017,f[2]]); n0=g-h; L=np.linalg.norm(n0); A,B=AK[k+1],AK[k+2]; L=min(L,A+B-.004); n=nz(n0); x=(A*A-B*B+L*L)/(2*L); y=math.sqrt(max(0,A*A-x*x)); one=nz(np.array([.22*s,0,1.])); o=nz(one-n*(n@one)); kn=h+n*x+o*y; D[k]=cer(kn-h,o)@C_[k]; D[k+1]=cer(h+n*L-kn,o)@C_[k+1]; D[k+2]=rv(np.array([0,.12*s,0]))@rv(np.array([tt,0,0])); D[k+3]=D[k+2]@rv(np.array([-.5*max(0,tt),0,0]))
    return D,R
class _Y:   # mesh.py poz fonksiyonlarini ham parametre dondurecek sekilde kullan
    pass
M.poz=lambda hipy,lean,fl,fr,al,ar,tl=0.,tr=0.,head=(0,0),x0=0.: (hipy,lean,fl,fr,al,ar,tl,tr,head)
# --- calimlar (saga cikis; '-' ile biten ad = sola, ayna) ---
CALIM={'cek':([(.90,(0,.12),(-.11,.085,.06),(.11,.085,-.02),(.25,.4,.8),(.25,.4,.8),0.,0.),
              (.86,(-.05,.10),(-.06,.36,.42),(.13,.085,-.03),(.6,.8,.7),(-.1,.7,.7),-.15,0.),
              (.86,(.05,.08),(.09,.37,.43),(.17,.085,-.05),(.5,.95,.6),(.1,.9,.6),-.1,.05),
              (.87,(.14,.10),(.25,.34,.40),(.26,.10,-.02),(.3,1.,.6),(.4,.8,.7),0.,.15),
              (.90,(.08,.14),(-.02,.12,.12),(.15,.085,.10),(.1,.5,.9),(.5,.5,.9),.2,0.)],.62),
 'makas':([(.90,(0,.12),(-.11,.085,.05),(.11,.085,-.04),(.2,.4,.8),(.3,.4,.8),0.,0.),
           (.86,(.05,.12),(.04,.30,.46),(.15,.085,-.08),(.7,.7,.7),(-.2,.7,.7),-.1,.1),
           (.85,(-.05,.13),(-.12,.40,.66),(.14,.085,-.12),(.9,.9,.6),(-.4,.9,.6),-.2,.2),
           (.84,(-.16,.12),(-.40,.16,.44),(.12,.085,-.10),(.6,1.1,.6),(-.1,1.,.6),0.,.15),
           (.86,(-.12,.14),(-.34,.085,.12),(.12,.16,.22),(.1,.8,.8),(.5,.7,.8),0.,.1),
           (.90,(.06,.18),(-.16,.085,-.10),(.18,.14,.44),(-.4,.4,1.),(.6,.4,1.),.4,-.1)],.72),
 'sahte':([(.90,(0,.10),(-.11,.085,.08),(.10,.18,-.20),(-.4,.4,.9),(.5,.4,.9),0.,.4),
           (.86,(-.07,-.03),(-.14,.085,.12),(.14,.56,-.58),(1.1,.95,.5),(-.9,.6,.6),0.,1.2),
           (.86,(-.04,.06),(-.14,.085,.06),(.10,.42,.02),(.6,.9,.6),(-.2,.7,.6),0.,.5),
           (.85,(.02,.10),(-.13,.085,.02),(.04,.36,.40),(.2,.8,.7),(.3,.7,.7),0.,-.1),
           (.87,(.14,.12),(-.16,.085,-.02),(.24,.24,.42),(.0,.7,.8),(.5,.8,.7),.1,0.),
           (.90,(.08,.16),(-.12,.10,.06),(.16,.085,.12),(-.2,.4,1.),(.5,.4,1.),.2,0.)],.78)}
def _ayna(k):
    h,l,fl,fr,al,ar,tl,tr=k; x=lambda f:(-f[0],f[1],f[2]); return (h,(-l[0],l[1]),x(fr),x(fl),ar,al,tr,tl)
CALIM.update({k+'-':([_ayna(q) for q in K],d) for k,(K,d) in list(CALIM.items())})

def _destek(d, agirlik):
    """Pelvisi destek ayağına taşı, bilek hedeflerini saha koordinatında koru."""
    h,l,fl,fr,al,ar,tl,tr,head=d
    def sabit(f): return f[0]+agirlik,f[1],f[2]
    D,R=pro((h,l,sabit(fl),sabit(fr),al,ar,tl,tr,head))
    R[0]=agirlik
    return D,R

# Son adım, kurma, topa değme, bacağın yükselmesi, gövdeyi çevirip
# vuran ayağın üstüne iniş. Burada ayak konumları kalçadan bağımsızdır.
_VURUS = [
    (.90,(.02,.14),(-.13,.12,.34),(.10,.24,-.36),(-.55,.35,1.),(.60,.35,1.),-.15,.7),
    (.83,(-.09,.04),(-.16,.085,.24),(.19,.69,-.64),(1.16,1.05,.54),(-.98,.58,.86),.0,1.24),
    (.86,(-.11,.09),(-.15,.085,.08),(.05,.145,.43),(.65,1.34,.42),(-.82,.61,.72),.0,.13),
    (.91,(-.105,.17),(-.13,.105,-.065),(-.075,.65,.72),(-.91,.99,.71),(1.15,.52,.64),.22,-.34),
    (.94,(-.02,.21),(-.12,.17,-.16),(-.18,.78,.60),(-1.0,.66,.72),(1.26,.38,.84),.55,-.02),
    (.895,(.03,.18),(-.11,.26,-.24),(.03,.11,.38),(-.30,.45,.9),(.45,.40,.9),.75,-.10)]

def _sut(p):
    # Film.vurus topu 0.24 s'de bırakır. Temas karesi SUT anahtarı 2/5.
    u=min(1.,max(0.,p))
    temas=.24/.58
    x=u+(.4-temas)*u*(1-u)/(temas*(1-temas))
    d=M.mixp(_VURUS,x)
    yuk=sin(pi*u)**2
    D,R=_destek(d,.069*yuk)
    # Omuzlar gerilir, kalça öne dönerken kollar dengeyi sağlar.
    sal=sin(2*pi*(u-temas))*yuk
    D[1:4]=rv(np.array([.065*yuk,.25*sal,0.]))@D[1:4]
    D[6:14]=rv(np.array([0.,.44*sal,.08*yuk]))@D[6:14]
    D[4:6]=rv(np.array([.28*yuk-.13*sal,0.,0.]))@D[4:6]
    return D,R

# Distinct football contacts and recoveries: wrap the foot around the ball,
# scoop underneath it, drive through it, or use the inside for a pass.
_VURUS_STIL={
 'plase': [
    _VURUS[0],
    (.84,(-.12,.08),(-.22,.085,.18),(.19,.49,-.43),(.95,1.08,.55),(-.65,.74,.73),.0,.68),
    (.86,(-.10,.06),(-.19,.085,.07),(.05,.145,.43),(.55,1.1,.62),(-.64,.65,.70),0.,.03),
    (.87,(-.08,.10),(-.15,.085,-.07),(-.24,.46,.62),(-.66,.95,.76),(.98,.61,.68),.18,-.20),
    (.91,(.04,.14),(-.11,.15,-.15),(-.30,.45,.55),(-.65,.65,.78),(.92,.43,.80),.35,.0),
    _VURUS[-1]],
 'asirtma': [
    _VURUS[0],
    (.86,(-.08,-.06),(-.15,.085,.13),(.15,.32,-.30),(.8,.80,.56),(-.50,.65,.76),0.,.60),
    (.86,(-.075,-.12),(-.15,.085,.07),(.05,.095,.40),(.64,.88,.64),(-.46,.75,.72),0.,-.25),
    (.88,(-.06,-.10),(-.14,.085,.03),(.04,.43,.58),(-.3,.68,.86),(.58,.66,.80),.1,-.5),
    (.90,(.0,.03),(-.13,.12,-.06),(.10,.32,.51),(-.4,.53,.88),(.50,.45,.9),.15,.1),
    _VURUS[-1]],
 'pas': [
    _VURUS[0],
    (.87,(-.07,.06),(-.15,.085,.12),(.13,.30,-.25),(.54,.72,.72),(-.35,.64,.83),0.,.45),
    (.87,(-.07,.085),(-.15,.085,.06),(.05,.145,.43),(.48,.83,.75),(-.4,.59,.74),0.,.08),
    (.89,(-.04,.12),(-.12,.085,-.02),(-.02,.30,.53),(-.38,.64,.84),(.5,.54,.84),.04,.0),
    (.90,(.02,.14),(-.12,.13,-.14),(.09,.18,.41),(-.35,.48,.9),(.45,.42,.9),.2,.1),
    _VURUS[-1]],
}
_VURUS_STIL['sert']=_VURUS
_VURUS_STIL['yerden']=[*_VURUS[:3],(.86,(-.08,.25),(-.15,.085,-.05),(.05,.34,.68),(-.70,.97,.65),(1.,.52,.70),.03,-.16),(.89,(0.,.24),(-.13,.15,-.15),(.08,.44,.60),(-.80,.65,.70),(1.,.43,.80),.25,-.05),_VURUS[-1]]
_ESLE=[0,1,2,3,4,5,10,11,12,13,6,7,8,9,18,19,20,21,14,15,16,17]
_AYNA=np.diag([-1.,1.,1.])
def _yansit(D,R):
    return _AYNA@D[_ESLE]@_AYNA,_AYNA@R
def _ozel_sut(ad,p):
    sol=ad.endswith('_sol'); ad=ad.removesuffix('_sol')
    u=min(1.,max(0.,p)); temas=.24/.58
    x=u+(.4-temas)*u*(1-u)/(temas*(1-temas))
    K=_VURUS_STIL.get(ad,_VURUS)
    g=sin(pi*u)**2
    D,R=_destek(M.mixp(K,x),(.075 if ad=='sert' else .045)*g)
    # Lean and ankle orientation are meaningfully different, including contact.
    eg,burgu={'plase':(.04,.38),'asirtma':(-.18,.10),'pas':(.025,.20),'yerden':(.115,.19),'sert':(.13,.34)}.get(ad,(.065,.25))
    D[1:4]=rv(np.array([eg*g,burgu*sin(2*pi*(u-temas))*g,0.]))@D[1:4]
    ac={'plase':-.55,'asirtma':.33,'pas':-.75,'yerden':-.18,'sert':0.}.get(ad,0.)
    D[20:22]=rv(np.array([0.,ac*g,0.]))@D[20:22]
    D[4:6]=rv(np.array([(-.04 if ad=='yerden' else .05)*g,0.,0.]))@D[4:6]
    return _yansit(D,R) if sol else (D,R)

# Kalecinin sağa atlayışı. Dış ayakla itiş, önce alttaki elin uzanması,
# üstteki dizin toplanması ve düşüşte omuzla darbe sönümleme.
_ATLAYIS = [
    (.765,(0.,.14),(-.24,.085,.05),(.24,.085,.05),(.60,.82,.70),(.60,.82,.70),0.,0.),
    (.72,(.115,.19),(-.34,.085,-.08),(.22,.16,.21),(.74,.60,.98),(.75,1.21,.48),.14,.15),
    (.83,(.135,.12),(-.25,.105,-.22),(.15,.23,.15),(1.42,.43,.84),(1.94,1.10,.32),.56,.53),
    (.89,(.085,.065),(-.20,.285,-.30),(.14,.185,.02),(2.18,.22,.66),(2.60,.66,.24),.93,.60),
    (.89,(.035,.04),(-.25,.37,-.25),(.11,.12,-.07),(2.68,.01,.32),(2.92,.31,.14),1.02,.64),
    (.89,(.005,.04),(-.27,.405,-.29),(.115,.11,-.13),(2.88,-.12,.25),(3.00,.09,.11),.98,.73),
    (.87,(.005,.155),(-.27,.45,-.27),(.075,.175,-.25),(1.68,-.12,1.0),(2.59,-.035,.65),.92,.56)]

def _ucus(p,roll):
    yan=1. if roll>=0 else -1.
    # İlk beş aralık havada. Son aralıkta Film dönüşü sürdürürken
    # faz 1'de sabit kalır. Bu yüzden inişi açısal konuma bağla.
    inis=min(1.,max(0.,(abs(roll)-1.29)/.21))
    q=M.mixp(_ATLAYIS,(5*min(1.,max(0.,p))+inis)/6.)
    if yan<0: q=(*_ayna(q[:8]),q[8])
    D,R=pro(q)
    D[4:6]=rv(np.array([.06,-.39*yan*p,-.31*yan*p]))@D[4:6]
    return D,R

_MUDAHALE = [
    M.HAM[0],
    (.755,(.045,.215),(-.22,.085,-.075),(.24,.25,.38),(.55,.88,.76),(.29,.86,.66),.19,-.26),
    (.66,(.03,.18),(-.20,.11,-.21),(.24,.205,.62),(.96,.98,.74),(-.54,.90,.77),.49,-.18),
    (.53,(-.12,.115),(-.21,.095,-.35),(.25,.11,.76),(1.12,1.0,.46),(-.85,.99,.66),.77,-.15)]

def _hamle(p):
    D,R=_destek(M.mixp(_MUDAHALE,p),.095*p)
    D[1:4]=rv(np.array([0.,.28*p,.11*p]))@D[1:4]
    D[4:6]=rv(np.array([.21*p,0.,0.]))@D[4:6]
    return D,R

def _dokun(D,R,p):
    """Film.ayak ile aynı faz. Sol ayağın içi yaklaşır, dokunur ve geri çekilir."""
    f=(p+.5)%1-.5
    if abs(f)>=.17: return
    w=.5+.5*cos(pi*f/.17)
    h=R+D[0]@OF[14]
    diz=h+D[14]@OF[15]
    eski=diz+D[15]@OF[16]
    hedef=np.array([.100,.194,.128+1.10*f])
    v=eski+w*(hedef-eski)-h
    n=nz(v)
    a,b=AK[15],AK[16]
    boy=min(a+b-.001,max(abs(a-b)+.001,np.linalg.norm(v)))
    x=(a*a-b*b+boy*boy)/(2*boy)
    # Diz yönünü yakalama klibinden al. İki kemiğin de uzunluğu sabit.
    eksen=nz(eski-h)
    yon=nz((diz-h)-eksen*((diz-h)@eksen))
    yon=nz(yon-n*(yon@n))
    yeni=n*x+yon*math.sqrt(max(0.,a*a-x*x))
    for k,eski_v,yeni_v in ((14,diz-h,yeni),(15,eski-diz,n*boy-yeni)):
        u0,u1=nz(eski_v),nz(yeni_v)
        eks=np.cross(u0,u1)
        D[k]=rv(nz(eks)*math.atan2(np.linalg.norm(eks),u0@u1))@D[k]
    ayak=rv(np.array([-.31,-.34,0.]))
    D[16:18]=orto((1-w)*D[16:18]+w*ayak)

def _denge(D,R,ad,p,v,don,ivme):
    """Koşu klibinin üstüne diz çekişi, topuk toplama ve kol sürüşü."""
    top=ad in ('sur','sur_v3','depar_top','kontrollu')
    faz=2*pi*p
    hiz=min(1.,max(0.,(v-1.)/7.))
    guc=.13 if ad=='yuru' else min(1.,max(0.,(v-.65)/2.8))
    yuk=sin(faz)
    sal=cos(faz-.10)
    R[0]+=(.015+.015*guc)*yuk
    egim=guc*((.105 if top else .085)+.068*hiz+.105*ivme+.022*cos(2*faz))
    burgu=(.04+.13*guc)*sal
    cevap=don*.62
    D[1:4]=rv(np.array([egim,burgu,.06*yuk*guc]))@D[1:4]
    D[6:14]=rv(np.array([0.,burgu,.06*yuk*guc-cevap*.4]))@D[6:14]
    for k,s in ((7,1.),(11,-1.)):
        # Omuz önce yön değiştirir. Dirsek onu biraz arkadan izler.
        ac=(.10 if top else .035)+abs(don)*.52
        sprint=0. if top else max(0.,(hiz-.5)*2)
        cek=guc*(s*sal*(.48+.07*ivme)+.05-.15*sprint)
        dirsek=guc*(s*cos(faz-.34)*(.46-.29*sprint)-.07-.15*sprint)
        D[k]=rv(np.array([cek,0.,s*ac-cevap]))@D[k]
        D[k+1:k+3]=rv(np.array([dirsek,s*.06,s*ac-cevap]))@D[k+1:k+3]
        # Yalnızca boşta kalan ayağı topla. Yük altındaki bacağın
        # basış anı klipten gelir, topla teması ise aşağıdaki IK belirler.
        j=k+7
        diz=guc*max(0.,s*cos(faz+.40))**2
        topuk=guc*max(0.,-s*sin(faz+.46))**2
        D[j]=rv(np.array([-(.115+.035*hiz)*diz,0.,0.]))@D[j]
        D[j+1]=rv(np.array([(.22-.075*hiz)*topuk+.04*diz,0.,0.]))@D[j+1]
    D[4:6]=rv(np.array([.055+.05*cos(faz) if top else -.035*guc,0.,-cevap]))@D[4:6]
    if top:
        # Topa basışta baş sakin, boş kol virajın dışına açılır.
        # Leğen kemiğini ve destek ayağını sabit bırak.
        denge = -.46*don
        D[1:4] = rv(np.array([0.,-.28*burgu,denge])) @ D[1:4]
        D[4:6] = rv(np.array([-.045*cos(faz),0.,-.28*don])) @ D[4:6]
        dis = 7 if don < 0 else 11
        D[dis:dis+3] = rv(np.array([0.,0.,-1.2*don])) @ D[dis:dis+3]
        if ad=='sur': _dokun(D,R,p)
        else:
            # Two disjoint contact windows, no switching foot abruptly at half-cycle.
            _dokun(D,R,p)
            if abs((p%1)-.5)<.17:
                A,B=_yansit(D,R); _dokun(A,B,p-.5); D[:],R[:]=_yansit(A,B)

def _savun(p,v):
    """Alçak savunma duruşu, kısa yan adım ve çapraz kol dengesi."""
    a=2*pi*p
    hiz=min(1.,max(0.,v/3.5))
    yuk=sin(a)
    gen=.219+.036*hiz
    def ayak(s):
        adim=max(0.,s*yuk)**2
        return (-s*(gen-.064*adim),.085+(.055+.045*hiz)*adim,.042*s+.048*adim)
    def kol(s):
        return (.11+s*.31*cos(a-.26),.70+s*.20*yuk,.68-s*.21*cos(a-.43))
    return _destek((.824-.024*hiz-.023*yuk*yuk,(.053*yuk,.194),
                    ayak(1),ayak(-1),kol(1),kol(-1),0.,0.,(0.,0.)),
                   -(.053+.031*hiz)*yuk)

def _omuz_dengesi(D,temas):
    """İmzalı yerel X yönünde yük. Kalça ve iki ayak koşu klibinde kalır."""
    t=max(-1.,min(1.,float(temas)))
    a=abs(t)
    if a<1e-7: return
    # Göğüs temastan kaçar, boyun bakışı ufka geri getirir. D matrisleri
    # dünya eksenlerindedir; omurganın her parçası ayrı ağırlık alır.
    egim=np.array([.10*a,.16*t,-.31*t])
    for j,w in ((1,.53),(2,.87),(3,1.),(4,.43),(5,.12)):
        D[j]=rv(egim*w)@D[j]
    for k,s in ((7,1.),(11,-1.)):
        dis=t*s>0
        # Darbeyi alan kol dirseğini kaburga hizasına toplar. Diğer kol
        # yana açılır. Koşu salınımını koruyarak kemikleri hedefe döndür.
        D[k-1]=rv(egim+np.array([0.,0.,s*(.19 if dis else -.07)*a]))@D[k-1]
        ust,alt=((.84,-.52,-.13),(.66,-.08,.74)) if dis else (
            (.24,-.91,.30),(.06,-.01,1.))
        for j,(x,y,z) in ((k,ust),(k+1,alt)):
            eski=nz(D[j]@OF[j+1])
            hedef=nz(np.array([s*x,y,z])+.28*eski)
            eks=np.cross(eski,hedef)
            aci=math.atan2(np.linalg.norm(eks),eski@hedef)
            cevir=rv(nz(eks)*aci*a*(.82 if dis else .92))
            D[j]=cevir@D[j]
            if j==k+1: D[j+1]=cevir@D[j+1]

def _ayak_mudahale(p,sol=False):
    """Ayakta top dürtme. Destek tabanı yerinde, en uzun erişim p=.48."""
    u=max(0.,min(1.,float(p)))
    def gec(a,b):
        x=max(0.,min(1.,(u-a)/(b-a)))
        return x*x*(3-2*x)
    # Topu yoklamadan önce ağırlığı destek bacağına bindir. Uzanırken
    # kalça öne gelir, dönüşte ayak sürtünmesin diye diz yeniden toplanır.
    yuk=gec(0,.19)-gec(.19,.48)
    uzan=gec(.115,.48)-gec(.48,.89)
    cek=gec(.48,.71)-gec(.71,.95)
    atalet=gec(.16,.55)-gec(.55,1.)
    x=.065*yuk+.026*uzan+.046*cek
    z=-.022*yuk+.165*uzan+.038*cek
    h=.82-.041*yuk-.096*uzan-.052*cek
    destek=(-.222,.085,.042-z)
    ayak=(.222-.101*uzan-.033*cek,
          .085+.060*yuk+.020*uzan+.072*cek,
          -.042+.702*uzan-.042*yuk-z)
    govde=(-.047*yuk+.065*atalet,.18+.047*yuk+.056*atalet)
    sol_kol=(.41+.18*yuk-.83*atalet,.70+.40*atalet,.49+.18*yuk)
    sag_kol=(-.19+.30*yuk+.93*atalet,.70-.27*uzan,.87-.31*atalet)
    D,R=_destek((h,govde,destek,ayak,sol_kol,sag_kol,0.,
                 -.14*uzan-.09*yuk-.065*cek,(0.,0.)),x)
    # _destek çözerken z kadar geri alınan bilekleri yerlerine getir.
    R[2]=z
    D[20:22]=rv(np.array([0.,.21*uzan,0.]))@D[20:22]
    D[4:6]=rv(np.array([.13*uzan,-.12*atalet,0.]))@D[4:6]
    return _yansit(D,R) if sol else (D,R)

def _ilk_kontrol(p,v):
    """Plant, open the receiving foot, cushion the ball, then accelerate.
    Phase .40 is contact. Bone lengths remain fixed in the FK/IK pipeline."""
    u=min(1.,max(0.,p))
    D,R=_savun(.10+u*.44,max(1.,v*.5))
    E,S=kos((u-.40)*.8,min(4.4,max(1.2,v)))
    w=(1.-math.cos(pi*max(0.,(u-.43)/.57)))*.5
    D=orto(D*(1-w)+E*w); R=R*(1-w)+S*w
    _dokun(D,R,(u-.40)*.5)
    eg=math.sin(pi*u)
    D[1:4]=rv(np.array([.14*eg,.10*eg,0.]))@D[1:4]
    D[4:6]=rv(np.array([.12*eg,0.,0.]))@D[4:6]
    return D,R

_GOL_POZLARI=('gol_kulak','gol_alkis','gol_uzuntu')

def _jest_kol(D,P,k,s,bilek,dirsek,parmak,avuc):
    """Bileğin hedefinden omuz ve dirseği çöz. Avuç, önkoldan bağımsız döner."""
    v=bilek-P[k]
    n=nz(v)
    a,b=np.linalg.norm(OF[k+1]),np.linalg.norm(OF[k+2])
    l=max(abs(a-b)+.006,min(a+b-.004,np.linalg.norm(v)))
    x=(a*a+l*l-b*b)/(2*l)
    u=nz(dirsek-n*(dirsek@n))
    ust=n*x+u*math.sqrt(max(0.,a*a-x*x))
    alt=n*l-ust
    # Dirsek kıvrımının iç yüzü, bilek doğrultusuna bakar.
    D[k]=cer(ust,alt)@C_[k]
    D[k+1]=cer(alt,-ust)@C_[k+1]
    # Modelin nötr parmak ekseni ve el sırtının normali.
    bicim=cer(np.array([.57*s,-.805,.17]),np.array([.78*s,.59,.20]))
    D[k+2]=cer(parmak,avuc)@bicim.T

def _gol_jesti(ad,p):
    """Gol sonrası tek seferlik tepki. İki krampon da zemine basar."""
    u=min(1.,max(0.,float(p)))
    def gec(a,b):
        w=min(1.,max(0.,(u-a)/(b-a)))
        return w*w*(3.-2.*w)
    haz=gec(0.,.095)-gec(.095,.235)
    nefes=sin(4*pi*u)
    if ad=='gol_kulak':
        kulak=gec(.015,.285)-gec(.575,.785)
        isaret=gec(.07,.355)-gec(.585,.815)
        yuk=gec(.55,.725)-gec(.725,.855)
        asagi=gec(.72,.85)-gec(.85,1.)
        agir=-.044*kulak+.037*asagi
        h=.904-.040*haz+.018*kulak+.014*yuk-.070*asagi+.005*nefes
        egim=(.055*kulak-.047*asagi,.048+.05*haz-.067*kulak+.077*asagi)
        bas=np.array([-.175*kulak+.19*asagi,.285*kulak-.105*asagi,.215*kulak])
        burgu=.19*kulak-.20*asagi
    elif ad=='gol_alkis':
        alkis=gec(.0,.22)-gec(.84,1.)*.42
        ritim=sin(pi*(u-.26)/.186)**2
        acik=1.-(1.-ritim)**2
        agir=.038*sin(2*pi*u)
        h=.905-.02*haz+.014*alkis-.021*alkis*(1.-ritim)
        egim=(-.023*nefes,.026+.05*haz-.029*alkis)
        bas=np.array([-.115*alkis+.089*ritim,.14*nefes,.054*nefes])
        burgu=.10*nefes
    else:
        tut=gec(.055,.375)-gec(.865,1.)*.15
        son=gec(.45,.945)
        agir=.035*tut-.057*son
        h=.91-.026*haz+.01*tut-.046*son
        egim=(-.023*tut,.04-.075*tut+.178*son)
        bas=np.array([-.31*tut+.829*son,.225*sin(6*pi*u)*tut,-.071*tut])
        burgu=-.105*tut+.115*son
    gevsek=(.22,.32,.66)
    D,R=_destek((h,egim,(-.153,.085,.064),(.153,.085,-.064),
                 gevsek,gevsek,0.,0.,(0.,0.)),agir)
    for j,w in ((1,.48),(2,.81),(3,1.)):
        D[j]=rv(np.array([0.,burgu*w,0.]))@D[j]
    D[4]=rv(.54*bas)@D[4]
    D[5]=rv(bas)
    D[6]=D[10]=D[3]
    P=fk(D,R)
    for k,s in ((7,1.),(11,-1.)):
        omuz=P[k]
        bos=omuz+np.array([s*.092,-.442,.215])
        el=np.array([s*.11,-.51,.86])
        dis=np.array([s,0.,0.])
        if ad=='gol_kulak' and s>0:
            # Sol kolu tribüne uzat, sonra geriye açarak gücü dengele.
            bilek=bos+isaret*np.array([.302,.666+.051*nefes,.101])
            bilek+=np.array([.23,.151,-.292])*asagi
            parmak=el+isaret*np.array([.76,.95,-.38])
            dirsek=np.array([.73,-.95,-.55])
            avuc=dis+isaret*np.array([-1.,1.,-.25])
        elif ad=='gol_alkis':
            # Avuçlar göğüs önünde birleşir. Şaklama anından sonra hızlı ayrılır.
            hedef=P[3]+np.array([s*(.046+.169*acik),.179+.041*nefes,.422-.101*acik])
            bilek=bos+(hedef-bos)*alkis
            dirsek=np.array([.74*s,-.93,-.38])
            parmak=el+alkis*np.array([-.17*s,1.36,-.31])
            avuc=dis
        else:
            kul=ad=='gol_kulak'
            w=kulak if kul else tut
            hedef=P[5]+D[5]@np.array([s*(.143 if kul else .119),.012 if kul else .102,
                                       -.024 if kul else .05])
            bilek=bos+(hedef-bos)*w+np.array([s*.068,0.,.103])*4*w*(1.-w)
            dirsek=np.array([s,-.54+.73*w,-.43+(.62 if kul else 1.14)*w])
            parmak=el+np.array([-.165*s,1.51,-.59 if kul else -1.18])*w
            avuc=dis+np.array([0.,.14,.34 if kul else .13])*w
            if kul:
                # Önce yukarı yüklenir, sonra dirseği böğrüne doğru çeker.
                cek=gec(.575,.785)
                bilek+=np.array([-.046*cek,.538*cek+.282*yuk-.128*asagi,.063*cek+.054*yuk])
                parmak+=np.array([.08,1.42,-.46])*cek
        _jest_kol(D,P,k,s,bilek,dirsek,parmak,avuc)
    return D,R

def poz(ad,p,v=4.,don=0.):
    if ad in _GOL_POZLARI: return _gol_jesti(ad,p)
    if ad in ('ayak_mudahale','ayak_mudahale_sol'):
        return _ayak_mudahale(p,ad.endswith('_sol'))
    if ad=='ilk_kontrol': return _ilk_kontrol(p,v)
    if ad.startswith('vurus_'): return _ozel_sut(ad[6:],p)
    if ad=='depar_top': return kos(p,min(8.99,v))
    if ad=='sur_v3': return kos(p,min(6.3,v))
    if ad=='kontrollu': return kos(p,min(3.4,v))
    if ad=='ilk_kontrol_sag':
        D,R=_ilk_kontrol(p,v); return _yansit(D,R)
    if ad=='sut': return _sut(p)
    if ad=='ucus': return _ucus(p,don)
    if ad=='hamle': return _hamle(p)
    if ad in ('sahte','sahte-'):
        u=min(1.,max(0.,p))
        return _destek(M.mixp(CALIM[ad][0],u),(.058 if ad=='sahte' else -.058)*sin(pi*u)**2)
    if ad in CALIM: return pro(M.mixp(CALIM[ad][0],p))
    if ad=='kos': return kos(p,v)
    if ad=='sur': return kos(p,min(v,4.4))
    if ad=='yuru': return kos(p,1.2)
    if ad=='bekle':
        D,r=klip('m_idle_breathe_01',p*.45); E,q=pro(M.bekle(p)); w=.45; return D*(1-w)+E*w,r*(1-w)+q*w
    if ad=='dur': return _savun(p,v)
    if ad=='kaleci': return pro(M.KALECI(p))
    if ad=='sevinc': return pro(M.sevin(p))
    K={'yikil':M.YIKIL,'diz':M.DIZ}[ad]; D,R=pro(M.mixp(K,p))
    if ad in('yikil','diz'):   # eller basin iki yaninda
        w=min(1,max(0,(p-.25)/.6)); w=w*w*(3-2*w)
        for k,s in ((7,1),(11,-1)):
            for _ in range(2):
                P=fk(D,R); hd=P[5]+D[5]@np.array([.085*s,.13,.02]); sh=P[k]; dr=nz(np.array([.80*s,.55,.45])); el=sh+dr*np.linalg.norm(OF[k+1]); d2=nz(hd-el); b=d2-dr*(d2@dr); A=cer(dr,b)@C_[k]; B=cer(d2,b)@C_[k+1]
                D[k]=orto(D[k]*(1-w)+A*w); D[k+1]=orto(D[k+1]*(1-w)+B*w); D[k+2]=D[k+1]
    return D,R
def fk(D,R):
    P=np.zeros((22,3)); P[0]=R
    for k in range(1,22): P[k]=P[UST[k]]+D[UST[k]]@OF[k]
    return P
_st={}
def hazir(ad,p,v,bas=0.,anahtar=None,t=None,don=0.,temas=0.):
    """Son kemik matrisleri. temas: yerel X yönünde omuz yükü (-1…1)."""
    D,R=poz(ad,p,v,don); D=orto(D)
    yat=don
    don=max(-.22,min(.22,don)) if ad in ('kos','sur','yuru','dur','sut','hamle','ilk_kontrol','ilk_kontrol_sag','depar_top','sur_v3','kontrollu') or ad.startswith('vurus_') else 0.
    s=_st.get(anahtar) if anahtar is not None and t is not None else None
    dt=t-s['t'] if s else None
    devam=s is not None and 0<=dt<=.10
    ivme=0.
    if devam:
        hedef=max(-1.,min(1.,(v-s['v'])/(12.*max(dt,.001))))
        ivme=s['ivme']+(hedef-s['ivme'])*(-math.expm1(-8.*dt))
    if ad in ('kos','sur','yuru','sur_v3','depar_top','kontrollu'): _denge(D,R,ad,p,v,don,ivme)
    if anahtar is not None and t is not None:
        if devam:
            if ad!=s['ad']:
                s['of']=Rotation.from_matrix(s['D']@D.transpose(0,2,1)).as_rotvec()
                s['or']=s['R']-R; s['t0']=s['t']
            if 't0' in s:
                u=(t-s['t0'])/(.085 if ad.startswith(('vurus_','ilk_kontrol','ayak_mudahale')) else .12 if ad in('sut','hamle','sur','kos','yuru','ucus','sur_v3','kontrollu','depar_top') else .24); w=1-u*u*(3-2*u) if u<1 else 0
                if w>0: D=Rotation.from_rotvec(s['of']*w).as_matrix()@D; R=R+s['or']*w
                else: s.pop('t0')
            ba=s['bas']+(bas-s['bas'])*(-math.expm1(-6.*(t-s['t'])))
        else: s={}; ba=bas
        s.update(t=t,ad=ad,D=D,R=R,bas=ba,v=v,ivme=ivme); _st[anahtar]=s; bas=ba
    # Omuz etkisi geçiş önbelleğine yazılmaz; yük kalkınca kalıntı bırakmaz.
    D=D.copy()
    if temas: _omuz_dengesi(D,temas)
    D[4]=rv(np.array([0,bas*.4,0]))@D[4]; D[5]=rv(np.array([0,bas*.85,0]))@D[5]
    P=fk(D,R)
    # eng.rot yön değiştirmede oyuncuyu tümüyle yatırıyor. Zemini bu son
    # dönüşte ölç, basan ayağı çime gömmeden koşunun havada kaldığı anı koru.
    zemin=P[:,1]+math.tan(don)*P[:,0]
    alt=min(zemin[17],zemin[21],zemin[16]-.085,zemin[20]-.085)
    P[:,1]-=min(0,alt) if ad in('kos','sur','ucus','sevinc','sur_v3','depar_top','kontrollu') else alt
    if ad=='ucus' and abs(yat)>1.:
        # Yere inişte omuz ya da eldiven çimin altına girmesin.
        # Dünya dikeyini ters dönüşle uygula, yanal uzanış sabit kalır.
        dik=np.array([sin(yat),cos(yat),0.])
        alt=min(P[[7,8,9,11,12,13,15,16,17,19,20,21]]@dik)
        P+=max(0.,-.086-alt)*min(1.,(abs(yat)-1.)/.36)**2*dik
    M_=np.zeros((22,12),'f4'); T=P-np.einsum('kij,kj->ki',D,BP); M_.reshape(22,3,4)[:,:,:3]=D; M_.reshape(22,3,4)[:,:,3]=T; return M_
# --- kisi listesi: kafa, govde, forma ---
BIZ=dict(ust='f3f5f7',kol='f3f5f7',serit='12305c',sort='12305c',corap='f3f5f7',yazi='12305c',syazi='f3f5f7',sponsor='futjeton.net'); RAK=dict(ust='b80f1d',kol='b80f1d',serit='2e060c',gecis='5d0710',sort='b80f1d',corap='b80f1d',yazi='ffffff',sponsor='RAKİP',kontur='2e060c')
KAL=dict(ust='f2a20f',kol='f2a20f',serit='1a1408',sort='1a1408',corap='f2a20f',yazi='1a1408',syazi='f2a20f',sponsor='futjeton.net'); KAL2=dict(ust='18a058',kol='18a058',serit='07150d',sort='07150d',corap='18a058',yazi='ffffff',sponsor='RAKİP'); HAK=dict(ust='1b1d22',kol='1b1d22',serit='d9e021',sort='15171b',corap='1b1d22',yazi='d9e021',sponsor='')
# Both sides share a single outfield rig. Shirt order never changes stature.
# Keep the keeper reach calibrated to the dive animation.
KR=['f2f2f2','ff5a1f','c8f02a','16181c','28b4f0','ffd23a']; KISI={}
for i,(n,h) in enumerate(zip(('10','7','11','4','5','9','3','6','8'),(0,6,1,13,4,11,7,14,9))): KISI['b'+n]=(h,i%2,BIZ,n,KR[i%6],1.0)
for i,(n,h) in enumerate(zip(('10','7','11','4','5','9','3','6','8'),(8,1,5,12,15,4,3,10,2))): KISI['k'+n]=(h,(i+1)%2,RAK,n,KR[(i+2)%6],1.0)
KISI['gk']=(12,0,KAL2,'1','f2f2f2',1.05); KISI['bgk']=(14,1,KAL,'1','f2f2f2',1.05); KISI['hk']=(9,0,HAK,'','16181c',1.0)
KN=22; YAKIN=None   # bir filmde yakindan gorunecek oyuncular (None: hepsi)
def ag(h,g,sut):
    """govde+kafa tek mesh; kesimli sac ucgenleri sonda"""
    q={a:Z[f'g{g}_{a}'] for a in ('V','N','UV','W','T')}; k={a:Z[f'k{h}_{a}'] for a in ('V','N','UV','W','T','O')}; O=k['O']; n=len(q['V'])
    y_=k['V'][:,1]; k['V']=k['V']-k['N']*(1.1*np.clip((151.5-y_)/3.5,0,1))[:,None]; tut=y_[k['T']].max(1)>145.5; k['T']=k['T'][tut]; O=O[tut]      # formanin altindaki boyun derisi disari tasmasin
    ub=np.stack([np.clip(q['UV'][:,0],0,1),1-np.clip(q['UV'][:,1],0,1)],1); sac=np.zeros(len(k['V']),bool); sac[np.unique(k['T'][O])]=True; uk=k['UV'].copy(); uk=uk-np.floor(np.where((uk>1)|(uk<0),uk,0)); uk[:,1]=1-uk[:,1]
    ub[:,0]/=sut; uk[:,0]=(uk[:,0]+1+sac)/sut; W=np.concatenate([q['W'],k['W']]); ix=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,ix,1); w/=w.sum(1,keepdims=True)
    return dict(V=np.concatenate([q['V'],k['V']]).astype('f4')/100,N=np.concatenate([q['N'],k['N']]).astype('f4'),UV=np.concatenate([ub,uk]).astype('f4'),T=np.concatenate([q['T'],k['T'][~O]+n,k['T'][O]+n]).astype('i4'),I=ix.astype('u1'),W=w.astype('f4'),kes=len(q['T'])+int((~O).sum()) if O.any() else 0)
def doku(kit):
    import cv2; h,g,tk,no,ay,_=KISI[kit]; d=KOK+'/doku/'; os.makedirs(d,exist_ok=True); y=f'{d}{kit}'
    if not os.path.exists(y+'_n.jpg'):
        import insan_doku as X; a,n=X.forma(g,h,tk,no,ay,eldiven='gk' in kit); cv2.imwrite(y+'_c.jpg',a[...,2::-1],[1,88]); cv2.imwrite(y+'_a.png',a[...,3]); cv2.imwrite(y+'_n.jpg',n[...,::-1],[1,88])
    c=cv2.imread(y+'_c.jpg')[...,::-1]; a=cv2.imread(y+'_a.png',0); n=cv2.imread(y+'_n.jpg')[...,::-1]; return np.ascontiguousarray(np.dstack([c,a])),np.ascontiguousarray(n)
