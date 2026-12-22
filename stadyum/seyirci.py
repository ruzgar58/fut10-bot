"""Tribun dokusu: gercek insan modellerinden seyirci. Bir kez uretilir -> doku/taraftar.png (16x8 figur, on carpimli saydamlik)"""
import os,sys; os.environ['SEYIRCI']='0'; os.environ['OLCEK']='1'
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
print(len(S)); CW_,CH_=144,192; T=np.zeros((CH_*8,CW_*16,4),'f4'); sec=rng.permutation(len(S))
for n in range(128):
    c,q=S[sec[n%len(S)]]; h=CH_-12; k=h/c.shape[0]; w=int(c.shape[1]*k); c=cv2.resize(c,(w,h),interpolation=cv2.INTER_AREA).astype('f4'); q=cv2.GaussianBlur(cv2.resize(q,(w,h),interpolation=cv2.INTER_AREA),(0,0),.6).astype('f4')/255
    xs=np.where(q.max(0)>.3)[0]; m=int((xs[0]+xs[-1])/2) if len(xs) else w//2; g=CW_//2-4; x0,x1=max(0,m-g),min(w,m+g); y=(n>>4)*CH_+10; x=(n&15)*CW_+CW_//2-(m-x0); h2=min(h,CH_-10); al=q[:h2,x0:x1,None]; T[y:y+h2,x:x+x1-x0]=np.concatenate([c[:h2,x0:x1]*al,al*255],-1)
cv2.imwrite(KOK+'/doku/taraftar.png',np.clip(T,0,255).astype('u1')[...,[2,1,0,3]])
