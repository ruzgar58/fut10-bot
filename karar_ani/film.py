import sys, json, os, wave, subprocess, re
from eng import *
W,H,FPS=1080,1920,30
GOST=[ # ekranda gorunen metin
 "Doksan artı iki. Skor 1-1. Üçe iki kontradasın, top sende.",
 "Üç seçeneğin var. A: hemen şut çek. B: ortayı aç. C: topu sürmeye devam et.",
 "Üç saniyen var. Karar ver!",
 "Şutu seçtiysen, stoper tam önünde. Top ona çarpar, atak biter.",
 "Ortayı seçtiysen, top havadayken savunma yerleşir. Avantajın kaybolur.",
 "Doğru cevap: C. R2'ye basılı tut, topu stoperin üstüne sür. O sana çıktığı an, arkası boşalır.",
 "İşte o an Üçgen'e bas, ara pası boşluğa bırak. Arkadaşın kaleciyle karşı karşıya. Daire'yle bitir. Gol!",
 "Kural basit: önce stoperi üstüne çek, sonra pası ver. Sen hangisini seçmiştin? Yorumlara yaz.",
 "FC 27 coin, WL boost ve div kasma için: futjeton.net"]
TAHMIN=[4.9,6.2,2.2,4.3,5.0,7.2,8.2,6.6,5.6]
def okuwav(i):
    y=f'ses/s{i}.wav'
    if not os.path.exists(y): return None
    w=wave.open(y); a=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype('f4')/32768; return a,w.getframerate()
SES=[okuwav(i) for i in range(9)]
D=[len(s[0])/s[1] if s else TAHMIN[i] for i,s in enumerate(SES)]
BOSLUK=[.35,.30,3.25,.45,.45,.25,1.5,.35,1.1]
S=[];t=.25
for d,b in zip(D,BOSLUK): S.append(t); t+=d+b
TOP=t; N=int(TOP*FPS)
S2=S+[TOP]
def cl(x,a=0.,b=1.): return max(a,min(b,x))
def ss(a,b,x): x=cl((x-a)/(b-a)); return x*x*(3-2*x)
def eo(x): x=cl(x); return 1-(1-x)**3
def bk(x): x=cl(x); return 1+2.3*(x-1)**3+1.3*(x-1)**2
def mix(a,b,k): return np.array(a,float)*(1-k)+np.array(b,float)*k
# --- altyazi hizalama ---
def hizala(i):
    ph=[p for p in re.findall(r"[^.:,?!]+[.:,?!]+(?=\s|$)|\S.*?$",GOST[i].replace('1-1.','1-1.')) if p.strip()]
    ph=[p.strip() for p in re.split(r"(?<=[.:,?!])\s+",GOST[i]) if p.strip()]
    ku=lambda p: sum(5.5 if w.strip("'.,:!?") in('1-1','27','R2\'ye') else max(2,len(re.sub(r'\W','',w))) for w in p.split())+1.2
    w=np.cumsum([ku(p) for p in ph]); w=w/w[-1]*D[i]; sin=[(0,0)]
    if SES[i]:
        a,r=SES[i]; n=int(r*.02); e=np.sqrt(np.convolve(a*a,np.ones(n)/n,'same'))[::n]; q=e<max(.012,e.max()*.05); L_=[];b=None
        for k,x in enumerate(list(q)+[False]):
            if x and b is None:b=k
            elif not x and b is not None:
                if k-b>=5 and b>3 and k<len(q)-3: L_.append((b*.02,k*.02))
                b=None
        # DP: ifade sonlarini sessizliklere bagla
        m=len(ph)-1; secim=[]
        if len(L_)>=m and m>0:
            INF=1e9; c=np.full((m+1,len(L_)+1),INF); c[0,:]=0; g={}
            for x in range(1,m+1):
                for y in range(1,len(L_)+1):
                    s0,s1=L_[y-1]; v=c[x-1,y-1]+abs((s0+s1)/2-w[x-1])-min(.5,(s1-s0))*1.2
                    if v<c[x,y-1]: c[x,y]=v; g[x,y]=1
                    else: c[x,y]=c[x,y-1]; g[x,y]=0
            x,y=m,len(L_)
            while x>0:
                if g[x,y]: secim.append(L_[y-1]); x-=1;y-=1
                else: y-=1
            secim=secim[::-1]
        if secim or m==0:
            bas=[0]+[z[1] for z in secim]; son=[z[0] for z in secim]+[D[i]]
        else: bas=[0]+list(w[:-1]); son=list(w)
    else: bas=[0]+list(w[:-1]); son=list(w)
    o=[]
    for p,b,s in zip(ph,bas,son):
        ws=p.split(); q=np.cumsum([0]+[ku(x) for x in ws]); q=q/q[-1]*(s-b)+b
        o.append([(x,S[i]+q[k],S[i]+q[k+1]) for k,x in enumerate(ws)])
    return o
HZ=[hizala(i) for i in range(9)]
def an(i,kelime,son=False):
    for p in HZ[i]:
        for w,a,b in p:
            if w.startswith(kelime): return b if son else a
    raise KeyError(kelime)
OBEK=[]
def tr_up(s): return s.replace('i','İ').replace('ı','I').upper()
F0=mont(66,900)
def en(c): return sum(F0.getlength(tr_up(z[0])) for z in c)+20*(len(c)-1)
for i in range(9):
    for p in HZ[i]:
        n=1
        while True:   # en az satirla, dengeli bol
            best=None; import itertools
            for ks in itertools.combinations(range(1,len(p)),n-1):
                pr=[p[x:y] for x,y in zip((0,)+ks,ks+(len(p),))]; m=max(en(c) for c in pr)
                if best is None or m<best[0]: best=(m,pr)
            if best[0]<=880 or n>=len(p): break
            n+=1
        OBEK+=best[1]
