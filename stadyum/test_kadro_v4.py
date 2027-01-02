"""Özel portre dosyası gerektirmeyen hareket ve eşleme testleri."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
with patch.object(sys,'path',[str(Path(__file__).parent),*sys.path]):
    import karakter as K, mekanik as M, insan as I

class Karakter(unittest.TestCase):
    def test_eksik_veya_uyusmayan(self):
        with patch.dict('os.environ',{'FUT10_YUZ_ATLASI':''}):
            self.assertEqual(K.sec({}),())
            with self.assertRaises(ValueError):
                K.sec({'karakter_v4':True,'kadro_portre':['b9']})
        with patch.object(K,'yol',return_value=__file__):
            with self.assertRaises(ValueError):
                K.sec({'karakter_v4':True,'kadro_portre':['k6'],'adlar':{'k6':'BASKA'}})

    def test_iskelet_ve_uv(self):
        for kit,k in K.KADRO.items():
            h=I.KISI[k.kafa][0]; g=I.KISI[kit][1]
            m=I.ag(h,g,3); n=len(I.Z[f'g{g}_V'])
            ayak=m['V'][:,1]<.35
            eski=m['V'].copy()
            K.isle(m,kit,n)
            np.testing.assert_allclose(m['V'][ayak],eski[ayak],atol=1.e-7)
            self.assertTrue(np.all(np.isfinite(m['N'])))
            self.assertTrue(np.all((m['face']>=0)&(m['face']<=1)))
            self.assertTrue(np.all(m['face'][:n]==0))
            self.assertGreater(m['face'][:,2].sum(),150)
            self.assertGreater(np.linalg.norm(K.ifade(m,.71)-K.ifade(m,1.6)),.003)

    def test_takip(self):
        iz={'b10':[(0,4.,23.),(1.,3.,20.),(3.,2.,11.)]}
        top=[{'kim':'b10','t':0.},{'hedef':'b11','t':1.,'takip':[2.,2.,11.,2.]}]
        M.takip_ekle(iz,top,[0.],4.)
        r=iz['b10']
        np.testing.assert_allclose(r[-1],(3.,2.,11.))
        self.assertLess(r[10][1],1.)
        with self.assertRaises(ValueError): M.takip_ekle(iz,top,[0.,2.5],4.)
        with self.assertRaises(ValueError):
            M.takip_ekle(iz,top+[{'t':2.,'kim':'b10'}],[0.],4.)

    def test_hiz_ve_yan_adim(self):
        x=np.linspace(0,1,11); v=np.arange(10)*.7
        self.assertLess(M.tempo(M.PROFILLER['ilk_adim'],v,x)[4],M.tempo(M.PROFILLER['uzun_adim'],v,x)[4])
        p=np.zeros(2)
        self.assertGreater(M.markaj(p,np.array([2.,2.]),1.,0.),.4)
        self.assertEqual(M.markaj(p,np.array([2.,-3.]),2.,.5),.5)
