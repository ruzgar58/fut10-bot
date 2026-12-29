"""Çevrimdışı seri ve örnek akışı. Çalıştırma: python -m unittest stadyum.test_akis"""
from copy import deepcopy
from datetime import datetime
from io import StringIO
import json
import os
import sys
import unittest
from unittest.mock import Mock, mock_open, patch

import stadyum_is as bot


class AkisTest(unittest.TestCase):
    def setUp(self):
        self.ayar = {'ses': 'Puck', 'saat': 19, 'aktif': True, 'taslak_mod': False, 'son_yayin': ''}
        self.durum = {'konular': ['eski'], 'onay': {'dosya': 'eski.mp4'}}
        self.ana = 'seri:oto:2026-12-30'
        self.ornek = 'karar-ikiye-bir'
        self.sahne = {'id': self.ornek, 'baslik': 'Sahte Şut', 'aciklama': 'Sağa mı sola mı?',
                      'etiketler': [], 'bolumler': [{'metin': 'Sağa mı sola mı?'}]}
        self.uretim = Mock()
        self.program = Mock()
        self.program.hazirla.return_value = (dict(self.sahne, id='tek-plase', baslik='Kart Testi'),
                                             'kart', 'tek-plase', 'Kart verisi')
        self.program.yarin.return_value = 'TAKTİK'
        self.patch(patch.dict(sys.modules, {'program': self.program, 'yaz': Mock(),
                                            'seslendir': self.uretim.ses, 'uret': self.uretim.render}))
        self.patch(patch.object(sys, 'path', sys.path.copy()))
        self.patch(patch.object(bot, 'open', side_effect=self.sanal_dosya, create=True))
        self.patch(patch.object(bot.os, 'makedirs'))
        self.patch(patch.object(bot.F.requests.sessions.Session, 'request',
                                side_effect=AssertionError('Ağ isteği yasak')))
        self.patch(patch.object(bot.F, 'durum_oku', return_value=self.ayar))
        self.patch(patch.object(bot, 'oku', side_effect=lambda: deepcopy(self.durum)))
        self.patch(patch.object(bot, 'olc', return_value={}))
        self.patch(patch.object(bot, 'baslik_cevir', return_value=None))
        self.patch(patch.object(bot, 'cizim_oncesi', self.uretim.once))
        self.patch(patch.object(bot, 'cizim_sonrasi', self.uretim.sonra))
        self.uretim.once.return_value = []
        self.uretim.sonra.return_value = []
        self.patch(patch.object(bot.subprocess, 'run', self.uretim.cevir))
        self.patch(patch.object(bot.F, 'video_gonder', self.uretim.telegram))
        self.uretim.telegram.return_value = 'ornek-dosya-kimligi'
        for ad in ('mesaj', 'stadyum_baslat', 'fontlari_hazirla', 'ffmpeg_hazirla',
                   'reklam_dosyasi', 'yt_yukle'):
            self.patch(patch.object(bot.F, ad))
        for ad in ('depo_koy', 'dub_hazirla', 'dub_sirala', 'dublaj_is'):
            self.patch(patch.object(bot, ad))
        self.patch(patch.object(bot, 'guncelle', side_effect=self.kaydet))

    def patch(self, p):
        p.start()
        self.addCleanup(p.stop)

    def sanal_dosya(self, ad, mode='r', **kwargs):
        if 'w' in mode:
            return StringIO()
        if os.path.basename(ad) in (self.ornek + '.json', 'senaryo.json'):
            return StringIO(json.dumps(self.sahne))
        raise AssertionError(ad)

    def kaydet(self, degistir):
        degistir(self.durum)
        return deepcopy(self.durum)

    def saat(self, saat, dakika=0):
        with patch.object(bot.F, 'open', mock_open(read_data=json.dumps(self.durum)), create=True):
            return bot.F.seri_adimi(self.ayar, datetime(2026, 12, 30, saat, dakika))

    def tearDown(self):
        bot.F.yt_yukle.assert_not_called()
        bot.dub_hazirla.assert_not_called()
        bot.dub_sirala.assert_not_called()
        bot.dublaj_is.assert_not_called()

    def test_telegram_ornek_komutu(self):
        with patch.object(bot.F,'TG_CHAT','7'), patch.object(bot.F,'tg', return_value={
                "ok":True,"result":[{"update_id":n,"message":{"chat":{"id":n},"text":"örnek"}}
                                  for n in (6,7)]}):
            self.assertEqual([],bot.F.komutlari_isle({'offset':0}))
            bot.F.stadyum_baslat.assert_called_once_with("ornek","karar-ikiye-bir")

    def test_ornek_sadece_telegram(self):
        once = deepcopy(self.durum)
        bot.ornek(self.ornek)
        bot.F.fontlari_hazirla.assert_called_once()
        bot.F.ffmpeg_hazirla.assert_called_once()
        self.uretim.ses.seslendir.assert_called_once()
        self.assertEqual(self.uretim.ses.seslendir.call_args.args[1], 'Puck')
        self.uretim.render.uret.assert_called_once()
        self.uretim.once.assert_called_once()
        self.uretim.sonra.assert_called_once()
        self.uretim.cevir.assert_called_once()
        self.uretim.telegram.assert_called_once()
        self.assertEqual(self.uretim.cevir.call_args.args[0][-1],
                         self.uretim.telegram.call_args.args[0])
        bot.guncelle.assert_not_called()
        bot.depo_koy.assert_not_called()
        bot.F.stadyum_baslat.assert_not_called()
        self.assertEqual(self.durum, once)

    def test_ornek_telegram_teyit_yok(self):
        self.uretim.telegram.return_value = None
        with self.assertRaises(RuntimeError):
            bot.ornek(self.ornek)
        bot.guncelle.assert_not_called()
        bot.depo_koy.assert_not_called()

    def test_ornek_kontrol_uyarisi_gizlenmez(self):
        self.uretim.sonra.return_value = ['Sahne uyumsuz']
        bot.ornek(self.ornek)
        self.assertIn('Sahne uyumsuz', self.uretim.telegram.call_args.args[1])
        bot.guncelle.assert_not_called()
        bot.depo_koy.assert_not_called()

    def test_ornek_bilinmeyen_konu_yasak(self):
        with self.assertRaises(ValueError):
            bot.ornek('../baska')
        self.uretim.ses.seslendir.assert_not_called()
        self.uretim.telegram.assert_not_called()

    def test_hazirlik_saati(self):
        self.assertTrue(self.saat(11, 29))
        bot.F.stadyum_baslat.assert_not_called()
        self.assertTrue(self.saat(11, 30))
        bot.F.stadyum_baslat.assert_called_once_with('yap', self.ana)

    def test_gunluk_seri_telegram_ve_tek_yayin(self):
        bot.yap(self.ana)
        self.program.hazirla.assert_called_once()
        self.assertEqual(self.program.hazirla.call_args.args[0].isoformat(), '2026-12-30')
        self.assertEqual(self.durum['konular'], ['eski', 'tek-plase'])
        self.assertEqual(self.durum['onay'], {'dosya': 'eski.mp4'})
        taslak = self.durum['seri_onay']
        self.assertEqual(taslak['tur'], 'kart')
        self.assertEqual(taslak['veri']['baslik'], 'Kart Testi')
        self.assertFalse(taslak['veri']['_tanitim'])
        self.assertNotIn('Kart verisi', taslak['veri']['aciklama'])
        self.assertFalse(taslak.get('bekle'))
        bot.depo_koy.assert_called_once()
        bot.F.reklam_dosyasi.assert_not_called()
        self.uretim.telegram.assert_called_once()
        self.assertIn('Kart Testi', self.uretim.telegram.call_args.args[1])
        self.assertIn('Kart verisi', self.uretim.telegram.call_args.args[1])
        self.assertTrue(self.saat(18, 59))
        bot.F.stadyum_baslat.assert_not_called()
        self.assertTrue(self.saat(19))
        self.assertTrue(self.saat(19, 47))
        bot.F.stadyum_baslat.assert_called_once_with('yukle', 'seri_onay')

    def test_pazar_tanitim_eklenir(self):
        bot.F.reklam_dosyasi.return_value = 'tanitim.mp4'
        bot.yap('seri:oto:2027-01-03')
        bot.F.reklam_dosyasi.assert_called_once_with('Puck')
        self.assertEqual(self.uretim.render.uret.call_args.args[2], 'tanitim.mp4')
        self.assertTrue(self.durum['seri_onay']['veri']['_tanitim'])

    def test_kalite_hatasi_otomatik_yayini_engeller(self):
        self.uretim.sonra.return_value = ['Ses kayması']
        bot.yap(self.ana)
        self.assertIn('Ses kayması', self.durum['seri_onay']['bekle'])
        self.uretim.telegram.assert_called_once()
        self.assertTrue(self.saat(19))
        bot.F.stadyum_baslat.assert_not_called()
        self.assertIn('Ses kayması', bot.F.mesaj.call_args.args[0])

    def test_onay_modunda_yukleme_yok(self):
        self.ayar['taslak_mod'] = True
        bot.yap(self.ana)
        self.assertTrue(self.saat(19))
        bot.F.stadyum_baslat.assert_not_called()
        self.assertIn('ozel onayla', bot.F.mesaj.call_args.args[0])


if __name__ == '__main__':
    unittest.main()