# --- 2B ---
Y=(57,255,136);BE=(244,248,250);KO=(9,14,20);KI=(235,40,55);SA=(255,184,40)
CACHE={}
def spr(key,fn):
    if key not in CACHE: CACHE[key]=np.array(fn()).astype('f4')
    return CACHE[key]
def bas(im,sp,cx,cy,a=1.,s=1.,add_=False):
    if a<=.003 or s<=.02: return
    if abs(s-1)>.002: sp=cv2.resize(sp,None,fx=s,fy=s,interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_LINEAR)
    h,w=sp.shape[:2]; x,y=int(round(cx-w/2)),int(round(cy-h/2)); x0,y0,x1,y1=max(x,0),max(y,0),min(x+w,W),min(y+h,H)
    if x1<=x0 or y1<=y0: return
    q=sp[y0-y:y1-y,x0-x:x1-x]; al=q[...,3:]*(a/255); R=im[y0:y1,x0:x1]; im[y0:y1,x0:x1]=(R*(1-al)+q[...,:3]*al).astype('u1')
def yazi(t,f,col,golge=True,pad=30,stroke=0,sc=(0,0,0)):
    b=f.getbbox(t,stroke_width=stroke); w,h=b[2]-b[0]+2*pad,b[3]-b[1]+2*pad
    m=Image.new('L',(w,h)); ImageDraw.Draw(m).text((pad-b[0],pad-b[1]),t,font=f,fill=255,stroke_width=stroke)
    o=np.zeros((h,w,4),'f4'); o[...,:3]=KO
    if golge: o[...,3]=np.clip(cv2.GaussianBlur(np.array(m).astype('f4'),(0,0),9)*1.5,0,215)
    i=Image.new('L',(w,h)); ImageDraw.Draw(i).text((pad-b[0],pad-b[1]),t,font=f,fill=255); k=np.array(i).astype('f4')[...,None]/255
    o[...,:3]=o[...,:3]*(1-k)+np.array(col,'f4')*k; o[...,3:]=np.maximum(o[...,3:],k*255); return o
def levha(w,h,fill,r=22,cer=None,cw=4,al=235):
    s=2; im=Image.new('RGBA',((w+8)*s,(h+8)*s),(*fill,0)); ImageDraw.Draw(im).rounded_rectangle([4*s,4*s,(w+4)*s,(h+4)*s],r*s,fill=(*fill,al),outline=(*cer,255) if cer else None,width=cw*s); return im.resize((w+8,h+8),Image.LANCZOS)
def tr_up(s): return s.replace('i','İ').replace('ı','I').upper()
def skor(gol):
    im=levha(520,84,KO,18,al=238); d=ImageDraw.Draw(im); d.rounded_rectangle([8,8,148,84],14,fill=(*Y,255)); d.text((78,46),'90+2',font=anton(44),fill=KO,anchor='mm')
    d.text((218,46),'SEN',font=mont(34,800),fill=BE,anchor='mm'); d.text((334,45),'2 - 1' if gol else '1 - 1',font=anton(50),fill=Y if gol else BE,anchor='mm'); d.text((452,46),'RAKİP',font=mont(34,800),fill=(170,182,196),anchor='mm'); return im
def marka():
    im=levha(150,58,Y,14,al=255); ImageDraw.Draw(im).text((79,32),'FUT10',font=anton(38),fill=KO,anchor='mm'); return im
def secenek(h,ad,durum):  # 0 normal 1 kapali 2 dogru
    f=(Y if durum==2 else KO); im=levha(312,150,f,22,cer={0:(120,140,155),1:(70,78,88),2:Y}[durum],al=242); d=ImageDraw.Draw(im)
    c1=KO if durum==2 else (110,118,128) if durum==1 else Y; c2=KO if durum==2 else (110,118,128) if durum==1 else BE
    d.text((62,80),h,font=anton(96),fill=c1,anchor='mm'); s=36
    while mont(s,800).getlength(ad)>190: s-=1
    d.text((112,80),ad,font=mont(s,800),fill=c2,anchor='lm')
    if durum==1: d.line([(20,79),(300,79)],fill=(*KI,255),width=7)
    return im
def damga(t,col):
    f=anton(118); w=int(f.getlength(t))+110; im=Image.new('RGBA',(w,200)); d=ImageDraw.Draw(im); d.rounded_rectangle([8,8,w-8,192],20,fill=(*KO,205),outline=(*col,255),width=9); d.text((w/2,98),t,font=f,fill=col,anchor='mm'); return im.rotate(4,expand=True,resample=Image.BICUBIC)
def tus(ad):
    s=2;R=92; w=700; im=Image.new('RGBA',(w*s,230*s)); d=ImageDraw.Draw(im)
    renk={'R2':(238,242,246),'ÜÇGEN':(64,226,160),'DAİRE':(255,102,102)}[ad]; alt={'R2':'HIZLI KOŞU','ÜÇGEN':'ARA PAS','DAİRE':'ŞUT'}[ad]
    d.rounded_rectangle([20*s,20*s,(w-20)*s,210*s],95*s,fill=(*KO,236),outline=(*renk,255),width=5*s)
    cx,cy=118*s,115*s; d.ellipse([cx-78*s,cy-78*s,cx+78*s,cy+78*s],fill=(30,38,48),outline=(74,86,100),width=4*s)
    if ad=='R2': d.rounded_rectangle([cx-54*s,cy-40*s,cx+54*s,cy+40*s],20*s,fill=renk); d.text((cx,cy),'R2',font=anton(58*s),fill=KO,anchor='mm')
    elif ad=='ÜÇGEN': d.line([(cx,cy-46*s),(cx+46*s,cy+30*s),(cx-46*s,cy+30*s),(cx,cy-46*s),(cx+46*s,cy+30*s)],fill=renk,width=11*s,joint='curve')
    else: d.ellipse([cx-42*s,cy-42*s,cx+42*s,cy+42*s],outline=renk,width=11*s)
    d.text((222*s,82*s),'BASILI TUT' if ad=='R2' else ad,font=anton(74*s),fill=renk,anchor='lm'); d.text((224*s,156*s),alt,font=mont(38*s,800),fill=BE,anchor='lm')
    return im.resize((w,230),Image.LANCZOS)
