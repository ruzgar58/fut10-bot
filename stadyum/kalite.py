"""Editorial and choreography gates for new episodes. No network or guessed content."""
import re
import unicodedata

def sade(text):
    return unicodedata.normalize('NFKD', str(text).casefold().replace('ı','i')).encode('ascii','ignore').decode()

_KKG = re.compile(r'\b(?:kkg\w*|sbc\w*|kadro kurma gorev\w*|squad building challenge\w*)\b')
def kkg(text):
    return bool(_KKG.search(sade(text)))

def icerik(v):
    """There is no authenticated SBC reward feed in this video pipeline.
    Never infer a current reward from a search topic, model answer or card picture."""
    fields = [v.get('baslik',''),v.get('aciklama',''),*(v.get('etiketler') or [])]
    for b in v.get('bolumler',[]):
        fields.extend([b.get('metin',''),b.get('yazi','')])
        for a in ('soru','damga','secim','tus'):
            q = b.get(a,[])
            if not isinstance(q,(list,tuple)): q=[q]
            fields.extend(str(x) for x in q)
    if any(kkg(x) for x in fields):
        return ['KKG/SBC ödül iddiası doğrulanmış görev, ödül kartı ve güncel kaynak olmadan yayımlanamaz. Oyuncu/mevki uydurma; doğrulanabilir maç içi ders seç.']
    return []

def aksiyon(f):
    """Validate the actual planned actions, not merely words.
    Strict action checks apply to new AI-written choreography, not archived episodes."""
    if not f.v.get('hareket_v2') or f.v.get('reklam'):
        return []
    import numpy as np
    h=[]
    for i,q in enumerate(f.top):
        if i==0 or 'kim' not in q: continue
        p=f.top[i-1]; k=q['kim']; t=q['t']
        if 'hedef' not in p or p.get('hedef')!=k or f.donem(p['t'])!=f.donem(t): continue
        if abs(t-(p['t']+float(p.get('sure',.6))))>.13:
            h.append(f'{k}: pas varış zamanı ve ilk kontrol farklı')
        d1=min([x-.005 for x in f.kes if x>t]+[f.TOP-.005])
        son=min(t+.95,d1)
        sonraki=f.top[i+1] if i+1<len(f.top) else {}
        devam=sonraki.get('t',float('inf'))<=son and ('hedef' in sonraki or sonraki.get('calim'))
        if son-t>.55 and not devam:
            hareket=float(np.linalg.norm(f.yer(k,son)-f.yer(k,t)))
            if hareket<.55:
                h.append(f'{k}: pası aldıktan sonra {hareket:.2f} birim ilerliyor; ilk kontrol ve boş alana koşu, pas veya şut ekle')
    for k,poz in f.poz.items():
        for t,a in poz:
            if a!='hamle' or k not in f.iz: continue
            mes=[]
            for dt in (0,.12,.24,.36):
                tt=min(t+dt,f.TOP-.005)
                if f.donem(tt)!=f.donem(t): continue
                p=f.yer(k,tt); b=f.topyer(tt)
                if p is not None: mes.append(np.linalg.norm(p-b[[0,2]]))
            if mes and min(mes)>2.8:
                h.append(f'{k}: top erişim dışında, havaya müdahale etme; önce pas kanalını kapat')
    return h


def mekanik_kontrol(f):
    """A lesson claiming a technique must render its actual action, not generic shots."""
    if not f.v.get('mekanik_v3') or f.v.get('reklam'): return []
    import mekanik
    import numpy as np
    h=[]
    for q in f.top:
        if 'hedef' in q:
            st=mekanik.stil(q)
            if st not in mekanik.STILLER: h.append(f"Geçersiz vuruş stili: {st}")
            if st=='pas' and not isinstance(q['hedef'],str): h.append("Pas için gerçek alıcı oyuncu belirt")
            if st in ('plase','asirtma','sert','yerden') and isinstance(q['hedef'],str):
                h.append(f"{st}: bitiriş, pas hedefi olamaz")
    for i,b in enumerate(f.B):
        metin=sade(b.get('metin','')+' '+b.get('yazi','')+' '+' '.join(str(q.get('alt','')) for q in b.get('tus',[])))
        a,z=f.SS[i] if i else 0.,f.SS[i+1]
        q=[e for e in f.top if a-1e-6<=e['t']<z]
        stiller={mekanik.stil(e) for e in q if 'hedef' in e}
        for r,st in [(r'plase','plase'),(r'asirtma (?:sut|vur|gol|bitir)','asirtma'),(r'sert sut|guclu sut','sert'),(r'yerden sut|alcak sut','yerden')]:
            if re.search(r,metin) and st not in stiller:
                h.append(f'Bölüm {i+1}: {st} anlatılıyor fakat ayrı {st} vuruşu yok')
        if re.search(r'kontrollu (?:sprint|depar)',metin):
            if not any(e.get('surus')=='kontrollu' for e in q): h.append(f'Bölüm {i+1}: kontrollü sprint gösterilmiyor')
        if re.search(r'depar|sprint',metin) and not re.search(r'kontrollu (?:sprint|depar)',metin):
            t=np.arange(a+.10,z-.05,.10)
            v=[np.linalg.norm(f.hiz(k,x)) for x in t if (k:=(f.sahip(x) or {}).get('kim')) in f.iz]
            if not v or max(v)<4.8: h.append(f'Bölüm {i+1}: depar anlatılıyor ama hızlanma yok')
    return list(dict.fromkeys(h))
