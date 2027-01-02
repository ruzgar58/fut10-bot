"""Dikey futbol yayın planı. Sahne değişiminde eski hareketi taşımadan takip."""
import math
import numpy as np

# 1080×1920. Üstte skora, altta kontrol paneline yer bırak.
_SOL, _SAG, _UST, _ALT = 114., 966., 351., 1172.
_FOV = .91
_ODAK = 960. / math.tan(_FOV * .5)


def _kapsa(noktalar, eksen):
    """Kamera eksenlerinde tüm noktalar için perspektif sınırları birlikte çöz."""
    x, y, z = eksen @ np.asarray(noktalar).T
    # nokta x' = k*(x - merkez_x)/(z - göz_z). Her eksende kameranın
    # izinli merkez aralığını çıkar, iki aralığın da dolu olduğu en yakın
    # göz_z değerini seç. Her karede merceği açıp kapatmak gerekmez.
    sol, sag = (_SOL-540)/_ODAK, (_SAG-540)/_ODAK
    alt, ust = (960-_ALT)/_ODAK, (960-_UST)/_ODAK
    x0, x1 = (x-sag*z).max(), (x-sol*z).min()
    y0, y1 = (y-ust*z).max(), (y-alt*z).min()
    ez = min((x1-x0)/(sag-sol), (y1-y0)/(ust-alt), z.min()-19.)
    ex = (x0+x1 + (sag+sol)*ez)*.5
    ey = (y0+y1 + (ust+alt)*ez)*.5
    return [ex, ey, ez, (z.max()+z.min())*.5-ez]


def _hesapla(f, a):
    son = min([x for x in f.kes if x > a+1e-6] + [f.TOP])
    b = max(a, son-.003)
    zaman = np.linspace(a, b, max(2, math.ceil((b-a)*8)+1))
    # Topun geldiği kanat açıyı belirler. Şutta eksen tersine dönmez.
    taraf = -1 if f.top and f.topyer(a)[0] < 0 else 1
    aci, egim = math.radians(11*taraf), math.radians(26)
    c, s = math.cos(aci), math.sin(aci)
    h, v = math.cos(egim), math.sin(egim)
    eksen = np.array([[c, 0, -s], [-s*v, h, -c*v], [-s*h, -v, -c*h]])
    kareler = []
    for t in zaman:
        pts = [(x, y, 0.) for x in (-6.15, 6.15) for y in (0., 4.5)]
        if f.top:
            pts.append(f.topyer(t))
        for k in next(ids for bas, ids in reversed(f.iz['sahne']) if bas <= t+1e-6):
            p = f.yer(k, t)
            if p is not None:
                x, z = p
                pts.extend([(x+dx,y,z) for dx in (-.9,.9) for y in (0.,3.8)])
        kareler.append(_kapsa(pts, eksen))

    # Simetrik filtre hızlanan koşuyu önceden karşılar, kesmenin karşı
    # tarafından kare almaz. Çekim sondan da işlense kadraj aynıdır.
    yarim = 6
    w = np.hanning(2*yarim+1)
    pad = np.pad(kareler, ((yarim,yarim),(0,0)), mode='edge')
    yol = np.array([np.convolve(col, w/w.sum(), mode='valid') for col in pad.T])
    return zaman, yol, eksen


def plan(f, t):
    """Film.tek ile aynı sırada göz, hedef, açı, netlik, diyafram ve yatış."""
    a = f.donem(t)
    if not hasattr(f, '_yayin_yollari'):
        f._yayin_yollari = {}
    if a not in f._yayin_yollari:
        f._yayin_yollari[a] = _hesapla(f, a)
    zaman, yol, eksen = f._yayin_yollari[a]
    # Catmull-Rom eğrisi anahtar karelerde hız sıçramasını önler.
    n = len(zaman)-1
    k = np.interp(t, zaman, np.arange(n+1))
    i = min(int(k), n-1)
    u = k-i
    p, q = yol[:, i], yol[:, i+1]
    m = .5*(q-yol[:, i-1]) if i else q-p
    h = .5*(yol[:, i+2]-p) if i+2 <= n else q-p
    x, y, z, uzak = p + u*(m + u*(3*(q-p)-2*m-h + u*(2*(p-q)+m+h)))
    goz = np.array([x, y, z]) @ eksen
    return [goz, goz + uzak * eksen[2], _FOV, uzak, .012, 0.]
