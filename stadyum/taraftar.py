"""Saha kamerasından bağımsız, zaman tabanlı tribün planları. 30 kare/sn."""
from functools import lru_cache
from math import sin,cos,pi
import os
import cv2
import numpy as np
import eng as E
import insan as I
import atki, gozluk, susleme
from karakter import gec, ifade

# Dört kurmaca taraftarın yerel doku yerleşimi. Portreler depoya konmaz.
YUZ=(('b11',325,277,76,365,456,591,5), ('b9',950,264,74,350,449,604,6),
     ('b10',326,880,83,960,1062,1213,631), ('b11',958,895,81,971,1068,1216,635))
from gol_anlari import PLAN_KARE as SURE
FPS=30

@lru_cache(maxsize=1)
def hazirla():
    yol=os.getenv('FUT10_TRIBUN_ATLASI','')
    atlas=cv2.imread(yol) if os.path.isfile(yol) else None
    if atlas is None or atlas.shape[:2]!=(1254,1254):
        raise ValueError('Taraftar yakın çekimi için özel 1254x1254 FUT10_TRIBUN_ATLASI gerekli')
    renk=cv2.cvtColor(atlas,cv2.COLOR_BGR2RGBA)
    E.L.set_doku(59,1254,1254,renk.ctypes.data,None,0,0)
    E.L.set_face.argtypes=[E.C.c_int,E.C.c_void_p,E.C.c_int,E.C.c_int]
    atki.bagla()
    return renk

