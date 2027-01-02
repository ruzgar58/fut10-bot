"""Özel V5 denemesinde iki gerçek zaman aralığını yeni bir açıyla yeniden çiz."""
import os,subprocess,sys
from pathlib import Path
import numpy as np
import oynat as O

def ekrana(f,plan,i):
    a,k=f.mudahale[0][:2]
    if plan==0:
        t=a+(i-19)/80.
        uzak=np.array([-10.,1.24,.66-(i-19)*.025])
        aci=1.07
    else:
        t=f.kes[1]+.925+i/54.
        uzak=np.array([-2.35+(i-22)*.053,.79,-8.2])
        aci=.905
    x,z=(f.yer('b9',t)+f.yer(k,t))*.5
    hedef=np.array([x,1.36,z])
    cam=O.Kam(hedef+uzak,hedef,aci)
    top=f.topyer(t)
    oyuncular=f.oyuncular(t)
    return O.ciz(cam,oyuncular,top,f.top_donusu(t),O.Zem().out(),O.GL,
                 focus=np.linalg.norm(uzak),apert=.036,exposure=.96,
                 lc=(x,0,z),lext=25,bordt=t*.012,cosku=.46)
def tekrar(f,plan,yol,bas=0,son=45):
    f._rp=True
    f.ciz=[]
    for i in range(bas-12,bas):
        t=f.mudahale[0][0]+(i-19)/80 if not plan else f.kes[1]+.925+i/54.
        f.oyuncular(t)
    ilk=ekrana(f,plan,bas)
    h,w=ilk.shape[:2]
    with subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24',
                           '-s',f'{w}x{h}','-r','30','-i','-','-c:v','libx264','-preset',
                           'veryfast','-crf','16','-pix_fmt','yuv420p','-threads','1',
                           yol+'.tmp.mp4'],stdin=subprocess.PIPE) as p:
        for i in range(bas,son):
            p.stdin.write((ilk if i==bas else ekrana(f,plan,i)).tobytes())
        p.stdin.close()
        if p.wait(): raise RuntimeError('Tekrar çizilemedi')
    os.replace(yol+'.tmp.mp4',yol)

if __name__=='__main__':
    import cv2
    cv2.setNumThreads(1)
    f=O.Film(str(Path(__file__).parent/'onizleme'/'duello-v5-demo.json'),'/yok')
    tekrar(f,int(sys.argv[1]),sys.argv[2],*map(int,sys.argv[3:]))
