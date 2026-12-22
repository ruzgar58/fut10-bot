"""Tribun dokusu: gercek insan modellerinden seyirci. Bir kez uretilir -> doku/seyirci.jpg"""
import os,sys; os.environ['SEYIRCI']='0'
from eng import *
W_,H_=1080,960; ks=[k for k in IN.KISI if k!='x']; S=[]; rng=np.random.default_rng(3)
PA[:]=.05; cam=Kam((0,61.6,42),(0,61.6,30),.62,W_,H_); cam2=cam
bos=ciz(cam,[],focus=12).astype(int)
for p,fz in (('bekle',.1),('bekle',.6),('sevinc',.25),('sevinc',.75),('sevinc',.5),('bekle',.35)):
    for a in range(0,len(ks),3):
        g=ks[a:a+3]; F=[fig(k,p,-2.6+2.6*j,30,rng.uniform(-.35,.35),y=59.6,faz=fz,halka=0) for j,k in enumerate(g)]; im=ciz(cam,F,focus=12); ms=[]
        for i_ in F:
            v=YUVA[i_.mesh][1]@np.array(i_.M[:]).reshape(3,3).T*i_.scale+np.array(i_.pos[:]); d_=v-cam.e; z_=d_@cam.f; px=np.stack([W_/2+cam.k*(d_@cam.r)/z_,H_/2-cam.k*(d_@cam.u)/z_],1); T_=AG[g[len(ms)]]['T']; T_=T_[:i_.kes] if i_.kes else T_; m=np.zeros((H_,W_),'u1')
            for t_ in px[T_].round().astype('i4'): cv2.fillConvexPoly(m,t_,255)
            ms.append(m)
        for j in range(len(g)):
            x=int(cam.p((-2.6+2.6*j,60,30))[0]); w=150; c=im[:,max(0,x-w):x+w]; q=ms[j][:,max(0,x-w):x+w]; q=cv2.erode(q,np.ones((3,3))); ys=np.where(q.any(1))[0]
            if len(ys)<50: continue
            y0=ys[0]; h=int((ys[-1]-y0)*.62); c=c[y0:y0+h].copy(); q=q[y0:y0+h]
            for t in range(3):
                d=c.astype('f4'); hs=cv2.cvtColor(c,cv2.COLOR_RGB2HSV)
                if t: 
                    beyaz=(hs[...,1]<60)&(hs[...,2]>90) if g[j][0]=='b' and g[j]!='bgk' else (hs[...,1]>170)&((hs[...,0]<8)|(hs[...,0]>172)); rn=np.array([(30,40,70),(25,27,32),(150,30,35),(60,80,60),(120,120,125),(40,90,150),(170,140,60),(90,60,45),(235,235,235)][rng.integers(9)],'f4'); L_=hs[...,2:3]/215.; d=np.where(beyaz[...,None],rn*L_,d)
                lg=d.mean(-1,keepdims=True); d=lg+(d-lg)*.72; S.append((np.clip(d,0,255).astype('u1'),q))
print(len(S))
TW,TH=4096,1536; sat,sut_=24,96; T=np.zeros((TH,TW*1,3),'f4'); rh,sw=TH/sat,TW/sut_
T[:]=(26,30,38)
for r in range(sat-1,-2,-1):
    yb=TH-r*rh; T[max(0,int(yb-rh*.22)):max(0,int(yb))]=(44,48,56)
    for s_ in rng.permutation(sut_):
        if s_%24 in(0,): continue
        if rng.random()<.04: continue
        c,q=S[rng.integers(len(S))]; h=int(rh*2.0*rng.uniform(.93,1.08)); w=int(h*c.shape[1]/c.shape[0]); c=cv2.resize(c,(w,h),interpolation=cv2.INTER_AREA).astype('f4')*rng.uniform(.62,1.0); q=cv2.resize(q,(w,h),interpolation=cv2.INTER_AREA)[...,None]/255.
        x=int((s_+(r&1)*.5+rng.uniform(-.12,.12))*sw-w/2+sw/2); y=int(yb-h+rh*.25+rng.uniform(-3,3)); xs=(np.arange(w)+x)%TW; y0=max(0,y); y1=min(TH,y+h)
        if y1<=y0: continue
        T[y0:y1][:,xs]=T[y0:y1][:,xs]*(1-q[y0-y:y1-y])+c[y0-y:y1-y]*q[y0-y:y1-y]
for r in range(sat):
    for s_ in range(0,sut_,24): x=int((s_+.5)*sw); yb=int(TH-r*rh); cv2.rectangle(T,(x-int(sw*.42),int(yb-rh)),(x+int(sw*.42),int(yb-rh*.5)),(58,62,70),-1); cv2.rectangle(T,(x-int(sw*.42),int(yb-rh*.5)),(x+int(sw*.42),yb),(34,37,44),-1)
cv2.imwrite(KOK+'/doku/seyirci.jpg',np.clip(T,0,255).astype('u1')[...,::-1],[1,90])

cv2.imwrite('/tmp/sp.jpg',np.concatenate([cv2.resize(S[i][0]*(S[i][1][...,None]>0),(150,260)) for i in range(0,len(S),max(1,len(S)//12))][:12],1)[...,::-1])
