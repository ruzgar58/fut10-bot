"""Gövde, top ve ayak yönünü tek zaman çizgisinde doğrula."""
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
try:
    import oynat
finally:
    sys.path.pop(0)


def sahne(yol):
    f = oynat.Film.__new__(oynat.Film)
    f.TOP = float(yol[-1][0]) + .3
    f.kes = [0.]
    f.iz = {'b10': yol, 'sahne': [(0., {'b10'})]}
    f.v = {'rakip_savunur': True}
    f.bak = {'b10': [(0., [0., 60.])]}
    f.top = [{'t': 0., 'kim': 'b10'}]
    f.portre = ()
    f.poz = {}
    f.tah = []
    f.ciz = []
    return f


def ileri(y):
    return np.array([math.sin(y), math.cos(y)])


class YonTest(unittest.TestCase):
    def test_yavaslama_durma_ve_esiklerde_geriye_bakmaz(self):
        f = sahne([(0, 0., 36.), (1, 0., 30.), (2, .01, 28.8),
                   (3, -.01, 28.2), (4, -.01, 28.2), (5, 0., 22.)])
        for t in np.arange(0., 5., .05):
            y = f.govde_yonu('b10', t)
            self.assertLess(math.cos(y), -.99)
            d = f.topyer(t)[[0, 2]] - f.yer('b10', t)
            self.assertGreater(d @ ileri(y), .7)

    def test_tam_donus_sirali_ve_ters_cizimde_ayni(self):
        f = sahne([(0, 0., 34.), (2, 0., 24.), (4, 0., 34.)])
        ts = np.arange(1., 3., 1/30)
        y = [f.govde_yonu('b10', t) for t in ts]
        self.assertLess(np.abs(np.diff(np.unwrap(y))).max(), .50)
        self.assertLess(math.cos(y[0]), -.99)
        self.assertGreater(math.cos(y[-1]), .99)
        np.testing.assert_allclose(y, [f.govde_yonu('b10', t) for t in ts[::-1]][::-1])

    def test_kesmede_eski_yon_tasinmaz(self):
        f = sahne([(0, 0., 34.), (1.999, 0., 24.), (2., 0., 31.), (4, 0., 35.)])
        f.kes.append(2.)
        f.top.append({'t': 2., 'kim': 'b10'})
        self.assertLess(math.cos(f.govde_yonu('b10', 1.998)), -.99)
        self.assertGreater(math.cos(f.govde_yonu('b10', 2.)), .99)

    def test_calimda_cizilen_govde_ve_top_ayni_yonde(self):
        f = sahne([(0, 0., 34.), (2, 0., 33.), (4, .1, 32.)])
        with patch.object(oynat, 'fig', side_effect=lambda *a, **kw: a), patch.object(f, 'ekip_ciz', return_value=[]):
            for ad, (_, sure) in oynat.insan.CALIM.items():
                f.top = [{'t': 0., 'kim': 'b10', 'calim': ad}]
                for t in np.linspace(0, sure, 9):
                    yaw = f.oyuncular(t)[0][4]
                    delta = f.topyer(t)[[0, 2]] - f.yer('b10', t)
                    self.assertAlmostEqual(yaw, f.govde_yonu('b10', t))
                    self.assertGreater(delta @ ileri(yaw), .58)

    def test_ters_pasta_donus_tarafi_degisir_gibi_sicramaz(self):
        f = oynat.Film(str(D/'bolumler'/'soru-iki-sifir.json'), '/yok')
        pas = next(q for q in f.top if q.get('hedef') == 'b6')
        ts = np.arange(pas['t']-.29, pas['t'], 1/30)
        yaw = [f.govde_yonu('b8', t) for t in ts]
        self.assertLess(np.abs(np.diff(np.unwrap(yaw))).max(), .6)

    def test_pas_temasi_ve_topu_birakinca_ozgur_bakis(self):
        f = sahne([(0, 0., 34.), (4, 0., 20.)])
        f.top.append({'t': 2., 'hedef': [10., 27.], 'sure': .65})
        p = f.yer('b10', 2.)
        b = f.ayak('b10', 2.)[[0, 2]]
        np.testing.assert_allclose(b-p, [1.15, .19], atol=1e-5)
        self.assertAlmostEqual(f.govde_yonu('b10', 2.), math.pi/2)
        self.assertGreater(math.cos(f.govde_yonu('b10', 3.)), .99)


if __name__ == '__main__':
    unittest.main()
