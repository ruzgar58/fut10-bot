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
          al=((-.33,1.18,.02),(-.36,.95,.08)),ar=((.33,1.18,.02),(.36,.95,.08)),fl=0,fr=0,head=(0,0),taban=True):
    lx,lz=lean; hip=P([0,hipy,0.]); sh=P([lx,hipy+.5,lz]); neck=sh+P([0,.07,0]); hd=neck+P([lx*.25+head[0],.2,lz*.25+.02+head[1]])
    mid=(hip+sh)/2; parts=[]
    sl,sr=sh+P([-.2,0,0]),sh+P([.2,0,0])
    skin=[smin([cap(neck-P([0,.06,0]),hd-P([0,.05,0]),.062),ell(hd,(.100,.142,.120)),ell(hd+P([0,-.07,.045]),(.075,.07,.075)),ell(hd+P([0,-.01,.100]),(.022,.055,.030))],.03),
          ell(hd+P([-.101,-.01,0]),(.016,.034,.024)),ell(hd+P([.101,-.01,0]),(.016,.034,.024))]
    for s,(e,h) in ((sl,al),(sr,ar)):
        e,h=P(e,float),P(h,float); skin.append(smin([cap(s,e,.056,.047),cap(e,h,.047,.036),ell(h+(h-e)*.18,(.046,.05,.046))],.03))
    hl,hr=hip+P([-.11,-.04,0]),hip+P([.11,-.04,0])
    socks=[];boots=[];shorts=[cap(hip+P([-.075,.035,0]),hip+P([.075,.035,0]),.124)]
    for h,(k,f),r in ((hl,kl,fl),(hr,kr,fr)):
        k,f=P(k,float),P(f,float); skin.append(cap(h,k,.09,.068))
        shorts.append(cap(h,h+(k-h)*.60,.102,.108))
        c=k+(f-k)*.35+P([0,0,-.02]); socks.append(smin([cap(k+(f-k)*.12,f,.066,.047),ell(c,(.07,.12,.075))],.04))
        d=P([np.sin(r)*0,-np.sin(r),np.cos(r)]); boots.append(smin([cap(f+P([0,-.03,0])-d*.03,f+P([0,-.045,0])+d*.15,.055,.044),ell(f,(.054,.05,.056))],.03))
    shirt=smin([ell(sh+(hip-sh)*.25,(.215,.21,.135)),ell(mid-P([0,.06,0]),(.160,.23,.112)),cap(hip+P([-.055,.07,0]),hip+P([.055,.07,0]),.112),
                cap(sl+P([.03,0,0]),sl+(P(al[0])-sl)*.66,.078,.080),cap(sr-P([.03,0,0]),sr+(P(ar[0])-sr)*.66,.078,.080)],.07)
    n=P([0,.5,-.85]);n=n/np.linalg.norm(n)
    hair=smin([ell(hd+P([0,.03,-.012]),(.110,.140,.129)),ell(hd+P([0,.115,.03]),(.1,.06,.1))],.03)
    hair=cut(hair,lambda p,h=hd:-((p-h)@n-.012))
    r=.0125
    for pid,fs,q in ((0,skin,r),(2,[shirt],r),(3,[smin(shorts,.03)],r),(4,socks,r),(5,boots,r),(8,[lathe([(.062,-.012),(.085,-.012),(.085,.012),(.062,.012)])],.008)):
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
    V[:,1]+=.13
    return V,N,T,pp,ao.astype('f4')
POZ={
 'kos':dict(hipy=.93,lean=(0,.10),kl=((-.11,.62,.30),(-.11,.25,.12)),kr=((.11,.50,-.10),(.12,.27,-.42)),al=((-.30,1.16,-.18),(-.27,1.02,.06)),ar=((.31,1.2,.12),(.22,1.22,.36)),fr=.9,fl=-.1),
 'sur':dict(hipy=.92,lean=(.0,.12),kl=((-.11,.50,.12),(-.11,.08,-.02)),kr=((.12,.56,.24),(.12,.17,.30)),al=((-.38,1.22,.04),(-.50,1.04,.16)),ar=((.36,1.18,-.12),(.44,.98,-.06)),fr=.1,head=(0,.03)),
 'dur':dict(hipy=.82,lean=(0,.13),kl=((-.24,.47,.14),(-.27,.08,.0)),kr=((.24,.47,.14),(.27,.08,.0)),al=((-.40,1.08,.10),(-.56,.98,.26)),ar=((.40,1.08,.10),(.56,.98,.26))),
 'hamle':dict(hipy=.76,lean=(.03,.18),kl=((-.16,.46,-.02),(-.18,.09,-.24)),kr=((.20,.52,.34),(.24,.10,.52)),al=((-.40,1.1,-.02),(-.6,1.05,.1)),ar=((.40,1.06,-.06),(.58,.94,-.14)),fr=.0,fl=.4),
 'sut':dict(hipy=.93,lean=(-.06,-.02),kl=((-.11,.50,.08),(-.12,.08,.0)),kr=((.12,.68,.30),(.08,.52,.70)),al=((-.40,1.3,.12),(-.60,1.32,.30)),ar=((.34,1.16,-.18),(.48,1.02,-.32)),fr=-.5),
 'kaleci':dict(hipy=.84,lean=(0,.12),kl=((-.22,.48,.14),(-.26,.08,.02)),kr=((.22,.48,.14),(.26,.08,.02)),al=((-.44,1.28,.10),(-.66,1.40,.22)),ar=((.44,1.28,.10),(.66,1.40,.22))),
 'ucus':dict(hipy=.95,lean=(.16,.05),kl=((-.16,.52,.04),(-.24,.14,-.06)),kr=((.10,.62,.16),(.04,.30,.0)),al=((.10,1.78,.08),(.26,2.02,.12)),ar=((.48,1.62,.08),(.58,1.90,.12))),
 'sevinc':dict(hipy=.95,lean=(0,-.05),kl=((-.12,.52,.05),(-.14,.08,.0)),kr=((.12,.52,.05),(.14,.08,.0)),al=((-.40,1.62,.02),(-.44,1.90,.02)),ar=((.40,1.62,.02),(.44,1.90,.02)),head=(0,-.02)),
}
if __name__=='__main__':
    out={}
    for k,a in POZ.items():
        V,N,T,pp,ao=figur(**a); print(k,len(V),len(T)); 
        out.update({k+'_V':V,k+'_N':N,k+'_T':T,k+'_P':pp,k+'_A':ao})
    np.savez('mesh.npz',**out)
