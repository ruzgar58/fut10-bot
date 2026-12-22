"""Senaryo (JSON) oynatici: ses, oyuncu hareketi, top, kamera, tuslar ve yazilar ayni zaman cizgisinde."""
import sys,json,re,wave,itertools
if __name__=='__main__' and len(sys.argv)>2:
    import os; _v=json.load(open(sys.argv[2])); os.environ['PANO']=_v.get('pano','KARAR ANI')
from grafik import *
PI=math.pi
SAYI={'bir':1,'iki':2,'üç':3}
VURGU=set()
class Film:
    def __init__(s,yol,sesdizin=None):
        s.v=json.load(open(yol)); s.B=s.v['bolumler']; s.rek=bool(s.v.get('reklam')); s.sd=sesdizin or os.path.join(KOK,'ses',s.v['id']); n=len(s.B)
        s.ses=[s.oku(i) for i in range(n)]
        s.D=[len(x[0])/x[1] if x else len(s.B[i]['metin'].split())*.40+.3 for i,x in enumerate(s.ses)]
        s.S=[];t=.12 if s.rek else .25
        for i in range(n): s.S.append(t); t+=s.D[i]+float(s.B[i].get('sonra',.08 if s.rek else .32))
        s.TOP=t+(.55 if s.rek else .5); 
        if s.rek: s.TOP=max(9.8,s.S[-1]+s.D[-1]+.35)
        s.N=int(s.TOP*FPS); s.SS=s.S+[s.TOP]
        s.HZ=[s.hizala(i) for i in range(n)]; s.obekle(); s.hazirla()
    def oku(s,i):
        y=os.path.join(s.sd,f's{i}.wav')
        if not os.path.exists(y): return None
        w=wave.open(y); return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype('f4')/32768,w.getframerate()
    def hizala(s,i):
        g=s.B[i]['yazi']; ph=[p.strip() for p in re.split(r"(?<=[.:,?!])\s+",g) if p.strip()]; D=s.D[i]
        ku=lambda p: sum(5.5 if re.match(r"^(\d|[LR][12])",w) or w.strip(".,!")in('WL','FC') else max(2,len(re.sub(r'\W','',w))) for w in p.split())+1.2
        w=np.cumsum([ku(p) for p in ph]); w=w/w[-1]*D; m=len(ph)-1; secim=[]
        if s.ses[i] and m>0:
            a,r=s.ses[i]; n=int(r*.02); e=np.sqrt(np.convolve(a*a,np.ones(n)/n,'same'))[::n]; q=e<max(.012,e.max()*.05); L_=[];b=None
            for k,x in enumerate(list(q)+[False]):
                if x and b is None:b=k
                elif not x and b is not None:
                    if k-b>=5 and b>3 and k<len(q)-3: L_.append((b*.02,k*.02))
                    b=None
            c=np.full((m+1,len(L_)+1),1e9); c[0,:]=0; gg={}      # duraklamasiz gecilen virgullere de izin ver
            for x in range(1,m+1):
                for y in range(0,len(L_)+1):
                    op=[(c[x-1,y]+.75,2)]
                    if y: s0,s1=L_[y-1]; op+=[(c[x-1,y-1]+abs((s0+s1)/2-w[x-1])-min(.5,s1-s0)*1.6,1),(c[x,y-1],0)]
                    c[x,y],gg[x,y]=min(op)
            x,y=m,len(L_)
            while x>0:
                z_=gg[x,y]
                if z_==1: secim.append(L_[y-1]);x-=1;y-=1
                elif z_==2: secim.append(None);x-=1
                else: y-=1
            secim=secim[::-1]
        else: secim=[None]*m
        # bagli olmayan sinirlar: komsu bagli sinirlar arasinda orantili
        bs=[0.]+[None]*m+[D]; bt=[None]*(m+1)+[D]
        for k,z_ in enumerate(secim):
            if z_: bt[k+1]=z_[0]; bs[k+1]=z_[1]
        o=[]; k=0
        while k<=m:
            j=k+1
            while j<=m and bs[j] is None: j+=1
            t0=bs[k]; t1=bt[j] if j<=m else D; G=[ku(p) for p in ph[k:j]]; q=np.cumsum([0]+G)/sum(G)*(t1-t0)+t0
            for a,p in enumerate(ph[k:j]):
                ws=p.split(); u=np.cumsum([0]+[ku(x) for x in ws]); u=u/u[-1]*(q[a+1]-q[a])+q[a]; o.append([(x,s.S[i]+u[z_],s.S[i]+u[z_+1]) for z_,x in enumerate(ws)])
            k=j
        return o
    def obekle(s):
        F0=mont(66,900); en=lambda c: sum(F0.getlength(tr_up(z[0])) for z in c)+20*(len(c)-1); s.OB=[]
        for i in range(len(s.B)):
            # cok kisa ifadeleri (Bir:, Uc:) sonrakiyle birlestir
            P=[]; 
            for p in s.HZ[i]:
                if P and (en(P[-1])<230 or en(p)<230) and en(P[-1]+p)<=860 and p[0][1]-P[-1][-1][2]<.45: P[-1]=P[-1]+p
                else: P.append(list(p))
            for p in P:
                n=1
                while True:
                    best=None
                    for ks in itertools.combinations(range(1,len(p)),n-1):
                        pr=[p[x:y] for x,y in zip((0,)+ks,ks+(len(p),))]; m=max(en(c) for c in pr)
                        if best is None or m<best[0]: best=(m,pr)
                    if best[0]<=870 or n>=min(len(p),4): break
                    n+=1
                s.OB+=best[1]
    # zaman: 1.2 (sn) | "%40" | "@kelime" | "@kelime+0.3"
    def z(s,i,v):
        a=s.S[i]
        if isinstance(v,(int,float)): return a+v
        if v.startswith('%'): return a+(s.SS[i+1]-a)*float(v[1:])/100
        if v=='son': return s.SS[i+1]-.003
        m=re.match(r"^@(.+?)([+-]\d*\.?\d+)?$",v); kel=m.group(1); d=float(m.group(2) or 0)
        for p in s.HZ[i]:
            for w,x,y in p:
                if w.lower().startswith(kel.lower()): return x+d
        raise ValueError(f'bolum {i}: "{kel}" kelimesi metinde yok')
    def hazirla(s):
        s.kes=[0.]; s.iz={}; s.poz={}; s.bak={}; s.top=[]; s.kam=[]; s.ciz=[]; s.tus=[]; s.dam=[]; s.kart=[]; s.cipd=[]; s.gol=[]; s.kon=[]
        for i,b in enumerate(s.B):
            a=s.SS[i] if i else 0.; T=lambda v: a if v==0 else s.z(i,v)
            if b.get('kes') or i==0: 
                if i: s.kes.append(a)
                s.iz.setdefault('sahne',[]).append((a,set(b.get('oyuncular',{}))))
            for k,q in b.get('oyuncular',{}).items():
                for t,x,z_ in q: s.iz.setdefault(k,[]).append((T(t),float(x),float(z_)))
            for k,q in b.get('poz',{}).items():
                for t,p in q: s.poz.setdefault(k,[]).append((T(t),p))
            for k,q in b.get('bak',{}).items():
                for t,p in q: s.bak.setdefault(k,[]).append((T(t),p))
            for q in b.get('top',[]): s.top.append({**q,'t':T(q.get('t',0))})
            for q in b.get('kamera',[]): s.kam.append({**q,'t':T(q.get('t',0)),'gec':q.get('gec',0)})
            for ad,hed,vars_ in (('cizim',s.ciz,'son'),('tus',s.tus,'son'),('damga',s.dam,None),('soru',s.kart,'son')):
                for q in b.get(ad,[]):
                    t=T(q.get('t',0)); e=q.get('bit',vars_); hed.append({**q,'t':t,'bit':T(e) if e is not None else t+1.7})
            for t,k,du in b.get('cip',[]): s.cipd.append((T(t),k,du))
        for k in s.iz: 
            if k!='sahne': s.iz[k].sort(key=lambda q:q[0])
        s.top.sort(key=lambda q:q['t']); s.kam.sort(key=lambda q:q['t'])
        s.kes=sorted(set(s.kes)); s.fitc={}
    def donem(s,t): return max(k for k in s.kes if k<=t+1e-6)
    def ham(s,k,t):
        d0=s.donem(t); d1=min([x for x in s.kes if x>d0+1e-6]+[1e9]); q=[p for p in s.iz[k] if d0-1e-6<=p[0]<d1-1e-6]
        if not q: return None
        if t<=q[0][0]: return np.array(q[0][1:])
        for a,b in zip(q,q[1:]):
            if t<=b[0]: return mix(a[1:],b[1:],(t-a[0])/max(1e-6,b[0]-a[0]))
        return np.array(q[-1][1:])
    def yer(s,k,t):
        if k=='top': b=s.topyer(t); return np.array([b[0],b[2]])
        if k=='kale': return np.array([0.,0.])
        d0=s.donem(t); d1=min([x for x in s.kes if x>d0+1e-6]+[1e9]); a=[s.ham(k,cl(t+d,d0,d1-1e-3)) for d in (-.24,-.16,-.08,0,.08,.16,.24)]
        return None if a[0] is None else sum(w*x for w,x in zip((1,2,3,4,3,2,1),a))/16
    def nokta(s,k,t): return s.yer(k,t) if isinstance(k,str) else np.array(k,float)
    def hiz(s,k,t):
        d0=s.donem(t); d1=min([x for x in s.kes if x>d0+1e-6]+[s.TOP+1]); a,b=max(t-.05,d0),min(t+.05,d1-2e-3); return (s.yer(k,b)-s.yer(k,a))/max(.02,b-a)
    def sahip(s,t):
        d0=s.donem(t); e=[q for q in s.top if d0-1e-6<=q['t']<=t+1e-6]; return e[-1] if e else next((q for q in s.top if q['t']>=d0),None)
    def ayak(s,k,t):
        v=s.hiz(k,t); n=np.linalg.norm(v); h=v/n if n>.6 else np.array([math.sin(s.yon(k,t,False)),math.cos(s.yon(k,t,False))]); p=s.yer(k,t)+h*(1.15+.18*math.sin(t*8)*min(1,n/3)); return np.array([p[0]+.12*math.sin(t*7)*min(1,n/3),.42,p[1]])
    def topyer(s,t):
        e=s.sahip(t)
        if e is None: return np.array([0,.42,52.])
        if 'kim' in e:
            p=s.ayak(e['kim'],t); u=cl((t-e['t'])/.18)
            if u<1 and s.top.index(e)>0 and s.top[s.top.index(e)-1]['t']>=s.donem(t)-1e-6: return mix(s._son(e['t']-.001),p,ss(0,1,u))
            return p
        if 'yer' in e: return np.array([e['yer'][0],.42,e['yer'][1]])
        a=s._son(e['t']-.001); sure=float(e.get('sure',.6)); u=(t-e['t'])/sure; k=s.nokta(e['hedef'],e['t']+sure) ; yb=float(e.get('son_yuk',.42)); b=np.array([k[0],yb,k[1]]); yk=float(e.get('yuk',0))
        if u<=1:
            w=1-(1-u)**(1.25 if not yk else 1); p=mix(a,b,w); p[1]+=4*yk*u*(1-u); return p
        h=t-e['t']-sure; 
        if b[2]<-.5: return np.array([b[0],max(.42,yb-4.9*h*h),b[2]+min(.35,h*.5)])
        d=(b-a)/np.linalg.norm(b-a); r=float(e.get('kay',0))*(1-math.exp(-h*1.8)); return np.array([b[0]+d[0]*r,max(.42,yb-4.9*h*h),b[2]+d[2]*r])
    def _son(s,t):
        e=s.sahip(t); return s.ayak(e['kim'],t) if 'kim' in e else s.topyer(t)
    def yon(s,k,t,top=True):
        b=[q for q in s.bak.get(k,[]) if s.donem(t)-1e-6<=q[0]<=t]; p=s.yer(k,t)
        def hed():
            if b and b[-1][1]!='kos':
                h=s.nokta(b[-1][1],t) if b[-1][1]!='top' or top else None
                if h is not None: d=h-p; return math.atan2(d[0],d[1])
            v=s.hiz(k,t)
            if np.linalg.norm(v)>1.4 and not (b and b[-1][1]=='top'): return math.atan2(v[0],v[1])
            if top and s.top:
                e=s.sahip(t)
                if e and e.get('kim')!=k: q=s.topyer(t); return math.atan2(q[0]-p[0],q[2]-p[1])
            return PI if k[0]=='k' and k!='gk' and not s.v.get('rakip_savunur') else 0.
        return hed()
    def oyuncular(s,t):
        o=[]; e=s.sahip(t); d0=s.donem(t); vis=[q for q in s.iz['sahne'] if q[0]<=t+1e-6][-1][1]
        for k in s.iz:
            if k=='sahne' or k not in vis: continue
            p=s.yer(k,t)
            if p is None: continue
            y=[s.yon(k,cl(t+d,d0,min([x-2e-3 for x in s.kes if x>d0+1e-6]+[s.TOP]))) for d in (-.12,-.06,0,.06,.12)]; yw=math.atan2(sum(map(math.sin,y)),sum(map(math.cos,y))); v=np.linalg.norm(s.hiz(k,t)); q=[z_ for z_ in s.poz.get(k,[]) if d0-1e-6<=z_[0]<=t and z_[1]]
            pz=q[-1][1] if q else 'oto'; ex={}; f=hash(k)%7
            if pz=='oto': pz='kaleci' if 'gk' in k else 'sur' if e and e.get('kim')==k else 'kos' if v>2.6 else 'dur'
            if v>.4: ex=dict(pitch=.035*math.sin(t*9+f)+(.03 if pz!='dur' else 0),roll=.02*math.sin(t*4.5+f+1),y=.04*abs(math.sin(t*4.5+f)))
            else: ex=dict(pitch=.012*math.sin(t*2.2+f),roll=.010*math.sin(t*1.7+f))
            if q:
                h=t-q[-1][0]
                if pz=='hamle': ex['pitch']=.20*ss(0,.12,h)*(1-.5*ss(.3,.7,h))
                if pz=='sut': ex['pitch']=-.10*(1-ss(0,.12,h))+.08*ss(.05,.2,h)
                if pz in('ucus','ucussol'):
                    z_=ss(0,.6,h); g=1 if pz=='ucus' else -1; ex=dict(roll=.95*z_*g,y=1.1*math.sin(PI*cl(z_*.62)),pitch=.05); pz='ucus'
                if pz=='dus': ex=dict(pitch=-1.15*ss(0,.35,h),y=.25*ss(0,.35,h)); pz='dur'
            o.append(fig(k,pz,p[0],p[1],yw,glow=(0,.05,.02) if s.secili(k,t) else (0,0,0),**ex))
        return o
    def secili(s,k,t): return any(c.get('tur')=='halka' and c.get('kim')==k and c['t']<=t<=c['bit'] for c in s.ciz)
    # --- kamera ---
    def kamera(s,t):
        d0=s.donem(t); q=[c for c in s.kam if d0-1e-6<=c['t']<=t+1e-6]; c=q[-1] if q else {'t':d0,'tip':'genis','gec':0,'kim':['top']}
        n=next((x['t'] for x in s.kam if x['t']>c['t']+1e-6),s.TOP); n=min([n]+[x for x in s.kes if x>t+1e-6]); r=s.tek(c,t,n)
        if c['gec'] and len(q)>1 and t<c['t']+c['gec']:
            p=s.tek(q[-2],t,c['t']); k=ss(0,1,(t-c['t'])/c['gec']); r=[mix(a,b,k) if isinstance(a,np.ndarray) else a*(1-k)+b*k for a,b in zip(p,r)]
        return r,c
    def tek(s,c,t,n):
        tip=c['tip']; u=cl((t-c['t'])/max(.5,n-c['t'])); lt=t-c['t']; fov=float(c.get('fov',.92)); ro=0.
        if tip=='omuz':
            p=s.yer(c['kim'],t); h=s.nokta(c.get('hedef','top'),t); d=h-p; d=d/(np.linalg.norm(d)+1e-6); sd=np.array([-d[1],d[0]])*float(c.get('yan',1)); m=float(c.get('uzak',7.6))-.6*u; e=p-d*m+sd*3.0; g=p+d*float(c.get('ileri',7))+sd*(-.2)
            return [np.array([e[0],float(c.get('yuk',3.0)),e[1]]),np.array([g[0],1.7,g[1]]),fov,float(np.hypot(m,3)),.045,.0]
        if tip=='yan':
            P=np.mean([s.nokta(k,t) for k in c['kim']],0); g=float(c.get('taraf',1)); m=float(c.get('uzak',13))-1.0*u; a=float(c.get('aci',.35)); e=P+np.array([g*m*math.cos(a),m*math.sin(a)]); return [np.array([e[0],float(c.get('yuk',4.2)),e[1]]),np.array([P[0],float(c.get('by',1.5)),P[1]]),fov,m,.04,0.]
        if tip=='kale': return [mix((3.2,3.3,12.5),(1.4,2.7,10),eo(lt/2)),mix((-2.6,2.3,-1),(-2.9,2.2,-1),eo(lt/2)),.8,13.5,.04,.04]
        if tip=='serbest': return [np.array(c['goz'],float),np.array(c['bak'],float),fov,float(c.get('odak',np.linalg.norm(np.array(c['goz'],float)-np.array(c['bak'],float)))),float(c.get('bulanik',.04)),0.]
        # genis: verilen herkesi kadraja sigdir
        key=(c['t'],n)
        if key not in s.fitc:
            pts=[]
            for tt in np.linspace(c['t'],n-.05,5):
                for k in c.get('kim',['top']):
                    p=s.nokta(k,tt)
                    if p is not None: pts+=[(p[0],0,p[1]),(p[0],4.2,p[1])]
            if c.get('kale'): pts+=[(-6,4.4,0),(6,4.4,0)]
            P=np.array(pts); y=float(c.get('yon',1)); eg=math.radians(float(c.get('egim',47))); d=np.array([0,-math.sin(eg),-y*math.cos(eg)]); f=1.0; ust,alt=c.get('kadraj',[330,1190]); C_=P.mean(0); L_=60.
            for _ in range(40):
                K_=Kam(C_-d*L_,C_,f); q=np.array([K_.p(p) for p in P]); 
                if (q[:,2]<2).any(): L_*=1.3; continue
                x0,x1,y0,y1=q[:,0].min(),q[:,0].max(),q[:,1].min(),q[:,1].max(); sc=max((x1-x0)/880,(y1-y0)/(alt-ust)); pp=2*L_*math.tan(f/2)/H
                C_=C_+K_.r*((x0+x1)/2-540)*pp-K_.u*((y0+y1)/2-(ust+alt)/2)*pp; L_=max(17,L_*(1+(sc-1)*.6))
            s.fitc[key]=(C_,d,L_,f)
        C_,d,L_,f=s.fitc[key]; L_=L_*(1.05-.05*u); return [C_-d*L_+np.array([.8*(u-.5),0,0]),C_,f,L_,.022,0.]
    # --- kare ---
    def kare(s,t):
        if s.rek: return s.reklam(t)
        (e,g,fov,fo,ap_,ro),c=s.kamera(t); e=e.copy(); e[1]=max(.9,e[1]); z=Zem()
        for q in s.ciz:
            if not q['t']<=t<=q['bit']+.25: continue
            k=eo((t-q['t'])/.5); al=1-ss(q['bit'],q['bit']+.25,t); r=RENK[q.get('renk','yesil')]; tur=q['tur']
            if tur=='ok':
                a,b=s.nokta(q['a'],t),s.nokta(q['b'],t); d=b-a; L_=np.linalg.norm(d)+1e-6; d/=L_; a=a+d*float(q.get('ofs',1.3)); eg=float(q.get('egri',0)); nn=np.array([-d[1],d[0]]); P=[a+(b-a)*w+nn*eg*4*w*(1-w) for w in np.linspace(0,1,24)]; z.yol(P,r,k,kes=q.get('kesik',False),al=al,w=float(q.get('kalin',.42)))
            elif tur=='cizgi': a,b=s.nokta(q['a'],t),s.nokta(q['b'],t); z.yol([a,b],r,k,ok=False,kes=True,al=al*.9,w=.34)
            elif tur=='bolge':
                y=s.nokta(q['yer'],t); rr=q.get('r',[5,4.2]); z.bolge(y[0],y[1],rr[0]*k,rr[1]*k,r,al*k*.95,t)
            elif tur=='halka': y=s.nokta(q['kim'],t); w=(t-q['t']); z.daire(y[0],y[1],1.45+1.6*(1-eo(w/.35)),r,al*(.75+.25*math.sin(t*6)),kal=.3)
        bl=s.topyer(t); net=(0,2,0); v=[q for q in s.top if 'hedef' in q and not isinstance(q['hedef'],str) and q['hedef'][1]<-.5 and q['t']+q.get('sure',.6)<=t and q['t']>=s.donem(t)-1e-6]
        if v: h=t-v[-1]['t']-v[-1].get('sure',.6); net=(v[-1]['hedef'][0],v[-1].get('son_yuk',.9),.55*math.exp(-h*2.2)*max(0,math.cos(h*7))+.1*math.exp(-h))
        yol=s.yolboy(t); cam=Kam(e,g,fov,roll=ro); m=c['tip']=='genis'; mk=g if m else (e+g)/2
        # isik merkezi: bakilan nokta zemin izdusumu
        im=ciz(cam,s.oyuncular(t),bl,topR(yol,s.topyon(t)),z.out(),GL,focus=fo,apert=ap_,net=net,lc=(float(g[0]),0,float(g[2])),lext=34 if m else 22,exposure=.90)
        if 'alt' not in CACHE: a=np.ones((H,1,1),'f4'); y=np.arange(H); a[:,0,0]=1-.50*np.clip((y-1250)/330,0,1)*(1-.35*np.clip((y-1700)/200,0,1))-.40*np.clip((190-y)/190,0,1); CACHE['alt']=a
        im=(im*CACHE['alt']).astype('u1')
        # zemin yazilari 3B noktaya bagli etiket
        for q in s.ciz:
            if q.get('yazi') and q['t']<=t<=q['bit']+.2:
                y=s.nokta(q.get('yer') or q.get('kim') or q['b'],t); x,yy,_=cam.p((y[0],float(q.get('yy',.3)),y[1])); sp=spr(('zy',q['yazi'],q.get('renk')),lambda: s.etiket(q['yazi'],RENK[q.get('renk','yesil')])); w=sp.shape[1]/2; bas(im,sp,cl(x,w+20,W-w-20),yy,1-ss(q['bit'],q['bit']+.2,t),bk((t-q['t']-.15)/.25))
        us=s.v.get('ust',['FUT10','FC 27']); k=eo((t-.1)/.35); bas(im,spr('us',lambda:baslik(*us)),W/2,150-120*(1-k),k)
        n=s.B and max(i for i in range(len(s.B)) if t>=s.SS[i]-1e-6 or i==0)
        cd=[q for q in s.cipd if q[0]<=t]
        if cd and s.v.get('cipler'):
            t0=s.cipd[0][0]; dz={}
            for a,i,du in cd: dz[i]=(du,a)
            for i,(h,ad) in enumerate(s.v['cipler']):
                du,a=dz.get(i,('bos',t0)); bas(im,spr(('c',i,du),lambda:cip(h,ad,du)),W/2+(i-(len(s.v['cipler'])-1)/2)*318,272,1,bk((t-t0-.06*i)/.25)*(1+.10*math.exp(-(t-a)*8)))
        for q in s.kart:
            if q['t']<=t<=q['bit']+.25: k=bk((t-q['t'])/.28); bas(im,spr(('q',q['yazi']),lambda:soru(q.get('ust','FORUM SORUSU'),q['yazi'])),W/2,float(q.get('y',470)),1-ss(q['bit'],q['bit']+.25,t),.7+.3*k)
        for q in s.dam:
            if q['t']<=t<=q['bit']: k=eo((t-q['t'])/.16); bas(im,spr(('d',q['yazi']),lambda:damga(q['yazi'],RENK[q.get('renk','kirmizi')])),W/2,float(q.get('y',455)),k*(1-ss(q['bit']-.2,q['bit'],t)),(1.8-.8*k)*min(1,930/CACHE[('d',q['yazi'])].shape[1]))
        for q in s.tus:
            if q['t']-.05<=t<=q['bit']+.2:
                h=t-q['t']; o=1-ss(q['bit'],q['bit']+.2,t); f=q.get('sol',[0,0]); g_=q.get('sag',[0,0]); sw=1. if q.get('basili') else ss(0,.18,h)*(1-ss(.45,.6,h%1.3)) 
                qv=lambda v,w: (round(v[0]*w*4)/4,round(v[1]*w*4)/4)
                sp=[[q2 for q2 in q['tuslar']],qv(f,1 if q.get('basili') else sw),qv(g_,sw)]; tk=1 if (q.get('basili') or h%1.0<.6) else .4
                P=spr(('k',tuple(sp[0]),sp[1],sp[2],tk,q['ad'],q['alt']),lambda:kolpanel(sp[0],q['ad'],q['alt'],sp[1],sp[2],tk)); bas(im,P,W/2,1300,o,.75+.25*bk((h+.05)/.25))
        for q in s.B[n].get('secim',[]):
            a=s.z(n,q['t'])
            if t>a:
                bas(im,spr(('sb',q['yazi']),lambda:yazi(q['yazi'],anton(88),BE,pad=40)),W/2,1130,eo((t-a)/.2),min(1,960/CACHE[('sb',q['yazi'])].shape[1]))
                for i,(h,ad) in enumerate(q['sik']): bas(im,spr(('sk',h,ad),lambda:secenek(h,ad,0)),W/2+(i-(len(q['sik'])-1)/2)*334,1290,1,bk((t-a-.08*i)/.28))
        h=[t-x for x in s.gol if t>=x]
        bas(im,spr('mk',marka),W/2,1780,.95); s.altyazi(im,t)
        f=t-s.donem(t)
        if s.donem(t)>0 and f<.12: im=np.clip(im.astype('f4')*(1+1.1*(1-f/.12)),0,255).astype('u1')
        return im
    def etiket(s,m,col):
        f=anton(54); w=int(f.getlength(m))+56; im=levha(w,84,KO,16,cer=col,cw=4,al=235); ImageDraw.Draw(im).text((w/2+4,45),m,font=f,fill=col,anchor='mm'); return im
    def topyon(s,t):
        a,b=s.topyer(max(0,t-.06)),s.topyer(t); d=b-a
        if np.hypot(d[0],d[2])<.01: return getattr(s,'_ty',PI)
        s._ty=math.atan2(d[0],d[2]); return s._ty
    def yolboy(s,t):
        if not hasattr(s,'_yb'):
            q=np.arange(0,s.TOP+.2,.05); P=np.array([s.topyer(x) for x in q]); d=np.linalg.norm(np.diff(P,axis=0),axis=1); d[d>2.5]=0; s._yb=(q[1:],np.cumsum(d))
        return float(np.interp(t,*s._yb))
    def altyazi(s,im,t,y=1530):
        vur=set(s.v.get('vurgu',[]))
        for j,c in enumerate(s.OB):
            a,b=c[0][1],c[-1][2]
            if a-.06<=t<b+.10:
                if j+1<len(s.OB) and t>=s.OB[j+1][0][1]-.06: continue
                f=64; ws=[w for w,_,_ in c]; F=mont(f,900); g=20; tw=lambda F: sum(F.getlength(tr_up(w)) for w in ws)+g*(len(ws)-1)
                while tw(F)>920: f-=2; F=mont(f,900)
                x=W/2-tw(F)/2; k=bk((t-a+.06)/.16)
                for w,s0,e in c:
                    u=w if 'futjeton' in w else tr_up(w); L_=F.getlength(u); on=t>=s0-.04; col=Y if (w.strip('.,:?!') in vur and on) else BE; sp=spr(('a',u,f,col),lambda:yazi(u,F,col,pad=34)); bb=F.getbbox(u); ba=F.getbbox('H'); dy=((bb[1]+bb[3])-(ba[1]+ba[3]))/2
                    bas(im,sp,x+L_/2,y+dy*k+(1-k)*22,(1. if on else .55)*cl(k)); x+=L_+g
                return
    # --- 10 sn futjeton.net reklami ---
    def reklam(s,t):
        i=max(k for k in range(3) if t>=s.SS[k]-.1 or k==0); a=max(0,s.SS[i]-.1); lt=t-a; T=s.SS[i+1]-.1-a; u=cl(lt/T)
        if 'para' not in CACHE: para(); CACHE['para']=1; kaide()
        def pr(x,y,z_,ang,sc,pit=0.): c=fig('b10',20,x,z_,ang,y=y,pitch=pit,sc=sc); c.pal[:]=[q for _ in range(9) for q in lin('ffae28')]; c.mat=.55; c.num=-1; return c
        if i==0:
            F=[]; rg=np.random.default_rng(4)
            for k in range(26):   # coin yagmuru
                x,z_,t0,w=rg.uniform(-7,7),rg.uniform(20,33),rg.uniform(-.2,1.3),rg.uniform(3,8); h=lt-t0; y=9-1.2*h-4.6*h*h if h>0 else 99
                if y>98: continue
                yy=max(.12,y) ; F.append(pr(x,yy,z_,w*h+k if yy>.13 else k,.62,1.45 if yy<=.13 else .6*math.sin(w*h)))
            h=eo(lt/.5); F.append(pr(0,2.5+6*(1-h)+.05*math.sin(lt*3),30,5*(1-eo(lt/1.1))+.35*math.sin(lt*1.4)-.1,1.5)); cam=Kam((.0,2.5,39.6-1.2*u),(0,1.7,30),.72); im=ciz(cam,F,None,None,None,GL,focus=9.2,apert=.07,lc=(0,0,30),lext=11,exposure=1.12)
            bas(im,spr('r1',lambda:yazi('FC 27 COIN',anton(190),SA,pad=60)),W/2,1235,eo((lt-.15)/.25),.8+.2*bk((lt-.15)/.3))
        elif i==1:
            tw=s.z(1,'@div')-a; w=ss(tw-.25,tw+.25,lt); k=eo((lt-tw+.1)/.5)
            F=[fig('b10','sevinc' if lt>.45 else 'sut',-7,30,.12,y=.06*abs(math.sin(lt*7)))]
            for j,(x,h) in enumerate(((3.6,.8),(6.2,1.9),(8.8,3.1))):
                q=bk((lt-tw+.35-.10*j)/.35); c=fig('b10',21+j,x,30,0,y=-h*2*(1-max(0,q)),sc=1.0); c.pal[:]=[v for _ in range(9) for v in lin(('26323c','3a4a56','ffae28')[j])]; c.num=-1; F.append(c)
            st=cl((lt-tw)/.9)*2; j=int(min(1.999,st)); f=st-j; hs=(.8,1.9,3.1); X=3.6+2.6*(j+ss(0,1,f)); Yk=hs[j]+(hs[min(2,j+1)]-hs[j])*ss(0,1,f)+.8*math.sin(PI*f)*(st<2); F.append(fig('b7','kos' if st<1.98 else 'sevinc',X,30,1.2 if st<1.98 else .1,y=Yk))
            cam=Kam(mix((-7.6,2.9,39.5),(6.0,4.6,47.5),w),mix((-6.9,2.2,30),(6.0,3.2,30),w),.82); im=ciz(cam,F,(-5.4+9*eo((lt-.1)/.5),.42+1.5*math.sin(PI*eo((lt-.1)/.5)),31.5+6*eo((lt-.1)/.5)) if lt<.6 else None,None,None,GL,focus=float(np.linalg.norm(cam.e-np.array([cam.t[0],1.5,30]))),apert=.05,lc=(mix([-7],[6],w)[0],0,30),lext=14,exposure=1.0)
            if lt<tw: bas(im,spr('r2',lambda:yazi('WL BOOST',anton(190),BE,pad=60)),W/2,1235,eo(lt/.2)*(1-ss(tw-.15,tw,lt)),.8+.2*bk(lt/.28))
            else: bas(im,spr('r3',lambda:yazi('DİV KASMA',anton(190),BE,pad=60)),W/2,1235,eo((lt-tw)/.2),.8+.2*bk((lt-tw)/.28))
        else:
            ang=5*(1-eo(lt/.9))+.38*math.sin(lt*1.2)-.1; cam=Kam((.0,2.5,39.9-.9*u),(0,1.45,30),.66); im=ciz(cam,[pr(0,2.6+.05*math.sin(lt*2),30,ang,1.55)],None,None,None,GL,focus=9.6,apert=.09,lc=(0,0,31),lext=9,exposure=1.15)
            im=(im*(1-.35*np.clip((np.arange(H)-1000)/300,0,1))[:,None,None]).astype('u1'); k=eo((lt-.05)/.3); bas(im,spr('fj',lambda:yazi('futjeton.net',anton(184),SA,pad=60)),W/2,1200+40*(1-k),k,1+.03*math.sin(lt*4))
            def hp(m,w,f): l=levha(w,96,f,48,cer=SA if f==KO else f,al=250); ImageDraw.Draw(l).text((w/2+4,53),m,font=mont(40,800),fill=BE,anchor='mm'); return l
            q=bk((lt-.25)/.25) if lt>.25 else 0; bas(im,spr('h1',lambda:hp('7 YILLIK TECRÜBE',470,KO)),W/2,1372,1,q); tq=s.z(2,'@sipariş')-a; q=bk((lt-tq)/.25) if lt>tq else 0; bas(im,spr('h2',lambda:hp("WHATSAPP'TAN SİPARİŞ VER",720,(24,140,76))),W/2,1490,1,q)
        if i<2: im2=im; s.altyazi(im2,t,1420)
        f=min([abs(t-(s.SS[k]-.1)) if t>=s.SS[k]-.1 else 9 for k in (1,2)])
        if f<.12: im=np.clip(im.astype('f4')*(1+1.1*(1-f/.12)),0,255).astype('u1')
        return im
