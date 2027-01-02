"""python -m unittest stadyum.test_yayin_kamera"""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

DIZIN = Path(__file__).resolve().parent
with patch.object(sys, 'path', [str(DIZIN), *sys.path]):
    import eng
    import oynat
    import reji
    import yayin_kamera


class YayinTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Altyazı fontu ve seslendirme olmadan aynı iki pozisyonu oynat.
        with patch.object(oynat.Film, 'obekle', lambda self: None):
            cls.f = oynat.Film(str(DIZIN/'onizleme'/'mekanik-v3-demo.json'), '/yok')
        cls.t = np.arange(cls.f.N)/oynat.FPS
        cls.kare = [yayin_kamera.plan(cls.f, t) for t in cls.t]

    def test_top_kale_ve_tum_oyuncular_guvenli_alanda(self):
        gorulen = set()
        for t, (e, g, aci, uzak, diyafram, yat) in zip(self.t, self.kare):
            a = self.f.donem(t)
            e, g, yat = reji.sabitle(e, g, yat, t, self.f.sars, a)
            cam = eng.Kam(e, g, aci, roll=yat)
            aktif = next(ids for bas, ids in reversed(self.f.iz['sahne']) if bas <= t+1e-6)
            gorulen.update(aktif)
            pts = [cam.p((x,y,0)) for x in (-6,6) for y in (0,4.4)]
            bx, by, bz = cam.p(self.f.topyer(t))
            self.assertTrue(145 < bx < 935 and 325 < by < 1185 and bz > 0, t)
            for k in aktif:
                x, z = self.f.yer(k, t)
                ayak = cam.p((x,0,z))
                bas = cam.p((x,3.1,z))
                pts.extend([ayak, bas])
                if k.startswith('b'):
                    self.assertTrue(155 < ayak[1]-bas[1] < 305, (t, k))
            for x, y, z in pts:
                self.assertTrue(85 < x < 995 and 320 < y < 1210 and z > 0, (t,x,y,z))
        self.assertTrue({'gk','k4','k5','k6','b7','b9'} <= gorulen)

    def test_kesme_disinda_hiz_ve_mercek_sicramaz(self):
        kes = [self.f.donem(t) for t in self.t]
        self.assertEqual(len(set(kes)), 2)
        for bas in set(kes):
            kare = [k for k, a in zip(self.kare, kes) if a==bas]
            self.assertEqual(len({k[2] for k in kare}), 1)
            for e, g, aci, uzak, diyafram, yat in kare:
                self.assertAlmostEqual(np.linalg.norm(g-e), uzak)
                self.assertTrue(e[1] > 8 and yat == 0 and 0 < diyafram < .03)
            for eksen in (0,1):
                yol = np.array([k[eksen] for k in kare])
                self.assertLess(np.linalg.norm(np.diff(yol,axis=0),axis=1).max(), .30)
                self.assertLess(np.linalg.norm(np.diff(yol,n=2,axis=0),axis=1).max(), .022)

    def test_tekrar_ayni_kadraj_yeni_sorgu_yok(self):
        with patch.object(self.f, 'topyer', side_effect=AssertionError('önbellek kaçtı')):
            for t, eski in zip(self.t[::-1], self.kare[::-1]):
                for x, y in zip(yayin_kamera.plan(self.f,t), eski):
                    np.testing.assert_allclose(x, y)


if __name__ == '__main__':
    unittest.main()