VUR={"R2'ye","Üçgen'e","Daire'yle","şut","ortayı","sürmeye","Karar","ver!","çarpar,","yerleşir.","C.","boşalır.","Gol!","üstüne","boşluğa","futjeton.net","kontradasın,","seçmiştin?","1-1."}
def altyazi(im,t,y=1500):
    for c in OBEK:
        if c[0][0]=='Gol!': continue
        a,b=c[0][1],c[-1][2]
        if a-.06<=t<b+.10:
            sonraki=[o[0][1] for o in OBEK if o[0][1]>a]
            if sonraki and t>=min(sonraki)-.06: continue
            f=66; ws=[w for w,_,_ in c]; F=mont(f,900); g=20
            tw=lambda F: sum(F.getlength(tr_up(w)) for w in ws)+g*(len(ws)-1)
            while tw(F)>900: f-=2; F=mont(f,900)
            x=W/2-tw(F)/2; k=bk((t-a+.06)/.16)
            for w,s,e in c:
                u='futjeton.net' if w=='futjeton.net' else tr_up(w); L_=F.getlength(u); on=t>=s-.04
                col=Y if (w in VUR and on) else BE
                sp=spr(('a',u,f,col),lambda:yazi(u,F,col,pad=34)); bb=F.getbbox(u); base=F.getbbox('H'); dy=((bb[1]+bb[3])-(base[1]+base[3]))/2
                bas(im,sp,x+L_/2,y+dy*k+(1-k)*22,(1. if on else .55)*cl(k)); x+=L_+g
            return
# --- zemin cizimi ---
PM=26; GW,GH=68*PM,48*PM; GL=(-34,-2,34,46)
def zp(x,z): return (int((x+34)*PM*16),int((z+2)*PM*16))
class Zem:
    def __init__(s): s.a=np.zeros((GH,GW),'u1'); s.c=np.zeros((GH,GW,3),'u1'); s.bos=True
    def yol(s,pts,col,k=1.,w=.42,ok=True,kes=False,al=1.):
        if k<=0 or al<=0: return
        s.bos=False; pts=np.array(pts,float); d=np.r_[0,np.cumsum(np.hypot(*np.diff(pts,axis=0).T))]; T=d[-1]*k; q=np.linspace(0,T,max(2,int(T*3)+2)); P_=np.stack([np.interp(q,d,pts[:,0]),np.interp(q,d,pts[:,1])],1)
        m=np.zeros((GH,GW),'u1'); ucu=P_[-1]; v=P_[-1]-P_[-2]; v/=np.linalg.norm(v)+1e-9; n=np.array([-v[1],v[0]])
        ic=[p for p,qq in zip(P_,q) if qq<T-(1.3 if ok else 0)]
        for i in range(len(ic)-1):
            if kes and int(q[i]*.9)%2: continue
            cv2.line(m,zp(*ic[i]),zp(*ic[i+1]),255,int(w*PM),cv2.LINE_AA,4)
        if ok: cv2.fillPoly(m,[np.array([zp(*ucu),zp(*(ucu-v*1.7+n*1.05)),zp(*(ucu-v*1.7-n*1.05))])],255,cv2.LINE_AA,4)
        s.kat(m,col,al)
    def kat(s,m,col,al=1.):
        s.bos=False; g=cv2.GaussianBlur(cv2.resize(m,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA),(0,0),4); g=cv2.resize(g,(GW,GH)); mm=np.maximum(m,(g*.55).astype('u1')); mm=(mm*al).astype('u1'); y=mm>s.a; s.a[y]=mm[y]; s.c[y]=col
    def daire(s,x,z,r,col,al=1.,dolu=False,kal=.28):
        m=np.zeros((GH,GW),'u1'); cv2.ellipse(m,zp(x,z),(int(r*PM*16),int(r*PM*16)),0,0,360,255,-1 if dolu else int(kal*PM),cv2.LINE_AA,4); s.kat(m,col,al)
    def bolge(s,x,z,rx,rz,col,al,t):
        m=np.zeros((GH,GW),'u1'); cv2.ellipse(m,zp(x,z),(int(rx*PM*16),int(rz*PM*16)),0,0,360,255,-1,cv2.LINE_AA,4)
        yy=np.arange(GH)[:,None]+np.arange(GW)[None]; st=(((yy-t*60)%44)<20); m2=(m*np.where(st,.62,.30)).astype('u1'); e=np.zeros_like(m); cv2.ellipse(e,zp(x,z),(int(rx*PM*16),int(rz*PM*16)),0,0,360,255,int(.3*PM),cv2.LINE_AA,4); s.kat(np.maximum(m2,e),col,al)
    def metin(s,t,x,z,boy,col,al=1.):
        f=anton(int(boy*PM)); im=Image.new('L',(GW,GH)); ImageDraw.Draw(im).text(((x+34)*PM,(z+2)*PM),t,font=f,fill=255,anchor='mm'); s.kat(np.array(im),col,al)
    def out(s): return None if s.bos else np.dstack([s.c,s.a])
