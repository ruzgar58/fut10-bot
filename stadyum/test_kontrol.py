"""Çevrimdışı görünür metin, giriş düzeltme ve kalite kapısı regresyonları."""
import json
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from stadyum import kontrol, yaz


def ornek():
    yol = Path(__file__).parent / "bolumler" / "tek-sert-sut.json"
    return json.loads(yol.read_text(encoding="utf-8"))


class TestKontrol(unittest.TestCase):
    def test_kaynak_adi(self):
        for metin in ("Fut.GG", "fUt—g g", "F U T B İ N", "#FUTbın", "fut\u200b.gg", "ＦＵＴＢＩＮ"):
            for k in ("baslik", "aciklama", "etiketler", "pano", "adlar", "diller"):
                v = ornek()
                v[k] = {"en": [metin]} if k in ("adlar", "diller") else [metin] if k == "etiketler" else metin
                self.assertIn("yasak ifade", str(kontrol.metin(v)), (metin,k))
            for k in ("metin", "yazi", "damga", "soru", "secim", "tus", "tahta"):
                v = ornek()
                v["bolumler"][0][k] = metin if k in ("metin","yazi") else [{"alt":metin}]
                self.assertIn("yasak ifade", str(kontrol.metin(v)), (metin,k))
        v = ornek()
        v["etiketler"] = ["fut10", "fc 27", "futjeton.net", "futbol"]
        v["_kartlar"] = {"Örnek":"/tmp/futgg_tablo_93.png"}
        self.assertEqual([], kontrol.metin(v))

    def test_tus_ve_damga(self):
        v = ornek()
        b = v["bolumler"][1]
        b["tus"][0]["tuslar"] = ["l1", "r1", "daire"]
        b["tus"] *= 2
        b["damga"] = {"yazi": " gol ", "renk": "Yeşil", "t": "son-1.18"}
        yaz._duzenle(v)
        self.assertEqual(["L1", "R1", "DAİRE"], b["tus"][0]["tuslar"])
        self.assertEqual(1, len(b["tus"]))
        self.assertEqual([dict(yazi="GOL", renk="yesil", t="son-1.18")], b["damga"])
        self.assertEqual([], kontrol.metin(v))
        b["tus"][0]["tuslar"] = ["R1", "KARE"]
        self.assertIn("icin tuslar", str(kontrol.metin(v)))

    def test_damga_yerlesimi(self):
        for mesaj, soru in [("damga ile soru kutusu ust uste", True),
                            ("damga ile adim kutusu ust uste", False),
                            ("tus paneli ile damga ust uste", False)]:
            v = ornek()
            b = v["bolumler"][1]
            if soru:
                b["soru"] = [{"t":0,"yazi":"Hangisi?"}]
            once = deepcopy(v)
            self.assertTrue(yaz._damga_duzelt(v, [mesaj+" (3.9. sn)"]))
            once["bolumler"][1]["damga"][0]["y"] = 840 if soru else 720
            self.assertEqual(once, v)
        v = ornek()
        self.assertFalse(yaz._damga_duzelt(v, ["damga ile soru kutusu ust uste", "skor hatasi"]))
        self.assertEqual(ornek(), v)

    def test_tekrar_tam_denetim(self):
        veri = json.dumps(ornek())
        r = {"candidates":[{"content":{"parts":[{"text":veri}]}}]}
        with patch.object(yaz.F, "gemini_istek", return_value=r) as istek, \
                patch.object(yaz.F, "model_sec", return_value=["deneme"]), \
                patch.object(yaz, "denetle", side_effect=[["tus paneli ile damga ust uste"], []]) as qc:
            v = yaz.yaz("Sert şut", [], "kullanilmayan")
            self.assertEqual(720, v["bolumler"][1]["damga"][0]["y"])
            self.assertEqual(qc.call_count, 2)
            self.assertEqual(istek.call_count, 1)


if __name__ == "__main__":
    unittest.main()
