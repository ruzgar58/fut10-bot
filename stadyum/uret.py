"""Bir bolumu bastan sona uretir: python uret.py bolumler/x.json cikti.mp4 [reklam.mp4]"""
import sys,os,json,subprocess,time
KOK=os.path.dirname(os.path.abspath(__file__))
SON_SENKRON={}

def miks_filtresi(kare):
    """30 fps zaman tabanında kare başına 1600 örnek. Loudnorm gecikmesini sıfırla."""
    if kare<=0: raise ValueError("Boş zaman çizgisi")
    return (f'loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000,'
            f'apad=whole_len={kare*1600},atrim=end_sample={kare*1600},asetpts=N/SR/TB')

def uret(yol,cikti,reklam=None,is_=None):
    v=json.load(open(yol)); ort={**os.environ,'PANO':v.get('pano','KARAR ANI'),'DIL':v.get('dil','tr')}; tmp=cikti+'.parca'; os.makedirs(tmp,exist_ok=True)
    py=lambda *a: [sys.executable,os.path.join(KOK,'oynat.py'),*a]
    N=int(subprocess.run([sys.executable,'-c',f"import sys;sys.path.insert(0,{KOK!r});from oynat import Film;print(Film({yol!r}).cikti_N)"],env=ort,capture_output=True,text=True,check=True).stdout.split()[-1])
    subprocess.run([sys.executable,'-c',f"import sys;sys.path.insert(0,{KOK!r});from seskur import *;karistir(Film({yol!r}),{tmp+'/mix.wav'!r})"],env=ort,check=True)
    is_=is_ or os.cpu_count() or 2; ps=[]; t0=time.time()
    for k in range(is_): ps.append(subprocess.Popen(py('ciz',yol,str(N*k//is_),str(N*(k+1)//is_),f'{tmp}/p{k}.mp4'),env=ort))
    # Önce bütün işçilerin bitmesini bekle. Bellek baskısı yüzünden kesilen
    # parçaları tek tek ve yalnızca bir kez yeniden üret.
    eksik = [p for p in ps if p.wait()]
    for p in eksik:
        print('Yeniden çizilen kare aralığı', p.args[-3:-1], flush=True)
        subprocess.run(p.args,env=ort,check=True)
    print('cizim',round(time.time()-t0),'sn',N,'kare',flush=True); open(tmp+'/l.txt','w').write(''.join(f"file 'p{k}.mp4'\n" for k in range(is_)))
    ff=['ffmpeg','-y','-loglevel','error']; kod='-c:v libx264 -preset medium -crf 17 -maxrate 45M -bufsize 90M -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart'.split()
    a=ff+['-f','concat','-safe','0','-i',tmp+'/l.txt','-i',tmp+'/mix.wav']; ln=miks_filtresi(N)
    if reklam: a+=['-i',reklam,'-filter_complex',f'[1:a]{ln}[a0];[2:v]scale=1440:2560:flags=lanczos,setsar=1,fps=30,format=yuv420p[rv];[0:v]setsar=1[av];[2:a]aresample=48000,aformat=channel_layouts=stereo[a1];[a0]aformat=channel_layouts=stereo[a2];[av][a2][rv][a1]concat=n=2:v=1:a=1[v][a]','-map','[v]','-map','[a]']
    else: a+=['-map','0:v','-map','1:a','-af',ln]
    subprocess.run(a+kod+[cikti],check=True); senkron(yol,cikti); return cikti
def senkron(yol,cikti):
    """bitmis videodaki konusmayi goruntunun zaman cizgisiyle karsilastirir; kayma varsa video verilmez"""
    import numpy as np; sys.path.insert(0,KOK); from oynat import Film; from scipy.signal import resample_poly,correlate
    SON_SENKRON.clear()
    f=Film(yol); R=16000; v=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',cikti,'-ac','1','-ar',str(R),'-f','s16le','-'],capture_output=True,check=True).stdout,'<i2').astype('f4')/32768; K=[]
    for i,s in enumerate(f.ses):
        if not s or not len(s[0]) or np.max(np.abs(s[0]))<.02:
            raise RuntimeError(f'ses kontrolu: {i+1}. cümle eksik veya sessiz')
        x=resample_poly(s[0],R,s[1])
        a=int(f.S[i]*R); o=min(a,4800); w=v[a-o:a+len(x)+4800]
        if len(w)<len(x):
            raise RuntimeError('ses kontrolu: anlatım yarıda kesilmiş')
        c=correlate(w,x,'valid',method='fft')
        j=int(np.argmax(c))
        guc=float(np.linalg.norm(w[j:j+len(x)]) * np.linalg.norm(x))
        if guc<=1e-8 or not np.isfinite(guc) or c[j]/guc<.25:
            raise RuntimeError(f'ses kontrolu: {i+1}. cümle son dosyada doğrulanamadı')
        K.append(round(float(j-o)/R*1000,1))
    g=[float(subprocess.run(['ffprobe','-v','error','-select_streams',k,'-show_entries','stream=duration','-of','csv=p=0',cikti],capture_output=True,text=True).stdout.strip().strip(',')) for k in ('v','a')]
    print('ses kaymasi (ms)',K,'goruntu/ses suresi',g,flush=True)
    if not K or max(map(abs,K))>33.4 or abs(g[0]-g[1])>.045: raise RuntimeError(f'ses kaymasi bulundu: {K} {g}')
    SON_SENKRON.update(ses_ms=max(map(abs,K)),sure=round(g[0],3))
    return dict(SON_SENKRON)
if __name__=='__main__': uret(*sys.argv[1:4])
