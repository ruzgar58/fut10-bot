"""Minyatur futbolcu maketleri: her parca SDF'den ayri mesh."""
import numpy as np
from skimage.measure import marching_cubes
P=np.array
def cap(a,b,ra,rb=None):
    a,b=P(a,float),P(b,float); rb=ra if rb is None else rb
    def f(p):
        ba=b-a; h=np.clip(((p-a)@ba)/(ba@ba),0,1)
        return np.linalg.norm(p-a-h[...,None]*ba,axis=-1)-(ra+(rb-ra)*h)
    f.b=(np.minimum(a,b)-max(ra,rb),np.maximum(a,b)+max(ra,rb)); return f
def ell(c,r):
    c,r=P(c,float),P(r,float)
    def f(p):
        q=(p-c)/r; k0=np.linalg.norm(q,axis=-1); k1=np.linalg.norm(q/r,axis=-1)+1e-9
        return k0*(k0-1)/k1
    f.b=(c-r,c+r); return f
def smin(fs,k):
    def f(p):
        d=fs[0](p)
        for g in fs[1:]:
            e=g(p); h=np.clip(.5+.5*(e-d)/k,0,1); d=e*(1-h)+d*h-k*h*(1-h)
        return d
    f.b=(np.min([g.b[0] for g in fs],0)-k*.3,np.max([g.b[1] for g in fs],0)+k*.3); return f
def cut(f0,g):
    def f(p): return np.maximum(f0(p),g(p))
    f.b=f0.b; return f
def lathe(prof):   # (r,y) cokgen kesit
    pr=P(prof,float)
    def f(p):
        q=np.stack([np.hypot(p[...,0],p[...,2]),p[...,1]],-1)
        d=np.full(q.shape[:-1],1e9); ins=np.zeros(q.shape[:-1],bool); n=len(pr)
        for i in range(n):
            a,b=pr[i],pr[(i+1)%n]; ba=b-a; h=np.clip(((q-a)@ba)/(ba@ba),0,1)
            d=np.minimum(d,np.linalg.norm(q-a-h[...,None]*ba,axis=-1))
            c=((a[1]>q[...,1])!=(b[1]>q[...,1])); 
            x=(b[0]-a[0])*(q[...,1]-a[1])/((b[1]-a[1]) if b[1]!=a[1] else 1e-9)+a[0]
            ins^=c&(q[...,0]<x)
        return np.where(ins,-d,d)-.008
    R=pr[:,0].max()+.02; f.b=(P([-R,pr[:,1].min()-.02,-R]),P([R,pr[:,1].max()+.02,R])); return f
def rev(pr,n=160):
    from scipy.interpolate import interp1d
    pr=P(pr,float); q=[]
    for i in range(len(pr)-1):      # koseleri yuvarla
        a,b=pr[i],pr[i+1]
        for t in np.linspace(0,1,14,endpoint=False): q.append(a+(b-a)*t)
    q=P(q+[pr[-1]]); k=P([1,2,3,2,1.])/9; r=q.copy()
    for _ in range(3): r[2:-2]=sum(k[j]*r[j:len(r)-4+j] for j in range(5))
    t=np.gradient(r,axis=0); nn=np.stack([t[:,1],-t[:,0]],-1); nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9
    A=np.linspace(0,2*np.pi,n,endpoint=False); m=len(r)
    V=np.stack([np.outer(np.cos(A),r[:,0]),np.tile(r[:,1],(n,1)),np.outer(np.sin(A),r[:,0])],-1).reshape(-1,3)
    N=np.stack([np.outer(np.cos(A),nn[:,0]),np.tile(nn[:,1],(n,1)),np.outer(np.sin(A),nn[:,0])],-1).reshape(-1,3)
    T=[]
    for i in range(n):
        a=np.arange(m-1)+i*m; b=np.arange(m-1)+((i+1)%n)*m; T+=[np.stack([a,b,a+1],1),np.stack([b,b+1,a+1],1)]
    T=np.concatenate(T); a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; fl=(np.cross(b-a,c-a)*(N[T[:,0]]+N[T[:,1]]+N[T[:,2]])).sum(1)<0; T[fl]=T[fl][:,::-1]
    return V.astype('f4'),N.astype('f4'),T.astype('i4')