# --- madeni para ---
def para():
    lg=np.array(Image.open('/home/claude/fut10-bot/varlik/fj-logo.png').convert('RGBA')).astype('f4'); lum=lg[...,:3].mean(-1)*(lg[...,3]/255); m=cv2.resize((lum>75).astype('f4'),(420,420),interpolation=cv2.INTER_AREA); m=cv2.GaussianBlur(m,(0,0),1.6)
    n=560; ax=np.linspace(-1,1,n); X,Y_=np.meshgrid(ax,ax); R=np.hypot(X,Y_); u=((X/.86+1)/2*419).astype('f4'); v=((-Y_/.86+1)/2*419).astype('f4'); rel=cv2.remap(m,u,v,cv2.INTER_LINEAR,borderValue=0)
    s_=lambda a,b,x: np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1)); h=.085+.045*rel*(R<.84)+.055*(s_(.86,.89,R)-s_(.965,1.0,R)); 
    s1=1.0; Z=np.where(R>=1,0,h); Vs=[];Ns=[];Ts=[];o=0
    gy,gx=np.gradient(h,ax,ax); N0=np.stack([-gx,-gy,np.ones_like(h)],-1); N0/=np.linalg.norm(N0,axis=-1,keepdims=True)
    ok=R<1.0; idx=np.arange(n*n).reshape(n,n); q=ok[:-1,:-1]&ok[1:,:-1]&ok[:-1,1:]&ok[1:,1:]; a,b,c,d=idx[:-1,:-1][q],idx[:-1,1:][q],idx[1:,:-1][q],idx[1:,1:][q]
    T=np.concatenate([np.stack([a,b,c],1),np.stack([b,d,c],1)]); V=np.stack([X,Y_,h],-1).reshape(-1,3);Nn=N0.reshape(-1,3)
    V2=V*[-1,1,-1];N2=Nn*[-1,1,-1]; T2=T.copy()
    A=np.linspace(0,2*np.pi,721); rib=1+.006*np.sign(np.sin(A*90)); sv=np.concatenate([np.stack([np.cos(A)*rib*.998,np.sin(A)*rib*.998,np.full_like(A,z_)],1) for z_ in(-.10,.10)]); sn=np.concatenate([np.stack([np.cos(A)+.5*np.cos(A*90)*-np.sin(A),np.sin(A)+.5*np.cos(A*90)*np.cos(A),A*0],1)]*2); sn/=np.linalg.norm(sn,axis=1,keepdims=True)
    k=np.arange(720); T3=np.concatenate([np.stack([k,k+1,k+721],1),np.stack([k+1,k+722,k+721],1)])
    V=np.concatenate([V,V2,sv]);Nn=np.concatenate([Nn,N2,sn]);T=np.concatenate([T,T2+n*n,T3+2*n*n]); a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; fl=(np.cross(b-a,c-a)*Nn[T[:,0]]).sum(1)<0; T[fl]=T[fl][:,::-1]
    ao=np.concatenate([(.55+.45*np.clip((h-.085)/.03,0,1)).ravel()]*2+[np.ones(len(sv))]); put(20,V,Nn,T,np.full(len(V),5.),ao)
para()
PI=math.pi
def yon(a,b): return math.atan2(b[0]-a[0],b[1]-a[1])
def topR(yol,yaw=PI): return rot(yaw)@rot(0,yol/.42)
P10,P7,P11,K4,K5,GK=(-1,33),(7.2,31),(-7.8,31.5),(-.3,20.5),(-5.6,19),(0,2.6)
def dizi(b10=P10,b7=P7,b11=P11,k4=K4,k5=K5,gk=GK,poz={},yaw={},ex={},glow={}):
    o=[]
    for k,p,pz,yw in(('b10',b10,'sur',PI),('b7',b7,'kos',PI),('b11',b11,'kos',PI),('k4',k4,'dur',0),('k5',k5,'dur',0),('gk',gk,'kaleci',0)):
        if p is None: continue
        o.append(fig(k,poz.get(k,pz),p[0],p[1],yaw.get(k,yw),glow=glow.get(k,(0,0,0)),**ex.get(k,{})))
    return o
