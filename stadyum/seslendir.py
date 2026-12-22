"""Bir bolum dosyasini bolum bolum seslendirir: ses/<id>/s0.wav ... (fut10.py'deki ses ayariyla)."""
import json, os, sys, wave
KOK=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(KOK))
import fut10 as F
def seslendir(yol, ses_adi="Puck"):
    v=json.load(open(yol)); d=os.path.join(KOK,'ses',v['id']); os.makedirs(d,exist_ok=True)
    for i,b in enumerate(v['bolumler']):
        kelime=len(b['metin'].split())
        for deneme in range(3):
            pcm,hiz=F.ses_uret(b['metin'],ses_adi); pcm=F.sessizlik_kirp(pcm); sn=len(pcm)/2/hiz
            if kelime*.22<sn<kelime*.75+1.2: break     # yonerge okuma ya da eksik okuma varsa yeniden
            print('sure supheli',i,round(sn,1),'sn',kelime,'kelime')
        F.wav_yaz(os.path.join(d,f's{i}.wav'),pcm,hiz); print('ses',i,round(sn,2))
    return d
if __name__=='__main__':
    for y in sys.argv[1:]: seslendir(y)
