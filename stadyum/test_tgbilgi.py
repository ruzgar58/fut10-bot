"""Telegram okumaları. Testler ağ veya gerçek hesap kullanmaz."""
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import datetime, timezone
from io import StringIO
from unittest import TestCase
from unittest.mock import patch

from stadyum import tgbilgi as T


class BilgiTest(TestCase):
    def setUp(self):
        self.ayar = {"saat": 19, "aktif": True}
        self.an = datetime(2027, 1, 3, 22, 30, tzinfo=timezone.utc)
        self.kanal = "UC" + "x" * 22
        self.sd = {"kanal": self.kanal, "son": "A", "yayinlar": {
            "A": {"baslik": "Savunma", "izl": 1213, "gun": "2026-12-29"}}}
        self.ag = self.enterContext(patch.object(T.olcum.F.requests.sessions.Session, "request",
                                                 side_effect=AssertionError("Ağ çağrısı")))
        self.bildir = self.enterContext(patch.object(T.olcum.F, "mesaj"))
        self.yukle = self.enterContext(patch.object(T.olcum.F, "yt_yukle"))

    def sor(self, k):
        once = deepcopy((self.ayar, self.sd))
        with redirect_stdout(StringIO()) as kayit:
            r = T.yanit(k, self.ayar, self.sd, self.an)
        self.assertEqual(kayit.getvalue(), "")
        self.assertEqual(once, (self.ayar, self.sd))
        self.ag.assert_not_called()
        self.bildir.assert_not_called()
        self.yukle.assert_not_called()
        return r

    def test_program(self):
        r = self.sor("/program")
        self.assertIn("Pazartesi (bugün)", r)
        self.assertIn("19.00", r)
        self.assertEqual(1, r.count("Futjeton.net"))
        self.assertIn("Paket açılışı", r)
        for gun in T._GUN:
            self.assertIn(gun, r)
        self.ayar.update(aktif=False, saat=21)
        r = self.sor("program")
        self.assertIn("21.00", r)
        self.assertIn("duraklatıldı", r)
        self.assertNotIn("Otomatik yayın", r)

    def test_olcumler_ve_uyari(self):
        self.sd['seri_onay'] = {'gun': '2027-01-04', 'veri': {'baslik': 'Pas mı şut mu?'},
            'kalite': {'ps': 3, 'yon_kare': 77, 'ses_ms': 0.0, 'sure': 11.56},
            'bekle': ['Yazı topu kapatıyor.']}
        r = self.sor("kontrol")
        for ifade in ("04.01.2027", "Pas mı şut mu?", "77 kare", "PlayStation · 3",
                      "0 ms", "11,56 sn", "Yazı topu kapatıyor.", "Savunma", "kayıtlı değil"):
            self.assertIn(ifade,r)
        self.assertNotIn("temiz", r.lower())
        self.assertEqual(r.count("77 kare"), 1)

    def test_eski_kayit_ve_eksik_ses(self):
        self.sd['onay'] = {'veri': {'baslik': 'Eski'}}
        self.sd['yayinlar']['A']['kalite'] = {'ses_ms': None, 'ps': 0, 'yon_kare': 25}
        r = self.sor('kontrol')
        self.assertIn("Eski", r)
        self.assertIn("kayıtlı değil", r)
        self.assertIn("ölçülmedi", r)
        self.assertNotIn("0 ms", r)
        self.assertIn('PlayStation · 0', r)
        self.assertIn('25 kare', r)
        self.assertNotIn("geçti", r.lower())

    def test_kanal_performansi_birlesir(self):
        self.sd['abone_takip'] = {'kanal': self.kanal, 'gunler': {'2027-01-04':8, '2026-12-28':2}}
        with patch.object(T.olcum, '_aboneler', return_value='Özel ölçüm') as o:
            r = self.sor('performans')
        self.assertIn('farkı +6', r)
        self.assertIn("Özel ölçüm", r)
        self.assertIn('1.213 izlenme', r)
        o.assert_called_once_with(self.kanal, self.sd['yayinlar'], datetime(2027,1,4).date())

    def test_izinsiz_ve_tarih(self):
        self.sd['abone_takip'] = {'kanal': self.kanal, 'gunler': {'2027-01-02':123}}
        self.sd['yayinlar']['A']['izl'] = 0
        with patch.object(T.olcum.F,'yt_izin',return_value=''):
            r = self.sor('performans')
            self.assertIn('123 (02.01.2027)', r)
            self.assertIn("bağlantısı yok", r)
            self.assertNotIn("0 izlenme", r)
            self.sd['abone_takip']['kanal'] = 'diğer'
            self.assertNotIn('123', self.sor('performans'))
            self.sd.clear()
            self.assertIn("Kanal kaydı bulunamadı", self.sor('performans'))
            self.assertEqual(self.sor('onayla'), '')
