"""FUT Champions ikiye bir hücumu. Ağ, ses hizmeti veya kanal kullanmaz."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
try:
    import kontrol
    from oynat import Film, Kam
finally:
    sys.path.pop(0)

YOL = D / 'bolumler' / 'karar-erken-pas.json'
SURELER = [(1.47, 1., 1.28, 2.01), (2.02, 1.7, 2.1, 3.58), (3.18, 2.63, 2.97, 4.21)]


def ornek(sure):
    with patch.object(Film, 'oku', lambda _, i: (np.ones(round(1000 * sure[i])), 1000)):
        return Film(str(YOL))


class ErkenPas(unittest.TestCase):
    def test_ayni_hucum_farkli_sonuc(self):
        once = json.loads(YOL.read_text(encoding='utf-8'))
        sonra = json.loads((YOL.parent / 'karar-ikiye-bir.json').read_text(encoding='utf-8'))
        self.assertEqual(once['bolumler'][0]['oyuncular'], sonra['bolumler'][0]['oyuncular'])
        self.assertEqual(once['skor']['skor'], sonra['skor']['skor'])
        self.assertNotIn('gol', once['skor'])
        self.assertNotIn('yayin', once)
        self.assertIn('FUT Champions', once['baslik'])
        self.assertEqual(once['bolumler'][0]['kamera'][0]['tip'], 'saha')
        self.assertEqual(sonra['bolumler'][2]['top'][0]['hedef'], 'b7')

    def test_pas_kesilir_ve_tekrar_ayni_ani_kapsar(self):
        for sure in SURELER:
            with self.subTest(sure=sure):
                f = ornek(sure)
                sahip, pas, rakip = f.top
                self.assertEqual((sahip['kim'], pas['hedef'], rakip['kim']), ('b10', 'k4', 'k4'))
                self.assertAlmostEqual(pas['t'], f.z(1, '@Verdim'))
                self.assertAlmostEqual(pas['t'] + pas['sure'], rakip['t'])
                self.assertEqual(f.sahip(rakip['t'])['kim'], 'k4')
                self.assertLess(np.linalg.norm(f.topyer(rakip['t'])[[0, 2]] - f.yer('k4', rakip['t'])), .04)
                self.assertAlmostEqual(f.vurus('b10', pas['t']), .24/.58)
                self.assertLess(f.poz['k4'][0][0], rakip['t'])
                self.assertGreater(f.poz['k4'][1][0], rakip['t'])
                a, b = f.tek_[0]['k']
                self.assertLess(a, pas['t'])
                self.assertGreater(b, rakip['t'])
                self.assertLess(b - a, f.tek_[0]['bit'] - f.tek_[0]['t'])
                self.assertEqual([], kontrol.metin(f.v) + kontrol.sahne(f))

    def test_top_ve_tepkiler_kadrajda(self):
        for sure in SURELER:
            f = ornek(sure)
            rp = f.tek_[0]
            for zaman in np.arange(0., f.TOP - .01, .06):
                if rp['t'] <= zaman < rp['bit']:
                    a, b = rp['k']
                    t = a + (b-a)*(zaman-rp['t'])/(rp['bit']-rp['t'])
                    c = dict(rp['kamera'], t=a)
                    kamera = f.tek(c, t, b)
                else:
                    t = zaman
                    kamera, c = f.kamera(t)
                e, g, fov = kamera[:3]
                cam = Kam(e, g, fov)
                p = f.yer('b10', t)
                hedef = (p[0], 1.68, p[1]) if c['tip'] == 'yuz' else f.topyer(t)
                x, y, z = cam.p(hedef)
                self.assertTrue(70 < x < 1010 and 480 < y < 1310 and z > 0, (t, c['tip'], x, y))
                if c['tip'] == 'serbest':
                    for k in ('b10', 'b7', 'k4'):
                        x0, z0 = f.yer(k, t)
                        x, y, z = cam.p((x0, .25, z0))
                        self.assertTrue(70 < x < 1010 and 450 < y < 1320 and z > 0, (t, k, x, y))


if __name__ == '__main__':
    unittest.main()