def mk(f,res):
    lo,hi=f.b[0]-2.5*res,f.b[1]+2.5*res
    ax=[np.arange(lo[i],hi[i]+res,res) for i in range(3)]
    g=np.stack(np.meshgrid(*ax,indexing='ij'),-1); v=f(g)
    V,T,_,_=marching_cubes(v,0,spacing=(res,)*3); V=V+lo
    e=res*.7; N=np.stack([f(V+e*np.eye(3)[i])-f(V-e*np.eye(3)[i]) for i in range(3)],-1)
    N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
    a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]
    fl=(np.cross(b-a,c-a)*N[T[:,0]]).sum(1)<0; T[fl]=T[fl][:,::-1]
    return V.astype('f4'),N.astype('f4'),T.astype('i4')
# parca: 0 ten 1 sac 2 forma 3 sort 4 corap 5 krampon 6 taban 7 taban-ic 8 kol bandi/yaka
def figur(hipy=.95,lean=(0,.0),kl=((-.11,.5,.02),(-.11,.1,.0)),kr=((.11,.5,.02),(.11,.1,.0)),
          al=((-.33,1.18,.02),(-.36,.95,.08)),ar=((.33,1.18,.02),(.36,.95,.08)),fl=0,fr=0,head=(0,0),taban=True,kaba=1.):
    lx,lz=lean; hip=P([0,hipy,0.]); sh=P([lx,hipy+.5,lz]); neck=sh+P([0,.07,0]); hd=neck+P([lx*.25+head[0],.2,lz*.25+.02+head[1]])
    mid=(hip+sh)/2; parts=[]
    sl,sr=sh+P([-.2,0,0]),sh+P([.2,0,0])
    skin=[smin([cap(neck-P([0,.06,0]),hd-P([0,.05,0]),.062),ell(hd,(.086,.124,.104)),ell(hd+P([0,-.062,.036]),(.062,.060,.064)),ell(hd+P([0,-.012,.098]),(.014,.026,.022))],.03),
          ell(hd+P([-.087,-.01,0]),(.016,.034,.024)),ell(hd+P([.087,-.01,0]),(.016,.034,.024))]
    for s,(e,h) in ((sl,al),(sr,ar)):
        e,h=P(e,float),P(h,float); skin.append(smin([cap(s+(e-s)*.3,e,.050,.045),cap(e,h,.047,.036),ell(h+(h-e)*.18,(.046,.05,.046))],.03))
    hl,hr=hip+P([-.11,-.04,0]),hip+P([.11,-.04,0])
    socks=[];boots=[];shorts=[cap(hip+P([-.075,.035,0]),hip+P([.072,.035,0]),.116)]
    for h,(k,f),r in ((hl,kl,fl),(hr,kr,fr)):
        k,f=P(k,float),P(f,float); skin.append(cap(h,k,.082,.060))
        shorts.append(cap(h,h+(k-h)*.60,.094,.104))
        c=k+(f-k)*.35+P([0,0,-.02]); socks.append(smin([cap(k+(f-k)*.12,f,.058,.043),ell(c,(.060,.115,.067))],.04))
        d=P([np.sin(r)*0,-np.sin(r),np.cos(r)]); boots.append(smin([cap(f+P([0,-.03,0])-d*.03,f+P([0,-.045,0])+d*.15,.055,.044),ell(f,(.054,.05,.056))],.03))
    shirt=smin([ell(sh+(hip-sh)*.25,(.198,.20,.118)),ell(mid-P([0,.06,0]),(.146,.23,.100)),cap(hip+P([-.055,.07,0]),hip+P([.055,.07,0]),.104),
                cap(sl+P([.03,0,0]),sl+(P(al[0])-sl)*.66,.079,.075),cap(sr-P([.03,0,0]),sr+(P(ar[0])-sr)*.66,.079,.075)],.07)
    n=P([0,.5,-.85]);n=n/np.linalg.norm(n)
    hair=smin([ell(hd+P([0,.03,-.012]),(.094,.122,.112)),ell(hd+P([0,.098,.022]),(.082,.046,.082))],.03)
    hair=cut(hair,lambda p,h=hd:-((p-h)@n-.012))
    r=.0155*kaba
    for pid,fs,q in ((0,skin,r),(1,[hair],r),(2,[shirt],r),(3,[smin(shorts,.03)],r),(4,socks,r),(5,boots,r),(8,[lathe([(.062,-.012),(.085,-.012),(.085,.012),(.062,.012)])],.008*kaba)):
        for f in fs:
            V,N,T=mk(f,q)
            if pid==8: V=V+(neck-P([0,-.005,0])).astype('f4')
            parts.append((pid,V,N,T))
    if taban:
        for pid,pr in ((6,[(0,-.13),(.34,-.13),(.40,-.10),(.40,-.05),(.36,0),(.30,.025),(.285,.012),(0,.012)]),(7,[(0,.0),(.283,.0),(.283,.018),(0,.018)])):
            parts.append((pid,)+rev(pr))
    V=np.concatenate([p[1] for p in parts]);N=np.concatenate([p[2] for p in parts]);o=0;T=[];pp=[]
    for pid,v,_,t in parts: T.append(t+o);o+=len(v);pp.append(np.full(len(v),pid,'f4'))
    T=np.concatenate(T);pp=np.concatenate(pp)
    # ortam kapanmasi: diger noktalardan yaklasik
    from scipy.spatial import cKDTree
    rng=np.random.default_rng(1);idx=rng.choice(len(V),min(9000,len(V)),False);S=V[idx];SN=N[idx]
    tr=cKDTree(S);d,j=tr.query(V+N*.09,k=6);ao=np.clip(d.mean(1)/.085,.0,1);ao=.25+.75*ao**1.0
    return V,N,T,pp,ao.astype('f4')

