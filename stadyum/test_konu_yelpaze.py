"""Konu eşlemesi ve arşiv çeşitliliği. İnternet veya API anahtarı gerekmez."""
import json
import unittest
from pathlib import Path

try:
    from . import sinyal
except ImportError:
    import sinyal


class YelpazeTest(unittest.TestCase):
    def test_ayni_kelime_farkli_karar(self):
        # Hücum sorusu savunma dersine, savunma sorusu da hücum dersine dönüşmesin.
        for atak, savunma, kelime in [
            ("Ara pasım niye kesiliyor?", "Ara pasıyla gol yiyorum?", "koşuyu"),
            ("Why do my through balls get intercepted?", "How to defend through balls?", "koşuyu"),
            ("Çizgiden geri pası ne zaman vermeliyim?", "Çizgiden geri pas nasıl savunulur?", "erken"),
            ("How do I score a penalty?", "How to save a penalty?", "köşeyi"),
            ("How do I score from cutbacks?", "How do I defend a cutback?", "erken"),
            ("Arka direğe orta nasıl açılır?", "Arka direkte neden hep gol yiyorum?", "Ortayı"),
            ("Bek bindirince pası nereye atmalıyım?", "Bekim ileride kalınca ne yapayım?", "bindirince"),
            ("Kısa korner nasıl oynanır?", "Kornerden sonra kontra yiyorum?", "Kısa"),
        ]:
            with self.subTest(atak=atak):
                a, b = (sinyal.tema(q) for q in (atak, savunma))
                self.assertIn(kelime, a)
                self.assertIsNotNone(b)
                self.assertNotEqual(a, b)
                self.assertEqual([b], [v["konu"] for v in sinyal.oner([atak,savunma], [], [a])])

    def test_oyun_sorulari(self):
        for soru, aranan in [
            ("Seken toplarda ne yapayım?", "seken top"),
            ("2v1 shoot or pass?", "İkiye bir"),
            ("How to beat the press from a goal kick?", "Kale vuruşunda"),
            ("How to break a low block?", "Kapanan"),
            ("Ters kanada nasıl top atılır?", "Kanat değiştirirken"),
            ("Sırtı dönük forveti nasıl oynatırım?", "Sırtı dönük"),
            ("Forvetim yalnız kalıyor, ne yapmalıyım?", "destek"),
            ("How do I shield the ball?", "Topu saklarken"),
            ("Paslarım hep yanlış oyuncuya gidiyor, neden?", "Pas neden"),
            ("Why do my shots get blocked?", "blokluyorlar"),
            ("Üçgen pas nerede işe yarar?", "üçgeni"),
            ("How to use a CDM?", "Ön libero"),
            ("Zayıf ayağımla şut mu?", "Zayıf ayağıma"),
            ("Topa sahibim ama neden gol bulamıyorum?", "pozisyon"),
            ("Skoru nasıl korurum?", "Öndeyken"),
        ]:
            with self.subTest(soru=soru):
                self.assertIn(aranan, sinyal.oner([soru], [], [])[0]["konu"])

    def test_tekrar_anahtarlari(self):
        for soru, _ in sinyal._KONULAR:
            with self.subTest(soru=soru):
                self.assertEqual(sinyal.tema("FC 27 | " + soru), soru)
                self.assertEqual(sinyal.oner([soru], [], [soru]), [])
        with Path(__file__).with_name("konular.json").open(encoding="utf-8") as dosya:
            arsiv = json.load(dosya)["soru"]
        konular = [sinyal.tema(q) for q in arsiv[:12]]
        self.assertNotIn(None, konular)
        self.assertEqual(12, len(set(konular)))
        self.assertIsNone(sinyal.tema("Bunu denedin mi? || Korner veya aşırtma"))
        self.assertIsNone(sinyal.tema(None))

    def test_kaynak_kurali_ve_sinirlar(self):
        self.assertEqual([], sinyal.oner(["Hesabı nasıl korurum?", "@abc low block?",
            "2v1 coins?", "FC26 topu saklama?", "Abone olur musun, ikinci top?",
            "Kaleciden seken top https://test.invalid/"], [], []))
        v = [{"kanal":ad, "baslik":"FC 27 second balls", "gun":1} for ad in ["A","@a"]]
        self.assertEqual([], sinyal.oner([], v, []))
        v.append({"kanal":"B","baslik":"FC 27 seken toplar","gun":2})
        self.assertEqual(2,sinyal.oner([], v, [])[0]["kanal"])


if __name__ == "__main__":
    unittest.main()
