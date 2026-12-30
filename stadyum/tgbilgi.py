"""Telegram için salt okunur yanıtlar. Performans metni yalnız özel sohbete gider."""
import math
from datetime import date, datetime
from stadyum import olcum, seri


_GUN = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
_BOLUM = {
    "forum": "Forumdan bir oyuncu sorusu",
    "arama": "YouTube aramalarından oyun rehberi",
    "kart": "Oyun tarzına göre kart seçimi ve saha uygulaması",
    "soru": "X ve YouTube yorumlarından soru",
    "taktik": "Diziliş ve taktik",
    "tek": "Tek hareket",
    "komik": "Komik maç anı",
    "oyunici": "Maç içinde karar anı",
}


def _metin(s, boy=90):
    return ' '.join(s.split())[:boy] if isinstance(s, str) else ''


def _tarih(s):
    try:
        return date.fromisoformat(s).strftime('%d.%m.%Y')
    except (TypeError, ValueError):
        return ''


def program(d, gun, sd=None):
    saat = olcum._sayi(d.get("saat", 19))
    vakit = f"{saat:02d}.00 Türkiye saati" if saat is not None and saat < 24 else "Saat doğrulanamadı"
    mod = ("Yayın duraklatıldı" if d.get('aktif') is False else
           "Önce onay bekleniyor" if d.get('taslak_mod') else "Otomatik yayın")
    satir = ["Fut10 • FC 27 Ultimate Team", f"{vakit} · {mod}", ""]
    satir.append("7 günlük tahmin · kayıtlı izlenmelerle, yeni ölçüm ve kaynaklarla değişebilir.")
    for tarih, tur in seri.hafta(gun, sd or {}):
        i = tarih.weekday()
        ek = " + Futjeton.net tanıtımı" if i in seri.REKLAM_GUN else ""
        bugun = " (bugün)" if gun.weekday() == i else ""
        satir.append(f"{_GUN[i]}{bugun} · {_BOLUM.get(tur, tur)}{ek}")
    satir.extend(["", "Paket açılışı, ödül paketi ve oyuncu seçimi yayını yok.",
                  "Güncel kaynak bulunamazsa arşivden bir ders seçilir."])
    return '\n'.join(satir)


def _sayi(n, basamak, isaretli=False):
    if type(n) not in (float, int) or not math.isfinite(n) or (n < 0 and not isaretli):
        return None
    return f"{n:.{basamak}f}".rstrip('0').rstrip('.').replace('.', ',')


def _kayit(tur, o):
    veri = o.get('veri') if isinstance(o.get('veri'), dict) else {}
    ad = _metin(veri.get('baslik') or o.get('baslik'))
    tarih = _tarih(o.get('gun') or str(o.get('gun_saat', ''))[:10])
    satir = [' · '.join(filter(None, [tur, tarih]))]
    if ad:
        satir.append(ad)
    uyari = o.get('bekle')
    if uyari:
        satir.append("Kontrol uyarısı var.")
        for hata in (uyari[:5] if isinstance(uyari, list) else [uyari]):
            if _metin(hata):
                satir.append("• " + _metin(hata, 140))
    kalite = o.get('kalite')
    if not isinstance(kalite, dict) or not kalite:
        satir.append("Bu videonun ayrıntılı kontrol ölçümü kayıtlı değil.")
        return '\n'.join(satir)
    sure = _sayi(kalite.get('sure'), 2)
    if sure is not None:
        satir.append(f"Süre {sure} sn")
    ps = olcum._sayi(kalite.get('ps'))
    yon = olcum._sayi(kalite.get('yon_kare'))
    ses = _sayi(kalite.get('ses_ms'), 2, isaretli=True)
    satir.append(f"PlayStation · {ps} tuş gösterimi" if ps is not None else "PlayStation ölçümü yok.")
    satir.append(f"Hareket yönü · {yon} kare" if yon is not None else "Hareket yönü ölçümü yok.")
    satir.append(f"Ses kayması · {ses} ms" if ses is not None else "Ses kayması ölçülmedi.")
    return '\n'.join(satir)


def kontrol(d, sd):
    satir = []
    for tur, o in [('Günlük taslak', sd.get('seri_onay')), ('Özel taslak', sd.get('onay')),
                   ('Ek taslak', sd.get('ek_onay')), ('İkinci ek taslak', sd.get('ek2_onay')),
                   ('Diğer taslak', d.get('onay'))]:
        if isinstance(o, dict) and o:
            satir.append(_kayit(tur, o))
    if sd.get('kalite_blok') and not sd.get('seri_onay'):
        satir.append(_tarih(sd['kalite_blok'])+" için son üretim durdu. Otomatik yedek yayın engellendi.")
    if not satir:
        satir.append("Bekleyen taslak görünmüyor.")
    son = (sd.get('yayinlar') or {}).get(sd.get('son'))
    if isinstance(son, dict) and son:
        satir.append(_kayit('Son yüklenen video', son))
    else:
        satir.append("Son yüklenen video için kontrol kaydı yok.")
    return '\n\n'.join(satir)


def performans(sd, gun):
    """Kayıtlı veriler ayrı, izleme sayfasından gelen yeni aboneler ayrı."""
    kanal = sd.get('kanal')
    if not isinstance(kanal, str) or not kanal:
        return 'Kanal kaydı bulunamadı. İzlenme ve abone verisi doğrulanamadı.'
    takip = sd.get('abone_takip') or {}
    gunler = (takip.get('gunler') or {}) if takip.get('kanal') == kanal else {}
    gunler = {t: olcum._sayi(n) for t, n in gunler.items()
              if _tarih(t) and t <= gun.isoformat() and olcum._sayi(n) is not None}
    yayinlar = {v: row for v, row in (sd.get('yayinlar') or {}).items() if isinstance(row, dict)}
    ozet = olcum._rapor(yayinlar, gun, gunler)
    if gunler and gun.isoformat() not in gunler:
        tarih = max(gunler)
        ozet += f"\nSon kayıtlı abone sayısı · {gunler[tarih]} ({_tarih(tarih)})"
    son = []
    for kayit in reversed(list(yayinlar.values())):
        # Yüklemede yazılan başlangıç değeri 0 henüz ölçülmüş olmayabilir.
        n = olcum._sayi(kayit.get('izl'))
        ad = _metin(kayit.get('baslik'))
        if n and ad:
            sayi = format(n, ',').replace(',', '.')
            son.append(f"{ad} · {sayi} izlenme")
        if len(son) >= 3:
            break
    if son:
        ozet += '\n\nSon kayıtlı toplam izlenmeler\n' + '\n'.join(son)
    return ozet + '\n\n' + olcum._aboneler(kanal, yayinlar, gun)


def yanit(komut, d, sd, simdi):
    """Metni üretir. Gönderme veya kaydetme işlemi yapmaz."""
    if isinstance(simdi, datetime):
        if simdi.tzinfo is not None:
            simdi = simdi.astimezone(olcum.TR)
        simdi = simdi.date()
    k = str(komut).lower().strip().lstrip('/')
    if k == 'program':
        metin = program(d, simdi, sd)
    elif k == 'kontrol':
        metin = kontrol(d, sd)
    elif k == 'performans':
        metin = performans(sd, simdi)
    else:
        return ''
    return metin[:3950]