def ik(h,f,a=.445,b=.425,on=1.):
    """kalca ve ayak bilegi arasinda diz: one dogru bukulur"""
    h,f=P(h,float),P(f,float); d=f-h; L=np.linalg.norm(d); M=a+b-.004
    if L>M: f=h+d*M/L; d=f-h; L=M
    n=d/L; x=(a*a-b*b+L*L)/(2*L); y=np.sqrt(max(0,a*a-x*x)); o=P([0,0,on])-n*(n[2]*on); o/=np.linalg.norm(o)+1e-9; return h+n*x+o*y,f
def kol(sh,ust,dis,dirsek,yan):
    """ust: kolun one(+)/arkaya acisi, dis: yana acilma, dirsek: bukulme"""
    d=P([yan*np.sin(dis),-np.cos(ust)*np.cos(dis),np.sin(ust)*np.cos(dis)]); e=sh+d*.285; a=ust+dirsek
    d2=P([yan*np.sin(dis)*.55,-np.cos(a)*np.cos(dis*.5),np.sin(a)*np.cos(dis*.5)]); d2/=np.linalg.norm(d2); return e,e+d2*.25
def poz(hipy,lean,fl,fr,al,ar,tl=0.,tr=0.,head=(0,0),x0=0.):
    hl,hr=P([-.11,hipy-.04,0]),P([.11,hipy-.04,0]); kl,fl=ik(hl,fl); kr,fr=ik(hr,fr); sh=P([lean[0],hipy+.5,lean[1]]); L=kol(sh+P([-.2,0,0]),*al,-1); R=kol(sh+P([.2,0,0]),*ar,1)
    return dict(hipy=hipy,lean=lean,kl=(kl,fl),kr=(kr,fr),al=L,ar=R,fl=tl,fr=tr,head=head,taban=False)
