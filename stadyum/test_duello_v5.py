"""Özel yüz dosyasına ihtiyaç duymadan V5'in iki pozisyonunu denetle."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import numpy as np
DIZIN=Path(__file__).resolve().parent
with patch.object(sys,'path',[str(DIZIN),*sys.path]):
    import oynat,mucadele,kontrol

def roller(v):
    for k in v['kadro_portre']:
        v['profiller'][k]=oynat.karakter.KADRO[k].stil
    return ()

class Duello(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(oynat.karakter,'sec',roller), patch.object(oynat.Film,'obekle',lambda s:None):
            cls.f=oynat.Film(str(DIZIN/'onizleme'/'duello-v5-demo.json'),'/yok')
        cls.olay,=cls.f.mudahale

    def test_ayak_ici_ve_kesintisiz_devir(self):
        f=self.f
        a,k,eski,poz,aci,v=self.olay
        self.assertEqual(f.sahip(a-.001)['kim'],eski)
        self.assertEqual(f.sahip(a)['kim'],k)
        self.assertEqual(f.sahip(f.kes[1])['kim'],eski)
        for dt in np.linspace(0,.21,32):
            iz=f.kemik_temasi(k,a+dt,poz,.48+dt/.80,False,aci)
            np.testing.assert_allclose(f.topyer(a+dt)[[0,2]],iz,atol=.00001)
        for t in (a-.25,a,a+.48):
            self.assertLess(np.linalg.norm(f.topyer(t-.00001)-f.topyer(t+.00001)),.0003)
        for t in np.linspace(a-.32,a+.32,26):
            self.assertLess(np.linalg.norm(f.yer(k,t)-f.yer(k,a)),.055)

    def test_gecersiz_mudahale(self):
        f=self.f
        for alan in ({'kim':'b10'},{'kim':'k5'},{'ayak':'yok'},{'t':.1},{'aci':3.14}):
            with self.subTest(alan=alan),patch.dict(f.top[1],alan),self.assertRaises(ValueError):
                mucadele.hazirla(f)
        yer=f.yer
        def kay(k,t):
            return yer(k,t)+np.array([.5,0.]) if k=='k6' and 1.9<t<1.99 else yer(k,t)
        with patch.object(f,'yer',kay),self.assertRaisesRegex(ValueError,'Destek'):
            mucadele.hazirla(f)

    def test_omuz_iki_rakibe_etki_eder(self):
        f=self.f
        for k in ['b9','k6']:
            def etki(t):
                return mucadele.omuz(f,k,t,{'b9','k6'},f.govde_yonu(k,t),'kos')
            self.assertEqual(etki(f.kes[1]),0.)
            self.assertGreater(max(abs(etki(t)) for t in np.arange(5.1,5.9,.03)),.75)
            self.assertEqual(etki(7.2),0.)
        self.assertGreater(min(np.linalg.norm(f.yer('b9',t)-f.yer('k6',t))
                               for t in np.arange(f.N)/30),.85)

    def test_yeni_mac_ve_ozel_cekimler(self):
        from copy import deepcopy
        import types
        # Ağ erişimi, ortam anahtarı ve yayın olmadan senaryo seçimini dene.
        with patch.dict(sys.modules,{'requests':types.ModuleType('requests')}), \
                patch.object(sys,'path',[str(DIZIN),*sys.path]):
            import yaz
            v={'bolumler':[{'oyuncular':{'b9':[],'k6':[]},'top':[{'t':0,'kim':'b9'}]}],
               'rakip_savunur':True}
            for flag in ('reklam','yayin','_kartlar','bitiris_kamera'):
                a=deepcopy(v)
                a[flag]=True
                yaz._yayin_ayarla(a)
                self.assertNotIn('mekanik_v5',a)
            with patch.dict('os.environ',{'FUT10_YUZ_ATLASI':__file__}):
                a=deepcopy(v)
                yaz._yayin_ayarla(a)
                self.assertTrue(a['mekanik_v5'])
                self.assertEqual(set(a['kadro_portre']),{'b9','k6'})
            with patch.dict('os.environ',{'FUT10_YUZ_ATLASI':''}):
                yaz._yayin_ayarla(v)
                self.assertTrue(v['mekanik_v5'])
                self.assertNotIn('kadro_portre',v)

    def test_fizik_ve_yon(self):
        self.assertEqual(kontrol.fizik(self.f),[])
        sorun,adet=kontrol.yon_kontrol(self.f)
        self.assertEqual(sorun,[])
        self.assertGreater(adet,140)
        self.assertEqual(kontrol.sahne(self.f),[])

if __name__=='__main__':
    unittest.main()
