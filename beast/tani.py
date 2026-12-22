import os,re,subprocess,requests,sys
K=os.path.dirname(os.path.abspath(__file__)); O=K+"/out"; os.makedirs(O,exist_ok=True)
C="https://upload.wikimedia.org/wikipedia/commons/"; U={"User-Agent":"BeastonishBot/1.0 (https://github.com/ruzgar58/fut10-bot)"}
L={"m2":C+"b/b6/Sealife-Munich-Octopus-2.ogv","m1":C+"c/cf/Sealife-Munich-Octopus.ogv","ana":C+"a/a4/Anatomie_Oktopus.webm","noaa":C+"6/66/Wk215-deep-sea-octopuses.webm","gpo":C+"b/b1/Giant_Pacific_Octopus_in_Washington.webm","prl":C+"1/14/Octopus.ogv","ifr":C+"c/c9/An_octopus_is_visiting_the_EMSO-Mol%C3%A8ne_observatory_%28Ifremer_00384-49520%29.webm","dwf":C+"d/d3/Caribbean_Dwarf_Octopus_-_260622.mpg"}
for v in ("21745","3951","31563","3957"): L["mx"+v]=[f"https://assets.mixkit.co/videos/{v}/{v}-{b}.mp4" for b in (1080,720)]
for n,u in L.items():
    for x in ([u] if isinstance(u,str) else u):
        r=requests.get(x,headers=U,timeout=180)
        if r.status_code==200: break
    if r.status_code!=200: print(n,r.status_code); continue
    f=f"/tmp/{n}"; open(f,"wb").write(r.content); s=subprocess.run(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=width,height,r_frame_rate:format=duration","-of","csv=p=0",f],capture_output=True,text=True).stdout.split(); print(n,s,len(r.content)); d=float(s[-1])
    subprocess.run(["ffmpeg","-loglevel","error","-y","-i",f,"-vf",f"fps=16/{d},scale=320:-2,tile=8x2","-frames:v","1",f"{O}/s_{n}.jpg"])
