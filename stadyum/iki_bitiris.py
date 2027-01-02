"""FUT10 • iki alternatif hücum, aynı açı. Tüm zamanlar 30 fps."""
import subprocess
from pathlib import Path
from functools import lru_cache
import cv2, numpy as np
from PIL import Image,ImageDraw,ImageFont
G=(85,255,174); GOLD=(255,207,90); WHITE=(250,252,255); DIM=(197,208,222); INK=(6,17,25)
@lru_cache(None)
def font(s,heavy=False):
    f=ImageFont.truetype(str(Path(__file__).resolve().parents[1]/'fonts'/'Montserrat.ttf'),s)
    try: f.set_variation_by_axes([850 if heavy else 690])
    except (OSError,ValueError): pass
    return f

def write(d,xy,txt,s,fg=WHITE,heavy=False,anchor='lm',width=860):
    f=font(s,heavy)
    while f.getlength(txt)>width and s>21:
        s-=1; f=font(s,heavy)
    assert f.getlength(txt)<=width
    d.text(xy,txt,fill=fg,font=f,anchor=anchor,stroke_width=0)

def sprite(img):
    a=np.array(img); return a[:,:,:3][:,:,::-1].copy(),a[:,:,3:].astype(np.float32)/255

def stamp(im,item,x,y,alpha=1):
    b,m=item;h,w=m.shape[:2];dest=im[y:y+h,x:x+w]
    assert dest.shape==b.shape
    a=m*alpha
    dest[:]=dest*(1-a)+b*a

def btn(d,x,y,b):
    if b=='L1':
        d.rounded_rectangle((x-39,y-27,x+39,y+28),11,fill=(238,246,255))
        write(d,(x,y),'L1',34,INK,True,'mm')
    elif b=='O':
        d.ellipse([x-28,y-28,x+28,y+28],outline=(255,132,118),width=9)
    elif b=='+':
        d.line([x-12,y,x+12,y],fill=DIM,width=5);d.line([x,y-12,x,y+12],fill=DIM,width=5)

@lru_cache(None)
def cap(i,n):
    im=Image.new('RGBA',(926,320));d=ImageDraw.Draw(im)
    accent=G if not i else GOLD
    a,b,c=([
    ('BİRE BİRDE','Kaleciye bak.',''),
    ('KALECİ ÖNE ÇIKTI','Aşırtmayı dene.',''),
    ('AŞIRTMA','L1’i basılı tut.','both'),
    ('AŞIRTMA','Daireyle aşırt.','both'),
    ('ÖNE ÇIKARSA','Üzerinden aşır.','both')],
    [('AYNI KOŞU','Kaleci çizgide.',''),
    ('YAKIN MESAFE','Köşeyi hedefle.',''),
    ('YERDEN ŞUT','Gücü ayarla.','one'),
    ('YERDEN ŞUT','Tekrar bas.','two'),
    ('ÇİZGİDE KALIRSA','Köşeye yerden vur.','')])[i][n]
    d.rounded_rectangle((5,30,83,37),4,fill=accent)
    write(d,(103,33),a,31,accent,True)
    write(d,(2,113),b,76,WHITE,True,width=852)
    if c:
        if c=='both':
            d.rounded_rectangle((2,187,474,281),24,fill=(8,22,31,240),outline=(79,100,107,230),width=2)
            btn(d,70,234,'L1');btn(d,143,234,'+');btn(d,212,234,'O')
            d.line((273,209,273,259),fill=(77,105,107),width=2)
            write(d,(299,236),'DAİRE',34,WHITE,True)
        else:
            for j,s in enumerate(['Güç ver','Tekrar bas']):
                active=(j==int(c=='two')); x=3+j*339
                d.rounded_rectangle((x,187,x+324,281),22,fill=(6,21,28,242 if active else 164),outline=accent if active else (74,89,95),width=3 if active else 2)
                btn(d,x+51,234,'O')
                write(d,(x+106,235),s,32,WHITE if active else DIM,active,width=194)
    return sprite(im)

