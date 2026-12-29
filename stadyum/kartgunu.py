"""Kart günü. Yalnız puanları alır, kartı Fut10 çizer. Saha bir canlandırmadır."""
import json
import re
from pathlib import Path

import fut10 as F

_DIZIN = Path(__file__).parent / "bolumler"
_API = "https://www.fut.gg/api/fut/players/v2/27/"
# Sahne kimliği, video başlığı, ilk pozisyonda izleyiciye sorulan soru.
_DERSLER = [
    ("tek-plase", "Çaprazdan plase", "Çaprazdan hangi köşeye vurursunuz?"),
    ("tek-sert-sut", "Uzaktan sert şut", "Uzaktan sert şutu ne zaman denersiniz?"),
    ("tek-karsi-karsiya", "Kaleciyle karşı karşıya", "Kaleciyi geçmek için sert vurmak şart mı?"),
    ("tek-yerden-sert", "Yerden sert şut", "Topu alt köşeye nasıl indirirsiniz?"),
    ("tek-yerden-plase", "Yerden plase", "Yerden plase için hangi tuşa iki kez basarsınız?"),
    ("tek-asirtma", "Aşırtma", "Kaleci çıkınca aşırtmayı nasıl yaparsınız?"),
]
_ARA = {
    "tek-plase": r"(?<!yerden )\bplase",
    "tek-sert-sut": r"(?<!yerden )\bsert sut",
    "tek-karsi-karsiya": r"\bkarsi karsiya",
    "tek-yerden-sert": r"\byerden (sert|fuze)",
    "tek-yerden-plase": r"\byerden plase",
    "tek-asirtma": r"\basirtma",
}
_BIRLER = ("", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz")


def _aday(p, son):
    if not isinstance(p, dict) or p.get("position") not in ("ST", "LW", "RW", "CAM", "LM", "RM"):
        return None
    ad = p.get("commonName") or p.get("cardName")
    tur, gen = p.get("rarityName"), p.get("overall")
    if not isinstance(ad, str) or not 2 <= len(ad) <= 18 or not re.fullmatch(r"[^\W\d_]+(?:[ ’'-][^\W\d_]+){0,2}", ad):
        return None
    if not isinstance(tur, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 '’&+-]{1,30}", tur):
        return None
    if re.search(r"\b(?:prompt|ignore|talimat|futgg|futbin|coin|http|www|secret)\b", ad+" "+tur, re.I):
        return None
    if not F._sade(ad) or re.search(r"\b" + re.escape(F._sade(ad)) + r"\b", son):
        return None
    if type(gen) is not int or not 88 <= gen <= 99 or not isinstance(p.get("faceStatsV2"), dict):
        return None
    d = F.futgg_deger(p)
    stat = dict(d["statlar"])
    if len(stat) != 6 or not all(re.fullmatch("[1-9][0-9]?", x) for x in stat.values()):
        return None
    if int(stat["ŞUT"]) < 85:
        return None
    return dict(ad=ad, kart=tur, reyting=gen, mevki=d["mevki"], statlar=d["statlar"])


def _sec(son):
    # Sadece sayısal bilgi ve isim. Harici resim URL'leri kullanılmaz.
    r = F.requests.get(_API, params={"overall__gte": 88, "page": 1},
                       headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0 (fut10 bot)"},
                       timeout=12, allow_redirects=False)
    if r.status_code != 200:
        return None
    veri = r.json()
    if not isinstance(veri, dict) or not isinstance(veri.get("data"), list):
        return None
    adaylar = [_aday(p, son) for p in veri["data"][:100]]
    return max(filter(None, adaylar), key=lambda a: (int(dict(a["statlar"])["ŞUT"]), a["reyting"]), default=None)


def bolum(kullanilan, gecmis):
    """Kullanılmamış ders ve doğrulanabilir oyuncu varsa (senaryo, ders kimliği)."""
    son = "\n".join(F._sade(b) for b in list(gecmis or [])[-28:] if isinstance(b, str))
    ders = next((d for d in _DERSLER if d[0] not in (kullanilan or ())
                 and not re.search(_ARA[d[0]], son)), None)
    if not ders:
        return None
    kn, baslik, soru = ders
    try:
        kart = _sec(son)
        if not kart:
            return None
        ad, tur, gen = kart["ad"], kart["kart"], kart["reyting"]
        sut = int(dict(kart["statlar"])["ŞUT"])
        okunus = (("seksen" if sut < 90 else "doksan") + " " + _BIRLER[sut % 10]).strip()
        v = json.loads((_DIZIN / (kn + ".json")).read_text(encoding="utf-8"))
        kod = "kart-" + kn.removeprefix("tek-") + "-" + F._sade(ad).replace(" ", "-") + "-" + str(sut)
        yol = Path(F.CIKTI) / (kod + ".png")
        yol.parent.mkdir(parents=True, exist_ok=True)
        # Kart rozetinde kesik sürüm adı göstermeyelim. Tam adı açıklamada kalır.
        resim = F.kart_ciz({**kart, "kart": tur if len(tur) <= 12 else "FC 27"}, F.kart_temasi(tur))
        resim.save(yol)
        v.update(id=kod, bitiris_kamera=True, baslik=f"FC 27 | {ad} · {sut} ŞUT | {baslik}",
                 aciklama=f"{ad} ({tur}, {gen} GEN) kartında şut puanı {sut}. "
                          "Vuruşu Fut10'un 3B canlandırmasında gösteriyoruz. "
                          + v["aciklama"],
                 ust=["KART DERSİ", f"{sut} ŞUT"], _kartlar={ad: str(yol)})
        v["etiketler"] = [f"fc 27 {ad}", *v["etiketler"]]
        v.pop("seri", None)
        giris = v["bolumler"][0]
        for alan in ("kombo", "soru", "tus", "damga", "cizim"):
            giris.pop(alan, None)
        giris.update(metin=f"{ad} kartında şut {okunus}. {soru}",
                     yazi=f"{ad} kartında şut {sut}. {soru}", duygu="merak",
                     kart=[dict(t=0, bit="son-0.3", ad=ad, yer="sol")])
        return v, kn
    except (F.requests.RequestException, OSError, ValueError, TypeError, KeyError) as hata:
        print("Kart günü atlandı:", type(hata).__name__)
        return None
