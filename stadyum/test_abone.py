"""Özel kanal ölçümlerinin sınırlarını çevrimdışı kontrol et."""
import json
import os
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import date, timedelta
from io import StringIO
from unittest.mock import Mock, patch

from stadyum import olcum as O


class AboneTest(unittest.TestCase):
    def setUp(self):
        self.gun = date(2027, 1, 4)
        self.sd = {'kanal': 'UC' + 'x'*22,
                   'yayinlar': {k: {'baslik': 'Ders ' + k} for k in 'ABCDE'}}
        self.env = self.enterContext(patch.dict(os.environ, YT_API_KEY=''))
        self.izin = self.enterContext(patch.object(O.F, 'yt_izin', return_value='var'))
        self.token = self.enterContext(patch.object(O.F, 'yt_token', return_value='ornek-belirtec'))
        self.get = self.enterContext(patch.object(O.F.requests, 'get'))
        self.get.return_value = Mock(status_code=200)
        self.yanit = self.get.return_value.json
        self.sutun = [{'name': x} for x in ('video', 'views', 'averageViewPercentage', 'subscribersGained')]

    def olc(self):
        sd = deepcopy(self.sd)
        with redirect_stdout(StringIO()) as kayit:
            yama, rapor = O.guncel(sd, self.gun, {}, ozel=True)
        self.assertEqual(self.sd, sd)
        self.assertEqual(self.sd['yayinlar'], yama['yayinlar'])
        self.assertEqual(yama['abone_takip'], {'kanal': sd['kanal'], 'son': str(self.gun), 'gunler': {}})
        self.assertEqual(kayit.getvalue(), '')
        self.assertNotIn('ornek-belirtec', json.dumps(yama) + rapor)
        return rapor

    def test_sadece_bilinen_kanalda_en_cok_abone_getiren_uc_video(self):
        self.yanit.return_value = {
            'columnHeaders': self.sutun,
            'rows': [['A', 751, 122.5, 8], ['B', 1200, 55, 2], ['C', 250, 70, 3],
                     ['D', 325, None, 3], ['E', 8000, 0, 0], ['yabanci', 9999, 60, 999]]}
        r = self.olc()
        self.assertLess(r.index('Ders A'), r.index('Ders D'))
        self.assertLess(r.index('Ders D'), r.index('Ders C'))
        self.assertIn('8 yeni abone · 751 izlenme · ortalama izlenen kısım %122,5', r)
        self.assertIn('izlenme oranı yok', r)
        for deger in ['Ders B', 'Ders E', '9999', 'yabanci']:
            self.assertNotIn(deger, r)
        self.get.assert_called_once()
        opts = self.get.call_args.kwargs
        self.assertEqual(opts['headers'], {'Authorization': 'Bearer ornek-belirtec'})
        self.assertFalse(opts['allow_redirects'])
        self.assertEqual(opts['params'], {
            'ids': 'channel==' + self.sd['kanal'], 'dimensions': 'video',
            'startDate': '2026-12-06', 'endDate': '2027-01-02',
            'metrics': 'subscribersGained,averageViewPercentage,views',
            'sort': '-subscribersGained', 'maxResults': 200})

    def test_olculen_sifir_ile_eksik_veri_ayri_tutulur(self):
        self.yanit.return_value = {'columnHeaders': self.sutun, 'rows': [
            ['A', 100, 1.5, None], ['B', 102, float('nan'), 0], ['C', 5, 50, -1]]}
        r = self.olc()
        self.assertIn('Ders B', r)
        self.assertIn('0 yeni abone', r)
        self.assertNotIn('Ders A', r)
        self.assertNotIn('Ders C', r)
        self.assertNotIn('nan', r)
        for veri in [{}, {'columnHeaders': self.sutun, 'rows': [['A', 12], ['X', 300, 60, 1]]}]:
            self.yanit.return_value = veri
            r = self.olc()
            self.assertIn('ölçümü yok', r)
            self.assertNotIn('0 yeni abone', r)

    def test_izin_403_ve_hata_ayrimi(self):
        self.izin.return_value = ''
        self.assertIn('bağlantısı yok', self.olc())
        self.get.assert_not_called()
        self.token.assert_not_called()
        self.izin.return_value = 'var'
        self.get.return_value.status_code = 403
        self.assertIn('erişimi reddedildi', self.olc())
        self.yanit.assert_not_called()
        self.get.side_effect = TimeoutError('ornek-belirtec')
        self.assertIn('ölçümü alınamadı', self.olc())
        self.token.side_effect = RuntimeError('ornek-belirtec')
        self.assertIn('ölçümü alınamadı', self.olc())

    def test_acik_onay_ve_pazartesi_gerekli(self):
        O.guncel(self.sd, self.gun, {})
        O.guncel(self.sd, self.gun + timedelta(days=1), {}, ozel=True)
        self.sd['kanal'] = 'MINE'
        self.assertIn('eksik', self.olc())
        self.get.assert_not_called()
        self.token.assert_not_called()


if __name__ == '__main__':
    unittest.main()
