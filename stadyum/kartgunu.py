"""Kart günü. Yalnız puanları alır, kartı Fut10 çizer. Saha bir canlandırmadır."""
import json
import re
from itertools import combinations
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
_DETAY = {
    "tek-plase": "Bak, top uzak köşeye kıvrılıyor.",
    "tek-sert-sut": "Vuruştan önceki boşluğa dikkat et.",
    "tek-karsi-karsiya": "Kaleci çıkarken alt köşeye bak.",
    "tek-yerden-sert": "Şutun yerden gidişine dikkat et.",
    "tek-yerden-plase": "Bak, top yerden kıvrılıyor.",
    "tek-asirtma": "Aşırtmadan önce kalecinin konumuna bak.",
}
_BIRLER = ("", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz")


def _yerel(p, ad):
    """Ülke bilgisi öncelikli. İsim eşleşmesi sadece seçim içindir, ekrana yansımaz."""
    for anahtar in ("nationName", "nationality", "nation", "countryName"):
        ulke = p.get(anahtar)
        if isinstance(ulke, dict):
            ulke = ulke.get("name") or ulke.get("code")
        if isinstance(ulke, str) and ulke.strip():
            return F._sade(ulke) in ("turkiye", "turkey", "tr", "tur")
    return F._sade(ad) in {
        "arda guler", "guler", "kenan yildiz", "yildiz", "hakan calhanoglu", "calhanoglu",
        "orkun kokcu", "kokcu", "tugay kerimoglu", "kerimoglu", "ferdi kadioglu", "kadioglu",
    }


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
    if re.search(r"fut(?:bin|gg)|futjeton|promosyon|promo|paket|pack|reklam", F._sade(ad+" "+tur).replace(" ", "")):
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
    # Kimlik sadece aynı oyuncunun farklı sürümlerini ayıklamak için.
    kimlik = p.get("basePlayerId") or p.get("baseId") or p.get("eaPlayerId")
    return dict(ad=ad, kart=tur, reyting=gen, mevki=d["mevki"], statlar=d["statlar"],
                yerel=_yerel(p, ad), oyuncu=str(kimlik) if kimlik else None)


def _sut(kart):
    return int(dict(kart["statlar"])["ŞUT"])


def _farkli(a, b):
    if a["oyuncu"] and a["oyuncu"] == b["oyuncu"]:
        return False
    # Kaynak bir sürümü soyadı, öbürünü tam adla verebilir.
    x, y = F._sade(a["ad"]), F._sade(b["ad"])
    return x != y and not x.endswith(" "+y) and not y.endswith(" "+x)


def _puan(n):
    # Doğrulanan şut değerleri 85–99 ve iki kart arasındaki fark 1–14.
    onlar = {0:"", 1:"on", 8:"seksen", 9:"doksan"}
    return (onlar[n//10]+" "+_BIRLER[n%10]).strip()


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
    adaylar = [k for p in veri["data"][:100] if (k := _aday(p, son))]
    if not adaylar:
        return None
    # Eşit puanlarda üstünlük iddiası yok. Eşleşme bulunamazsa tek kart anlatılır.
    ciftler = ((a,b) for a,b in combinations(adaylar, 2) if a["mevki"] == b["mevki"]
               and _sut(a) != _sut(b) and _farkli(a,b))
    cift = max(ciftler, key=lambda c: (sum(k["yerel"] for k in c),
               abs(_sut(c[0])-_sut(c[1])), sum(k["reyting"] for k in c)), default=None)
    if cift:
        return cift
    return (max(adaylar, key=lambda a: (a["yerel"], _sut(a), a["reyting"])),)


def _levha(kart, renk, yol):
    """Yalnızca karşılaştırılan değer ve kart kimliği. Harici grafik veya portre yok."""
    im = F.Image.new("RGBA", (780, 484))
    d = F.ImageDraw.Draw(im)
    koyu, beyaz = (9, 17, 28), (246, 249, 252)
    d.polygon([(0,0),(780,0),(780,442),(738,484),(0,484)], fill=koyu)
    d.rectangle((0,0,780,12), fill=renk)
    d.text((44,70), f'{kart["mevki"]}   /   {kart["reyting"]} GEN',
           font=F.mont(44,900), anchor="lm", fill=renk)
    d.text((735,68), "FUT10", font=F.anton(46), anchor="rm", fill=beyaz)
    ad = F.tr_upper(kart["ad"])
    boy = min(110, int(110*690/max(1,F.anton(110).getlength(ad))))
    d.text((44,186), ad, font=F.anton(boy), anchor="lm", fill=beyaz)
    d.line((44,278,736,278), fill=(53,69,86), width=4)
    d.text((44,369), "ŞUT", font=F.mont(69,900), anchor="lm", fill=beyaz)
    d.text((733,364), str(_sut(kart)), font=F.anton(139), anchor="rm", fill=renk)
    im.save(yol)


def _kiyas(v, cift, kn):
    a,b = cift
    fark = abs(_sut(a)-_sut(b))
    kazanan = max(cift, key=_sut)
    kod = "kiyas-" + kn.removeprefix("tek-") + "-" + "-".join(
        F._sade(k["ad"]).replace(" ", "-")+"-"+str(_sut(k)) for k in cift)
    yollar = {}
    Path(F.CIKTI).mkdir(parents=True, exist_ok=True)
    for n,(k,renk) in enumerate(zip(cift, ((43,245,208),(255,174,61)))):
        yol = Path(F.CIKTI) / f"{kod}-{n}.png"
        _levha(k, renk, yol)
        yollar[k["ad"]] = str(yol)
    ozet = " ".join(f'{k["ad"]} ({k["kart"]}, {k["reyting"]} GEN) {_sut(k)} şut.' for k in cift)
    v.update(id=kod, bitiris_kamera=True, _kartlar=yollar,
             baslik=f'FC 27 | {a["ad"]} ve {b["ad"]} | Şut puanı kimde daha yüksek?',
             ust=["KART KIYASI", "ŞUT"], pano="KART KIYASI", adlar={},
             aciklama=f'{ozet} {kazanan["ad"]} şut puanında {fark} puan önde. '
                      "Sahne temsili. Yalnız kart üzerindeki şut değerleri karşılaştırıldı.",
             etiketler=[f'fc 27 {k["ad"]}' for k in cift]+["fc 27 şut", "ultimate team", "fut10"])
    v.pop("seri", None)
    ilk,sonuc,tekrar = v["bolumler"]
    for b_ in v["bolumler"]:
        for alan in ("soru", "cizim"):
            b_.pop(alan, None)
    # Asıl vuruşta dersin PlayStation tuşları ve zamanlaması korunur.
    for b_ in (ilk, tekrar):
        b_.pop("kombo", None)
        b_.pop("tus", None)
    soru = f'{a["ad"]} ve {b["ad"]}. Şut puanı kimde daha yüksek?'
    ilk.update(metin=soru, yazi=soru, duygu="merak",
               kart=[dict(t="%30", bit="son-0.3", ad=k["ad"], yer=yer)
                     for k,yer in zip(cift, ("sol","sag"))])
    def cevap(oku):
        return f'{a["ad"]} {oku(_sut(a))}, {b["ad"]} {oku(_sut(b))}.'
    sonuc.update(metin=cevap(_puan), yazi=cevap(str), duygu="net")
    tekrar.update(metin=f'{kazanan["ad"]} {_puan(fark)} puan önde. {_DETAY[kn]}',
                  yazi=f'{kazanan["ad"]} {fark} puan önde. {_DETAY[kn]}', duygu="net")
    return v, kn


def bolum(kullanilan, gecmis):
    """Kullanılmamış ders ve doğrulanabilir oyuncu varsa (senaryo, ders kimliği)."""
    son = "\n".join(F._sade(b) for b in list(gecmis or [])[-28:] if isinstance(b, str))
    ders = next((d for d in _DERSLER if d[0] not in (kullanilan or ())
                 and not re.search(_ARA[d[0]], son)), None)
    if not ders:
        return None
    kn, baslik, soru = ders
    try:
        secim = _sec(son)
        if not secim:
            return None
        v = json.loads((_DIZIN / (kn + ".json")).read_text(encoding="utf-8"))
        if len(secim) == 2:
            return _kiyas(v, secim, kn)
        kart = secim[0]
        ad, tur, gen = kart["ad"], kart["kart"], kart["reyting"]
        sut = _sut(kart)
        okunus = _puan(sut)
        kod = "kart-" + kn.removeprefix("tek-") + "-" + F._sade(ad).replace(" ", "-") + "-" + str(sut)
        yol = Path(F.CIKTI) / (kod + ".png")
        yol.parent.mkdir(parents=True, exist_ok=True)
        # Kart rozetinde kesik sürüm adı göstermeyelim. Tam adı açıklamada kalır.
        veri = {k:kart[k] for k in ("ad","reyting","mevki","statlar")}
        veri["kart"] = tur if len(tur) <= 12 else "FC 27"
        resim = F.kart_ciz(veri, F.kart_temasi(tur))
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
