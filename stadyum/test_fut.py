"""Yalnız yerel örneklerle FC 27 Ultimate Team keşif sınırlarını doğrula."""
from datetime import datetime, timezone
from unittest import TestCase
from unittest.mock import Mock, patch

try:
    from . import kesif, sinyal
except ImportError:
    import kesif, sinyal


class FutTest(TestCase):
    def test_istenmeyen_baslik_ve_sorular(self):
        for konu in (
            "Paket açılımı", "Paketlerimizden çıkanlar", "paketleri açıyoruz",
            "Pack opening", "My best packs", "I packed a hero", "player picks",
            "85+ Player Pick", "87+ icon pick", "Oyuncu seçimi", "Rivals ödülleri",
            "Weekend League rewards", "WL ödül paketi", "Coin satın al", "250k coins sale",
            "FUTjeton indirim kodu", "Kariyer modu", "Manager career", "Pro Clubs",
            "FC Mobile", "Rocket League", "Online seasons", "Volta", "FC26",
            "FUT 25", "EAFC24", "eFootball", "FC 28", "sızıntı", "leaks",
        ):
            with self.subTest(konu=konu):
                s = "FC 27 Ultimate Team " + konu + " savunma nasıl yapılır?"
                self.assertFalse(sinyal.uygun(s))
                self.assertFalse(sinyal.uygun(s, kesin=True))
                self.assertIsNone(kesif.turu(s))
                self.assertFalse(sinyal.oner([s], [], []))

    def test_baglam_ve_soru_ayrimi(self):
        for s in ("FC 27 plase nasıl atılır?", "İlk dokunuş nasıl yapılır?",
                  "Kornerde oyuncu seçimi nasıl yapılır?", "EAFC27 ara pası nasıl atılır?"):
            self.assertTrue(sinyal.uygun(s))
            self.assertTrue(sinyal.oner([s], [], []))
            self.assertFalse(sinyal.uygun(s, kesin=True))
        self.assertTrue(sinyal.uygun('FUT 27 100K coins squad', kesin=True))
        self.assertFalse(sinyal.uygun('FUT 27 100K coins squad buy coins', kesin=True))
        self.assertFalse(sinyal.uygun(None))

    def test_fut_dersleri_ve_iki_kanal(self):
        for s, beklenen in [
            ("Kadro Kurma Görevi FC27", "KKG"),
            ("FC 27 KKG", "KKG"),
            ("SBC review FC27", "KKG"),
            ("FC 27 150K kadro kurma", "Bütçeli"),
            ("FC27 1M budget squad", "Bütçeli"),
            ("EA FC 27 Kart karşılaştırması", "İki kartı"),
            ("Ultimate Team A vs B", "İki kartı"),
            ("FC27 player review", "İki kartı"),
            ("FC 27 FUT Champions", "Weekend League"),
            ("FC 27 WL", "Weekend League"),
            ("FC 27 Division Rivals", "Rivals"),
            ("FC 27 Squad Chemistry", "kimyası"),
            ("EAFC27 evrim rehberi", "Evrim"),
        ]:
            with self.subTest(s=s):
                self.assertTrue(sinyal.uygun(s, kesin=True))
                videolar = [dict(id=f'fakevideo0{i}', kanal=kanal, baslik=s, gun=1)
                           for i, kanal in enumerate(['A', 'B'])]
                self.assertFalse(sinyal.oner([], videolar[:1], []))
                sonuc = sinyal.oner([], videolar, [])
                self.assertIn(beklenen, sonuc[0]['konu'])
                self.assertFalse(sinyal.oner([], videolar, [sonuc[0]['konu']]))
                for v in videolar:
                    v['baslik'] = 'FC 27 plase şut'
                self.assertFalse(sinyal.oner([], videolar, []))

    def test_rapor_kaynak_gosterir(self):
        self.assertEqual(len(kesif.KANAL), len(set(kesif.KANAL)))
        self.assertTrue({'zgocbrayt', 'kobemir'}.issubset(kesif.TR_KANAL))
        self.assertTrue({'AuzioMF', 'InceptionFC'}.issubset(kesif.KANAL))
        v = [dict(id=f'fakevideo0{i}', kanal='ornek', baslik=b, gun=2, izl=n)
             for i,(b,n) in enumerate([('FC 27 Rivals', 9000), ('FUT 27 ödülleri', 9300),
                 ('FC27 frikik', 9800)] + [('FUT 27 WL', 1000)] * 6)]
        iyi = kesif.puanla(v)
        self.assertEqual(['fakevideo00'], [x['id'] for x in iyi])
        r = kesif.rapor(v)
        for t in ('@ornek', '9.000 izlenme', 'https://www.youtube.com/watch?v=fakevideo00'):
            self.assertIn(t,r)
        for t in ('ödül', 'frikik', 'fakevideo01'):
            self.assertNotIn(t, r)
            self.assertNotIn(t, kesif.ek_not(v))
        self.assertNotIn("watch?v=", kesif.rapor([{**iyi[0], "id":"a&b=1"}]))

    def test_rss_yorumlari(self):
        xml = ''.join(f'<entry><title>{b}</title><yt:videoId>fakevideo0{i}</yt:videoId>'
                      '<published>2026-12-27T00:00:00Z</published><statistics views="5000"/></entry>'
                      for i,b in enumerate(['FC 27 KKG', 'FC 27', 'FC 27 Ultimate Team ödülleri']))
        q = kesif.coz(xml,'ornek',datetime(2026,12,28,tzinfo=timezone.utc),fut=True)
        self.assertEqual(['FC 27 KKG'], [v['baslik'] for v in q])
        liste = ['Korner nasıl kullanılır?', 'Kariyer modu nasıl oynanır?', 'SBC packs nasıl alırım?']
        r = Mock(status_code=200, text='')
        r.json.return_value = {'items':[{'snippet':{'topLevelComment':{'snippet':{'textDisplay':s}}}}
                                        for s in liste]}
        with patch.object(kesif.F.requests, 'get', return_value=r):
            self.assertEqual([liste[0]], kesif.yorum_sorulari('ornek',['fakevideo00']))
