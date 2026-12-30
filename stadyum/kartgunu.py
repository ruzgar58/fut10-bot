"""Kart günü. Yalnız puanları alır, kartı Fut10 çizer. Saha bir canlandırmadır."""
import json
import re
from itertools import combinations
from pathlib import Path

import fut10 as F

_DIZIN = Path(__file__).parent / "bolumler"
_API = "https://www.fut.gg/api/fut/players/v2/27/"
# Seçim önce maçtaki ihtiyacı, sonra o ihtiyaca uygun iki kart özelliğini belirler.
_DERSLER = [
    ("tek-plase", "Çaprazdan plase", "Uzak köşe kapalıysa yine plase dener misin?"),
    ("ic-pas-ver-kos", "Pas ver ve koş", "Duvar pasında koşuyu kim başlatacak?"),
    ("tek-sahte-sut", "Sahte şut", "Stoper önünü kapattı, şut açısını nasıl bulursun?"),
    ("tek-sert-sut", "Uzaktan sert şut", "Rakip yaklaşırken sert şuta vaktin var mı?"),
    ("tek-makas", "Makas çalımı", "Bek üstüne gelirken hangi tarafa çıkarsın?"),
    ("tek-karsi-karsiya", "Kaleciyle karşı karşıya", "Kaleci açıyı daraltırken nereye vurursun?"),
    ("tek-top-cekme", "Top çekme", "Stoper hamle yaptığında topu nasıl kaçırırsın?"),
    ("tek-yerden-sert", "Yerden sert şut", "Ceza yayı boşken alt köşeyi nasıl bulursun?"),
    ("tek-yerden-plase", "Yerden plase", "Kaleci yakın direği tuttuğunda ne yaparsın?"),
    ("tek-asirtma", "Aşırtma", "Kalecinin hangi adımında aşırtma denersin?"),
]
# Her dersin kontrolü, anlatımı ve vuruş anı aynı kaynaktan gelir.
_PLAN = {
    "tek-plase": (r"(?<!yerden )\bplase", "ŞUT", "DRİPLİNG", "Plase için güçlü ayağını ve kalecinin yerini de kontrol et."),
    "ic-pas-ver-kos": (r"duvar pas|pas ver (?:ve )?kos", "PAS", "HIZ", "Pası verdikten sonra koşu yolunu izle. Stoper araya girdiyse dönüş pasını zorlama."),
    "tek-sahte-sut": (r"sahte sut", "DRİPLİNG", "ŞUT", "Stoper hamle yapınca boş tarafa çık, sonra vur."),
    "tek-sert-sut": (r"(?<!yerden )\bsert sut", "ŞUT", "FİZİK", "Şut gücünü de incele. Rakip yakındaysa uzun hazırlık riskli."),
    "tek-makas": (r"makas", "DRİPLİNG", "HIZ", "Beceri yıldızını kontrol et. Bek dönerken boşluğa hızlan."),
    "tek-karsi-karsiya": (r"karsi karsiya", "HIZ", "ŞUT", "Savunmadan sıyrıldıktan sonra bitiriciliği ve zayıf ayağı karşılaştır."),
    "tek-top-cekme": (r"top cek", "DRİPLİNG", "FİZİK", "Temas gelmeden topu boş tarafa çek."),
    "tek-yerden-sert": (r"yerden (sert|fuze)", "ŞUT", "PAS", "Rakip yaklaşırsa şutu zorlama, boştaki arkadaşını gör."),
    "tek-yerden-plase": (r"yerden plase", "ŞUT", "DRİPLİNG", "Plase için falsoyu ve uygun oyun tarzını da kontrol et."),
    "tek-asirtma": (r"asirtma", "HIZ", "ŞUT", "Kaleci çizgide kaldıysa aşırtmayı zorlama."),
}
_AD = {"ŞUT":"şut", "HIZ":"hız", "PAS":"pas", "DRİPLİNG":"top sürme", "FİZİK":"fizik"}
_ROL = {"ŞUT":"Vuruş için", "HIZ":"Boş alana koşu için", "PAS":"Oyun kurmak için",
        "DRİPLİNG":"Dar alanda dönüş için", "FİZİK":"Omuz omuza mücadele için"}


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


def _aday(p, son, alanlar=("ŞUT","DRİPLİNG")):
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
    if "ŞUT" in alanlar and int(stat["ŞUT"]) < 85:
        return None
    # Kimlik sadece aynı oyuncunun farklı sürümlerini ayıklamak için.
    kimlik = p.get("basePlayerId") or p.get("baseId") or p.get("eaPlayerId")
    return dict(ad=ad, kart=tur, reyting=gen, mevki=d["mevki"], statlar=d["statlar"],
                yerel=_yerel(p, ad), oyuncu=str(kimlik) if kimlik else None)


def _deger(kart, alan):
    return int(dict(kart["statlar"])[alan])


def _farkli(a, b):
    if a["oyuncu"] and a["oyuncu"] == b["oyuncu"]:
        return False
    # Kaynak bir sürümü soyadı, öbürünü tam adla verebilir.
    x, y = F._sade(a["ad"]), F._sade(b["ad"])
    return x != y and not x.endswith(" "+y) and not y.endswith(" "+x)


