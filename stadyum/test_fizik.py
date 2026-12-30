"""Üretimle aynı fizik kontrollerini, gerçek iskeleti ve kamera zamanını çevrimdışı sına."""
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

D = Path(__file__).resolve().parent
with patch.object(sys, 'path', [str(D), *sys.path]):
    import kontrol
    import oynat
    import reji

YOL = str(D/'bolumler'/'karar-ikiye-bir.json')


def ornek():
    f = oynat.Film(YOL, '/yok')
    f.N = 9
    return f


class Fizik(unittest.TestCase):
    def test_tek_karelik_sicrama_ve_kesme(self):
        f = ornek()
        f.top = [dict(t=0., yer=[0,12]), dict(t=2/30, yer=[8,12])]
        self.assertIn('ışınlanıyor', str(kontrol.fizik(f)))
        f.kes.append(2/30)
        f.iz['sahne'].append((2/30, set()))
        self.assertEqual([], kontrol.fizik(f))

    def test_oyuncu_hizi_cakisma_ve_gizli_oyuncu(self):
        f = ornek()
        f.iz['sahne'] = [(0., {'b10','k4'})]
        f.iz['k4'] = f.iz['b10'].copy()
        with patch.object(f,'hiz',return_value=np.array([0.,12.])):
            sorun = kontrol.fizik(f)
        self.assertEqual(len(sorun), 3)
        self.assertIn('çok hızlı', str(sorun))
        self.assertIn('iç içe', str(sorun))
        f.iz['sahne'] = [(0., {'b10'})]
        self.assertEqual([], kontrol.fizik(f))

    def test_gecersiz_top(self):
        f = ornek()
        with patch.object(f, 'topyer', return_value=np.array([np.nan,0.,0.])):
            self.assertIn('Geçersiz top', str(kontrol.fizik(f)))

    def test_uretimde_cizimden_once_durur(self):
        import stadyum_is
        f = ornek()
        f.top = [dict(t=0.,yer=[0,2]),dict(t=1/30,yer=[4,2])]
        with patch.object(oynat,'Film',return_value=f), patch.object(kontrol,'ekran',return_value=[]), \
                patch.dict(sys.modules, {'seslendir': unittest.mock.Mock(SORUN=[])}):
            with self.assertRaisesRegex(RuntimeError,'ışınlanıyor'):
                stadyum_is.cizim_oncesi(YOL)
        self.assertEqual(f.kalite['fizik_kare'], f.N)
        self.assertEqual(f.kalite['fizik_hata'], 1)

    def test_pas_ve_sut_ayni_zamanda_hedefte(self):
        f = oynat.Film(YOL, '/yok')
        pas, sut = f.top[1], f.top[3]
        t = pas['t']+pas['sure']
        fark = f.topyer(t)[[0,2]] - f.yer('b7',t)
        self.assertGreater(np.dot(fark, f.hiz('b7',t)), 0.)
        self.assertAlmostEqual(np.linalg.norm(fark),.57,delta=.025)
        np.testing.assert_allclose(f.topyer(sut['t']), f.ayak('b7',sut['t']), atol=1e-6)
        np.testing.assert_allclose(f.topyer(f.dam[0]['t']), [-4.15,1.28,-2.1],atol=1e-6)
        self.assertEqual([], kontrol.fizik(f))

    def test_suruste_geri_kaymaz_ve_faz_sifirlanir(self):
        for hiz in (1.5, 3., 5., 8.):
            f = ornek()
            f.iz['b10'] = [(0.,0.,36.), (4.,0.,36.-4*hiz), (5.,0.,25.), (7.,0.,24.)]
            f.kes.append(5.)
            z = [f.topyer(t)[2] for t in np.arange(.4,3.6,.01)]
            self.assertLess(np.max(np.diff(z)),0.)
            self.assertEqual(f.adim('b10',5.),0.)

    def test_donme_kesmede_sifir_sirasiz_cizimde_ayni(self):
        f = ornek()
        f.kes = [0.,1.]
        f.TOP = 2.
        f.top = [dict(t=0.,yer=[0,2]),dict(t=.2,hedef=[1,2],sure=.4),
                 dict(t=1.,yer=[8,3])]
        r = f.top_donusu(.7)
        self.assertGreater(np.linalg.norm(r-np.eye(3)),.5)
        np.testing.assert_allclose(f.top_donusu(1.1),np.eye(3),atol=1e-7)
        np.testing.assert_allclose(f.top_donusu(.95),r,atol=1e-7)
        self.assertAlmostEqual(np.linalg.det(r),1.)

    def test_pas_oncesi_bakis_sinirli(self):
        f = ornek()
        t = f.top[1]['t']-.32
        yaw = f.govde_yonu('b10',t)
        bak = f.bas_yonu('b10',t,yaw,'sur',f.topyer(t))
        self.assertTrue(.1 < abs(bak) <= .58)
        self.assertLess(math.cos(yaw),-.5)

    def test_kamera_darbeyi_kesmeden_sonra_tasimaz(self):
        def kamera(t,bas):
            return reji.sabitle(np.array([1.,2.,3.]),np.zeros(3),0.,t,[7.],bas)
        for a,b in zip(kamera(7.,0.),kamera(7.-1e-6,0.)):
            np.testing.assert_allclose(a,b,atol=1.e-6)
        for a,b in zip(kamera(7.05,7.01),kamera(7.05,8.)):
            np.testing.assert_allclose(a,b)

    def test_stoperin_bakisi_ve_pasi_veren_oyuncunun_donusu(self):
        f = ornek()
        ts = np.arange(5.5,7.,1/30)
        for k in ('b10','k4'):
            acilar = np.unwrap([f.govde_yonu(k,t) for t in ts])
            self.assertLess(max(abs(np.diff(acilar))), math.radians(24))
            np.testing.assert_allclose(np.sin(acilar),
                np.sin([f.govde_yonu(k,t) for t in ts[::-1]][::-1]))

    def test_ardisik_ayni_tus_tek_levha(self):
        f = oynat.Film(str(D/'bolumler'/'tek-plase.json'),'/yok')
        self.assertEqual(len(f.kmb), 1)
        self.assertEqual(f.kmb[0]['tuslar'], ['R1','DAİRE'])
        self.assertAlmostEqual(f.kmb[0]['bit'], f.TOP-.003)
