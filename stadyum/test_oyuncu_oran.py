"""Kamera, forma ve hareket profili kaynaklı gövde hataları için çevrimdışı testler."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

with patch.object(sys,'path',[str(Path(__file__).resolve().parent),*sys.path]):
    import insan as I
    import kontrol
    import eng as E


def ag(kit):
    h, g = I.KISI[kit][:2]
    m = I.ag(h,g,3)
    m.update(s=I.KISI[kit][5], d=1, A=np.ones(len(m['V']),'f4'))
    return m


class OranTest(unittest.TestCase):
    def test_iki_takim_ve_hata_engeli(self):
        self.assertEqual(kontrol.oyuncu_oranlari(), [])
        for k in ('k6','b9'):
            with patch.dict(I.KISI,{k:I.KISI[k][:5]+(1.075,)}):
                self.assertTrue(kontrol.oyuncu_oranlari())
        gercek = I.ag
        def bozuk(h,g,sut):
            m = gercek(h,g,sut)
            if h == I.KISI['k6'][0]:
                m['V'][:,0] *= 1.2
            return m
        with patch.object(I,'ag',bozuk):
            self.assertTrue(kontrol.oyuncu_oranlari())

    def test_cizimde_iskelet_ve_ag_ayni_olcekte(self):
        # Gerçek C çizim yolunu aynı pozdaki iskeletle karşılaştır.
        # Doku dosyasına veya herhangi bir harici servise gerek yok.
        profiller = [{}]
        if 'profil' in E.fig.__code__.co_varnames[:E.fig.__code__.co_argcount]:
            import mekanik
            profiller += [dict(profil=p) for p in mekanik.PROFILLER.values()]
        poz = I.hazir('kos',.25,6.).reshape(22,3,4)
        for kit in ('b9','k6','b10','k5','gk','bgk'):
            m = ag(kit)
            mat = poz[m['I']]
            hedef = ((np.einsum('vkij,vj->vki',mat[:,:,:,:3],m['V'])+mat[:,:,:,3])
                     * m['W'][:,:,None]).sum(axis=1)
            with patch.object(E,'kisi',return_value=m):
                for kw in profiller:
                    fig=E.fig(kit,'kos',0.,0.,0.,faz=.25,hiz=6.,**kw)
                    self.assertAlmostEqual(fig.scale, E.SC*(1.05 if kit.endswith('gk') else 1.), places=6)
                    np.testing.assert_allclose(E.YUVA[fig.mesh][1],hedef,atol=2.e-6)

if __name__=='__main__':
    unittest.main()
