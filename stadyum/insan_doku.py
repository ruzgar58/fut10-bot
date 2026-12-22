"""Forma boyama: Rocketbox futbolcu dokusundaki kumas kirisiklarini koruyup kendi renk, numara ve yazilarimizi basar."""
import numpy as np,cv2,glob,os
from PIL import Image,ImageDraw,ImageFont
K='/home/claude/yeni/insan'; z=np.load(K+'/insan.npz'); FD='/home/claude/fut10-bot/fonts/'; B=2048
P=K+'/rb/Assets/Avatars/'
KAFA=['Professions/Sports_Male_02','Professions/Sports_Male_03','Professions/Sports_Male_04','Professions/Sports_Male_01','Adults/Male_Adult_04','Adults/Male_Adult_06','Adults/Male_Adult_07','Adults/Male_Adult_08','Adults/Male_Adult_10','Adults/Male_Adult_11','Adults/Male_Adult_12','Adults/Male_Adult_16','Adults/Male_Adult_20','Professions/Business_Male_05','Professions/Police_Male_06','Professions/Police_Male_07']
def ac(yol,ek,n=B):
    y=glob.glob(P+yol+'/Textures/*'+ek+'.tga')
    return np.array(Image.open(y[0]).convert('RGBA' if ek=='opacity_color' else 'RGB').resize((n,n),Image.LANCZOS)) if y else None
def konum(j):   # her dokunun 3B yeri ve yonu
    V,N,UV,T,W=[z[f'g{j}_{a}'] for a in ('V','N','UV','T','W')]; pos=np.zeros((B,B,3),'f4'); nr=np.zeros((B,B,3),'f4'); kem=np.full((B,B),-1,'i2'); w=W.argmax(1)
    p=np.stack([UV[:,0]%1.0001*(B-1),(1-UV[:,1]%1.0001)*(B-1)],1)
    for t in T:
        a,b,c=p[t]; x0,y0=np.floor(np.minimum(np.minimum(a,b),c)-1).astype(int); x1,y1=np.ceil(np.maximum(np.maximum(a,b),c)+1).astype(int); x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,B-1),min(y1,B-1); X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d)<1e-9: continue
        u=((X-a[0])*(c[1]-a[1])-(Y-a[1])*(c[0]-a[0]))/d; v=((b[0]-a[0])*(Y-a[1])-(b[1]-a[1])*(X-a[0]))/d; m=(u>-.03)&(v>-.03)&(u+v<1.03)
        if m.any(): q=V[t[0]]*(1-u[m]-v[m])[:,None]+V[t[1]]*u[m][:,None]+V[t[2]]*v[m][:,None]; pos[Y[m],X[m]]=q; nr[Y[m],X[m]]=N[t[0]]*(1-u[m]-v[m])[:,None]+N[t[1]]*u[m][:,None]+N[t[2]]*v[m][:,None]; kem[Y[m],X[m]]=w[t[0]]
    return pos,nr,kem