def _sec(son, alanlar=("ŞUT","DRİPLİNG")):
    # Sadece sayısal bilgi ve isim. Harici resim URL'leri kullanılmaz.
    r = F.requests.get(_API, params={"overall__gte": 88, "page": 1},
                       headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0 (fut10 bot)"},
                       timeout=12, allow_redirects=False)
    if r.status_code != 200:
        return None
    veri = r.json()
    if not isinstance(veri, dict) or not isinstance(veri.get("data"), list):
        return None
    adaylar = [k for p in veri["data"][:100] if (k := _aday(p, son, alanlar))]
    if not adaylar:
        return None
    def farklar(a,b):
        return tuple(_deger(a,x)-_deger(b,x) for x in alanlar)

    def oncelik(c):
        x,y = farklar(*c)
        # İki oyuncunun farklı işlerde öne çıkması gerçek bir tercih sunar.
        return (x*y < 0, sum(k["yerel"] for k in c), min(abs(x),abs(y)),
                abs(x)+abs(y), sum(k["reyting"] for k in c))

    ciftler = ((a,b) for a,b in combinations(adaylar, 2) if a["mevki"] == b["mevki"]
               and any(farklar(a,b)) and _farkli(a,b))
    cift = max(ciftler, key=oncelik, default=None)
    if cift:
        return cift
    return (max(adaylar, key=lambda a: (a["yerel"], min(_deger(a,x) for x in alanlar),
                                         a["reyting"])),)


def _levha(kart, renk, yol, alanlar):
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
    for i,alan in enumerate(alanlar):
        x = 44 + 355*i
        d.text((x,325), alan, font=F.mont(40,800), anchor="lm", fill=beyaz)
        d.text((x,410), str(_deger(kart,alan)), font=F.anton(89), anchor="lm", fill=renk)
    im.save(yol)


def _sonuc(a,b,alanlar):
    x,y = alanlar
    bir,iki = sorted((a,b), key=lambda k:_deger(k,x), reverse=True)
    if _deger(bir,x) == _deger(iki,x):
        onde = max((a,b),key=lambda k:_deger(k,y))
        return f"İki kartın {_AD[x]} puanı eşit. {_ROL[y]} {onde['ad']} önde."
    if _deger(iki,y) > _deger(bir,y):
        return f"{_ROL[x]} {bir['ad']}, {_ROL[y].lower()} {iki['ad']} önde."
    if _deger(bir,y) == _deger(iki,y):
        return f"{_ROL[x]} {bir['ad']} önde. İki kartın {_AD[y]} puanı eşit."
    return f"{bir['ad']} bu iki değerde önde. Senin oyununa hangi rol uyuyor?"


def _kartli(v, secim, ders):
    kod, baslik, soru = ders
    _, x, y, ipucu = _PLAN[kod]
    alanlar = (x,y)
    cift = len(secim) == 2
    adlar = ' ve '.join(k['ad'] for k in secim)
    kimlik = ('kiyas-' if cift else 'kart-') + kod + '-' + '-'.join(
        F._sade(k['ad']).replace(' ','-') + '-' + str(k['reyting']) for k in secim)
    Path(F.CIKTI).mkdir(parents=True,exist_ok=True)
    yollar = {}
    for i,k in enumerate(secim):
        yol = Path(F.CIKTI) / f"{kimlik}-{i}.png"
        if cift:
            _levha(k, ((43,245,208),(255,174,61))[i], yol, alanlar)
        else:
            veri = {a:k[a] for a in ("ad","reyting","mevki","statlar")}
            veri["kart"] = k["kart"] if len(k["kart"]) <= 12 else "ÖZEL"
            F.kart_ciz(veri, F.kart_temasi(k["kart"])).save(yol)
        yollar[k["ad"]] = str(yol)

    ozet = " ".join(f"{k['ad']} ({k['kart']}, {k['reyting']} GEN) "
                    f"{_deger(k,x)} {_AD[x]}, {_deger(k,y)} {_AD[y]}." for k in secim)
    sonuc = _sonuc(*secim, alanlar) if cift else f"{adlar} için {_AD[x]} ve {_AD[y]} değerlerini birlikte incele."
    v.update(id=kimlik, bitiris_kamera=True, _kartlar=yollar,
             baslik=f"FC 27 | {baslik} | {adlar}",
             ust=["KART VE OYUN", F.tr_upper(baslik)], pano="KART VE OYUN", adlar={},
             aciklama=f"{ozet} {sonuc} {ipucu} Temsili pozisyon. " + v['aciklama'],
             etiketler=[f"fc 27 {k['ad']}" for k in secim]+v['etiketler'])
    v.pop("seri",None)
    ilk, son = v["bolumler"][0], v["bolumler"][-1]
    for alan in ("kombo","soru","tus","damga","cizim"):
        ilk.pop(alan,None)
    giris = f"{soru} {_AD[x].capitalize()} ve {_AD[y]} puanlarına bak."
    ilk.update(metin=giris, yazi=giris, duygu="merak",
               kart=[dict(t="%13",bit="son-0.3",ad=k["ad"],yer=yer)
                     for k,yer in zip(secim,("sol","sag"))])
    # Hareket anlatımı, zaman işaretleri ve PlayStation tuşları korunur.
    if son.get('tekrar'):
        son.pop('kombo',None)
    bitis = (sonuc+" " if cift else "") + ipucu
    son.update(metin=bitis,yazi=bitis,duygu="net")
    return v,kod


def ders_sec(kullanilan, gecmis):
    son = "\n".join(F._sade(b) for b in list(gecmis or [])[-28:] if isinstance(b,str))
    ders = next((d for d in _DERSLER if d[0] not in (kullanilan or ())
                 and not re.search(_PLAN[d[0]][0], son)),None)
    return ders, son


def bolum(kullanilan, gecmis):
    ders, son = ders_sec(kullanilan, gecmis)
    if not ders:
        return None
    try:
        secim = _sec(son, _PLAN[ders[0]][1:3])
        if not secim:
            return None
        v = json.loads((_DIZIN / (ders[0]+".json")).read_text(encoding="utf-8"))
        return _kartli(v,secim,ders)
    except (F.requests.RequestException, OSError, ValueError, TypeError, KeyError) as hata:
        print("Kart günü atlandı",type(hata).__name__)
        return None
