from eng import *
W,H,FPS=1080,1920,30
LOGO=os.path.join(KOK,'..','varlik','fj-logo.png')
if not os.path.exists(LOGO): LOGO='/home/claude/fut10-bot/varlik/fj-logo.png'
def cl(x,a=0.,b=1.): return max(a,min(b,x))
def ss(a,b,x): x=cl((x-a)/(b-a)); return x*x*(3-2*x)
def eo(x): x=cl(x); return 1-(1-x)**3
def bk(x): x=cl(x); return 1+2.3*(x-1)**3+1.3*(x-1)**2
def mix(a,b,k): return np.array(a,float)*(1-k)+np.array(b,float)*k
# --- 2B ---
Y=(57,255,136);BE=(244,248,250);KO=(9,14,20);KI=(235,40,55);SA=(255,184,40)
CACHE={}
def spr(key,fn):
    if key not in CACHE: CACHE[key]=np.array(fn()).astype('f4')
    return CACHE[key]
_buyuk={}
def bas(im,sp,cx,cy,a=1.,s=1.,add_=False):
    if a<=.003 or s<=.02: return
    r=im.shape[1]/W; k=s*r      # yazilar 1080 olcusunde tasarlanir, cikis boyuna gore buyutulur
    if abs(k-1)>.002:
        b=_buyuk.get(id(sp)) if abs(s-1)<=.002 else None
        if b is None or b[0] is not sp or b[1]!=k:
            b=(sp,k,np.clip(cv2.resize(np.asarray(sp),None,fx=k,fy=k,interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC),0,255))
            if abs(s-1)<=.002: len(_buyuk)>160 and _buyuk.clear(); _buyuk[id(sp)]=b
        sp=b[2]
    h,w=sp.shape[:2]; x,y=int(round(cx*r-w/2)),int(round(cy*r-h/2)); x0,y0,x1,y1=max(x,0),max(y,0),min(x+w,im.shape[1]),min(y+h,im.shape[0])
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
def tr_up(s): return s.replace('i','İ').replace('ı','I').upper() if DIL=='tr' else s.upper()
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
def para():
    lg=np.array(Image.open(LOGO).convert('RGBA')).astype('f4'); lum=lg[...,:3].mean(-1)*(lg[...,3]/255); m=cv2.resize((lum>75).astype('f4'),(420,420),interpolation=cv2.INTER_AREA); m=cv2.GaussianBlur(m,(0,0),1.6)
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

