"""futjeton.net tanıtım videosu: sitenin kendi sayfaları, kendi renkleri ve logosuyla.
Fut10 şablonundan ayrı, sade ve kurumsal bir görünüm. Seslendirme ve Telegram için fut10.py kullanılır."""
import math
import os
import re
import shutil
import subprocess

import requests
from PIL import Image, ImageDraw, ImageFilter

import fut10 as F

W, H, FPS = 1080, 1920, 30
KOK = os.path.dirname(os.path.abspath(__file__))
CIKTI = F.CIKTI
SITE = "https://futjeton.net"

TEMA = {"turuncu": "#ff6b1a", "mavi": "#2f80ff", "altin": "#e8b23a", "yesil": "#22c55e", "mor": "#a855f7",
        "kirmizi": "#ef4444", "buz": "#22d3ee"}

# Bölümler: sayfa, üstteki küçük etiket, başlık, seslendirme/altyazı, kaydırma miktarı (px, kart ölçeğinde)
BOLUMLER = [
    {"tur": "giris", "metin": "FC 27 Ultimate Team için ihtiyacın olan her şey tek sitede: futjeton.net."},
    {"sayfa": "/", "etiket": "Coin", "baslik": "Coin satın al",
     "metin": "Platformunu ve miktarı seç, fiyatı anında gör.", "kay": 700},
    {"sayfa": "/coin-aktarim", "etiket": "Teslimat", "baslik": "Üç teslimat yolu",
     "metin": "Kurye kart, snipe ya da hızlı snipe. Hangisi sana uygunsa.", "kay": 1500},
    {"sayfa": "/wl-boost", "etiket": "Boost", "baslik": "WL boost",
     "metin": "WL boost'ta hedef galibiyetini seçersin, maçları biz oynarız.", "kay": 900},
    {"sayfa": "/div-kasma", "etiket": "Boost", "baslik": "Div kasma",
     "metin": "Div kasmada da hedef divini seçmen yeterli.", "kay": 900},
    {"sayfa": "/hesap-sat", "etiket": "Hesap pazarı", "baslik": "Hesabını sat",
     "metin": "Hesabını ücretsiz ilana koy, hesap pazarında güvenle sat.", "kay": 700},
    {"sayfa": "/sbc-cozumleri", "etiket": "Ücretsiz", "baslik": "KKG çözümleri",
     "metin": "KKG çözümleri her gün güncellenir, en ucuz kadro fiyatlarıyla önünde.", "kay": 1300},
    {"sayfa": "/totw", "etiket": "Ücretsiz", "baslik": "Haftanın takımı",
     "metin": "Haftanın takımı kartları ve güncel fiyatları da burada.", "kay": 1300},
    {"sayfa": "/galeri-planlayici", "etiket": "Ücretsiz", "baslik": "Galeri planlayıcı",
     "metin": "Galeri planlayıcıyla jetonlarını nereye harcayacağını hesapla.", "kay": 900},
    {"sayfa": "/cark", "etiket": "Her gün", "baslik": "Günlük çark",
     "metin": "Her gün çarkı çevir, coin ve indirim kodu kazanma şansı yakala.", "kay": 400},
    {"sayfa": "/davet", "etiket": "Kampanya", "baslik": "Arkadaşını getir",
     "metin": "Arkadaşını getir: o yüzde 5 indirim alır, sen yüzde 5 kazanırsın.", "kay": 300},
    {"sayfa": "/kayit", "etiket": "Üyelik", "baslik": "Seviye atla",
     "metin": "Üye ol, alışveriş yaptıkça Gümüş ve Altın seviyeye çık, indirimin artsın.", "kay": 500},
    {"tur": "kapanis", "metin": "Ödeme havale ya da kartla, destek WhatsApp'tan. Yedi yıllık tecrübeyle futjeton.net."},
]

BASLIK = "futjeton.net: FC 27 Coin, WL Boost, Div Kasma, Hesap Pazarı"
ACIKLAMA = ("futjeton.net ile FC 27 Ultimate Team için coin, WL boost, div kasma ve hesap pazarı. KKG çözümleri, "
            "haftanın takımı, Galeri planlayıcı ve günlük çark ücretsiz. Arkadaşını getir kampanyası ve üyelik seviyeleri. "
            "7 yıllık tecrübe. https://futjeton.net")
