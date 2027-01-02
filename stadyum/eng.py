import ctypes as C, numpy as np, cv2, math
from PIL import Image, ImageDraw, ImageFont
import os,subprocess,sys
KOK=os.path.dirname(os.path.abspath(__file__)); FD=os.path.join(KOK,'..','fonts','')
if not os.path.isdir(FD): FD='/home/claude/fut10-bot/fonts/'
for _a,_b in (('r.so','gcc -O3 -march=native -ffast-math -w -shared -fPIC r.c -o r.so -lm'.split()),):
    _dosya=os.path.join(KOK,_a)
    if not os.path.isfile(_dosya) or os.path.getmtime(_dosya)<os.path.getmtime(os.path.join(KOK,'r.c')):
        # Publish atomically: parallel workers must never dlopen a partial binary.
        import tempfile
        with tempfile.TemporaryDirectory(dir=KOK) as build:
            hedef=os.path.join(build,_a)
            _b[_b.index('-o')+1]=hedef
            subprocess.run(_b,cwd=KOK,check=True)
            os.replace(hedef,_dosya)
DIL=os.environ.get('DIL','tr'); METIN={'tr':('SEN','RAKİP','TEKRAR'),'en':('YOU','RIVAL','REPLAY'),'ar':('أنت','الخصم','إعادة')}[DIL]
class ArFont(ImageFont.FreeTypeFont):
    """Arapca yaziyi sagdan sola, Latin harf ve rakami kanalin kendi fontuyla cizer"""
    lat=None
    def _s(s,t,k):
        if any('\u0600'<=c<='\u06ff' for c in str(t)): k['direction']='rtl'; return super()
        return s.lat
    def getbbox(s,t,*a,**k): return s._s(t,k).getbbox(t,*a,**k)
    def getlength(s,t,*a,**k): return s._s(t,k).getlength(t,*a,**k)
    def getmask2(s,t,*a,**k):
        a=list(a)
        if len(a)>1: a[1]='rtl' if any('\u0600'<=c<='\u06ff' for c in str(t)) else None
        q=s._s(t,k)
        if len(a)>1: k.pop('direction',None)
        return q.getmask2(t,*a,**k)
def _ar(ad,s,lat,kat):
    f=ArFont(os.path.join(KOK,'fontar',ad),int(s*kat)); f.lat=lat; return f
if DIL=='ar':
    from PIL import features; assert features.check('raqm'),'Arapca yazi destegi (raqm/fribidi) yok'
def anton(s):
    f=ImageFont.truetype(FD+'Anton-Regular.ttf',s); return _ar('Lalezar-Regular.ttf',s,f,1.12) if DIL=='ar' else f
def mont(s,w=800):
    f=ImageFont.truetype(FD+'Montserrat.ttf',s)
    try: axes=f.get_variation_axes()
    except OSError: axes=[]  # Sabit ağırlıklı çevrimdışı yazı tipi
    if axes: f.set_variation_by_axes([w])
    return _ar('Tajawal-Black.ttf',s,f,1.14) if DIL=='ar' else f
L=C.CDLL(os.path.join(KOK,'r.so')); fp=C.POINTER(C.c_float); K=[]
def ap(a,t=C.c_float): K.append(a); return a.ctypes.data_as(C.POINTER(t))
class Inst(C.Structure): _fields_=[('mesh',C.c_int),('num',C.c_int),('M',C.c_float*9),('pos',C.c_float*3),('scale',C.c_float),('pal',C.c_float*27),('glow',C.c_float*3),('mat',C.c_float),('numy',C.c_float),('halka',C.c_float),('doku',C.c_int),('kes',C.c_int)]
class Sc(C.Structure): _fields_=[('eye',C.c_float*3),('tgt',C.c_float*3),('fov',C.c_float),('focus',C.c_float),('apert',C.c_float),('roll',C.c_float),('exposure',C.c_float),('sat',C.c_float),('gl',C.c_float*4),('gw',C.c_int),('gh',C.c_int),('ball',C.c_float*3),('ballR',C.c_float*9),('ballr',C.c_float),('netk',C.c_float*3),('nett',C.c_float),('ni',C.c_int),('lc',C.c_float*3),('lext',C.c_float),('bordt',C.c_float),('fade',C.c_float),('cosku',C.c_float)]
def put(i,V,N,T,P,A):
    V,N,T,P,A=[np.ascontiguousarray(x) for x in (V.astype('f4'),N.astype('f4'),T.astype('i4'),P.astype('f4'),A.astype('f4'))]
    K.extend((V,N,P,A,T)); L.set_mesh(i,len(V),len(T),*[x.ctypes.data for x in (V,N,P,A,T)])
