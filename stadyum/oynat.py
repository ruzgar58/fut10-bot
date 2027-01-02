"""Senaryo (JSON) oynatici: ses, oyuncu hareketi, top, kamera, tuslar ve yazilar ayni zaman cizgisinde."""
import sys,json,re,wave,itertools
if __name__=='__main__' and len(sys.argv)>2:
    import os; _v=json.load(open(sys.argv[2])); os.environ['PANO']=_v.get('pano','KARAR ANI'); os.environ['DIL']=_v.get('dil','tr')
from grafik import *
import insan,reji,mekanik,karakter,mucadele
PI=math.pi
SAYI={'bir':1,'iki':2,'üç':3}
VURGU=set()
TK=1.75   # dizilis ekraninda oyuncular buyuk cizilir
class Film:
    def __init__(s,yol,sesdizin=None):
        with open(yol,encoding='utf-8') as dosya: s.v=json.load(dosya)
        s.portre=karakter.sec(s.v)
        s.B=s.v['bolumler']; s.rek=bool(s.v.get('reklam')); s.sd=sesdizin or os.path.join(KOK,'ses',s.v['id']); n=len(s.B)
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
        g=s.B[i]['yazi']; ph=[p.strip() for p in re.split(r"(?<=[.:,?!،؟])\s+",g) if p.strip()]; D=s.D[i]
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
        m=re.match(r'^b(\d):(.+)$',v)      # baska bolumun zamani: "b1:son-1.6"
        if m: return s.z(int(m.group(1)),m.group(2))
        m=re.match(r'^%([\d.]+)([+-]\d*\.?\d+)?$',v)
        if m: return min(s.SS[i+1]-.003,max(a,a+(s.SS[i+1]-a)*float(m.group(1))/100+float(m.group(2) or 0)))
        if re.fullmatch(r'\+\d+(?:\.\d+)?',v): return a+float(v)
        if v=='son': return s.SS[i+1]-.003
        if re.match(r'^son-[\d.]+$',v): return max(a,s.SS[i+1]-float(v[4:]))
        m=re.match(r"^@(.+?)([+-]\d*\.?\d+)?$",v); kel=m.group(1); d=float(m.group(2) or 0)
        for p in s.HZ[i]:
            for w,x,y in p:
                if w.lower().startswith(kel.lower()): return x+d
        raise ValueError(f'bolum {i}: "{kel}" kelimesi metinde yok')
    def hazirla(s):
        s.kes=[0.]; s.iz={}; s.poz={}; s.bak={}; s.top=[]; s.kam=[]; s.ciz=[]; s.tus=[]; s.dam=[]; s.kart=[]; s.fkart=[]; s.kmb=[]; s.cipd=[]; s.gol=[]; s.tek_=[]; s.tah=[]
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
            for ad,hed,vars_ in (('cizim',s.ciz,'son'),('tus',s.tus,'son'),('damga',s.dam,None),('soru',s.kart,'son'),('kart',s.fkart,'son'),('kombo',s.kmb,'son')):
                for q in b.get(ad,[]):
                    t=T(q.get('t',0)); e=q.get('bit',vars_); hed.append({**q,'t':t,'bit':T(e) if e is not None else t+1.7})
            for q in b.get('tekrar',[]): s.tek_.append({**q,'t':T(q['t']),'bit':T(q['bit']),'k':[T(q['kaynak'][0]),T(q['kaynak'][1])]})
            for q in b.get('tahta',[]): s.tah.append({**q,'t':T(q.get('t',0)),'bit':T(q.get('bit','son')),'ayar':[(x[0],x[1],T(x[2])) for x in q.get('ayar',[])],'rol':[{**r,'t':T(r['t']),'bit':T(r.get('bit','son'))} for r in q.get('rol',[])]})
            for t,k,du in b.get('cip',[]): s.cipd.append((T(t),k,du))
        # Bitişik bölümlerdeki aynı tuşu iki kez üst üste çizme.
        kombo = []
        for q in sorted(s.kmb, key=lambda q: q['t']):
            if (kombo and kombo[-1]['tuslar'] == q['tuslar']
                    and abs(q['t']-kombo[-1]['bit']) < .005):
                kombo[-1]['bit'] = q['bit']
            else:
                kombo.append(q)
        s.kmb = kombo
        insan.YAKIN=set(s.iz) if len(s.iz)>1 else None
        for k in s.iz: 
            if k!='sahne': s.iz[k].sort(key=lambda q:q[0])
        s.top.sort(key=lambda q:q['t']); s.kam.sort(key=lambda q:q['t'])
        s.kes=sorted(set(s.kes)); s.fitc={}; s.sars=[q['t'] for q in s.dam]+[t+.16 for k in s.poz for t,p in s.poz[k] if p=='hamle']+[q['t']+q.get('sure',.6) for q in s.top if not isinstance(q.get('hedef','x'),str) and q['hedef'][1]<-.5]
        if s.v.get('karakter_v4'):
            mekanik.takip_ekle(s.iz,s.top,s.kes,s.TOP)
        s.mudahale=[]
        if s.v.get('mekanik_v5'):
            s.mudahale=mucadele.hazirla(s)
        s.tr_golleri=[]
        s.tr_plan=None
        s.cikti_N=s.N
        if s.v.get('tribun_v6'):
            import gol_anlari
            s.tr_golleri=gol_anlari.bul(s)
            s.tr_plan=gol_anlari.son_plan(s,os.getenv('FUT10_TRIBUN_ATLASI'))
            if s.tr_plan is not None:
                s.cikti_N+=gol_anlari.PLAN_KARE[s.tr_plan]
        if s.v.get('bitiris_kamera'):
            reji.bitiris_ekle(s)
    _rp=False; _tip=''; _uz=False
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
    def vurus_yonu(s,k,t,y):
        for q in s.top:
            a=q['t']
            if ('hedef' not in q or q.get('hafif') or not a-.29<t<a+.38
                    or a<s.donem(t) or s.donem(a)!=s.donem(t) or a<.002):
                continue
            e=s.sahip(a-.001)
            if q.get('vuran')!=k and (not e or e.get('kim')!=k): continue
            hedef=q['hedef']
            if isinstance(hedef,str) and hedef not in s.iz: continue
            b=s.nokta(hedef,a+q.get('sure',.6))
            if b is None: continue
            dx,dz=b-s.yer(k,a)
            aim=math.atan2(dx,dz)
            w=ss(a-.29,a-.04,t)*(1-ss(a+.13,a+.38,t))
            # Dönüş tarafını şut hazırlığının başında sabitle. Hazırlıkta
            # koşu yönü ters ekseni geçerse ayağı öbür taraftan dolaştırma.
            if t<=a and e and e.get('kim')==k:
                bas=s._surus(k,max(s.donem(a),a-.29))
                hedef_aci=bas+(aim-bas+PI)%(2*PI)-PI
                return y+w*(hedef_aci-y),w
            return y+w*((aim-y+PI)%(2*PI)-PI),w
        return y,0.

    def v3(s): return bool(s.v.get('mekanik_v3'))
    def profil(s,k): return mekanik.profil(k,s.v.get('profiller'))
    def vurus_olayi(s,k,t):
        for q in s.top:
            if 'hedef' not in q or q.get('hafif') or q['t']<.002 or not -.29<=t-q['t']<=.38 or s.donem(q['t'])!=s.donem(t): continue
            once=s.sahip(q['t']-.001)
            if q.get('vuran')==k or (once or {}).get('kim')==k: return q
        return None
    def vurus_poz(s,k,q):
        pr=s.profil(k)
        ad='vurus_'+mekanik.stil(q)
        return ad+('_sol' if q.get('ayak',pr.ayak)=='sol' else '')
    def kemik_temasi(s,k,t,poz,faz,sol,yaw):
        # Pure pose evaluation matches the visible contact after the blend settles.
        M=insan.hazir(poz,faz,max(1,np.linalg.norm(s.hiz(k,t))*1.25)).reshape(22,3,4)
        P=M[:,:,3]+np.einsum('kij,kj->ki',M[:,:,:3],insan.BP)
        pr=s.profil(k); sc=SC*insan.KISI.get(k,(0,0,0,0,0,1.0))[5]*pr.boy
        p=P[17 if sol else 21]*np.array([pr.genislik,1.,pr.derinlik])*sc
        h=np.array([math.sin(yaw),math.cos(yaw)]); r=np.array([math.cos(yaw),-math.sin(yaw)])
        return s.yer(k,t)+h*(p[2]+.23)+r*p[0]
    def alici_temasi(s,k,t):
        if not hasattr(s,'_alici_temasi'): s._alici_temasi={}
        if (k,t) not in s._alici_temasi:
            pr=s.profil(k); sol=pr.ayak=='sol'
            s._alici_temasi[k,t]=s.kemik_temasi(k,t,'ilk_kontrol' if sol else 'ilk_kontrol_sag',.40,sol,s._surus(k,t))
        return s._alici_temasi[k,t]
    def ayak(s,k,t):
        v=s.hiz(k,t); n=float(np.linalg.norm(v)); y=s._surus(k,t)
        z,w=s.vurus_yonu(k,t,y)
        h=np.array([math.sin(z),math.cos(z)]); fr=s.adim(k,t)%1
        # Dokunuşta ileri it, sonraki adıma dek yuvarlanarak yavaşla.
        # En kısa adımda da geri kaymasın (4 * .53 < 2.35).
        pay = .53 * ss(.45, 3.8, n)
        p = s.yer(k,t) + h*(.72 + pay*4*fr*(1-fr))
        if s.v3():
            p=mekanik.dribbling(s,k,t)
            olay=s.vurus_olayi(k,t)
            if olay is not None:
                a=olay['t']; tur=s.vurus_poz(k,olay)
                # Approach foot, then release from the real toe at the strike.
                temas=s.kemik_temasi(k,t,tur,.24/.58,tur.endswith('_sol'),z)
                p=mix(p,temas,w)
            return np.array([p[0],.30,p[1]])
        if w:
            vur=s.yer(k,t)+np.array([1.15*math.sin(z)-.19*math.cos(z),1.15*math.cos(z)+.19*math.sin(z)])
            p=mix(p,vur,w)
        return np.array([p[0],.30,p[1]])
    def calim(s,k,t):
        """o an suren calim: (ad, 0-1 ilerleme, sure)"""
        for q in s.top:
            if q.get('calim') and q.get('kim')==k and q['t']>=s.donem(t)-1e-6:
                d=insan.CALIM[q['calim']][1]
                if q['t']<=t<=q['t']+d: return q['calim'],(t-q['t'])/d,d
        return None
    def calimtop(s,k,t,ad,u,d):
        """calim sirasinda top ayagin altinda/yaninda: one uzaklik + yana kayma"""
        y=s.yon(k,t,False); h=np.array([math.sin(y),math.cos(y)]); r=np.array([-math.cos(y),math.sin(y)])*(-1 if ad[-1]=='-' else 1); a=ad.rstrip('-')
        on,ya={'cek':([.72,.70,.70,.70,.80],[0,-.10,.16,.42,.30]),'makas':([.72,.74,.74,.72,.72,.86],[0,0,0,0,.04,.30]),'sahte':([.72,.70,.66,.64,.70,.86],[.12,.10,.08,.06,.40,.34])}[a]
        x=cl(u)*(len(on)-1); i=min(int(x),len(on)-2); w=x-i; w=w*w*(3-2*w); p=s.yer(k,t)+h*(on[i]*(1-w)+on[i+1]*w)+r*(ya[i]*(1-w)+ya[i+1]*w); return np.array([p[0],.30,p[1]])
    def topyer(s,t):
        if getattr(s,'mudahale',None):
            yuvarlan=mucadele.top(s,t)
            if yuvarlan is not None: return yuvarlan
        e=s.sahip(t)
        if e is None: return np.array([0,.30,52.])
        if 'kim' in e:
            cm=s.calim(e['kim'],t); p=s.ayak(e['kim'],t) if cm is None else s.calimtop(e['kim'],t,*cm); u=cl((t-e['t'])/.18)
            if cm is None:      # calimdan cikista top yumusakca normal surmeye doner
                c2=s.calim(e['kim'],t-.2) if t-.2>=s.donem(t) else None
                if c2: w=cl((1-c2[1])*c2[2]/.2) ; p=mix(p,s.calimtop(e['kim'],t,c2[0],1.,c2[2]),w*w*(3-2*w))
            if s.v3() and s.top.index(e)>0:
                once=s.top[s.top.index(e)-1]
                if once.get('hedef')==e['kim'] and abs(e['t']-once['t']-float(once.get('sure',.6)))<.16:
                    dt=t-e['t']
                    if dt<.32:
                        nok=s.alici_temasi(e['kim'],e['t'])
                        q=np.array([nok[0],.30,nok[1]])
                        return mix(q,p,mekanik.yumusak(dt/.32))
            if u<1 and s.top.index(e)>0 and s.top[s.top.index(e)-1]['t']>=s.donem(t)-1e-6: return mix(s._son(e['t']-.001),p,ss(0,1,u))
            return p
        if 'yer' in e: return np.array([e['yer'][0],.30,e['yer'][1]])
        sure = float(e.get('sure', .6))
        once = s.sahip(e['t']-.001)
        a = s.ayak(once['kim'], e['t']) if once and 'kim' in once else s._son(e['t']-.001)
        u = max(0., (t-e['t'])/sure)
        hedef = e['hedef']
        varis = e['t'] + sure
        k = s.nokta(hedef, varis)
        # Takım arkadaşına pası ayak önüne gönder. Araya girişte konumu koru.
        if (isinstance(hedef,str) and once and once.get('kim','')[:1] == hedef[:1]
                and (s.sahip(varis) or {}).get('kim') == hedef):
            if s.v3(): k=s.alici_temasi(hedef,varis)
            else:
                y = s._surus(hedef, varis)
                k = k + .57*np.array([math.sin(y), math.cos(y)])
        yb = float(e.get('son_yuk',.30))
        b = np.array([k[0],yb,k[1]])
        yk = float(e.get('yuk',0))
        if u <= 1:
            if s.v3():
                return mekanik.ucus(a,b,u,mekanik.stil(e),e.get('yuk'),e.get('falso'))
            # Yerde sürtünme, havada düşük direnç. Süreyi ve bitiş noktasını koru.
            direnc = .22 - .17*ss(0., .5, yk)
            w = u + direnc*u*(1-u)
            p = mix(a,b,w)
            p[1] = a[1] + (yb-a[1])*u + 4*yk*u*(1-u)
            p[0] += 4*float(e.get('falso',0))*u*(1-u)
            return p
        h=t-e['t']-sure; 
        if b[2]<-.5:
            if abs(b[0])<5.7 and yb<3.9:
                # Arka ağdaki gerilimden kısa geri sekme, sonra çimde sönüm.
                darbe=.51*math.sin(min(PI,h*13))*math.exp(-3*h)
                geri=1.02*(1-math.exp(-max(0,h-.11)*2.65))
                dus=math.sqrt(max(0.,(yb-.30)/4.9))
                ziplama=max(0.,(h-dus)*(min(.38,dus*.68)-(h-dus))*4.9)
                return np.array([b[0]*(1-.047*geri),max(.30,yb-4.9*h*h)+ziplama,b[2]-darbe+geri])
            return np.array([b[0],max(.30,yb-4.9*h*h),b[2]+min(.35,h*.5)])
        d=(b-a)/max(1e-9,np.linalg.norm(b-a)); r=float(e.get('kay',0))*(1-math.exp(-h*1.8)); return np.array([b[0]+d[0]*r,max(.30,yb-4.9*h*h),b[2]+d[2]*r])
    def _son(s,t):
        e=s.sahip(t); return s.ayak(e['kim'],t) if 'kim' in e else s.topyer(t)
    def _surus(s,k,t):
        """Aynı kesitteki koşu doğrultusu. Sırasız çizim ve tekrarda da aynıdır."""
        if not hasattr(s,'_yonler'): s._yonler={}
        d0=s.donem(t)
        if (k,d0) not in s._yonler:
            son=min([x for x in s.kes if x>d0+1e-6]+[s.TOP])
            d1=max(d0+1e-5,son-.001)
            an=np.linspace(d0,d1,max(3,1+int(math.ceil((d1-d0)*30))))
            # yer() ile aynı yedi örnek. Her karede tekrar yol aramak yerine
            # sahne başına bir kez x ve z hızlarından açı eğrisi çıkar.
            q=np.asarray([x for x in s.iz[k] if d0-1e-6<=x[0]<son-1e-6])
            if not len(q): return 0.
            a=np.clip(an[:,None]+np.arange(-3,4)*.08,d0,d1)
            def hiz(j):
                yer=np.interp(a,q[:,0],q[:,j]) @ (np.array([1,2,3,4,3,2,1])/16.)
                return np.gradient(yer,an)
            x,z=hiz(1),hiz(2)
            hareket=np.hypot(x,z)>.035
            if hareket.any():
                # +pi ve -pi aynı yöndür. Dururken son yürüyüş açısını koru,
                # yeni yöne sadece hareket yaklaşırken dön.
                idx=np.flatnonzero(hareket)
                aci=np.unwrap(np.arctan2(x[idx],z[idx]))
                y=aci[np.maximum(0,np.searchsorted(idx,np.arange(len(an)),side='right')-1)]
                # Tam geri dönüşü duraklamanın sonuna yay, bir karede ters dönme.
                for j in np.flatnonzero(np.diff(idx)>1):
                    i0,i1=idx[j],idx[j+1]
                    y[(i0+i1+1)//2:i1]=aci[j+1]
                agirlik=np.hanning(15)[1:-1]
                y=np.convolve(np.pad(y,(6,6),mode='edge'),agirlik/agirlik.sum(),'valid')
            else:
                hucum=(k.startswith('b')==bool(s.v.get('rakip_savunur')))
                y=np.full(len(an),PI if hucum else 0.)
            s._yonler[k,d0]=(an,y)
        return float(np.interp(t,*s._yonler[k,d0]))

    def yon(s,k,t,top=True):
        e=s.sahip(t)
        if not top or (e and e.get('kim')==k):
            return s._surus(k,t)
        # Topsuz oyuncu rakibi ve topu karşılayabilsin.
        b=[q for q in s.bak.get(k,[]) if s.donem(t)-1e-6<=q[0]<=t]
        p=s.yer(k,t)
        if b and b[-1][1]!='kos':
            h=s.nokta(b[-1][1],t)
            if h is not None and np.linalg.norm(h-p)>.03:
                d=h-p
                return math.atan2(d[0],d[1])
        v=s.hiz(k,t)
        if (s.v.get('karakter_v4') and not b and 'gk' not in k and e and e.get('kim')
            and k[0]!=e['kim'][0] and (k[0]=='k')==bool(s.v.get('rakip_savunur'))):
            tasiyan=e['kim']
            hedef=s.yer(tasiyan,t)+.10*s.hiz(tasiyan,t)
            return mekanik.markaj(p,hedef,float(np.linalg.norm(v)),s._surus(k,t))
        if np.linalg.norm(v)>1.4 or (b and b[-1][1]=='kos'):
            return s._surus(k,t)
        if e:
            q=s.topyer(t)
            return math.atan2(q[0]-p[0],q[2]-p[1])
        return s._surus(k,t)

    def govde_yonu(s,k,t):
        """Çizilen gövdenin radyan açısı. Topu taşıyanın ayağıyla aynı eksen."""
        e=s.sahip(t)
        if e and e.get('kim')==k:
            y=s._surus(k,t)
        else:
            d0=s.donem(t)
            d1=min([x-.002 for x in s.kes if x>d0+1e-6]+[s.TOP])
            # Sabit zaman ızgarası ve yumuşak pencere. Sert bakış komutlarında
            # beş ayrı sıçrama yerine tek bir sürekli dönüş üret.
            if not hasattr(s, '_bakis'): s._bakis = {}
            veri = s._bakis.setdefault((k,d0), {})
            merkez = (t-d0)*FPS
            ilk = math.floor(merkez)-8
            acilar = []
            agirlik = []
            for i in range(ilk,ilk+18):
                if i not in veri:
                    veri[i] = s.yon(k,cl(d0+i/FPS,d0,d1))
                acilar.append(veri[i])
                agirlik.append(1+math.cos(PI*(i-merkez)/9))
            y = float(np.average(np.unwrap(acilar), weights=agirlik))
            gecis=min([abs(t-q['t']) for i,q in enumerate(s.top) if d0<=q['t']<=d1 and
                       (q.get('kim')==k or (i and s.top[i-1]['t']>=d0 and s.top[i-1].get('kim')==k))]+[1.])
            if gecis<.28:
                kos=s._surus(k,t)
                y=kos+ss(0,.28,gecis)*((y-kos+PI)%(2*PI)-PI)
        if s.v3():
            alis=s.ilk_kontrol(k,t)
            if alis is not None:
                kos=s._surus(k,t); w=math.sin(math.pi*alis)**2
                y=y+w*((kos-y+PI)%(2*PI)-PI)
        return s.vurus_yonu(k,t,y)[0]

    def _adimlar(s,k,t):
        """Kesit başına uzaklık ve adım fazı. Hız değiştiğinde faz atlamaz."""
        if not hasattr(s, '_yl'): s._yl = {}
        bas = s.donem(t)
        if (k,bas) not in s._yl:
            son = min([x-.001 for x in s.kes if x > bas]+[s.TOP])
            q = np.linspace(bas, son, max(2, 1+math.ceil((son-bas)*60)))
            p = np.array([s.yer(k,x) for x in q])
            d = np.linalg.norm(np.diff(p,axis=0),axis=1)
            hiz = d / np.maximum(1.e-6, np.diff(q))
            boy = np.interp(hiz, [0,2,4,6,9], [2.35,2.45,2.8,3.35,4.05])
            if s.v3(): boy*=s.profil(k).adim
            if s.v.get('karakter_v4'):
                boy*=mekanik.tempo(s.profil(k),hiz,q)
            s._yl[k,bas] = q, np.r_[0.,np.cumsum(d)], np.r_[0.,np.cumsum(d/boy)]
        return s._yl[k,bas]

    def yolu(s,k,t):
        q,yol,_ = s._adimlar(k,t)
        return float(np.interp(t,q,yol))

    def adim(s,k,t):
        q,_,faz = s._adimlar(k,t)
        return float(np.interp(t,q,faz))

    def bas_yonu(s,k,t,yaw,poz,top):
        """Topu sürerken pas yönünü önceden tara. Gövdeyi koşu ekseninde tut."""
        if top is None or poz == 'ucus': return 0.
        if (s.sahip(t) or {}).get('kim') == k:
            son = min([x-.002 for x in s.kes if x>t]+[s.TOP])
            hedef = s._surus(k,min(son,t+.22))
            olay = next((q for q in s.top if t < q['t'] <= min(son,t+.72)),None)
            if olay and 'hedef' in olay and not olay.get('hafif'):
                vur = s.vurus_yonu(k,olay['t'],hedef)[0]
                hedef += ss(.72,.25,olay['t']-t)*((vur-hedef+PI)%(2*PI)-PI)
            return cl((hedef-yaw+PI)%(2*PI)-PI,-.58,.58)
        dx,dz = top[[0,2]]-s.yer(k,t)
        if s.v3():
            aci=(math.atan2(dx,dz)-yaw+PI)%(2*PI)-PI
            return .78*math.tanh(aci/.85)
        return cl((math.atan2(dx,dz)-yaw+PI)%(2*PI)-PI,-1.15,1.15)

    def vurus(s,k,t):
        """pas/sut aninda otomatik vurus: temas tam topun ciktigi kare"""
        for q in s.top:
            if 'hedef' in q and -.24<=t-q['t']<=.34 and q['t']>=s.donem(t)-1e-6:
                o=[e for e in s.top if e['t']<q['t']-1e-6 and e['t']>=s.donem(t)-1e-6]
                if (q.get('vuran')==k or (o and o[-1].get('kim')==k)) and not q.get('hafif'): return (t-q['t']+.24)/.58
        return None
    def ilk_kontrol(s,k,t):
        """Incoming pass: prepare before arrival and cushion exactly on contact.
        Never confuse kick-off, cuts, tricks or a set ball with a reception."""
        for i,q in enumerate(s.top):
            if i==0 or q.get('kim')!=k or q.get('calim'): continue
            a=q['t']; p=s.top[i-1]
            if not a-.20<=t<=a+.30 or s.donem(a)!=s.donem(t): continue
            if s.donem(p['t'])!=s.donem(a) or p.get('hedef')!=k: continue
            if abs(a-p['t']-float(p.get('sure',.6)))>.16: continue
            return cl((t-a+.20)/.50)
        return None

    def oyuncular(s,t):
        o=[]; e=s.sahip(t); d0=s.donem(t); vis=[q for q in s.iz['sahne'] if q[0]<=t+1e-6][-1][1]; top_=s.topyer(t) if s.top else None
        for n,k in enumerate(s.iz):
            if k=='sahne' or k not in vis: continue
            p=s.yer(k,t)
            if p is None: continue
            d1=min([x-2e-3 for x in s.kes if x>d0+1e-6]+[s.TOP]); yw=s.govde_yonu(k,t); V_=s.hiz(k,t); v=float(np.linalg.norm(V_))
            don=(s.yon(k,cl(t+.12,d0,d1))-s.yon(k,cl(t-.12,d0,d1))+PI)%(2*PI)-PI; yl=s.yolu(k,t); f=n*.37
            q=[z_ for z_ in s.poz.get(k,[]) if d0-1e-6<=z_[0]<=t]; q=q[-1] if q and q[-1][1] else None; pz,h=(q[1],t-q[0]) if q else ('oto',0); y0=0.; ro=-.22*cl(don,-1,1)*min(1,v/4); pi=0.; fz=0.
            if pz=='hamle':
                if h>.95: pz='oto'
                else: fz=eo(h/.16) if h<.55 else 1-ss(.55,.95,h)
            if pz=='sut': fz=h/.58; pz='oto' if h>.6 else 'sut'
            if pz in('ucus','ucussol'): z_=ss(0,.55,h); fz=z_; yw=0. if 'gk' in k else yw; hx=next((q_['hedef'][0] for q_ in s.top[::-1] if 'hedef' in q_ and not isinstance(q_['hedef'],str) and q_['t']<=t+.6 and q_['t']>=d0),p[0]-1); g=(-1 if hx>p[0] else 1)*(1 if pz=='ucus' else -1); dn_=ss(.49,.83,h); ro=(1.28*z_+.23*dn_)*g; y0=.94*math.sin(PI*cl(z_*.71))*(1-dn_)+.26*dn_; pz='ucus'
            if pz=='dus': pi=.9*ss(0,.35,h); fz=.35; pz='kos'
            if pz=='yerde': fz=1.; ro=-1.5; y0=.26; pz='ucus'
            if pz in('yikil','diz'): fz=h/.7
            if pz=='sevinc': fz=t*1.5+f; y0=.30*abs(math.sin(PI*(t*1.5+f)))
            cm=s.calim(k,t)
            if cm: pz,fz=cm[0],cm[1]; ro=0.
            if pz=='oto' and not s._rp:      # golu atan sevinir
                for q_ in s.top:
                    if 'hedef' in q_ and not isinstance(q_['hedef'],str) and q_['hedef'][1]<-.5 and abs(q_['hedef'][0])<5.7 and q_['t']>=d0-1e-6 and t>q_['t']+float(q_.get('sure',.6))+.45 and k[0]=='b' and any('GOL'==z_['yazi'] or 'GOAL'==z_['yazi'] or z_['yazi']=='هدف' for z_ in s.dam if q_['t']<=z_['t']<=q_['t']+1.6):
                        o_=[e_ for e_ in s.top if e_['t']<q_['t']-1e-6 and e_['t']>=d0-1e-6]
                        if o_ and o_[-1].get('kim')==k: pz='sevinc'; fz=(t-q_['t'])*1.35; y0=.24*abs(math.sin(PI*fz))
            ro*=1-s.vurus_yonu(k,t,yw)[1]
            w=s.vurus(k,t)
            if w is not None and pz in('oto','dur'):
                pz,fz='sut',w
                if s.v3():
                    qv=s.vurus_olayi(k,t)
                    if qv: pz=s.vurus_poz(k,qv)
            alis=s.ilk_kontrol(k,t)
            if alis is not None and pz=='oto' and w is None:
                pz,fz='ilk_kontrol',alis
                if s.v3() and s.profil(k).ayak=='sag': pz='ilk_kontrol_sag'
            if pz in('oto','dur','bekle','kaleci'):
                ac=abs((math.atan2(V_[0],V_[1])-yw+PI)%(2*PI)-PI) if v>.3 else 0; yakin=top_ is not None and np.hypot(top_[0]-p[0],top_[2]-p[1])<8.5
                if 'gk' in k and v<3: pz,fz='kaleci',yl/1.2+t*.55+f
                elif e and e.get('kim')==k and pz!='dur':
                    if s.v3() and v>.7:
                        pz='kontrollu' if e.get('surus')=='kontrollu' else 'depar_top' if v>=5.1 or e.get('surus')=='depar' and v>=3.8 else 'sur_v3' if v>=2.5 else 'kontrollu'
                        fz=s.adim(k,t)
                    else: pz,fz=('sur',s.adim(k,t)) if v>.7 else ('dur',t*.78+f)
                elif pz!='dur' and .5<v<1.9 and ac<.9: pz,fz='yuru',yl/2.0
                elif pz=='dur' or v>.35 and (v<1.9 or ac>1.05): pz,fz='dur',yl/1.5+t*.45+f
                elif v>=1.9: pz,fz='kos',s.adim(k,t) if s.v3() else yl/3.6
                elif yakin: pz,fz='dur',t*1.05+f
                else: pz,fz='bekle',t*.45+f
            basinc=0.
            if s.v.get('mekanik_v5'):
                yw,pz,fz,ro=mucadele.poz_ver(s,k,t,yw,pz,fz,ro)
                basinc=mucadele.omuz(s,k,t,vis,yw,pz)
            o.append(fig(k,pz,p[0],p[1],yw,temas=basinc,hiz=v*1.25,profil=s.profil(k) if s.v3() else None,portre=k in s.portre,an=('s',k,d0,s._rp),t=t,bas=s.bas_yonu(k,t,yw,pz,top_),y=y0,pitch=pi,roll=ro,faz=fz,halka=.95 if s.secili(k,t) else 0.,uzak=s._uz,**({'sc':SC*TK} if (s.tahta(t) or {}).get('mevki') else {})))
        if (s.tahta(t) or {}).get('mevki'): s._nk=[]; return o
        return o+s.ekip_ciz(t)
    # --- tam kadro: senaryoda olmayan oyuncular dizilisi koruyarak topla birlikte hareket eder ---
    SAV=[(-15,15),(-5.5,13),(5.5,13),(15,15),(-9,22),(0,20.5),(9,22),(-13,33),(1,35),(13,33)]
    HUC=[(-12,20),(1,17.5),(12,20),(-8,28),(8,28.5),(0,33),(-17,34),(17,34),(-6,42),(6,42)]
    def kadro(s,d0):
        if not hasattr(s,'_kd'): s._kd={}
        if d0 not in s._kd:
            vis=[q for q in s.iz['sahne'] if q[0]<=d0+1e-6][-1][1]; biz_sav=not s.v.get('rakip_savunur'); L=[]; tm=d0+.4
            for tk,slot in (('b' if biz_sav else 'k',s.SAV),('k' if biz_sav else 'b',s.HUC)):
                bos=list(slot)
                for k in vis:
                    if k[0]==tk and 'gk' not in k:
                        p=s.yer(k,tm)
                        if p is not None and bos: bos.remove(min(bos,key=lambda q:(q[0]-p[0])**2+(q[1]-p[1])**2))
                kul={k[1:] for k in vis if k[0]==tk}; nm=[x for x in ('3','6','8','5','4','11','7','9','10') if x not in kul]*2
                if s.v.get('kadro_yok'): bos=[]
                for i,q in enumerate(bos): L.append((tk+nm[i],q,.42 if slot is s.SAV else .36,i*1.7+(0 if tk=='b' else 3)))
            if not any('gk' in k for k in vis): L.append(('bgk' if biz_sav else 'gk',(0,2.6),.05,0))
            s._kd[d0]=L
        return s._kd[d0]
    def ekyer(s,q,t,d0,d1):
        _,b,w,f=q; bs=np.mean([s.topyer(cl(t-x,d0,d1))[[0,2]] for x in (0,.3,.6,.9,1.2)],0); p=np.array(b,float)+(bs-np.array([0,24.]))*np.array([w,w*.95])+np.array([math.sin(t*.8+f)+.5*math.sin(t*1.7+f*2),math.sin(t*.7+f*1.3)+.5*math.cos(t*1.5+f)])*1.15
        if s.v.get('hareket_v2') and 'gk' not in q[0]:
            # One off-ball defender covers the next passing lane; the rest stay compact.
            # Do not steal possession from authored tutorial events.
            owner=s.sahip(t) or {}
            holder=owner.get('kim')
            rivals=[a for a in s.kadro(d0) if a[0][0]==q[0][0] and 'gk' not in a[0]]
            if holder and holder[0]!=q[0][0] and rivals:
                # Use formation slots for a stable assignment (not random per frame).
                closest=min(rivals,key=lambda a: np.linalg.norm(np.asarray(a[1])-bs))
                if q==closest:
                    target=bs+np.array([0.,-3.9 if q[0].startswith('k') else 3.9])
                    delta=target-p
                    p+=delta*min(.49,3.8/max(.1,np.linalg.norm(delta)))
                else:
                    p[0]=p[0]*.91+bs[0]*.09
        for k in next(q[1] for q in reversed(s.iz['sahne']) if q[0]<=t+1e-6):
            o=s.yer(k,t)
            if o is not None: d=p-o; n=np.linalg.norm(d)+1e-6; tp=(s.sahip(t) or {}).get('kim')==k and k[0]!=q[0][0]; p=p+d/n*((5.2 if tp else 2.6)*math.exp(-(n/(4.6 if tp else 2.4))**2))
        return np.array([cl(p[0],-32,32),cl(p[1],3.5,60)])
    def ekip_ciz(s,t):
        d0=s.donem(t); d1=min([x-3e-3 for x in s.kes if x>d0+1e-6]+[s.TOP]); s._vis=[q for q in s.iz['sahne'] if q[0]<=t+1e-6][-1][1]; o=[]; b=s.topyer(t); s._sh=(s.sahip(t) or {}).get('kim'); s._nk=[(k,s.yer(k,t)) for k in s._vis]
        for j,q in enumerate(s.kadro(d0)):
            p=s.ekyer(q,t,d0,d1); a,c=max(d0,t-.10),min(d1,t+.10); V_=(s.ekyer(q,c,d0,d1)-s.ekyer(q,a,d0,d1))/max(.05,c-a); v=float(np.linalg.norm(V_)); by=math.atan2(b[0]-p[0],b[2]-p[1]); vy=math.atan2(V_[0],V_[1]); w=ss(1.6,3.0,v); yw=math.atan2(math.sin(by)*(1-w)+math.sin(vy)*w,math.cos(by)*(1-w)+math.cos(vy)*w)
            if not hasattr(s,'_ey'): s._ey={}
            key=(d0,j)
            if key not in s._ey: tq=np.arange(d0,d1+.1,.1); P=np.array([s.ekyer(q,cl(x,d0,d1),d0,d1) for x in tq]); s._ey[key]=(tq,np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))])
            yl=float(np.interp(t,*s._ey[key])); s._nk.append((q[0],p))
            pz,fz=('kaleci',t*.55) if 'gk' in q[0] else ('kos',yl/3.6) if v>1.9 else ('yuru',yl/2.0) if v>.6 and abs((vy-yw+PI)%(2*PI)-PI)<.9 else ('dur',yl/1.5+t*.3+j*.3) if v>.7 else ('bekle',t*.45+j*.31)
            o.append(fig(q[0],pz,p[0],p[1],yw,hiz=v*1.25,profil=s.profil(q[0]) if s.v3() else None,portre=q[0] in s.portre,an=('e',d0,j,s._rp),t=t,bas=cl((by-yw+PI)%(2*PI)-PI,-1.15,1.15),faz=fz,halka=0.,uzak=s._uz))
        if s.v.get('hakem',True) is False: return o
        hy=lambda x:(lambda w:np.array([cl(w[0]*.6-7.5,-30,30),cl(w[2]+7.5,8,60)]))(np.mean([s.topyer(cl(x-y,d0,d1)) for y in (0,.4,.8,1.2,1.6)],0)); p=hy(t); a,c=max(d0,t-.1),min(d1,t+.1); V_=(hy(c)-hy(a))/max(.05,c-a); v=float(np.linalg.norm(V_)); o.append(fig('hk','kos' if v>1.6 else 'bekle',p[0],p[1],math.atan2(V_[0],V_[1]) if v>1.6 else math.atan2(b[0]-p[0],b[2]-p[1]),hiz=v*1.2,an=('h',d0,s._rp),t=t,faz=t*1.15 if v>1.6 else t*.4,halka=0.,uzak=s._uz))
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
        tip=s._tip=c['tip']; u=cl((t-c['t'])/max(.01,n-c['t'])); lt=t-c['t']; fov=float(c.get('fov',.92)); ro=0.
        if tip=='yayin_genis':
            import yayin_kamera
            return yayin_kamera.plan(s,t)
        if tip=='oyun':   # mac yayini: yandan, yuksek, topu yumusakca izler
            d0=s.donem(t); q=[s.topyer(cl(t+x,d0,s.TOP if len(s.kes)<2 else min([y-3e-3 for y in s.kes if y>d0+1e-6]+[s.TOP]))) for x in (-.9,-.6,-.3,0,.3,.6)]; b=np.mean(q,0); y=float(c.get('taraf',1)); m=float(c.get('uzak',30))*(1.04-.06*u); h=float(c.get('yuk',19)); of=float(c.get('kay',-2.5))
            g=np.array([b[0]*.55-1.2*y,0.6,b[2]+of]); return [np.array([cl(g[0]+y*m,-36.5,36.5),h,g[2]+3.0*(1-u)]),g,float(c.get('fov',.86)),float(np.hypot(m,h)),.012,0.]
        if tip=='omuz':
            p=s.yer(c['kim'],t); h=s.nokta(c.get('hedef','top'),t); d=h-p; d=d/(np.linalg.norm(d)+1e-6); sd=np.array([-d[1],d[0]])*float(c.get('yan',1)); m=float(c.get('uzak',7.6))-.6*u; e=p-d*m+sd*3.0; g=p+d*float(c.get('ileri',7))+sd*(-.2)
            return [np.array([e[0],float(c.get('yuk',3.0)),e[1]]),np.array([g[0],float(c.get('by',1.7)),g[1]]),fov,float(np.hypot(m,3)),.045,.0]
        if tip=='yuz':   # yuzden takip: oyuncunun onunde, alcak
            d0=s.donem(t); d1=min([x-3e-3 for x in s.kes if x>d0+1e-6]+[s.TOP]); p=np.mean([s.yer(c['kim'],cl(t+x,d0,d1)) for x in (-.3,-.15,0,.15,.3)],0); a=float(c.get('aci',PI)); m=float(c.get('uzak',6.5))-.7*u; e=p+m*np.array([math.sin(a),math.cos(a)]); sd=np.array([math.cos(a),-math.sin(a)])*float(c.get('kaydir',0)); return [np.array([e[0],float(c.get('yuk',2.3)),e[1]]),np.array([p[0]+sd[0],float(c.get('by',1.6)),p[1]+sd[1]]),float(c.get('fov',.8)),m,.05,0.]
        if tip=='yan':
            P=np.mean([s.nokta(k,t) for k in c['kim']],0); g=float(c.get('taraf',1)); m=float(c.get('uzak',13))-1.0*u; a=float(c.get('aci',.35)); e=P+np.array([g*m*math.cos(a),m*math.sin(a)]); return [np.array([e[0],float(c.get('yuk',4.2)),e[1]]),np.array([P[0],float(c.get('by',1.5)),P[1]]),fov,m,.04,0.]
        if tip=='kale': return [mix((3.2,3.3,12.5),(1.4,2.7,10),eo(lt/2)),mix((-2.6,2.3,-1),(-2.9,2.2,-1),eo(lt/2)),.8,13.5,.04,.04]
        if tip=='saha': return reji.saha(s,c,t,u)
        if tip=='serbest': return reji.ray(c,u)
        if tip=='detay': return reji.detay(s,c,t)
        if tip=='takip': return reji.takip(s,c,t,u)
        if tip=='bitiris': return reji.bitiris(s,c,t)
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
                x0,x1,y0,y1=q[:,0].min(),q[:,0].max(),q[:,1].min(),q[:,1].max(); sc=max((x1-x0)/800,(y1-y0)/(alt-ust)); pp=2*L_*math.tan(f/2)/H
                C_=C_+K_.r*((x0+x1)/2-540)*pp-K_.u*((y0+y1)/2-(ust+alt)/2)*pp; L_=max(24,L_*(1+(sc-1)*.6))
            s.fitc[key]=(C_,d,L_,f)
        C_,d,L_,f=s.fitc[key]; L_=L_*(1.05-.05*u); return [C_-d*L_+np.array([.8*(u-.5),0,0]),C_,f,L_,.022,0.]
    # --- kare ---
    def kare(s,t):
        if s.rek: return s.reklam(t)
        T_=t; rp=next((q for q in s.tek_ if q['t']<=t<q['bit']),None)
        s._rp=bool(rp)
        if rp: u_=(t-rp['t'])/(rp['bit']-rp['t']); t=rp['k'][0]+(rp['k'][1]-rp['k'][0])*u_; c={'gec':0,**rp['kamera'],'t':rp['k'][0]}; (e,g,fov,fo,ap_,ro)=s.tek(c,t,rp['k'][1])
        else: (e,g,fov,fo,ap_,ro),c=s.kamera(t)
        z=Zem()
        e,g,ro = reji.sabitle(e,g,ro,t,s.sars,s.donem(t))
        if c['tip']=='genis' and s.top: b_=s.topyer(t); m_=(np.array([b_[0],0,b_[2]])-g)*np.array([.16,0,.10]); m_=np.clip(m_,-1.1,1.1); e+=m_*.8; g+=m_
        if s.v.get('yayin')=='karar' and s.v.get('id')=='karar-ikiye-bir':
            import yayin
            yayin.zemin(s,z,T_,t,rp)
        for q in s.ciz:
            if bool(q.get('tekrarda'))!=bool(rp): continue
            if q.get('tekrarda'): q={**q,'t':rp['t'],'bit':rp['bit']}
            t=T_
            if not q['t']<=t<=q['bit']+.25: continue
            if rp: tn=rp['k'][0]+(rp['k'][1]-rp['k'][0])*u_
            else: tn=t
            k=eo((t-q['t'])/.5); al=1-ss(q['bit'],q['bit']+.25,t); r=RENK[q.get('renk','yesil')]; tur=q['tur']
            if tur=='ok':
                a,b=s.nokta(q['a'],tn),s.nokta(q['b'],tn); d=b-a; L_=np.linalg.norm(d)+1e-6; d/=L_; a=a+d*float(q.get('ofs',1.3)); eg=float(q.get('egri',0)); nn=np.array([-d[1],d[0]]); P=[a+(b-a)*w+nn*eg*4*w*(1-w) for w in np.linspace(0,1,24)]; z.yol(P,r,k,kes=q.get('kesik',False),al=al,w=float(q.get('kalin',.42)))
            elif tur=='cizgi': a,b=s.nokta(q['a'],tn),s.nokta(q['b'],tn); z.yol([a,b],r,k,ok=False,kes=True,al=al*.9,w=.34)
            elif tur=='bolge':
                y=s.nokta(q['yer'],tn); rr=q.get('r',[5,4.2]); z.bolge(y[0],y[1],rr[0]*k,rr[1]*k,r,al*k*.95,t)
            elif tur=='halka': y=s.nokta(q['kim'],tn); w=(t-q['t']); z.daire(y[0],y[1],1.45+1.6*(1-eo(w/.35)),r,al*(.75+.25*math.sin(t*6)),kal=.3)
        t=tn_=(rp['k'][0]+(rp['k'][1]-rp['k'][0])*u_) if rp else T_
        bl=s.topyer(t); net=(0,2,0); pb=s.topyer(max(s.donem(t),t-.22))
        if not s.v.get('yayin') and np.linalg.norm(bl-pb)>1.9 and np.linalg.norm(bl-pb)<9: z.yol([(pb[0],pb[2]),(bl[0],bl[2])],BE,1,ok=False,w=.30,al=.45)
        v=[q for q in s.top if 'hedef' in q and not isinstance(q['hedef'],str) and q['hedef'][1]<-.5 and q['t']+q.get('sure',.6)<=t and q['t']>=s.donem(t)-1e-6]
        if v: h=t-v[-1]['t']-v[-1].get('sure',.6); net=(v[-1]['hedef'][0],v[-1].get('son_yuk',.9),.69*math.exp(-h*4.65)*math.sin(h*14))
        genis_yayin=c['tip']=='yayin_genis' and not rp
        s._uz=c['tip'] in('oyun','genis','yayin_genis'); cam=Kam(e,g,fov,roll=ro); m=s._uz; mk=g if m else (e+g)/2
        # isik merkezi: bakilan nokta zemin izdusumu
        F_=s.oyuncular(t)
        if c['tip']=='yuz': F_=[i_ for i_ in F_ if math.hypot(i_.pos[0]-e[0],i_.pos[2]-e[2])>.74*float(c.get('uzak',6.5))]   # yakin planda kamerayi kapatanlari cizme
        ck=max([math.exp(-max(0,T_-x-1.2)*.8)*ss(-.05,.35,T_-x) for x in [q['t'] for q in s.dam if ('GOL' in q['yazi'] or q.get('gol') or 'GOAL' in q['yazi'] or 'هدف' in q['yazi'])] if T_>=x-.05]+[0.])
        if s.v.get('hareket_v2') and bl is not None:
            # Crowd swells as an attack enters the box instead of only waking at a goal.
            ck=max(ck,.32*(1-ss(9.,26.,float(bl[2]))))
        if s.v.get('tribun_v6'):
            import gol_anlari
            ck=gol_anlari.enerji(s.tr_golleri,s.donem(t),t,ck)
        im=ciz(cam,F_,bl,s.top_donusu(t),z.out(),GL,focus=fo,apert=ap_*(.68 if c['tip'] in ('saha','yuz','takip','bitiris') else .42),net=net,lc=(float(g[0]),0,float(g[2])),lext=36 if m or c['tip']=='oyun' else 26,exposure=.94,bordt=T_*.012,cosku=ck)
        s.cimsac(im,cam,t)
        altkey=('alt',im.shape[0])
        if altkey not in CACHE: y=np.arange(im.shape[0])*H/im.shape[0]; a=np.ones((len(y),1,1),'f4'); a[:,0,0]=1-.36*np.clip((y-1250)/330,0,1)*(1-.35*np.clip((y-1700)/200,0,1))-.40*np.clip((190-y)/190,0,1); CACHE[altkey]=a
        im=(im*CACHE[altkey]).astype('u1')
        # tribunde flas patlamalari
        fr=np.random.default_rng(int(T_*12)); 
        for _ in range(4):
            a_=fr.uniform(0,2*PI); x,yy,z_=cam.p(e+np.array([math.cos(a_),fr.uniform(-.30,.16),math.sin(a_)])*90)
            if z_>1 and 0<x<W and 0<yy<700 and e[1]+(yy*0)>0 and (e[1]<8 or yy<330): bas(im,spr('fls',flas),x,yy,.85,fr.uniform(.5,1.1))
        t=T_
        if s.v.get('yayin')=='iki-bitiris' and s.v.get('id')=='kaleci7':
            # Aynı hücumun iki alternatifi. Goller tek maç skoru gibi toplanmaz.
            from iki_bitiris import ders
            return ders(im,t,s.kes[1],s.TOP)
        if s.v.get('yayin')=='karar' and s.v.get('id')=='karar-ikiye-bir':
            return yayin.ekran(s,im,cam,T_,tn_,rp,bas,spr)
        if any(q.get('ps') for q in s.top):
            import yayin
            yayin.tus_goster(s,im,cam,T_,tn_,rp,bas,spr)
        # zemin yazilari 3B noktaya bagli etiket
        for q in s.ciz:
            if q.get('tekrarda') and rp: q={**q,'t':rp['t'],'bit':rp['bit']}
            if q.get('yazi') and bool(q.get('tekrarda'))==bool(rp) and q['t']<=t<=q['bit']+.2:
                y=s.nokta(q.get('yer') or q.get('kim') or q['b'],tn_); x,yy,_=cam.p((y[0],float(q.get('yy',.3)),y[1])); sp=spr(('zy',q['yazi'],q.get('renk')),lambda: s.etiket(q['yazi'],RENK[q.get('renk','yesil')])); w=sp.shape[1]/2; bas(im,sp,cl(x,w+20,W-w-20),yy,1-ss(q['bit'],q['bit']+.2,t),bk((t-q['t']-.15)/.25))
        k=eo((t-.1)/.35); sk=s.v.get('skor',{}); dk=int(sk.get('dakika',62))*60+int(sk.get('saniye',14))+int(t); st=f'{dk//60:02d}:{dk%60:02d}'; ta=s.tahta(t); skr=sk.get('gol','0 - 1') if any(('GOL' in q['yazi'] or q.get('gol')) and q['t']<=t and (t<=q['bit']+.01 or s.v.get('skor_kal')) for q in s.dam) else sk.get('skor','0 - 0'); skr=f"{sum('GOL' in q['yazi'] and q['t']<=t for q in s.dam)} - 0" if sk.get('say') else skr; (s.tahtaciz(im,cam,ta,t) if ta else bas(im,spr(('us',st,skr),lambda:tabela(st,skr)),W/2,140-120*(1-k),k))
        for q in s.ciz:
            if q['tur']=='sonraki' and s._tip!='yuz' and q['t']<=t<=q['bit']: y=s.yer(q['kim'],t); x,yy,_=cam.p((y[0],1.95*SC+.35,y[1])); bas(im,spr('sonr',lambda:oktepe((150,162,176))),x,yy-12,.95,.8)
            if q['tur']=='halka' and not rp and s._tip!='yuz' and q['t']<=t<=q['bit']: y=s.yer(q['kim'],t); x,yy,_=cam.p((y[0],1.95*SC+.35,y[1])); bas(im,spr(('ok',q.get('renk')),lambda:oktepe(RENK[q.get('renk','yesil')])),x,yy-14+5*math.sin(t*7),1)
        if not ta: s.radar(im,tn_); s.oyuncukart(im,t)
        dm_=any(q['t']<=t<=q['bit'] and float(q.get('y',455))<620 for q in s.dam)
        if rp and not rp.get('kanca') and not dm_: h_=t-rp['t']; w_=rp['bit']-t; bas(im,spr('tkr',tekraretiket),150,(440 if any(len(q['tuslar'])>2 and q['t']<=t<=q['bit'] for q in s.kmb) else 268) if not s.cipd or s.cipd[0][0]>t else 372,min(1,h_/.15,w_/.15)); im[:8]=im[-8:]=Y
        n=s.B and max(i for i in range(len(s.B)) if t>=s.SS[i]-1e-6 or i==0)
        cd=[q for q in s.cipd if q[0]<=t]
        # Geniş planda 340..1210 arası topa ve oyunculara ayrılır.
        ust_dolu=genis_yayin and ((cd and s.v.get('cipler')) or any(q['t']<=t<=q['bit']+.2 for q in s.kmb))
        sonuc=genis_yayin and any(q['t']<=t<=q['bit'] for q in s.dam)
        if cd and s.v.get('cipler'):
            t0=s.cipd[0][0]; dz={}
            for a,i,du in cd: dz[i]=(du,a)
            for i,(h,ad) in enumerate(s.v['cipler']):
                du,a=dz.get(i,('bos',t0)); bas(im,spr(('c',i,du),lambda:cip(h,ad,du)),W/2+(i-(len(s.v['cipler'])-1)/2)*318,272,1,bk((t-t0-.06*i)/.25)*(1+.10*math.exp(-(t-a)*8)))
        for q in s.kmb:
            if q['t']<=t<=q['bit']+.2: bas(im,spr(('km',tuple(q['tuslar'])),lambda:kombores(q['tuslar'])),W/2,300,1-ss(q['bit'],q['bit']+.2,t),(.8+.2*bk((t-q['t'])/.28))*(1+.035*math.sin((t-q['t'])*7)))
        for q in s.fkart:   # oyuncu karti: donerek gelir, hafif salinir
            if q['t']<=t<=q['bit']+.22:
                h=t-q['t']; k=bk(h/.34); y_=q.get('yer','orta'); X={'sol':290,'sag':790}.get(y_,540); L_=430 if y_=='orta' else 390; kr=spr(('fk',q['ad'],L_),lambda:kartresim(s.v.get('_kartlar',{}).get(q['ad']),L_)); w=round(abs(math.cos(PI*(1-eo(h/.42))))*40)/40
                if w>.04: g_=kr if w>=1 else spr(('fk',q['ad'],L_,w),lambda:cv2.resize(kr,(max(2,int(kr.shape[1]*w)),kr.shape[0]),interpolation=cv2.INTER_AREA)); bas(im,g_,X,650+5*math.sin(t*1.8),1-ss(q['bit'],q['bit']+.22,t),.82+.18*k)
        for q in s.kart:
            if q['t']<=t<=q['bit']+.25: k=bk((t-q['t'])/.28); bas(im,spr(('q',q['yazi']),lambda:soru(q.get('ust','FORUM SORUSU'),q['yazi'])),W/2,float(q.get('y',470)),1-ss(q['bit'],q['bit']+.25,t),.7+.3*k)
        for q in s.dam:
            if q['t']<=t<=q['bit']:
                k=eo((t-q['t'])/.16)
                sp=spr(('d',q['yazi']),lambda:damga(q['yazi'],RENK[q.get('renk','kirmizi')]))
                if genis_yayin:
                    x,y,w=(967,140,192) if ust_dolu else (W/2,265,850)
                    olcek=(.88+.12*k)*min(w/sp.shape[1],116/sp.shape[0])
                else:
                    x,y,olcek=W/2,float(q.get('y',455)),(1.8-.8*k)*min(1,930/sp.shape[1])
                bas(im,sp,x,y,k*(1-ss(q['bit']-.2,q['bit'],t)),olcek)
        for q in s.tus:
            if q['t']-.05<=t<=q['bit']+.2:
                h=t-q['t']; o=1-ss(q['bit'],q['bit']+.2,t); f=q.get('sol',[0,0]); g_=q.get('sag',[0,0]); sw=1. if q.get('basili') else ss(0,.18,h)*(1-ss(.45,.6,h%1.3)) 
                qv=lambda v,w: (round(v[0]*w*4)/4,round(v[1]*w*4)/4)
                sp=[[q2 for q2 in q['tuslar']],qv(f,1 if q.get('basili') else sw),qv(g_,sw)]; tk=1 if (q.get('basili') or h%1.0<.6) else .4
                P=spr(('k',tuple(sp[0]),sp[1],sp[2],tk,q['ad'],q['alt']),lambda:kolpanel(sp[0],q['ad'],q['alt'],sp[1],sp[2],tk)); bas(im,P,W/2,1390 if s.v.get('hareket_v2') else 1300,o,(.74 if s.v.get('hareket_v2') else 1.)*(.75+.25*bk((h+.05)/.25)))
        for q in s.B[n].get('secim',[]):
            a=s.z(n,q['t'])
            if t>a:
                bas(im,spr(('sb',q['yazi']),lambda:yazi(q['yazi'],anton(88),BE,pad=40)),W/2,1130,eo((t-a)/.2),min(1,960/CACHE[('sb',q['yazi'])].shape[1]))
                for i,(h,ad) in enumerate(q['sik']): bas(im,spr(('sk',h,ad),lambda:secenek(h,ad,0)),W/2+(i-(len(q['sik'])-1)/2)*334,1290,1,bk((t-a-.08*i)/.28))
        h=[t-x for x in s.gol if t>=x]
        s.altyazi(im,t)
        sr=s.v.get('seri')      # dizi rozeti: ilk 1.9 saniye
        if sr and t<1.9 and not s.rek: bas(im,spr(('srk',sr['ad'],sr['no']),lambda:baslik(sr['ad'],f"BÖLÜM {sr['no']}")),W/2,452,min(1,t/.12)*(1-ss(1.65,1.9,t)),.85+.15*bk(t/.25))
        ab=t-(s.TOP-2.0)
        if ab>0 and not s.rek and not s.v.get('abone_yok') and not (ust_dolu or sonuc):
            y=265 if genis_yayin else 600 if dm_ else 430 if s.cipd or any(q['bit']>=s.TOP-1.5 for q in s.kmb) else 374
            olcek=.90*eo(ab/.25) if genis_yayin else bk(ab/.3)*(1+.03*math.sin(ab*9))
            bas(im,spr('abone',lambda:aboneres(s.v.get('yarin',''))),W/2,y,cl(ab/.15),olcek)
        for q in s.tek_:      # tekrar gecisi: parlak serit
            for x_ in ((q['bit'],) if q.get('kanca') else (q['t'],q['bit'])):
                if (q.get('devam') and x_==q['t']) or any(d.get('devam') and abs(d['t']-x_)<.001 for d in s.tek_): continue
                if x_>=s.TOP-.01: continue
                h_=(t-x_+.16)/.32
                if 0<h_<1: o_=im.copy(); X_=int(-700+h_*2500); k_=im.shape[1]/W; q_=lambda L_:[(np.array(L_)*k_).round().astype('i4')]; cv2.fillPoly(o_,q_([[X_-520,H],[X_+80,0],[X_+620,0],[X_+20,H]]),Y); cv2.fillPoly(o_,q_([[X_-560,H],[X_+40,0],[X_+80,0],[X_-520,H]]),BE); im=o_
        f=t-s.donem(t)
        if s.donem(t)>0 and f<.12: im=np.clip(im.astype('f4')*(1+1.1*(1-f/.12)),0,255).astype('u1')
        return im
    # --- dizilis ekrani: gercek sahada mevki etiketleri, rol yazilari, taktik ayarlari ---
    def tahta(s,t): return next((q for q in s.tah if q['t']<=t<q['bit']),None)
    def tahtaciz(s,im,cam,q,t):
        a0=q['t']; o=next((x for x in s.tah if abs(x['bit']-a0)<.06 and x['ad']==q['ad']),None); a1=-9 if o else a0      # ayni dizilis suruyorsa etiketler yeniden acilmaz
        k=eo((t-a1)/.3); bas(im,spr(('tb',q['ad']),lambda:tahtabaslik(q['ad'],q.get('ust','DİZİLİŞ'))),W/2,170-90*(1-k),k)
        n=len(q['ayar'])
        for i,(ad,de,ta_) in enumerate(q['ayar']):
            if o and ta_<=a0+.01: ta_=-9
            if t>=ta_: h=t-ta_; bas(im,spr(('ta',ad,de),lambda:ayarres(ad,de)),W/2+(i-(n-1)/2)*470,340,1,bk(h/.28)*(1+.07*math.exp(-h*7)))
        r=next((r for r in q['rol'] if r['t']<=t<=r['bit']),None); L=[]
        for i,(kk,mv) in enumerate(q['mevki'].items()):
            y=s.yer(kk,t)
            if y is None: continue
            x,yy,z_=cam.p((y[0],1.95*SC*TK+.35,y[1])); L.append((yy,x,mv,bool(r and kk in r['kim']),i))
        for yy,x,mv,se,i in sorted(L,key=lambda v:(v[3],v[0])):
            g=bk((t-a1-.10-.045*i)/.25)
            if g>0: bas(im,spr(('mv',mv,se),lambda:mevkires(mv,se)),x,yy-26,1 if se or not r else .55,g*(1+.25*math.exp(-(t-r['t'])*6) if se else 1))
        if r: ms='-'.join(dict.fromkeys(v[2] for v in sorted(L,key=lambda v:v[1]) if v[3])); h=t-r['t']; bas(im,spr(('mr',ms,r['yazi'],r.get('alt','')),lambda:rolres(ms,r['yazi'],r.get('alt',''))),W/2,470,1,.6+.4*bk(h/.25))
    def cimsac(s,im,cam,t):
        """sert vurusta ayagin altindan kopan cim ve toprak"""
        d0=s.donem(t); r_=im.shape[1]/W
        for q in s.top:
            h=t-q['t']
            if 'hedef' not in q or q.get('hafif') or not 0<=h<.75 or q['t']<d0-1e-6 or isinstance(q['hedef'],str): continue
            p=s.topyer(q['t']-.01); g=s.nokta(q['hedef'],q['t']); d=np.array([g[0]-p[0],g[1]-p[2]]); d=d/(np.linalg.norm(d)+1e-6); rg=np.random.default_rng(int(q['t']*100))
            for _ in range(26):
                a=rg.normal(0,.55); v=rg.uniform(1.2,5.); c_,s_=math.cos(a),math.sin(a); y=rg.uniform(1.,3.4)*h-4.9*h*h+.03
                if y<0: continue
                x,yy,z_=cam.p((p[0]+(d[0]*c_-d[1]*s_)*v*h,y,p[2]+(d[0]*s_+d[1]*c_)*v*h))
                if z_>1: R=max(1.,rg.uniform(.016,.04)*cam.k/z_*r_); k_=rg.uniform(.7,1.1); cv2.ellipse(im,(int(x*r_*16),int(yy*r_*16)),(int(R*16),int(R*7)),rg.uniform(0,180)+h*500,0,360,((58,104,30) if rg.random()<.7 else (74,60,38)) if k_<1 else (92,140,48),-1,cv2.LINE_AA,4)
    def oyuncukart(s,im,t):
        """kontrol edilen oyuncu: numara, ad, yorgunluk cubugu"""
        q=[c for c in s.ciz if c['tur']=='halka' and c['t']<=t<=c['bit']]
        if not q: return
        k=q[-1]['kim']; ad=s.v.get('adlar',{}).get(k,'OYUNCU'); en=cl(.86-.0045*s.yolu(k,t)*1.0,.25,1); e=round(en*50)/50; bas(im,spr(('okr',k,ad,e),lambda:oyuncuplaka(k[1:],ad,e)),180,1735,1)
    def radar(s,im,t):
        w,h=420,190; x0,y0=W//2-w//2+96,1640; bas(im,spr('rd',radarzemin),x0+w/2,y0+h/2,1); K_=im.shape[1]/W*16; pt=lambda p:(int((x0+w-14-(p[1]/104)*(w-28))*K_),int((y0+h/2-p[0]/34*(h/2-10))*K_))   # kale sagda
        for k,p in getattr(s,'_nk',[]):
            if p is not None: cv2.circle(im,pt(p),int(6.5*K_),(255,196,60) if 'gk' in k else (75,235,235) if k[0]=='b' else (255,148,42),-1,cv2.LINE_AA,4)
        for q in s.ciz:
            if q['tur']=='halka' and q['t']<=t<=q['bit']: cv2.circle(im,pt(s.yer(q['kim'],t)),int(10*K_),Y,3,cv2.LINE_AA,4)
        b=s.topyer(t); cv2.circle(im,pt((b[0],b[2])),int(5*K_),(255,235,60),-1,cv2.LINE_AA,4)
    def etiket(s,m,col):
        f=anton(54); w=int(f.getlength(m))+56; im=levha(w,84,KO,16,cer=col,cw=4,al=235); ImageDraw.Draw(im).text((w/2+4,45),m,font=f,fill=col,anchor='mm'); return im
    def top_donusu(s,t):
        """Yatay hareketi dünya ekseninde biriktir. Duran top ve tekrar aynı pozu verir."""
        from scipy.spatial.transform import Rotation, Slerp
        if not hasattr(s,'_spin'): s._spin = {}
        bas = s.donem(t)
        if bas not in s._spin:
            son = min([x-.00001 for x in s.kes if x>bas]+[s.TOP])
            q = np.linspace(bas,son,max(2,1+math.ceil((son-bas)*90)))
            p = np.array([s.topyer(x) for x in q])
            dx,_,dz = np.diff(p,axis=0).T
            # Uçan topa düşey hareketten yuvarlanma ekleme.
            katsayi = np.interp(p[1:,1],[.30,.75],[1.,.28]) / .22
            adim = Rotation.from_rotvec(np.column_stack((dz*katsayi, np.zeros(len(dx)), -dx*katsayi)))
            poz = [Rotation.identity()]
            for r in adim:
                poz.append(r*poz[-1])
            s._spin[bas] = son,Slerp(q, Rotation.concatenate(poz))
        son,don = s._spin[bas]
        return don(cl(t,bas,son)).as_matrix()
    def altyazi(s,im,t,y=1530):
        vur=set(s.v.get('vurgu',[]))
        for j,c in enumerate(s.OB):
            a,b=c[0][1],c[-1][2]
            if a-.06<=t<b+.10:
                if j+1<len(s.OB) and t>=s.OB[j+1][0][1]-.06: continue
                f=64; ws=[w for w,_,_ in c]; F=mont(f,900); g=20; tw=lambda F: sum(F.getlength(tr_up(w)) for w in ws)+g*(len(ws)-1)
                while tw(F)>920: f-=2; F=mont(f,900)
                x=W/2-tw(F)/2; k=bk((t-a+.06)/.16)
                for w,s0,e in (c[::-1] if DIL=='ar' else c):
                    u=w if 'futjeton' in w else tr_up(w); L_=F.getlength(u); on=t>=s0-.04; col=Y if (w.strip('.,:?!') in vur and on) else BE; sp=spr(('a',u,f,col),lambda:yazi(u,F,col,pad=34)); bb=F.getbbox(u,anchor='ls'); ba=F.getbbox('H',anchor='ls'); dy=((bb[1]+bb[3])-(ba[1]+ba[3]))/2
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
            F=[fig('b10','sevinc' if lt>.62 else 'sut',-7,30,.35,sc=2.25,y=.30*abs(math.sin(PI*lt*1.6)) if lt>.62 else 0,faz=lt*1.6 if lt>.62 else (lt+.12)/.62)]
            for j,(x,h) in enumerate(((3.6,.8),(6.2,1.9),(8.8,3.1))):
                q=bk((lt-tw+.35-.10*j)/.35); c=fig('b10',21+j,x,30,0,y=-h*2*(1-max(0,q)),sc=1.0); c.pal[:]=[v for _ in range(9) for v in lin(('26323c','3a4a56','ffae28')[j])]; c.num=-1; F.append(c)
            st=cl((lt-tw)/.9)*2; j=int(min(1.999,st)); f=st-j; hs=(.8,1.9,3.1); X=3.6+2.6*(j+ss(0,1,f)); Yk=hs[j]+(hs[min(2,j+1)]-hs[j])*ss(0,1,f)+.8*math.sin(PI*f)*(st<2); F.append(fig('b7','kos' if st<1.98 else 'sevinc',X,30,1.2 if st<1.98 else -.3,sc=2.25,y=Yk+(.30*abs(math.sin(PI*lt*1.6)) if st>=1.98 else 0),faz=st*.95 if st<1.98 else lt*1.6))
            cam=Kam(mix((-7.6,2.9,39.5),(6.0,4.6,47.5),w),mix((-6.9,2.2,30),(6.0,3.2,30),w),.82); im=ciz(cam,F,(-5.4+9*eo((lt-.1)/.5),.42+1.5*math.sin(PI*eo((lt-.1)/.5)),31.5+6*eo((lt-.1)/.5)) if lt<.6 else None,None,None,GL,focus=float(np.linalg.norm(cam.e-np.array([cam.t[0],1.5,30]))),apert=.05,lc=(mix([-7],[6],w)[0],0,30),lext=14,exposure=1.0)
            if lt<tw: bas(im,spr('r2',lambda:yazi('WL BOOST',anton(190),BE,pad=60)),W/2,1235,eo(lt/.2)*(1-ss(tw-.15,tw,lt)),.8+.2*bk(lt/.28))
            else: bas(im,spr('r3',lambda:yazi('DİV KASMA',anton(190),BE,pad=60)),W/2,1235,eo((lt-tw)/.2),.8+.2*bk((lt-tw)/.28))
        else:
            ang=5*(1-eo(lt/.9))+.38*math.sin(lt*1.2)-.1; cam=Kam((.0,2.5,39.9-.9*u),(0,1.45,30),.66); im=ciz(cam,[pr(0,2.6+.05*math.sin(lt*2),30,ang,1.55)],None,None,None,GL,focus=9.6,apert=.09,lc=(0,0,31),lext=9,exposure=1.15)
            im=(im*(1-.35*np.clip((np.arange(im.shape[0])*H/im.shape[0]-1000)/300,0,1))[:,None,None]).astype('u1'); k=eo((lt-.05)/.3); bas(im,spr('fj',lambda:yazi('futjeton.net',anton(184),SA,pad=60)),W/2,1200+40*(1-k),k,1+.03*math.sin(lt*4))
            def hp(m,w,f): l=levha(w,96,f,48,cer=SA if f==KO else f,al=250); ImageDraw.Draw(l).text((w/2+4,53),m,font=mont(40,800),fill=BE,anchor='mm'); return l
            q=bk((lt-.25)/.25) if lt>.25 else 0; bas(im,spr('h1',lambda:hp('7 YILLIK TECRÜBE',470,KO)),W/2,1372,1,q); tq=s.z(2,'@sipariş')-a; q=bk((lt-tq)/.25) if lt>tq else 0; bas(im,spr('h2',lambda:hp("WHATSAPP'TAN SİPARİŞ VER",720,(24,140,76))),W/2,1490,1,q)
        if i<2: im2=im; s.altyazi(im2,t,1420)
        f=min([abs(t-(s.SS[k]-.1)) if t>=s.SS[k]-.1 else 9 for k in (1,2)])
        if f<.12: im=np.clip(im.astype('f4')*(1+1.1*(1-f/.12)),0,255).astype('u1')
        return im
