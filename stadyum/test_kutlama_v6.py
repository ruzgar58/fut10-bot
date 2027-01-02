"""Gol, sessiz şaka ve tribün kapanışını dış hizmetler veya portreler olmadan sına."""
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parent
with patch.object(sys,'path',[str(ROOT),*sys.path]):
    import gol_anlari as G, taraftar as T, oynat

class Gol(unittest.TestCase):
    def film(self,x=0,y=1,z=-2):
        return SimpleNamespace(
            v={'id':'gol-v6-demo','tribun_v6':True,'tribun_yakin_v6':True},TOP=3.6,N=108,rek=False,
            top=[dict(t=1.,sure=2.,hedef=[x,z])],tr_golleri=[(2.4,'b9')],
            dam=[dict(t=2.4,yazi='GOL')],tek_=[],donem=lambda t:0,
            sahip=lambda t:{'kim':'b9'},topyer=lambda t:(x,y,4+(z-4)*(t-1)/2))

    def test_tam_gecis_ve_kesme(self):
        f=self.film()
        t=1.+4.265/3.
        self.assertAlmostEqual(G.bul(f)[0][0],t,places=5)
        for q in (self.film(x=5.70),self.film(y=4.05),self.film(z=-.22)):
            self.assertEqual(G.bul(q),[])
        f.donem=lambda zaman:0 if zaman<2. else 2.
        self.assertEqual(G.bul(f),[])
        f=self.film()
        f.top.append(dict(t=2.,kim='gk'))
        self.assertEqual(G.bul(f),[])

    def test_zaman(self):
        self.assertEqual(G.enerji([(2.,'b9')],0.,1.99,.6),.32)
        self.assertEqual(G.enerji([(2.,'b9')],0.,2.3,.6),2.3)
        self.assertLess(G.enerji([(2.,'b9')],2.2,2.4,.6),1)
        self.assertLess(G.enerji([(2.,'b9')],0.,11.,.6),1)

    def test_ders_sahada_biter(self):
        f=self.film()
        f.v.pop('tribun_yakin_v6')
        self.assertIsNone(G.son_plan(f,__file__))
        for flag in [False,'true',1]:
            f.v['tribun_yakin_v6']=flag
            self.assertIsNone(G.son_plan(f,__file__))

    def test_son_plani_koru(self):
        f=self.film()
        self.assertIsNone(G.son_plan(f,''))
        self.assertEqual(G.son_plan(f,__file__),1)
        for key,val in [('rek',True),('dam',[]),('tek_',[{'bit':3.}]),
                        ('tr_golleri',[]),('tr_golleri',[(2.4,'k6')]),('N',1649)]:
            f=self.film()
            setattr(f,key,val)
            self.assertIsNone(G.son_plan(f,__file__))
        f=self.film()
        f.v['dil']='en'
        self.assertIsNone(G.son_plan(f,__file__))

    def test_eller_ve_gozluk(self):
        for plan,n in enumerate(T.SURE):
            eller=[]
            for j in range(n):
                cift=[]
                for i in ((2,3) if plan==1 else (0,1)):
                    mat,pos,M,sc,el,burun,R=T.hareket(i,plan,j/30)
                    np.testing.assert_allclose(np.linalg.det(mat[:,:,:3]),1.,atol=3.e-6)
                    self.assertAlmostEqual(np.linalg.det(R),1.,places=5)
                    self.assertTrue(np.isfinite([el,burun]).all())
                    cift.append(el)
                eller.append(cift)
            if plan==2:
                d=np.diff(np.array(eller)[:,:,0],axis=1).ravel()
                self.assertGreater(d.min(),.35)
                self.assertGreater(d[-1],1.39)
                self.assertLess(np.max(np.abs(np.diff(d))),.075)

    def test_sahne_suresi(self):
        def profil(v):
            for k in v['kadro_portre']:v['profiller'][k]=oynat.karakter.KADRO[k].stil
            return ()
        with patch.object(oynat.karakter,'sec',profil),patch.object(oynat.Film,'obekle',lambda f:None):
            for atlas,son in [('',108),(__file__,180)]:
                with patch.dict(oynat.os.environ,{'FUT10_TRIBUN_ATLASI':atlas}):
                    f=oynat.Film(str(ROOT/'onizleme'/'gol-v6-demo.json'),'/yok')
                    self.assertEqual((f.N,f.cikti_N),(108,son))
                    self.assertEqual(len(f.tr_golleri),1)
                    # Kadrajdan bağımsız olarak topun tamamı çizgiyi 87. karede geçer.
                    an=f.tr_golleri[0][0]
                    self.assertEqual(int(np.ceil(an*30)),87)
                    self.assertGreater(f.topyer(an-.00001)[2],-.265)
                    self.assertLessEqual(f.topyer(an)[2],-.265)
                    self.assertEqual(f.tr_golleri[0][1],'b9')

    def test_komik_jest_akici(self):
        # Bilek ani ters dönüş yapmamalı. Karşılıklı bakışta omuzlar sabit kalır.
        m=np.array([T.hareket(2,1,i/30)[0][:,:,:3] for i in range(T.SURE[1])])
        dr=m[1:]@m[:-1].transpose(0,1,3,2)
        self.assertGreater(np.trace(dr,axis1=2,axis2=3).min(),1+2*np.cos(np.deg2rad(25)))

    def test_tribunde_yazi_yok(self):
        # 3B kamera çıktısı doğrudan kullanılır. Ek bir yorum katmanı yok.
        from contextlib import ExitStack
        with ExitStack() as s:
            s.enter_context(patch.object(T,'hazirla'))
            s.enter_context(patch.object(T,'kisi',return_value=([],None)))
            s.enter_context(patch.object(T.E,'fig',return_value=SimpleNamespace()))
            s.enter_context(patch.object(T.susleme,'ciz',return_value=[]))
            isaret=object()
            s.enter_context(patch.object(T.E,'ciz',return_value=isaret))
            for i in [0,18,36,53,71]:
                self.assertIs(T.kare(1,i),isaret)
