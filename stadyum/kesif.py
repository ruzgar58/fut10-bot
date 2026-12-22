"""Konu bulucu: ayni oyunu anlatan kanallarin son videolarini YouTube'un acik RSS akisindan okur, her videoyu KENDI kanalinin
ortancasiyla kiyaslar ve su an yukselen konulari siralar. Yalniz konu fikri alinir; baslik, metin, goruntu kopyalanmaz."""
import re,html,json,os,sys,datetime
KOK=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[KOK,os.path.dirname(KOK)]
import fut10 as F
KANAL=['BallerEAFC','StarsFutball','DoktorFUT','monixfc','UrTactiq2','WottsyLive','AC_RedLac','levideweerd_','FCTutorial_7','Amir_shade-fc']
# macta uygulanabilir konular; paket acma, kart fiyati, sizinti, cekilis istenmiyor
IYI=r'skill|dribbl|tutorial|how to|nasıl|penalt|free ?kick|frikik|corner|korner|finess|plase|shot|shoot|şut|pass|pas\b|defen|savunma|tackl|cross|orta|goal|gol\b|tactic|taktik|formation|diziliş|custom|jockey|keeper|kaleci|trick|tip|run|koşu|press|build|kick ?off|çalım|مهار|تسديد|ركل|كيف|دفاع|تكتيك|مراوغ'
KOTU=r'pack|paket|leak|sızıntı|sbc|icon pick|giveaway|çekiliş|coins?\b|jeton|invest|price|fiyat|promo|reaction|tots|toty|totw|évolution|evolution|fifa ?1\d|fc ?2[456]'
def kimlik(h,kayit):
    if kayit.get(h): return kayit[h]
    t=F.requests.get('https://www.youtube.com/@'+h,timeout=30,headers={'Accept-Language':'en','Cookie':'SOCS=CAI'}).text
    m=re.search(r'rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"|"externalId":"(UC[\w-]{22})"',t)
    if m: kayit[h]=m.group(1) or m.group(2)
    return kayit.get(h)
def coz(t,kanal,simdi):
    L=[]
    for e in t.split('<entry>')[1:]:
        b,n,z,i=(re.search(r,e) for r in (r'<title>(.*?)</title>',r'statistics views="(\d+)"',r'<published>(.*?)</published>',r'<yt:videoId>(.+?)<'))
        if b and n and z and i: L.append({'kanal':kanal,'baslik':html.unescape(b.group(1)),'izl':int(n.group(1)),'gun':max(.5,(simdi-datetime.datetime.fromisoformat(z.group(1))).total_seconds()/86400),'id':i.group(1)})
    return L
def puanla(L):
    """kat: video, ayni kanalin gunluk izlenme ortancasinin kac kati. Yeni ve buyuk olan one gecer"""
    o=[]
    for k in {q['kanal'] for q in L}:
        K=[q for q in L if q['kanal']==k]
        if len(K)<5: continue
        for q in K: q['hiz']=q['izl']/(q['gun']+1)**.6     # izlenme zamanla yavaslar
        m=sorted(q['hiz'] for q in K)[len(K)//2] or 1
        for q in K: q['kat']=round(q['hiz']/m,1)
        o+=[q for q in K if q['kat']>=1.4 and q['gun']<=45 and q['izl']>=1500 and re.search(IYI,q['baslik'],re.I) and not re.search(KOTU,q['baslik'],re.I)]
    g=set(); s=[]
    for q in sorted(o,key=lambda q:-q['kat']):
        if q['id'] not in g: g.add(q['id']); s.append(q)
    return s
def tara(kayit=None):
    kayit=kayit if kayit is not None else {}; L=[]; simdi=datetime.datetime.now(datetime.timezone.utc)
    for h in KANAL:
        try:
            i=kimlik(h,kayit)
            if not i: print('kesif: kimlik yok',h); continue
            r=F.requests.get('https://www.youtube.com/feeds/videos.xml',params={'channel_id':i},timeout=30); L+=coz(r.text,h,simdi)
        except Exception as e: print('kesif:',h,str(e)[:100])
    s=puanla(L); print('kesif:',len(L),'video,',len(s),'yukselen'); return s
def ek_not(L,n=10):
    if not L: return ''
    return '\nSU AN COK IZLENEN KONULAR (baska kanallarda, kendi ortalamalarinin kac kati izlendigi):\n'+'\n'.join(f"- {q['baslik'][:90]} ({q['kat']} kat, {q['gun']:.0f} gunluk)" for q in L[:n])+'\nBugunku ture uyan biri varsa KONUYU ondan sec (yoksa yukaridaki gorevle devam et). Yalniz konu fikridir: basligi, cumleleri kopyalama; bilgiyi ve tuslari kendin baska kaynaktan dogrula.\n'
def rapor(L,n=8): return 'Su an yukselen konular (kanalin kendi ortalamasina gore):\n\n'+'\n'.join(f"{i+1}. {q['baslik'][:70]}\n   {q['kat']} kat, {q['izl']:,} izlenme, {q['gun']:.0f} gunluk".replace(',','.',0) for i,q in enumerate(L[:n]))+'\n\nBirini istersen: ozel <konu>' if L else 'Su an one cikan yeni konu bulamadim.'
