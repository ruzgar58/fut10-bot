"""Ağsız seçim, ölçüm, entegrasyon ve tekrar kontrolleri."""
import io
import random
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import date, datetime, timedelta
from unittest.mock import Mock, patch

import stadyum_is as bot
from stadyum import olcum, seri, tgbilgi
from stadyum.performans import hesapla
from stadyum.takvim_karsilastir import karsilastir, program

G = date(2026, 12, 30)
KANAL = 'UC' + 'a'*22


def video(tur, n, yas=8, **kw):
    return dict(tur=tur, gun=str(G-timedelta(days=yas)), izl=n, **kw)


def ornek():
    return {str(i):video(t, 1000) for i,t in enumerate(('komik','taktik','tek','soru'))}


class Secim(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch('socket.socket.connect', side_effect=AssertionError('ağ yasak')))
        self.v = ornek()

    def test_bos_ve_az(self):
        for y in (None, {}, [], {'v':video('komik', 999999)}, dict(list(self.v.items())[:3])):
            for i in range(7):
                g = G+timedelta(days=i)
                self.assertEqual(seri.bugun_tur(g, y), seri.TAKVIM[g.weekday()])

    def test_yas(self):
        self.v['1'] = video('taktik', 1000, 2)
        m = hesapla(G, self.v)
        self.assertGreater(m.puan['taktik'], m.puan['komik'])

    def test_yeni_sifir_ve_bozuk(self):
        y = {str(i):v for i,v in enumerate([video('soru', n) for n in
             (None, -1, True, 0, 10**400, float('inf'), float('nan'), 'bozuk')]+
             [None, {}, video('tek',100,-1), video('tek',100,29), video('tek',100,1),
              video('tek',0,1), dict(tur='tek',gun='?',izl=100)])}
        m = hesapla(G, y)
        self.assertEqual(m.puan, {})
        self.assertIn((G-timedelta(days=1), 'tek'), m.gecmis)

    def test_izlenme_secimi_degistirir(self):
        for vid,v in self.v.items():
            y = {**self.v, vid:video(v['tur'], 7000)}
            self.assertEqual(seri.bugun_tur(G+timedelta(days=1), y), v['tur'])

    def test_erken_olcum(self):
        for i,v in self.v.items():
            v.update(ertesi=dict(gun=str(G-timedelta(days=7)), yas_saat=16, izl=100 if i!='2' else 1000))
        self.v['2']['izl'] = 900
        self.v['0']['izl'] = 80000
        m = hesapla(G,self.v)
        self.assertEqual(m.erken,4)
        self.assertGreater(m.puan['tek'], m.puan['komik'])
        self.v['2']['ertesi']['yas_saat'] = 21
        self.v['1']['ertesi']['gun'] = '2099-01-01'
        self.assertEqual(hesapla(G,self.v).erken,0)

    def test_tutma_ve_eksik(self):
        m = hesapla(G,self.v,{'0':130, '1':40, '2':float('nan')})
        self.assertGreater(m.puan['komik'],0)
        self.assertLess(m.puan['taktik'],0)
        self.assertEqual(m.puan['tek'],m.puan['soru'])
        self.assertEqual(m.oran,2)
        self.assertEqual(seri.bugun_tur(G+timedelta(days=1),model=m),'komik')
        self.assertEqual(hesapla(G,self.v,{'1':90}),hesapla(G,self.v))

    def test_tek_uc_sonuc_sinirli(self):
        self.v['0']['izl'] = 10**12
        self.assertLess(hesapla(G,self.v).puan['komik'],.25)

    def test_tema_siralama(self):
        self.v['2'].update(baslik='Plase şutu', izl=9900)
        m = hesapla(G,self.v)
        kod = ['tek-makas','tek-plase']
        self.assertEqual(program._hazir(kod,[],[],m)[1], 'tek-plase')
        self.assertEqual(program._hazir(kod,[],['Plase şutu'],m)[1], 'tek-makas')
        self.assertEqual(program._hazir(kod,['tek-plase'],[],m)[1], 'tek-makas')
        aday = [dict(konu=x,yorum=1,kanal=0) for x in ('Bir konu',next(iter(m.tema)))]
        self.assertEqual(program._en_iyi(aday,m), aday[1])
        aday[0]['yorum'] += 1
        self.assertEqual(program._en_iyi(aday,m), aday[0])

    def test_takvim_sabit_olcum(self):
        sd = dict(yayinlar=self.v, konular=[seri.ILK,seri.DEVAM])
        self.v['0']['izl'] = 999999
        eski = deepcopy(sd)
        for i in range(7):
            g = G+timedelta(days=i)
            plan = seri.hafta(g,sd)
            tur = [t for _,t in plan]
            self.assertGreaterEqual(len(set(tur)),5)
            self.assertLessEqual(max(Counter(tur).values()),2)
            self.assertTrue(all(t not in tur[max(0,j-2):j] for j,t in enumerate(tur)))
            self.assertEqual(plan, seri.hafta(g,sd))
        self.assertEqual(sd,eski)
        self.assertEqual(seri.bugun_tur(G,self.v),'kart')

    def test_ek_yayinli_2000_hafta(self):
        rng = random.Random(32)
        for i in range(2000):
            y = {str(j):dict(tur=rng.choice([*seri.TAKVIM,'tek']),
                             gun=str(G-timedelta(days=rng.randint(1,24))),
                             izl=rng.randint(10,9000)) for j in range(18)}
            hafta = [t for _,t in seri.hafta(G,dict(yayinlar=y))]
            self.assertGreaterEqual(len(set(hafta)),5,(i,hafta))
            self.assertLessEqual(max(Counter(hafta).values()),2,(i,hafta))
            self.assertFalse(any(t in hafta[max(0,n-2):n] for n,t in enumerate(hafta)),(i,hafta))

    def test_tek_biterse(self):
        self.v['2']['izl'] = 99999
        self.assertNotEqual(seri.bugun_tur(G+timedelta(days=1),self.v,kullanilan=seri.TEK),'tek')

    def test_ikili_yan_yana(self):
        m = hesapla(G,self.v)
        self.assertTrue(seri.ikili(G,m,[]))
        self.assertFalse(seri.ikili(G,m,[],[(G-timedelta(days=1),'oyunici')]))
        self.assertNotEqual(program.sahne('oyunici',G,m,[],[])[1], seri.DEVAM)
        self.assertEqual(program.sahne('komik',G,m,[],[])[1], seri.ILK)
        yarin = G+timedelta(days=1)
        t = seri.bugun_tur(yarin,model=m,ek=[(G,'komik')],kullanilan=[seri.ILK])
        self.assertEqual(t,'oyunici')
        self.assertEqual(program.sahne(t,yarin,m,[seri.ILK],[])[1],seri.DEVAM)

    def test_program_ve_elle_secim(self):
        self.v['2']['izl'] = 9000
        sd = dict(yayinlar=self.v)
        g = G+timedelta(days=1)
        args = (g,sd,[],'-',Mock(),Mock())
        self.assertEqual(program.hazirla(*args)[1],'tek')
        self.assertEqual(program.hazirla(*args,plan='taktik')[1],'taktik')
        self.assertIn('TEK HAREKET',program.yarin(G,19,'tek'))
        self.assertIn('Perşembe (bugün) · Tek hareket',tgbilgi.program({},g,sd))

    def test_analiz(self):
        with patch.object(olcum.F,'yt_izin',return_value=True), \
             patch.object(olcum.F,'yt_token',return_value='gizli'), \
             patch.object(olcum.F.requests,'get') as get, redirect_stdout(io.StringIO()) as log:
            r = get.return_value
            r.status_code = 200
            r.json.return_value = dict(columnHeaders=[dict(name=k) for k in
                ('averageViewPercentage','video','views')], rows=[
                [124.5,'1',47], [85,'x',30], ['?','2',1], [80,'0',0], [float('nan'),'3',3], []])
            self.assertEqual(olcum.tutma(KANAL,self.v,G),{'1':124.5})
            self.assertEqual(get.call_args.kwargs['params']['endDate'],'2026-12-28')
            self.assertFalse(get.call_args.kwargs['allow_redirects'])
            r.status_code = 403
            self.assertEqual(olcum.tutma(KANAL,self.v,G),{})
            get.side_effect = TimeoutError('gizli')
            self.assertEqual(olcum.tutma(KANAL,self.v,G),{})
            self.assertEqual(log.getvalue(),'')
        self.assertEqual(self.v,ornek())

    def test_izin_yok(self):
        with patch.object(olcum.F,'yt_izin',return_value=''), patch.object(olcum.F,'yt_token') as token:
            self.assertEqual(olcum.tutma(KANAL,self.v,G),{})
            token.assert_not_called()

    def test_oto_taze_veri_ile_secim(self):
        # Gerçek yap() akışını senaryo yazılmadan önce durdur.
        class Dur(Exception):
            pass
        sd = dict(yayinlar={}, kanal=KANAL)
        gun = G+timedelta(days=1)
        self.v['1']['izl'] = 9000
        for ad, sonuc in [('fontlari_hazirla',None),('ffmpeg_hazirla',None),('durum_oku',{})]:
            self.enterContext(patch.object(bot.F,ad,return_value=sonuc))
        self.enterContext(patch.object(bot.F,'CIKTI',self.enterContext(tempfile.TemporaryDirectory())))
        self.enterContext(patch.object(bot,'oku',return_value=sd))
        self.enterContext(patch.object(bot,'olc',return_value=self.v))
        self.enterContext(patch.object(olcum,'tutma',return_value={'2':42.52,'1':97.71}))
        self.enterContext(patch.object(olcum,'_simdi',return_value=datetime(2026,12,31)))
        self.enterContext(patch.dict(sys.modules,{'seslendir':Mock(),'uret':Mock()}))
        self.enterContext(patch.object(sys,'path',sys.path.copy()))
        with patch.object(bot,'numarala',side_effect=Dur) as sec, self.assertRaises(Dur):
            bot.yap('seri:oto:'+str(gun))
        v = sec.call_args.args[0]
        self.assertTrue(v['id'].startswith('taktik-'))
        self.assertIn('YARIN',v['yarin'])
        self.assertNotIn('97.71',str(v))
        self.assertEqual(sd,dict(yayinlar={}, kanal=KANAL))

    def test_karsilastirma_salt_okunur(self):
        sd = dict(yayinlar=self.v)
        once = deepcopy(sd)
        with patch.object(program.F.requests,'get',side_effect=AssertionError), \
             patch.object(program.yaz,'yaz',side_effect=AssertionError):
            v = karsilastir(G,sd)
        self.assertEqual(sd,once)
        self.assertEqual(len(v['takvim']),7)
        self.assertEqual(len({x['eski'] for x in v['takvim']}),7)
        self.assertEqual(v['puanlanan'],4)
