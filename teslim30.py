import os,sys,json,hashlib,base64,time
from pathlib import Path
from datetime import datetime, timezone
import requests
import fut10 as F
m=json.loads(Path('onay30.json').read_text())
p=Path('hazir30.mp4')
kanal="UCQCCFioz8J3jh4ls7AbYu5Q"
if sys.argv[1]=='ac':
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives import hashes,serialization
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    pem=Path(os.environ["RUNNER_TEMP"])/"alici"
    sk=serialization.load_pem_private_key(pem.read_bytes(),password=None)
    pem.unlink()
    for i in range(90):
        url="https://api.github.com/repos/ruzgar58/fut10-bot/contents/teslim-"+os.environ["GITHUB_RUN_ID"]+".txt"
        r=requests.get(url,params={'ref':os.environ['GITHUB_REF_NAME']},headers={'Authorization':'Bearer '+os.environ['GITHUB_TOKEN'],'Accept':'application/vnd.github.raw+json'},timeout=12,allow_redirects=False)
        if r.status_code==200:break
        if r.status_code!=404:raise RuntimeError(r.status_code)
        time.sleep(7)
    r.raise_for_status()
    key=sk.decrypt(base64.b64decode(r.content),padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),algorithm=hashes.SHA256(),label=None))
    data=b''.join(q.read_bytes() for q in sorted(Path(m['paket']).glob('*.part')))
    p.write_bytes(AESGCM(key).decrypt(data[:12],data[12:],b'FUT10'))
    assert hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256']
    print('Dosya doğrulandı',p.stat().st_size)
    sys.exit()
assert hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256']
assert datetime.now(timezone.utc).date().isoformat()=='2026-12-30'
s=json.loads(Path('stadyum_durum.json').read_text())
v=m['veri']
assert s['kanal']==kanal and v['baslik'] not in s['gecmis']
token=F.yt_token()
auth={'Authorization':'Bearer '+token}
def get(endpoint,**params):
    url='https://www.googleapis.com/youtube/v3/'+endpoint
    r=requests.get(url,params=params,headers=auth,timeout=20)
    if r.status_code==403 and not params.get('mine') and os.getenv('YT_API_KEY'):
        r=requests.get(url,params=params,headers={'x-goog-api-key':os.environ['YT_API_KEY']},timeout=20)
    return r
me=get('channels',part='id',mine='true')
if me.ok:
    assert kanal in [i['id'] for i in me.json()['items']]
elif me.status_code==403 and 'insufficientPermissions' in me.text:
    print('Kısıtlı yükleme izni, botun kayıtlı Türkçe kanalı')
else: raise RuntimeError('Kanal erişimi '+str(me.status_code))
recent=get('playlistItems',part='snippet',playlistId='UU'+kanal[2:],maxResults=20)
if recent.ok:
    assert not any(it['snippet']['title'].startswith(v['baslik']) for it in recent.json()['items'])
plan=m.get('plan')
status={'privacyStatus':'private' if plan else 'public','selfDeclaredMadeForKids':False,'containsSyntheticMedia':True}
if plan:
    assert plan=='2026-12-30T16:00:00Z' and datetime.now(timezone.utc)<datetime.fromisoformat(plan)
    status['publishAt']=plan
meta={'snippet':{'title':v['baslik']+' #shorts','description':v['aciklama']+'\n\n#fc27 #ultimateteam #fut10 #shorts\n\nBu kanal EA veya lisans verenleri tarafından onaylanmamıştır ve onlarla bağlantılı değildir.','tags':v['etiketler'],'categoryId':'20','defaultLanguage':'tr','defaultAudioLanguage':'tr'},'status':status}
r=requests.post('https://www.googleapis.com/upload/youtube/v3/videos',params={'uploadType':'resumable','part':'snippet,status'},headers={**auth,'X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(p.stat().st_size)},json=meta,timeout=40)
if not r.ok:raise RuntimeError('Upload start '+str(r.status_code)+' '+r.json()['error']['errors'][0]['reason'])
with p.open('rb') as src:
    ans=requests.put(r.headers['Location'],data=src,headers={'Content-Type':'video/mp4'},timeout=300)
if not ans.ok:raise RuntimeError('Upload '+str(ans.status_code))
result=ans.json()
vid=result['id']
def check(item):
    info=item['status']
    print('FUT10_RESULT',vid,item['snippet']['channelId'],info.get('privacyStatus'),info.get('publishAt'),info.get('uploadStatus'), info.get('rejectionReason'))
    assert item['snippet']['channelId']==kanal
    assert info['privacyStatus']==status['privacyStatus']
    if plan:assert datetime.fromisoformat(info['publishAt'])==datetime.fromisoformat(plan)
    assert info['uploadStatus'] in ('uploaded','processed')
check(result)
for i in range(10):
    time.sleep(6)
    rr=get('videos',id=vid,part='snippet,status')
    if not rr.ok or not rr.json().get('items'):break
    item=rr.json()['items'][0]
    check(item)
    if item['status']['uploadStatus']=='processed':break
