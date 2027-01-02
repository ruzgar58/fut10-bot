"""V5: kazanan ayağa temas ve omuz omuza koşu. Zaman çizgisi mutlak saniye."""
import math
import numpy as np

def yum(u):
    u=max(0.,min(1.,u))
    return u*u*(3-2*u)

def yon(a,b,w):
    return a+((b-a+math.pi)%(2*math.pi)-math.pi)*w

def hazirla(f):
    # Her dürtme önceki taşıyıcıdan yeni taşıyıcıya top devridir.
    etkiler=[]
    for i,q in enumerate(f.top):
        if not q.get('kazan'): continue
        a=q['t']
        once=f.top[i-1] if i else {}
        k,eski=q.get('kim'),once.get('kim')
        if not k or not eski or k[0]==eski[0] or q['kazan']!='ayak':
            raise ValueError('Müdahale iki rakip gerektirir')
        if a-once['t']<.46 or (i+1<len(f.top) and f.top[i+1]['t']-a<.52):
            raise ValueError('Müdahale başka bir temasla çakışıyor')
        if a+.52>f.TOP or f.donem(a-.46)!=f.donem(a+.52):
            raise ValueError('Müdahale sahne sınırında')
        if q.get('ayak','sag') not in ('sag','sol'):
            raise ValueError('Müdahale ayağı belirsiz')
        if f.donem(once['t'])!=f.donem(a) or once.get('calim'):
            raise ValueError('Müdahale için aynı planda serbest sürüş gerekli')
        sol=q.get('ayak','sag')=='sol'
        poz='ayak_mudahale_sol' if sol else 'ayak_mudahale'
        aci=float(q.get('aci',0.))
        if not math.isfinite(aci): raise ValueError('Müdahale yönü belirsiz')
        temas=f.kemik_temasi(k,a,poz,.48,sol,aci)
        if np.linalg.norm(f.ayak(eski,a)[[0,2]]-temas)>1.25:
            raise ValueError('Savunmanın ayağı topa erişmiyor')
        if any(np.linalg.norm(f.yer(k,a+dt)-f.yer(k,a))>.055 for dt in np.linspace(-.32,.32,21)):
            raise ValueError('Destek ayağı kayıyor')
        etkiler.append((a,k,eski,poz,aci,np.array([temas[0],.30,temas[1]])))
    return etkiler

def top(f,t):
    for a,k,eski,poz,aci,v in f.mudahale:
        dt=t-a
        if -.25<=dt<=0.:
            u=1.+dt/.25
            # Gelen top, savunanın kramponuna kadar yuvarlanır.
            ilk=f.ayak(eski,a-.25)
            return ilk+(v-ilk)*(u+.08*u*(1-u))
        if 0<dt<.48:
            # Top ayak içiyle yumuşatılır. İlk anda ileri sekmez.
            # Geri çekilen kramponla taşınır, ardından sürüşe karışır.
            faz=min(1.,.48+dt/.80)
            xy=f.kemik_temasi(k,t,poz,faz,poz.endswith('_sol'),aci)
            taban=np.array([xy[0],.30,xy[1]])
            return taban+(f.ayak(k,t)-taban)*yum((dt-.21)/.27)
    return None

def poz_ver(f,k,t,yaw,ad,faz,ro):
    for a,defans,eski,poz,aci,_ in f.mudahale:
        if defans!=k: continue
        u=.48+(t-a)/.80
        if -.25<u<1.25:
            w=yum((u+.25)*4)*yum((1.25-u)*4)
            if 0<=u<=1: ad,faz=poz,u
            yaw=yon(yaw,aci,w)
            ro*=1.-w
    return yaw,ad,faz,ro

def _baski(f,k,t,vis,yaw):
    e=f.sahip(t) or {}
    top=e.get('kim')
    if not top or top not in vis or ('gk' in k) or (top!=k and k[0]==top[0]): return 0.
    p=f.yer(k,t)
    r=np.array([math.cos(yaw),-math.sin(yaw)])
    ileri=np.array([math.sin(yaw),math.cos(yaw)])
    en=0.
    for rakip in vis:
        if rakip[0]==k[0] or 'gk' in rakip or (k!=top and rakip!=top): continue
        d=p-f.yer(rakip,t)
        if d@d>1.38**2: continue
        yanal=float(d@r)
        temas=yum((1.38-math.sqrt(d@d))/.52)*yum((.94-abs(d@ileri))/.60)
        if abs(en)<temas: en=math.copysign(temas,yanal)
    return en

def omuz(f,k,t,vis,yaw,ad):
    if ad not in ('kos','sur_v3','depar_top','kontrollu','dur','yuru'):return 0.
    bas=f.donem(t)
    # Önce darbe, sonra daha küçük ters yönlü toparlanma. Kesmeden taşma yok.
    def it(offset):
        return _baski(f,k,t-offset,vis,yaw) if t-offset>=bas else 0.
    yuk=(.30*it(0.)+.46*it(.06)+.24*it(.12)-.30*it(.28))
    return max(-1.,min(1.,yuk*1.16/f.profil(k).kontrol))
