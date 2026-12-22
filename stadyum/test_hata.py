"""Kalite kapisinin kendisini dener: saglam sahneye bilerek hata sokulur, her birini yakalamali. python stadyum/test_hata.py"""
import json,os,sys,copy,tempfile
KOK=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[KOK,os.path.dirname(KOK)]
import kontrol
from oynat import Film
V=json.load(open(KOK+'/bolumler/tek-makas.json'))
def kos(ad,fn,bekle):
    v=copy.deepcopy(V); fn(v); y=tempfile.mktemp('.json'); json.dump(v,open(y,'w'),ensure_ascii=False)
    try: f=Film(y,'/yok'); h=kontrol.metin(v)+kontrol.sahne(f)+(kontrol.ekran(f) if bekle=='ust' else [])
    except Exception as e: h=[f'COKTU {type(e).__name__}: {e}']
    ok=(not h) if bekle is None else any(bekle in x for x in h); print('tamam' if ok else 'KACIRDI',ad,'->',h[:2]); return ok
def son(v): return next(b for b in v['bolumler'] if b.get('tus'))
def gol(v,fn):
    for b in v['bolumler']:
        for q in b.get('damga',[]):
            if 'GOL' in q['yazi']: fn(q)
def kacan(v):
    for b in v['bolumler']:
        for q in b['top']:
            if isinstance(q.get('hedef'),list) and q['hedef'][1]<0: q['hedef']=[9,-2.3]
T=[('saglam sahne',lambda v:None,None),
('yanlis tus',lambda v:son(v)['tus'][0].update(tuslar=['KARE']),'tuslar'),
('yanlis skor',lambda v:v['skor'].update(gol='2 - 0'),'skor'),
('erken gol yazisi',lambda v:gol(v,lambda q:q.update(t=0.1)),'top kalede degil'),
('disari giden sut',kacan,'top kalede degil'),
('yasak kelime',lambda v:v.update(aciklama='FUTBIN fiyatlari'),'yasak'),
('tekrar eden kelime',lambda v:v.update(baslik='FC 27 Makas Makas Çalımı Nasıl'),'yazim'),
('ust uste yazi',lambda v:gol(v,lambda q:q.update(y=330)),'ust')]
r=[kos(*t) for t in T]; print(f'{sum(r)}/{len(r)}'); sys.exit(not all(r))
