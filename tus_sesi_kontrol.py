"""Türkçe tuş sesletimi için tek kullanımlık denetim. Yayın hesabına erişmez."""
from pathlib import Path
import json
import fut10 as F
d = Path('cikti')
d.mkdir(exist_ok=True)
plan = [('il3N3kCSHVw',545,768), ('DgscVJvaUKs',0,405), ('r3hn_aYTovE',0,0)]
modeller=[m for m in F.model_sec('text') if 'flash' in m][:2]
for i,(v,start,end) in enumerate(plan):
    video={'fileData':{'fileUri':'https://www.youtube.com/watch?v='+v, 'mimeType':'video/mp4'}}
    if end:video['videoMetadata']={'startOffset':f'{start}s','endOffset':f'{end}s','fps':0.2}
    soru="""Türkçe ses üzerinde fonetik deşifre. SADECE konuşmacının kendi sesinde duyulan oyun kumandasının üst tuşlarının (L ve R ile başlayan omuz tuşları ve tetikler) Türkçe söylenişlerini duyulduğu gibi heceleyerek yaz. Yazılı tuş adını, altyazıyı veya standart okunuşu kullanma. İlk hecede ünlü hangisi, ünsüzden önce mi sonra mı? Sayı nasıl seslendiriliyor? En çok 6 net örnek. Her örnek için dakika:saniye, duyduğun yalın sesler, en fazla 3 kelimelik konuşma bağlamı. Ayrıca varsa şut düğmesinin nasıl adlandırıldığını tek kelimeyle yaz. Duyulmuyorsa yok yaz. Tahmin etme. Müzik veya diğer sözleri aktarma."""
    try:
        r=F.gemini_istek(modeller,{'contents':[{'role':'user','parts':[video,{'text':soru}]}],'generationConfig':{'temperature':0,'maxOutputTokens':2000}},110)
        result=''.join(p.get('text','') for p in r['candidates'][0]['content']['parts'])
        print(v,'input',r.get('usageMetadata',{}).get('promptTokensDetails'))
        (d/(v+'.txt')).write_text(result)
    except Exception as exc:
        print(v,type(exc).__name__)
for i,isim in enumerate(['Re bir','Er bir','Ar bir']):
    pcm,sr=F.ses_uret(isim+' tuşunu basılı tut, yuvarlağa bas ve plaseyi vur.', 'Puck')
    F.wav_yaz(str(d/f'tus{i}.wav'),pcm,sr)