def sal(t,f=9.,a=.035): return dict(pitch=a*math.sin(t*f)+.03,roll=a*.6*math.sin(t*f*.5+1),y=.04*abs(math.sin(t*f*.5)))
TA,TB,TC=an(1,'A:'),an(1,'B:'),an(1,'C:')
YA=[(-1,32),(0,1.5)]; bz=lambda k:(-1+10*k+2.0*math.sin(PI*k)*1.6, 32-22*k-math.sin(PI*k)*-2.0); YB=[bz(k) for k in np.linspace(0,1,30)]; YC=[(-1,32),(-.6,23.2)]
def sahne(t):
    i=max(k for k in range(9) if t>=S2[k]-.12 or k==0); a,b=S2[i]-.12,S2[i+1]-.12; lt=t-a; T=b-a; u=lt/T; z=Zem(); kw={}; ov=[]
    if i==0:
        q=eo(u*1.02); z10=46-13*u; b10=(-1,z10);bl=(-1+.18*math.sin(t*7),.42,z10-1.75)
        F=dizi(b10,(7.2,44-13*u),(-7.8,44.5-13*u),(-.3,27.5-7*u),(-5.6,26-7*u),ex={'b10':sal(t),'b7':sal(t+.4),'b11':sal(t+.9),'k4':sal(t+.2,6),'k5':sal(t+.6,6)})
        r=ss(.40,.96,u); e=mix((3.3-.2*lt,1.5+.25*lt,z10+7.2),(0,22,50),r); g=mix((-2.1,2.1,z10-6),(0,0,29.5),r); cam=Kam(e,g,.92+.08*r,roll=.05*(1-r)*math.cos(lt)); kw=dict(focus=mix([8.5],[30],r)[0],apert=.05*(1-r)+.03,lc=(0,0,z10-7*r-5),lext=26+8*r); return cam,F,bl,topR((46-z10)*1.),z,kw,i,lt,T
    if i in(1,2):
        s=ss(0,1,(t-S[1])/(S2[3]-S[1])); e=mix((0,22,50),(1.6,19.5,49),s); g=mix((0,0,29.5),(.1,0,28.6),s); cam=Kam(e,g,1.0)
        for ts,y,h in((TA,YA,'A'),(TB,YB,'B'),(TC,YC,'C')):
            k=eo((t-ts)/.55); 
            if k>0:
                z.yol(y,BE if h!='C' else BE,k,kes=h!='C'); e_=y[-1]
        ap_=.6+.4*math.sin(t*6); z.daire(-1,33,1.35,Y,.55+.35*ap_)
        F=dizi(ex={'b10':dict(pitch=.03)}); return cam,F,(-1,.42,31.25),topR(13),z,dict(focus=34,apert=.03,lc=(0,0,19),lext=33),i,lt,T
    if i==3:
        ts=.32*T; vb=ts+.42; q=cl((lt-ts)/.42); p0=np.array([-1,.42,31.2]);p1=np.array([-.3,2.4,21.4])
        if lt<ts: bl=p0
        elif lt<vb: bl=mix(p0,p1,q)
        else: r=lt-vb; bl=np.array([-.3+3.2*r*(1-.12*r),max(.42,2.4+2.6*r-4.9*r*r) if r<1.03 else .42,21.4+4.6*r*(1-.16*r)])
        im_=math.exp(-max(0,lt-vb)*5)*math.sin(max(0,lt-vb)*22) if lt>vb else 0
        F=dizi(b10=(-1.35,32.6),poz={'b10':'sut' if lt>ts-.08 else 'sur'},ex={'k4':dict(pitch=-.22*im_),'b10':dict(pitch=-.08*ss(ts-.3,ts-.05,lt)+.10*ss(ts-.05,ts+.1,lt))})
        z.yol(YA[:1]+[(-.4,22)],KI,1,al=.9,ok=False); cam=Kam(mix((-6.2,3.6,40),(-5.0,3.1,37),eo(u)),mix((.3,1.6,24),(1.0,1.5,23.5),eo(u)),.80); return cam,F,bl,topR(lt*9),z,dict(focus=float(np.linalg.norm(cam.e-np.array([-.3,1.5,21]))),apert=.045,lc=(0,0,26),lext=20),i,lt,T
    if i==4:
        q=cl(lt/(T*.80)); x,zz=bz(q); yb=.42+8.2*4*q*(1-q)*.92+2.6*q; bl=(x,yb,zz); s=ss(.1,.75,u)
        k4=mix(K4,(5.4,11.8),s);k5=mix(K5,(1.2,12.5),s);gk=mix(GK,(8.0,8.6),ss(.35,.80,u)); b7=mix(P7,(11.8,11.5),s)
        F=dizi(b10=(-1.35,32.6),b7=b7,b11=mix(P11,(-6,16),s),k4=k4,k5=k5,gk=gk,poz={'b10':'sut','gk':'sevinc' if u>.62 else 'kaleci','k4':'kos' if u<.72 else 'dur','k5':'kos' if u<.72 else 'dur'},yaw={'k4':yon(K4,(6,12.5)) if u<.72 else .5,'k5':yon(K5,(2.2,13)) if u<.72 else .5,'gk':yon((8,8.6),(9,14)),'b7':PI-.05},ex={'b7':sal(t),'k4':sal(t+1),'k5':sal(t+2)})
        z.yol(YB,KI,1,al=.8,kes=True); cam=Kam(mix((20,9.5,38),(18,9.5,28),eo(u)),mix((1+x*.3,2.2+yb*.3,24),(6.2,2.6,11.2),ss(0,.8,u)),.80)
        if u>.80: bl=(8.35,4.95,9.35)
        return cam,F,bl,topR(lt*4),z,dict(focus=24,apert=.03,lc=(4,0,18),lext=22),i,lt,T
    c0=an(5,'O')-a if i==5 else 0
    if i==5:
        su=cl(lt/(T*.86)); z10=33-7.6*ss(0,1,su*.9+.05); x10=-1+1.0*su; k=eo((lt-c0-.05)/.6); k4=mix(K4,(-1.3,22.6),k); 
        F=dizi(b10=(x10,z10),b7=mix(P7,(9.0,22),su),b11=mix(P11,(-8.5,23.5),su),k4=k4,k5=mix(K5,(-5.6,18),su),poz={'k4':'hamle' if k>.05 else 'dur'},yaw={'k4':.25*k},ex={'b10':sal(t),'b7':sal(t+.5),'b11':sal(t+.8),'k4':dict(pitch=.10*k)})
        bo=an(5,'arkası')-a; w=eo((lt-bo+.12)/.5)
        if w>0: z.bolge(4.5,14,5.2*w,4.4*w,Y,w*.95,t); z.metin('BOŞLUK',4.5,14,2.5,BE,w)
        z.yol([(x10,z10-3.2),(x10+.1,max(z10-7.5,23.8-0*k))],Y,cl(1-k*1.6),al=1-k)
        r=ss(.45,.95,u); e=mix((3.6,3.2,z10+8),(3.6,13.5,z10+13.5),r); g=mix((-1.6,1.3,z10-7),(2.4,0,17.5),r); cam=Kam(e,g,.86)
        return cam,F,(x10+.15*math.sin(t*7),.42,z10-1.75),topR(46-z10),z,dict(focus=mix([8.5],[20],r)[0],apert=.045-.015*r,lc=(1,0,z10-6),lext=20+4*r),i,lt,T
    if i==6:
        tp=an(6,"Üçgen'e")-a+.18; ta=an(6,'Arkadaşın')-a+.1; td=an(6,"Daire'yle")-a+.35; tg=max(td+.55,an(6,'Gol!')-a+.05)
        q=cl((lt-tp)/(ta-tp)); q2=1-(1-q)**1.35; r=cl((lt-ta)/max(.1,td-ta)); p0=np.array([0,.42,23.7]);p1=np.array([6.6,.42,11.8]);p2=np.array([5.0,.42,9.6]); s_=np.array([5.0,.42,9.6]); s1=np.array([-4.7,.75,-2.35])
        b7=mix((9.0,22),(8.0,13.6),q); b7=mix(b7,(5.9,11.2),r) if q>=1 else b7; g_=cl((lt-td)/(tg-td)); net=0
        if lt<tp: bl=p0
        elif lt<ta: bl=mix(p0,p1,q2)
        elif lt<td: bl=mix(p1,p2,r)
        elif lt<tg: bl=mix(s_,s1,g_); bl[1]=.42+.33*g_+.12*math.sin(PI*g_)
        else: h=lt-tg; bl=np.array([-4.7,max(.42,.75-4.9*h*h),-2.3+min(.5,h*.6)]); net=.55*math.exp(-h*2.2)*max(0,math.cos(h*7))+.1*math.exp(-h)
        dv=ss(td+.15,tg+.12,lt); pz={'k4':'hamle','b10':'sut' if tp<=lt<tp+.7 else 'dur' if 0 else 'sur','b7':'sut' if lt>td-.06 else 'kos','gk':'ucus' if dv>.08 else 'kaleci'}
        if lt>tg+.25: pz['b7']='sevinc'
        F=dizi(b10=(.2,25.4-1.2*q),b7=b7,b11=mix((-8.5,23.5),(-7,13),cl(lt/td)),k4=(-1.3,22.6),k5=mix((-5.6,18),(0,12.8),ss(.1,1,cl((lt-tp)/(td-tp)))),gk=mix((1.6,3.0),(.5,2.6),dv),poz=pz,yaw={'k4':.25,'b7':yon((9,17),(6,11)) if r<=0 else yon((5,9.6),(-4,0)),'k5':yon((-8,18.5),(1,12)),'gk':.35-.35*dv},
            ex={'b7':sal(t) if lt<td else dict(pitch=.06),'k5':sal(t+.6),'gk':dict(roll=.95*dv,y=1.1*math.sin(PI*cl(dv*.62)),pitch=.05)})
        if lt<ta+.5: 
            z.bolge(4.5,14,5.2,4.4,Y,.8*(1-q),t); z.yol([(0,23.2),(6.6,11.8)],Y,eo((lt-tp+.3)/.5),al=1-ss(ta,ta+.4,lt))
        if lt<td-.35: 
            w=ss(tp,ta+.3,lt); cam=Kam(mix((3.6,13.5,38.9),(9.0,7.5,27),w),mix((2.4,0,17.5),(4.2,.6,10.5),w),.86); f=float(np.linalg.norm(cam.e-np.array(bl)))
        elif lt<tg-.10: w=ss(td-.35,tg,lt); cam=Kam(mix((7.8,3.6,21.5),(6.9,3.2,20),w),mix((1.6,1.0,2),(.5,1.2,1),w),.84,roll=-.03); f=float(np.linalg.norm(cam.e-np.array(bl)))
        else: w=eo((lt-tg+.1)/2.2); cam=Kam(mix((3.2,3.3,12.5),(1.4,2.7,10),w),mix((-2.6,2.3,-1),(-2.9,2.2,-1),w),.80,roll=.04); f=14.5-2.0*w
        return cam,F,bl,topR((lt-tp)*14 if lt>tp else 0,yon((0,23.7),(6.6,11.8))),z,dict(focus=f,apert=.04,net=(-4.7,.9,net),lc=(2,0,14 if lt<td-.35 else 7),lext=22 if lt<td-.35 else 14),i,lt,T
    if i==7:
        t1=an(7,'önce')-a;t2=an(7,'sonra')-a; k1=eo((lt-t1)/.6);k2=eo((lt-t2)/.6)
        z.yol([(-1,32),(-.2,26.2)],Y,k1,w=.6); 
        if k1>0: z.daire(-1.3,22.6,1.5*bk(k1),SA,k1)
        if k2>0: z.bolge(4.5,14,5.2*k2,4.4*k2,Y,k2*.8,t); z.yol([(.4,24.2),(6.4,12.4)],BE,k2,w=.6)
        F=dizi(b10=(-1,33.5),b7=mix((8,24),(7.6,13),k2*.75),b11=(-7.8,25),k4=mix(K4,(-1.3,22.6),k1),k5=(-5.6,18),poz={'k4':'hamle' if k1>.05 else 'dur'}); cam=Kam((1.5-3*u,27-1*u,46),(0,0,31),1.0); return cam,F,(-1,.42,31.7),topR(0),z,dict(focus=39,apert=.02,lc=(0,0,20),lext=30),i,lt,T
    ang=1.9*(1-eo(lt/1.3))*4+.42*math.sin(lt*1.1)-.12; c=fig('b10',20,0,30,ang,y=2.55+.05*math.sin(lt*2),sc=1.62); c.pal[:]=[q for _ in range(9) for q in lin('ffae28')]; c.mat=.55; c.num=-1
    cam=Kam((.0,2.5,40.2-1.0*u),(0,1.45,30),.66); return cam,[c],None,None,z,dict(focus=9.6,apert=.09,lc=(0,0,31),lext=9,exposure=1.15),i,lt,T