RENK={'yesil':Y,'beyaz':BE,'kirmizi':KI,'sari':SA}
TUSR={'L1':BE,'L2':BE,'R1':BE,'R2':BE,'ÜÇGEN':(64,226,160),'DAİRE':(255,102,102),'ÇARPI':(120,170,255),'KARE':(240,130,210),'SOL ANALOG':BE,'SAĞ ANALOG':BE,'YÖN':BE}
def kol(tuslar,sol=(0,0),sag=(0,0),nabiz=1.0):
    """Genel oyun kolu cizimi (marka yok): basilan tuslar parlar, analoglar kayar."""
    s=2; w,h=420,270; im=Image.new('RGBA',(w*s,h*s)); d=ImageDraw.Draw(im); G=(34,43,55); K=(92,106,122); P=lambda *a:[v*s for v in a]
    on=lambda t: t in tuslar
    for t,x0,x1,y0,y1 in (('L2',52,128,6,34),('R2',292,368,6,34),('L1',46,134,40,58),('R1',286,374,40,58)):
        d.rounded_rectangle(P(x0,y0,x1,y1),9*s,fill=Y if on(t) else G,outline=Y if on(t) else K,width=2*s)
        d.text(((x0+x1)/2*s,(y0+y1)/2*s),t,font=mont((17 if t[1]=='2' else 13)*s,800),fill=KO if on(t) else (170,182,196),anchor='mm')
    m=Image.new('L',im.size); q=ImageDraw.Draw(m); q.rounded_rectangle(P(48,64,372,178),46*s,fill=255); q.ellipse(P(16,206,76,264),fill=255); q.ellipse(P(344,206,404,264),fill=255); q.polygon(P(52,100,16,236,76,240,150,176),fill=255); q.polygon(P(368,100,404,236,344,240,270,176),fill=255)
    mm=np.array(m.filter(__import__('PIL.ImageFilter',fromlist=['x']).GaussianBlur(4*s))); mm=((mm>127)*255).astype('u1'); m=Image.fromarray(mm).filter(__import__('PIL.ImageFilter',fromlist=['x']).GaussianBlur(1*s/2+.5))
    e=cv2.morphologyEx(mm,cv2.MORPH_GRADIENT,np.ones((5,5),'u1')); im.paste(Image.new('RGBA',im.size,(*G,255)),(0,0),m); im.paste(Image.new('RGBA',im.size,(*K,255)),(0,0),Image.fromarray(e))
    d=ImageDraw.Draw(im); d.rounded_rectangle(P(160,76,260,128),10*s,fill=(26,33,43),outline=K,width=2*s)
    c=(98,112); yo=on('YÖN')
    d.rounded_rectangle(P(c[0]-9,c[1]-28,c[0]+9,c[1]+28),5*s,fill=Y if yo else (70,82,96)); d.rounded_rectangle(P(c[0]-28,c[1]-9,c[0]+28,c[1]+9),5*s,fill=Y if yo else (70,82,96))
    for t,x,y in (('ÜÇGEN',322,84),('DAİRE',350,112),('ÇARPI',322,140),('KARE',294,112)):
        o=on(t); r=17 if o else 14; col=TUSR[t]
        if o:
            for k in (3,2,1): d.ellipse(P(x-r-4*k*nabiz,y-r-4*k*nabiz,x+r+4*k*nabiz,y+r+4*k*nabiz),outline=(*col,70+50*(3-k)),width=2*s)
        d.ellipse(P(x-r,y-r,x+r,y+r),fill=col if o else (26,33,43),outline=col if o else K,width=2*s); f=KO if o else (150,162,176); a=7
        if t=='ÜÇGEN': d.polygon(P(x,y-a-1,x+a,y+a-2,x-a,y+a-2),outline=f,width=2*s)
        elif t=='DAİRE': d.ellipse(P(x-a,y-a,x+a,y+a),outline=f,width=2*s+1)
        elif t=='ÇARPI': d.line(P(x-a+1,y-a+1,x+a-1,y+a-1),fill=f,width=2*s+1); d.line(P(x+a-1,y-a+1,x-a+1,y+a-1),fill=f,width=2*s+1)
        else: d.rectangle(P(x-a+1,y-a+1,x+a-1,y+a-1),outline=f,width=2*s)
    for t,x,y,v in (('SOL ANALOG',154,168,sol),('SAĞ ANALOG',266,168,sag)):
        o=on(t); d.ellipse(P(x-33,y-33,x+33,y+33),fill=(18,24,32),outline=Y if o else K,width=(4 if o else 2)*s); X,Z=x+v[0]*14,y+v[1]*14
        d.ellipse(P(X-22,Z-22,X+22,Z+22),fill=Y if o else (74,87,102),outline=(18,24,32),width=2*s); d.ellipse(P(X-12,Z-12,X+12,Z+12),outline=KO if o else (110,124,140),width=2*s)
        if o and (v[0] or v[1]): 
            n=np.array(v,float); n/=np.linalg.norm(n); u=np.array([-n[1],n[0]]); p=np.array([x,y])+n*50; d.polygon([tuple(z*s) for z in (p+n*11,p+u*10,p-u*10)],fill=Y)
    return im.resize((w,h),Image.LANCZOS)
KRG=levha(960,292,KO,34,cer=(70,84,98),cw=3,al=232)
def kolpanel(tuslar,ad,alt,sol,sag,nabiz):
    im=KRG.copy(); im.alpha_composite(kol(tuslar,sol,sag,nabiz),(24,16)); d=ImageDraw.Draw(im); col=TUSR.get(tuslar[0],BE) if tuslar else BE
    s=92
    while anton(s).getlength(ad)>470: s-=2
    sg=DIL=='ar'; d.text((934 if sg else 470,118),ad,font=anton(s),fill=col,anchor='rm' if sg else 'lm'); s=42
    while mont(s,800).getlength(alt)>470: s-=1
    d.text((934 if sg else 472,206),alt,font=mont(s,800),fill=BE,anchor='rm' if sg else 'lm'); return im
def baslik(sol,sag):
    f1,f2=anton(44),mont(34,800); a=f1.getlength(sol)+48; b=f2.getlength(sag)+56; im=levha(int(a+b),84,KO,18,al=238); d=ImageDraw.Draw(im); d.rounded_rectangle([8,8,8+a-8,84],14,fill=(*Y,255)); d.text((4+a/2,46),sol,font=f1,fill=KO,anchor='mm'); d.text((a+b/2,46),sag,font=f2,fill=BE,anchor='mm'); return im
