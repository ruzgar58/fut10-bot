"""Tribün sıralarını derlenmiş çizim koduyla, özel dosyasız sınar."""
import ctypes as C
from pathlib import Path
import subprocess
import tempfile
import unittest
import numpy as np

SOURCE = r"""
#include "r.c"
void sample(int side, int deck, int row, int seat,float age,float *result) {
    Fan m=fan_motion(side,deck,row,seat,age);
    result[0]=m.rise; result[1]=m.sway; result[2]=m.scarf; result[3]=m.energy;
}
int cloth(float age) {
    int n=0;
    for(int y=0;y<80;y++)for(int x=0;x<230;x++){
        v3 rgb;
        if(fan_flag(0,0,2,x*.05f,y*.05f,age,.03f,&rgb))
            n+=rgb.y>0 && rgb.z>0;
    }
    return n;
}
int hands(unsigned char *atlas,int w,int h){
    TX[63].w=w;TX[63].h=h;TX[63].c[0]=atlas;
    fan_frame(.85f);
    int n=0;
    for(int i=0;i<128;i++)n+=lifted[i];
    TX[63].w=TX[63].h=0; TX[63].c[0]=NULL;
    return n;
}
"""


class Tribun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Path(__file__).resolve().parent
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        so = str(Path(temp.name) / 'crowd.so')
        subprocess.run(['gcc', '-O1', '-fPIC', '-shared', '-x', 'c', '-I',
                        str(cls.base), '-', '-o', so, '-lm'], input=SOURCE.encode(), check=True)
        cls.lib = C.CDLL(so)
        cls.lib.sample.argtypes = [C.c_int]*4 + [C.c_float,C.c_void_p]
        cls.lib.sample.restype = None
        cls.lib.cloth.argtypes = [C.c_float]
        cls.lib.hands.argtypes = [C.c_void_p,C.c_int,C.c_int]

    def motion(self,t,side=0,deck=0,row=2,seat=5):
        a = np.empty(4,dtype='f4')
        self.lib.sample(side,deck,row,seat,t,a.ctypes.data)
        return a

    def test_gecikme(self):
        np.testing.assert_array_equal(self.motion(0),0.)
        self.assertGreater(self.motion(.5)[3],.25)
        for args in [dict(side=3),dict(deck=1),dict(side=1,row=12)]:
            np.testing.assert_array_equal(self.motion(.5,**args),0.)
            self.assertGreater(self.motion(2.,**args)[3],.25)

    def test_sinir_ve_tekrar(self):
        t = np.arange(0,8,1/30.)
        x = np.array([self.motion(s) for s in t])
        np.testing.assert_array_equal(x,[self.motion(s) for s in reversed(t)][::-1])
        self.assertTrue(np.isfinite(x).all())
        self.assertTrue(np.all(np.abs(x) <= [.79,.17,.10,1.]))
        self.assertGreater(np.ptp([self.motion(.6,seat=i)[0] for i in range(3,22)]),.15)
        self.assertLess(x[-1,3],.02)

    def test_bayrak(self):
        self.assertEqual(self.lib.cloth(0.),0)
        self.assertGreater(self.lib.cloth(.9),700)
        self.assertEqual(self.lib.cloth(8.),0)

    def test_atlas(self):
        import cv2
        p = self.base/'doku'/'taraftar.png'
        if not p.exists(): self.skipTest('Seyirci atlası henüz hazırlanmadı')
        atlas = np.ascontiguousarray(cv2.imread(str(p),-1))
        h,w,d=atlas.shape
        self.assertEqual(d,4)
        n=self.lib.hands(atlas.ctypes.data,w,h)
        self.assertTrue(8<n<112,n)