import insan as IN
import mekanik,karakter
AG={}; YUVA={}; DK={}; _sr=[0]; L.derile.argtypes=[C.c_int]+[C.c_void_p]*7; L.set_uv.argtypes=[C.c_int,C.c_void_p,C.c_float]; L.set_doku.argtypes=[C.c_int]*3+[C.c_void_p]*2+[C.c_int]*2; L.set_mesh.argtypes=[C.c_int]*3+[C.c_void_p]*5
def portreli(kit):
    anahtar=(kit,'portre')
    if anahtar in AG: return AG[anahtar]
    if not hasattr(portreli,'atlas'):
        # Yüz dosyası sadece çalışma anında yerel özel dizinden alınır.
        atlas=cv2.imread(karakter.yol(),cv2.IMREAD_COLOR)
        if atlas is None or atlas.shape[:2]!=(1254,1254):
            raise ValueError('Kadro portre dokusu eksik veya biçimi hatalı')
        portreli.atlas=cv2.cvtColor(atlas,cv2.COLOR_BGR2RGBA)
        L.set_doku(61,1254,1254,portreli.atlas.ctypes.data,None,0,0)
        L.set_face.argtypes=[C.c_int,C.c_void_p,C.c_int,C.c_int]
    kaynak=karakter.KADRO[kit].kafa
    govde,bas=kisi(kit),kisi(kaynak)
    tex=DK[kit][0]
    if tex.shape[1]//tex.shape[0]!=DK[kaynak][0].shape[1]//DK[kaynak][0].shape[0]:
        raise ValueError('Uyumsuz doku düzeni')
    g=IN.KISI[kit][1]
    m=IN.ag(IN.KISI[kaynak][0],g,tex.shape[1]//tex.shape[0])
    m.update(d=govde['d'],s=govde['s'],hd=bas['d']-1)
    karakter.isle(m,kit,len(IN.Z[f'g{g}_V']))
    AG[anahtar]=m
    return m

def kisi(kit):
    if kit not in AG:
        c,n=IN.doku(kit); i=len(DK)
        if IN.YAKIN is not None and kit not in IN.YAKIN: c=np.ascontiguousarray(cv2.resize(c,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)); n=np.ascontiguousarray(cv2.resize(n,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA))   # sahnede isi olmayan oyuncu: kucuk doku (bellek)
        else: n=np.ascontiguousarray(cv2.resize(n,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA))
        DK[kit]=(c,n,i); L.set_doku(i,c.shape[1],c.shape[0],c.ctypes.data,n.ctypes.data,n.shape[1],n.shape[0]); h,g=IN.KISI[kit][:2]; m=IN.ag(h,g,c.shape[1]//c.shape[0]); m['d']=i+1; m['s']=IN.KISI[kit][5]; m['A']=np.ones(len(m['V']),'f4'); AG[kit]=m
    return AG[kit]
# --- doku ---
rng=np.random.default_rng(5)
def tile(sig):
    n=rng.normal(size=(1024,1024)).astype('f4'); f=np.fft.rfft2(n); fx=np.fft.rfftfreq(1024)[None];fy=np.fft.fftfreq(1024)[:,None]
    a=np.fft.irfft2(f*np.exp(-2*(np.pi*sig)**2*(fx*fx+fy*fy)),s=(1024,1024)); return a/a.std()
NO=np.clip(.5+.16*(tile(.8)*.7+tile(3)*.6+tile(12)*.4),0,1).astype('f4')
PW,PH=4096,2048
def pano():
    a=np.zeros((PH,PW,3),'f4'); y=(.5-(np.arange(PH)+.5)/PH)*180; e=y[:,None]
    sky=np.exp(-np.clip(e-14,0,90)/16)
    a+=np.stack([.010+.030*sky,.016+.055*sky,.030+.085*sky],-1)
    st=((e>-24)&(e<19)).astype('f4')[...,None]; a=a*(1-st)+st*np.array([.018,.026,.040],'f4')
    # tribun katlari
    for lo,hi,g in ((-19,-12.5,1.15),(-11,-4.5,1.1),(-3,3,1.),(4.2,10,.9),(11.4,18,.75)):
        n=4600; X=rng.integers(0,PW,n);E=rng.uniform(lo,hi,n); Y=((.5-E/180)*PH).astype(int)
        for x,yy in zip(X,Y):
            h=rng.random(); c=np.array([.9,.92,1.] if h<.45 else [1.,.25,.2] if h<.6 else [.25,.45,1.] if h<.72 else [1.,.8,.45] if h<.9 else [.2,1.,.5],'f4')
            cv2.circle(a,(int(x),int(yy)),int(rng.integers(1,4)),(c*rng.uniform(.03,.17)*g).tolist(),-1)
        for x in range(0,PW,170): cv2.line(a,(x,int((.5-lo/180)*PH)),(x+14,int((.5-hi/180)*PH)),(.012,.016,.024),3)
    yy=int((.5-9.2/180)*PH); a[yy-5:yy+5]=np.array([.03,.17,.09])
    a=cv2.GaussianBlur(a,(0,0),2.2)
    for x in rng.integers(0,PW,0):  # telefon isiklari
        E=rng.uniform(-17,17); cv2.circle(a,(int(x),int((.5-E/180)*PH)),4,(.30,.32,.36),-1,cv2.LINE_AA)
    # projektorler
    for u in (.14,.33,.42,.58,.67,.86):
        cx=int(u*PW); cy=int((.5-27/180)*PH)
        for r in range(3):
            for k in range(6): cv2.circle(a,(cx+(k*22-55),cy+(r*24-24)),9,(7.5,7.8,8.4),-1,cv2.LINE_AA)
    g=cv2.GaussianBlur(a,(0,0),60); a+=g*.55
    small=cv2.resize(a,(512,256),interpolation=cv2.INTER_AREA); b=cv2.resize(cv2.GaussianBlur(small,(0,0),3.2),(PW,PH))
    return np.ascontiguousarray(np.stack([cv2.resize(q,(1024,512),interpolation=cv2.INTER_AREA) for q in (a,b)]).astype('f4'))
PA=pano()
PANO=os.environ.get('PANO','KARAR ANI')
def nums():
    o=[]
    for t in ('10','7','11','4','5','1','9','3','6','8'):
        im=Image.new('L',(256,320)); d=ImageDraw.Draw(im); d.text((128,160),t,font=anton(280),fill=255,anchor='mm'); o.append(np.array(im))
    return np.ascontiguousarray(np.stack(o))
NU=nums()
def board():
    im=Image.new('RGB',(6144,256),(3,10,14)); d=ImageDraw.Draw(im)
    G=(57,255,136); O=(255,170,40)
    x=0
    for t,bg,fg,w in (('FUT10',(6,20,16),G,900),('19.00  •  FUT10',(21,36,55),(218,241,255),1400),(PANO,(6,14,24),(245,248,255),1344),('FC 27',(10,96,52),(250,252,255),1300),('FUT10',(12,14,18),G,1200)):
        d.rectangle([x,0,x+w,256],fill=bg); d.text((x+w/2,128),t,font=anton(190) if anton(190).getlength(t)<w-60 else anton(int(190*(w-60)/anton(190).getlength(t))),fill=fg,anchor='mm'); x+=w
    return np.ascontiguousarray(np.array(im))
BO=board()
L.set_tex(ap(NO),ap(PA),1024,512,ap(NU,C.c_uint8),256,320,ap(BO,C.c_uint8),6144,256)
if os.environ.get('SEYIRCI')!='0':
    _y=os.path.join(KOK,'doku','taraftar.png')
    if not os.path.exists(_y): subprocess.run([sys.executable,os.path.join(KOK,'seyirci.py')],check=True)
    _s=np.ascontiguousarray(cv2.imread(_y,-1)[...,[2,1,0,3]]); L.set_doku(63,_s.shape[1],_s.shape[0],_s.ctypes.data,None,0,0)
def pankart():
    """taraftarin elinde tuttugu pankartlar: 2x4 atlas"""
    im=Image.new('RGB',(2048,1024)); d=ImageDraw.Draw(im); P={'tr':('HAYDİ FUT10!','FUT10','GOOOL!','FC 27','10 NUMARA','ABONE OL','HER GÜN 19:00','ŞAMPİYON BİZİZ'),'en':('COME ON FUT10!','FUT10','GOOOAL!','FC 27','NUMBER 10','SUBSCRIBE','EVERY DAY','CHAMPIONS'),'ar':('FUT10','FUT10','GOOOAL!','FC 27','FUT10','FUT10','FC 27','FUT10')}[DIL]
    R=((244,246,248),(18,48,92)),((255,160,34),(18,14,8)),((196,18,32),(255,255,255)),((12,104,56),(255,255,255)),((18,48,92),(255,255,255)),((255,255,255),(200,16,30)),((20,22,28),(57,255,136)),((240,200,40),(24,20,10))
    for i,(t,(z,y)) in enumerate(zip(P,R)):
        x0,y0=(i&1)*1024,(i>>1)*256; d.rectangle([x0,y0,x0+1023,y0+255],fill=z); d.rectangle([x0+10,y0+10,x0+1013,y0+245],outline=y,width=7); s=190; f=ImageFont.truetype(FD+'Anton-Regular.ttf',s)
        while f.getlength(t)>930: s-=6; f=ImageFont.truetype(FD+'Anton-Regular.ttf',s)
        d.text((x0+512,y0+128),t,font=f,fill=y,anchor='mm')
    return np.ascontiguousarray(np.dstack([np.array(im),np.full((1024,2048),255,'u1')]))
if os.environ.get('SEYIRCI')!='0': _pk=pankart(); L.set_doku(62,2048,1024,_pk.ctypes.data,None,0,0)
def lin(h): return tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))
def pal(skin,hair,shirt,shorts,socks,boots,base,inner,num): return [c for h in (skin,hair,shirt,shorts,socks,boots,base,inner,num) for c in lin(h)]
def tk(h,k): return tuple(min(1,c*k) for c in lin(h))
TEN=['f0c4a0','e0a880','c98d63','a86c45','7d4b2e','55331f']; SAC=['15100d','2b1a11','4a2d18','8a5c2c','c49a55','15100d','0c0a0a']
def forma(ust,sort,corap,kram,taban,num,h): return pal(TEN[(h*5+2)%6],SAC[(h*3+1)%7],ust,sort,corap,kram,taban,'0b0f14',num)
NUM={'10':0,'7':1,'11':2,'4':3,'5':4,'1':5,'9':6,'3':7,'6':8,'8':9}; KRAM=['f2f2f2','ff5a1f','d8ff2a','101214','28c8ff','ffd23a']
KIT={}
for _n,_i in NUM.items():
    KIT['b'+_n]=(forma('f1f3f5','14263f','f1f3f5',KRAM[_i%6],'1fe07c','14263f',_i),_i); KIT['k'+_n]=(forma('c4121f','6d0a14','c4121f',KRAM[(_i+2)%6],'ff2a3c','ffffff',_i+3),_i)