rngk=np.random.default_rng(3); KF=[(rngk.uniform(-80,W+80),rngk.uniform(-900,-20),rngk.uniform(260,620),rngk.uniform(0,6.3),rngk.uniform(3,9),[Y,BE,SA][rngk.integers(3)],rngk.uniform(9,20)) for _ in range(120)]
def kare(t):
    cam,F,bl,R_,z,kw,i,lt,T=sahne(t); kw.setdefault('exposure',.90)
    im=ciz(cam,F,bl,R_,z.out(),GL,**kw); a=S2[i]-.12
    # alt karartma
    if i!=8:
        if 'alt' not in CACHE: g=np.ones((H,1,1),'f4'); y=np.arange(H); g[:,0,0]=1-.50*np.clip((y-1250)/330,0,1)*(1-.35*np.clip((y-1700)/200,0,1))-.40*np.clip((190-y)/190,0,1); CACHE['alt']=g
        im=(im*CACHE['alt']).astype('u1')
    gol=False
    if i==6: td=an(6,"Daire'yle")-a+.35; tg=max(td+.55,an(6,'Gol!')-a+.05); gol=lt>=tg
    if i<8:
        q=eo((t-.15)/.4); bas(im,spr(('sk',gol or i>6),lambda:skor(gol or i>6)),W/2,150-120*(1-q),q,1+.18*math.exp(-(lt-tg)*5) if gol else 1.)
    # isimlikler
    if i==0:
        q=bk((t-.05)/.22)*1.; o=1-ss(1.35,1.6,t); bas(im,spr('t1',lambda:yazi('KARAR ANI',anton(180),BE,pad=50)),W/2,335,o,.6+.4*q if t<.4 else 1+.03*t); bas(im,spr('t2',lambda:yazi("90+2'DE SEN OLSAN?",mont(54,900),Y)),W/2,470,o*eo((t-.25)/.25))
        w=ss(.62,.72,lt/T); 
    if i in(1,2,3,4) or (i==5 and lt<1.35):
        for n,(h,ad,ts) in enumerate((('A','ŞUT',TA),('B','ORTA',TB),('C','SÜR',TC))):
            k=bk((t-ts)/.28) if t>ts else 0
            if k<=0: continue
            d=0
            if h=='A' and (i>3 or i==3 and lt>.32*T+.42): d=1
            if h=='B' and (i>4 or i==4 and lt>.8*T): d=1
            if h=='C' and i==5: d=2
            on=(i==3 and h=='A') or (i==4 and h=='B') or d==2; sc=k*(1.06 if on else 1)
            if i==2: sc*=1+.03*math.sin((t*2*PI)*1.0+n*.0)
            al=(1 if i<3 or on else .55)*(1-ss(1.05,1.35,lt) if i==5 else 1); bas(im,spr(('s',h,d),lambda:secenek(h,ad,d)),W/2+(n-1)*(334 if i<3 else 284),1290 if i<3 else 268,al,sc*(1 if i<3 else .82))
    if i in(1,2):
        for h,ts,pt in(('A',TA,(-.3,0,9.5)),('B',TB,(9.6,0,17.5)),('C',TC,(-2.6,0,27.6))):
            k=bk((t-ts-.2)/.25) if t>ts+.2 else 0
            if k>0: x,y,_=cam.p(pt); x=min(x,985); bas(im,spr(('h',h),lambda:harf(h)),x,y,1,k)
    if i==2:
        t0=S[2]+D[2]+.15; q=t-t0
        if 0<=q<3:
            n=3-int(q); f=q%1; sp=spr(('g',n),lambda:yazi(str(n),anton(520),BE if n>1 else KI,pad=80)); bas(im,sp,W/2,820,1-ss(.75,1,f),1.5-.5*eo(f/.18)+.04*f)
            ov=im.copy(); cv2.ellipse(ov,(W//2,820),(330,330),-90,0,360*(1-q/3),Y if n>1 else KI,16,cv2.LINE_AA); im=ov
    if i==3:
        vb=.32*T+.42
        if lt>vb: k=eo((lt-vb)/.16); bas(im,spr('d1',lambda:damga('BLOK!',KI)),W/2,455,k,1.8-.8*k)
    if i==4 and lt>.8*T: k=eo((lt-.8*T)/.16); bas(im,spr('d2',lambda:damga('KALECİDE KALDI',KI)),W/2,455,k,1.8-.8*k)
    if i==5:
        tr=an(5,"R2'ye")-a
        if lt>tr-.05: k=bk((lt-tr+.05)/.25); o=1-ss(T-.35,T-.15,lt); bas(im,spr('r2',lambda:tus('R2')),W/2,1330,o,k)
        elif lt<1.3: pass
        if lt<1.5: k=bk(lt/.25); bas(im,spr('d3',lambda:damga('DOĞRU CEVAP: C',Y)),W/2,455,1-ss(1.2,1.5,lt),k)
    if i==6:
        tp=an(6,"Üçgen'e")-a
        if tp-.05<lt<tp+1.9: bas(im,spr('uc',lambda:tus('ÜÇGEN')),W/2,1330,1-ss(tp+1.6,tp+1.9,lt),bk((lt-tp+.05)/.25))
        t3=an(6,"Daire'yle")-a
        if t3-.05<lt<tg: bas(im,spr('da',lambda:tus('DAİRE')),W/2,1330,1,bk((lt-t3+.05)/.25))
        if gol:
            h=lt-tg; im=np.clip(im.astype('f4')+230*math.exp(-h*9),0,255).astype('u1') if h<.4 else im
            for x,y,v,f,w,c,b in KF:
                yy=y+v*h*1.35+260; xx=x+40*math.sin(h*3+f)
                if -30<yy<H: 
                    co,si=math.cos(h*w+f),math.sin(h*w*.7+f); p=np.array([[-b,-b*.45*co],[b,-b*.45*co],[b,b*.45*co],[-b,b*.45*co]]); r=np.array([[math.cos(f+h*2),-math.sin(f+h*2)],[math.sin(f+h*2),math.cos(f+h*2)]]); cv2.fillPoly(im,[np.int32((p@r.T+[xx,yy])*16)],tuple(int(q*(.65+.35*abs(si))) for q in c),cv2.LINE_AA,4)
            k=eo(h/.18); bas(im,spr('gol',lambda:yazi('GOL!',anton(440),Y,pad=80)),W/2,560,1,1.7-.7*k+.03*h)
    if i==7:
        t1=an(7,'önce')-a;t2=an(7,'sonra')-a;t3=an(7,'Sen')-a; o=1-ss(t3-.2,t3,lt)
        for n,(q,m) in enumerate(((t1,'Stoperi üstüne çek'),(t2,'Boşluğa ara pas'))):
            if lt>q: 
                def ku(n=n,m=m):
                    l=levha(780,116,KO,24,al=240); d=ImageDraw.Draw(l); d.ellipse([22,18,110,106],fill=(*Y,255)); d.text((66,61),str(n+1),font=anton(60),fill=KO,anchor='mm'); d.text((138,62),m,font=mont(48,800),fill=BE,anchor='lm'); return l
                k=eo((lt-q)/.3); bas(im,spr(('ku',n),ku),W/2-(1-k)*200,1268+n*126,k*o)
        if lt>t3:
            bas(im,spr('sn',lambda:yazi('SEN HANGİSİNİ SEÇTİN?',anton(92),BE,pad=40)),W/2,1215,eo((lt-t3)/.2))
            for n,(h,ad) in enumerate((('A','ŞUT'),('B','ORTA'),('C','SÜR'))): bas(im,spr(('s',h,0),lambda:secenek(h,ad,0)),W/2+(n-1)*334,1360,1,bk((lt-t3-.08*n)/.28))
    if i==8:
        im=(im*(1-.35*np.clip((np.arange(H)-1000)/300,0,1))[:,None,None]).astype('u1')
        k=eo((lt-.1)/.4); bas(im,spr('fj',lambda:yazi('futjeton.net',anton(178),SA,pad=60)),W/2,1215+40*(1-k),k)
        for n,(w,m) in enumerate((('coin,','FC 27 COIN'),('WL','WL BOOST'),('div','DİV KASMA'))):
            q=an(8,w)-a; k=bk((lt-q)/.25) if lt>q else 0
            def hp(m=m): l=levha(300,92,(20,26,34),46,cer=SA,al=245); ImageDraw.Draw(l).text((154,51),m,font=mont(38,800),fill=BE,anchor='mm'); return l
            if k>0: bas(im,spr(('hp',m),hp),W/2+(n-1)*324,1385,1,k)
        bas(im,spr('ea',lambda:yazi('EA ile bağlantılı değildir',mont(26,500),(150,160,172),golge=False)),W/2,1660,.9)
        im=(im*cl((TOP-t)/.35)).astype('u1')
    bas(im,spr('mk',marka),W/2,1780,.0 if i==8 else .95)
    if i<8: altyazi(im,t)
    # kesmelerde kisa isik
    h=lt if i in(3,4,5,8) else 9
    if h<.12: im=np.clip(im.astype('f4')*(1+1.2*(1-h/.12)),0,255).astype('u1')
    return im
def harf(h):
    s=2;im=Image.new('RGBA',(130*s,130*s));d=ImageDraw.Draw(im);d.ellipse([8*s,8*s,122*s,122*s],fill=(*KO,240),outline=(*Y,255),width=6*s);d.text((65*s,64*s),h,font=anton(74*s),fill=Y,anchor='mm');return im.resize((130,130),Image.LANCZOS)
if __name__=='__main__':
    if sys.argv[1]=='bak':
        ts=[eval(x) for x in sys.argv[3:]]; o=[kare(x)[::2,::2] for x in ts]; n=6; o+= [o[0]*0]*((-len(o))%n); cv2.imwrite(sys.argv[2],np.concatenate([np.concatenate(o[k:k+n],1) for k in range(0,len(o),n)])[...,::-1])
    elif sys.argv[1]=='bilgi': print([round(x,2) for x in S],round(TOP,2),N,[round(x,2) for x in D]); [print([(w,round(a,2)) for w,a,b in p]) for h in HZ for p in h]
    else:
        a,b=int(sys.argv[2]),int(sys.argv[3]); y=sys.argv[4]
        p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-threads','1',y+'.tmp.mp4'],stdin=subprocess.PIPE)
        for k in range(a,b): p.stdin.write(kare(k/FPS).tobytes())
        p.stdin.close(); assert p.wait()==0; os.replace(y+'.tmp.mp4',y)
