"""Kamera testleri. Aynı pozisyonu farklı anlatım süreleriyle çalıştır."""
import sys
import unittest
from pathlib import Path
import numpy as np
from unittest.mock import patch

D = Path(__file__).parent
sys.path.insert(0,str(D))
from oynat import Film, Kam
import reji

YOL = str(D/'bolumler'/'tek-sahte-sut.json')


class Cekim(unittest.TestCase):
    def test_sureye_gore_alti_plan(self):
        for sureler in [(1.78,2.,3.5),(2.7,2.7,5.1),(3.4,4.65,6.5)]:
            with patch.object(Film,'oku',lambda s,i:(np.ones(int(sureler[i]*1000)),1000)):
                f=Film(YOL)
            cekimler=set()
            for t in np.arange(0,f.TOP-.01,1/20):
                tekrar=next((q for q in f.tek_ if q['t']<=t<q['bit']),None)
                if tekrar:
                    a,b=tekrar['k']
                    t=a+(b-a)*(t-tekrar['t'])/(tekrar['bit']-tekrar['t'])
                    c=dict(tekrar['kamera'],t=a)
                    kamera=f.tek(c,t,b)
                    cekimler.add(('tekrar',tekrar['t']))
                else:
                    kamera,c=f.kamera(t)
                    cekimler.add(('oyun',c['tip']))
                e,g,aci,odak,_,_=kamera
                self.assertGreater(odak,0)
                x,y,z=Kam(e,g,aci).p(f.topyer(t))
                self.assertTrue(70<x<1010 and 350<y<1450 and z>0,(sureler,t,c['tip'],x,y))
                if not tekrar and c['tip'] in ('omuz','serbest'):
                    self.assertLess(y,1120,(t,c['tip'],y))
            self.assertEqual(len(cekimler),6)
    def test_ray_sabit_geriye_uyumlu(self):
        c=dict(goz=[2,3,4],bak=[0,1,0],fov=.85)
        for a,b in zip(reji.ray(c,0),reji.ray(c,1)):
            np.testing.assert_allclose(a,b)
    def test_iki_kose(self):
        f=Film(YOL)
        for x in (-4.5,4.5):
            f.top[-1]['hedef'][0]=x
            f.kam=[c for c in f.kam if c['tip']!='bitiris']
            reji.bitiris_ekle(f)
            c=next(c for c in f.kam if c['tip']=='bitiris')
            self.assertEqual(x,c['x'])
            self.assertLess(reji.bitiris(f,c,c['t'])[0][0]*x,0)

class Karar(unittest.TestCase):
    def test_karar_oyuncu_pasi_ve_topun_kadrajda_kalmasi(self):
        for sureler in [(1.65,2.04,1.25,3.6),(2.7,2.7,2.3,4.3),(3.4,3.89,3.5,5.2)]:
            with patch.object(Film,'oku',lambda s,i:(np.ones(int(sureler[i]*1000)),1000)):
                f=Film(str(D/'bolumler'/'karar-ikiye-bir.json'))
            pas, sut = [q for q in f.top if 'hedef' in q]
            self.assertEqual(pas['hedef'],'b7')
            self.assertAlmostEqual(pas['t']+pas['sure'],f.top[2]['t'])
            self.assertAlmostEqual(sut['t']+sut['sure'],f.dam[0]['t'])
            self.assertEqual(len(f.tek_),2)
            self.assertAlmostEqual(f.tek_[0]['k'][1],f.tek_[1]['k'][0])
            for t in np.arange(0,f.TOP-.01,1/30):
                rp=next((q for q in f.tek_ if q['t']<=t<q['bit']),None)
                if rp:
                    a,b=rp['k']
                    t=a+(b-a)*(t-rp['t'])/(rp['bit']-rp['t'])
                    c=dict(rp['kamera'],t=a)
                    kamera=f.tek(c,t,b)
                else:
                    if t>=f.S[2]+2.2: continue  # gol sonrası oyuncunun sevinci
                    kamera,c=f.kamera(t)
                e,g,aci,*_=kamera
                x,y,z=Kam(e,g,aci).p(f.topyer(t))
                self.assertTrue(70<x<1010 and 240<y<1310 and z>0,(t,c['tip'],x,y))
