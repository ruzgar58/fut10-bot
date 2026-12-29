"""Fut10 için günlük herkese açık ölçümler. Ağ hatası yayın akışını durdurmaz."""
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import fut10 as F

TR = ZoneInfo('Europe/Istanbul')
ALANLAR = {'viewCount': 'izl', 'likeCount': 'begeni', 'commentCount': 'yorum'}


def _simdi():
    return datetime.now(TR)


def _oku(yol, anahtar, **param):
    try:
        r = F.requests.get('https://www.googleapis.com/youtube/v3/' + yol,
                           params=param, headers={'x-goog-api-key': anahtar},
                           timeout=12, allow_redirects=False)
        r.raise_for_status()
        return {v['id']: v for v in r.json()['items']}
    except Exception:
        # HTTP hata metnini veya başlıklarını günlüğe yazma.
        print('YouTube ölçümü alınamadı', yol)
        return {}


def _sayi(n):
    if isinstance(n, (str, int)) and str(n).isascii() and str(n).isdigit() and len(str(n)) <= 20:
        return int(n)
    return None


def _yas(yayin, simdi):
    try:
        t = datetime.fromisoformat(yayin.replace('Z', '+00:00')).astimezone(TR)
        if t.date() == simdi.date() - timedelta(days=1):
            return (simdi - t).total_seconds() / 3600
    except (AttributeError, ValueError, TypeError, OverflowError):
        pass
    return None


def _rapor(yayinlar, gun, gunler):
    bugun = gun.isoformat()
    once = (gun - timedelta(days=7)).isoformat()
    satir = ['Fut10 • Haftalık ölçüm']
    if bugun not in gunler:
        satir.append('Bugün herkese açık abone sayısı alınamadı.')
    else:
        satir.append(f"Herkese açık abone sayısı {gunler[bugun]} (YouTube yuvarlayabilir).")
        if once in gunler:
            satir.append(f"7 günlük abone farkı {gunler[bugun] - gunler[once]:+d}")
        else:
            satir.append('Yedi gün önceki ölçüm henüz yok.')
    aday = []
    for v in yayinlar.values():
        a = v.get('ertesi') or {}
        if (once < a.get('gun', '') <= bugun and 14 <= a.get('yas_saat', 0) <= 20
                and _sayi(a.get('izl')) is not None):
            aday.append((a, v.get('baslik', '')))
    if len(aday) < 2:
        satir.append('Sıralama için aynı yaş aralığında en az iki video gerekiyor.')
    else:
        satir.append(f'Son 7 günde ölçülen {len(aday)} video • yayından 14–20 saat sonra')
        for a, b in sorted(aday, key=lambda x: -int(x[0]['izl']))[:3]:
            metrik = [f"{a['izl']} izlenme", f"{a['yas_saat']} saat"]
            for k, ad in [('begeni', 'beğeni'), ('yorum', 'yorum')]:
                if k in a:
                    metrik.append(f"{a[k]} {ad}")
            satir.append(f"{b[:80]}\n" + ' · '.join(metrik))
    return '\n'.join(satir)


def guncel(sd, gun, rss):
    """(Güncel alanlar, pazartesi raporu). Gün, ölçümün İstanbul takvim tarihidir."""
    kanal = sd.get('kanal')
    takip = sd.get('abone_takip') or {}
    if takip.get('kanal') != kanal:
        takip = {}
    bugun = gun.isoformat()
    if not kanal or takip.get('son') == bugun:
        return {}, ''
    simdi = _simdi()
    yayinlar = {k: dict(v) for k, v in (sd.get('yayinlar') or {}).items()}
    son = list(yayinlar)[-20:]  # stadyum_is.yukle ekleme sırasını koruyor.
    gunler = {k: n for k, n in (takip.get('gunler') or {}).items()
              if (gun - timedelta(days=14)).isoformat() <= k < bugun}
    anahtar = os.getenv('YT_API_KEY', '').strip()
    videolar = {}
    if anahtar:
        bilgi = _oku('channels', anahtar, part='statistics', id=kanal,
                     fields='items(id,statistics(hiddenSubscriberCount,subscriberCount))')
        ist = bilgi.get(kanal, {}).get('statistics') or {}
        n = _sayi(ist.get('subscriberCount'))
        if ist.get('hiddenSubscriberCount') is False and n is not None:
            gunler[bugun] = n
        if son:
            videolar = _oku('videos', anahtar, part='snippet,statistics,status', id=','.join(son),
                            fields='items(id,snippet(channelId,publishedAt),status(privacyStatus),statistics(viewCount,likeCount,commentCount))')
    for vid in son:
        v = yayinlar[vid]
        veri = videolar.get(vid, {})
        bilgi = veri.get('snippet') or {}
        if (veri and ((veri.get('status') or {}).get('privacyStatus') != 'public'
                      or bilgi.get('channelId') != kanal)):
            continue
        taze = {}
        n = _sayi(rss.get(vid, (None,))[0])
        if n is not None:
            taze['izl'] = n
        for k, ad in ALANLAR.items():
            n = _sayi((veri.get('statistics') or {}).get(k))
            if n is not None:
                taze[ad] = n
        if not taze:
            continue
        v.update(taze)
        # Eski beğeni/yorum sayıları başka bir ölçümün parçası gibi görünmesin.
        for k in ('begeni', 'yorum'):
            if k not in taze:
                v.pop(k, None)
        yas = _yas(bilgi.get('publishedAt') or v.get('yayin_zamani'), simdi)
        if (simdi.date() == gun and yas is not None and 14 <= yas <= 20
                and 'izl' in taze and 'ertesi' not in v):
            v['ertesi'] = dict(taze, gun=bugun, yas_saat=round(yas, 1))
    patch = {'yayinlar': yayinlar, 'abone_takip': {'kanal': kanal, 'son': bugun, 'gunler': gunler}}
    return patch, _rapor(yayinlar, gun, gunler) if gun.weekday() == 0 else ''
