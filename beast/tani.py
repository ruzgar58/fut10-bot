"""gorsel kaynaklarini yoklar (anahtar yazdirmaz)"""
import os,io,re,sys,requests,json
from PIL import Image,ImageDraw,ImageFont
K=os.path.dirname(os.path.abspath(__file__)); O=K+"/out"; os.makedirs(O,exist_ok=True); f=ImageFont.truetype(K+"/ArchivoBlack-Regular.ttf",26)
k=os.environ.get("PEXELS_API_KEY","").strip(); print("pexels anahtari var mi:",bool(k))
r=requests.get("https://api.pexels.com/v1/videos/search",params={"query":"octopus","per_page":5},headers={"Authorization":k},timeout=30); print("pexels",r.status_code,r.text[:200])
UA={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}; A=[]
for q in ("octopus","blood-cells"):
    r=requests.get(f"https://mixkit.co/free-stock-video/{q}/",headers=UA,timeout=30); ids=list(dict.fromkeys(re.findall(r"assets\.mixkit\.co/(?:active_storage/video_items|videos)/(?:preview/)?(\d+)",r.text))); print("mixkit",q,r.status_code,len(r.text),ids[:30]); print(list(dict.fromkeys(re.findall(r'https://assets\.mixkit\.co/[^"\s]+',r.text)))[:6])
U={"User-Agent":"BeastonishBot/1.0 (https://github.com/ruzgar58/fut10-bot)"}
for q in ("octopus","red blood cells"):
    j=requests.get("https://commons.wikimedia.org/w/api.php",params={"action":"query","format":"json","generator":"search","gsrsearch":f"filetype:video {q}","gsrnamespace":6,"gsrlimit":50,"prop":"imageinfo","iiprop":"url|size|extmetadata","iiurlwidth":300},headers=U,timeout=60).json()
    for p in sorted(j.get("query",{}).get("pages",{}).values(),key=lambda p:p["index"]):
        i=p["imageinfo"][0]; m=i["extmetadata"]; g=lambda a:re.sub("<.*?>","",m.get(a,{}).get("value","")).strip()[:50]
        A.append(dict(t=p["title"],w=i["width"],h=i["height"],s=i.get("duration"),l=g("LicenseShortName"),a=g("Artist"),u=i["url"],th=i.get("thumburl")))
json.dump(A,open(O+"/commons.json","w"),indent=1)
B=[a for a in A if min(a["w"],a["h"])>=700 and a["th"]]; print("commons",len(A),"uygun boy",len(B)); S=Image.new("RGB",(6*300,(len(B)+5)//6*200)); d=ImageDraw.Draw(S)
for n,a in enumerate(B):
    print(n,a["t"],a["w"],a["h"],a["s"],a["l"],"|",a["a"])
    try: im=Image.open(io.BytesIO(requests.get(a["th"],headers=U,timeout=30).content)).convert("RGB"); im.thumbnail((300,200)); S.paste(im,(n%6*300,n//6*200))
    except Exception as e: print(" kucuk resim yok",e)
    d.text((n%6*300+4,n//6*200+2),str(n),font=f,fill="yellow",stroke_width=3,stroke_fill="black")
S.save(O+"/commons.jpg",quality=80)
