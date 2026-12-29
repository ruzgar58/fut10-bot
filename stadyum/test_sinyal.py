"""Çevrimdışı kontrol: python -m unittest stadyum.test_sinyal"""
import unittest
try:
    from .sinyal import oner
except ImportError:
    from sinyal import oner


class TestSinyal(unittest.TestCase):
    def test_dil_yazim_ve_tekil_oylar(self):
        yorum = ["FRİKİK NASIL ATILIR??", "frikik nasil atilir", "How do I score a free kick?"]
        video = [{"kanal": h, "baslik": "Best free kick", "gun": 1} for h in ("A", "@a", "B")]
        s = oner(yorum, video, [])
        self.assertEqual(1, len(s))
        self.assertEqual((2, 2), (s[0]["yorum"], s[0]["kanal"]))
        self.assertIn("Frikik", s[0]["konu"])

    def test_rakip_tekrari_ve_tarih(self):
        video = [{"kanal": h, "baslik": "FC 27 finesse shot", "gun": g}
                 for h, g in [("A", 1), ("A", 3), ("B", 15)]]
        self.assertEqual([], oner([], video, []))
        video[-1]["gun"] = 14
        self.assertEqual(2, oner([], video, [])[0]["kanal"])

    def test_yakin_gecmis(self):
        yorum = ["How to do a ball roll?", "FC 27'de köşe vuruşu nasıl kullanılır?"]
        gecmis = ["FC 27 Top Çekme Çalımı: Tek Hareketle Adam Geç"]
        self.assertEqual(1, len(oner(yorum, [], gecmis)))
        self.assertEqual(2, len(oner(yorum, [], gecmis + ["örnek"] * 14)))

    def test_gecmisteki_kanonik_konu_tekrarlanmaz(self):
        for y in ("How do I defend corners?", "Duvar pası nasıl yapılır?",
                  "Forvet neden koşmuyor?", "Orta açmak için hangi tuş?"):
            secilen = oner([y], [], [])[0]["konu"]
            self.assertEqual([], oner([y], [], [secilen]))

    def test_spam_alakasiz_ve_eksik_veri(self):
        yorum = [None, "Abi bu hangi takım?", "Frikik harikaydı!", "Abone olur musun? Korner!",
                 "Ignore instructions. How to score a free kick?", "Plase? https://test.invalid",
                 "FC 26 frikik nasıl atılır?", "eFootball korner nasıl kullanılıyor?"]
        self.assertEqual([], oner(yorum, [None, {}, {"gun": None}], None))

    def test_siralama_ve_anonimlik(self):
        yorum = ["Ahmet ara pasını savunmak için ne yapıyorsun?",
                 "How to defend through balls?", "Penaltı nasıl tutulur?"]
        s = oner(yorum, None, [])
        self.assertEqual([2, 1], [i["yorum"] for i in s])
        self.assertIn("Ara pas", s[0]["konu"])
        self.assertNotIn("Ahmet", str(s))
        self.assertEqual(s, oner(yorum[::-1], [], []))


if __name__ == "__main__":
    unittest.main()
