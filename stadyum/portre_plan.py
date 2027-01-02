"""Özel kadro için bağımsız, iki katlı 3B maç önü yayın planı."""
import math
import numpy as np
import eng,karakter,mekanik
from grafik import spr,bas,Image,ImageDraw,anton,mont

def bant(kit):
    """Alt bant yüzün altındadır, geniş maç kamerasında hiç görünmez."""
    k=karakter.KADRO[kit]
    out=Image.new('RGBA',(1080,260))
    d=ImageDraw.Draw(out)
    for y in range(260):
        d.line((0,y,1079,y),fill=(4,12,20,round(248*(1-(1-y/260.)**2))))
    renk=(72,248,198) if kit[0]=='b' else (255,130,59)
    d.rectangle((58,110,66,215),fill=renk)
    d.text((89,164),k.ad,font=anton(104),fill='white',anchor='lm')
    d.text((1010,154),k.rol,font=mont(37,800),fill=renk,anchor='rm')
    d.text((1010,205),'FUT10    /    '+kit[1:].zfill(2),font=mont(26,700),fill='white',anchor='rm')
    return out

def portre(kit,u):
    """Kadraj oyuncunun baş yüksekliği ve derinliğiyle aynı birimde hesaplanır."""
    k=karakter.KADRO[kit]
    pr=mekanik.PROFILLER[k.stil]
    s=1 if kit in ('b9','b10') else -1
    tempo=.5-.5*math.cos(u*math.pi)
    zz=21.
    yaw=s*(.25-.30*tempo)
    basaci=s*(.12*math.cos(2*math.pi*u+.2)-.04)
    fig=eng.fig(kit,'bekle',0.,zz,yaw,profil=pr,portre=True,t=2.4*u+.31*(kit in ('b11','k6')),
                bas=basaci,halka=0.,faz=.32+.73*u,an=None)
    m=eng.AG[(kit,'portre')]
    vertices=eng.YUVA[fig.mesh][1][m['head']:]
    h=float(vertices[:,1].max())*fig.scale
    # Kısa ray hareketi. Göz-topuk oranı değişmesin diye mercek sabit.
    eye=[s*(-.42+.68*tempo),h-.265,zz+2.25-.18*u]
    target=[0,h-.255,zz+.17]
    cam=eng.Kam(eye,target,.38,W=1080,H=960)
    focus=float(np.linalg.norm(np.array(eye)-np.array([0,h-.19,zz+.30])))
    im=eng.ciz(cam,[fig],exposure=.82,sat=1.03,apert=.105,focus=focus,lc=(0.,0.,zz),bordt=u*.14,cosku=.30)
    bas(im,spr(('portre-v4',kit),lambda:bant(kit)),540,830)
    return im

def karsilasma(ikili,u):
    return np.concatenate([portre(k,u) for k in ikili])

def montaj(mac,ses,planlar,ortam,cikti):
    """İki adet 126 karelik pozisyon ve iki 66 karelik eşleşme planını bağla."""
    import subprocess
    from types import SimpleNamespace
    import seskur
    intro=SimpleNamespace(TOP=2.2,N=66,v={'muziksiz':True,'hareket_v2':True},
                          top=[],dam=[],kes=[0.],kam=[],tus=[],kart=[],ciz=[],
                          cipd=[],rek=False,ses=[])
    seskur.karistir(intro,str(ortam))
    giris=[]
    for yol in [mac,ses,*planlar,ortam]:
        giris.extend(['-i',str(yol)])
    graph=(
        '[0:v]split=2[a][b];'
        '[a]trim=end_frame=126,setpts=PTS-STARTPTS[first];'
        '[b]trim=start_frame=126:end_frame=252,setpts=PTS-STARTPTS[second];'
        '[2:v][3:v]vstack=inputs=2,setsar=1[pair1];'
        '[4:v][5:v]vstack=inputs=2,setsar=1[pair2];'
        '[pair1][first][pair2][second]concat=n=4:v=1:a=0[film];'
        '[6:a]afade=t=in:d=0.02,afade=t=out:st=2.13:d=0.07,asplit=2[a1][a2];'
        '[1:a]asplit=2[x][y];'
        '[x]atrim=end_sample=201600,asetpts=N/SR/TB,afade=t=out:st=4.16:d=0.04[m1];'
        '[y]atrim=start_sample=201600:end_sample=403200,asetpts=N/SR/TB,afade=t=in:d=0.01[m2];'
        '[a1][m1][a2][m2]concat=n=4:v=0:a=1[sound]')
    subprocess.run(['ffmpeg','-y','-loglevel','error',*giris,'-filter_complex',graph,
                    '-map','[film]','-map','[sound]','-c:v','libx264','-crf','17','-preset','fast',
                    '-pix_fmt','yuv420p','-threads','4','-r','30','-c:a','aac','-b:a','160k',
                    '-movflags','+faststart',str(cikti)],check=True)

def demo(cikti):
    """Yerel örneği üretir. Yayın servisi ve metin/ses API'si çağırmaz."""
    import subprocess, tempfile, oynat, kontrol, seskur
    from pathlib import Path
    with tempfile.TemporaryDirectory() as wd:
        d=Path(wd)
        sahne=Path(__file__).parent/'onizleme'/'karakter-v4-demo.json'
        f=oynat.Film(str(sahne),str(d))
        hatalar=kontrol.senaryo(str(sahne),f)
        if hatalar: raise ValueError(hatalar)
        if f.N!=252 or f.kes!=[0.,4.2]: raise ValueError('Beklenmeyen kesme veya süre')
        eng.OLCEK=2./3.
        f.v['muziksiz']=True
        seskur.karistir(f,str(d/'mac.wav'))
        oynat.ciz_araligi(f,0,f.N,str(d/'mac.mp4'))
        planlar=[]
        for k in ('b9','k6','b10','b11'):
            planlar.append(d/(k+'.mp4'))
            with subprocess.Popen(['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo',
                    '-pixel_format','rgb24','-video_size','720x640','-framerate','30','-i','-',
                    '-c:v','libx264','-crf','14','-pix_fmt','yuv420p',str(planlar[-1])],
                    stdin=subprocess.PIPE) as p:
                for j in range(66):
                    p.stdin.write(portre(k,j/65.).tobytes())
                p.stdin.close()
                if p.wait(): raise RuntimeError('Portre videosu oluşturulamadı')
        montaj(d/'mac.mp4',d/'mac.wav',planlar,d/'ortam.wav',cikti)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('output')
    args=parser.parse_args()
    demo(args.output)
