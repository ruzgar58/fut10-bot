"""PlayStation ipuçlarının top olayı ve görüntüyle eşzamanlılığı."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
try:
    from oynat import Film, Kam
    import yayin
finally:
    sys.path.pop(0)


def bolum(ad='karar-ikiye-bir', sure=(2.7, 2.7, 2.3, 4.3)):
    with patch.object(Film, 'oku', lambda _, i: (np.ones(round(1000*sure[i])), 1000)):
        film = Film(str(D / 'bolumler' / (ad + '.json')))
    film.v['yarin'] = 'YARIN 19.00 • TAKTİK'
    return film


def bildirim(f, an, rp=None):
    if rp:
        a, b = rp['k']
        t = rp['t'] + (rp['bit']-rp['t'])*(an-a)/(b-a)
        assert rp['t'] <= t < rp['bit']
        kamera = f.tek(dict(rp['kamera'], t=a), an, b)
    else:
        t = an
        kamera, _ = f.kamera(an)
    cam = Kam(*kamera[:3])
    f._nk = [(k, f.yer(k, an)) for k in f.iz if k != 'sahne']
    cizilen = []
    yayin.tus_goster(f, None, cam, t, an, rp, lambda _, *args: cizilen.append(args),
                     lambda key, fn: key)
    assert len(cizilen) == 1, (f.v['id'], t, an, cizilen)
    (tip, tus, vurgu), x, y, al, boy = cizilen[0]
    assert tip == 'ps' and al > 0
    assert 170*boy < x < 1080-170*boy and 200+59*boy < y < 1360-59*boy
    if rp and f.v.get('yayin') == 'karar':
        assert y-59*boy > 390
    noktalar = [f.topyer(an)]
    for _, p in f._nk:
        noktalar.extend((p[0], h, p[1]) for h in (0., 1.6, 3.2))
    for nokta in noktalar:
        u, v, z = cam.p(nokta)
        assert z <= 0 or abs(u-x) > 170*boy+16 or abs(v-y) > 59*boy+16
    return tus, vurgu, (x, y), boy


class TusTest(unittest.TestCase):
    def test_analog_ilk_genis_aciyla_gelir(self):
        f = bolum()
        t = f.kam[1]['t']
        self.assertIsNone(yayin._ps_olay(f, t-.02))
        self.assertEqual(bildirim(f, t+.3)[:2], ('SOL ANALOG', False))
        self.assertIsNone(yayin._ps_olay(f, t+1.36))

    def test_hazirlik_temas_tekrar_ve_sabit_yer(self):
        for sure in [(1.99, 2.46, 1.97, 3.02), (2.7, 2.7, 2.3, 4.3), (3.4, 3.89, 3.5, 5.2)]:
            f = bolum(sure=sure)
            for q, tus, rp in zip((f.top[1], f.top[3]), ('ÇARPI', 'DAİRE'), f.tek_):
                with self.subTest(sure=sure, tus=tus):
                    zaman = q['t']
                    self.assertIsNone(yayin._ps_olay(f, zaman-.50))
                    self.assertIsNone(yayin._ps_olay(f, zaman+.28))
                    self.assertEqual(yayin._ps_olay(f, zaman), (tus, 1., 1.))
                    for tekrar in (None, rp):
                        kareler = [bildirim(f, zaman+dt, tekrar) for dt in (-.46, -.31, 0, .21, .25)]
                        self.assertEqual([k[:2] for k in kareler],
                                         [(tus, v) for v in (False, False, True, False, False)])
                        self.assertEqual(len({k[2] for k in kareler}), 1)
                        self.assertGreater(kareler[2][3], kareler[1][3])

    def test_kaptirilan_pasin_tusu_sadece_pasi_verirken(self):
        f = bolum('karar-erken-pas')
        pas = f.top[1]
        for rp in (None, f.tek_[0]):
            self.assertEqual(bildirim(f, pas['t'], rp)[:2], ('ÇARPI', True))
        self.assertIsNone(yayin._ps_olay(f, f.top[2]['t']))
        pas.pop('ps')
        self.assertIsNone(yayin._ps_olay(f, pas['t']))

    def test_isaretsiz_celiski_ve_panelde_tus_yok(self):
        f = bolum()
        f.v['id'] = 'baska-bolum'
        pas, sut = f.top[1], f.top[3]
        for q, tus in ((pas, 'ÇARPI'), (sut, 'DAİRE')):
            q.pop('ps', None)
            self.assertIsNone(yayin._ps_olay(f, q['t']))
            q['ps'] = tus
            self.assertEqual(yayin._ps_olay(f, q['t'])[0], tus)
            for panel in (f.kmb, f.tus):
                panel.append({'t': q['t']})
                self.assertIsNone(yayin._ps_olay(f, q['t']))
                panel.clear()
            for fark in ({'hafif': True}, {'vuran': 'k4'}, {'ps': 'ÜÇGEN'}, {'sure': 0}):
                with patch.dict(q, fark):
                    self.assertIsNone(yayin._ps_olay(f, q['t']))
        for q, fark in ((pas, {'ps': 'DAİRE'}), (sut, {'ps': 'ÇARPI'}),
                        (pas, {'yuk': 2}), (sut, {'hedef': [2, 12]})):
            with patch.dict(q, fark):
                self.assertIsNone(yayin._ps_olay(f, q['t']))

    def test_vektor_tuslar_temas_sirasinda_ayri_gorunur(self):
        for tus in ('ÇARPI', 'DAİRE'):
            hazir, temas = [np.asarray(yayin._ps_levha(tus, k)) for k in (False, True)]
            self.assertEqual(hazir.shape, (118, 340, 4))
            self.assertGreater(np.count_nonzero(hazir[:, :120] != temas[:, :120]), 5000)
            np.testing.assert_array_equal(hazir[:, 125:], temas[:, 125:])


if __name__ == '__main__':
    unittest.main()
