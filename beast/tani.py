import os,re,subprocess,requests,json
K=os.path.dirname(os.path.abspath(__file__)); O=K+"/out"; os.makedirs(O,exist_ok=True); k=os.environ.get("PIXABAY_API_KEY","").strip(); print("anahtar var mi",bool(k)); S={}
for q in ("octopus","cephalopod","octopus sea","octopus aquarium","octopus diving","octopus underwater","squid","tentacle","heart beating animation","blue blood","underwater reef","deep ocean dark"):
    r=requests.get("https://pixabay.com/api/videos/",params={"key":k,"q":q,"per_page":200,"safesearch":"true"},timeout=60)
    if r.status_code!=200: print(q,r.status_code,r.text[:120].replace(k,"***") if k else r.text[:120]); continue
    H=r.json()["hits"]; print(q,r.json()["totalHits"]); n=0
    for h in H:
        
        if h["id"] in S or h.get("isAiGenerated") or re.search("ai.gen|fantasy|cartoon|3d",h["tags"].lower()) or h["user"] in ("Solarselle77","TonyDias7","FriedeDia","Engin_Akyurt","jodywhiteley","tmeier1964","StefWithAnF") or (("octopus" in q or q in ("cephalopod","tentacle")) and "octopus" not in h["tags"].lower()) or n>=(30 if "octopus" in q else 4): continue
        S[h["id"]]=h; n+=1
J={}; i=0; os.makedirs("/tmp/p",exist_ok=True)
for id,h in S.items():
    v=h["videos"]; b=max(v.values(),key=lambda x:x["width"]*x["height"]); f=f"/tmp/p/{id}.mp4"; r=requests.get(v["tiny"]["url"],timeout=90)
    if r.status_code!=200: print(id,r.status_code); continue
    open(f,"wb").write(r.content); print(i,id,h["duration"],b["width"],b["height"],h["tags"][:60],h["user"]); J[id]={"u":b["url"],"w":b["width"],"h":b["height"],"d":h["duration"],"user":h["user"],"page":h["pageURL"],"ai":h.get("isAiGenerated")}
    subprocess.run(["ffmpeg","-loglevel","error","-y","-i",f,"-vf",f"fps=6/{max(1,h['duration'])},scale=200:120:force_original_aspect_ratio=decrease,pad=200:120,tile=6x1,drawtext=text='{id}':x=4:y=4:fontsize=22:fontcolor=yellow:box=1:boxcolor=black","-frames:v","1",f"/tmp/p/{i:03}.jpg"]); i+=1
json.dump(J,open(O+"/px.json","w"),indent=1)
L=sorted(x for x in os.listdir("/tmp/p") if x.endswith("jpg")); subprocess.run(["ffmpeg","-loglevel","error","-y","-pattern_type","glob","-i","/tmp/p/*.jpg","-vf",f"tile=2x{(len(L)+1)//2}","-frames:v","1",O+"/px.jpg"])