def cip(h,ad,durum):   # bos aktif dogru yanlis
    f=Y if durum in('aktif','dogru') else KO; im=levha(300,96,f,18,cer={'bos':(70,82,94),'yanlis':KI}.get(durum,Y),al=242 if durum!='bos' else 190); d=ImageDraw.Draw(im); c=KO if f==Y else (125,137,150)
    d.text((46,53),h,font=anton(60),fill=c,anchor='mm'); s=34
    while mont(s,800).getlength(ad)>205: s-=1
    d.text((84,53),ad,font=mont(s,800),fill=c,anchor='lm')
    if durum=='yanlis': d.line([(18,52),(290,52)],fill=(*KI,255),width=6)
    return im
def satirla(t,F,w):
    o=[];c=''
    for x in t.split():
        if c and F.getlength(c+' '+x)>w: o.append(c); c=x
        else: c=(c+' '+x).strip()
    return o+[c]
def soru(ust,yaz):
    F=mont(62,800); L_=satirla(yaz,F,800); h=150+len(L_)*78; im=Image.new('RGBA',(940,h+50)); d=ImageDraw.Draw(im); d.rounded_rectangle([6,6,934,h],36,fill=(246,249,251,250)); d.polygon([(120,h-4),(220,h-4),(130,h+44)],fill=(246,249,251,250))
    uw=int(anton(40).getlength(ust))+44; ux=892-uw if DIL=='ar' else 48; d.rounded_rectangle([ux,40,ux+uw,104],14,fill=(*KO,255)); d.text((ux+uw/2,73),ust,font=anton(40),fill=Y,anchor='mm')
    for i,x in enumerate(L_): d.text((890 if DIL=='ar' else 50,160+i*78),x,font=F,fill=KO,anchor='rm' if DIL=='ar' else 'lm')
    return im

def tabela(st,sk):
    if DIL=='tr':
        from yayin import saat
        return saat(sk,False,st)
    im=levha(640,86,KO,16,al=240); d=ImageDraw.Draw(im); d.rounded_rectangle([8,8,150,86],12,fill=(*Y,255)); d.text((79,47),st,font=anton(42),fill=KO,anchor='mm'); d.rectangle([166,22,174,72],fill=(245,248,250)); d.text((262,47),METIN[0],font=mont(36,800),fill=BE,anchor='mm'); d.text((384,46),sk,font=anton(50),fill=BE,anchor='mm'); d.text((522,47),METIN[1],font=mont(36,800),fill=BE,anchor='mm'); d.rectangle([622,22,630,72],fill=(235,40,55)); return im
def tahtabaslik(ad,ust):
    f=anton(104); g=mont(32,800); w=int(max(f.getlength(ad),g.getlength(ust)))+110; im=levha(w,196,KO,22,cer=Y,cw=5,al=240); d=ImageDraw.Draw(im); d.text((w/2+4,38),ust,font=g,fill=Y,anchor='mm'); d.text((w/2+4,122),ad,font=f,fill=BE,anchor='mm'); return im
def ayarres(ad,de):
    im=levha(446,112,KO,18,cer=(70,84,98),cw=3,al=236); d=ImageDraw.Draw(im); d.text((26,36),ad,font=mont(27,800),fill=(160,174,188),anchor='lm'); d.text((26,80),de,font=anton(52),fill=Y,anchor='lm')
    if de.isdigit(): x0,x1=150,420; d.rounded_rectangle([x0,72,x1,88],8,fill=(48,58,68,255)); x=x0+(x1-x0)*int(de)/100; d.rounded_rectangle([x0,72,x,88],8,fill=(*Y,255)); d.ellipse([x-15,65,x+15,95],fill=(*BE,255))
    return im
def mevkires(m,secili=False):
    f=anton(40); w=max(84,int(f.getlength(m))+34); im=levha(w,56,Y if secili else KO,12,cer=KO if secili else BE,cw=3,al=250 if secili else 236); ImageDraw.Draw(im).text((w/2+4,33),m,font=f,fill=KO if secili else BE,anchor='mm'); return im
