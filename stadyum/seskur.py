"""Anlatim + tribun + efekt + ritim. Zamanlar Film nesnesinden gelir, goruntuyle ayni cizgi."""
import sys,json,os
from oynat import *
from scipy.signal import butter,sosfilt,resample_poly
def karistir(f,cikti):
    # Anlatımın süresi değişmez, ek planda tribün sesi devam eder.
    kare=getattr(f,'cikti_N',f.N)
    son=kare/FPS if kare>f.N else f.TOP
    R=48000; n=int(son*R)+R; mx=np.zeros((n,2),'f4'); rg=np.random.default_rng(9); tm=np.arange(n)/R
    def ek(t,x,g=1.,pan=0.):
        i=int(t*R)
        if i<0: x=x[-i:]; i=0
        x=x[:max(0,n-i)]; mx[i:i+len(x),0]+=x*g*(1-max(0,pan)); mx[i:i+len(x),1]+=x*g*(1+min(0,pan))
    tt=lambda d: np.arange(int(d*R))/R
    bp=lambda x,a,b: sosfilt(butter(2,[a,b],'band',fs=R,output='sos'),x)
    def kick(): t=tt(.5); return np.sin(2*np.pi*(48*t+(90/22)*(1-np.exp(-22*t))))*np.exp(-t*8)
    def tok(q=900): t=tt(.12); return (np.sin(2*np.pi*q*t)*.6+rg.normal(size=len(t))*.25)*np.exp(-t*55)
    def vur(): t=tt(.25); return np.sin(2*np.pi*(70*t+4*(1-np.exp(-30*t))))*np.exp(-t*20)+bp(rg.normal(size=len(t)),400,3000)*np.exp(-t*70)*.9
    def vus(d=.45): t=tt(d); return bp(rg.normal(size=len(t)),500,5000)*np.sin(np.pi*(t/d)**1.4)**2
    def gum(): t=tt(1.3); return np.sin(2*np.pi*(38*t+6*(1-np.exp(-9*t))))*np.exp(-t*3.2)+bp(rg.normal(size=len(t)),60,400)*np.exp(-t*9)*.6
    def ding(q): t=tt(.9); return (np.sin(2*np.pi*q*t)+.4*np.sin(2*np.pi*q*2.76*t)*np.exp(-t*9))*np.exp(-t*5)
    c=bp(rg.normal(size=n),180,1400); c2=bp(rg.normal(size=n),300,900)
    gol=[q['t']+q.get('sure',.6) for q in f.top if not isinstance(q.get('hedef','x'),str) and q['hedef'][1]<-.5]
    if f.v.get('tribun_v6'):
        gol=[zaman for zaman,_ in f.tr_golleri]
    env=np.full(n,.022)*(1+.18*np.sin(tm*1.7)+.12*np.sin(tm*.9+1))
    def dalga(t0,g,s): 
        nonlocal env; env=env+g*np.clip((tm-t0+.08)/.18,0,1)*np.exp(-np.clip(tm-t0-.2,0,99)/s)
    for t in gol: dalga(t,.26,2.3 if kare>f.N else 1.0)
    if f.v.get('hareket_v2'):
        # A real rise in the crowd at a goalward shot, followed by a reaction only at the goal.
        for q in f.top:
            h=q.get('hedef')
            if isinstance(h,(list,tuple)) and len(h)>1 and h[1]<-.5:
                dalga(q['t'],.11,.65)
        # Layer wider-band stadium voices over the base stereo crowd.
        c3=bp(rg.normal(size=n),420,2400)
        vocal=env*(.20+.08*np.sin(tm*5.3))
        mx[:,0]+=(c3*vocal).astype('f4'); mx[:,1]+=(np.roll(c3,420)*vocal).astype('f4')
    for q in f.dam: dalga(q['t'],.07,.7)
    env*=np.clip((son-tm)/.4,0,1); mx[:,0]+=(c*env).astype('f4'); mx[:,1]+=((c*.6+c2*.6)*env).astype('f4')
    for q in f.v.get('ahh',[]):   # kacan golde tribunun ic cekmesi + direk tinisi
        t0=f.z(*q) if isinstance(q,list) else q; u=tt(1.7); y=np.zeros(len(u))
        for h_ in range(26): f0=rg.uniform(120,330); y+=np.sign(np.sin(2*np.pi*np.cumsum(f0*(1.12-.34*u/1.7))/R+rg.uniform(0,6)))*rg.uniform(.4,1)
        y=bp(y,380,1100)/9*np.clip(u/.18,0,1)*np.exp(-np.clip(u-.5,0,9)*2.2); ek(t0+.12,y,.30); d_=tt(.8); ek(t0,(np.sin(2*np.pi*612*d_)+.6*np.sin(2*np.pi*1490*d_)+.35*np.sin(2*np.pi*2380*d_))*np.exp(-d_*9),.30)
    b=60/112; notes=f.v.get('nota',[41.2,41.2,49,36.7]); k=0; t0=0.
    while not f.v.get('muziksiz') and t0<f.TOP-.7:
        q=tt(b*.9); fr=notes[(k//8)%4]*2; x=(np.sin(2*np.pi*fr*q)+.35*np.sign(np.sin(2*np.pi*fr*q)))*np.exp(-q*4.5)*(1-np.exp(-q*200)); ek(t0,sosfilt(butter(2,420,fs=R,output='sos'),x),.075)
        if k%2==0: ek(t0,kick(),.15)
        if f.rek or t0>f.TOP*.4: h=tt(.05); ek(t0+b/2,np.diff(rg.normal(size=len(h)+1))*np.exp(-h*90),.022,.3)
        t0+=b;k+=1
    ek(.03,gum(),.40)
    for t in f.kes[1:]: ek(t-.40,vus(.42),.20)
    for q in f.kam:
        if q['t']>.3 and q['t'] not in f.kes: ek(q['t']-.22,vus(.30),.10)
    for q in f.top:
        if 'hedef' in q: ek(q['t'],vur(),.6)
        elif 'kim' in q and q['t']>.3 and q['t'] not in f.kes: ek(q['t']+.02,vur(),.5)
    for t in gol: ek(t,gum(),.6); ek(t,bp(rg.normal(size=len(tt(.33))),1500,7000)*np.exp(-tt(.33)*14),.35)
    for q in f.tus: ek(q['t']-.02,tok(1500),.28)
    for q in f.dam: ek(q['t']+.02,gum(),.32); ek(q['t']+.02,tok(500),.3)
    for q in f.kart: ek(q['t'],tok(1100),.25)
    for q in f.ciz: ek(q['t'],tok(820),.07)
    for t,i,du in f.cipd:
        if du in('dogru','aktif'): ek(t,ding(784 if du=='aktif' else 988),.055)
    if f.rek:
        for i in (1,2): ek(f.S[i]-.42,vus(.4),.20)
        for j in range(9): ek(.55+.13*j+.03*(j%3),ding(1568+140*(j%4)),.030,.6*(-1)**j)
        ek(f.S[1]+.05,vur(),.6); d=f.z(1,'@div'); ek(d-.3,vus(.35),.12)
        for j in range(3): ek(d+.02+.42*j,vur(),.35+.1*j); ek(d+.02+.42*j,ding((523,659,784)[j]),.05)
        ek(f.S[2]-.05,gum(),.35); ek(f.S[2]+.05,ding(1175),.10); ek(f.S[2]+.2,ding(1568),.09); ek(f.z(2,'@sipariş'),tok(1200),.2)
    an_=np.zeros(n,'f4')
    for i,s in enumerate(f.ses):
        if not s: continue
        x=resample_poly(s[0],R,s[1]).astype('f4'); q_=int(.01*R); x[:q_]*=np.linspace(0,1,q_); x[-q_:]*=np.linspace(1,0,q_); r=np.sqrt(np.mean(x[np.abs(x)>.02]**2)); x*=.155/r; j=int(getattr(f,'SK',f.S)[i]*R); x=x[:n-j]; an_[j:j+len(x)]+=x
    an_=sosfilt(butter(2,85,'high',fs=R,output='sos'),an_); e=np.sqrt(np.convolve(an_**2,np.ones(4800)/4800,'same')); mx*=(1-.48*np.clip(e/.06,0,1))[:,None]
    o=np.tanh((mx+an_[:,None])*1.15)[:kare*(R//FPS)]; w=wave.open(cikti,'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((np.clip(o*.93,-1,1)*32767).astype('<i2').tobytes()); w.close()
