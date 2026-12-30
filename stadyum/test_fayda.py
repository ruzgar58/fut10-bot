"""Çevrimdışı konu, rol ve karşılaştırma regresyonları."""
import tempfile
import unittest
from datetime import date
from unittest.mock import patch

from stadyum import fayda, sinyal, kartgunu as K
from stadyum.takvim_karsilastir import program as P
from stadyum.test_kartgunu import kayit


class FaydaTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch('socket.socket.connect',side_effect=AssertionError('ağ kapalı')))
        self.d = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(K.F,'CIKTI',self.d))
        self.g = date(2027,1,1)

    def test_sorun_ve_karar(self):
        aday = [dict(konu=t,yorum=2) for t in
                ('Hücum önerileri', 'Bek ileride kaldığında kanadı kim kapatmalı?')]
        self.assertEqual(fayda.en_iyi(aday,[]),aday[1])
        aday[0]['yorum'] = 21
        self.assertEqual(fayda.en_iyi(aday,[]),aday[0])

    def test_farkli_kaynak_ayni_beceri(self):
        a = [dict(konu=q,kanal=2) for q in
             ('Kaleciyle karşı karşıya hangi köşeye vurmalıyım?', 'İlk dokunuşta topu hangi yöne açmalıyım?')]
        son = ['Plase şut','Kaleciye aşırtma']
        self.assertEqual(fayda.en_iyi(a,son),a[1])
        self.assertEqual(fayda.alan('Kornerden sonra kontra'), 'duran')

    def test_puan_bilmecesi(self):
        for baslik in ('Pelé ve Raphinha | Şut puanı kimde daha yüksek?',
                       'Hangi kartın pas puanı daha yüksek?', 'Hız puanı kimde fazla?'):
            self.assertTrue(fayda.yalniz_puan(dict(baslik=baslik)))
        self.assertFalse(fayda.yalniz_puan(dict(baslik='Şutun 96, yine kaleciye mi takılıyorsun?')))

    def test_sut_sorusu_yerine_yedek(self):
        with patch.object(P.kartgunu,'bolum',return_value=(
                {'id':'test','baslik':'Şut puanı kimde daha yüksek?'},'test')):
            v,t,k,n = P.hazirla(self.g,{},[],'-',list,list,plan='kart')
            self.assertEqual(t,'tek')
            self.assertIn('yedek',n)
            self.assertFalse(fayda.yalniz_puan(v))

    def test_roller_ters_ve_esit(self):
        a,b = kayit("Bir",96),kayit("İki",90)
        b["faceStatsV2"]["faceDribbling"]=94
        a,b = K._aday(a,''), K._aday(b,'')
        cevap = K._sonuc(a,b,('ŞUT','DRİPLİNG'))
        self.assertIn("Vuruş için Bir",cevap)
        self.assertIn("dönüş için İki",cevap)
        self.assertEqual(cevap,K._sonuc(b,a,('ŞUT','DRİPLİNG')))
        self.assertIn("eşit",K._sonuc(a,b,('PAS','DRİPLİNG')))

    def test_farkli_roller_en_buyuk_sut_farkindan_once(self):
        x,y,z = kayit("AdayA",99),kayit("AdayB",85),kayit("AdayC",92)
        z['faceStatsV2']['faceDribbling'] = 97
        y['faceStatsV2']['faceDribbling'] = 81
        with patch.object(K.F.requests,'get') as get:
            get.return_value.status_code=200
            get.return_value.json.return_value={'data':[x,y,z]}
            v,k = K.bolum([],[])
        self.assertEqual(set(v['_kartlar']),{'AdayA','AdayC'})
        self.assertIn('97 top sürme',v['aciklama'])
        self.assertNotIn('daha yüksek',v['baslik'])
        self.assertIn('R1',v['bolumler'][1]['yazi'])
        self.assertIn('dönüş için AdayC',v['bolumler'][-1]['metin'])

    def test_pas_icin_sut_baraji_yok(self):
        x,y= kayit("Duvar",78),kayit("Koşucu",78)
        x["faceStatsV2"]["facePassing"]=95
        y["faceStatsV2"]["facePace"]=98
        with patch.object(K.F.requests,'get') as get:
            get.return_value.status_code=200
            get.return_value.json.return_value={'data':[x,y]}
            v,k=K.bolum(['tek-plase'],[])
        self.assertEqual(k,'ic-pas-ver-kos')
        self.assertIn('95 pas',v['aciklama'])
        self.assertIn('98 hız',v['aciklama'])
        self.assertIn('Üçgen',v['bolumler'][2]['metin'])
        self.assertNotIn('şut puanı',v['aciklama'].lower())

    def test_konu_eslesmesi(self):
        for q,ipucu in [('Bitiricilik mi şut gücü mü?','bitiricilik'),
                        ('Forvet PlayStyle nasıl seçilir?','oyun tarzı'),
                        ('Kalecinin üstüne vuruyorum neden?','açıyı'),
                        ('Yorulan kanadı nasıl değiştiririm?','yorulan')]:
            self.assertIn(ipucu,sinyal.oner([q],[],[])[0]['konu'].lower())
        self.assertEqual([],sinyal.oner(['Paket açılımı PlayStyle nasıl?'],[],[]))

    def test_ikili_ayriliyor(self):
        for i in range(7):
            q=P.arsiv(self.g.replace(day=i+1),[],['Pas ver ve koş'])
            self.assertNotEqual(sinyal.tema(q),sinyal.tema('İkiye birde şut mu pas mı?'))

    def test_arama_birlestirme(self):
        with patch.object(P.F,'yt_izin',return_value=True), patch.object(P.F,'yt_token',return_value='test'), \
             patch.object(P.F.requests,'get') as get:
            get.return_value.status_code=200
            get.return_value.json.return_value = {'rows':[
                ['korner',18],['TestUser plase',17],['finesse shot',15],['paket',200]]}
            sonuc=P._arama(self.g,[])
            self.assertIn('Plase',sonuc)
            self.assertNotIn('TestUser',sonuc)

    def test_tek_kartta_uydurma_yok(self):
        with patch.object(K.F.requests,'get') as get:
            get.return_value.status_code=200
            get.return_value.json.return_value={'data':[kayit()]}
            v,k=K.bolum([],[])
        self.assertNotIn('yıldız',v['aciklama'])
        self.assertEqual(len(v['_kartlar']),1)
        self.assertNotIn('önde',v['aciklama'])
