"""FUT10 - otomatik YouTube Shorts botu.

Calisma sekli (GitHub Actions ile):
  python fut10.py tick      -> Telegram komutlarini okur, saati gelince gunluk videoyu yukler
  python fut10.py deneme    -> deneme videosu uretip Telegram'a gonderir (yuklemez)
  python fut10.py yayinla   -> hemen video uretip YouTube'a yukler
  python fut10.py test      -> internetsiz yerel test (sahte metin + sessiz ses)

Gerekli ortam degiskenleri (GitHub Secrets):
  TELEGRAM_TOKEN, TELEGRAM_CHAT_ID, GEMINI_API_KEY,
  YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
"""
import base64, datetime, io, json, math, os, random, re, shutil, struct, subprocess, sys, time, wave

import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

KOK = os.path.dirname(os.path.abspath(__file__))
DURUM_DOSYA = os.path.join(KOK, "durum.json")
KONU_DOSYA = os.path.join(KOK, "konular.txt")
FONT_DIR = os.path.join(KOK, "fonts")
CIKTI = os.path.join(KOK, "cikti")

TG_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
TG_CHAT = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
YT_ID = os.environ.get("YT_CLIENT_ID", "").strip()
YT_SECRET = os.environ.get("YT_CLIENT_SECRET", "").strip()
YT_REFRESH = os.environ.get("YT_REFRESH_TOKEN", "").strip()

SES_ADI = os.environ.get("FUT10_SES", "Puck")  # Gemini ses adi
TR_SAAT_FARKI = 3  # Istanbul UTC+3

VARSAYILAN_DURUM = {
    "offset": 0, "saat": 19, "aktif": True, "son_yayin": "", "kullanilan": [],
    "kuyruk": [], "gecmis": [], "gizlilik": "public", "ses": SES_ADI,
    "onay": None, "arastirma_kuyruk": [], "son_totw": "",
}


# =====================================================================
# Durum
# =====================================================================
def durum_oku():
    d = dict(VARSAYILAN_DURUM)
    if os.path.exists(DURUM_DOSYA):
        try:
            with open(DURUM_DOSYA, encoding="utf-8") as f:
                d.update(json.load(f))
        except Exception:
            pass
    return d


def durum_yaz(d):
    with open(DURUM_DOSYA, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)


def tr_simdi():
    return datetime.datetime.utcnow() + datetime.timedelta(hours=TR_SAAT_FARKI)


def konular():
    if not os.path.exists(KONU_DOSYA):
        return []
    with open(KONU_DOSYA, encoding="utf-8") as f:
        return [s.strip() for s in f if s.strip() and not s.startswith("#")]


# =====================================================================
# Telegram
# =====================================================================
def tg(metod, **kw):
    if not TG_TOKEN:
        return None
    try:
        r = requests.post(f"https://api.telegram.org/bot{TG_TOKEN}/{metod}", timeout=60, **kw)
        return r.json()
    except Exception as e:
        print("telegram hatasi:", e)
        return None


def mesaj(metin, chat=None):
    chat = chat or TG_CHAT
    if chat:
        tg("sendMessage", data={"chat_id": chat, "text": metin[:4000], "disable_web_page_preview": True})
    print("[TG]", metin)


def video_gonder(yol, aciklama):
    """Videoyu Telegram'a gonderir, Telegram dosya kimligini dondurur."""
    if not TG_CHAT:
        return None
    with open(yol, "rb") as f:
        r = tg("sendVideo", data={"chat_id": TG_CHAT, "caption": aciklama[:1000], "supports_streaming": True},
               files={"video": ("fut10.mp4", f, "video/mp4")})
    try:
        return r["result"]["video"]["file_id"]
    except Exception:
        return None


def tg_indir(file_id, yol):
    r = tg("getFile", data={"file_id": file_id})
    if not r or not r.get("ok"):
        raise RuntimeError("Onay bekleyen video Telegram'dan alinamadi.")
    url = f"https://api.telegram.org/file/bot{TG_TOKEN}/{r['result']['file_path']}"
    veri = requests.get(url, timeout=300)
    veri.raise_for_status()
    with open(yol, "wb") as f:
        f.write(veri.content)


YARDIM = """FUT10 bot komutlari:

deneme  -> deneme videosu yapar, sadece buraya gonderir
yayinla -> hemen video yapip YouTube'a yukler
arastir <konu> -> bot internette arastirir, video taslagi gonderir (ornek: arastir 100 bin alti en iyi sag bekler)
onayla / reddet -> arastirma taslagini YouTube'a yukle / sil
haber <not> -> haber videosu icin not (ornek: haber TOTW'da Mbappe ve Rodri var)
tahmin <not> -> gelecek hafta tahmini icin not
konu <konu> -> siradaki videonun konusunu belirler
saat <0-23> -> gunluk yayin saati (ornek: saat 19)
durdur / baslat -> gunluk yayini durdur / baslat
gizli / acik -> videolar gizli mi herkese acik mi yuklensin
durum -> ayarlari gosterir
sil -> bekleyen notlari siler

Not: Komutlar en gec 1 saat icinde islenir. Hemen islemek icin GitHub > Actions > fut10 > Run workflow."""


def komutlari_isle(d):
    """Telegram'daki yeni mesajlari okur. Uretilecek isleri liste olarak dondurur."""
    isler = []
    r = tg("getUpdates", data={"offset": d["offset"], "timeout": 0})
    if not r or not r.get("ok"):
        print("Telegram okunamadi:", (r or {}).get("description", "baglanti yok / token bos"))
        return isler
    print("Telegram yeni mesaj sayisi:", len(r["result"]))
    for u in r["result"]:
        d["offset"] = u["update_id"] + 1
        m = u.get("message") or u.get("edited_message")
        if not m or "text" not in m:
            continue
        chat = str(m["chat"]["id"])
        metin = m["text"].strip()
        if not TG_CHAT:
            mesaj(f"Merhaba! Senin sohbet numaran: {chat}\n\nBu numarayi GitHub'a TELEGRAM_CHAT_ID adiyla gizli anahtar olarak ekle.", chat)
            continue
        if chat != TG_CHAT:
            continue  # yabancilara cevap verme
        alt = metin.lower().replace("/", "").replace("ı", "i").replace("ş", "s").replace("ç", "c")
        kelime = alt.split()[0] if alt.split() else ""
        geri = metin.split(None, 1)[1].strip() if len(metin.split(None, 1)) > 1 else ""
        if kelime in ("start", "yardim", "help", "komutlar"):
            mesaj(YARDIM)
        elif kelime == "deneme":
            isler.append("deneme")
        elif kelime in ("yayinla", "yukle"):
            isler.append("yayinla")
        elif kelime in ("haber", "tahmin", "konu"):
            if not geri:
                mesaj(f"Ornek: {kelime} TOTW'da Mbappe 97 ve Rodri 95 var")
            else:
                d["kuyruk"].append({"tur": kelime, "not": geri})
                mesaj(f"Not alindi ({kelime}). Siradaki video bununla yapilacak. Bekleyen not: {len(d['kuyruk'])}")
        elif kelime == "saat":
            try:
                s = int(re.findall(r"\d+", alt)[0])
                assert 0 <= s <= 23
                d["saat"] = s
                mesaj(f"Gunluk yayin saati {s}:00 olarak ayarlandi.")
            except Exception:
                mesaj("Ornek: saat 19")
        elif kelime == "durdur":
            d["aktif"] = False
            mesaj("Gunluk yayin durduruldu. Tekrar baslatmak icin: baslat")
        elif kelime == "baslat":
            d["aktif"] = True
            mesaj(f"Gunluk yayin acik. Her gun {d['saat']}:00 civari video yuklenecek.")
        elif kelime == "gizli":
            d["gizlilik"] = "private"
            mesaj("Videolar GIZLI olarak yuklenecek. YouTube Studio'dan kontrol edip yayinlayabilirsin.")
        elif kelime == "acik":
            d["gizlilik"] = "public"
            mesaj("Videolar HERKESE ACIK yuklenecek.")
        elif kelime in ("arastir", "arastirma", "arat"):
            if not geri:
                mesaj("Ornek: arastir 100 bin alti en iyi sag bekler")
            else:
                d["arastirma_kuyruk"].append(geri)
                mesaj(f"Arastirma siraya alindi: {geri}\nBitince taslak videoyu kaynaklariyla buraya gonderecegim.")
        elif kelime in ("onayla", "onay", "evet"):
            if not d.get("onay"):
                mesaj("Onay bekleyen video yok.")
            else:
                isler.append("onayla")
        elif kelime in ("reddet", "iptal", "hayir"):
            d["onay"] = None
            mesaj("Taslak silindi, YouTube'a yuklenmeyecek.")
        elif kelime == "sil":
            d["kuyruk"] = []
            mesaj("Bekleyen notlar silindi.")
        elif kelime == "durum":
            kalan = len([k for k in konular() if k not in d["kullanilan"]])
            mesaj(f"Durum: {'ACIK' if d['aktif'] else 'DURDURULDU'}\nYayin saati: {d['saat']}:00\n"
                  f"Yukleme: {'herkese acik' if d['gizlilik'] == 'public' else 'gizli'}\n"
                  f"Bekleyen not: {len(d['kuyruk'])}\nKalan hazir konu: {kalan}\nSon yayin: {d['son_yayin'] or '-'}")
        else:
            mesaj("Anlamadim. Komutlar icin: yardim")
    return isler


