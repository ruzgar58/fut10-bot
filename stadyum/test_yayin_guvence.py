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
    def test_349_kare_ses_sonunu_esitle(self):
        # Gerçek örnekteki 349 kare, parçalı AAC kodlama ve Telegram kopyası.
        r=48000
        x=np.random.default_rng(84).normal(0,.06,r//2).astype('f4')
        f=SimpleNamespace(ses=[(x,r)]*4,S=[.25,2.1,4.82,8.25])
        with tempfile.TemporaryDirectory() as d, patch.object(oynat,'Film',return_value=f):
            y=np.zeros(349*1600,'f4')
            for an in f.S:
                i=int(an*r)
                y[i:i+len(x)]=x
            ana=os.path.join(d,'ana.mp4')
            tg=os.path.join(d,'tg.mp4')
            ff=['ffmpeg','-v','error','-y']
            subprocess.run(ff+['-f','lavfi','-i','color=s=64x64:r=30','-f','f32le','-ar',str(r),
                '-ac','1','-i','pipe:0','-vf','trim=end_frame=349','-af',uret.miks_filtresi(349),
                '-c:v','libx264','-c:a','aac','-ar',str(r),'-ac','2',ana],input=y.tobytes(),check=True)
            subprocess.run(ff+['-i',ana,'-c:v','libx264','-c:a','copy',tg],check=True)
            for mp4 in (ana,tg):
                self.assertLess(uret.senkron('',mp4)['ses_ms'],1)
                sure=[float(q['duration']) for q in json.loads(subprocess.check_output(
                    ['ffprobe','-v','error','-show_streams','-of','json',mp4]))['streams']]
                self.assertLess(abs(sure[0]-sure[1]),.002)

    def test_birlesmis_dikteyi_tekrar_dinle(self):
        from stadyum import seslendir as s
        b=['Son atak. Şut mu pas mı?', 'Stoperi üzerine çek.', 'Şimdi pası bırak.', 'Uzak köşeye.']
        def cevap(y):
            return {'candidates':[{'content':{'parts':[{'text':json.dumps(y)}]}}]}
        with tempfile.TemporaryDirectory() as d, patch.object(s.F,'model_sec',return_value=['deneme']), \
             patch.object(s.F,'gemini_istek',side_effect=[cevap([' '.join(b),'Başka bir konu anlatılıyor','Klip numarası hatalı','Tekrar dinle']),cevap(b)]) as dinle, \
             patch.object(s,'oku') as oku,patch.object(s.time,'sleep'),patch.object(s,'SORUN',[]):
            for i in range(len(b)):
                (Path(d)/f's{i}.wav').write_bytes(b'a')
            s.dinle({'bolumler':[{'metin':x} for x in b]},d,'Puck')
            self.assertEqual(dinle.call_count,2)
            oku.assert_not_called()
            self.assertFalse(s.SORUN)
