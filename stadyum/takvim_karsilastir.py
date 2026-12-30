"""Çevrimdışı önizleme. Proje kökünde python -m stadyum.takvim_karsilastir 2026-12-30"""
import argparse
import json
from dataclasses import replace
from datetime import date
from pathlib import Path

from stadyum import seri
import program


def karsilastir(gun, sd):
    model = seri.performans.hesapla(gun, sd.get('yayinlar'))
    kodlar = list(sd.get('konular') or [])
    gecmis = list(sd.get('gecmis') or [])
    satir = []
    for g, tur in seri.hafta(gun, sd, model):
        aday = program.sahne(tur, g, model, kodlar, gecmis)
        model = replace(model, gecmis=(*model.gecmis, (g, tur)))
        if aday:
            v, kod = aday
            konu = v['baslik']
            kodlar.append(kod)
            gecmis.append(konu)
        elif tur in ('arama', 'soru', 'forum'):
            yedek = program.arsiv(g, kodlar, gecmis, model)
            konu = 'Kaynağa bağlı. Arşiv alternatifi · ' + yedek.partition('||')[0].strip()
            kodlar.append(yedek)
            gecmis.append(yedek.partition("||")[0].strip())
        elif tur == 'kart':
            ders, _ = program.kartgunu.ders_sec(kodlar[-28:],gecmis)
            if ders:
                kod, baslik, soru = ders
                konu = f'{baslik} · {soru} Kartlar doğrulanınca seçilir.'
                kodlar.append(kod)
                gecmis.append(baslik)
            else:
                konu = 'Yeni kart dersi yok. Uygun bir saha uygulaması aranacak.'
        else:
            konu = 'Senaryo havuzundan seçilecek'
        satir.append(dict(gun=g.isoformat(), eski=seri.TAKVIM[g.weekday()], yeni=tur, konu=konu))
    return dict(olcum=gun.isoformat(), puanlanan=sum(model.adet.values()), erken=model.erken,
                tutma=model.oran, takvim=satir)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gun', type=date.fromisoformat)
    parser.add_argument('--durum', type=Path,
                        default=Path(__file__).resolve().parents[1] / 'stadyum_durum.json')
    args = parser.parse_args()
    sd = json.loads(args.durum.read_text(encoding='utf-8'))
    print(json.dumps(karsilastir(args.gun, sd), ensure_ascii=False, indent=2))
