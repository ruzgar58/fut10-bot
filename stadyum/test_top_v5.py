"""Çevrimdışı top sürüşü ve eski senaryolar. python -m unittest stadyum.test_top_v5"""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

DIZIN = Path(__file__).resolve().parent
with patch.object(sys,'path',[str(DIZIN),*sys.path]):
    import mekanik, oynat, kontrol


def saha(surus,rota=None):
    f = object.__new__(oynat.Film)
    f.v = dict(mekanik_v3=True,karakter_v4=True,mekanik_v5=True,rakip_savunur=True)
    f.kes, f.TOP = [0.], 4.
    f.iz = {'b7':rota or [(0.,0.,40.),(4.,0.,12.)]}
    f.top = [dict(t=0.,kim='b7',surus=surus)]
    return f


def iz(f, zaman):
    return np.array([mekanik.dribbling(f,'b7',t) for t in zaman])


class TopSurus(unittest.TestCase):
    def test_hizlanan_ve_yavaslayan_serbest_top(self):
        depar,kontrol_ = saha('depar'),saha('kontrollu')
        t = np.linspace(.5,3.5,721)
        p = np.array([depar.yer('b7',x) for x in t])
        a,b = iz(depar,t),iz(kontrol_,t)
        acik = np.linalg.norm(a-p,axis=1)
        dar = np.linalg.norm(b-p,axis=1)
        self.assertLess(dar.max(),.94)
        self.assertGreater(acik.max()-dar.max(),.40)
        self.assertLess(acik.max(),1.75)
        for r in (a,b):
            v = np.diff(r,axis=0)/np.diff(t)[:,None]
            self.assertLess(v[:,1].max(),-.2)
            self.assertLess(np.linalg.norm(v,axis=1).max(),15.)
            yon = v/np.linalg.norm(v,axis=1)[:,None]
            self.assertGreater(np.sum(yon[1:]*yon[:-1],axis=1).min(),.995)
        saat,_,faz = depar._adimlar('b7',1.)
        # İki tam sağ ayak kontağı arası. Önce itiş sonra çim sürtünmesi.
        t0,t1 = np.interp([2.5,3.5],faz,saat)
        hiz = -np.diff(iz(depar,np.linspace(t0,t1,31))[:,1])*30/(t1-t0)
        self.assertTrue(np.all(np.diff(hiz[4:-4])<0))
        self.assertGreater(hiz[4]-hiz[-5],6.)

    def test_ayak_fazinda_temasa_gelir(self):
        for surus,poz in [('kontrollu','kontrollu'),('depar','depar_top')]:
            f = saha(surus)
            saat,_,faz = f._adimlar('b7',1.)
            for p in np.arange(1.5,6.,.5):
                t = np.interp(p,faz,saat)
                toe = f.kemik_temasi('b7',t,poz,p,p%1==0,f._surus('b7',t))
                top = mekanik.dribbling(f,'b7',t)
                if surus=='depar' and p%1==0:
                    self.assertGreater(np.linalg.norm(top-toe),.4)
                else:
                    np.testing.assert_allclose(top,toe,atol=1.e-6)

    def test_duraklama_viraj_ve_tekrar(self):
        f = saha('depar',[(0.,0.,32.),(.9,-1.,27.),(1.5,.2,24.),(2.6,.2,24.),
                            (3.,1.4,22.),(4.,6.,21.)])
        t = np.linspace(0.,4.,481)
        top = iz(f,t)
        np.testing.assert_allclose(top,iz(f,t[::-1])[::-1])
        self.assertTrue(np.isfinite(top).all())
        self.assertLess(np.linalg.norm(np.diff(top,axis=0),axis=1).max()*120,16.)
        self.assertLess(np.ptp(top[(t>1.8)&(t<2.3)],axis=0).max(),.001)
        f = saha('kontrollu',[(0.,1.,30.),(4.,1.,30.)])
        self.assertLess(np.ptp(iz(f,t),axis=0).max(),.001)

    def test_v4_iki_kesit_pas_ve_vuruslar(self):
        # Giydirme gerekmez. Aynı koşu profillerini kullan, portre yükleme.
        def profil(v):
            for k in v.get('kadro_portre',[]):
                v['profiller'][k] = oynat.karakter.KADRO[k].stil
            return ()
        with patch.object(oynat.karakter,'sec',profil), patch.object(oynat.Film,'obekle',lambda self:None):
            f = oynat.Film(str(DIZIN/'onizleme'/'karakter-v4-demo.json'),'/yok')
        zaman = np.arange(f.N)/oynat.FPS
        eski = np.array([f.topyer(t) for t in zaman])
        f.v['mekanik_v5'] = True
        self.assertEqual(kontrol.fizik(f),[])
        self.assertEqual(kontrol.yon_kontrol(f)[0],[])
        self.assertEqual(kontrol.sahne(f),[])
        self.assertGreater(np.linalg.norm(eski-np.array([f.topyer(t) for t in zaman]),axis=1).max(),.3)
        for q in f.top:
            if 'hedef' not in q: continue
            x = q['t']
            for t in (x,x+q['sure']):
                self.assertLess(np.linalg.norm(f.topyer(t-1.e-5)-f.topyer(t+1.e-5)),.002)
                np.testing.assert_allclose(f.topyer(t),eski_t(f,t),atol=1.e-6)
        f.v.pop('mekanik_v5')
        np.testing.assert_allclose(eski,[f.topyer(t) for t in zaman])


def eski_t(f,t):
    f.v['mekanik_v5'] = False
    try: return f.topyer(t)
    finally: f.v['mekanik_v5'] = True


if __name__ == '__main__':
    unittest.main()
