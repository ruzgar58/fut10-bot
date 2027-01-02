"""Gerçek top konumuna dayanan, kesmelerden bağımsız gol zamanları."""
def bul(f):
    goller=[]
    for i,q in enumerate(f.top):
        hedef=q.get("hedef")
        if not isinstance(hedef,(tuple,list)) or hedef[1]>=-.265: continue
        a=q['t']
        son=a+float(q.get("sure",.6))
        if son>=f.TOP or a>=son or f.donem(son)!=f.donem(a):continue
        if i+1<len(f.top) and f.top[i+1]['t']<son-.00001: continue
        if f.topyer(a)[2]<=0 or f.topyer(son-.00001)[2]>-.265: continue
        lo,hi=a,son-.00001
        for j in range(19):
            mid=(lo+hi)/2
            if f.topyer(mid)[2]>-.265: lo=mid
            else: hi=mid
        x,y,z=f.topyer(hi)
        if abs(x)+.265>=5.87 or y+.265>=4.27 or y<.26: continue
        k=(f.sahip(max(f.donem(a),a-.001)) or {}).get('kim')
        goller.append((hi,k))
    return goller

def enerji(goller,kes,t,once):
    for zaman,_ in reversed(goller):
        if kes<=zaman<=t and t-zaman<8.: return 2.+(t-zaman)
    return min(.32,once)

# Kullanıcı içeriğine ad veya söz atfetmeyen, yalnızca yerel
# varlıklar tanımlandığında açılan reji. Her paralel işçi aynı seçimi yapar.
PLAN_KARE=(54,72,63)

def son_plan(f,atlas):
    from pathlib import Path
    import zlib
    v=f.v
    # Maç içi anlatım sahada biter. Özel tribün çekimi yalnız yönetmen seçerse açılır.
    if v.get('tribun_yakin_v6') is not True:
        return None
    if (not v.get('tribun_v6') or not f.tr_golleri or f.rek or v.get('dil','tr')!='tr'
            or v.get('bitiris_kamera') or v.get('yayin') or not atlas or not Path(atlas).is_file()):
        return None
    zaman,kim=f.tr_golleri[-1]
    if not kim or not kim.startswith('b') or not .15<=f.TOP-zaman<=2.6:
        return None
    if f.donem(f.TOP-.001)!=f.donem(zaman): return None
    if any(q['t']>zaman+.04 for q in f.top):return None
    if any(q['bit']>zaman for q in f.tek_):return None
    if not any(abs(q['t']-zaman)<.45 and (q.get('gol') or q.get('yazi','').strip().upper()=='GOL') for q in f.dam):
        return None
    sec=zlib.crc32(str(v.get('id','')).encode('utf-8'))
    plan=sec%3
    if f.N+PLAN_KARE[plan]>30*55:return None
    return plan
