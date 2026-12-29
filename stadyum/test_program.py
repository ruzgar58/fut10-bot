"""Hafta, kaynak ve yedek akışları. python -m unittest stadyum.test_program"""
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parent), *sys.path]):
    import program as P

PAZARTESI = date(2026, 12, 28)


def kaynak(*kayitlar):
    return {"candidates":[{"groundingMetadata":{
        "groundingChunks":[{"web":{"uri":adres}} for adres,_ in kayitlar],
        "groundingSupports":[{"groundingChunkIndices":[n], "segment":{"text":metin}}
                             for n,(_,metin) in enumerate(kayitlar)]}}]}


class ProgramTest(unittest.TestCase):
    def setUp(self):
        def taklit(obj, ad, sonuc):
            p = patch.object(obj, ad, return_value=sonuc)
            self.addCleanup(p.stop)
            return p.start()

        self.web = taklit(P.F, "gemini_istek", kaynak())
        taklit(P.F, "model_sec", ["sahte"])
        self.izin = taklit(P.F, "yt_izin", None)
        self.token = taklit(P.F, "yt_token", "test")
        self.get = taklit(P.F.requests, "get", Mock(status_code=200))
        self.kart = taklit(P.kartgunu, "bolum", None)
        self.yaz = taklit(P.yaz, "yaz", {"id":"yeni", "baslik":"Yeni sahne"})
        self.yukselen = Mock(return_value=[])
        self.sorular = Mock(return_value=[])

    def hazirla(self, i, kodlar=(), basliklar=()):
        g = PAZARTESI + timedelta(days=i)
        return P.hazirla(g, {"konular":list(kodlar)}, list(basliklar),
                         "yazilmayacak", self.yukselen, self.sorular)

    def test_tam_hafta(self):
        self.web.side_effect = [
            kaynak(("https://forums.ea.com/topic", "ÖrnekAli sahte şut nasıl yapılır?")),
            kaynak(("https://x.com/status/123", "ÖrnekEce plase nasıl vurulur?"))]
        self.sorular.return_value = ["ÖrnekCan how to score a finesse shot?"]
        self.izin.return_value = "test"
        self.get.return_value.json.return_value = {"rows":[["ÖrnekVeli aşırtma", 96]]}
        self.kart.return_value = ({"id":"kart-sert-sut", "baslik":"Kart dersi"}, "tek-sert-sut")
        plan = ("forum","arama","kart","soru","taktik","komik","oyunici")
        kodlar, basliklar = [], []
        for i,tur in enumerate(plan):
            with self.subTest(gun=i):
                gun = PAZARTESI + timedelta(days=i)
                self.assertEqual(tur, P.seri.bugun_tur(gun))
                self.assertEqual(tur, P.seri.bugun_tur(gun + timedelta(days=7)))
                self.assertIn("19.00", P.yarin(gun))
                self.assertTrue(P.yarin(gun).endswith(P._KISA[(i+1) % 7]))
                v, gercek, kod, not_ = self.hazirla(i, kodlar, basliklar)
                self.assertEqual(gercek, tur)
                self.assertNotIn(kod, kodlar)
                self.assertNotIn("Örnek", str((v, kod, not_)))
                if i == 0:
                    self.assertIn("Forum", not_)
                    self.assertEqual("tek-sahte-sut", kod)
                elif i == 1:
                    self.assertIn("YouTube araması", not_)
                    self.assertEqual("tek-asirtma", kod)
                elif i == 3:
                    self.assertIn("X ve YouTube", not_)
                    self.assertIn("2 farklı", not_)
                kodlar.append(kod)
                basliklar.append(v["baslik"])
        self.assertEqual((6,), P.seri.REKLAM_GUN)
        self.get.assert_called_once()
        self.web.assert_called()
        self.sorular.assert_called_once()
        self.yukselen.assert_not_called()
        self.yaz.assert_not_called()

    def test_kaynak_siniri(self):
        self.web.return_value = kaynak(
            ("https://x.com.evil.invalid/topic", "Korner nasıl atılır?"),
            ("https://reddit.com@evil.invalid/", "Frikik nasıl atılır?"),
            ("http://forums.ea.com/topic", "Ara pası neden gitmiyor?"),
            ("https://www.reddit.com/r/fut", "Plase nasıl vurulur?"),
            ("https://x.com/status", "Kaleci nasıl çıkar?"))
        self.assertEqual(["Plase nasıl vurulur?"], P._web("forum", PAZARTESI))
        self.assertEqual(["Kaleci nasıl çıkar?"], P._web("soru", PAZARTESI))
        self.web.return_value = {"candidates":[{"content":{"parts":[{"text":"Korner nasıl?"}]}}]}
        self.assertEqual([], P._web("forum", PAZARTESI))

    def test_ham_yorumu_ve_sorguyu_iletmez(self):
        self.sorular.return_value = ["DenemeKisi kornerde gol yiyorum, neden?"]
        sonuc = self.hazirla(3)
        self.assertIn("YouTube yorumları", sonuc[3])
        self.assertNotIn("DenemeKisi", str((sonuc, self.yaz.call_args)))
        self.assertIn("Korner", self.yaz.call_args.args[0])
        self.izin.return_value = "test"
        self.get.return_value.json.return_value = {
            "rows":[["DenemeKisi korner", 145], ["DenemeKisi ofsayt", 19]]}
        sonuc = self.hazirla(1, basliklar=["FC 27 Korner Öğretisi"])
        self.assertIn("Ofsayt", self.yaz.call_args.args[0])
        self.assertNotIn("DenemeKisi", str((sonuc, self.yaz.call_args)))
        param = self.get.call_args.kwargs["params"]
        self.assertEqual("insightTrafficSourceType==YT_SEARCH", param["filters"])
        self.assertEqual("2026-12-27", param["endDate"])

    def test_arama_yerine_rakip_ve_arsiv(self):
        self.yukselen.return_value = [{"kanal":k, "gun":3, "baslik":"FC 27 finesse shot"} for k in ("A", "B")]
        _, _, kod, not_ = self.hazirla(1)
        self.get.assert_not_called()
        self.assertEqual("tek-plase", kod)
        self.assertIn("2 kanalda", not_)
        self.izin.return_value = "test"
        self.get.return_value.status_code = 403
        _, _, _, not_ = self.hazirla(1, basliklar=["FC 27 Plase Şut"])
        self.assertIn("arşivi", not_)
        self.assertNotIn("YouTube", not_)

    def test_kart_yoksa_uydurma(self):
        v, tur, kod, not_ = self.hazirla(2, kodlar=["tek-yerden-plase"])
        self.assertEqual(tur, "tek")
        self.assertNotEqual(kod, "tek-yerden-plase")
        self.assertNotIn("_kartlar", v)
        self.assertIn("yedek", not_)

    def test_yazim_hatasi_ve_tekrar(self):
        self.yaz.side_effect = RuntimeError("Denetim başarısız")
        v, tur, kod, not_ = self.hazirla(0, kodlar=["ic-savunma-sende"])
        self.assertEqual(tur, "soru")
        self.assertEqual(kod, "soru-iki-sifir")
        self.assertIn("yedek", not_)
        _, _, baska, _ = self.hazirla(0, kodlar=["ic-savunma-sende"], basliklar=[v["baslik"].upper()])
        self.assertNotEqual(baska, kod)
        with self.assertRaises(RuntimeError):
            self.hazirla(0, kodlar=["ic-savunma-sende", "soru-iki-sifir", "ic-pas-ver-kos"])


if __name__ == "__main__":
    unittest.main()
