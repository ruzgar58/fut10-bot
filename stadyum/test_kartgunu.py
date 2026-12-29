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

    def test_ayni_mevki_iki_kart_tek_soru(self):
        # En yüksek şutlu iki kart yerine, yerel ad içeren doğrulanmış bir eşleşme.
        adaylar = [kayit("Örnek", 99), kayit("İlk", 85),
                   dict(kayit("Deneme", 89), nation={"name": "Türkiye"}),
                   dict(kayit("Başka", 85), position="LW", nationName="Türkiye")]
        self.get.return_value.json.return_value = {"data": adaylar}
        v, kn = K.bolum([], [])
        self.get.assert_called_once()
        self.assertTrue(v["id"].startswith("kiyas-"))
        self.assertEqual({"Örnek", "Deneme"}, set(v["_kartlar"]))
        self.assertFalse(v["adlar"])
        self.assertEqual([], kontrol.metin(v))
        giris, cevap, tekrar = v["bolumler"]
        self.assertEqual(["sol", "sag"], [k["yer"] for k in giris["kart"]])
        self.assertEqual(1, sum(b["metin"].count("?") for b in v["bolumler"]))
        self.assertEqual("Örnek 99, Deneme 89.", cevap["yazi"])
        self.assertIn("doksan dokuz", cevap["metin"])
        self.assertIn("Örnek on puan önde", tekrar["metin"])
        self.assertIn("10 puan", v["aciklama"])
        for yol in v["_kartlar"].values():
            with K.F.Image.open(yol) as im:
                self.assertEqual(im.size, (780,484))
                im.verify()
        for ibare in ("paket", "promo", "coin", "fut.gg", "futbin", "fiyat", "cardimageurl", "https"):
            self.assertNotIn(ibare, str(v).lower())
        kaynak = json.loads((K._DIZIN / (kn + ".json")).read_text(encoding="utf-8"))
        for eski,yeni in zip(kaynak["bolumler"], v["bolumler"]):
            for k in ("oyuncular","top","poz"):
                self.assertEqual(eski.get(k), yeni.get(k))

    def test_kiyas_tuslari_yalniz_asil_vurusta_ayni_zamanlamayla_gorunur(self):
        self.get.return_value.json.return_value = {"data": [kayit("İlk", 85), kayit("Yeni", 99)]}
        kullanilan = []
        for ders, _, _ in K._DERSLER:
            with self.subTest(ders=ders):
                v, kn = K.bolum(kullanilan, [])
                self.assertEqual(ders, kn)
                kaynak = json.loads((K._DIZIN / (kn + ".json")).read_text(encoding="utf-8"))
                giris, vurus, tekrar = v["bolumler"]
                for alan in ("kombo", "tus"):
                    self.assertNotIn(alan, giris)
                    self.assertNotIn(alan, tekrar)
                    self.assertTrue(vurus[alan])
                    self.assertEqual(kaynak["bolumler"][1][alan], vurus[alan])
                self.assertEqual([], kontrol.metin(v))
            kullanilan.append(ders)

    def test_kiyas_tekrari_ve_senaryonun_donusumu(self):
        self.get.return_value.json.return_value = {"data": [kayit("İlk", 85), kayit("Yeni", 99)]}
        bir,kn = K.bolum([], [])
        self.assertIn("Yeni on dört puan", bir["bolumler"][2]["metin"])
        self.assertIsNone(K.bolum([kn], [bir["baslik"]]))
        self.get.return_value.json.return_value["data"] += [kayit("Diğer",87), kayit("Son",96)]
        iki,kn2 = K.bolum([kn], [bir["baslik"]])
        self.assertEqual({"Diğer","Son"}, set(iki["_kartlar"]))
        self.assertNotEqual(kn, kn2)

    def test_ayni_kisi_beraberlik_uyumsuz_mevki_ve_gecersiz_ikinci(self):
        a = dict(kayit("İlk",92), basePlayerId=17)
        for b in [kayit("İlk",98), kayit("Deneme İlk",89), kayit("Başka",92),
                  dict(kayit("Diğer",88), basePlayerId="17"), dict(kayit("Başka",88), position="RW"),
                  dict(kayit("Yeni",95), faceStatsV2={"faceShooting":95}), kayit("Son",100)]:
            with self.subTest(b=b):
                self.get.return_value.json.return_value = {"data":[a,b]}
                self.assertEqual(1, len(K._sec("")))

    def test_paket_reklam_ve_kaynak_adi_yok(self):
        for ad in ["Fut GG", "Fut Bin", "Reklam", "Promo", "PakET", "Pack"]:
            with self.subTest(ad=ad):
                self.assertIsNone(K._aday(kayit(ad), ""))
                self.assertIsNone(K._aday(dict(kayit(), rarityName=ad), ""))

    def test_ulke_ve_ad_onceligi(self):
        self.assertTrue(K._yerel({"nationality":"Turkey"}, "Deneme"))
        self.assertTrue(K._yerel({}, "Güler"))
        self.assertFalse(K._yerel({"nationName":"Germany"}, "Güler"))
