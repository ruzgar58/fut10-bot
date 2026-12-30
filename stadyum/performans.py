"""Salt okunur seçim. Ölçüm tarihi sabittir, taslaklar yalnız çeşitliliği etkiler."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from math import isfinite, log
from statistics import median

from stadyum import sinyal


def _tarih(s):
    try:
        return date.fromisoformat(s)
    except (ValueError, TypeError):
        return None


def _sayi(x):
    if isinstance(x, str) and x.isascii() and x.isdigit() and len(x) <= 20:
        x = int(x)
    return x if type(x) in (int, float) and 0 <= x < 1e20 and isfinite(x) else None


def _sinir(x):
    return min(1., max(-1., x))


@dataclass(frozen=True)
class Model:
    puan: dict
    tema: dict
    adet: dict
    gecmis: tuple
    erken: int
    oran: int

    @property
    def etkin(self):
        return sum(self.adet.values()) >= 4 and len(self.adet) >= 2


def hesapla(gun, yayinlar, oranlar=None):
    """Analytics yüzdeleri yalnız bellekte. Taslak veya tarihsiz satıra puan verme."""
    gecmis, veri = [], []
    if not isinstance(yayinlar, dict):
        yayinlar = {}
    for vid, v in yayinlar.items():
        if not isinstance(v, dict) or not isinstance(v.get('tur'), str) or not v['tur']:
            continue
        tarih = _tarih(v.get('gun'))
        if not tarih or not 0 <= (yas := (gun - tarih).days) <= 28:
            continue
        gecmis.append((tarih, v['tur']))
        a = v.get('ertesi')
        erken = None
        if isinstance(a, dict) and 14 <= (_sayi(a.get('yas_saat')) or 0) <= 20:
            if _tarih(a.get('gun')) == tarih + timedelta(days=1) <= gun:
                erken = _sayi(a.get('izl'))
        # Yükleme anında botun yazdığı 0 bir ölçüm değildir.
        n = _sayi(v.get('izl'))
        toplam = n / (yas + 1)**.35 if n and yas >= 2 else None
        if toplam is None and erken is None:
            continue
        oran = _sayi((oranlar or {}).get(vid, v.get('averageViewPercentage')))
        veri.append((v['tur'], sinyal.tema(v.get('baslik')), yas, toplam, erken, oran))

    # İlk gün ve ömür boyu toplamların birimleri farklı. Ortancaları ayrı tut.
    ilk = [e for *_, e, r in veri if e is not None]
    hiz = [h for _, _, _, h, _, _ in veri if h is not None]
    erken_kullan = len(ilk) >= 3
    once = median(ilk) if erken_kullan else 0
    baz = median(hiz) if hiz else 0
    secili = [v for v in veri if v[3] is not None or erken_kullan]
    yuzdeler = [v[5] for v in secili if v[5] is not None]
    orta = median(yuzdeler) if len(yuzdeler) >= 2 else None
    turler, temalar = defaultdict(list), defaultdict(list)
    for tur, tema, yas, h, e, r in secili:
        x, merkez = (e, once) if erken_kullan and e is not None else (h, baz)
        etki = .75 * _sinir(log((1 + x) / (1 + merkez)))
        if r is not None and orta is not None:
            etki += .25 * _sinir((r - orta) / 40)
        agirlik = 2 ** (-yas / 14)
        turler[tur].append((etki, agirlik))
        if tema:
            temalar[tema].append((etki, agirlik))

    def puanla(gruplar):
        # İki nötr örnek tek bir uç sonucun etkisini sınırlar.
        return {k: sum(x*w for x,w in satir) / (2 + sum(w for _,w in satir))
                for k, satir in gruplar.items()}

    return Model(puanla(turler), puanla(temalar), {k:len(v) for k,v in turler.items()},
                 tuple(sorted(gecmis)), len(ilk) if erken_kullan else 0,
                 len(yuzdeler) if orta is not None else 0)


def sec(gun, takvim, model, ek=(), *, tek=True):
    """Son altı günü de say. Planlar (tarih, tür) biçimindedir."""
    sabit = takvim[gun.weekday()]
    if not model.etkin:
        return sabit
    aday = list(takvim) + (['tek'] if tek else [])
    yakin = [(gun - g, t) for g,t in (*model.gecmis, *ek)
             if t in aday and 0 <= (gun - g).days <= 6]
    say = Counter(t for _,t in yakin)
    son = {t for fark,t in yakin if fark.days <= 2}
    kalan = [t for t in aday if t not in son and say[t] < 2]
    yeni = [t for t in kalan if not say[t]]
    # Aynı gün ek yayınlar önceki altı günün tür sayısını şişirebilir.
    tekrar = len(set(yakin)) - len(say)
    if yeni and (len(say) < 5 or tekrar >= 2):
        kalan = yeni
    if not kalan:
        # Çok sayıda ek yayınla tüm türler kullanıldıysa en seyrek olanı seç.
        kalan = [t for t in aday if t not in son] or aday
        az = min(say[t] for t in kalan)
        kalan = [t for t in kalan if say[t] == az]
    if gun.weekday() == 2:
        # Çarşamba ölçümsüz türlere de fırsat ver.
        kesif = [t for t in kalan if t not in model.adet and not say[t]]
        if kesif:
            kalan = kesif

    def deger(t):
        return model.puan.get(t, 0.) + .035 * (t == sabit) - .085 * say[t]
    return max(kalan, key=deger)