def rolres(m,rol,odak):
    f=anton(46); g=mont(26,800); e=anton(44); mw=int(e.getlength(m))+36; tw=int(max(f.getlength(rol),g.getlength(odak)))+60; w=mw+tw; im=levha(w,112,Y,16,al=250); d=ImageDraw.Draw(im); d.rounded_rectangle([8,8,mw+2,112],13,fill=(*KO,255)); d.text((5+mw/2,61),m,font=e,fill=Y,anchor='mm')
    d.text((mw+28,42 if odak else 61),rol,font=f,fill=KO,anchor='lm')
    if odak: d.text((mw+28,84),odak,font=g,fill=KO,anchor='lm')
    return im
def oktepe(c):
    s=3; im=Image.new('RGBA',(64*s,50*s)); d=ImageDraw.Draw(im); d.polygon([(6*s,6*s),(58*s,6*s),(32*s,44*s)],fill=(*c,255),outline=(9,14,20,255),width=4*s); return im.resize((64,50),Image.LANCZOS)
def radarzemin():
    w,h=420,190; s=2; im=Image.new('RGBA',(w*s,h*s)); d=ImageDraw.Draw(im); d.rounded_rectangle([0,0,w*s-1,h*s-1],18*s,fill=(9,20,16,165)); L=(255,255,255,120); k=2*s; a,b,c,e=14*s,10*s,(w-14)*s,(h-10)*s
    d.rectangle([a,b,c,e],outline=L,width=k); m=w*s//2; d.line([(m,b),(m,e)],fill=L,width=k); d.ellipse([m-34*s,h*s//2-34*s,m+34*s,h*s//2+34*s],outline=L,width=k); y0,y1=int((h/2-50)*s),int((h/2+50)*s); d.rectangle([c-62*s,y0,c,y1],outline=L,width=k); d.rectangle([a,y0,a+62*s,y1],outline=L,width=k)
    d.text((m,(h-24)*s),'FUT10',font=anton(22*s),fill=(57,255,136,210),anchor='mm'); return im.resize((w,h),Image.LANCZOS)

def flas():
    y,x=np.mgrid[-40:41,-40:41]; r=np.hypot(x,y); a=np.clip(255*np.exp(-(r/7)**2)+90*np.exp(-(r/20)**2)+120*np.exp(-np.abs(y)/1.6)*np.exp(-(x/18.)**2),0,255); return np.dstack([np.full_like(a,250),np.full_like(a,252),np.full_like(a,255),a])
def tekraretiket():
    im=levha(236,76,KO,14,cer=Y,cw=4,al=245); d=ImageDraw.Draw(im); d.polygon([(28,24),(28,60),(50,42)],fill=Y); d.polygon([(50,24),(50,60),(72,42)],fill=Y); d.text((154,43),METIN[2],font=anton(44),fill=BE,anchor='mm'); return im
def oyuncuplaka(no,ad,en):
    im=levha(270,96,KO,14,al=215); d=ImageDraw.Draw(im); d.rounded_rectangle([12,14,76,90],10,fill=(*Y,255)); d.text((44,51),no,font=anton(52),fill=KO,anchor='mm'); s=32
    while mont(s,800).getlength(ad)>172: s-=1
    d.text((90,36),ad,font=mont(s,800),fill=BE,anchor='lm'); d.rounded_rectangle([90,62,260,78],8,fill=(48,58,68,255)); c=Y if en>.5 else SA if en>.3 else KI; d.rounded_rectangle([90,62,90+int(170*en),78],8,fill=(*c,255)); return im

def kartresim(yol,L_):
    """kart gorselini boya getirir, arkasina golge koyar"""
    from PIL import ImageFilter
    k=Image.open(yol).convert('RGBA'); b=k.getbbox(); k=k.crop(b) if b else k; k=k.resize((L_,int(k.height*L_/k.width)),Image.LANCZOS); p=44; z=Image.new('RGBA',(k.width+2*p,k.height+2*p),(0,0,0,0)); g=Image.new('RGBA',z.size,(0,0,0,0)); g.paste((0,0,0,190),(p,p+12),k.split()[3]); z.alpha_composite(g.filter(ImageFilter.GaussianBlur(16))); z.alpha_composite(k,(p,p)); return z

