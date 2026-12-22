"""Bir bolumu bastan sona uretir: python uret.py bolumler/x.json cikti.mp4 [reklam.mp4]"""
import sys,os,json,subprocess,time
KOK=os.path.dirname(os.path.abspath(__file__))
def uret(yol,cikti,reklam=None,is_=None):
    v=json.load(open(yol)); ort={**os.environ,'PANO':v.get('pano','KARAR ANI')}; tmp=cikti+'.parca'; os.makedirs(tmp,exist_ok=True)
    py=lambda *a: [sys.executable,os.path.join(KOK,'oynat.py'),*a]
    N=int(subprocess.run([sys.executable,'-c',f"import sys;sys.path.insert(0,{KOK!r});from oynat import Film;print(Film({yol!r}).N)"],env=ort,capture_output=True,text=True,check=True).stdout.split()[-1])
    subprocess.run([sys.executable,'-c',f"import sys;sys.path.insert(0,{KOK!r});from seskur import *;karistir(Film({yol!r}),{tmp+'/mix.wav'!r})"],env=ort,check=True)
    is_=is_ or os.cpu_count() or 2; ps=[]; t0=time.time()
    for k in range(is_): ps.append(subprocess.Popen(py('ciz',yol,str(N*k//is_),str(N*(k+1)//is_),f'{tmp}/p{k}.mp4'),env=ort))
    if any(p.wait() for p in ps): raise RuntimeError('cizim hatasi')
    print('cizim',round(time.time()-t0),'sn',N,'kare',flush=True); open(tmp+'/l.txt','w').write(''.join(f"file 'p{k}.mp4'\n" for k in range(is_)))
    ff=['ffmpeg','-y','-loglevel','error']; kod='-c:v libx264 -preset fast -crf 21 -maxrate 7M -bufsize 14M -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart'.split()
    a=ff+['-f','concat','-safe','0','-i',tmp+'/l.txt','-i',tmp+'/mix.wav']; ln='loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000'
    if reklam: a+=['-i',reklam,'-filter_complex',f'[1:a]{ln}[a0];[2:a]aresample=48000,aformat=channel_layouts=stereo[a1];[a0]aformat=channel_layouts=stereo[a2];[0:v][a2][2:v][a1]concat=n=2:v=1:a=1[v][a]','-map','[v]','-map','[a]']
    else: a+=['-map','0:v','-map','1:a','-af',ln,'-shortest']
    subprocess.run(a+kod+[cikti],check=True); return cikti
if __name__=='__main__': uret(*sys.argv[1:4])
