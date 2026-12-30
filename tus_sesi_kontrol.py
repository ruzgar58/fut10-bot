"""Türkçe tuş sesletimi için tek kullanımlık denetim. Yayın hesabına erişmez."""
from pathlib import Path
import json
import fut10 as F
d = Path('cikti')
d.mkdir(exist_ok=True)
(d/'durum.txt').write_text('Kontrol')
plan = [('il3N3kCSHVw',914,947), ('il3N3kCSHVw',86,99),('aude_dWgZVo',60,79),('il3N3kCSHVw',642,650)]
modeller=[m for m in F.model_sec('text') if 'lite' in m]
print('Kontrol',modeller)
for i,(v,start,end) in enumerate(plan):
    video={'fileData':{'fileUri':'https://www.youtube.com/watch?v='+v, 'mimeType':'video/mp4'}}
    if end:video['videoMetadata']={'startOffset':f'{start}s','endOffset':f'{end}s','fps':0.1}
    soru="""Sadece ses kanalındaki Türkçe konuşmayı dinle. Konuşmacının oyun kumandası tuş adlarının ilk hecelerini Türkçe fonetik olarak kaydet. Altyazıyı ve ekrandan okunan harfleri yok say. Tuşun başında duyulan sesleri sırayla yaz: önce ünlü mü ünsüz mü, ünlü a mı e mi i mi? Rakamların sesini de yaz. Sadece kısa sesletimler ve video içindeki zamanları, ayırt edilemiyorsa 'belirsiz'. Başka bilgi yazma. Duyulmayanları ekleme."""
    try:
        r=F.gemini_istek(modeller,{'contents':[{'role':'user','parts':[video,{'text':soru}]}],'generationConfig':{'temperature':0,'maxOutputTokens':1400}},110)
        result=''.join(p.get('text','') for p in r['candidates'][0]['content']['parts'])
        print(v,'input',r.get('usageMetadata',{}).get('promptTokensDetails'))
        (d/(v+str(start)+'.txt')).write_text(result)
    except Exception as exc:
        print(v,type(exc).__name__)

for i,metin in enumerate(["Uzak köşe açılınca re biri basılı tut, daireyle plase vur.", "Uzak köşe açılınca re bir tuşunu basılı tut, daireyle plase vur.", "Le bir, re bir, şut. Le ikiyle topu sakla. Re ikiyle depara kalk."]):
    pcm,sr=F.ses_uret(metin,'Puck')
    F.wav_yaz(str(d/f'ders{i}.wav'),pcm,sr)