S=np.sin;C=np.cos;PI=np.pi
def adim(p,on,arka,kal,dur=.40):
    """p: 0-1; yerde one->arkaya, havada arkadan one"""
    p%=1
    if p<dur: u=p/dur; return on+(arka-on)*u,.085+.03*max(0,u-.75)*4,(.55*max(0,u-.7)/.3-.18*max(0,.2-u)/.2)
    u=(p-dur)/(1-dur); e=u*u*(3-2*u); return arka+(on-arka)*e,.085+kal*S(PI*u**.80)**1.2+.03*(1-u),.55+.5*S(PI*u)-.75*u
def kosu(p,on=.40,arka=-.46,kal=.44,lean=.20,h=.93,kolg=.95):
    zl,yl,tl=adim(p,on,arka,kal);zr,yr,tr=adim(p+.5,on,arka,kal); a=C(2*PI*(p-.02))
    return poz(h+.035*S(4*PI*p+.6),(.018*S(2*PI*p),lean),(-.09,yl,zl),(.09,yr,zr),(-kolg*a,.16,1.55+.25*a),(kolg*a,.16,1.55-.25*a),tl,tr,(0,.02))
def yengec(p):   # onunde kal: dizler bukuk kisa adimlar
    l,r=max(0,S(2*PI*p)),max(0,-S(2*PI*p)); return poz(.855-.02*abs(S(2*PI*p)),(.03*S(2*PI*p),.16),(-.20+.04*l,.085+.13*l,.02+.05*l),(.20-.04*r,.085+.13*r,.02+.05*r),(.30+.14*S(2*PI*p),.42,.85),(.30-.14*S(2*PI*p),.42,.85),.35*l,.35*r)
def bekle(p):
    s=S(2*PI*p); return poz(.88+.012*S(4*PI*p),(.035*s,.09),(-.17,.085,.03),(.17,.085,-.02),(.18+.08*s,.38,.55),(.18-.08*s,.38,.55),0,0,(.02*s,.01))
def mixp(K,u):
    """anahtar pozlar arasinda kesintisiz akis (Catmull-Rom): ara pozlarda durmaz, savrulma dogal kalir"""
    n=len(K)-1; u=np.clip(u,0,1)*n; i=min(int(u),n-1); w=u-i; q=[K[max(0,i-1)],K[i],K[i+1],K[min(n,i+2)]]
    def f(*z):
        if isinstance(z[0],tuple): return tuple(f(*x) for x in zip(*z))
        a,b,c,d=z; m0=.5*(c-a)*(1 if i>0 else .6); m1=.5*(d-b)*(1 if i<n-1 else .6); return (2*w**3-3*w*w+1)*b+(w**3-2*w*w+w)*m0+(3*w*w-2*w**3)*c+(w**3-w*w)*m1
    return poz(*[f(*x) for x in zip(*q)])
SUT=[(.90,(.02,.12),(-.13,.12,.34),(.10,.24,-.36),(-.55,.35,1.0),(.60,.35,1.0),-.15,.7),     # son adim
     (.855,(-.10,-.05),(-.16,.085,.15),(.16,.60,-.60),(.95,1.10,.45),(-.75,.65,.6),0.,1.35),   # destek ayagi basar, bacak geride
     (.86,(-.12,.02),(-.15,.085,.08),(.05,.13,.43),(.25,1.20,.45),(-.55,.75,.6),0.,.12),     # temas
     (.915,(-.07,-.07),(-.13,.105,.0),(-.03,.56,.74),(-.55,1.0,.45),(.65,.60,.5),.20,-.45),   # savurma
     (.955,(.01,.02),(-.12,.17,-.08),(-.13,.66,.66),(-.75,.75,.6),(.85,.50,.6),.55,-.35),     # destek ayagi kalkar
     (.895,(.03,.15),(-.11,.26,-.24),(.03,.11,.38),(-.30,.45,.9),(.45,.40,.9),.75,-.10)]      # vuran ayaga iner
