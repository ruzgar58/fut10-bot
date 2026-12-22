from film import *
from scipy.signal import butter, sosfilt, resample_poly
R=48000; n=int(TOP*R)+R; mx=np.zeros((n,2),'f4'); rg=np.random.default_rng(9)
def ek(t,x,g=1.,pan=0.):
    i=int(t*R); 
    if i<0: x=x[-i:]; i=0
    x=x[:n-i]; mx[i:i+len(x),0]+=x*g*(1-max(0,pan)); mx[i:i+len(x),1]+=x*g*(1+min(0,pan))
def tt(d): return np.arange(int(d*R))/R
def bp(x,a,b): return sosfilt(butter(2,[a,b],'band',fs=R,output='sos'),x)
def kick(g=1): t=tt(.5); return np.sin(2*np.pi*(48*t+ (90/22)*(1-np.exp(-22*t))))*np.exp(-t*8)
def tok(f=900): t=tt(.12); return (np.sin(2*np.pi*f*t)*.6+rg.normal(size=len(t))*.25)*np.exp(-t*55)
def vur(): t=tt(.25); return np.sin(2*np.pi*(70*t+4*(1-np.exp(-30*t))))*np.exp(-t*20)+bp(rg.normal(size=len(t)),400,3000)*np.exp(-t*70)*.9
def vus(d=.45): t=tt(d); x=bp(rg.normal(size=len(t)),500,5000); return x*np.sin(np.pi*(t/d)**1.4)**2
def gum(): t=tt(1.3); return np.sin(2*np.pi*(38*t+6*(1-np.exp(-9*t))))*np.exp(-t*3.2)+bp(rg.normal(size=len(t)),60,400)*np.exp(-t*9)*.6
def ding(f): t=tt(.9); return (np.sin(2*np.pi*f*t)+.4*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*9))*np.exp(-t*5)
# tribun ugultusu
c=bp(rg.normal(size=n),180,1400); c2=bp(rg.normal(size=n),300,900); tm=np.arange(n)/R
gol=[k/FPS for k in range(N)]; a6=S2[6]-.12; td=an(6,"Daire'yle")-a6+.35; tg=a6+max(td+.55,an(6,'Gol!')-a6+.05); td+=a6
g=np.interp(tm,[0,S[1],S[2]+D[2],S[3]-.4,S[5],S[6],tg-.05,tg+.15,tg+1.6,S[7]+1,S[8],TOP-.4,TOP],[.030,.020,.010,.012,.020,.034,.05,.30,.20,.05,.025,.02,0])*(1+.18*np.sin(tm*1.7)+.12*np.sin(tm*.9+1))
mx[:,0]+=(c*g).astype('f4');mx[:,1]+=((c*.6+c2*.6)*g).astype('f4')
for f in (392,466,523,587,622):   # tezahurat dokusu
    i=(tm>tg)&(tm<tg+2.4); t=tm[i]-tg; v=np.sin(2*np.pi*f*t+3*np.sin(2*np.pi*5*t+f))*np.sin(np.pi*np.clip(t/2.4,0,1))**.6*.010; mx[i]+=v[:,None]
# muzik: alcak bas nabzi, 112 bpm
b=60/112; notes=[41.2,41.2,49,36.7]; k=0; t0=0
while t0<TOP-.8:
    sus=S[2]+D[2]+.1<t0<S[3]-.2
    if not sus:
        q=tt(b*.9); f=notes[(k//8)%4]*2; x=(np.sin(2*np.pi*f*q)+.35*np.sign(np.sin(2*np.pi*f*q)))*np.exp(-q*4.5)*(1-np.exp(-q*200)); x=sosfilt(butter(2,420,fs=R,output='sos'),x)
        ek(t0,x,.075); 
        if t0>S[5]-.1 and k%2==0: ek(t0,kick(),.17)
        elif k%4==0: ek(t0,kick(),.12)
        if t0>S[5]-.1: h=tt(.05); y=np.diff(rg.normal(size=len(h)+1))*np.exp(-h*90); ek(t0+b/2,y,.022,.3)
    t0+=b;k+=1
# efektler
ek(.05,gum(),.42); ek(S[1]-.45,vus(.6),.16)
for x in (TA,TB,TC): ek(x-.02,tok(1100),.22)
t0=S[2]+D[2]+.15
for j in range(3): ek(t0+j,kick(),.55); ek(t0+j,ding(880 if j<2 else 1320),.10); ek(t0+j+.5,tok(700),.12); ek(t0+j+.28,kick(),.28)
for i in (3,4,5,7,8): ek(S2[i]-.42,vus(.42),.20)
a=S2[3]-.12;T=S2[4]-S2[3]; ek(a+.32*T,vur(),.6); ek(a+.32*T+.42,vur(),.7); ek(a+.32*T+.44,gum(),.3)
a=S2[4]-.12;T=S2[5]-S2[4]; ek(a,vur(),.55); ek(a+.8*T,vur(),.45); ek(a+.8*T+.03,gum(),.22)
for j,f in enumerate((659,784,988)): ek(S2[5]-.1+j*.07,ding(f),.10)
for key,i in(("R2'ye",5),("Üçgen'e",6),("Daire'yle",6)): ek(an(i,key)-.03,tok(1500),.30)
ek(an(6,"Üçgen'e")+.18,vur(),.6); ek(td,vur(),.9); ek(td-.3,vus(.5),.16); ek(tg,gum(),.6); ek(tg,bp(rg.normal(size=R//3),1500,7000)*np.exp(-tt(1/3)[:R//3]*14),.35)
for w,i in(('önce',7),('sonra',7),('Sen',7),('coin,',8),('WL',8),('div',8)): ek(an(i,w)-.02,tok(1200),.18)
ek(S[8]-.05,ding(1175),.12); ek(S[8]+.1,ding(1568),.10)
# anlatim
an_=np.zeros(n,'f4')
for i,s in enumerate(SES):
    if not s: continue
    x=resample_poly(s[0],R,s[1]).astype('f4'); r=np.sqrt(np.mean(x[np.abs(x)>.02]**2)); x*=.155/r; j=int(S[i]*R); an_[j:j+len(x)]+=x
an_=sosfilt(butter(2,85,'high',fs=R,output='sos'),an_)
e=np.sqrt(np.convolve(an_**2,np.ones(4800)/4800,'same')); du=1-.48*np.clip(e/.06,0,1); mx*=du[:,None]
o=mx+an_[:,None]; o=np.tanh(o*1.15)/1.0; o=o[:int(TOP*R)]
w=wave.open('mix.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(R);w.writeframes((np.clip(o*.93,-1,1)*32767).astype('<i2').tobytes());w.close(); print('ses',TOP,np.abs(o).max())
