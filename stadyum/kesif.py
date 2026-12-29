"""Konu bulucu: ayni oyunu anlatan kanallarin son videolarini YouTube'un acik RSS akisindan okur, her videoyu KENDI kanalinin
ortancasiyla kiyaslar ve su an yukselen konulari siralar. Yalniz konu fikri alinir; baslik, metin, goruntu kopyalanmaz."""
import re,html,os,sys,datetime
from statistics import median
KOK=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[KOK,os.path.dirname(KOK)]
import fut10 as F
import sinyal
TR_KANAL = ('zgocbrayt','kobemir','emreriv9','DoktorFUT','CanerLester')
KANAL=[*TR_KANAL, 'AuzioMF', 'InceptionFC', 'BallerEAFC','StarsFutball','monixfc','UrTactiq2',
       'WottsyLive','AC_RedLac','levideweerd_','FCTutorial_7','Amir_shade-fc',
       'HugeGorilla','NickRTFM','Nepenthez','DjMaRiiO','TheFutAccountant','Bateson87','EASPORTSFC']
# konu turleri: ilk uyan tur yazilir. Sirala() ayni turden en cok ikisini alir ki liste hep ayni konuya donmesin
TUR=[('duran top',r'free ?kick|frikik|penalt|corner|korner|falta|ركل'),
     ('meydan okuma',r'challenge|level|every|impossible|imperialism|last .* standing|world.?s|dünyanın|en uzun|longest|can .* (beat|score)|vs\.?\s|1 to 100|only|sadece|zorunda|recreat|iconic|scoring|imkansız'),
     ('etkinlik ve kart',r'wildcard|promo|toty|tots|totw|evolution|evo\b|icon|ikon|hero|sbc|upgrade|card|kart\b|festive|fut ?mas|season|sezon|update|patch|playstyle'),
     ('kadro ve oyuncu',r'best .*(player|team|squad|budget)|en iyi|kadro|tier ?list|meta|squad|rebuild|mevki'),
     ('calim',r'skill|dribbl|elastico|çalım|roulette|مهار|مراوغ'),
     ('oynanis',r'tutorial|how to|nasıl|finess|plase|shot|shoot|şut|pass|pas\b|defen|savunma|tackl|cross|orta|goal|gol\b|attack|tip|trick|kick ?off|keeper|kaleci|تسديد|كيف|دفاع'),
     ('taktik',r'tactic|taktik|formation|diziliş|custom|تكتيك|\b[345]\d{2,3}\b'),
     ('komik an',r'😂|🤣|💀|😭|when |bro |pov|komik|funny|rage|abi')]
_UT = [('KKG', sinyal._KKG), ('bütçeli kadro', sinyal._BUTCE),
       ('oyuncu kıyası', sinyal._KIYAS), ('Weekend League', sinyal._WL),
       ('Rivals', sinyal._RIVALS)]
def turu(b):
    if not sinyal.uygun(b, kesin=True):
        return None
    s = sinyal._sade(b)
    for tur, kalip in _UT:
        if re.search(r'\b(?:' + kalip + ')', s):
            return tur
    return next((t for t,r in TUR if re.search(r,b,re.I)), 'Ultimate Team')
def kimlik(h,kayit):
    if kayit.get(h): return kayit[h]
    t=F.requests.get('https://www.youtube.com/@'+h,timeout=30,headers={'Accept-Language':'en','Cookie':'SOCS=CAI'}).text
    m=re.search(r'rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"|"externalId":"(UC[\w-]{22})"',t)
    if m: kayit[h]=m.group(1) or m.group(2)
    return kayit.get(h)
def coz(t,kanal,simdi,*,fut=False):
    L=[]
    for e in t.split('<entry>')[1:]:
        b,n,z,i=(re.search(r,e) for r in (r'<title>(.*?)</title>',r'statistics views="(\d+)"',r'<published>(.*?)</published>',r'<yt:videoId>(.+?)<'))
        if b and n and z and i:
            baslik = html.unescape(b.group(1))
            if fut and not sinyal.uygun(baslik, kesin=True):
                continue
            L.append({'kanal':kanal,'baslik':baslik,'izl':int(n.group(1)),'gun':max(.5,(simdi-datetime.datetime.fromisoformat(z.group(1))).total_seconds()/86400),'id':i.group(1)})
    return L
