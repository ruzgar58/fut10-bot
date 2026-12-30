"""Tek günlük yerel çıktı. Telegram, YouTube ve durum yazıcısını çağırmaz."""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import stadyum_is as bot
from stadyum import seri
import program
import seslendir
import sinyal
import uret


def hazirla(gun):
    sd = bot.oku()
    if sd.get('seri_basla') != str(gun) or sd.get('seri_onay'):
        raise RuntimeError('Özel önizleme için ayrılmış gün bulunamadı')
    d = bot.F.durum_oku()
    bot.F.fontlari_hazirla()
    bot.F.ffmpeg_hazirla()
    cikti = Path(bot.F.CIKTI)
    cikti.mkdir(exist_ok=True)
    gecmis = list(d.get('gecmis') or []) + list(sd.get('gecmis') or [])
    kod = 'karar-sut-acisi'
    tur = 'oyunici'
    v = json.loads((Path(bot.S)/'bolumler'/(kod+'.json')).read_text(encoding='utf8'))
    if not sinyal.yayin_uygun(v) or v['baslik'] in gecmis:
        raise RuntimeError('İçerik veya tekrar denetimi')
    yol = bot.numarala(v,sd)
    seslendir.seslendir(yol,'Puck')
    sorun = bot.cizim_oncesi(yol)
    hedef = str(cikti/'ilk.mp4')
    uret.uret(yol,hedef)
    sorun = bot.cizim_sonrasi(hedef,v,sorun)
    veri = {k:v.get(k) for k in ('baslik','aciklama','etiketler')}
    rapor = dict(veri=veri,tur=tur,kod=kod,gun=str(gun),kalite=bot.kalite_raporu(uret),
                 sorun=sorun,metin=[b['metin'] for b in v['bolumler']])
    (cikti/'bilgi.json').write_text(json.dumps(rapor,ensure_ascii=False),encoding='utf-8')


if __name__ == '__main__':
    hazirla(date.fromisoformat(sys.argv[1]))