def kaide():
    import mesh as M
    for j,h in enumerate((.8,1.9,3.1)):
        V,N_,T=M.rev([(0,0),(1.22,0),(1.22,h-.08),(1.14,h),(0,h)],96); put(21+j,V,N_,T,np.full(len(V),5.),np.full(len(V),.9))
def ciz_araligi(f,a,b,y):
    import subprocess
    # Bölünmüş çizimde kesim çizgisinde ayağın veya omzun bir karede sıçramasını önle.
    def oynat_kare(i):
        if i<f.N:return f.kare(i/FPS)
        if f.tr_plan is None or i>=f.cikti_N:raise ValueError('Geçersiz kapanış karesi')
        import taraftar
        return taraftar.kare(f.tr_plan,i-f.N,f.TOP-f.tr_golleri[-1][0])
    for i in range(max(0,a-14),min(f.N,a)):
        t=i/FPS
        r=next((q for q in f.tek_ if q['t']<=t<q['bit']),None)
        f._rp=bool(r)
        if r: t=r['k'][0]+(r['k'][1]-r['k'][0])*(t-r['t'])/(r['bit']-r['t'])
        if not f.rek and f.top: f.oyuncular(t)
    ol=float(os.environ.get('CRF','13')); ilk=oynat_kare(a); p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{ilk.shape[1]}x{ilk.shape[0]}','-r','30','-i','-','-c:v','libx264','-preset','veryfast','-crf',str(ol),'-pix_fmt','yuv420p','-threads','1',y+'.tmp.mp4'],stdin=subprocess.PIPE)
    for k in range(a,b): p.stdin.write((ilk if k==a else oynat_kare(k)).tobytes())
    p.stdin.close(); assert p.wait()==0; os.replace(y+'.tmp.mp4',y)
if __name__=='__main__':
    m=sys.argv[1]; f=Film(sys.argv[2])
    if m=='bilgi':
        print('S',[round(x,2) for x in f.S],'TOP',round(f.TOP,2),'N',f.N)
        for c in f.OB: print(f'{c[0][1]:.2f}-{c[-1][2]:.2f}',' '.join(w for w,_,_ in c))
    elif m=='bak':
        ts=[float(x)*f.TOP/100 if x[0]!='s' else float(x[1:]) for x in sys.argv[4:]]; o=[f.kare(x)[::2,::2] for x in ts]; n=6; o+=[o[0]*0]*((-len(o))%n); cv2.imwrite(sys.argv[3],np.concatenate([np.concatenate(o[k:k+n],1) for k in range(0,len(o),n)])[...,::-1])
    elif m=='ciz': ciz_araligi(f,int(sys.argv[3]),int(sys.argv[4]),sys.argv[5])
