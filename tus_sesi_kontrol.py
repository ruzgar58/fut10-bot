"""Türkçe tuş sesletimi için tek kullanımlık denetim. Yayın hesabına erişmez."""
from pathlib import Path
import json
import fut10 as F
d = Path('cikti')
d.mkdir(exist_ok=True)
(d/'durum.txt').write_text('Kontrol')
plan = [('aude_dWgZVo',304,315), ('aude_dWgZVo',348,358), ('il3N3kCSHVw',90,98),('il3N3kCSHVw',916,927)]
modeller=[m for m in F.model_sec('text') if 'lite' in m]
print('Kontrol',modeller)
for i,(v,start,end) in enumerate(plan):
    video={'fileData':{'fileUri':'https://www.youtube.com/watch?v='+v, 'mimeType':'video/mp4'}}
    if end:video['videoMetadata']={'startOffset':f'{start}s','endOffset':f'{end}s','fps':0.1}
    soru="""Speak as a Turkish phonetic transcriber. Listen only to Turkish audio. Write the shoulder buttons of a gamepad exactly as SOUND syllables in Turkish, no abbreviations, no letters in uppercase or numbers. For example distinguish le vs el vs li and re vs er vs ri vs ar. In one line give ONLY those syllables separated with dashes, no explanations. If not clear output unknown. Don't infer from text."""
    try:
        r=F.gemini_istek(modeller,{'contents':[{'role':'user','parts':[video,{'text':soru}]}],'generationConfig':{'temperature':0,'maxOutputTokens':400}},110)
        result=''.join(p.get('text','') for p in r['candidates'][0]['content']['parts'])
        print(v,'input',r.get('usageMetadata',{}).get('promptTokensDetails'))
        (d/(v+str(start)+'.txt')).write_text(result)
    except Exception as exc:
        print(v,type(exc).__name__)
