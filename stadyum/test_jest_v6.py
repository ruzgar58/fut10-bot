"""Gol sonrası jestler. Ağa, özel yüz paketine veya çizime gerek yok."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

with patch.object(sys,'path',[str(Path(__file__).resolve().parent),*sys.path]):
    import insan as I

def kemik(ad,p):
    m=I.hazir(ad,p,0).reshape(22,3,4)
    d=m[:,:,:3]
    return d,m[:,:,3]+np.einsum('kij,kj->ki',d,I.BP)

class Jest(unittest.TestCase):
    def test_kemikler_ve_kramponlar(self):
        for ad in I._GOL_POZLARI:
            with self.subTest(ad=ad):
                matrisler,pozlar=zip(*(kemik(ad,u) for u in np.linspace(0,1,121)))
                d,x=np.asarray(matrisler),np.asarray(pozlar)
                self.assertTrue(np.isfinite(x).all())
                np.testing.assert_allclose(np.linalg.det(d),1.,atol=2.e-6)
                uzunluk=np.linalg.norm(x[:,1:]-x[:,I.UST[1:]],axis=2)
                self.assertLess(np.abs(uzunluk-np.linalg.norm(I.OF[1:],axis=1)).max(),1.e-6)
                self.assertLess(np.ptp(x[:,[16,17,20,21]],axis=0).max(),.00001)
                self.assertGreaterEqual(x[:,:,1].min(),-.00001)
                self.assertLess(np.linalg.norm(np.diff(x,axis=0),axis=2).max(),.075)
                fark=d[1:]@d[:-1].transpose(0,1,3,2)
                self.assertGreater(np.trace(fark,axis1=2,axis2=3).min(),1.+2.*np.cos(.42))
                np.testing.assert_array_equal(kemik(ad,-.01)[1],x[0])
                np.testing.assert_array_equal(kemik(ad,1.25)[1],x[-1])

    def test_kulak_isaret_ve_pompa(self):
        for u in np.linspace(.36,.57,9):
            d,x=kemik('gol_kulak',u)
            kulak=x[5]+d[5]@np.array([-.10,.061,.014])
            self.assertLess(np.linalg.norm(x[13]-kulak),.095)
            self.assertGreater(x[9,0]-x[7,0],.345)
            self.assertGreater(x[9,1],x[7,1]+.14)
        yuk=kemik('gol_kulak',.725)[1]
        cek=kemik('gol_kulak',.85)[1]
        self.assertGreater(yuk[13,1]-cek[13,1],.42)
        self.assertGreater(yuk[0,1]-cek[0,1],.05)

    def test_alkis_dort_kez(self):
        for u in (.26,.446,.632,.818):
            _,x=kemik('gol_alkis',u)
            self.assertAlmostEqual(np.linalg.norm(x[9]-x[13]),.092,places=4)
            self.assertGreater(x[9,2]-x[3,2],.40)
            _,x=kemik('gol_alkis',u+.093)
            self.assertGreater(np.linalg.norm(x[9]-x[13]),.38)

    def test_hayal_kirikligi(self):
        for u in np.linspace(.4,.86,14):
            d,x=kemik('gol_uzuntu',u)
            for k,s in ((9,1),(13,-1)):
                el=d[5].T@(x[k]-x[5])
                np.testing.assert_allclose(el,[.119*s,.102,.05],atol=1.e-5)
        self.assertGreater(kemik('gol_uzuntu',.4)[0][5,1,2],.23)
        self.assertLess(kemik('gol_uzuntu',.88)[0][5,1,2],-.4)

if __name__=='__main__':
    unittest.main()
