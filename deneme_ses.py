import sys,os,shutil,json,base64
sys.path.insert(0,'stadyum'); import seslendir as S; F=S.F
for n in ('stoper-izliyor','reklam'):
    d=S.seslendir(f'stadyum/bolumler/{n}.json')
    k=[]
    for f in sorted(os.listdir(d)):
        b=base64.b64encode(open(os.path.join(d,f),'rb').read()).decode()
        try:
            t=F.gemini_istek(F.model_sec("metin"),{"contents":[{"parts":[{"inlineData":{"mimeType":"audio/wav","data":b}},{"text":"Transcribe this Turkish audio exactly as spoken. Output only the transcript."}]}],"generationConfig":{"temperature":0}})
            k.append(f+': '+t["candidates"][0]["content"]["parts"][0]["text"])
        except Exception as e: k.append(f+' HATA '+str(e)[:200])
    open(os.path.join(d,'yazi.txt'),'w').write('\n'.join(k))
shutil.copytree('stadyum/ses','/tmp/ses',dirs_exist_ok=True)