KIT['gk']=(forma('f0a81c','20180a','f0a81c','101214','ff2a3c','201405',1),5); KIT['bgk']=(forma('f0a81c','20180a','f0a81c','101214','1fe07c','201405',4),5); KIT['hk']=(forma('17191d','101114','17191d','101214','000000','17191d',7),5)
def rot(yaw,pitch=0,roll=0):
    c,s=math.cos,math.sin
    Y=np.array([[c(yaw),0,s(yaw)],[0,1,0],[-s(yaw),0,c(yaw)]]);X=np.array([[1,0,0],[0,c(pitch),-s(pitch)],[0,s(pitch),c(pitch)]]);Z=np.array([[c(roll),-s(roll),0],[s(roll),c(roll),0],[0,0,1]])
    return Y@X@Z
SC=1.62
def fig(kit,poz,x,zz,yaw,y=0,pitch=0,roll=0,glow=(0,0,0),sc=SC,faz=0.,halka=.9,uzak=False,hiz=4.,bas=0.,an=None,t=None,profil=None,portre=False,temas=0.):
    """poz: ad (faz: dongu ya da ilerleme) ya da mesh numarasi. an,t: ayni oyuncunun kareler arasi yumusak gecisi icin anahtar ve saniye"""
    i=Inst()
    if isinstance(poz,str):
        kit=kit if kit in IN.KISI else ('bgk' if kit[0]=='b' else 'gk') if kit[1:] in('1','gk') else kit[0]+'8'; m=portreli(kit) if portre else kisi(kit); M_=IN.hazir(poz,faz,hiz,bas,an,t,don=roll,temas=temas); k=100+_sr[0]%120; _sr[0]+=1; nv=len(m['V'])
        mesh_key=(kit,'portre') if portre else kit
        if YUVA.get(k,(None,))[0]!=mesh_key:
            v,n=np.empty((nv,3),'f4'),np.empty((nv,3),'f4'); YUVA[k]=(mesh_key,v,n); L.set_mesh(k,nv,len(m['T']),v.ctypes.data,n.ctypes.data,m['A'].ctypes.data,m['A'].ctypes.data,m['T'].ctypes.data); L.set_uv(k,m['UV'].ctypes.data,.8)
            if portre: L.set_face(k,m['face'].ctypes.data,m['head'],m['hd'])
        V=karakter.ifade(m,t) if portre and not uzak and t is not None else m['V']
        _,v,n=YUVA[k]; L.derile(nv,V.ctypes.data,m['N'].ctypes.data,m['I'].ctypes.data,m['W'].ctypes.data,M_.ctypes.data,v.ctypes.data,n.ctypes.data); i.mesh=k; i.doku=m['d']; i.kes=m['kes']; i.num=-1; i.pal[:]=KIT[kit][0]; sc=sc*m['s']
        if profil is not None:
            # Scale the skinned geometry, not just the shirt. Transform normals too.
            v[:,0]*=profil.genislik; v[:,2]*=profil.derinlik
            n[:,0]/=profil.genislik; n[:,2]/=profil.derinlik
            n[:]/=np.maximum(1e-7,np.linalg.norm(n,axis=1,keepdims=True))
            sc*=profil.boy
    else: i.mesh=poz; halka=0.; p,n=KIT[kit]; i.num=n; i.pal[:]=p
    i.M[:]=rot(yaw,pitch,roll).ravel().tolist(); i.pos[:]=(x,y,zz); i.scale=sc; i.glow[:]=glow; i.halka=halka*max(0.,1-y); return i
