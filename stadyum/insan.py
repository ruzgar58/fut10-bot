"""Gercek insan oyuncular: dokulu Rocketbox (MIT) govde/kafa + hareket yakalama + prosedurel futbol hareketleri."""
import numpy as np,os,math
from math import sin,cos,pi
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
def poz(ad,p,v=4.):
    if ad in CALIM: return pro(M.mixp(CALIM[ad][0],p))
    if ad=='kos': return kos(p,v)
    if ad=='sur': return kos(p,min(v,4.4))
    if ad=='yuru': return kos(p,1.2)
    if ad=='bekle':
        D,r=klip('m_idle_breathe_01',p*.45); E,q=pro(M.bekle(p)); w=.45; return D*(1-w)+E*w,r*(1-w)+q*w
    if ad=='dur': return pro(M.yengec(p))
    if ad=='kaleci': return pro(M.KALECI(p))
    if ad=='sevinc': return pro(M.sevin(p))
    K={'yikil':M.YIKIL,'diz':M.DIZ,'sut':M.SUT,'hamle':M.HAM,'ucus':M.UCUS}[ad]; D,R=pro(M.mixp(K,p))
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
def hazir(ad,p,v,bas=0.,anahtar=None,t=None):
    """son kemik matrisleri; poz degisince .22 sn yumusak gecis, bas topa bakar"""
    D,R=poz(ad,p,v); D=orto(D)
    if anahtar is not None:
        s=_st.get(anahtar)
        if s and 0<=t-s['t']<=.05:
            gr=lambda a:'k' if a in('kos','sur','yuru') else a
            if gr(ad)!=gr(s['ad']): s['of']=np.einsum('kij,klj->kil',s['D'],D); s['or']=s['R']-R; s['t0']=s['t']
            if 't0' in s:
                u=(t-s['t0'])/(.12 if ad in('sut','hamle') else .24); w=1-u*u*(3-2*u) if u<1 else 0
                if w>0: Q=orto(np.eye(3)*(1-w)+s['of']*w); D=Q@D; R=R+s['or']*w
                else: s.pop('t0')
            ba=s['bas']+(bas-s['bas'])*.18
        else: s={}; ba=bas
        s.update(t=t,ad=ad,D=D,R=R,bas=ba); _st[anahtar]=s; bas=ba
    D=D.copy(); D[4]=rv(np.array([0,bas*.4,0]))@D[4]; D[5]=rv(np.array([0,bas*.85,0]))@D[5]
    P=fk(D,R); alt=min(P[17][1],P[21][1],P[16][1]-.085,P[20][1]-.085)
    if ad not in('ucus','sevinc','kos','sur') or alt<-.02: P[:,1]-=min(0,alt) if ad in('kos','sur','ucus','sevinc') else alt
    M_=np.zeros((22,12),'f4'); T=P-np.einsum('kij,kj->ki',D,BP); M_.reshape(22,3,4)[:,:,:3]=D; M_.reshape(22,3,4)[:,:,3]=T; return M_
# --- kisi listesi: kafa, govde, forma ---
BIZ=dict(ust='f3f5f7',kol='f3f5f7',serit='12305c',sort='12305c',corap='f3f5f7',yazi='12305c',syazi='f3f5f7',sponsor='futjeton.net'); RAK=dict(ust='b80f1d',kol='b80f1d',serit='2e060c',gecis='5d0710',sort='b80f1d',corap='b80f1d',yazi='ffffff',sponsor='RAKİP',kontur='2e060c')
KAL=dict(ust='f2a20f',kol='f2a20f',serit='1a1408',sort='1a1408',corap='f2a20f',yazi='1a1408',syazi='f2a20f',sponsor='futjeton.net'); KAL2=dict(ust='18a058',kol='18a058',serit='07150d',sort='07150d',corap='18a058',yazi='ffffff',sponsor='RAKİP'); HAK=dict(ust='1b1d22',kol='1b1d22',serit='d9e021',sort='15171b',corap='1b1d22',yazi='d9e021',sponsor='')
KR=['f2f2f2','ff5a1f','c8f02a','16181c','28b4f0','ffd23a']; KISI={}
for i,(n,h) in enumerate(zip(('10','7','11','4','5','9','3','6','8'),(0,6,1,13,4,11,7,14,9))): KISI['b'+n]=(h,i%2,BIZ,n,KR[i%6],.985+.012*((i*5)%6-2))
for i,(n,h) in enumerate(zip(('10','7','11','4','5','9','3','6','8'),(8,1,5,12,15,4,3,10,2))): KISI['k'+n]=(h,(i+1)%2,RAK,n,KR[(i+2)%6],.985+.012*((i*7+3)%6-2))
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
