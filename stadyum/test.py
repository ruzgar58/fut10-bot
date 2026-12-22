"""Butun hazir sahneler (uc dilde), takvim, yukleme ve hata senaryolari. python stadyum/test.py [sahne]"""
import sys,os,json,glob,subprocess,datetime,tempfile
KOK=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[KOK,os.path.dirname(KOK)]
def bir(yol):
    v=json.load(open(yol)); os.environ.update(PANO=v.get('pano',''),DIL=v.get('dil','tr'))
    import yaz,kontrol; from oynat import Film; import numpy as np
    f=Film(yol,'/yok'); h=kontrol.metin(v)+kontrol.sahne(f)+kontrol.ekran(f)
    for t in np.arange(.1,f.TOP-.1,.2):
        P={}; vis=[q for q in f.iz['sahne'] if q[0]<=t+1e-6][-1][1]
        for k in vis:
            p=f.yer(k,t)
            if p is None: continue
            if np.linalg.norm(f.hiz(k,t))>11.5: h.append(f'{k} cok hizli {t:.1f}')
            P[k]=p
        K=list(P); h+=[f'{a} ile {b} ic ice {t:.1f}' for i,a in enumerate(K) for b in K[:i] if np.linalg.norm(P[a]-P[b])<.8]
        a,b=f.topyer(t),f.topyer(t+1/30)
        if f.donem(t)==f.donem(t+1/30) and np.linalg.norm(b-a)*30>95: h.append(f'top isinlaniyor {t:.1f}. sn ({np.linalg.norm(b-a)*30:.0f} birim/sn)')
    return list(dict.fromkeys(h))
if __name__=='__main__':
    if len(sys.argv)>2 and sys.argv[1]=='bir': print(json.dumps(bir(sys.argv[2]),ensure_ascii=False)); sys.exit()
    import ceviri; from concurrent.futures import ThreadPoolExecutor
    d=tempfile.mkdtemp(); L=[]
    for y in sorted(glob.glob(KOK+'/bolumler/*.json')):
        i=os.path.basename(y)[:-5]
        if i=='reklam' or (len(sys.argv)>1 and sys.argv[1] not in i): continue
        L.append((i,y))
        for dil in ('en','ar'):
            if ceviri.var(i,dil): z=f'{d}/{i}-{dil}.json'; subprocess.run([sys.executable,KOK+'/ceviri.py',i,dil,z],check=True,stdout=subprocess.DEVNULL); L.append((f'{i} [{dil}]',z))
    def kos(q):
        r=subprocess.run([sys.executable,__file__,'bir',q[1]],capture_output=True,text=True); 
        try: return q[0],json.loads(r.stdout.strip().split('\n')[-1])
        except Exception: return q[0],['COKTU: '+r.stderr.strip().split('\n')[-1][:200]]
    kotu=0
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        for a,h in ex.map(kos,L): kotu+=bool(h); print('HATA' if h else 'tamam',a,*h[:6],sep=' | ' if h else ' ',flush=True)
    print(f'{len(L)} sahne, {kotu} hatali'); sys.exit(bool(kotu))
