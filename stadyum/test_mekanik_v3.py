"""New physical skills use distinct animation/trajectory and preserve the old rig."""
import pathlib,sys,unittest
import numpy as np
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import mekanik,insan,kalite

def eklem(ad,u):
    M=insan.hazir(ad,u,5.).reshape(22,3,4)
    return M[:,:,:3],M[:,:,3]+np.einsum('kij,kj->ki',M[:,:,:3],insan.BP)

class Mekanik(unittest.TestCase):
    def test_bitis_fizigi(self):
        a=np.array([2.,.30,18.]); b=np.array([-4.,1.,-2.])
        for st in mekanik.STILLER:
            for u,p in [(0,a),(1,b)]:
                np.testing.assert_allclose(mekanik.ucus(a,b,u,st),p)
        plase=mekanik.ucus(a,b,.5,'plase')
        chip=mekanik.ucus(a,b,.5,'asirtma')
        yerden=mekanik.ucus(a,b,.5,'yerden')
        d=(b-a)[[0,2]]
        egri=plase[[0,2]]-(a+b)[[0,2]]/2
        self.assertGreater(abs(np.cross(np.r_[d,0],np.r_[egri,0])[2])/np.linalg.norm(d),1.5)
        self.assertGreater(chip[1],plase[1]+1.)
        self.assertLess(yerden[1],.9)

    def test_bes_vurus_ve_sol_ayak(self):
        st=['plase','asirtma','sert','yerden','pas','normal']
        for ad in st:
            for ayak in ('','_sol'):
                for u in np.linspace(0,1,19):
                    d,p=eklem('vurus_'+ad+ayak,u)
                    self.assertTrue(np.isfinite(p).all())
                    np.testing.assert_allclose(np.linalg.det(d),1.,atol=1e-5)
                    np.testing.assert_allclose(np.linalg.norm(p[1:]-p[insan.UST[1:]],axis=1),np.linalg.norm(insan.OF[1:],axis=1),atol=1e-5)
        self.assertGreater(np.linalg.norm(eklem('vurus_plase',.68)[1]-eklem('vurus_asirtma',.68)[1]),.2)
        self.assertGreater(np.linalg.norm(eklem('vurus_sert',.68)[1]-eklem('vurus_yerden',.68)[1]),.2)
        a,b=eklem('vurus_plase_sol',.24/.58)[1],eklem('vurus_plase',.24/.58)[1]
        self.assertAlmostEqual(a[16,2],b[20,2],delta=.06)

    def test_sprint_ve_kontrol(self):
        poses=[np.array([eklem(st,u)[1] for u in np.linspace(0,1,61)]) for st in ('depar_top','kontrollu')]
        self.assertGreater(np.linalg.norm(poses[0]-poses[1]),.5)
        for p in poses:
            self.assertTrue(np.isfinite(p).all())
            self.assertLess(np.max(np.linalg.norm(np.diff(p,axis=0),axis=2)),.20)
        self.assertNotEqual(mekanik.profil('b7'),mekanik.profil('b9'))

    def test_soz_ile_hareket(self):
        class F:
            v={'mekanik_v3':True}; B=[{'metin':'Plase vurun.','yazi':'Plase vurun.'}]
            SS=[0.,2.]; top=[{'t':1.,'hedef':[-3.,-2.]}]
        f=F()
        self.assertIn('plase',str(kalite.mekanik_kontrol(f)))
        f.top[0]['stil']='plase'
        self.assertEqual(kalite.mekanik_kontrol(f),[])

if __name__=='__main__':unittest.main()
