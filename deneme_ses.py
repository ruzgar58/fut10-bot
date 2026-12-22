import sys,os,json,base64
sys.path.insert(0,'stadyum'); import seslendir as S; F=S.F
A={'s1':["Çünkü FC yirmi yedide kural değişti. Rekabetçi maçlarda yapay zekâ senin yerine müdahale etmiyor, sadece yerini koruyor."]*2,
   's2':["Klasik hata: koşarak dalmak! Rakip tek dokunuşla geçer, arkan bomboş kalır.","Klasik hata: koşarak dalmak. Rakip tek dokunuşla geçer, arkan bomboş kalır."],
   's5':["Üç: top ayağından açıldığı an, Daire'ye bas. Kendi yaptığın müdahalenin menzili bu yıl arttı."]*2}
os.makedirs('/tmp/ses',exist_ok=True)
os.system('git fetch -q origin kontrol-ses && git archive FETCH_HEAD | tar x -C /tmp/ses')
ms=F.model_sec('metin'); print(ms); k=[]
def dinle(yol):
    b=base64.b64encode(open(yol,'rb').read()).decode(); o=[]
    for m in ms[:3]:
        try:
            t=F.gemini_istek([m],{"contents":[{"parts":[{"inlineData":{"mimeType":"audio/wav","data":b}},{"text":"Türkçe kaydı kelimesi kelimesine yaz. Sayıları yazıyla yaz. Sadece metni ver."}]}],"generationConfig":{"temperature":0}})
            o.append(m+': '+t["candidates"][0]["content"]["parts"][0]["text"].strip())
        except Exception as e: o.append(m+' HATA '+str(e)[:80])
    return o
for s,ts in A.items():
    for j,t in enumerate(ts):
        pcm,h=F.ses_uret(t,'Puck'); y=f'/tmp/ses/{s}_{j}.wav'; F.wav_yaz(y,F.sessizlik_kirp(pcm),h); k+=[y]+dinle(y)
for y in ('stoper-izliyor/s1','stoper-izliyor/s2','stoper-izliyor/s4','stoper-izliyor/s5','stoper-izliyor/s6','reklam/s0','reklam/s2'): k+=[y]+dinle(f'/tmp/ses/{y}.wav')
open('/tmp/ses/dinle.txt','w').write('\n'.join(k))
