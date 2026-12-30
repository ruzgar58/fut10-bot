"""Seslendirme koduna giden gerçek metni çevrimdışı denetler."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import fut10 as F


class TusSesi(unittest.TestCase):
    def metni_al(self, metin, dil='tr'):
        veri = {'data':'AAA=', 'mimeType':'audio/pcm;rate=24000'}
        yanit = {'candidates':[{'content':{'parts':[{'inlineData':veri}]}}]}
        with patch.object(F,'model_sec',return_value=['tts']), patch.object(
                F,'gemini_istek',return_value=yanit) as istek:
            F.ses_uret(metin,'Puck',dil)
        govde = istek.call_args.args[1]('tts')
        ses = govde['generationConfig']['speechConfig']['voiceConfig']['prebuiltVoiceConfig']
        self.assertEqual(ses['voiceName'],'Puck')
        return govde['contents'][0]['parts'][0]['text']

    def test_ses_ve_goruntu(self):
        yol = Path(__file__).parent / 'bolumler' / 'karar-sut-acisi.json'
        bolum = next(b for b in json.loads(yol.read_text(encoding='utf-8'))['bolumler']
                     if 'R1' in b['metin'])
        okunan = self.metni_al(bolum['metin'])
        self.assertIn('re bir tuşunu basılı tut',okunan)
        self.assertNotIn('R1',okunan)
        self.assertIn('R1',bolum['yazi'])
        self.assertIn('R1',bolum['kombo'][0]['tuslar'])

    def test_kod_icinde_degistirme(self):
        metin = "R10 R12 AR1 L10 EL1 RTB R1x"
        self.assertEqual(self.metni_al(metin),metin)

    def test_diger_diller(self):
        for dil in ('en','ar'):
            self.assertEqual(self.metni_al('R1 + L2',dil),'R1 + L2')

    def test_diger_platform(self):
        self.assertEqual(self.metni_al('RB + LB'),'Ar Bi + El Bi')

    def test_omuz_tuslari(self):
        self.assertEqual(self.metni_al('L1, R1, şut. L2, R2.'),
                         'le bir, re bir, şut. le iki, re iki.')
        self.assertEqual(self.metni_al('l1, r1, L 2, R 2'), 'le bir, re bir, le iki, re iki')

    def test_basili_tut_ve_tek_basma(self):
        self.assertEqual(self.metni_al("L1 ve R1'e birlikte basılı tutup vur."),
                         "le bir ve re bir tuşlarını birlikte basılı tutup vur.")
        self.assertEqual(self.metni_al("R2’ye basılı tut."), "re iki tuşunu basılı tut.")
        self.assertEqual(self.metni_al("R1'e bas."), "re bir'e bas.")
