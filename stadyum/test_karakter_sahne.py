"""Elle çalıştır: FUT10_YUZ_ATLASI=/özel/kadro.png python -B stadyum/test_karakter_sahne.py -v

V5 için --duello ekle. Seçilen önizlemedeki gerçek kamera ile poz verilmiş ağları ölçer. Ses okuyup
üretmez, piksel veya video işlemez. Otomatik test keşfinde motoru yüklemez.
"""
from pathlib import Path
import os
import sys
import unittest
from unittest.mock import patch


DIZIN = Path(__file__).resolve().parent
DUELLO = __name__ == "__main__" and "--duello" in sys.argv
if DUELLO: sys.argv.remove("--duello")
DEMO = DIZIN / "onizleme" / ("duello-v5-demo.json" if DUELLO else "karakter-v4-demo.json")


class Kadraj(Exception):
    """Film.kare içindeki son kamera ve oyuncu seçiminde çizimi durdur."""


def yakala(kamera, oyuncular, top, *_args, **_kwargs):
    raise Kadraj(kamera, oyuncular, top)


@unittest.skipUnless(__name__ == "__main__", "Önizleme özel varlıklarla elle denetlenir")
class KarakterSahnesi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not Path(os.environ.get("FUT10_YUZ_ATLASI", "")).is_file():
            raise unittest.SkipTest("FUT10_YUZ_ATLASI özel dosyası belirtilmedi")
        cls.addClassCleanup(setattr, sys, "path", sys.path)
        sys.path = [str(DIZIN), *sys.path]
        import eng
        import kontrol
        import oynat
        cls.eng, cls.kontrol, cls.oynat = eng, kontrol, oynat
        # Statik Montserrat dosyasında değişken ağırlık ekseni bulunmaz.
        # Sadece o durumda, aynı fontu dosyada kayıtlı ağırlıkla kullan.
        try:
            eng.mont(66, 900)
        except OSError:
            eksen = patch.object(eng.ImageFont.FreeTypeFont, "set_variation_by_axes",
                                 lambda self, axes: None)
            eksen.start()
            cls.addClassCleanup(eksen.stop)
        with patch.object(oynat.Film, "oku", return_value=None):
            cls.f = oynat.Film(str(DEMO))

    def test_senaryo(self):
        self.assertEqual(self.kontrol.senaryo(str(DEMO), self.f), [])
        self.assertEqual(self.f.kalite["fizik_kare"], 252)

    def test_bitirisler(self):
        import numpy as np

        f = self.f
        sutlar = [q for q in f.top if isinstance(q.get("hedef"), list)]
        self.assertEqual([q["stil"] for q in sutlar], ["plase"] if DUELLO else ["plase", "asirtma"])
        self.assertEqual([f.donem(q["t"]) for q in sutlar], f.kes[1:] if DUELLO else f.kes)
        for q in sutlar:
            with self.subTest(stil=q["stil"]):
                a, b = q["t"], q["t"] + q["sure"]
                self.assertLess(b, f.TOP)
                self.assertEqual(f.donem(a), f.donem(b))
                p = np.array([f.topyer(t) for t in np.linspace(a, b, 101)])
                # Silindirik direklerin iç yüzü ve topun yarıçapı için pay bırak.
                gecis = np.flatnonzero((p[:-1, 2] > 0) & (p[1:, 2] <= 0))
                self.assertEqual(len(gecis), 1)
                i = gecis[0]
                gol = p[i] + (p[i+1]-p[i]) * p[i, 2]/(p[i, 2]-p[i+1, 2])
                self.assertTrue(abs(gol[0]) < 5.6 and .26 < gol[1] < 4., gol)
                if q["stil"] == "asirtma":
                    self.assertGreater(p[:, 1].max(), 4.)
                else:
                    d = p[-1]-p[0]
                    sapma = (p[:, 0]-p[0, 0])*d[2] - (p[:, 2]-p[0, 2])*d[0]
                    self.assertGreater(abs(sapma).max()/np.hypot(d[0], d[2]), 1.)

    def test_252_kare_tum_oyuncular_kale_top(self):
        import numpy as np
        from itertools import product

        f, O, E = self.f, self.oynat, self.eng
        self.assertEqual((f.N, O.FPS), (252, 30))
        self.assertTrue(f.v.get("karakter_v4"))
        portreler = set(f.v["kadro_portre"])
        self.assertTrue(portreler)
        kale = np.array(list(product((-6.13, 6.13), (0., 4.53), (-.13, .13))))
        top_kutu = np.array(list(product((-.265, .265), repeat=3)))
        say = hakem = hakem_disarida = 0
        gorulen = set()
        # Saha çizim katmanı izdüşümü etkilemez. Film.kare'nin normal
        # hareket, kamera, sarsıntı ve görünürlük kararları korunur.
        with patch.object(O, "ciz", yakala), patch.object(O, "Zem"), \
                patch.dict(O.insan._st, clear=True):
            for i in range(f.N):
                t = i / O.FPS
                with self.assertRaises(Kadraj) as sonuc:
                    f.kare(t)
                kam, oyuncular, top = sonuc.exception.args
                self.assertEqual((kam.W, kam.H), (1080, 1920))
                self.assertEqual(f._tip, "yayin_genis", i)
                aktif = next(ids for a, ids in reversed(f.iz["sahne"]) if a <= t+1e-6)
                beklenen = [(k, "portre") if k in portreler else k for k in aktif]
                kimlikler = [E.YUVA[o.mesh][0] for o in oyuncular]
                # Motorun eklediği saha hakemi, JSON'da yer alan oyunculardan
                # ayrı bir figür. Konumunu da ölç, kadraj dışı sayısını bildir.
                if "hk" in kimlikler and "hk" not in aktif:
                    beklenen.append("hk")
                self.assertCountEqual(kimlikler, beklenen)
                gorulen.update(aktif)
                eksen = np.column_stack((kam.r, -kam.u, kam.f))

                def denetle(ad, noktalar):
                    xyz = (noktalar - kam.e) @ eksen
                    self.assertTrue(np.isfinite(xyz).all() and xyz[:, 2].min() > .06,
                                    (i, ad, "kamera arkası"))
                    xy = xyz[:, :2] * (kam.k/xyz[:, 2:]) + (540, 960)
                    sol, ust = xy.min(axis=0)
                    sag, alt = xy.max(axis=0)
                    guvenli = sol > 85 and sag < 995 and ust > 320 and alt < 1210
                    if ad != "hk" or ad in aktif:
                        self.assertTrue(guvenli, (i, ad, sol, ust, sag, alt))
                    return guvenli

                denetle("kale", kale)
                denetle("top", top_kutu + top)
                for o in oyuncular:
                    kim, v, _ = E.YUVA[o.mesh]
                    donus = np.asarray(o.M).reshape(3, 3)
                    icerde = denetle(kim, v @ donus.T * o.scale + np.asarray(o.pos))
                    if kim == "hk" and kim not in aktif:
                        hakem += 1
                        hakem_disarida += int(not icerde)
                    else:
                        say += 1
        self.assertEqual(gorulen, set(f.iz) - {"sahne"})
        self.assertTrue(portreler <= gorulen)
        print(f"\n{f.N} kare, {say} oyuncu konumu, {len(gorulen)} oyuncu, "
              f"{f.N} top ve kale izdüşümü. Otomatik hakem için güvenli alan "
              f"dışındaki kare sayısı {hakem_disarida}/{hakem}.")


if __name__ == "__main__":
    unittest.main()