@lru_cache(None)
def header(i,goal):
    im=Image.new('RGBA',(810,72));d=ImageDraw.Draw(im)
    ac=G if not i else GOLD
    d.rounded_rectangle((0,0,500,70),16,fill=(4,15,23,233))
    d.rounded_rectangle((0,0,126,70),15,fill=ac);d.rectangle((94,0,126,70),fill=ac)
    write(d,(64,35),'FUT10',30,INK,True,'mm')
    write(d,(157,35),'FC 27',28,WHITE,True)
    d.line((265,17,265,53),fill=(106,125,139),width=2)
    write(d,(288,35),'BİTİRİŞ',26,DIM)
    write(d,(468,35),str(i+1)+'/2',31,ac,True,'rm')
    if goal:
        d.rounded_rectangle((518,0,665,70),16,fill=ac)
        write(d,(591,35),'GOL',31,INK,True,'mm')
    return sprite(im)

def clip(x):return max(0,min(1,x))
def ease(x):
    x=clip(x);return x*x*(3-2*x)
W,H=1080,1920
y=np.arange(H)
shade=np.interp(y,[0,146,318,1040,1180,1300,1520,1920],[.73,.48,0,0,.3,.76,.87,.8]).astype('f4')[:,None,None]
bg=np.array([22,15,5],'f4')*shade
def overlay(raw,k):
    i=k//174; j=k%174;t=j/30
    # Pitch stays clear of the social app rail.
    a=[0,1.38,2.43,3.53,4.97] if not i else [0,1.18,2.14,3.28,4.36]
    n=max(x for x,v in enumerate(a) if v<=t)
    im=(raw*(1-shade)+bg).astype('u1')
    stamp(im,header(i,t>=[4.48,4.44][i]),74,159)
    f=ease((t-a[n])/.125) if n else 1
    stamp(im,cap(i,n),76,1235+round(17*(1-f)),.78+.22*f)
    for x in range(2):
        u=77+x*423
        cv2.rectangle(im,(u,1190),(u+404,1194),(76,83,82),-1)
        p=clip((k-174*x+1)/174)
        if p:cv2.rectangle(im,(u,1190),(u+round(404*p),1194),[G,GOLD][x][::-1],-1)
    return im
def ders(im,t,gecis,son):
    # 174 karelik iki evreyi ses kaydı zamanına ve çıktı boyuna uyarla.
    h,w=im.shape[:2]
    i=int(t>=gecis)
    oran=(t-gecis)/(son-gecis) if i else t/gecis
    kare=174*i+min(173,round(174*clip(oran)))
    kaynak=im if (w,h)==(W,H) else cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA)
    bgr=overlay(kaynak[:,:,::-1],kare)
    if (w,h)!=(W,H):
        bgr=cv2.resize(bgr,(w,h),interpolation=cv2.INTER_LINEAR)
    return np.ascontiguousarray(bgr[:,:,::-1])

def render():
    cv2.setNumThreads(1)
    v=cv2.VideoCapture('alan7.mp4')
    assert int(v.get(cv2.CAP_PROP_FRAME_COUNT))==348
    cmd='ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s 1080x1920 -r 30 -i - -i mix7.wav -map 0:v -map 1:a -c:v libx264 -threads 3 -crf 16 -preset veryfast -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -vf scale=out_color_matrix=bt709,setsar=1 -c:a aac -b:a 192k -ar 48000 -ac 2 -t 11.6 -movflags +faststart FUT10-Kaleciyi-Oku.mp4'
    p=subprocess.Popen(cmd.split(),stdin=subprocess.PIPE)
    for k in range(348):
        ok,im=v.read();assert ok and im.shape==(1920,1080,3)
        p.stdin.write(overlay(im,k).tobytes())
    p.stdin.close()
    assert p.wait()==0
if __name__=='__main__':render()