def puanla(L):
    """kat: video, ayni kanalin gunluk izlenme ortancasinin kac kati. Yeni ve buyuk olan one gecer"""
    o=[]
    for k in {q['kanal'] for q in L}:
        K=[q for q in L if q['kanal']==k]
        if len(K)<5: continue
        for q in K: q['hiz']=q['izl']/(q['gun']+1)**.6     # izlenme zamanla yavaslar
        m=median(q['hiz'] for q in K) or 1
        for q in K: q['kat']=round(q['hiz']/m,1)
        o+=[q for q in K if q['kat']>=1.4 and q['gun']<=14 and q['izl']>=1500 and turu(q['baslik'])]
    g=set(); s=[]
    for q in sorted(o,key=lambda q:(-q['kat'],-q['izl'],q['id'])):
        if q['id'] not in g: g.add(q['id']); q['tur']=turu(q['baslik']); s.append(q)
    return cesitle(s)
def cesitle(L,en=2):
    """her turdan sirayla alir: basta hep ayni konu (ornegin frikik) yigilmaz"""
    n={}; on=[]; ar=[]
    for q in L:
        k=q['tur']; n[k]=n.get(k,0)+1; (on if n[k]<=en else ar).append(q)
    return on+ar
def tara(kayit=None):
    kayit=kayit if kayit is not None else {}; L=[]; simdi=datetime.datetime.now(datetime.timezone.utc)
    for h in KANAL:
        try:
            i=kimlik(h,kayit)
            if not i: print('kesif: kimlik yok',h); continue
            r=F.requests.get('https://www.youtube.com/feeds/videos.xml',params={'channel_id':i},timeout=30); L+=coz(r.text,h,simdi)
        except Exception as e: print('kesif:',h,str(e)[:100])
    s=puanla(L); print('kesif:',len(L),'video,',len(s),'yukselen'); return s
def ek_not(L,n=14):
    L = [q for q in L or () if sinyal.uygun(q.get('baslik'), kesin=True)]
    if not L: return ''
    return '\nFC 27 ULTIMATE TEAM KONU FİKİRLERİ\n' + '\n'.join(
        f"- {sinyal.tema(q['baslik']) or turu(q['baslik'])}" for q in L[:n]) + '\n'

def rapor(L,n=14):
    """Özel fikir listesi. Bağlantıyı yalnız geçerli YouTube video kimliğinden kur."""
    satir = ['FC 27 Ultimate Team • Son 14 gün',
             'Kat sayısı, kanalın video yaşı hesaba katılmış ortancasına göre.']
    adet = 0
    for q in L or ():
        tur = turu(q.get('baslik'))
        vid = q.get('id', '')
        kanal = str(q.get('kanal', '')).lstrip('@')
        if not tur or not re.fullmatch(r'[\w.-]{1,50}', kanal):
            continue
        if not re.fullmatch(r'[a-zA-Z0-9_-]{11}', str(vid)) or not 0 <= q.get('gun', 99) <= 14:
            continue
        baslik = ' '.join(q['baslik'].split())[:90]
        izl = format(q['izl'], ',').replace(',', '.')
        kat = str(q['kat']).replace('.', ',')
        satir.append(f"\n{adet+1}. {tur} · @{kanal}\n{baslik}\n{izl} izlenme · {kat} kat\nhttps://www.youtube.com/watch?v={vid}")
        if len('\n'.join(satir)) > 3950:
            satir.pop()
            break
        adet += 1
        if adet >= n:
            break
    return '\n'.join(satir) if adet else 'Şu anda öne çıkan yeni FC 27 Ultimate Team konusu yok.'

SORU_RE=r"\?|nasıl|neden|niye|ne yap|napa|öneri|önerin|hangi|yardım|veriyorum|yiyorum|alamıyorum|atamıyorum|how do|how to|why do"
KISA=r"küfür|\bsub\b"
def yorum_sorulari(anahtar,videolar,n=25):
    """acik videolarin yorumlarindan oyunla ilgili soru cumleleri; kisi adi alinmaz"""
    o=[]
    for v in videolar:
        r=F.requests.get('https://www.googleapis.com/youtube/v3/commentThreads',params={'part':'snippet','videoId':v,'maxResults':50,'order':'relevance','textFormat':'plainText'},headers={'x-goog-api-key':anahtar},timeout=30)
        if r.status_code!=200: print('yorum okunamadi',r.status_code)
        if r.status_code in(400,401) or (r.status_code != 200 and ('quota' in r.text.lower() or 'blocked' in r.text.lower())): break
        for q in r.json().get('items',[]) if r.status_code==200 else []:
            c=q['snippet']['topLevelComment']['snippet']; t=re.sub(r'\s+',' ',c['textDisplay']).strip()
            if 15<=len(t)<=180 and re.search(SORU_RE,t,re.I) and not re.search(KISA,t,re.I) and sinyal.uygun(t):
                o.append((c.get('likeCount',0),t))
    return [t for _,t in sorted(o,key=lambda q:-q[0])[:n]]
