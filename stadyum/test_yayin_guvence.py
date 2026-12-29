"""Çevrimdışı yön, Telegram yetkisi ve gerçek AAC zaman çizgisi denetimleri."""
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
import json
import math
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch, mock_open

import numpy as np
import fut10 as F
import stadyum_is as bot
from stadyum import kontrol, uret
import oynat


class Guvence(unittest.TestCase):
    def test_taktik_her_dizilisin_sorusu_ve_vurus_tusu(self):
        from stadyum import taktik, sinyal
        sorular=set()
        for kod in taktik.T:
            v=taktik.sahne(kod)
            kayit=Path(__file__).parent/'bolumler'/(kod+'.json')
            self.assertEqual(v,json.loads(kayit.read_text(encoding='utf-8')))
            self.assertFalse(kontrol.metin(v))
            self.assertTrue(sinyal.yayin_uygun(v))
            son=v['bolumler'][-1]
            self.assertEqual(son['top'][-1].get('ps'),'DAİRE')
            self.assertNotIn(son['yazi'],sorular)
            sorular.add(son['yazi'])

    def test_ters_govdeyi_yakala(self):
        f=oynat.Film(str(Path(__file__).parent/'bolumler'/'karar-ikiye-bir.json'),'/yok')
        h,n=kontrol.yon_kontrol(f)
        self.assertFalse(h)
        self.assertGreater(n,100)
        mevcut=f.govde_yonu
        with patch.object(f,'govde_yonu',side_effect=lambda k,t:mevcut(k,t)+math.pi):
            self.assertTrue(kontrol.yon_kontrol(f)[0])

    def test_telegram_yetki_ve_gizli_yanit(self):
        veri={'ok':True,'result':[{'update_id':i,'message':{'chat':{'id':k},'text':c}}
            for i,(k,c) in enumerate([('8','/performans'),('9','/program'),('9','kontrol'),('9','performans')])]}
        with patch.object(F,'TG_CHAT','9'), patch.object(F,'tg',return_value=veri), \
             patch.object(F,'mesaj') as mesaj, patch.object(F,'stadyum_baslat') as istek, \
             patch.object(F,'open',mock_open(read_data='{}'),create=True):
            self.assertFalse(F.komutlari_isle({'offset':0,'aktif':True,'saat':19}))
            self.assertEqual(mesaj.call_count,3)
            for c in mesaj.call_args_list:
                self.assertTrue(c.kwargs['gizli'])
                self.assertNotIn('okunamadı',c.args[0])
            self.assertIn('19.00',mesaj.call_args_list[0].args[0])
            istek.assert_not_called()

    def test_blok_gununde_yedek_yayin_yok(self):
        d={'saat':19,'aktif':True,'son_yayin':'','bekleyen_yayin':True}
        with patch.object(F,'open',mock_open(read_data='{"kalite_blok":"2026-12-30","seri_bos":"2026-12-30"}'),create=True), \
             patch.object(F,'stadyum_baslat') as basla:
            self.assertTrue(F.seri_adimi(d,datetime(2026,12,30,22)))
            self.assertFalse(d['bekleyen_yayin'])
            self.assertFalse(d['son_yayin'])
            basla.assert_not_called()

    def test_gorsel_inceleme_yapilamazsa_bekle(self):
        import kontrol as k
        with patch.object(k,'goz',return_value=None),patch.object(k,'video',return_value=[]):
            self.assertTrue(bot.cizim_sonrasi('test',{},[]))

    def test_senkron_gercek_kodlama(self):
        # Tekrarsız kısa test sinyali. Harici ses veya konuşma servisi kullanmaz.
        r=16000
        x=np.random.default_rng(127).normal(0,.08,r//2).astype('f4')
        f=SimpleNamespace(ses=[(x,r)],S=[.25])
        with tempfile.TemporaryDirectory() as d, patch.object(oynat,'Film',return_value=f):
            for gecikme in (0,.12,None):
                y=np.zeros(r*2,'f4')
                if gecikme is not None:
                    i=int((f.S[0]+gecikme)*r)
                    y[i:i+len(x)]=x
                hedef=os.path.join(d,'test.mp4')
                subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=s=64x64:r=30:d=2',
                                '-f','f32le','-ar',str(r),'-ac','1','-i','pipe:0','-c:v','libx264',
                                '-c:a','aac','-ar','48000',hedef],input=y.tobytes(),check=True)
                if gecikme==0:
                    self.assertLess(uret.senkron('',hedef)['ses_ms'],1)
                else:
                    with self.assertRaises(RuntimeError):
                        uret.senkron('',hedef)
                    self.assertFalse(uret.SON_SENKRON)