OKLU={'RS>v':('R',.7,.7),'RS<v':('R',-.7,.7),'RS>':('R',1,0),'RS<':('R',-1,0),'RSv':('R',0,1),'RS^':('R',0,-1),'RS.':('R',0,0),'LS^':('L',0,-1),'LS<':('L',-1,0),'LS>':('L',1,0)}
def _analog(harf,dx,dy):
    s=2; im=Image.new('RGBA',(180*s,96*s),(0,0,0,0)); d=ImageDraw.Draw(im); K_=(16,22,30); c=(48*s,48*s); d.ellipse([c[0]-44*s,c[1]-44*s,c[0]+44*s,c[1]+44*s],fill=K_); d.text(c,harf,font=mont(50*s,900),fill=(250,251,252),anchor='mm')
    q=np.array([136*s,48*s],float)
    if not(dx or dy): d.ellipse([q[0]-12*s,q[1]-12*s,q[0]+12*s,q[1]+12*s],fill=(24,150,90)); return im.resize((180,96),Image.LANCZOS)
    v=np.array([dx,dy],float); v/=np.linalg.norm(v); n=np.array([-v[1],v[0]]); G_=(24,150,90); d.line([tuple(q-v*34*s),tuple(q+v*8*s)],fill=G_,width=17*s); d.polygon([tuple(q+v*38*s),tuple(q+v*4*s+n*27*s),tuple(q+v*4*s-n*27*s)],fill=G_); return im.resize((180,96),Image.LANCZOS)
def aboneres(yarin=''):
    """son iki saniyedeki abone cagrisi"""
    a,b={'tr':(yarin or 'HER GÜN 19.00','ABONE OL'),'en':('NEW VIDEO EVERY DAY','SUBSCRIBE'),'ar':('فيديو جديد كل يوم','اشترك')}[DIL]
    f,g=mont(38,800),anton(50)
    if DIL=='tr' and f.getlength(a)>600:
        f=mont(int(38*595/f.getlength(a)),800)
    w1,w2=int(f.getlength(a)),int(g.getlength(b)); w=w1+w2+130; im=levha(w,104,KO,52,al=240); d=ImageDraw.Draw(im)
    d.text((44+w1/2,57),a,font=f,fill=BE,anchor='mm'); d.rounded_rectangle([w-w2-58,14,w-6,98],42,fill=(*KI,255)); d.text((w-w2/2-32,56),b,font=g,fill=BE,anchor='mm'); return im
def kombores(tuslar):
    """ustte buyuk tus dizisi: beyaz hap icinde L1 + R1 + (daire)"""
    F=anton(96); RK={'DAİRE':(232,58,66),'ÇARPI':(74,120,232),'KARE':(224,92,170),'ÜÇGEN':(28,176,120)}; g=[]
    for i,t in enumerate(tuslar):
        if i: g.append(('sonra',74) if tuslar[i-1:i+1]==['DAİRE','ÇARPI'] else ('+',58))
        g.append((t,180 if t in OKLU else 96 if t in RK else int(F.getlength(t))+16))
    w=sum(x for _,x in g)+18*(len(g)-1)+96; im=Image.new('RGBA',(w+30,190),(0,0,0,0)); d=ImageDraw.Draw(im); d.rounded_rectangle([12,18,w+18,182],58,fill=(0,0,0,110)); d.rounded_rectangle([8,8,w+14,170],56,fill=(250,251,252,255)); x=8+51; y=89
    for t,k in g:
        c=x+k/2
        if t in OKLU:
            im.alpha_composite(_analog(*OKLU[t]),(int(c-90),int(y-48)))
        elif t=='sonra':
            d.line([(c-32,y),(c+25,y)],fill=KO,width=11)
            d.line([(c+5,y-24),(c+30,y),(c+5,y+24)],fill=KO,width=11,joint='curve')
        elif t=='+': d.text((c,y-4),'+',font=mont(74,900),fill=(120,130,140),anchor='mm')
        elif t in RK:
            q=RK[t]; e=40
            if t=='DAİRE': d.ellipse([c-e,y-e,c+e,y+e],outline=q,width=15)
            elif t=='KARE': d.rounded_rectangle([c-e+3,y-e+3,c+e-3,y+e-3],6,outline=q,width=14)
            elif t=='ÇARPI': [d.line([(c-e+4,y-s_*(e-4)),(c+e-4,y+s_*(e-4))],fill=q,width=16) for s_ in(1,-1)]
            else: d.polygon([(c,y-e),(c+e+3,y+e-6),(c-e-3,y+e-6)],outline=q,width=14)
        else: d.text((c,y),t,font=F,fill=(16,22,30),anchor='mm')
        x+=k+18
    return im
