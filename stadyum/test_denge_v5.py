"""python -B -m unittest stadyum.test_denge_v5"""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

with patch.object(sys, 'path', [str(Path(__file__).resolve().parent), *sys.path]):
    import insan as I


def iskelet(ad, p, v=6., **kw):
    mat = I.hazir(ad, p, v, **kw).reshape(22, 3, 4)
    d = mat[:, :, :3]
    return d, mat[:, :, 3] + np.einsum('kij,kj->ki', d, I.BP)


class DengeTest(unittest.TestCase):
    def saglam(self, d, x):
        self.assertTrue(np.isfinite(x).all())
        np.testing.assert_allclose(np.linalg.det(d), 1., atol=1e-5)
        boy = np.linalg.norm(x[1:] - x[I.UST[1:]], axis=1)
        np.testing.assert_allclose(boy, np.linalg.norm(I.OF[1:], axis=1), atol=1e-5)

    def test_iki_yonde_omuz_ayaklari_oynatmaz(self):
        for ad in ('depar_top', 'kos', 'kontrollu', 'dur'):
            for p in np.arange(0., 1., 1/12):
                d0, x0 = iskelet(ad, p, don=.14)
                for yon, kol in ((1, 7), (-1, 11)):
                    d, x = iskelet(ad, p, don=.14, temas=yon)
                    self.saglam(d, x)
                    np.testing.assert_array_equal(x[14:], x0[14:])
                    np.testing.assert_array_equal(d[14:], d0[14:])
                    np.testing.assert_array_equal(x[0], x0[0])
                    self.assertTrue(.10 < yon*(x[5, 0]-x0[5, 0]) < .20)
                    self.assertGreater(yon*(x[kol+1, 0]-x[kol, 0]), .13)
                    self.assertGreater(yon*(x[kol+2, 0]-x[kol, 0]), .20)

    def test_toparlanma_gecise_sizmaz(self):
        # Eşit hız ve poz geçmişi. Yük sıfırlandığında geçiş durumları da
        # birebir aynı olmalı; önceki pozdaki temas önbellekte kalmamalı.
        with patch.dict(I._st, clear=True):
            for i in range(31):
                t = i/30
                ad = 'depar_top' if i < 15 else 'kos'
                g = np.sin(np.pi*i/22)**2 if i < 22 else 0.
                a = I.hazir(ad, t*1.4, 7., anahtar='a', t=t, temas=g)
                b = I.hazir(ad, t*1.4, 7., anahtar='b', t=t)
                if i >= 22:
                    np.testing.assert_array_equal(a, b)
                if i == 15:
                    self.assertGreater(np.linalg.norm(a-b), .3)

    def test_ayakta_mudahale_yuk_aktarimi_ve_destek(self):
        for ad, destek, vuran, yon in (('ayak_mudahale', 16, 20, -1),
                                     ('ayak_mudahale_sol', 20, 16, 1)):
            kareler = []
            for p in np.linspace(0, 1, 101):
                d, x = iskelet(ad, p)
                self.saglam(d, x)
                kareler.append(x)
            a = np.array(kareler)
            # Hem bilek hem ayak ucu sabit. Hiçbir kemik yere gömülmez.
            self.assertLess(np.ptp(a[:, destek:destek+2], axis=0).max(), 5e-6)
            self.assertGreaterEqual(a[:, :, 1].min(), -1e-5)
            self.assertGreater(-yon*a[19, 0, 0], .05)
            self.assertGreater(a[0, 0, 1] - a[48, 0, 1], .07)
            uc = a[:, vuran+1]
            self.assertEqual(uc[:, 2].argmax(), 48)
            self.assertTrue(.78 < uc[48, 2] < .85)
            self.assertTrue(.02 < uc[48, 1] < .08)
            self.assertGreater(yon*uc[48, 0], .10)
            self.assertLess(np.linalg.norm(np.diff(a, axis=0), axis=2).max(), .045)
            np.testing.assert_allclose(a[0], a[-1], atol=1e-6)

    def test_girdi_sinirlari(self):
        for yon in (1, -1):
            np.testing.assert_array_equal(I.hazir('kos', .1, 6., temas=yon*10),
                                          I.hazir('kos', .1, 6., temas=yon))
        for p, uc in ((-.2, 0.), (1.4, 1.)):
            np.testing.assert_array_equal(I.hazir('ayak_mudahale', p, 1.),
                                          I.hazir('ayak_mudahale', uc, 1.))


if __name__ == '__main__':
    unittest.main()
