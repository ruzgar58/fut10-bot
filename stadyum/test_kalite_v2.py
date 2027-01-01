import pathlib
import sys
import unittest
import numpy as np
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import kalite
import insan

class EditorialTest(unittest.TestCase):
    def test_belirsiz_kkg(self):
        for ifade in ("KKG'de aldığınız stoperle savunma yapın.",
                       "SBC reward defender", "Kadro kurma görevinden gelen forvetle vurun"):
            self.assertTrue(kalite.icerik({'bolumler':[{'metin':ifade}]}))
        self.assertFalse(kalite.icerik({'bolumler':[{'metin':'Stoper pas kanalını kapatsın.'}]}))

    def test_hareket_sabit_bacak_ve_sonlu_matris(self):
        for u in np.linspace(0,1,31):
            M=insan.hazir('ilk_kontrol',float(u),3.5).reshape(22,3,4)
            D=M[:,:,:3]; P=M[:,:,3]+np.einsum('kij,kj->ki',D,insan.BP)
            self.assertTrue(np.isfinite(P).all())
            np.testing.assert_allclose(np.linalg.det(D),np.ones(22),atol=1e-5)
            np.testing.assert_allclose(np.linalg.norm(P[1:]-P[insan.UST[1:]],axis=1),
                                       np.linalg.norm(insan.OF[1:],axis=1),atol=1e-5)
            self.assertGreaterEqual(min(P[17,1],P[21,1]),-1e-5)

    def test_topu_alip_donma(self):
        class F:
            v={'hareket_v2':True}; TOP=4.; kes=[0.]; poz={}
            iz={'b7':[]}
            top=[{'t':0,'kim':'b10'},{'t':.2,'hedef':'b7','sure':.8},{'t':1.,'kim':'b7'}]
            def donem(self,t):return 0.
            def yer(self,k,t):return np.array([1.,7.])
        f=F()
        self.assertIn('ilk kontrol',str(kalite.aksiyon(f)))
        f.top.append({'t':1.5,'hedef':[0.,0.],'sure':.6})
        self.assertEqual(kalite.aksiyon(f),[])
        f.top.pop()
        f.yer=lambda k,t: np.array([1.,7.-t*2.])
        self.assertEqual(kalite.aksiyon(f),[])

    def test_havaya_hamle(self):
        class F:
            v={'hareket_v2':True}; TOP=3.; kes=[0.]; top=[]
            iz={'k4':[]}; poz={'k4':[(1.,'hamle')]}
            def donem(self,t):return 0.
            def yer(self,k,t):return np.array([10.,10.])
            def topyer(self,t):return np.array([1.,.3,1.])
        f=F()
        self.assertIn('erişim dışında',str(kalite.aksiyon(f)))
        f.topyer=lambda t:np.array([9.,.3,10.])
        self.assertEqual(kalite.aksiyon(f),[])

if __name__=='__main__': unittest.main()
