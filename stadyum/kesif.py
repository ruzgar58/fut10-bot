"""Konu bulucu: ayni oyunu anlatan kanallarin son videolarini YouTube'un acik RSS akisindan okur, her videoyu KENDI kanalinin
ortancasiyla kiyaslar ve su an yukselen konulari siralar. Yalniz konu fikri alinir; baslik, metin, goruntu kopyalanmaz."""
import re,html,json,os,sys,datetime
KOK=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[KOK,os.path.dirname(KOK)]
import fut10 as F
KANAL=['BallerEAFC','StarsFutball','DoktorFUT','monixfc','UrTactiq2','WottsyLive','AC_RedLac','levideweerd_','FCTutorial_7','Amir_shade-fc',
       'emreriv9','kobemir','CanerLester','HugeGorilla','NickRTFM','Nepenthez','DjMaRiiO','TheFutAccountant','Bateson87','EASPORTSFC']
# konu turleri: ilk uyan tur yazilir. Sirala() ayni turden en cok ikisini alir ki liste hep ayni konuya donmesin
TUR=[('duran top',r'free ?kick|frikik|penalt|corner|korner|falta|ركل'),
     ('meydan okuma',r'challenge|level|every|impossible|imperialism|last .* standing|world.?s|dünyanın|en uzun|longest|can .* (beat|score)|vs\.?\s|1 to 100|only|sadece|zorunda|recreat|iconic|scoring|imkansız'),
     ('etkinlik ve kart',r'wildcard|promo|toty|tots|totw|evolution|evo\b|icon|ikon|hero|sbc|upgrade|card|kart\b|festive|fut ?mas|season|sezon|update|patch|playstyle'),
     ('kadro ve oyuncu',r'best .*(player|team|squad|budget)|en iyi|kadro|tier ?list|meta|squad|rebuild|mevki'),
     ('calim',r'skill|dribbl|elastico|çalım|roulette|مهار|مراوغ'),
     ('oynanis',r'tutorial|how to|nasıl|finess|plase|shot|shoot|şut|pass|pas\b|defen|savunma|tackl|cross|orta|goal|gol\b|attack|tip|trick|kick ?off|keeper|kaleci|تسديد|كيف|دفاع'),
     ('taktik',r'tactic|taktik|formation|diziliş|custom|تكتيك|\b[345]\d{2,3}\b'),
     ('komik an',r'😂|🤣|💀|😭|when |bro |pov|komik|funny|rage|abi')]
# baska oyunlar, sizinti, cekilis, paket acma ve coin satisi istenmiyor
KOTU=r'e-?football|\bpes\b|gta|leak|sızıntı|giveaway|çekiliş|coins?\b|jeton|invest|pack opening|opened|paket aç|\bpacks?\b|fifa ?1\d|\bfc ?2[456]|minecraft|motorway|zapatilla|real sociedad|tatuaj'
def turu(b): return next((t for t,r in TUR if re.search(r,b,re.I)),None)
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
        o+=[q for q in K if q['kat']>=1.4 and q['gun']<=45 and q['izl']>=1500 and turu(q['baslik']) and not re.search(KOTU,q['baslik'],re.I)]
    g=set(); s=[]
    for q in sorted(o,key=lambda q:-q['kat']):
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
    if not L: return ''
    return '\nSU AN COK IZLENEN KONULAR (baska kanallarda, kendi ortalamalarinin kac kati izlendigi):\n'+'\n'.join(f"- [{q.get('tur','')}] {q['baslik'][:90]} ({q['kat']} kat, {q['gun']:.0f} gunluk)" for q in L[:n])+'\nBugunku ture uyan biri varsa KONUYU ondan sec (yoksa yukaridaki gorevle devam et). Yalniz konu fikridir: basligi, cumleleri kopyalama; bilgiyi ve tuslari kendin baska kaynaktan dogrula.\n'
def rapor(L,n=14): return 'Su an yukselen konular (kanalin kendi ortalamasina gore):\n\n'+'\n'.join(f"{i+1}. [{q.get('tur','')}] {q['baslik'][:70]}\n   {q['kat']} kat, {q['izl']:,} izlenme, {q['gun']:.0f} gunluk".replace(',','.',0) for i,q in enumerate(L[:n]))+'\n\nBirini istersen: ozel <konu>' if L else 'Su an one cikan yeni konu bulamadim.'

SORU_RE=r"\?|nasıl|neden|niye|ne yap|napa|öneri|önerin|hangi|yardım|veriyorum|yiyorum|alamıyorum|atamıyorum|how do|how to|why do"
KISA=r"http|@|abone|sub|coin|jeton|küfür|satılık|whatsapp|telegram"
def yorum_sorulari(anahtar,videolar,n=25):
    """acik videolarin yorumlarindan oyunla ilgili soru cumleleri; kisi adi alinmaz"""
    o=[]
    for v in videolar:
        r=F.requests.get('https://www.googleapis.com/youtube/v3/commentThreads',params={'part':'snippet','videoId':v,'maxResults':50,'order':'relevance','textFormat':'plainText'},headers={'x-goog-api-key':anahtar},timeout=30)
        if r.status_code!=200: print('yorum okunamadi',r.status_code,r.text[:160].replace('\n',' ')); 
        if r.status_code in(400,401) or 'quota' in r.text.lower() or 'blocked' in r.text.lower(): break
        for q in r.json().get('items',[]) if r.status_code==200 else []:
            c=q['snippet']['topLevelComment']['snippet']; t=re.sub(r'\s+',' ',c['textDisplay']).strip()
            if 15<=len(t)<=180 and re.search(SORU_RE,t,re.I) and not re.search(KISA,t,re.I): o.append((c.get('likeCount',0),t))
    return [t for _,t in sorted(o,key=lambda q:-q[0])[:n]]
