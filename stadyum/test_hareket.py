"""Kaleci ve vuruş hareketlerinin gerçek iskelet üzerinde denetimi."""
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


def eklemler(ad, p, roll=0.):
    m = I.hazir(ad, p, 4., don=roll).reshape(22, 3, 4)
    return m[:, :, 3] + np.einsum('kij,kj->ki', m[:, :, :3], I.BP)


class HareketTest(unittest.TestCase):
    def test_kaleci_iki_yone_esit_uzanir(self):
        ayna = [0, 1, 2, 3, 4, 5, 10, 11, 12, 13, 6, 7, 8, 9,
                18, 19, 20, 21, 14, 15, 16, 17]
        for roll in np.linspace(0., 1.52, 55):
            p = min(1., roll/1.28)
            sol = eklemler('ucus', p, -roll)
            sag = eklemler('ucus', p, roll)
            np.testing.assert_allclose(sag * [-1., 1., 1.], sol[ayna], atol=1e-5)
        itis = eklemler('ucus', .2, .26)
        uzan = eklemler('ucus', 1., 1.28)
        self.assertLess(itis[13, 0], -.65)
        self.assertLess(itis[16, 1], itis[20, 1])
        self.assertGreater(uzan[16, 1] - uzan[20, 1], .25)
        self.assertGreater(min(uzan[[9, 13], 1]) - uzan[5, 1], .35)

    def test_iniste_forma_ve_eldiven_cimin_ustunde(self):
        # C motorundaki dört ağırlıklı dönüşümü bu kez tüm köşelere uygula.
        ag = I.ag(12, 0, 3)
        for yon in (-1, 1):
            for r in (1.50, 1.51, 1.52):
                a = r * yon
                m = I.hazir('ucus', 1., 4., don=a).reshape(22, 3, 4)
                v = sum((m[k, :, 3] + np.einsum('kij,kj->ki', m[k, :, :3], ag['V'])) * w[:, None]
                        for k, w in zip(ag['I'].T, ag['W'].T))
                yuk = .26 + (v @ [math.sin(a), math.cos(a), 0.]) * 1.62 * I.KISI['gk'][5]
                self.assertGreaterEqual(yuk.min(), -.01)
                self.assertLess(yuk.min(), .075)

    def test_sut_kurulma_ve_savurma(self):
        kur, temas, bitir = [eklemler('sut', p) for p in (.2, .24/.58, .61)]
        self.assertGreater(kur[20, 1], .65)
        self.assertGreater(kur[9, 2] - kur[13, 2], .75)
        self.assertGreater(temas[9, 0] - temas[13, 0], 1.)
        self.assertGreater(bitir[13, 2] - bitir[9, 2], .95)
        self.assertGreater(bitir[5, 2], .10)
        self.assertGreater(bitir[20, 1], .61)

    def test_mudahalede_zit_kol_ve_bacak(self):
        son = eklemler('hamle', 1.)
        self.assertGreater(son[20, 2] - son[16, 2], 1.)
        self.assertGreater(son[9, 2] - son[13, 2], .6)
        self.assertGreater(son[0, 0], .08)


if __name__ == '__main__':
    unittest.main()