HAM=[(.82,(0,.16),(-.22,.085,.02),(.22,.085,.04),(.45,.7,.7),(.45,.7,.7),0.,0.),
     (.70,(.02,.26),(-.18,.10,-.30),(.20,.14,.50),(-.5,.8,.6),(.9,.8,.5),.6,-.15),
     (.60,(.05,.30),(-.20,.09,-.44),(.22,.085,.72),(-.9,.9,.4),(1.0,.9,.4),.9,-.05)]
UCUS=[(.76,(0,.14),(-.24,.085,.05),(.22,.085,.05),(.6,.8,.7),(.6,.8,.7),0.,0.),
      (.84,(.05,.08),(-.22,.085,.0),(.20,.12,-.05),(1.6,.5,.3),(1.8,.4,.3),.3,.5),
      (.95,(.10,.03),(-.16,.16,-.16),(.10,.40,-.02),(2.75,.18,.12),(2.85,.16,.12),1.0,.8)]
def KALECI(p): s=S(2*PI*p); return poz(.80+.03*abs(s),(.05*s,.15),(-.25,.085+.05*max(0,s),.03),(.25,.085+.05*max(0,-s),.03),(.55,.95,.75),(.55,.95,.75),0,0)
YIKIL=[(.90,(0,.06),(-.16,.085,.03),(.16,.085,-.02),(.2,.3,.5),(.2,.3,.5),0.,0.),(.89,(0,-.03),(-.18,.085,.05),(.18,.085,-.03),(1.95,.75,1.95),(1.95,.75,1.95),0.,0.)]
DIZ=[(.90,(0,.06),(-.16,.085,.03),(.16,.085,-.02),(.2,.3,.5),(.2,.3,.5),0.,0.),(.70,(0,.14),(-.17,.10,-.18),(.17,.10,-.22),(1.2,.6,1.2),(1.2,.6,1.2),.6,.6),(.50,(0,.05),(-.16,.10,-.40),(.16,.10,-.40),(1.95,.75,1.95),(1.95,.75,1.95),1.3,1.3)]
def sevin(p): u=abs(S(PI*p)); return poz(.86+.07*u,(0,-.02),(-.14,.085+.02*u,.02-.10*u),(.14,.085+.02*u,.02-.02*u),(2.7+.25*S(2*PI*p),.45,.25),(2.7-.25*S(2*PI*p),.45,.25),.5*u,.5*u,(0,-.03))
DIZI={'kos':(16,lambda i:kosu(i/16)),'sur':(16,lambda i:kosu(i/16,.27,-.30,.26,.15,.91,.62)),'dur':(12,lambda i:yengec(i/12)),'bekle':(12,lambda i:bekle(i/12)),'sut':(12,lambda i:mixp(SUT,i/11)),'hamle':(7,lambda i:mixp(HAM,i/6)),'ucus':(7,lambda i:mixp(UCUS,i/6)),'kaleci':(10,lambda i:KALECI(i/10)),'sevinc':(10,lambda i:sevin(i/10))}
def _bir(a):
    k,i,c=a; d=DIZI[k][1](i); V,N,T,pp,ao=figur(**d,kaba=c); return f"{k}{i}{'' if c==1 else 'u'}",V,N,T,pp,ao,float(d['hipy']),float(d['lean'][1])
if __name__=='__main__':
    from multiprocessing import Pool
    out={}
    with Pool() as p:
        for ad,V,N,T,pp,ao,h,l in p.imap(_bir,[(k,i,c) for c in (1.,2.0) for k in DIZI for i in range(DIZI[k][0])]):
            out.update({ad+'_V':V,ad+'_N':N,ad+'_T':T,ad+'_P':pp,ad+'_A':ao,ad+'_H':np.array([h,l],'f4')})
    np.savez('mesh.npz',**out); print(len(out)//6,'poz',V.shape,T.shape)