ETIKETLER = ["futjeton", "futjeton.net", "fc 27 coin", "fc27 coin", "wl boost", "div kasma", "fc 27 hesap",
             "kkg çözümleri", "ultimate team coin"]

CW, CH, CX, CY = 960, 1090, 60, 400  # site kartı
BAR = 70  # kartın üstündeki adres çubuğu


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def clamp(x):
    return max(0.0, min(1.0, x))


def eo(x):  # ease out
    x = clamp(x)
    return 1 - (1 - x) ** 3


def eio(x):
    x = clamp(x)
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2


def font(size, w=700):
    return F.mont(size, w)


def satirla(d, metin, f, maxw):
    out, cur = [], ""
    for k in metin.split():
        t = (cur + " " + k).strip()
        if d.textlength(t, font=f) <= maxw or not cur:
            cur = t
        else:
            out.append(cur)
            cur = k
    if cur:
        out.append(cur)
    return out


# ---------------------------------------------------------------- site görüntüleri
def tema_rengi(adres):
    try:
        r = requests.get(adres + "/", timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        m = re.search(r'<body[^>]*class="[^"]*th-(\w+)', r.text)
        return TEMA.get(m.group(1) if m else "turuncu", TEMA["turuncu"])
    except Exception:
        return TEMA["turuncu"]


def ekran_cek(chrome, profil, url, yol, sure=45):
    """Chrome ile ekran görüntüsü. Takılırsa tüm süreç grubu kapatılır (aksi halde iş saatlerce bekleyebilir)."""
    import signal
    if os.path.exists(yol):
        os.remove(yol)
    p = subprocess.Popen([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                          "--no-first-run", "--no-default-browser-check", "--disable-dev-shm-usage",
                          "--disable-background-networking", "--disable-extensions", f"--user-data-dir={profil}",
                          "--window-size=412,2600", "--force-device-scale-factor=2.33",
                          "--virtual-time-budget=6000", "--timeout=25000",
                          "--user-agent=Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/131.0.0.0 Mobile Safari/537.36", f"--screenshot={yol}", url],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        p.wait(timeout=sure)
    except subprocess.TimeoutExpired:
        print("chrome takıldı, kapatılıyor:", url, flush=True)
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except Exception:
            p.kill()
        p.wait()
    if not os.path.exists(yol):
        raise RuntimeError("görüntü yok")


def goruntu_al(adres, bolumler):
    chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    profil = os.path.join(CIKTI, "tn-profil")
    shutil.rmtree(profil, ignore_errors=True)
    # ilk ziyaret duyuru şeridini bir kez gösterir; önce boş bir ziyaretle geçelim
    sirali = [{"sayfa": "/"}] + [b for b in bolumler if b.get("sayfa")]
    for i, b in enumerate(sirali):
        yol = os.path.join(CIKTI, f"tn_{i}.png")
        try:
            ekran_cek(chrome, profil, adres + b["sayfa"], yol)
            if i == 0:
                continue
            im = Image.open(yol).convert("RGB")
            if im.width < 700:
                raise RuntimeError("küçük görüntü")
            b["_resim"] = im.resize((CW, int(im.height * CW / im.width)), Image.LANCZOS)
            print("tanıtım görüntüsü:", b["sayfa"], im.size, flush=True)
        except Exception as e:
            print("görüntü alınamadı:", b.get("sayfa"), str(e)[:120], flush=True)
    return [b for b in bolumler if b.get("_resim") or b.get("tur")]


# ---------------------------------------------------------------- çizim
class Cizer:
    def __init__(self, B, toplam, acc):
        self.B, self.toplam, self.acc = B, toplam, hex_rgb(acc)
        self.N = int(toplam * FPS)
        self.bg = self._bg()
        self.logo = Image.open(os.path.join(KOK, "varlik", "fj-logo.png")).convert("RGBA")
        self.kucuk_logo = self._wordmark(54)
        self.mask = Image.new("L", (CW, CH), 0)
        ImageDraw.Draw(self.mask).rounded_rectangle([0, 0, CW - 1, CH - 1], radius=38, fill=255)
        self.golge = self._golge()
        self.siteler = [b for b in B if b.get("_resim")]
        self.yazi = {}

    def _bg(self):
        base = Image.new("RGB", (W + 400, H + 400), (11, 13, 18))
        lay = Image.new("RGBA", base.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        a = self.acc
        d.ellipse([W - 300, -200, W + 700, 800], fill=a + (55,))
        d.ellipse([-300, H - 300, 600, H + 600], fill=a + (35,))
        lay = lay.filter(ImageFilter.GaussianBlur(220))
        base = base.convert("RGBA")
        base.alpha_composite(lay)
        izg = Image.new("RGBA", base.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(izg)
        for x in range(0, base.width, 90):  # çok silik ızgara
            d.line([(x, 0), (x, base.height)], fill=(255, 255, 255, 7))
        for y in range(0, base.height, 90):
            d.line([(0, y), (base.width, y)], fill=(255, 255, 255, 7))
        base.alpha_composite(izg)
        return base

    def _wordmark(self, h, ikon=True):
        f = font(int(h * 0.78), 900)
        ic = self.logo.resize((h, h), Image.LANCZOS)
        tmp = Image.new("RGBA", (10, 10))
        dd = ImageDraw.Draw(tmp)
        w1, w2 = dd.textlength("FUT", font=f), dd.textlength("JETON", font=f)
        tw = int(w1 + w2) + 30
        txt = Image.new("RGBA", (tw, h + 10), (0, 0, 0, 0))
        d = ImageDraw.Draw(txt)
        d.text((10, h / 2 + 5), "FUT", font=f, fill=(243, 245, 248), anchor="lm")
        d.text((10 + w1, h / 2 + 5), "JETON", font=f, fill=self.acc, anchor="lm")
        txt = txt.transform(txt.size, Image.AFFINE, (1, 0.2, -h * 0.1, 0, 1, 0), Image.BICUBIC)  # italik
        if not ikon:
            return txt
        out = Image.new("RGBA", (h + 14 + tw, h + 10), (0, 0, 0, 0))
        out.alpha_composite(ic, (0, 5))
        out.alpha_composite(txt, (h + 10, 0))
        return out

    def _isik(self, k):
        """Kartın üzerinden çapraz geçen ince ışık (maske)."""
        if "_isik" not in self.yazi:
            band = Image.new("L", (520, CH * 2), 0)
            d = ImageDraw.Draw(band)
            for i in range(260):
                v = int(46 * math.sin(math.pi * i / 260) ** 2)
                d.line([(130 + i, 0), (130 + i, CH * 2)], fill=v)
            self.yazi["_isik"] = band.rotate(-22, resample=Image.BICUBIC, expand=False)
        m = Image.new("L", (CW, CH), 0)
        x = int(-600 + (CW + 900) * eio(k))
        m.paste(self.yazi["_isik"], (x, -CH // 2))
        return m

    def _kolaj(self):
        """Giriş ve kapanışta arkada süzülen site sayfaları."""
        if "_kolaj" in self.yazi:
            return self.yazi["_kolaj"]
        out = []
        for i, b in enumerate(self.siteler[:5]):
            r = b["_resim"]
            k = r.crop((0, 0, CW, int(CW * 1.5))).resize((380, 570), Image.LANCZOS).convert("RGBA")
            m = Image.new("L", k.size, 0)
            ImageDraw.Draw(m).rounded_rectangle([0, 0, k.width - 1, k.height - 1], radius=26, fill=255)
            k.putalpha(m)
            ImageDraw.Draw(k).rounded_rectangle([0, 0, k.width - 1, k.height - 1], radius=26, outline=(60, 66, 80), width=3)
            aci = [-14, 9, -6, 13, -10][i]
            out.append(k.rotate(aci, resample=Image.BICUBIC, expand=True))
        self.yazi["_kolaj"] = out
        return out

    def _kolaj_ciz(self, lay, t, guc):
        yer = [(-60, 220), (690, 160), (-90, 1180), (700, 1200), (330, 1450)]
        for i, k in enumerate(self._kolaj()):
            x, y = yer[i]
            y += int(18 * math.sin(t * 0.7 + i * 1.3)) - int(t * 6)
            c = k.copy()
            c.putalpha(c.getchannel("A").point(lambda v: int(v * 0.38 * guc)))
            lay.alpha_composite(c, (x, y))

    def _golge(self):
        PAD = 80
        g = Image.new("RGBA", (CW + 2 * PAD, CH + 2 * PAD), (0, 0, 0, 0))
        a = Image.new("L", g.size, 0)
        ImageDraw.Draw(a).rounded_rectangle([PAD, PAD + 24, PAD + CW, PAD + CH + 24], radius=40, fill=170)
        g.putalpha(a.filter(ImageFilter.GaussianBlur(36)))
        glow = Image.new("RGBA", g.size, self.acc + (0,))
        a2 = Image.new("L", g.size, 0)
        ImageDraw.Draw(a2).rounded_rectangle([PAD, PAD, PAD + CW, PAD + CH], radius=40, fill=60)
        glow.putalpha(a2.filter(ImageFilter.GaussianBlur(50)))
        g.alpha_composite(glow)
        return g

    # -- yazı katmanları (bir kez hazırlanır)
    def _yazilar(self, si):
        if si in self.yazi:
            return self.yazi[si]
        b = self.B[si]
        tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        # etiket + başlık
        ust = Image.new("RGBA", (W, 230), (0, 0, 0, 0))
        d = ImageDraw.Draw(ust)
        if b.get("etiket"):
            fe = font(30, 800)
            et = F.tr_upper(b["etiket"])
            ew = d.textlength(et, font=fe)
            d.rounded_rectangle([60, 20, 60 + ew + 44, 72], radius=26, fill=self.acc + (255,))
            d.text((82, 46), et, font=fe, fill=(20, 10, 3), anchor="lm")
        if b.get("baslik"):
            fb = font(84, 800)
            d.text((56, 100), b["baslik"], font=fb, fill=(243, 245, 248))
        # altyazı
        alt = Image.new("RGBA", (W, 300), (0, 0, 0, 0))
        d = ImageDraw.Draw(alt)
        fm = font(46, 600)
        y = 20
        for s in satirla(tmp, b["metin"], fm, W - 150)[:3]:
            d.text((W / 2, y), s, font=fm, fill=(226, 230, 238), anchor="mt")
            y += 64
        self.yazi[si] = (ust, alt)
        return ust, alt

    def bolum(self, t):
        for i, b in enumerate(self.B):
            if t < b["end"]:
                return i
        return len(self.B) - 1

    def _kart(self, b, t):
        r = b["_resim"]
        vis = CH - BAR
        span = min(max(0, r.height - vis), b.get("kay", 800))
        dur = b["end"] - b["start"]
        x = clamp((t - b["start"] - 0.7) / max(0.8, dur - 1.0))
        # insan gibi: kaydır, kısa dur, tekrar kaydır
        p = 0.55 * eio(x / 0.45) if x < 0.45 else (0.55 if x < 0.58 else 0.55 + 0.45 * eio((x - 0.58) / 0.42))
        oy = int(span * p)
        z = 1 + 0.035 * clamp((t - b["start"]) / max(1.0, dur))  # çok yavaş yakınlaşma
        cw, ch = CW / z, vis / z
        x0 = (CW - cw) / 2
        kart = Image.new("RGB", (CW, CH), (16, 18, 24))
        kart.paste(r.crop((int(x0), oy, int(x0 + cw), int(oy + ch))).resize((CW, vis), Image.BILINEAR), (0, BAR))
        ks = (t - b["start"] - 0.35) / 0.9  # girişte ışık süzülmesi
        if 0 < ks < 1:
            kart.paste(Image.new("RGB", (CW, CH), (255, 255, 255)), (0, 0), self._isik(ks))
        d = ImageDraw.Draw(kart)
        d.rectangle([0, 0, CW, BAR], fill=(24, 27, 35))
        for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
            d.ellipse([30 + i * 30, BAR / 2 - 8, 46 + i * 30, BAR / 2 + 8], fill=c)
        adres = "futjeton.net" + ("" if b["sayfa"] == "/" else b["sayfa"])
        fa = font(28, 600)
        aw = d.textlength(adres, font=fa)
        d.rounded_rectangle([CW / 2 - aw / 2 - 50, 14, CW / 2 + aw / 2 + 30, BAR - 14], radius=21, fill=(14, 16, 22))
        # kilit
        kx, ky = CW / 2 - aw / 2 - 28, BAR / 2
        d.rounded_rectangle([kx - 8, ky - 3, kx + 8, ky + 10], radius=3, fill=(150, 160, 178))
        d.arc([kx - 6, ky - 13, kx + 6, ky + 3], 180, 360, fill=(150, 160, 178), width=3)
        d.text((CW / 2 + 10, BAR / 2), adres, font=fa, fill=(205, 212, 226), anchor="mm")
        out = kart.convert("RGBA")
        out.putalpha(self.mask)
        return out

    def _bolum_ciz(self, img, si, t, kayma=0.0, alfa=1.0):
        b = self.B[si]
        if b.get("tur") == "giris":
            return self._giris(img, t, b, alfa)
        if b.get("tur") == "kapanis":
            return self._kapanis(img, t, b, alfa)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        k = eo((t - b["start"] + 0.05) / 0.5)
        lay.alpha_composite(self.golge, (CX - 80 + int(kayma), CY - 80))
        lay.alpha_composite(self._kart(b, t), (CX + int(kayma), CY + int((1 - k) * 60)))
        ust, alt = self._yazilar(si)
        ku = eo((t - b["start"] - 0.05) / 0.45)
        ka = eo((t - b["start"] - 0.25) / 0.45)
        u = ust.copy()
        u.putalpha(u.getchannel("A").point(lambda v: int(v * ku)))
        a = alt.copy()
        a.putalpha(a.getchannel("A").point(lambda v: int(v * ka)))
        lay.alpha_composite(u, (int(kayma * 0.6) + int((1 - ku) * -40), 175))
        lay.alpha_composite(a, (int(kayma * 0.6), 1530 + int((1 - ka) * 24)))
        if alfa < 1:
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alfa)))
        img.alpha_composite(lay)

    def _giris(self, img, t, b, alfa):
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        k = eo((t - b["start"]) / 0.8)
        self._kolaj_ciz(lay, t, eo(t / 1.2))
        lay.alpha_composite(Image.new("RGBA", (W, H), (11, 13, 18, 120)))
        # logonun arkasında açılan halka
        hk = clamp((t - b["start"] - 0.15) / 1.1)
        if 0 < hk < 1:
            rr = int(170 + 420 * eo(hk))
            ImageDraw.Draw(lay, "RGBA").ellipse([W // 2 - rr, 640 - rr, W // 2 + rr, 640 + rr],
                                                outline=self.acc + (int(200 * (1 - hk)),), width=6)
        s = int(300 * (0.6 + 0.4 * k))
        ic = self.logo.resize((s, s), Image.LANCZOS)
        glow = Image.new("RGBA", (s + 300, s + 300), self.acc + (0,))
        a = Image.new("L", glow.size, 0)
        ImageDraw.Draw(a).ellipse([150, 150, 150 + s, 150 + s], fill=int(160 * k))
        glow.putalpha(a.filter(ImageFilter.GaussianBlur(70)))
        lay.alpha_composite(glow, (W // 2 - s // 2 - 150, 640 - s // 2 - 150))
        ic.putalpha(ic.getchannel("A").point(lambda v: int(v * clamp(k * 1.4))))
        lay.alpha_composite(ic, (W // 2 - s // 2, 640 - s // 2))
        wm = self.yazi.get("wm_yazi") or self._wordmark(120, ikon=False)
        self.yazi["wm_yazi"] = wm
        k2 = eo((t - b["start"] - 0.35) / 0.6)
        w2 = wm.copy()
        w2.putalpha(w2.getchannel("A").point(lambda v: int(v * k2)))
        lay.alpha_composite(w2, ((W - wm.width) // 2 + int((1 - k2) * 60), 880))
        k3 = eo((t - b["start"] - 0.8) / 0.6)
        d = ImageDraw.Draw(lay)
        f = font(50, 600)
        y = 1110
        for sat in satirla(d, "FC 27 Ultimate Team için ihtiyacın olan her şey tek sitede.", f, W - 200):
            d.text((W / 2, y + (1 - k3) * 30), sat, font=f, fill=(226, 230, 238, int(255 * k3)), anchor="mt")
            y += 70
        if alfa < 1:
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alfa)))
        img.alpha_composite(lay)

    def _kapanis(self, img, t, b, alfa):
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        k = eo((t - b["start"]) / 0.6)
        self._kolaj_ciz(lay, t, k)
        lay.alpha_composite(Image.new("RGBA", (W, H), (11, 13, 18, 150)))
        d = ImageDraw.Draw(lay)
        wm = self.yazi.get("wm110") or self._wordmark(110)
        self.yazi["wm110"] = wm
        w2 = wm.copy()
        w2.putalpha(w2.getchannel("A").point(lambda v: int(v * k)))
        lay.alpha_composite(w2, ((W - wm.width) // 2, 480 + int((1 - k) * 40)))
        fb = font(110, 900)
        d.text((W / 2, 700), "futjeton.net", font=fb, fill=(243, 245, 248, int(255 * k)), anchor="mt")
        satirlar = [("Havale / EFT ya da kart", 0.3), ("WhatsApp 0533 973 58 00", 0.55), ("7 yıllık tecrübe", 0.8)]
        f = font(48, 700)
        for i, (s, gec) in enumerate(satirlar):
            kk = eo((t - b["start"] - gec) / 0.45)
            y = 930 + i * 110
            x0 = 200 + int((1 - kk) * 40)
            d.ellipse([x0, y + 8, x0 + 30, y + 38], fill=self.acc + (int(255 * kk),))
            d.text((x0 + 56, y + 23), s, font=f, fill=(226, 230, 238, int(255 * kk)), anchor="lm")
        kb = eo((t - b["start"] - 1.1) / 0.5)
        bw, bh = 640, 120
        bx, by = (W - bw) // 2, 1320 + int((1 - kb) * 30)
        pul = 1 + 0.025 * math.sin((t - b["start"]) * 5) * kb
        ww, hh = int(bw * pul), int(bh * pul)
        d.rounded_rectangle([W / 2 - ww / 2, by + bh / 2 - hh / 2, W / 2 + ww / 2, by + bh / 2 + hh / 2], radius=60,
                            fill=self.acc + (int(255 * kb),))
        d.text((W / 2, by + bh / 2), "Siparişini ver", font=font(54, 800), fill=(20, 10, 3, int(255 * kb)), anchor="mm")
        if alfa < 1:
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alfa)))
        img.alpha_composite(lay)

    def kare(self, fi):
        t = fi / FPS
        ox = int(200 + 120 * math.sin(t * 0.25))
        oy = int(200 + 150 * math.cos(t * 0.2))
        img = self.bg.crop((ox, oy, ox + W, oy + H))
        dd = ImageDraw.Draw(img, "RGBA")
        for i in range(26):
            hz = 22 + (i * 13) % 40
            py = H + 30 - ((t * hz + i * 263) % (H + 60))
            px = (i * 211) % W + 30 * math.sin(t * 0.8 + i)
            pr = 2 + i % 3
            dd.ellipse([px - pr, py - pr, px + pr, py + pr], fill=self.acc + (int(70 + 50 * math.sin(t * 2 + i)),))
        si = self.bolum(t)
        b = self.B[si]
        gecis = 0.5
        if si > 0 and t - b["start"] < gecis:
            k = eio((t - b["start"]) / gecis)
            self._bolum_ciz(img, si - 1, t, kayma=-k * 260, alfa=1 - k)
            self._bolum_ciz(img, si, t, kayma=(1 - k) * 260, alfa=k)
        else:
            self._bolum_ciz(img, si, t)
        # üst: küçük logo + ilerleme
        if b.get("tur") not in ("giris", "kapanis"):
            img.alpha_composite(self.kucuk_logo, (60, 80))
        d = ImageDraw.Draw(img)
        siteler = [x for x in self.B if not x.get("tur")]
        n = len(siteler)
        if b.get("tur") is None:
            idx = siteler.index(b)
            d.text((W - 60, 107), f"{idx + 1:02d} / {n:02d}", font=font(30, 700), fill=(160, 168, 184), anchor="rm")
        p = clamp(t / self.toplam)
        d.rectangle([0, 0, W, 8], fill=(30, 34, 44))
        d.rectangle([0, 0, int(W * p), 8], fill=self.acc)
        d.text((W / 2, H - 70), "futjeton.net", font=font(30, 600), fill=(120, 128, 146), anchor="mm")
        return img.convert("RGB")


# ---------------------------------------------------------------- ses + video
def sesler(B, ses_adi, sahte):
    hiz = 24000
    if sahte:
        parcalar = [F.sessizlik(max(2.2, len(b["metin"].split()) * 0.4), hiz) for b in B]
    else:
        try:
            parcalar = []
            for b in B:
                pcm, hiz = F.ses_uret(b["metin"], ses_adi)
                parcalar.append(F.sessizlik_kirp(pcm))
        except RuntimeError as e:
            print("bölüm bölüm seslendirme olmadı, tek seferde:", e)
            pcm, hiz = F.ses_uret("\n\n".join(b["metin"] for b in B), ses_adi)
            parcalar = F.bolumlere_bol(F.sessizlik_kirp(pcm), len(B), hiz, [len(b["metin"]) for b in B])
    pcm_tum = F.sessizlik(0.45, hiz)
    t = 0.45
    for b, pcm in zip(B, parcalar):
        sure = len(pcm) / 2 / hiz
        ek = 0.55 if not b.get("tur") else 0.35
        if b.get("tur") == "kapanis":
            ek = 1.6
        b["start"], b["end"] = t - (0.45 if t == 0.45 else 0), t + sure + ek
        pcm_tum += pcm + F.sessizlik(ek, hiz)
        t += sure + ek
    B[0]["start"] = 0.0
    return pcm_tum, hiz, t


def video(ses_adi=None, adres=SITE, sahte=False):
    F.fontlari_hazirla()
    F.ffmpeg_hazirla()
    os.makedirs(CIKTI, exist_ok=True)
    acc = tema_rengi(adres)
    B = goruntu_al(adres, [dict(b) for b in BOLUMLER])
    pcm, hiz, toplam = sesler(B, ses_adi or F.SES_ADI, sahte)
    try:
        pcm = F.sfx_ekle(pcm, hiz, B)
    except Exception as e:
        print("efekt eklenemedi:", e)
    wav = os.path.join(CIKTI, "tn.wav")
    F.wav_yaz(wav, pcm, hiz)
    yol = os.path.join(CIKTI, "tanitim.mp4")
    c = Cizer(B, toplam, acc)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", yol],
                         stdin=subprocess.PIPE)
    for fi in range(c.N):
        p.stdin.write(c.kare(fi).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("ffmpeg tanıtım hatası")
    return yol, toplam


def taslak(d, adres=SITE):
    yol, sure = video(d.get("ses", F.SES_ADI), adres)
    fid = F.video_gonder(yol, f"TASLAK TANITIM (yuklenmedi)\n{BASLIK}\nSure: {sure:.0f} sn")
    if not fid:
        raise RuntimeError("Taslak video Telegram'a gonderilemedi.")
    d["onay"] = {"file_id": fid, "depo": F.taslak_sakla(yol),
                 "veri": {"baslik": BASLIK, "aciklama": ACIKLAMA, "etiketler": ETIKETLER}}
    F.durum_yaz(d)
    F.mesaj("futjeton.net tanitim videosu (yeni, sitenin tum bolumleri) hazir.\n"
            "Begendiysen: onayla (YouTube'a yuklenir) / Begenmediysen: reddet")