G={}
def govde(j):
    if j in G: return G[j]
    c=ac(KAFA[j],'body_color').astype('f4'); pos,nr,kem=konum(j); hsv=cv2.cvtColor(c.astype('u1'),cv2.COLOR_RGB2HSV).astype('f4'); h,s,v=hsv[...,0],hsv[...,1]/255,hsv[...,2]/255
    ten=((h<18)|(h>172))&(s>.22)&(s<.72)&(v>.35); y=pos[...,1]; r=np.abs(pos[...,0]); ten=cv2.medianBlur((ten*255).astype('u1'),29)>127
    dolu0=kem>=0; kol=np.isin(kem,(7,8,9,11,12,13)); bacak=np.isin(kem,(14,15,18,19)); ayak=dolu0&(y<10.5)&np.isin(kem,(15,16,17,19,20,21)); X_=np.arange(B)[None]*np.ones((B,1)); orta=(X_>.262*B)&(X_<.742*B)
    ten&=(kol|bacak|(kem==5)); dolu=kem>=0
    sort=~ten&dolu&~ayak&~orta&(y>42)&~kol; corap=~ten&dolu&~ayak&(y<=52)&~orta&~kol; sort&=~corap&(y>52); sort|=~ten&dolu&~ayak&~kol&(y>52)&(y<92)&((X_<.32*B)|(X_>.68*B)); ust=~ten&dolu&~ayak&~sort&~corap; krampon=ayak&dolu
    # kumas isik-golge: parlaklik / yerel ortalama
    n=ac(KAFA[j],'body_normal'); nf=n.astype('f4')/127.5-1; gol=1+.34*cv2.GaussianBlur(nf[...,1],(0,0),1.5)+.10*nf[...,0]-.10*(1-nf[...,2]); G[j]=dict(c=c,pos=pos,nr=nr,kem=kem,ten=ten,ust=ust,sort=sort,corap=corap,krampon=krampon,gol=gol,n=n,kol=kol,y=y,tenort=np.median(c[ten],0)); return G[j]
def hx(h): return np.array([int(h[i:i+2],16) for i in (0,2,4)],'f4')
def yaz3b(o,g,metin,font,boy,yy,on,renk,x0=0.,kontur=None,mask='ust'):
    f=ImageFont.truetype(FD+font,300); b=f.getbbox(metin); im=Image.new('L',(b[2]-b[0]+60,b[3]-b[1]+60)); ImageDraw.Draw(im).text((30-b[0],30-b[1]),metin,font=f,fill=255); a=np.array(im).astype('f4')/255; H,W_=a.shape; s=boy/(b[3]-b[1]); p=g['pos']; yon=g['nr'][...,2]>.15 if on else g['nr'][...,2]<-.15
    u=((p[...,0]-x0)*(1 if on else -1))/s+W_/2; v=(yy-p[...,1])/s+H/2; m=cv2.remap(a,u.astype('f4'),v.astype('f4'),cv2.INTER_LINEAR,borderValue=0)*yon*g[mask]
    if kontur is not None: k=cv2.dilate(m,np.ones((9,9))); o[:]=o*(1-k[...,None])+hx(kontur)*k[...,None]
    o[:]=o*(1-m[...,None])+hx(renk)*m[...,None]
