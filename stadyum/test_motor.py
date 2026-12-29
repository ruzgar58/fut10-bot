"""Gerçek iskelet üzerinde hareket testleri. python -m unittest stadyum.test_motor"""
import math
import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
try:
    import insan as I
finally:
    sys.path.pop(0)


def eklemler(*args, **kwargs):
    """C derileyiciye giden matrislerden dünya öncesi eklem konumlarını çöz."""
    m = I.hazir(*args, **kwargs).reshape(22, 3, 4)
    d = m[:, :, :3]
    p = m[:, :, 3] + np.einsum('kij,kj->ki', d, I.BP)
    return d, p


class MotorTest(unittest.TestCase):
    def setUp(self):
        I._st.clear()
        self.addCleanup(I._st.clear)

    def test_uzunluk_ve_donus(self):
        # Tüm pozlar ve aralarındaki gerçek kare geçişleri.
        hareketler = ('bekle', 'yuru', 'kos', 'sur', *I.CALIM, 'sut', 'dur',
                      'kaleci', 'ucus', 'hamle', 'yikil', 'diz', 'sevinc')
        uzunluk = np.linalg.norm(I.OF[1:], axis=1)
        for j, ad in enumerate(hareketler):
            with self.subTest(ad=ad):
                for k in range(21):
                    d, p = eklemler(ad, k/20, 5, .6, 'oyuncu', (21*j+k)/30)
                    self.assertTrue(np.isfinite(p).all())
                    self.assertLess(abs(d @ d.transpose(0, 2, 1) - np.eye(3)).max(), 1e-5)
                    self.assertLess(abs(np.linalg.det(d) - 1).max(), 1e-5)
                    l = np.linalg.norm(p[1:] - p[I.UST[1:]], axis=1)
                    self.assertLess(abs(l - uzunluk).max(), 1e-5)

    def test_virajda_zemin(self):
        for ad in ('kos', 'yuru', 'sur', 'dur', 'sut'):
            for r in (-.22, 0., .22):
                for f in np.linspace(0, 1, 29):
                    _, p = eklemler(ad, f, 4., don=r)
                    y = math.cos(r)*p[:, 1] + math.sin(r)*p[:, 0]
                    alt = min(y[17], y[21], y[16]-.085*math.cos(r), y[20]-.085*math.cos(r))
                    self.assertGreaterEqual(alt, -1e-6)
                    if ad in ('dur', 'sut', 'yuru'):
                        self.assertAlmostEqual(alt, 0., places=5)

    def test_topa_dokunus_ve_dongu(self):
        # Film.ayak ile aynı ölçüler. Faz 0'da parmak topun arka yüzeyine gelir.
        top = np.array([0., .30, .72])
        for hiz in (.9, 2.7, 4.4, 9.):
            pozlar = np.array([eklemler('sur', f, hiz)[1] for f in np.linspace(0, 1, 101)])
            mesafe = np.linalg.norm(pozlar[0, 17] * 1.62 - top)
            self.assertAlmostEqual(mesafe, .30, delta=.025)
            self.assertLess(abs(pozlar[0] - pozlar[-1]).max(), 1e-6)
            self.assertLess(np.linalg.norm(np.diff(pozlar, axis=0), axis=2).max(), .055)

    def test_sut_zamanlamasi_ve_aynalama(self):
        geride, temas, savurma = [eklemler('sut', f, 5.)[1] for f in (.20, .24/.58, .62)]
        self.assertLess(geride[20, 2], -.5)
        self.assertAlmostEqual(temas[20, 2], .43, delta=.01)
        self.assertGreater(savurma[20, 2], .65)
        self.assertGreater(temas[0, 0], .05)
        self.assertAlmostEqual(temas[16, 0], .15, places=4)
        self.assertAlmostEqual(temas[17, 1], 0., places=5)
        sol, sag = [eklemler(ad, .5, 3.)[1] for ad in ('sahte', 'sahte-')]
        self.assertAlmostEqual(sol[0, 0], -sag[0, 0], places=5)
        np.testing.assert_allclose(sol[16] * [-1, 1, 1], sag[20], atol=1e-5)

    def test_bakis_kare_hizindan_bagimsiz(self):
        son = []
        for fps in (15, 24, 30, 60):
            eklemler('kos', 0, 5., 0., fps, 0.)
            for k in range(1, fps+1):
                d, _ = eklemler('kos', k/fps, 5., 1., fps, k/fps)
            son.append(d[5])
        self.assertLess(np.ptp(son, axis=0).max(), 1e-6)

    def test_depar_diz_topuk_ve_kol_surusu(self):
        def dongu(hiz):
            p = np.array([eklemler('kos', f, hiz)[1] for f in np.linspace(0, 1, 101)])
            self.assertLess(np.linalg.norm(np.diff(p, axis=0), axis=2).max(), .05)
            self.assertLess(np.linalg.norm(np.diff(p[:, 5], axis=0), axis=1).max(), .012)
            np.testing.assert_allclose(p[0], p[-1], atol=1e-6)
            return p - p[:, 0:1]

        kosu, depar = dongu(4.), dongu(8.)
        for kol, diz, bilek in ((9, 15, 16), (13, 19, 20)):
            self.assertLess(np.corrcoef(kosu[:, kol, 2], kosu[:, diz, 2])[0, 1], -.8)
            self.assertGreater(np.ptp(kosu[:, kol, 2]), .55)
            self.assertGreater(depar[:, diz, 2].max(), kosu[:, diz, 2].max() + .035)
            self.assertGreater(depar[:, bilek, 1].max(), kosu[:, bilek, 1].max() + .05)

    def test_hizlanirken_one_egilme_ve_kesme(self):
        def egim(yon):
            z = []
            for k in range(10):
                v = 5. + yon*(k-9)*.33
                _, p = eklemler('kos', .25, v, 0., yon, k/30)
                z.append(p[5, 2] - p[0, 2])
            self.assertLess(abs(np.diff(z)).max(), .025)
            return z[-1]
        self.assertGreater(egim(1) - egim(-1), .07)
        # Sahne atlandığında önceki ivme bir sonraki sahneye taşınmamalı.
        _, yeni = eklemler('kos', .25, 5., 0., 1, 9.)
        np.testing.assert_allclose(yeni, eklemler('kos', .25, 5.)[1], atol=1e-6)

    def test_savunmada_agirlik_destek_ayaginda(self):
        for f, basan, kalkan in ((.25, 20, 16), (.75, 16, 20)):
            _, p = eklemler('dur', f, 3.5)
            self.assertGreater(p[kalkan, 1] - p[basan, 1], .08)
            self.assertGreater(abs(p[0, 0]), .07)
            self.assertGreater(p[0, 0]*p[basan, 0], 0.)
            self.assertLess(p[0, 1], .78)
            self.assertGreater(p[9, 0] - p[13, 0], .85)


if __name__ == '__main__':
    unittest.main()