@lru_cache(maxsize=4)
def ag(i):
    hazirla()
    kit,cx,eye,dx,nose,mouth,chin,top=YUZ[i]
    govde=E.kisi(kit)
    h,g=I.KISI[kit][:2]
    d=E.DK[kit][0]
    m=I.ag(h,g,d.shape[1]//d.shape[0])
    n=len(I.Z[f'g{g}_V'])
    m['head']=n
    m['d']=govde['d']
    V=m['V']
    x,y,z=(V[n:]*100.).T
    u=cx+np.clip(x,-7.,7.)*dx/3.27
    v=np.interp(y,[155,160.95,164.2,168.32,179.8],[chin,mouth,nose,eye,top+6])
    alpha=gec(2.8,7.8,z)*gec(7.8,5.95,abs(x))*gec(154.,156.,y)
    pole=gec(172.,178.,y)
    u=u*(1.-pole)+(cx+10*x)*pole
    alpha=np.maximum(alpha,gec(171,175,y)*gec(-5,4,z))
    m['face']=np.zeros((len(V),3),'f4')
    m['face'][:n]=V[:n]
    m['face'][n:]=np.column_stack((u/1254,v/1254,alpha))
    m['A']=np.ones(len(V),'f4')
    lids=gec(8,10,z)*np.exp(-((abs(x)-3.24)/1.55)**4)
    m['kas']=np.column_stack(((168.32-y)*lids*np.exp(-((y-168.32)/1.15)**2),
        .27*lids*np.exp(-((y-170.)/.95)**2),-.61*gec(154.,158.,y)*gec(161.9,159.7,y)*gec(6.,11.,z))).astype('f4')*.01
    # Çeneyi ve gövdeyi ayrı biçimlendir. Kol ve el erişimini değiştirme.
    V[n:,0]*=1.+(-.13,.04,.08,-.04)[i]*np.exp(-((y-159.)/4.)**2)
    V[:n,0]*=1.+(-.17,.02,.06,-.1)[i]*gec(.33,.16,abs(V[:n,0]))*gec(1.59,1.41,V[:n,1])
    p,nrm=np.empty_like(V),np.empty_like(m['N'])
    k=70+i
    E.L.set_mesh(k,len(V),len(m['T']),p.ctypes.data,nrm.ctypes.data,
        m['A'].ctypes.data,m['A'].ctypes.data,m['T'].ctypes.data)
    E.L.set_uv(k,m['UV'].ctypes.data,.8)
    E.L.set_face(k,m['face'].ctypes.data,n,m['d']-1)
    return m,p,nrm

def hareket(i,plan,t):
    """Kişinin omuzundan başlayarak eli çöz. Atkının iki ucu bileklerden gelir."""
    u=t*FPS/(SURE[plan]-1)
    sag=1 if i%2 else -1
    sc=(1.56,1.65,1.62,1.53)[i]
    faz=(11.2,10.9,8.6,9.3)[i]*t+(0,.55,.2,1.1)[i]
    yukari=.5-.5*cos(faz)
    bak=gec(.03,.46,t)*(1.-gec(.62,1.12,t))
    ac=gec(.04,1.17,t) if plan==2 else 0.
    x=sag*((.323 if plan==0 else .43 if plan==1 else .404)-.045*bak)+.023*sin(faz*.54)
    y=1.+(1.62-sc)*1.1+(.13,.068,.042)[plan]*yukari
    z=-7.9+(.04,-.055,.015,-.04)[i]+.034*cos(faz*.53)
    M=E.rot(-sag*(.09+.06*bak),.02,-sag*.035*bak)
    inclina=.075*sin(faz*.72)
    yaw=-sag*(.33*bak+.05*sin(6*t+i))
    if i==2:
        yaw=.21*sin(6.8*t)
        inclina=.235*sin(7.8*t)+.075
    if plan==2: yaw=-sag*.08*sin(4.6*t)
    # Kısa, sözsüz bir şaka. Seyirci ellerini indirip bir an gardını alır,
    # diğer seyirci ona döner. Pozu bırakınca kutlamaya devam ederler.
    gard=gec(.31,.72,t)*(1.-gec(1.42,1.84,t)) if i==2 else 0.
    hamle=gec(.80,.98,t)*(1.-gec(1.13,1.34,t)) if i==2 else 0.
    if i==2:
        inclina=(1.-gard)*inclina-.048*gard
        yaw=(1.-gard)*yaw+.15*gard
        M=E.rot(.09-.12*gard-.11*hamle,.065*gard,.05*gard)
        x+=.112*gard
        y-=.078*gard
        z+=.056*hamle
    elif i==3:
        yaw-=.43*gec(.51,.93,t)*(1-gec(1.47,1.89,t))
    D,R=I.poz('gol_alkis' if i==3 else 'bekle',u,0.)
    D=I.orto(D)
    D[5]=E.rot(yaw,-.06+.09*cos(faz)+(.07 if i==2 else 0.),inclina)
    if i==2:D[5]=E.rot(yaw,(1-gard)*(-.06+.09*cos(faz))+.135*gard,inclina)
    D[4]=E.rot(yaw*.35,-.02,inclina*.45)
    P=I.fk(D,R)
    for k,s in ((7,1),(11,-1)):
        if i==3:continue
        if s==sag and plan==2:
            off=[s*(-.20+.235*ac),-.226+.105*ac+.024*sin(faz),.29+.093*ac]
            dedos=[-.19*s,.91,-.39]
            avuc=[s,0,.45]
            dirsek=[s,-1,-.45]
        elif i==2 or s==sag:
            suret=.8 if i==2 else 1.
            pump=.5+.5*sin(faz+s*(1.2 if i==2 else .1))
            off=[s*((.066 if i==2 and s>0 else .195)+.075*cos(faz*.65)),.175+.29*pump*suret,.19+.095*cos(faz)]
            dedos=[s*.42*sin(14*t+s),1.,.15]
            avuc=[s*.2,0.,-1.]
            dirsek=[s,-.44,-.42]
            if i==2 and s>0:
                off=[.044+.040*cos(faz),.32+.10*pump,.27]
                dirsek=[.25,-.55,.88]
        else:
            # Eşinin omzuna doğru, gövdenin gerisinden uzan.
            off=[s*.38,.045+.043*cos(faz),-.195 if i==1 else -.24]
            dedos=[s,-.32,.55]
            avuc=[s*.25,1.,.05]
            dirsek=[s,.2,-1.]
        if gard>0:
            # Açık avuç öne, arka el göğüs hizasına. Hiçbir kişiye temas yok.
            if s>0:
                hedef=[.005+.056*hamle,.008+.02*hamle,.32+.192*hamle]
                parmak=[.08,.98,.09]; normal=[.40,0.,-.88]; kutup=[.51,-1.,-.08]
            else:
                hedef=[.17,-.128,.235]
                parmak=[.93,.39,.12]; normal=[-.14,.11,.96]; kutup=[-.89,-.52,-.17]
            off=(1.-gard)*np.asarray(off)+gard*np.asarray(hedef)
            # Birbirine zıt avuç normallerini doğrusal karıştırmak bileği çevirir.
            # İki el çerçevesi arasındaki en kısa dönüşü kullan.
            a0=I.cer(np.asarray(dedos),np.asarray(avuc))
            a1=I.cer(np.asarray(parmak),np.asarray(normal))
            om=I.Rotation.from_matrix(a1@a0.T).as_rotvec()
            el=I.rv(gard*om)@a0
            dedos,avuc=el[:,2],el[:,0]
            dirsek=(1.-gard)*np.asarray(dirsek)+gard*np.asarray(kutup)
        I._jest_kol(D,P,k,s,P[k]+np.array(off),np.array(dirsek,float),np.array(dedos,float),np.array(avuc,float))
    D=I.orto(D); P=I.fk(D,R)
    pos=np.array([x,y,z])
    mat=np.ascontiguousarray(np.concatenate([D,(P-np.einsum('kij,kj->ki',D,I.BP))[:,:,None]],axis=2),'f4')
    h=9 if sag>0 else 13
    el=pos+sc*M@(P[h]+D[h]@np.array([.57*sag,-.805,.17])*.073)
    burun=pos+sc*M@(P[5]+D[5]@(np.array([0.,1.683,.143])-I.BP[5]))
    return mat,pos,M,sc,el,burun,M@D[5]

def kisi(i,plan,t):
    mat,pos,M,sc,el,burun,yon=hareket(i,plan,t)
    m,p,nrm=ag(i)
    v=ifade(m,t*1.6+i*.41)
    E.L.derile(len(v),v.ctypes.data,m['N'].ctypes.data,m['I'].ctypes.data,m['W'].ctypes.data,
               mat.ctypes.data,p.ctypes.data,nrm.ctypes.data)
    j=E.Inst();j.mesh=70+i;j.doku=m['d'];j.kes=m['kes'];j.num=-6-i
    j.pal[:]=E.KIT[YUZ[i][0]][0];j.pos[:]=pos;j.M[:]=M.ravel();j.scale=sc
    obj=[j]
    if i==2:obj.extend(gozluk.ciz(burun,yon,sc))
    return obj,el

def kare(plan,i,yas=None):
    if plan not in (0,1,2) or i<0 or i>=SURE[plan]:raise ValueError('Tribün planı dışında')
    hazirla()
    t=i/FPS; u=i/(SURE[plan]-1)
    tk=2.817+(sum(SURE[:plan])+i)/FPS if yas is None else yas+i/FPS
    nesne=[];eller=[]
    for j in ((2,3) if plan==1 else (0,1)):
        fig,el=kisi(j,plan,t)
        nesne.extend(fig);eller.append(el)
    if plan==2:nesne.extend(atki.ciz(*eller,t,gec(.04,1.17,t)))
    for n,kit in enumerate(('b7','k4','b10','b9','b11','b7')):
        nesne.append(E.fig(kit,'sevinc' if n%2 else 'gol_alkis',
             (n-2.5)*1.18,-9.43,.15*sin(1.5*tk+n),y=1.91+.06*sin(tk*9+n),halka=0.,
             faz=(.33+.23*sin(7.*tk+n)) if n%2 else min(1.,.81*u+.03*n),sc=1.54+.08*cos(n)))
        nesne[-1].num=-10-n
    for n,kit in enumerate(('b7','k5')):
        nesne.append(E.fig(kit,'gol_alkis',(n*2-1)*1.24,-8.25,(1-2*n)*.32,
                     y=1.13+.045*sin(tk*8+n),halka=0.,faz=u*.86+.08*n))
        nesne[-1].num=-13-n

    nesne.extend(susleme.ciz(tk))
    zoom=gec(0.,1.,u)
    foc=(3.56,3.51,3.41)[plan]
    eye=[.21*sin(t*2.6),3.32+.04*cos(6*t),(-3.25,-3.16,-2.86)[plan]-(.24 if plan<2 else .03)*zoom]
    target=[-.02+.026*sin(3*t),foc+.028*sin(7*t),-7.76]
    if plan==1:
        odak=gec(.31,.89,t)*(1.-gec(1.27,1.97,t))
        target[0]-=.071*odak
        eye[2]-=.285*odak
    kam=E.Kam(eye,target,(.525,.611,.793)[plan],roll=.009*sin(5.3*t))
    rgb=E.ciz(kam,nesne,focus=np.linalg.norm(kam.t-kam.e),apert=.116,exposure=.96,
        sat=1.03,lc=(0,0,-7),lext=10,bordt=tk*.012,cosku=2.+tk)
    return rgb