class Kam:
    def __init__(s,eye,tgt,fov,W=1080,H=1920,roll=0):
        s.e=np.array(eye,float);s.t=np.array(tgt,float);s.fov=fov;s.W,s.H,s.roll=W,H,roll
        f=s.t-s.e;f/=np.linalg.norm(f);r=np.cross(f,[0,1,0]);r/=np.linalg.norm(r);u=np.cross(r,f)
        c,q=math.cos(roll),math.sin(roll); s.f,s.r,s.u=f,r*c+u*q,u*c-r*q; s.k=H*.5/math.tan(fov/2)
    def p(s,q):
        d=np.array(q,float)-s.e; z=d@s.f
        return (s.W/2+s.k*(d@s.r)/z, s.H/2-s.k*(d@s.u)/z, z)
BOS=np.zeros((4,4,4),'u1')
OLCEK=float(os.environ.get('OLCEK','1.33334'))   # 1.33 = 1440x2560
def ciz(kam,insts,ball=None,ballR=None,ground=None,gl=(-34,-2,34,46),focus=None,apert=.0,exposure=1.05,sat=1.12,net=(0,2,0),bordt=0,fade=1,lc=None,lext=26,ballr=None,cosku=0.):
    s=Sc(); s.eye[:]=kam.e.tolist(); s.tgt[:]=kam.t.tolist(); s.fov=kam.fov; s.roll=kam.roll
    s.focus=focus or float(np.linalg.norm(kam.t-kam.e)); s.apert=apert; s.exposure=exposure; s.sat=sat
    g=BOS if ground is None else np.ascontiguousarray(ground); s.gl[:]=gl; s.gw,s.gh=g.shape[1],g.shape[0]
    if ball is not None:   # yakinda gercek boy, uzak yayinda secilsin diye biraz buyuk
        ball=np.array(ball,float); ballr=ballr or float(np.interp(np.linalg.norm(kam.e-ball)*math.tan(kam.fov/2),[4.5,13],[.185,.265])); ball[1]-=.30-ballr; s.ball[:]=ball.tolist(); s.ballr=ballr; s.ballR[:]=(np.eye(3) if ballR is None else ballR).ravel().tolist()
    s.netk[:]=(net[0],net[1],0); s.nett=net[2]; s.ni=len(insts); l=lc or kam.t; s.lc[:]=(float(l[0]),0,float(l[2])); s.lext=lext; s.bordt=bordt; s.fade=fade; s.cosku=cosku
    arr=(Inst*max(1,len(insts)))(*insts); RW,RH=int(round(kam.W*OLCEK/8))*8,int(round(kam.H*OLCEK/8))*8; out=np.empty((RH,RW,3),'u1')
    L.render(C.byref(s),arr,g.ctypes.data_as(C.POINTER(C.c_uint8)),out.ctypes.data_as(C.POINTER(C.c_uint8)),RW,RH); return cv2.addWeighted(out,1.55,cv2.GaussianBlur(out,(0,0),1.0),-.55,0)