def topR(yol,yaw=PI): return rot(yaw)@rot(0,yol/.42)
def kaide():
    import mesh as M
    for j,h in enumerate((.8,1.9,3.1)):
        V,N_,T=M.rev([(0,0),(1.22,0),(1.22,h-.08),(1.14,h),(0,h)],96); put(21+j,V,N_,T,np.full(len(V),5.),np.full(len(V),.9))
def ciz_araligi(f,a,b,y):
    import subprocess
    ol=float(os.environ.get('CRF','17')); p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-preset','veryfast','-crf',str(ol),'-pix_fmt','yuv420p','-threads','1',y+'.tmp.mp4'],stdin=subprocess.PIPE)
    for k in range(a,b): p.stdin.write(f.kare(k/FPS).tobytes())
    p.stdin.close(); assert p.wait()==0; os.replace(y+'.tmp.mp4',y)
if __name__=='__main__':
    m=sys.argv[1]; f=Film(sys.argv[2])
    if m=='bilgi':
        print('S',[round(x,2) for x in f.S],'TOP',round(f.TOP,2),'N',f.N)
        for c in f.OB: print(f'{c[0][1]:.2f}-{c[-1][2]:.2f}',' '.join(w for w,_,_ in c))
    elif m=='bak':
        ts=[float(x)*f.TOP/100 if x[0]!='s' else float(x[1:]) for x in sys.argv[4:]]; o=[f.kare(x)[::2,::2] for x in ts]; n=6; o+=[o[0]*0]*((-len(o))%n); cv2.imwrite(sys.argv[3],np.concatenate([np.concatenate(o[k:k+n],1) for k in range(0,len(o),n)])[...,::-1])
    elif m=='ciz': ciz_araligi(f,int(sys.argv[3]),int(sys.argv[4]),sys.argv[5])
