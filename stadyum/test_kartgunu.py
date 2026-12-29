"""Çevrimdışı kart dersi denetimi: python -m unittest stadyum.test_kartgunu"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from stadyum import kartgunu as K, kontrol


def kayit(ad="Örnek", sut=91):
    return dict(commonName=ad, position="ST", rarityName="Rare", overall=89,
                cardImageUrl="https://example.invalid/test.jpeg",
                faceStatsV2=dict(faceShooting=sut, faceDribbling=88, facePace=83,
                                 facePhysicality=70, facePassing=78, faceDefending=44))


class TestKart(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dizin = Path(tmp.name)
        for p in (patch.object(K.F, "CIKTI", tmp.name), patch.object(K.F.requests, "get")):
            self.get = p.start()
            self.addCleanup(p.stop)
        self.get.return_value.status_code = 200
        self.get.return_value.json.return_value = {"data": [kayit()]}

    def test_ozgun_kart_ve_senaryo(self):
        with patch.object(K.F, "kart_ciz", wraps=K.F.kart_ciz) as ciz:
            v, kn = K.bolum([], [])
        self.get.assert_called_once()
        self.assertEqual(self.get.call_args.args[0], K._API)
        self.assertEqual(1, ciz.call_count)
        veri = ciz.call_args.args[0]
        self.assertNotIn("fiyat", veri)
        self.assertNotIn("cardImageUrl", veri)
        self.assertEqual("91", dict(veri["statlar"])["ŞUT"])
        self.assertTrue(Path(v["_kartlar"]["Örnek"]).is_file())
        self.assertFalse(v["id"].startswith("tek-"))
        self.assertNotIn("seri", v)
        self.assertIn("91 ŞUT", v["baslik"])
        self.assertNotIn("fut.gg", str(v).lower())
        b = v["bolumler"][0]
        self.assertIn("doksan bir", b["metin"])
        self.assertEqual(b["kart"][0]["ad"], "Örnek")
        self.assertNotIn("kombo", b)
        self.assertEqual([], kontrol.metin(v))
        kaynak = json.loads((K._DIZIN / (kn + ".json")).read_text(encoding="utf-8"))
        self.assertEqual(kaynak["bolumler"][1:], v["bolumler"][1:])

    def test_tekrar_yok(self):
        self.get.return_value.json.return_value = {"data": [kayit("İlk", 95), kayit("İkinci", 90)]}
        v, kn = K.bolum(["tek-sert-sut"], ["FC 27 Plase Şut", "FC 27 İlk kartı"])
        self.assertIn("İkinci", v["baslik"])
        self.assertIn("doksan.", v["bolumler"][0]["metin"])
        self.assertNotIn(kn, ["tek-plase", "tek-sert-sut"])
        self.assertIsNone(K.bolum([d[0] for d in K._DERSLER], []))
        self.get.assert_called_once()

    def test_veri_yoksa_kart_yok(self):
        for p in [None, {}, kayit("Ad / URL"), kayit(sut=84), kayit(sut=109), kayit(sut=90.5),
                  dict(kayit(), position="GK"), dict(kayit(), faceStatsV2={"faceShooting": 90})]:
            self.get.return_value.json.return_value = {"data": [p]}
            self.assertIsNone(K.bolum([], []))
        self.get.return_value.status_code = 429
        self.assertIsNone(K.bolum([], []))
        self.get.side_effect = K.F.requests.Timeout()
        self.assertIsNone(K.bolum([], []))
        self.assertEqual([], list(self.dizin.iterdir()))