# =====================================================================
# Gemini
# =====================================================================
GAPI = "https://generativelanguage.googleapis.com/v1beta"
_modeller = None


def gemini_modeller():
    global _modeller
    if _modeller is None:
        r = requests.get(f"{GAPI}/models", params={"pageSize": 1000}, headers={"x-goog-api-key": GEMINI_KEY}, timeout=60)
        r.raise_for_status()
        _modeller = [m["name"].split("/")[-1] for m in r.json().get("models", [])
                     if "generateContent" in m.get("supportedGenerationMethods", [])]
    return _modeller


def _surum(ad):
    n = re.findall(r"gemini-(\d+(?:\.\d+)?)", ad)
    return float(n[0]) if n else 0


def model_sec(tur):
    zorla = os.environ.get("GEMINI_TTS_MODEL" if tur == "tts" else "GEMINI_TEXT_MODEL")
    if zorla:
        return zorla
    ms = gemini_modeller()
    if tur == "tts":
        aday = [m for m in ms if "tts" in m]
        aday.sort(key=lambda m: ("flash" in m, "preview" not in m, _surum(m)), reverse=True)
    else:
        aday = [m for m in ms if m.startswith("gemini-") and "flash" in m and not any(
            x in m for x in ("tts", "image", "live", "audio", "lite", "thinking", "exp", "embedding"))]
        aday.sort(key=lambda m: ("preview" not in m, _surum(m)), reverse=True)
    if not aday:
        raise RuntimeError(f"Uygun Gemini modeli bulunamadi ({tur}).")
    return aday[0]


def gemini_istek(model, govde):
    for deneme in range(5):
        try:
            r = requests.post(f"{GAPI}/models/{model}:generateContent", json=govde,
                              headers={"x-goog-api-key": GEMINI_KEY}, timeout=240)
        except requests.exceptions.RequestException as e:
            print(f"Gemini baglanti sorunu ({e.__class__.__name__}), tekrar deneniyor...")
            time.sleep(20 * (deneme + 1))
            continue
        if r.status_code == 200:
            return r.json()
        if r.status_code in (429, 500, 503):
            bekle = 25 * (deneme + 1)
            print(f"Gemini {r.status_code}, {bekle} sn bekleniyor...")
            time.sleep(bekle)
            continue
        raise RuntimeError(f"Gemini hatasi {r.status_code}: {r.text[:300]}")
    raise RuntimeError("Gemini su an cok yogun ya da ucretsiz kota doldu. Biraz sonra tekrar denenecek.")


METIN_TALIMAT = """Sen "FUT10" adlı Türkçe YouTube Shorts kanalının metin yazarısın. Kanal EA SPORTS FC 27 ve
Ultimate Team hakkında: oyun teknikleri, taktikler, dizilişler, Ultimate modu ipuçları, güncel haberler.

DİL KURALLARI (çok önemli):
- Kusursuz, doğal ve akıcı Türkçe yaz. Türkçe yazım kurallarına (TDK) uy.
- Türkçe karakterleri MUTLAKA doğru kullan: ç, ğ, ı, İ, ö, ş, ü. Asla "yapiyorsun", "hatayi" gibi karaktersiz yazma.
- Devrik, çeviri kokan cümle kurma. Bir Türk oyuncunun gerçekten konuştuğu gibi yaz.
- Oyun terimlerini Türk oyuncuların kullandığı şekilde yaz: "jockey", "SBC", "TOTW", "Ultimate Team", "kimya", "diziliş", "pres".
- Kısaltmaları ve İngilizce kelimeleri seslendirme doğru okusun diye gerektiğinde Türkçe okunuşa yakın yaz.
- Sayıları rakamla değil yazıyla yaz (örnek: "üç hata", "doksan bir reyting").

İÇERİK KURALLARI:
- Enerjik, samimi, genç bir sunucu gibi konuş. Kısa cümleler.
- Toplam konuşma metni 95-135 kelime (yaklaşık 40-55 saniye).
- 4 ya da 5 bölüm: ilk bölüm güçlü bir kanca (ilk 2 saniyede merak uyandır), ortadakiler içerik, son bölüm kısa kapanış + yorum/takip çağrısı.
- Her videoda açılış ve kapanış cümleleri FARKLI olsun. Aşağıdaki son başlıklara benzeme.
- Uydurma bilgi verme. Emin olmadığın oyun içi rakamı (reyting, istatistik, tarih, fiyat) YAZMA.
  Reyting/istatistik sadece kullanıcının notunda varsa kullanılır.
- "haber" ve "arastirma" türlerinde sadece notta yazanlara dayan, üstüne bilgi ekleme.
- "arastirma" türünde notta verilen her oyuncu için ayrı bir bölüm yap ve görseli "oyuncu" olsun
  (ad, reyting, mevki ve varsa fiyat notta yazdığı gibi; fiyatı "fiyat" alanına koy, örnek "85K").
  Notta "Gelismeler" varsa bunları haber bülteni gibi anlat; görsel olarak "liste" ya da "buyuk" kullan.
  Toplam bölüm sayısı en fazla 6 olsun.
- "tahmin" türünde bunun bir TAHMİN olduğunu açıkça söyle, sızıntı/kesin bilgi gibi sunma.

GÖRSELLER: Her bölüm için bir görsel seç:
  {"tur":"buyuk","ust":"kısa üst yazı","metin":"1-3 kelimelik büyük yazı"}
  {"tur":"liste","maddeler":["en fazla 3 madde, her biri en fazla 5 kelime"]}
  {"tur":"taktik","dizilis":"4-2-3-1 gibi","vurgu":"defans|orta|hucum"}
  {"tur":"oyuncu","ad":"OYUNCU ADI","reyting":"91","mevki":"STP","statlar":[["HIZ","88"],["DEF","90"]]}  (SADECE notta veri varsa)
  {"tur":"kapanis","ozet":["en fazla 3 kısa kelime"]}
  İlk bölüm genelde "buyuk", son bölüm "kapanis" olsun. Görsellerdeki yazılar da doğru Türkçe karakterli olsun.
- Bölüm etiketi (etiket) kısa olsun: örnek "İPUCU 1/3", "HABER", "TAHMİN", "SIRA SENDE".
- Bölüm başlığı (baslik) en fazla 18 karakter.

Sadece şu JSON'u döndür:
{"baslik":"YouTube başlığı, en fazla 70 karakter, merak uyandıran",
 "aciklama":"2-3 cümlelik video açıklaması",
 "etiketler":["fc27","ultimate team", "..."],
 "bolumler":[{"etiket":"...","baslik":"...","metin":"bu bölümde söylenecek konuşma","gorsel":{...}}]}"""

