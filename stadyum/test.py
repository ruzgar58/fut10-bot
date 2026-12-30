"""Butun hazir sahneler (uc dilde), takvim, yukleme ve hata senaryolari. python stadyum/test.py [sahne]"""
import sys,os,json,glob,subprocess,tempfile
KOK=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[KOK,os.path.dirname(KOK)]
def bir(yol):
    with open(yol, encoding="utf-8") as dosya:
        v = json.load(dosya)
    os.environ.update(PANO=v.get('pano',''), DIL=v.get('dil','tr'))
    import kontrol
    from oynat import Film
    return kontrol.senaryo(yol, Film(yol, '/yok'))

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
        r=subprocess.run([sys.executable,__file__,'bir',q[1]],capture_output=True,text=True)
        if r.returncode:
            return q[0], [f'Çıkış {r.returncode}: {r.stderr.strip()[-220:]}']
        try: return q[0],json.loads(r.stdout.strip().split('\n')[-1])
        except Exception: return q[0],['COKTU: '+r.stderr.strip().split('\n')[-1][:200]]
    kotu=0
    with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as ex:
        for a,h in ex.map(kos,L): kotu+=bool(h); print('HATA' if h else 'tamam',a,*h[:6],sep=' | ' if h else ' ',flush=True)
    print(f'{len(L)} sahne, {kotu} hatali'); sys.exit(bool(kotu))
