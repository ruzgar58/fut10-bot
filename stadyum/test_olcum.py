"""python -m unittest stadyum.test_olcum"""
import json
import os
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import datetime, timedelta
from io import StringIO
from unittest.mock import Mock, patch

import stadyum_is as bot
from stadyum import olcum as O


def yanit(*items):
    r = Mock()
    r.json.return_value = {'items': list(items)}
    return r


def video(vid, saat, n, gizlilik='public'):
    return {'id': vid, 'statistics': {'viewCount': str(n), 'likeCount': '3', 'commentCount': '0'},
            'snippet': {'publishedAt': f'2027-01-03T{saat}:00:00Z', 'channelId': 'c'},
            'status': {'privacyStatus': gizlilik}}


class OlcumTest(unittest.TestCase):
    def setUp(self):
        saat = datetime(2027, 1, 4, 12, tzinfo=O.TR)
        self.gun = saat.date()
        self.sd = {'kanal': 'c', 'yayinlar': {k: {'baslik': k, 'izl': 0} for k in 'ABCDE'},
                   'abone_takip': {'kanal': 'c', 'gunler': {'2026-12-28': 209, '2025-01-01': 99}}}
        for p in [patch.dict(os.environ, YT_API_KEY='test-only'),
                  patch.object(O, '_simdi', return_value=saat),
                  patch.object(O.F.requests, 'get')]:
            self.get = p.start()
            self.addCleanup(p.stop)

    def test_haftalik(self):
        once = deepcopy(self.sd)
        self.get.side_effect = [
            yanit({'id': 'c', 'statistics': {'subscriberCount': '205', 'hiddenSubscriberCount': False}}),
            yanit(video('A', 16, 700), video('B', 17, 830), video('C', 10, 9000),
                  video('D', 16, 7500, 'unlisted'), video('E', 22, 6000))]
        p, r = O.guncel(self.sd, self.gun, {'A': (5, 'gecikmiş')})
        self.assertEqual(once, self.sd)
        self.assertEqual(set(p), {'yayinlar', 'abone_takip'})
        self.assertEqual(p['yayinlar']['A']['ertesi'],
                         dict(izl=700, begeni=3, yorum=0, yas_saat=17, gun='2027-01-04'))
        self.assertEqual(p['yayinlar']['D']['izl'], 0)
        self.assertNotIn('2025-01-01', p['abone_takip']['gunler'])
        self.assertIn('farkı -4', r)
        self.assertLess(r.index('830'), r.index('700'))
        for n in ['9000', '7500', '6000', 'test-only']:
            self.assertNotIn(n, r + json.dumps(p['abone_takip']))
        self.assertNotIn('test-only', json.dumps(p))
        self.assertEqual(O.guncel({**self.sd, **p}, self.gun, {}), ({}, ''))
        self.assertEqual(self.get.call_count, 2)

    def test_rss_ile_yedek(self):
        self.get.side_effect = TimeoutError('test-only')
        self.sd['yayinlar']['A'].update(yayin_zamani='2027-01-03T19:05:00+03:00', begeni=99)
        p, r = O.guncel(self.sd, self.gun, {'A': (0, 'a'), 'B': (500, 'b')})
        self.assertEqual(p['yayinlar']['A']['ertesi']['izl'], 0)
        self.assertNotIn('begeni', p['yayinlar']['A']['ertesi'])
        self.assertNotIn('ertesi', p['yayinlar']['B'])
        self.assertNotIn('farkı', r)
        self.assertNotIn('test-only', r + json.dumps(p))

    def test_gizli_veya_eksik_abone(self):
        for gizli in [True, False]:
            self.sd['abone_takip']['gunler'] = {'2026-12-29': 12}
            self.get.side_effect = [yanit({'id': 'c', 'statistics': {'subscriberCount': '43',
                                                                      'hiddenSubscriberCount': gizli}}), yanit()]
            p, r = O.guncel(self.sd, self.gun, {})
            self.assertEqual('2027-01-04' in p['abone_takip']['gunler'], not gizli)
            self.assertNotIn('farkı', r)

    def test_son_yirmi_ve_ornek_korunur(self):
        self.sd['yayinlar'] = {str(i): {} for i in range(40)}
        self.sd['yayinlar']['39']['ertesi'] = {'izl': 60}
        self.get.side_effect = [yanit(), yanit(video('39', 16, 210))]
        p, r = O.guncel(self.sd, self.gun + timedelta(days=1), {})
        self.assertEqual(r, '')
        self.assertEqual(p['yayinlar']['39']['ertesi']['izl'], 60)
        self.assertEqual(self.get.call_args.kwargs['params']['id'].split(','), list(self.sd['yayinlar'])[-20:])

    def test_anahtarsiz(self):
        os.environ['YT_API_KEY'] = ''
        p, r = O.guncel(self.sd, self.gun, {'A': (111, 'a')})
        self.get.assert_not_called()
        self.assertEqual(p['yayinlar']['A']['izl'], 111)
        self.assertNotIn('farkı', r)

    def test_olc_rss_birlesim_ve_tekrar(self):
        os.environ['YT_API_KEY'] = ''
        self.get.return_value.content = b"""<feed xmlns="http://www.w3.org/2005/Atom"
          xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/">
          <entry><yt:videoId>A</yt:videoId><title>A &amp; B</title><media:group>
          <media:community><media:statistics views="704"/></media:community></media:group></entry></feed>"""
        durum = deepcopy(self.sd)
        del durum['yayinlar']['B']
        durum['yayinlar']['A']['baslik'] = 'Yenilendi'
        durum['yayinlar']['F'] = {'izl': 22}
        def kaydet(fn):
            fn(durum)
            return durum
        with patch.object(bot, 'oku', side_effect=[self.sd, durum]), \
             patch.object(bot, 'guncelle', side_effect=kaydet) as yaz, patch.object(bot.F, 'mesaj') as bildir:
            y = bot.olc(self.gun + timedelta(days=1))
            self.assertEqual(y['A'], {'izl': 704, 'baslik': 'Yenilendi'})
            self.assertEqual(y['F']['izl'], 22)
            self.assertNotIn('B', y)
            self.assertEqual(y, bot.olc())
            self.get.assert_called_once()
            yaz.assert_called_once()
            bildir.assert_called_once()
            self.assertIn('Haftalık', bildir.call_args.args[0])

    def test_olc_rss_hatasi_ve_api(self):
        self.get.side_effect = [TimeoutError('test-only'), yanit(), yanit(video('A', 16, 212))]
        durum = deepcopy(self.sd)
        with patch.object(bot, 'oku', return_value=self.sd), \
             patch.object(bot, 'guncelle', side_effect=lambda fn: fn(durum) or durum), \
             patch.object(bot.F, 'mesaj'), redirect_stdout(StringIO()) as kayit:
            self.assertEqual(bot.olc()['A']['ertesi']['izl'], 212)
            self.assertNotIn('test-only', kayit.getvalue())

    def test_olc_ayni_gun_push_cakismasi(self):
        self.get.side_effect = [TimeoutError(), yanit(), yanit(video('A', 16, 212))]
        durum = deepcopy(self.sd)
        durum['abone_takip']['son'] = self.gun.isoformat()
        durum['yayinlar']['A']['izl'] = 761
        def kaydet(fn):
            fn(deepcopy(self.sd))
            fn(durum)
            return durum
        with patch.object(bot, 'oku', return_value=self.sd), \
             patch.object(bot, 'guncelle', side_effect=kaydet), patch.object(bot.F, 'mesaj') as bildir:
            self.assertEqual(bot.olc()['A']['izl'], 761)
            bildir.assert_not_called()

    def test_yukleme_zamani(self):
        durum = dict(seri_onay={'dosya': 'test.mp4', 'veri': {'baslik': 'Test'}})
        with patch.object(bot, 'oku', return_value=durum), patch.object(bot, 'depo_al'), \
             patch.object(bot.os, 'makedirs'), patch.object(bot.os.path, 'getsize', return_value=4000000), \
             patch.object(bot.F, 'yt_yukle', return_value='abcd'), patch.object(bot.F, 'durum_oku', return_value={}), \
             patch.object(bot, 'guncelle', side_effect=lambda fn: fn(durum)), patch.object(bot.F, 'mesaj'):
            bot.yukle('seri_onay')
        video_kaydi = durum['yayinlar']['abcd']
        zaman = datetime.fromisoformat(video_kaydi['yayin_zamani'])
        self.assertEqual(zaman.utcoffset(), timedelta(hours=3))
        self.assertEqual(video_kaydi['gun'], zaman.date().isoformat())


if __name__ == '__main__':
    unittest.main()