def forma(j,kafa,takim,no,ayk,eldiven=False):
    """takim: dict(ust,kol,serit,sort,corap,yazi,kontur,sponsor)"""
    g=govde(j); p=g['pos']; y=g['y']; x=p[...,0]; o=g['c'].copy(); k=ac(KAFA[kafa],'head_color').astype('f4'); t=takim
    k[int(.84*B):,int(.19*B):int(.36*B)]*=.74      # goz aki isikta parlamasin
    # ten: kafa rengiyle esitle
    hs=cv2.cvtColor(k.astype('u1'),cv2.COLOR_RGB2HSV); m=((hs[...,0]<20)|(hs[...,0]>170))&(hs[...,1]>45)&(hs[...,1]<200)&(hs[...,2]>40); oran=np.median(k[m],0)/g['tenort']; o[g['ten']]=np.clip(o[g['ten']]*oran,0,255)
    c=np.broadcast_to(hx(t['ust']),o.shape).copy(); kl=g['kol']&g['ust']
    if t.get('cizgi'): w=(np.abs((x+3.5)%14-7)<1.1)&~kl; c[w]=hx(t['cizgi'])
    if t.get('gecis'): w=np.clip((118-y)/22,0,1)[...,None]*.55; c=c*(1-w)+hx(t['gecis'])*w
    c[kl]=hx(t['kol']); dk=np.abs(x); c[kl&(dk>32.5)]=hx(t['serit']); c[(np.abs(p[...,2]+2)<1.6)&(y>93)&(y<142)&~kl&(dk<24)]=hx(t['serit'])      # yan serit
    c[g['ust']&(y>148.5)&~kl&(dk<24)]=hx(t['serit'])
    s=np.broadcast_to(hx(t['sort']),o.shape).copy(); s[(np.abs(p[...,2]+1)<1.5)]=hx(t['serit']); s[y<60]=np.where((y<60)[...,None],hx(t['serit']),s)[y<60]
    r=np.broadcast_to(hx(t['corap']),o.shape).copy(); r[(y>36)&(y<39)]=hx(t['serit'])
    ku=np.zeros_like(o); ku[g['ust']]=c[g['ust']]; ku[g['sort']]=s[g['sort']]; ku[g['corap']]=r[g['corap']]; K_=(g['ust']|g['sort']|g['corap'])
    if no:
        yaz3b(ku,g,no,'Anton-Regular.ttf',21.5,119.5,False,t['yazi'],kontur=t.get('kontur')); yaz3b(ku,g,'futjeton.net','Anton-Regular.ttf',6.6,137.2,False,t['yazi']); yaz3b(ku,g,no,'Anton-Regular.ttf',6.0,134.5,True,t['yazi'],x0=-7.5); yaz3b(ku,g,no,'Anton-Regular.ttf',7,70,True,t.get('syazi',t['yazi']),x0=11,mask='sort')
        if t['sponsor']: yaz3b(ku,g,t['sponsor'],'Anton-Regular.ttf',6.2,121.5,True,t['yazi']); yaz3b(ku,g,'FUT10','Anton-Regular.ttf',3.0,134.5,True,t['serit'],x0=8)
    ku*=np.where(y>141,np.clip(g['gol'],.88,1.06),g['gol'])[...,None]; o[K_]=ku[K_]; L=g['c'].mean(-1,keepdims=True); kr=L/255*1.05*hx(ayk)+18*(L>150); o[g['krampon']]=np.clip(kr,0,255)[g['krampon']]
    if eldiven: el=g['ten']&np.isin(g['kem'],(9,13)); lm=o[el].mean(-1,keepdims=True); o[el]=np.clip(lm/lm.mean()*225,0,245)
    bos=g['kem']<0; o2=cv2.dilate(o*(~bos)[...,None],np.ones((9,9))); o[bos]=o2[bos]
    A=np.full((B,B),85,'u1'); A[g['ten']]=170; A[g['krampon']]=255; HA=np.full((B,B),170,'u1'); op=ac(KAFA[kafa],'opacity_color')
    atl=np.zeros((B,B*2 if op is None else B*3,4),'u1'); atl[:,:B,:3]=np.clip(o,0,255); atl[:,:B,3]=A; atl[:,B:2*B,:3]=np.clip(k,0,255); atl[:,B:2*B,3]=HA
    n=np.zeros((B,atl.shape[1],3),'u1')+np.array([128,128,255],'u1'); yk=(cv2.GaussianBlur(((g['ust']&(y>141)).astype('f4')),(0,0),6)*.85)[...,None]; n[:,:B]=np.clip(g['n']*(1-yk)+np.array([128,128,255.])*yk,0,255); n[:,B:2*B]=ac(KAFA[kafa],'head_normal')
    if op is not None: atl[:,2*B:]=op; atl[:,2*B:,3]=np.where(op[...,3]>105,140,0)
    return atl,n
if __name__=='__main__':
    T1=dict(ust='f4f6f8',kol='f4f6f8',serit='12305c',sort='12305c',corap='f4f6f8',yazi='12305c',syazi='f4f6f8',sponsor='futjeton.net',cizgi=None); T2=dict(ust='c3101f',kol='c3101f',serit='3b0710',gecis='6d0812',sort='c3101f',corap='c3101f',yazi='ffffff',sponsor='RAKIP',kontur='3b0710')
    a,_=forma(0,0,T1,'4','ff5a1f'); b,_=forma(1,1,T2,'9','d8ff2a'); Image.fromarray(np.concatenate([a[:,:2048,:3],b[:,:2048,:3]],0)[::2,::2]).save('/tmp/dk.jpg')