TR_HARF = set("çğıöşüÇĞİÖŞÜ")


def turkce_mi(veri):
    metin = " ".join(b.get("metin", "") for b in veri.get("bolumler", []))
    return sum(ch in TR_HARF for ch in metin) >= max(3, len(metin) // 120)


ARASTIRMA_TALIMAT = """Bugunun tarihi: {tarih}. Sen EA SPORTS FC 27 Ultimate Team icin arastirma yapan bir asistansin.
Google aramasini kullanarak su konuyu GUNCEL kaynaklardan arastir: "{konu}"

Kurallar:
- Sadece arama sonuclarinda gercekten gecen bilgileri kullan. Emin olmadigin reyting, fiyat veya oyuncu YAZMA.
- Oyuncu kartlari icin: oyuncu adi, kart turu (ornek: TOTW, Gold, Hero), genel reyting, mevki, varsa yaklasik fiyat (PS/Xbox).
- En fazla 5 oyuncu.
- Konu oyuncu listesi degil de gelisme/haber ise (ornek: "bu hafta UT'de neler oldu", yeni promo, SBC, etkinlik),
  "haberler" listesine en fazla 4 kisa madde yaz; her madde tarihli ve kaynakta gecen bir gelisme olsun.
  O gelismelerde one cikan kartlar varsa "oyuncular" listesine de ekle.
- Bilgi bulamazsan "bulunamadi": true dondur.

Sadece su JSON'u yaz, baska hicbir sey yazma:
{{"ozet":"bulduklarinin 2-3 cumlelik Turkce ozeti","bulunamadi":false,
 "haberler":["kisa Turkce madde", "..."],
 "oyuncular":[{{"ad":"...","kart":"...","reyting":"...","mevki":"...","fiyat":"...","not":"kisa aciklama"}}]}}"""


def arastir(konu):
    tarih = tr_simdi().strftime("%d.%m.%Y")
    govde = {
        "contents": [{"role": "user", "parts": [{"text": ARASTIRMA_TALIMAT.format(tarih=tarih, konu=konu)}]}],
        "tools": [{"google_search": {}}],
        "generationConfig": {"temperature": 0.2},
    }
    model = model_sec("text")
    r = gemini_istek(model, govde)
    aday = r["candidates"][0]
    yazi = "".join(p.get("text", "") for p in aday["content"]["parts"])
    m = re.search(r"\{.*\}", yazi, re.S)
    if not m:
        raise RuntimeError("Arastirma sonucu okunamadi.")
    sonuc = json.loads(m.group(0))
    kaynaklar = []
    for ch in (aday.get("groundingMetadata", {}) or {}).get("groundingChunks", []) or []:
        w = ch.get("web") or {}
        if w.get("uri"):
            kaynaklar.append(f"{w.get('title', '')} - {w['uri']}")
    sonuc["kaynaklar"] = kaynaklar[:6]
    return sonuc


def metin_uret(is_):
    d_gecmis = is_.get("gecmis", [])[-8:]
    istek = f"Video türü: {is_['tur']}\nKonu / not: {is_['not']}\n\nSon videoların başlıkları (bunlara benzeme): {d_gecmis}\n\nMetni doğru Türkçe karakterlerle yaz."
    govde = {
        "systemInstruction": {"parts": [{"text": METIN_TALIMAT}]},
        "contents": [{"role": "user", "parts": [{"text": istek}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.95},
    }
    model = model_sec("text")
    print("Metin modeli:", model)
    veri = None
    for deneme in range(3):
        r = gemini_istek(model, govde)
        yazi = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
        yazi = yazi.strip().strip("`")
        if yazi.startswith("json"):
            yazi = yazi[4:]
        try:
            veri = json.loads(yazi)
        except Exception:
            continue
        if veri.get("bolumler") and turkce_mi(veri):
            return veri
        print("Metin Türkçe karakter kontrolünden geçmedi, yeniden yazdırılıyor...")
    assert veri and veri.get("bolumler"), "Metin üretilemedi"
    return veri


def ses_uret(metin, ses_adi):
    model = model_sec("tts")
    govde = {
        "contents": [{"parts": [{"text": metin}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": ses_adi}}},
        },
    }
    r = gemini_istek(model, govde)
    parca = r["candidates"][0]["content"]["parts"][0]["inlineData"]
    hiz = int((re.findall(r"rate=(\d+)", parca.get("mimeType", "")) or [24000])[0])
    return base64.b64decode(parca["data"]), hiz


# =====================================================================
# Ses dosyasi
# =====================================================================
def sessizlik(sn, hiz):
    return b"\x00\x00" * int(sn * hiz)


def wav_yaz(yol, pcm, hiz):
    with wave.open(yol, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(hiz)
        w.writeframes(pcm)


def sesleri_hazirla(veri, ses_adi, sahte=False):
    """Her bolum icin ayri ses uretir, bolum zamanlarini hesaplar."""
    hiz = 24000
    pcm_tum = sessizlik(0.3, hiz)
    t = 0.3
    for i, b in enumerate(veri["bolumler"]):
        if sahte:
            sure = max(1.6, len(b["metin"].split()) * 0.36)
            pcm = sessizlik(sure, hiz)
        else:
            if i:
                time.sleep(4)
            pcm, hiz2 = ses_uret(b["metin"], ses_adi)
            if i == 0 and hiz2 != hiz:
                hiz = hiz2
                pcm_tum = sessizlik(0.3, hiz)
            # bas/son sessizligi kirp
            pcm = sessizlik_kirp(pcm)
        sure = len(pcm) / 2 / hiz
        b["start"], b["end"] = t, t + sure
        pcm_tum += pcm + sessizlik(0.28, hiz)
        t += sure + 0.28
    pcm_tum += sessizlik(0.6, hiz)
    return pcm_tum, hiz, t + 0.6


def sessizlik_kirp(pcm, esik=300):
    n = len(pcm) // 2
    ornek = struct.unpack(f"<{n}h", pcm[: n * 2])
    bas, son = 0, n
    while bas < n and abs(ornek[bas]) < esik:
        bas += 1
    while son > bas and abs(ornek[son - 1]) < esik:
        son -= 1
    pay = 2400
    bas, son = max(0, bas - pay), min(n, son + pay)
    return pcm[bas * 2: son * 2]


# =====================================================================
# Cizim
# =====================================================================
W, H, FPS = 1080, 1920, 30
GREEN = (57, 255, 136)
NAVY = (5, 10, 26)
WHITE = (245, 248, 255)
DIM = (140, 156, 190)
RED = (255, 77, 94)
BX, BY, BW, BH = 60, 640, 960, 640


def fontlari_hazirla():
    os.makedirs(FONT_DIR, exist_ok=True)
    kaynak = {
        "Anton-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf",
        "Montserrat.ttf": "https://github.com/google/fonts/raw/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf",
    }
    for ad, url in kaynak.items():
        yol = os.path.join(FONT_DIR, ad)
        if not os.path.exists(yol):
            r = requests.get(url, timeout=60)
            r.raise_for_status()
            with open(yol, "wb") as f:
                f.write(r.content)


_fc = {}


def mont(size, wght=800):
    k = ("m", size, wght)
    if k not in _fc:
        f = ImageFont.truetype(os.path.join(FONT_DIR, "Montserrat.ttf"), size)
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
        _fc[k] = f
    return _fc[k]


def anton(size):
    k = ("a", size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(os.path.join(FONT_DIR, "Anton-Regular.ttf"), size)
    return _fc[k]


def tr_upper(s):
    return s.replace("i", "İ").replace("ı", "I").upper()


def clamp(x):
    return max(0.0, min(1.0, x))


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_io(x):
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def back_out(x):
    x = clamp(x)
    c1 = 1.9
    return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2


def sigdir(d, metin, font_fn, max_w, bas, min_s=30):
    s = bas
    while s > min_s and d.textlength(metin, font=font_fn(s)) > max_w:
        s -= 4
    return font_fn(s)


def satir_bol(d, metin, font, max_w):
    satirlar, cur = [], ""
    for w_ in metin.split():
        dene = (cur + " " + w_).strip()
        if cur and d.textlength(dene, font=font) > max_w:
            satirlar.append(cur)
            cur = w_
        else:
            cur = dene
    if cur:
        satirlar.append(cur)
    return satirlar


class Cizer:
    def __init__(self, veri, toplam):
        random.seed(7)
        self.v = veri
        self.B = veri["bolumler"]
        self.toplam = toplam
        self.N = int(toplam * FPS)
        self.bg = self._bg()
        self.bokeh = self._bokeh()
        self.streaks = self._streaks()
        self.vig = self._vignette()
        self.grain = [self._grain(s) for s in range(4)]
        self.panel = self._panel()
        self.saha = self._saha()
        self.topbar = self._topbar()
        self.sp_us = self._dot(GREEN)
        self.sp_ball = self._dot((255, 255, 255), 11)
        self._kelimeleri_hazirla()
        self.kartlar = {}

    # ---------- sabit katmanlar
    def _bg(self):
        bg = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(bg)
        for y in range(H):
            k = y / H
            d.line([(0, y), (W, y)], fill=(int(9 - 5 * k), int(18 - 10 * k), int(44 - 26 * k)))
        glow = Image.new("L", (W, H), 0)
        ImageDraw.Draw(glow).ellipse([-300, -500, 900, 500], fill=70)
        glow = glow.filter(ImageFilter.GaussianBlur(200))
        bg = Image.composite(Image.new("RGB", (W, H), (40, 90, 140)), bg, glow)
        return bg.convert("RGBA")

    def _bokeh(self):
        lay = Image.new("RGBA", (W + 400, H + 400), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for _ in range(26):
            r = random.randint(20, 90)
            x, y = random.randint(0, W + 400), random.randint(0, H + 400)
            col = GREEN if random.random() < 0.5 else (90, 150, 255)
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (random.randint(14, 34),))
        return lay.filter(ImageFilter.GaussianBlur(14))

    def _streaks(self):
        lay = Image.new("RGBA", (W * 2, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for _ in range(7):
            x = random.randint(0, W * 2)
            w = random.randint(30, 120)
            d.polygon([(x, 0), (x + w, 0), (x + w - 700, H), (x - 700, H)], fill=(57, 255, 136, random.randint(6, 14)))
        return lay.filter(ImageFilter.GaussianBlur(10))

    def _vignette(self):
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).ellipse([-250, -150, W + 250, H + 150], fill=255)
        m = m.filter(ImageFilter.GaussianBlur(180))
        v = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        v.putalpha(ImageChops.invert(m).point(lambda a: int(a * 0.75)))
        return v

    def _grain(self, seed):
        random.seed(seed)
        g = Image.effect_noise((W // 2, H // 2), 40).resize((W, H))
        lay = Image.new("RGBA", (W, H), (255, 255, 255, 0))
        lay.putalpha(g.point(lambda v: max(0, v - 128) // 10))
        return lay

    def _panel(self):
        b = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
        ImageDraw.Draw(b).rounded_rectangle([0, 0, BW - 1, BH - 1], radius=36, fill=(8, 20, 44, 215),
                                            outline=(57, 255, 136, 70), width=3)
        return b

    def _saha(self):
        b = self._panel().copy()
        d = ImageDraw.Draw(b)
        for i in range(8):
            if i % 2 == 0:
                d.rectangle([30 + i * 112.5, 30, 30 + (i + 1) * 112.5, BH - 30], fill=(57, 255, 136, 8))
        c = (120, 200, 170, 80)
        d.rectangle([30, 30, BW - 30, BH - 30], outline=c, width=3)
        d.line([BW / 2, 30, BW / 2, BH - 30], fill=c, width=3)
        d.ellipse([BW / 2 - 90, BH / 2 - 90, BW / 2 + 90, BH / 2 + 90], outline=c, width=3)
        for x0, x1 in ((30, 180), (BW - 180, BW - 30)):
            d.rectangle([x0, 170, x1, BH - 170], outline=c, width=3)
        d.rectangle([12, 270, 30, BH - 270], fill=(220, 230, 255, 120))
        d.rectangle([BW - 30, 270, BW - 12, BH - 270], fill=(220, 230, 255, 120))
        return b

    def _topbar(self):
        lay = Image.new("RGBA", (W, 200), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        d.rounded_rectangle([60, 70, 150, 150], radius=20, fill=GREEN)
        d.text((105, 110), "F10", font=anton(44), fill=NAVY, anchor="mm")
        d.text((170, 66), "FUT10", font=anton(46), fill=WHITE)
        d.text((172, 124), "FC 27 · ULTIMATE TEAM", font=mont(22, 600), fill=DIM)
        return lay

    def _dot(self, col, r=26):
        P = r + 40
        S = 2 * P
        s = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        g = Image.new("RGBA", (S, S), col + (0,))
        m = Image.new("L", (S, S), 0)
        ImageDraw.Draw(m).ellipse([P - r - 6, P - r - 6, P + r + 6, P + r + 6], fill=150)
        g.putalpha(m.filter(ImageFilter.GaussianBlur(10)))
        s.alpha_composite(g)
        ImageDraw.Draw(s).ellipse([P - r, P - r, P + r, P + r], fill=col + (255,), outline=(4, 10, 24, 255),
                                  width=5 if r > 15 else 3)
        return s

    # ---------- kelime zamanlari
    def _kelimeleri_hazirla(self):
        self.kel = []  # [start,end,text,sec,chunk]
        ch = 0
        for si, b in enumerate(self.B):
            ws = b["metin"].split()
            agirlik = [len(w) + 2 + (4 if w[-1] in ".!?" else 2 if w[-1] in ",:;" else 0) for w in ws]
            top = sum(agirlik) or 1
            t = b["start"]
            n = 0
            for i, w in enumerate(ws):
                if i > 0 and (n == 3 or ws[i - 1][-1] in ".!?:,"):
                    ch += 1
                    n = 0
                n += 1
                dur = (b["end"] - b["start"]) * agirlik[i] / top
                self.kel.append([t, t + dur, w, si, ch])
                t += dur
            ch += 1
        self.chunks = {}
        for k in self.kel:
            self.chunks.setdefault(k[4], []).append(k)

    def bolum(self, tt):
        cur = 0
        for i, b in enumerate(self.B):
            if tt >= b["start"] - 0.2:
                cur = i
        return cur

    # ---------- gorseller
    def g_buyuk(self, img, tt, b, ilk):
        g = b.get("gorsel", {})
        k = (tt - b["start"] - 0.05) / 0.35
        if k <= 0:
            return
        d0 = ImageDraw.Draw(img)
        metin = tr_upper(str(g.get("metin") or b.get("baslik", "")))[:40]
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        satirlar = satir_bol(d0, metin, anton(230), W - 160)
        if len(satirlar) > 2:
            satirlar = satir_bol(d0, metin, anton(150), W - 160)
        boy = 230 if len(satirlar) <= 2 and all(d0.textlength(s, font=anton(230)) <= W - 160 for s in satirlar) else 150
        sc = 1 + 0.45 * (1 - ease_out(k))
        f = anton(int(boy * sc))
        cx, cy = W / 2, BY + BH / 2
        lh = int(boy * 1.08 * sc)
        y0 = cy - lh * len(satirlar) / 2 + lh / 2
        for i, s in enumerate(satirlar):
            d.text((cx + 8, y0 + i * lh + 10), s, font=f, fill=(0, 0, 0, 160), anchor="mm")
            d.text((cx, y0 + i * lh), s, font=f, fill=WHITE, anchor="mm", stroke_width=5, stroke_fill=GREEN)
        ust = tr_upper(str(g.get("ust", "")))[:30]
        if ust:
            d.text((cx, y0 - lh * 0.75 - 20), ust, font=mont(46, 900), fill=GREEN, anchor="mm")
        img.alpha_composite(lay)
        if ilk and 0.9 < k < 1.4:
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(150 * clamp(1 - (k - 0.9) / 0.5)))))

    def g_liste(self, img, tt, b):
        self._panel_ciz(img, tt, b, self.panel)
        d = ImageDraw.Draw(img)
        maddeler = [str(m) for m in (b.get("gorsel", {}).get("maddeler") or [])][:3] or [b.get("baslik", "")]
        n = len(maddeler)
        sure = b["end"] - b["start"]
        bloc_h = (BH - 80) / n
        for i, m in enumerate(maddeler):
            t0 = b["start"] + 0.25 + i * sure * 0.75 / n
            k = ease_out((tt - t0) / 0.35)
            if k <= 0:
                continue
            y = BY + 40 + i * bloc_h + bloc_h / 2
            x = BX + 70 + (1 - k) * 80
            r = 40 * back_out((tt - t0) / 0.35)
            d.ellipse([x - r, y - r, x + r, y + r], fill=GREEN)
            d.text((x, y), str(i + 1), font=anton(int(max(1, 54 * r / 40))), fill=NAVY, anchor="mm")
            f = mont(46, 800)
            satirlar = satir_bol(d, tr_upper(m), f, BW - 200)[:2]
            if len(satirlar) == 2 and d.textlength(satirlar[1], font=f) > BW - 200:
                f = mont(38, 800)
            lh = 58
            ty = y - lh * len(satirlar) / 2
            for j, s in enumerate(satirlar):
                d.text((x + 70, ty + j * lh), s, font=f, fill=WHITE)

    def g_taktik(self, img, tt, b):
        self._panel_ciz(img, tt, b, self.saha)
        g = b.get("gorsel", {})
        dz = re.findall(r"\d", str(g.get("dizilis", "4-3-3")))
        hatlar = [int(x) for x in dz] if dz and sum(int(x) for x in dz) == 10 else [4, 3, 3]
        d = ImageDraw.Draw(img)
        d.text((BX + BW - 50, BY + 60), "-".join(map(str, hatlar)), font=anton(64), fill=GREEN, anchor="rm")
        vurgu = str(g.get("vurgu", "")).lower()
        hedef = {"defans": [0], "orta": list(range(1, len(hatlar) - 1)) or [0], "hucum": [len(hatlar) - 1],
                 "hücum": [len(hatlar) - 1]}.get(vurgu, [])
        # kaleci
        noktalar = [(80, BH / 2, -1)]
        xs = [210 + i * (BW - 330) / max(1, len(hatlar) - 1) for i in range(len(hatlar))]
        for li, n in enumerate(hatlar):
            for j in range(n):
                y = 90 + (j + 0.5) * (BH - 180) / n
                noktalar.append((xs[li], y, li))
        for i, (x, y, li) in enumerate(noktalar):
            t0 = b["start"] + 0.3 + i * 0.07
            k = back_out((tt - t0) / 0.3)
            if k <= 0:
                continue
            if li in hedef:
                pr = 40 + 10 * math.sin(tt * 6)
                d.ellipse([BX + x - pr, BY + y - pr, BX + x + pr, BY + y + pr], outline=GREEN, width=4)
            sp = self.sp_us if li != -1 else self._dot((255, 210, 80))
            if k < 1:
                s = max(1, int(sp.width * k))
                sp = sp.resize((s, s))
            img.alpha_composite(sp, (int(BX + x - sp.width / 2), int(BY + y - sp.height / 2)))

    def _kart(self, g):
        key = json.dumps(g, sort_keys=True, ensure_ascii=False)
        if key in self.kartlar:
            return self.kartlar[key]
        CW, CH = 400, 520
        c = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        cut = 46
        shape = [(cut, 0), (CW - cut, 0), (CW, cut), (CW, CH - cut), (CW - cut, CH), (cut, CH), (0, CH - cut), (0, cut)]
        grad = Image.new("RGBA", (CW, CH))
        gd = ImageDraw.Draw(grad)
        for y in range(CH):
            k = y / CH
            gd.line([(0, y), (CW, y)], fill=(int(14 + 4 * k), int(70 - 50 * k), int(60 - 20 * k), 255))
        mask = Image.new("L", (CW, CH), 0)
        ImageDraw.Draw(mask).polygon(shape, fill=255)
        c.paste(grad, (0, 0), mask)
        d = ImageDraw.Draw(c)
        for x in range(-CH, CW, 38):
            d.line([(x, CH), (x + CH, 0)], fill=(57, 255, 136, 14), width=10)
        c.putalpha(Image.composite(c.getchannel("A"), Image.new("L", (CW, CH), 0), mask))
        d = ImageDraw.Draw(c)
        d.polygon(shape, outline=GREEN, width=5)
        d.text((38, 14), str(g.get("reyting", ""))[:3], font=anton(110), fill=WHITE)
        d.text((42, 150), tr_upper(str(g.get("mevki", "")))[:4], font=mont(40, 900), fill=GREEN)
        if g.get("fiyat"):
            fy = str(g["fiyat"])[:10]
            fw = d.textlength(fy, font=mont(28, 900))
            d.rounded_rectangle([CW - 40 - fw - 28, 214, CW - 40, 254], radius=12, fill=GREEN)
            d.text((CW - 40 - fw - 14, 218), fy, font=mont(28, 900), fill=NAVY)
        sil = (150, 230, 190, 90)
        d.ellipse([215, 45, 315, 145], fill=sil)
        d.pieslice([160, 138, 370, 348], 180, 360, fill=sil)
        d.line([28, 262, CW - 28, 262], fill=(57, 255, 136, 160), width=3)
        ad = tr_upper(str(g.get("ad", "")))[:22]
        f = sigdir(d, ad, anton, CW - 50, 46, 26)
        d.text((CW / 2, 300), ad, font=f, fill=WHITE, anchor="mm")
        for i, st in enumerate((g.get("statlar") or [])[:4]):
            try:
                lab, val = str(st[0])[:4], int(re.findall(r"\d+", str(st[1]))[0])
            except Exception:
                continue
            col, row = i % 2, i // 2
            x, y = 40 + col * 185, 352 + row * 70
            d.text((x, y), str(val), font=mont(38, 900), fill=WHITE)
            d.text((x + 62, y + 7), tr_upper(lab), font=mont(30, 700), fill=(170, 220, 195))
            d.rectangle([x, y + 52, x + 150, y + 58], fill=(255, 255, 255, 40))
            d.rectangle([x, y + 52, x + int(150 * min(99, val) / 99), y + 58], fill=GREEN)
        self.kartlar[key] = c
        return c

    def g_oyuncu(self, img, tt, b):
        g = b.get("gorsel", {})
        if not g.get("ad") or not g.get("reyting"):
            return self.g_buyuk(img, tt, {**b, "gorsel": {"metin": b.get("baslik", "")}}, False)
        p = ease_out((tt - b["start"] - 0.1) / 0.45)
        card = self._kart(g)
        rc = card.rotate(math.sin(tt * 2.2) * 2.5, resample=Image.BICUBIC, expand=True)
        PAD = 90
        a = Image.new("L", (rc.width + 2 * PAD, rc.height + 2 * PAD), 0)
        a.paste(rc.getchannel("A").point(lambda v: v * 110 // 255), (PAD, PAD))
        glow = Image.new("RGBA", a.size, GREEN + (0,))
        glow.putalpha(a.filter(ImageFilter.GaussianBlur(30)))
        cx = (W - rc.width) // 2
        cy = int(BY + (BH - rc.height) / 2 + (1 - p) * 700)
        img.alpha_composite(glow, (cx - PAD, cy - PAD))
        img.alpha_composite(rc, (cx, cy))

    def g_kapanis(self, img, tt, b):
        d = ImageDraw.Draw(img)
        k = ease_out((tt - b["start"]) / 0.5)
        cx, cy = W / 2, BY + BH / 2
        ozet = [str(o) for o in (b.get("gorsel", {}).get("ozet") or [])][:3]
        n = len(ozet)
        for i, lab in enumerate(ozet):
            kk = ease_out((tt - b["start"] - i * 0.12) / 0.4)
            wd = (W - 160 - (n - 1) * 30) / n
            x = 80 + i * (wd + 30)
            y = cy - 170 + (1 - kk) * 80
            d.rounded_rectangle([x, y, x + wd, y + 150], radius=24, fill=(14, 30, 64), outline=GREEN, width=3)
            d.text((x + wd / 2, y + 50), str(i + 1), font=anton(64), fill=GREEN, anchor="mm")
            f = sigdir(d, tr_upper(lab), lambda s: mont(s, 800), wd - 24, 28, 16)
            d.text((x + wd / 2, y + 112), tr_upper(lab), font=f, fill=WHITE, anchor="mm")
        pulse = 1 + 0.04 * math.sin(tt * 8)
        bw, bh = 520 * pulse, 110 * pulse
        by = cy + (60 if n else -55) + (1 - k) * 100
        d.rounded_rectangle([cx - bw / 2, by, cx + bw / 2, by + bh], radius=bh / 2, fill=GREEN)
        d.text((cx, by + bh / 2), "TAKİP ET", font=anton(int(62 * pulse)), fill=NAVY, anchor="mm")

    def _panel_ciz(self, img, tt, b, panel):
        bk = ease_out((tt - b["start"] + 0.1) / 0.5)
        if bk < 1:
            p = panel.copy()
            p.putalpha(p.getchannel("A").point(lambda a: int(a * bk)))
            img.alpha_composite(p, (BX, int(BY + (1 - bk) * 60)))
        else:
            img.alpha_composite(panel, (BX, BY))

    # ---------- kare
    def kare(self, fi):
        tt = fi / FPS
        img = self.bg.copy()
        ox = int(200 + 120 * math.sin(tt * 0.5))
        oy = int(200 + 140 * math.cos(tt * 0.4))
        img.alpha_composite(self.bokeh.crop((ox, oy, ox + W, oy + H)))
        sx = int((tt * 180) % W)
        img.alpha_composite(self.streaks.crop((sx, 0, sx + W, H)))
        img.alpha_composite(self.topbar, (0, 0))
        d = ImageDraw.Draw(img)
        si = self.bolum(tt)
        b = self.B[si]
        s0 = b["start"]

        # ilerleme
        n = len(self.B)
        sw = min(72, (W - 600) / n - 12)
        for i in range(n):
            x = W - 60 - (n - i) * (sw + 14) + 14
            d.rounded_rectangle([x, 104, x + sw, 116], radius=6, fill=(40, 56, 96))
            p = clamp((tt - self.B[i]["start"]) / max(0.1, self.B[i]["end"] - self.B[i]["start"]))
            if p > 0:
                d.rounded_rectangle([x, 104, x + max(12, sw * p), 116], radius=6, fill=GREEN)

        # baslik
        k = ease_out((tt - s0 + 0.1) / 0.45)
        tur = str(b.get("gorsel", {}).get("tur", "buyuk"))
        if 0 < si < n - 1:
            gl = Image.new("RGBA", (W, 600), (0, 0, 0, 0))
            ImageDraw.Draw(gl).text((W - 50 + (1 - k) * 80, 360), f"0{si}" if si < 10 else str(si), font=anton(330),
                                    fill=(57, 255, 136, 18), anchor="rm", stroke_width=3, stroke_fill=(57, 255, 136, 70))
            img.alpha_composite(gl)
        lay = Image.new("RGBA", (W, 520), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        xo = (1 - k) * -120
        ld.text((70 + xo, 250), tr_upper(str(b.get("etiket", "")))[:28], font=mont(30, 900), fill=GREEN)
        baslik = tr_upper(str(b.get("baslik", "")))[:24]
        fb = sigdir(ld, baslik, anton, W - 160, 118, 60)
        ld.text((66 + xo, 290), baslik, font=fb, fill=WHITE)
        tw = ld.textlength(baslik, font=fb)
        ld.rectangle([70, 462, 70 + (tw + 10) * ease_out((tt - s0 - 0.15) / 0.5), 472], fill=GREEN)
        lay.putalpha(lay.getchannel("A").point(lambda a: int(a * clamp(k * 1.3))))
        img.alpha_composite(lay)

        # gorsel
        try:
            if tur == "liste":
                self.g_liste(img, tt, b)
            elif tur == "taktik":
                self.g_taktik(img, tt, b)
            elif tur == "oyuncu":
                self.g_oyuncu(img, tt, b)
            elif tur == "kapanis":
                self.g_kapanis(img, tt, b)
            else:
                self.g_buyuk(img, tt, b, si == 0)
        except Exception as e:
            print("gorsel hatasi:", e)
        d = ImageDraw.Draw(img)

        # altyazi
        aktif = None
        for wd in self.kel:
            if wd[0] <= tt < wd[1] + (0.45 if wd[2][-1] in ".!?" else 0.2):
                aktif = wd
        if aktif is not None:
            grp = self.chunks[aktif[4]]
            texts = [tr_upper(w[2]) for w in grp]
            size, space, maxw = 76, 22, W - 120
            while size > 48 and max(d.textlength(s_, font=mont(size, 900)) for s_ in texts) > maxw - 40:
                size -= 4
            f = mont(size, 900)
            wid = [d.textlength(s_, font=f) for s_ in texts]
            lines, cur, cw = [], [], 0
            for i, w_ in enumerate(wid):
                if cur and cw + space + w_ + 28 > maxw:
                    lines.append(cur)
                    cur, cw = [], 0
                cw += (space if cur else 0) + w_ + 28
                cur.append(i)
            lines.append(cur)
            lh = int(size * 1.5)
            y0 = 1470 - len(lines) * lh // 2
            ck = ease_out((tt - grp[0][0]) / 0.15)
            for li, idx in enumerate(lines):
                lw = sum(wid[i] + 28 for i in idx) + space * (len(idx) - 1)
                x = (W - lw) / 2
                y = y0 + li * lh + (1 - ck) * 20
                for i in idx:
                    wd = grp[i]
                    if wd is aktif:
                        pk = back_out((tt - wd[0]) / 0.18)
                        padx, pady = 14 * pk, 8 * pk
                        d.rounded_rectangle([x + 14 - padx, y - pady + 6, x + 14 + wid[i] + padx, y + size * 1.18 + pady],
                                            radius=16, fill=GREEN)
                        d.text((x + 14, y), texts[i], font=f, fill=NAVY)
                    else:
                        col = WHITE if wd[0] < tt else (175, 186, 214)
                        d.text((x + 14, y), texts[i], font=f, fill=col, stroke_width=7, stroke_fill=(2, 6, 16))
                    x += wid[i] + 28 + space

        # gecis
        for st in self.B[1:]:
            p = (tt - (st["start"] - 0.25)) / 0.4
            if 0 <= p <= 1:
                lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ld = ImageDraw.Draw(lay)
                for j, (wdt, al) in enumerate([(260, 230), (120, 160), (60, 120)]):
                    x = -700 + (W + 1400) * ease_io(p - j * 0.06)
                    ld.polygon([(x, 0), (x + wdt, 0), (x + wdt - 500, H), (x - 500, H)], fill=GREEN + (al,))
                img.alpha_composite(lay)

        img.alpha_composite(self.vig)
        img.alpha_composite(self.grain[fi % 4])
        d = ImageDraw.Draw(img)
        d.text((W / 2, H - 70), "EA ile bağlantılı değildir", font=mont(24, 600), fill=(90, 104, 140), anchor="mm")
        return img.convert("RGB")


def ffmpeg_hazirla():
    if shutil.which("ffmpeg"):
        return
    subprocess.run("sudo apt-get update -qq && sudo apt-get install -y -qq ffmpeg", shell=True, check=True)


def video_yap(veri, ses_adi, yol, sahte=False):
    fontlari_hazirla()
    ffmpeg_hazirla()
    os.makedirs(CIKTI, exist_ok=True)
    pcm, hiz, toplam = sesleri_hazirla(veri, ses_adi, sahte)
    wav = os.path.join(CIKTI, "ses.wav")
    wav_yaz(wav, pcm, hiz)
    c = Cizer(veri, toplam)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", yol],
                         stdin=subprocess.PIPE)
    for fi in range(c.N):
        p.stdin.write(c.kare(fi).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("ffmpeg video birlestirme hatasi")
    return toplam


# =====================================================================
# YouTube
# =====================================================================
def yt_token():
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": YT_ID, "client_secret": YT_SECRET, "refresh_token": YT_REFRESH, "grant_type": "refresh_token"},
                      timeout=60)
    if r.status_code != 200:
        raise RuntimeError("YouTube izni gecersiz (refresh token suresi dolmus olabilir). "
                           f"OAuth Playground'dan yeni token alip YT_REFRESH_TOKEN'i guncelle. Detay: {r.text[:200]}")
    return r.json()["access_token"]


def yt_yukle(yol, veri, gizlilik):
    token = yt_token()
    baslik = str(veri.get("baslik", "FUT10"))[:90]
    if "#shorts" not in baslik.lower():
        baslik = (baslik[:90] + " #shorts")[:100]
    etiketler = [str(t)[:30] for t in (veri.get("etiketler") or [])][:15] + ["fut10", "fc27", "ultimate team"]
    aciklama = (str(veri.get("aciklama", "")) + "\n\n#fc27 #ultimateteam #eafc #fut10 #shorts"
                "\n\nBu kanal EA veya lisans verenleri tarafindan onaylanmamistir ve onlarla bagli degildir.")
    meta = {
        "snippet": {"title": baslik, "description": aciklama[:4900], "tags": etiketler, "categoryId": "20",
                    "defaultLanguage": "tr", "defaultAudioLanguage": "tr"},
        "status": {"privacyStatus": gizlilik, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True},
    }
    boyut = os.path.getsize(yol)
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos",
                      params={"uploadType": "resumable", "part": "snippet,status"},
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
                               "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(boyut)},
                      data=json.dumps(meta), timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"YouTube yukleme baslatilamadi: {r.status_code} {r.text[:300]}")
    with open(yol, "rb") as f:
        r2 = requests.put(r.headers["Location"], data=f, headers={"Content-Type": "video/mp4"}, timeout=600)
    if r2.status_code not in (200, 201):
        raise RuntimeError(f"YouTube yukleme hatasi: {r2.status_code} {r2.text[:300]}")
    return r2.json()["id"]


# =====================================================================
# Akis
# =====================================================================
def siradaki_is(d, tuket):
    if d["kuyruk"]:
        is_ = dict(d["kuyruk"][0])
        if tuket:
            d["kuyruk"].pop(0)
        return is_
    kalan = [k for k in konular() if k not in d["kullanilan"]]
    if not kalan:
        d["kullanilan"] = []
        kalan = konular()
        mesaj("Hazir konu listesi bitti, bastan basliyorum. Yeni konular eklemek icin: konu <konu>")
    if not kalan:
        return {"tur": "konu", "not": "FC 27 Ultimate Team'de yeni baslayanlar icin 3 ipucu"}
    k = kalan[0]
    if tuket:
        d["kullanilan"].append(k)
    return {"tur": "konu", "not": k}


def arastirma_taslak(d, konu):
    mesaj(f"Arastiriyorum: {konu}")
    sonuc = arastir(konu)
    if sonuc.get("bulunamadi") or not (sonuc.get("oyuncular") or sonuc.get("haberler")):
        mesaj(f"Guvenilir bilgi bulamadim: {konu}\n{sonuc.get('ozet', '')}")
        return
    not_ = sonuc.get("ozet", "")
    if sonuc.get("haberler"):
        not_ += "\nGelismeler:\n" + "\n".join(f"- {h}" for h in sonuc["haberler"][:4])
    if sonuc.get("oyuncular"):
        not_ += "\nOyuncular:\n" + "\n".join(
            f"- {o.get('ad')} | {o.get('kart', '')} | {o.get('reyting', '')} {o.get('mevki', '')} | {o.get('fiyat', '')}"
            for o in sonuc["oyuncular"][:5])
    is_ = {"tur": "arastirma", "not": f"Konu: {konu}\n{not_}", "gecmis": d["gecmis"]}
    veri = metin_uret(is_)
    yol = os.path.join(CIKTI, "video.mp4")
    sure = video_yap(veri, d.get("ses", SES_ADI), yol)
    fid = video_gonder(yol, f"TASLAK (yuklenmedi)\n{veri.get('baslik', '')}\nSure: {sure:.0f} sn")
    if not fid:
        raise RuntimeError("Taslak video Telegram'a gonderilemedi.")
    d["onay"] = {"file_id": fid, "veri": {k: veri.get(k) for k in ("baslik", "aciklama", "etiketler")}}
    durum_yaz(d)
    kaynak = "\n".join(sonuc.get("kaynaklar") or ["(kaynak linki gelmedi)"])
    mesaj(f"Bulduklarim:\n{not_}\n\nKaynaklar:\n{kaynak}\n\n"
          "Bilgiler dogruysa: onayla\nYanlis varsa: reddet (istersen dogrusunu 'haber ...' ile yaz)")


def onayli_yukle(d):
    o = d.get("onay")
    if not o:
        return
    yol = os.path.join(CIKTI, "onay.mp4")
    os.makedirs(CIKTI, exist_ok=True)
    tg_indir(o["file_id"], yol)
    vid = yt_yukle(yol, o["veri"], d["gizlilik"])
    d["onay"] = None
    d["gecmis"] = (d["gecmis"] + [o["veri"].get("baslik", "")])[-30:]
    durum_yaz(d)
    mesaj(f"Onaylanan video YouTube'a yuklendi:\nhttps://youtube.com/shorts/{vid}")


def uret(d, yukle):
    is_ = siradaki_is(d, tuket=False)
    is_["gecmis"] = d["gecmis"]
    mesaj(f"Video hazirlaniyor ({'yayin' if yukle else 'deneme'})... Konu: {is_['not'][:120]}")
    veri = metin_uret(is_)
    yol = os.path.join(CIKTI, "video.mp4")
    sure = video_yap(veri, d.get("ses", SES_ADI), yol)
    ozet = f"{veri.get('baslik', '')}\nSure: {sure:.0f} sn"
    if yukle:
        vid = yt_yukle(yol, veri, d["gizlilik"])
        siradaki_is(d, tuket=True)  # konu sadece basarili yuklemeden sonra kullanildi sayilir
        d["son_yayin"] = tr_simdi().strftime("%Y-%m-%d")
        d["gecmis"] = (d["gecmis"] + [veri.get("baslik", "")])[-30:]
        durum_yaz(d)
        mesaj(f"YouTube'a yuklendi ({'herkese acik' if d['gizlilik'] == 'public' else 'gizli'}):\n"
              f"{ozet}\nhttps://youtube.com/shorts/{vid}\n\nNot: Ilk videolar 'gizli' gorunuyorsa YouTube API denetimi gerekebilir.")
    else:
        video_gonder(yol, "DENEME (YouTube'a yuklenmedi)\n" + ozet)
        mesaj("Deneme hazir. Begendiysen gunluk yayin otomatik devam eder. Hemen yuklemek icin: yayinla")


def calistir(mod):
    d = durum_oku()
    try:
        isler = komutlari_isle(d) if mod == "tick" else [mod]
        durum_yaz(d)
        if not TG_CHAT and mod == "tick":
            print("TELEGRAM_CHAT_ID yok; sadece sohbet numarasi bildiriliyor.")
            return
        simdi = tr_simdi()
        if (mod == "tick" and d["aktif"] and simdi.hour == d["saat"]
                and d["son_yayin"] != simdi.strftime("%Y-%m-%d") and "yayinla" not in isler):
            isler.append("yayinla")
        # Her carsamba aksami haftanin takimi (TOTW) icin otomatik arastirma taslagi
        hafta = simdi.strftime("%G-%V")
        if mod == "tick" and simdi.weekday() == 2 and simdi.hour >= 22 and d.get("son_totw") != hafta:
            d["son_totw"] = hafta
            d["arastirma_kuyruk"].append("Bu haftanin TOTW (Team of the Week) kadrosundaki en dikkat cekici kartlar")
        for is_ in isler:
            if is_ == "onayla":
                onayli_yukle(d)
            else:
                uret(d, yukle=(is_ == "yayinla"))
            durum_yaz(d)
        while d.get("arastirma_kuyruk"):
            konu = d["arastirma_kuyruk"].pop(0)
            durum_yaz(d)
            arastirma_taslak(d, konu)
    except Exception as e:
        durum_yaz(d)
        mesaj(f"HATA: {str(e)[:900]}")
        raise
    finally:
        durum_yaz(d)


def yerel_test():
    """Internet olmadan cizimi test eder."""
    veri = {
        "baslik": "Bu 3 hata yuzunden gol yiyorsun!",
        "bolumler": [
            {"etiket": "FC 27 · SAVUNMA", "baslik": "3 BÜYÜK HATA",
             "metin": "Savunmada sürekli gol yiyorsan büyük ihtimalle şu üç hatayı yapıyorsun.",
             "gorsel": {"tur": "buyuk", "ust": "GOL YEDİREN", "metin": "3 HATA"}},
            {"etiket": "HATA 1/3", "baslik": "STOPERİ ÇIKARMA",
             "metin": "Bir: stoperini sürekli yerinden çıkarıyorsun. Baskıyı orta sahayla yap.",
             "gorsel": {"tur": "taktik", "dizilis": "4-2-3-1", "vurgu": "defans"}},
            {"etiket": "HATA 2/3", "baslik": "JOCKEY KULLAN",
             "metin": "İki: rakibe koşarak dalıyorsun. Jockey tuşuyla yan yan takip et, önünde kal.",
             "gorsel": {"tur": "liste", "maddeler": ["Jockey tuşunu basılı tut", "Rakibin önünde kal", "Doğru anda müdahale et"]}},
            {"etiket": "HABER", "baslik": "HAFTANIN KARTI",
             "metin": "Notta verdiğin oyuncu kartı böyle görünecek.",
             "gorsel": {"tur": "oyuncu", "ad": "Örnek Oyuncu", "reyting": "91", "mevki": "STP",
                        "statlar": [["HIZ", "80"], ["DEF", "92"], ["FİZ", "88"], ["PAS", "75"]]}},
            {"etiket": "SIRA SENDE", "baslik": "YORUMA YAZ",
             "metin": "Sen hangisini yapıyordun? Yorumlara yaz, takipte kal.",
             "gorsel": {"tur": "kapanis", "ozet": ["Stoper", "Jockey", "Kart"]}},
        ],
    }
    os.makedirs(CIKTI, exist_ok=True)
    yol = os.path.join(CIKTI, "test.mp4")
    print("sure", video_yap(veri, "Puck", yol, sahte=True))
    return yol


if __name__ == "__main__":
    tam = " ".join(sys.argv[1:]).strip() or "tick"
    mod = tam.split()[0].lower()
    if mod == "test":
        yerel_test()
    elif mod in ("tick", "deneme", "yayinla"):
        calistir(mod)
    elif mod in ("arastir", "arastirma"):
        d = durum_oku()
        d["arastirma_kuyruk"].append(tam.split(None, 1)[1] if len(tam.split(None, 1)) > 1 else "Bu haftanin TOTW kadrosu")
        durum_yaz(d)
        calistir("tick")
    else:
        print("Bilinmeyen mod:", mod)
