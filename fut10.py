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
PEXELS_KEY = os.environ.get("PEXELS_API_KEY", "").strip()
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
# Telegram'dan degistirilebilen video ayarlari (durum.json -> video_ayar)
VIDEO_AYAR = {"maskot": False, "stil": "karisik", "ritim": True, "balon": ""}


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
        print("telegram hatasi:", type(e).__name__)
        return None


TR_DUZELT = [
    ("alindi", "alındı"), ("Alindi", "Alındı"), ("hazirlaniyor", "hazırlanıyor"), ("hazirlanip", "hazırlanıp"),
    ("hazirlanirken", "hazırlanırken"), ("hazirlarim", "hazırlarım"), ("hazirla", "hazırla"), ("hazir", "hazır"),
    ("kullanilacak", "kullanılacak"), ("Begendiysen", "Beğendiysen"), ("Begenmediysen", "Beğenmediysen"),
    ("gonder", "gönder"), ("gonderilecek", "gönderilecek"), ("gonderilemedi", "gönderilemedi"), ("yuklendi", "yüklendi"),
    ("yukle", "yükle"), ("Yukleme", "Yükleme"), ("yuklenmedi", "yüklenmedi"), ("Anlamadim", "Anlamadım"),
    ("icin", "için"), ("goruntusu", "görüntüsü"), ("goruntulerini", "görüntülerini"), ("resmin", "resmin"),
    ("okuyamadim", "okuyamadım"), ("okuyamadiklarimi", "okuyamadıklarımı"), ("oldugunu", "olduğunu"),
    ("Lutfen", "Lütfen"), ("adini", "adını"), ("yazarak", "yazarak"), ("Arastiriyorum", "Araştırıyorum"),
    ("arastirmadan", "araştırmadan"), ("Bulduklarim", "Bulduklarım"), ("dogruysa", "doğruysa"), ("Yanlis", "Yanlış"),
    ("dogrusunu", "doğrusunu"), ("eslestiririm", "eşleştiririm"), ("onemli", "önemli"), ("degil", "değil"),
    ("atinca", "atınca"), ("Resimsiz", "Resimsiz"), ("dakika", "dakika"), ("Tum", "Tüm"), ("Kontrol - dikkat", "Kontrol – dikkat"),
    ("bulmadim", "bulmadım"), ("fiyati", "fiyatı"), ("bolum", "bölüm"), ("cizimimiz", "çizimimiz"),
    ("Simdi", "Şimdi"), ("siradaki", "sıradaki"), ("Siradaki", "Sıradaki"), ("sirada", "sırada"), ("cok", "çok"),
    ("yogun", "yoğun"), ("ucretsiz", "ücretsiz"), ("deneyecek", "deneyecek"), ("Isler", "İşler"), ("acik", "açık"),
    ("ACIK", "AÇIK"), ("KAPALI", "KAPALI"), ("gunluk", "günlük"), ("dogrudan", "doğrudan"), ("Durum", "Durum"),
    ("Yayin", "Yayın"), ("yayin", "yayın"), ("Kalan", "Kalan"), ("konu", "konu"), ("Bekleyen", "Bekleyen"),
    ("Ornek", "Örnek"), ("ornek", "örnek"), ("Ipucu", "İpucu"), ("kisa", "kısa"), ("altina", "altına"),
    ("Kerimoglu", "Kerimoğlu"), ("cikti", "çıktı"), ("Hata", "Hata"), ("basarisiz", "başarısız"),
]


def tr_duzelt(metin):
    for a, b in TR_DUZELT:
        metin = re.sub(r"\b" + re.escape(a) + r"\b", b, metin)
    return metin


def mesaj(metin, chat=None, gizli=False):
    metin = tr_duzelt(metin)
    chat = chat or TG_CHAT
    if chat:
        tg("sendMessage", data={"chat_id": chat, "text": metin[:4000], "disable_web_page_preview": True})
    if not gizli:
        print("[TG]", metin)


def belge_gonder(yol, aciklama):
    """Dosyayi (ses vb.) sikistirmadan Telegram'a gonderir."""
    if TG_CHAT:
        with open(yol, "rb") as f:
            tg("sendDocument", data={"chat_id": TG_CHAT, "caption": aciklama[:1000]},
               files={"document": (os.path.basename(yol), f, "audio/mpeg")})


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
    """Telegram'dan dosya indirir; gecici hatalarda birkac kez tekrar dener."""
    son = ""
    for deneme in range(4):
        r = tg("getFile", data={"file_id": file_id})
        if r and r.get("ok"):
            break
        son = (r or {}).get("description", "baglanti hatasi")
        bekle = ((r or {}).get("parameters") or {}).get("retry_after", 3 * (deneme + 1))
        print("getFile basarisiz:", son, "-> tekrar", bekle, "sn sonra")
        time.sleep(min(int(bekle), 30))
    else:
        raise RuntimeError(f"Telegram dosyayi vermedi ({son}).")
    url = f"https://api.telegram.org/file/bot{TG_TOKEN}/{r['result']['file_path']}"
    for deneme in range(3):
        try:
            veri = requests.get(url, timeout=300)
            veri.raise_for_status()
            break
        except Exception as e:
            if deneme == 2:
                raise
            print("indirme hatasi, tekrar:", e)
            time.sleep(3)
    with open(yol, "wb") as f:
        f.write(veri.content)


YARDIM = """FUT10 bot komutlari:

deneme  -> deneme videosu yapar, sadece buraya gonderir
yayinla -> hemen video yapip YouTube'a yukler
arastir <konu> -> bot internette arastirir, video taslagi gonderir (ornek: arastir 100 bin alti en iyi sag bekler)
onayla / reddet -> taslagi YouTube'a yukle / sil
yenile -> son arastirma videosunu bastan hazirla
[resim gonder] -> oyundan ekran goruntusu at (altina not yaz), bot video taslagi yapar
[video gonder] -> oyundan klip at (altina ne oldugunu yaz), bot anlatimli video taslagi yapar
haber <not> -> haber videosu icin not (ornek: haber TOTW'da Mbappe ve Rodri var)
tahmin <not> -> gelecek hafta tahmini icin not
konu <konu> -> siradaki videonun konusunu belirler
saat <0-23> -> gunluk yayin saati (ornek: saat 19)
durdur / baslat -> gunluk yayini durdur / baslat
gizli / acik -> videolar gizli mi herkese acik mi yuklensin
durum -> ayarlari gosterir
sil -> bekleyen notlari siler
taslak ac / taslak kapat -> gunluk videolar once onayina gelsin / dogrudan yuklensin
maskot ac / maskot kapat -> videolardaki maskot Jeton
stil cizgi / stil normal / stil karisik -> video tarzi (karisik: arada bir tahta tarzi)
ritim ac / ritim kapat -> arka plandaki hafif ritim
balon <soz> -> Jeton bir sonraki videoda bu sozu soyler (ornek: balon WALKOUT GELDI)
GUNLUK SERI: her gun 11:30'dan sonra gunun videosu hazirlanir, once buraya gelir, yayin saatinde kendiliginden yuklenir.
 12 tur donusumlu: calim, forum sorusu, kart dersi, haftanin takimi, Weekend League, yeni etkinlik, oynanis, seviye, dizilis, duran top, dogru mu yanlis mi, kadro kurma gorevi
ozel -> yeni nesil 3B video: bot forumlarda en cok sorulan konuyu bulur, videoyu yapar, onayina gonderir (30-45 dk)
ozel <konu> -> 3B videoyu senin konunla yapar (ornek: ozel kornerde nasil savunma yapilir)
fikir -> baska kanallarda su an yukselen konular
ozel onayla / ozel sil -> 3B taslagi YouTube'a yukle / sil
program -> Bu haftanın FUT konuları ve yayın saati.
kontrol -> Son videonun ses, yön ve PlayStation kontrolleri.
performans -> İzlenme ve erişilebilen abone ölçümleri.
örnek -> Karar Anı videosunu sadece Telegram'a gönderir. YouTube'a yüklemez.
tanitim -> futjeton.net tanitim videosu (sitenin gercek sayfalariyla) taslak olarak gelir

Not: Komutlar en gec 1 saat icinde islenir. Hemen islemek icin GitHub > Actions > fut10 > Run workflow."""


BILINEN_KOMUTLAR = {"start", "yardim", "help", "komutlar", "deneme", "yayinla", "yukle", "haber", "tahmin", "konu",
                    "arastir", "arastirma", "arat", "onayla", "onay", "evet", "reddet", "iptal", "hayir", "yenile",
                    "tekrar", "saat", "durdur", "baslat", "gizli", "acik", "sil", "durum", "taslak",
                    "maskot", "stil", "ritim", "balon", "tanitim", "ozel", "ek", "fikir", "ornek", "kontrol", "program", "performans"}


def durum_ozeti(d):
    o = d.get("onay")
    satir = []
    if o:
        satir.append(f"Onayını bekleyen taslak: \"{(o.get('veri') or {}).get('baslik', '')}\" (onayla / reddet / yenile)")
    else:
        satir.append("Onay bekleyen taslak yok.")
    ak = [k if isinstance(k, str) else k.get("konu", "") for k in d.get("arastirma_kuyruk", [])]
    if ak:
        satir.append("Sıradaki araştırma videoları: " + "; ".join(a[:60] for a in ak[:3]))
    if d.get("kuyruk"):
        satir.append(f"Bekleyen not/resim/klip: {len(d['kuyruk'])}")
    satir.append(f"Günlük video saati: {d.get('saat')}:00 · Son yayın: {d.get('son_yayin') or '-'}")
    va = {**VIDEO_AYAR, **(d.get("video_ayar") or {})}
    satir.append(f"Maskot: {'açık' if va.get('maskot', True) else 'kapalı'} · Stil: {va.get('stil', 'karisik')} · "
                 f"Ritim: {'açık' if va.get('ritim', True) else 'kapalı'}" + (f" · Sıradaki balon: {va['balon']}" if va.get("balon") else ""))
    satir.append("Bot her 30 dakikada bir mesajlarını kontrol ediyor.")
    return "\n".join(satir)


def niyet_anla(metin, d):
    """Komut olmayan mesaji anlamaya calisir: komuta cevirir ya da kisa cevap yazar."""
    try:
        govde = {
            "systemInstruction": {"parts": [{"text":
                "Sen Fut10 adlı FC 27 YouTube Shorts botunun Telegram asistanısın. Kullanıcı Türk, kısa ve günlük dille yazar. "
                "Mesajı şu komutlardan birine çevir ya da kısa cevap ver. Komutlar: onayla (taslağı YouTube'a yükle), "
                "reddet (taslağı sil), yenile (son videoyu baştan yap), haber <not> (not ile video), arastir <konu> "
                "(internetten araştırıp video), deneme (deneme videosu), yayinla (hemen video yükle), saat <0-23>, "
                "durdur, baslat, taslak ac, taslak kapat, maskot ac/kapat, stil cizgi/normal/karisik, ritim ac/kapat, "
                "balon <maskotun söyleyeceği söz>, ozel <konu> (3 boyutlu maket sahada yeni nesil öğretici video; konu boş olabilir), ozel onayla (3B taslağı yükle), ozel sil, fikir (su an yukselen video konulari), durum (durumu sor), yardim. "
                "Kurallar: Kullanıcı açıkça yükle/onaylıyorum/olmuş yükle derse onayla. 'tamam', 'ok' gibi belirsiz "
                "tek kelimeyi ONAY SAYMA; cevap ile ne yapmak istediğini sor. Yeni video konusu istiyorsa arastir <konu>. "
                "Soru soruyorsa ya da sohbet ediyorsa komut boş, cevap alanına durumdan yararlanarak 1-2 cümle Türkçe "
                "cevap yaz. JSON döndür: {\"komut\":\"...\",\"arg\":\"...\",\"cevap\":\"...\"}"}]},
            "contents": [{"role": "user", "parts": [{"text": f"Botun durumu:\n{durum_ozeti(d)}\n\nKullanıcı mesajı: {metin}"}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
        }
        r = gemini_istek(model_sec("text"), govde)
        yazi = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
        c = json.loads(re.search(r"\{.*\}", yazi, re.S).group(0))
        k = str(c.get("komut") or "").lower().strip().replace("ı", "i").replace("ş", "s").replace("ç", "c").replace("ü", "u").replace("ö", "o").replace("ğ", "g").replace("i̇", "i")
        k = k.split()[0] if k.split() else ""
        return {"komut": k, "arg": c.get("arg") or "", "cevap": c.get("cevap") or ""}
    except Exception as e:
        print("niyet anlasilamadi:", e)
        return {"komut": "", "cevap": "Ne yapmak istediğini tam anlayamadım. " + durum_ozeti(d) + "\nKomutlar için: yardim"}


STADYUM_DURUM = os.path.join(KOK, "stadyum_durum.json")


def stadyum_onay():
    try:
        s = json.load(open(STADYUM_DURUM, encoding="utf-8"))
        return s.get("onay") or s.get("seri_onay")
    except Exception:
        return None


def seri_adimi(d, simdi):
    """Gunluk seri: 11:30'dan sonra gunun videosunu hazirlatir, yayin saatinde yukletir.
    True donerse bugunku yayin 3B seriyle yapildi/yapiliyor demektir (eski tarz video uretilmez)."""
    try:
        with open(STADYUM_DURUM, encoding="utf-8") as f:
            s = json.load(f)
    except Exception:
        s = {}
    gun, saat = simdi.strftime("%Y-%m-%d"), d["saat"]
    if not d["aktif"]:
        return False
    if s.get("yayin_gun") == gun and d["son_yayin"] != gun:
        d["son_yayin"] = gun  # kullanici erken onayladi
    if d["son_yayin"] == gun:
        return True
    o = s.get("seri_onay") or {}
    dk = simdi.hour * 60 + simdi.minute
    if o.get("gun") == gun:
        if simdi.hour >= saat:
            d["son_yayin"] = gun
            d["bekleyen_yayin"] = False
            if o.get("bekle"):
                mesaj("Bugunku video kontrolde takildigi icin YUKLENMEDI, kararini bekliyor:\n- " + "\n- ".join(o["bekle"]) + "\n\nozel onayla / ozel sil")
            elif d.get("taslak_mod"):
                mesaj("Bugunku seri videosu onayini bekliyor: ozel onayla / ozel sil")
            else:
                stadyum_baslat("yukle", "seri_onay")
        return True
    if s.get("seri_sil") == gun:
        return True  # kullanici bugunku videoyu istemedi
    if s.get("kalite_blok") == gun:
        d["bekleyen_yayin"] = False
        return True
    if s.get("seri_bos") == gun:
        return False  # 3B yapilamadi: yayin saatinde eski tarz video
    if s.get("seri_basla") == gun:
        # Tamamlanmamış render, kalite denetimini atlayan ikinci bir yayına dönüşmesin.
        return True
    if dk >= 690 and dk <= (saat + 1) * 60 and dk < 22 * 60:
        s["seri_basla"] = gun
        with open(STADYUM_DURUM, "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=1)
        stadyum_baslat("yap", f"seri:oto:{gun}")
        return True
    return dk < 690


def ek_sil(dil=""):
    with open(STADYUM_DURUM, encoding="utf-8") as f:
        s = json.load(f)
    if dil in ("en", "ar"):
        s[dil + "_onay"] = None
    else:
        s["ek_onay"] = None
        s["planli"] = [p for p in s.get("planli") or [] if p.get("islem") == "dublaj"]
    with open(STADYUM_DURUM, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
    mesaj("Ek video silindi, yuklenmeyecek.")


def stadyum_baslat(islem, konu):
    """3B video isini ayri GitHub isi olarak baslatir (uzun surdugu icin bu kosuyu bekletmez)."""
    if islem == "yukle" and not konu and not stadyum_onay():
        mesaj("Onay bekleyen 3B video yok. Yenisi icin: ozel")
        return
    r = _gh("POST", "/actions/workflows/stadyum.yml/dispatches",
            json={"ref": "main", "inputs": {"islem": islem, "konu": konu[:300]}})
    if r.status_code not in (200, 204):
        mesaj(f"3B video baslatilamadi ({r.status_code}). Biraz sonra yeniden yaz.")
        print("stadyum:", r.status_code, r.text[:300])
    elif islem == "dublaj":
        print("dublaj isi basladi")
    elif islem == "ornek":
        print("Özel önizleme üretimi başlatıldı.")
    elif islem == "fikir":
        mesaj("Yukselen konulara bakiyorum, liste birkac dakikaya gelir.")
    elif islem == "hazir":
        mesaj("Ek video seslendirilip hazirlaniyor, taslak buraya gelecek.")
    elif konu.startswith("seri:"):
        mesaj("Bugunun seri videosu hazirlaniyor. Taslak 30-60 dakika icinde buraya gelir.")
    elif islem == "yukle":
        mesaj("3B video YouTube'a yukleniyor, linki birazdan gelir.")
    else:
        mesaj("3B video hazirlaniyor" + (f": {konu[:120]}" if konu else ", konuyu forumlardan buluyorum") +
              ". 30-45 dakika surer, bitince taslak buraya gelir.")


def stadyum_bekleyen():
    """Kota yuzunden bekleyen 3B video varsa zamani gelince kendiliginden yeniden baslatir."""
    try:
        with open(STADYUM_DURUM, encoding="utf-8") as f:
            s = json.load(f)
    except Exception:
        return
    simdi = tr_simdi().strftime("%Y-%m-%d %H")
    for yuva in ("ek_onay", "ek2_onay", "en_onay", "ar_onay"):
        ek = s.get(yuva) or {}
        if ek.get("gun_saat") and not ek.get("basladi") and not ek.get("bekle") and simdi >= ek["gun_saat"] and simdi[:10] == ek["gun_saat"][:10]:
            ek["basladi"] = True
            with open(STADYUM_DURUM, "w", encoding="utf-8") as f:
                json.dump(s, f, ensure_ascii=False, indent=1)
            stadyum_baslat("yukle", yuva)
            return
    for p in list(s.get("planli") or []):
        if p.get("islem") == "dublaj" and 18 <= tr_simdi().hour <= 21:
            continue  # yayin saatlerinde araya is girmesin
        if time.time() >= float(p.get("sonra", 0)):
            s["planli"].remove(p)
            with open(STADYUM_DURUM, "w", encoding="utf-8") as f:
                json.dump(s, f, ensure_ascii=False, indent=1)
            stadyum_baslat(p["islem"], p["konu"])
            return
    b = s.get("bekleyen")
    if not b or b.get("basladi") or time.time() < float(b.get("sonra", 0)):
        return
    b["basladi"] = True
    with open(STADYUM_DURUM, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
    stadyum_baslat("yap", b.get("konu") or "")


def stadyum_sil():
    try:
        s = json.load(open(STADYUM_DURUM, encoding="utf-8"))
    except Exception:
        s = {}
    if s.get("onay") or s.get("bekleyen"):
        s["onay"] = None
    elif s.get("seri_onay"):
        s["seri_sil"] = s["seri_onay"].get("gun")
        s["seri_onay"] = None
    s.pop("bekleyen", None)
    with open(STADYUM_DURUM, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
    mesaj("3B taslak silindi, YouTube'a yuklenmeyecek.")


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
        if not m:
            continue
        chat = str(m["chat"]["id"])
        fid = None
        if m.get("photo"):
            fid = m["photo"][-1]["file_id"]
        elif (m.get("document") or {}).get("mime_type", "").startswith("image/"):
            fid = m["document"]["file_id"]
        vid = None
        if m.get("video"):
            vid = m["video"]["file_id"]
        elif (m.get("document") or {}).get("mime_type", "").startswith("video/"):
            vid = m["document"]["file_id"]
        if vid and TG_CHAT and chat == TG_CHAT:
            not_ = (m.get("caption") or "").strip() or "Oyundan bir an"
            d["kuyruk"].append({"tur": "klip", "not": not_, "video": vid})
            mesaj("Klip alindi, video taslagi hazirlaniyor. Ne oldugunu kisaca yazarsan (videonun altina not) daha iyi anlatirim.")
            continue
        if fid and TG_CHAT and chat == TG_CHAT:
            not_ = (m.get("caption") or "").strip()
            if d.get("arastirma_kuyruk") and (not not_ or len(not_.split()) <= 3):
                # arastirma videosu icin kart resmi: kaybolmasin, sonra kullanilacak
                d.setdefault("kart_resimleri", []).append([fid, not_])
                mesaj("Kart resmi kaydedildi, video hazirlanirken kullanilacak.")
                continue
            d["kuyruk"].append({"tur": "ekran", "not": not_ or "Oyundan bir ekran görüntüsü", "resim": fid})
            mesaj("Ekran goruntusu alindi. Video taslagi hazirlanip onayina gonderilecek.\n"
                  "Ipucu: resmi atarken altina kisa bir not yazarsan (ornek: 'Kerimoglu 87 paketten cikti') video daha iyi olur.")
            continue
        if "text" not in m:
            continue
        metin = m["text"].strip()
        if not TG_CHAT:
            mesaj(f"Merhaba! Senin sohbet numaran: {chat}\n\nBu numarayi GitHub'a TELEGRAM_CHAT_ID adiyla gizli anahtar olarak ekle.", chat)
            continue
        if chat != TG_CHAT:
            continue  # yabancilara cevap verme
        alt = metin.lower().replace("/", "").replace("ı", "i").replace("ş", "s").replace("ç", "c").replace("ü", "u").replace("ö", "o").replace("ğ", "g").replace("i̇", "i")
        ilk = alt.split()[0] if alt.split() else ""
        if ilk not in BILINEN_KOMUTLAR:
            cevap = niyet_anla(metin, d)
            if cevap.get("komut") and cevap["komut"] in BILINEN_KOMUTLAR and cevap["komut"] != "durum":
                metin = (cevap["komut"] + " " + (cevap.get("arg") or "")).strip()
                alt = metin.lower().replace("ı", "i").replace("ş", "s").replace("ç", "c").replace("ü", "u").replace("ö", "o").replace("ğ", "g").replace("i̇", "i")
            else:
                mesaj(cevap.get("cevap") or durum_ozeti(d))
                continue
        kelime = alt.split()[0] if alt.split() else ""
        geri = metin.split(None, 1)[1].strip() if len(metin.split(None, 1)) > 1 else ""
        if kelime in ("start", "yardim", "help", "komutlar"):
            mesaj(YARDIM)
        elif kelime == "deneme":
            isler.append("deneme")
        elif kelime == "tanitim":
            if not any(k.get("tur") == "tanitim" for k in d["kuyruk"]):
                d["kuyruk"].append({"tur": "tanitim"})
            mesaj("futjeton.net tanitim videosu hazirlanacak, taslak olarak buraya gelecek.")
        elif kelime == "ek":
            if "onay" in alt:
                stadyum_baslat("yukle", "ek_onay")
            else:
                ek_sil((alt.split() or [""])[-1])
        elif kelime in ("program", "kontrol", "performans"):
            try:
                from stadyum import tgbilgi
                with open(STADYUM_DURUM, encoding="utf-8") as fh:
                    sd = json.load(fh)
                yanit = tgbilgi.yanit(kelime, d, sd, tr_simdi())
            except Exception as hata:
                print("Telegram rapor hatası", type(hata).__name__)
                yanit = "Rapor şu anda okunamadı. Yayın planı değişmedi."
            mesaj(yanit, gizli=True)
        elif kelime == "ornek":
            stadyum_baslat("ornek", "karar-ikiye-bir")
        elif kelime == "fikir":
            stadyum_baslat("fikir", "")
        elif kelime == "ozel":
            alt2 = alt.split(None, 1)[1].strip() if len(alt.split(None, 1)) > 1 else ""
            if alt2 in ("onayla", "onay", "evet", "yukle"):
                stadyum_baslat("yukle", "")
            elif alt2 in ("sil", "reddet", "iptal", "hayir"):
                stadyum_sil()
            else:
                stadyum_baslat("yap", geri)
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
        elif kelime in ("maskot", "stil", "ritim", "balon"):
            va = d.setdefault("video_ayar", {})
            arg = geri.lower().replace("ı", "i").replace("ç", "c").replace("ş", "s").replace("ğ", "g").replace("ü", "u").replace("ö", "o")
            if kelime == "balon":
                if not geri:
                    mesaj("Ornek: balon WALKOUT GELDİ (en fazla 4-5 kelime)")
                else:
                    va["balon"] = tr_upper(geri)[:28]
                    mesaj(f"Tamam, Jeton bir sonraki videoda \"{va['balon']}\" diyecek.")
            elif kelime == "stil":
                st = "cizgi" if "ciz" in arg or "tahta" in arg else "normal" if "normal" in arg or "klasik" in arg else "karisik" if "kar" in arg else ""
                if not st:
                    mesaj("Ornek: stil cizgi / stil normal / stil karisik")
                else:
                    va["stil"] = st
                    mesaj({"cizgi": "Videolar tahta (cizgi animasyon) tarzinda olacak.",
                           "normal": "Videolar normal stadyum tarzinda olacak.",
                           "karisik": "Videolar karisik: yaklasik ucte biri tahta tarzinda."}[st])
            else:
                ac = not any(k in arg for k in ("kapa", "kapat", "kaldir", "istemiyorum", "yok"))
                va[kelime] = ac
                mesaj(("Maskot Jeton " if kelime == "maskot" else "Arka plan ritmi ") + ("acik." if ac else "kapali."))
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
        elif kelime == "taslak":
            ac = geri.strip().lower() not in ("kapat", "kapali", "hayir", "off")
            d["taslak_mod"] = ac
            mesaj("Taslak modu ACIK: her video once buraya gelecek, 'onayla' dersen YouTube'a yuklenecek."
                  if ac else "Taslak modu KAPALI: gunluk videolar dogrudan YouTube'a yuklenecek.")
        elif kelime in ("onayla", "onay", "evet"):
            if not d.get("onay") and stadyum_onay():
                stadyum_baslat("yukle", "")
            elif not d.get("onay"):
                mesaj("Onay bekleyen video yok.")
            else:
                isler.append("onayla")
        elif kelime in ("yenile", "tekrar"):
            if d.get("son_arastirma"):
                d["onay"] = None
                d["arastirma_kuyruk"].insert(0, d["son_arastirma"])
                mesaj("Son video bastan hazirlanacak. Kart resimlerini hatirliyorum, tekrar istemem.")
            else:
                mesaj("Yeniden yapilacak video yok.")
        elif kelime in ("reddet", "iptal", "hayir"):
            d["onay"] = None
            mesaj("Taslak silindi, YouTube'a yuklenmeyecek.")
        elif kelime == "sil":
            d["kuyruk"] = []
            mesaj("Bekleyen notlar silindi.")
        elif kelime == "durum":
            mesaj(durum_ozeti(d))
            continue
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
    """Uygun modelleri tercih sirasina gore liste olarak dondurur (ilki yogunsa digerine gecilir)."""
    zorla = os.environ.get("GEMINI_TTS_MODEL" if tur == "tts" else "GEMINI_TEXT_MODEL")
    if zorla:
        return [zorla]
    ms = gemini_modeller()
    if tur == "tts":
        aday = [m for m in ms if "tts" in m]
        aday.sort(key=lambda m: ("flash" in m, "preview" not in m, _surum(m)), reverse=True)
    else:
        aday = [m for m in ms if m.startswith("gemini-") and ("flash" in m or "pro" in m) and not any(
            x in m for x in ("tts", "image", "live", "audio", "thinking", "exp", "embedding", "computer"))]
        # once kararli flash, sonra lite, en son pro (pahali)
        aday.sort(key=lambda m: ("flash" in m and "lite" not in m, "flash" in m, "preview" not in m, _surum(m)),
                  reverse=True)
    if not aday:
        raise RuntimeError(f"Uygun Gemini modeli bulunamadi ({tur}).")
    if tur == "tts":
        return aday[:4]
    # kota dolarsa diye: en iyi 3 flash + en iyi 2 lite (lite'in gunluk kotasi daha genis) + 1 pro
    flash = [m for m in aday if "flash" in m and "lite" not in m][:3]
    lite = [m for m in aday if "lite" in m][:2]
    pro = [m for m in aday if "pro" in m][:1]
    return (flash + lite + pro) or aday[:4]


SON_MODEL = ""


def gemini_istek(modeller, govde, acele=0):
    """govde sozluk ya da model adini alip sozluk donduren fonksiyon olabilir"""
    if isinstance(modeller, str):
        modeller = [modeller]
    global SON_MODEL
    son = ""
    bitis = time.time() + acele if acele else 0   # acele: denetim isleri; yogun modelde bekleme, siradakine gec, sure dolunca birak
    for model in modeller:
        if bitis and time.time() > bitis:
            break
        for deneme in range(1 if acele else 3):
            try:
                r = requests.post(f"{GAPI}/models/{model}:generateContent", json=govde(model) if callable(govde) else govde,
                                  headers={"x-goog-api-key": GEMINI_KEY}, timeout=70 if acele else 150)
            except requests.exceptions.RequestException as e:
                son = f"{model}: baglanti sorunu ({e.__class__.__name__})"
                print(son)
                time.sleep(10)
                break  # zaman asiminda ayni modeli bekleme, siradakine gec
            if r.status_code == 200:
                print("Gemini modeli:", model)
                SON_MODEL = model
                return r.json()
            son = f"{model}: {r.status_code} {r.text[:160]}"
            print(son)
            if r.status_code in (500, 503):
                time.sleep(1 if acele else 15 * (deneme + 1))
                continue
            if r.status_code in (404, 400) and ("not found" in r.text.lower() or "no longer available" in r.text.lower()):
                break
            if r.status_code == 429:
                try:  # hangi kota doldu, kayda yaz
                    for det in r.json()["error"].get("details", []):
                        for v in det.get("violations", []):
                            print("  kota:", v.get("quotaId"), v.get("quotaValue"), v.get("quotaMetric"))
                        if det.get("retryDelay"):
                            print("  tekrar:", det["retryDelay"])
                except Exception:
                    print("  ", r.text[160:600].replace("\n", " "))
                bek = re.search(r'"retryDelay":\s*"(\d+)', r.text)
                if callable(govde) and "PerDay" not in r.text and bek and int(bek.group(1)) <= 65 and deneme < 2:
                    time.sleep(int(bek.group(1)) + 2)   # yalniz dakikalik sinir: ayni sesle devam etmek icin bekle
                    continue
                time.sleep(3)
                break  # bu modelin kotasi dolu, beklemeden siradakini dene
            raise RuntimeError(f"Gemini hatasi {r.status_code}: {r.text[:300]}")
    raise RuntimeError("GEMINI_YOGUN: Gemini su an yogun ya da kota dolu. Is sirada bekletiliyor, "
                       f"bir sonraki calismada tekrar denenecek. ({son[:150]})")


METIN_TALIMAT = """Sen "FUT10" adlı Türkçe YouTube Shorts kanalının metin yazarısın. Kanal EA SPORTS FC 27 ve
Ultimate Team hakkında: oyun teknikleri, taktikler, dizilişler, Ultimate modu ipuçları, güncel haberler.

DİL KURALLARI (çok önemli):
- Kusursuz, doğal ve akıcı Türkçe yaz. Türkçe yazım kurallarına (TDK) uy.
- Türkçe karakterleri MUTLAKA doğru kullan: ç, ğ, ı, İ, ö, ş, ü. Asla "yapiyorsun", "hatayi" gibi karaktersiz yazma.
- Devrik, çeviri kokan cümle kurma. Bir Türk oyuncunun gerçekten konuştuğu gibi yaz.
- JARGON KULLANMA: "jockey", "contain", "skill move", "finesse", "trivela", "meta" gibi teknik/İngilizce terimleri ne konuşmada
  ne başlıkta ne görsel yazılarında kullan. Bunun yerine hareketi herkesin anlayacağı sade Türkçeyle anlat.
  Örnek: "jockey kullan" DEME -> "L2'ye basılı tut, oyuncun rakibe dalmadan geri geri yürüsün ve önünde kalsın" DE.
  Bölüm başlıkları da sade olsun: "JOCKEY" değil "RAKİBİN ÖNÜNDE KAL" gibi.
- Oyunun mod adlarını (Ultimate Team, SBC) gerekirse kullanabilirsin ama ilk geçtiği yerde ne olduğunu kısaca söyle.
- OYUNCU DİLİ: Türk FC oyuncularının gerçekten kullandığı kelimeleri kullan; ne ham İngilizce jargon ne de kitap Türkçesi.
  Doğru kullanım sözlüğü (solda oyuncuların dediği):
   kart, reyting, kadro, diziliş, kimya, paket, paket açılışı, coin, transfer piyasası, yem kart (SBC'de harcanan ucuz kart),
   SBC (ilk geçtiğinde "kadro kurma görevi"), haftanın takımı (TOTW), ikon (ICON), hero kartı, promo, evrim (Evolutions),
   oyun stili (PlayStyle), Rivals, Champions / hafta sonu ligi, Squad Battles, ödül, görev,
   plase şut, sert şut, düşük şut, ara pas, havadan ara pas, yerden orta, havadan orta, çalım / yetenek hareketi,
   pres, takım arkadaşıyla pres, savunmada geri çekilme, kontra atak, kanat bindirmesi, ofsayt taktiği,
   hız, şut, pas, top sürme, defans, fizik (6 ana stat).
  YANLIŞ örnekler: "konteyn", "skill move", "finesse shot", "squad building challenge", "takım kimyası skoru",
  "oyuncu değerlendirmesi" (reyting de), "para" (coin de), "kart paketi satın alma" (paket aç de).
- Oyuncunun kafasında soru bırakma: bir şeyden bahsediyorsan nerede bulunacağını söyle
  (örnek: "SBC menüsünde", "Ödüller sekmesinde", "transfer piyasasında").
- Konuşmada "TOTW" yerine "haftanın takımı" de. Oyunun adını konuşmada "FC yirmi yedi" diye yaz; her cümlede tekrar etme, bir kere yeter.
- Kısaltmaları ve İngilizce kelimeleri seslendirme doğru okusun diye gerektiğinde Türkçe okunuşa yakın yaz.
- Sayıları rakamla değil yazıyla yaz (örnek: "üç hata", "doksan bir reyting").
- COIN FİYATLARI: Notta "58 bin coin (58K)" gibi yazar. Konuşmada bin cinsinden söyle: "elli sekiz bin coin" ya da
  "elli sekiz K". ASLA rakamı bölme, "bin yedi yüz" gibi yanlış okuma yapma; sayıyı nottakinden değiştirme.
  Görsellerde fiyatı "58K" biçiminde yaz. Toplam/karşılaştırma yapacaksan nottaki sayılarla doğru hesapla
  (örnek: 37K + 154K = 191K). Emin değilsen hesap yapma.

İÇERİK KURALLARI:
- PROFESYONEL bir spor/oyun spikeri gibi konuş: net, bilgili, güven veren. Laubali hitap YOK ("kanka", "arkadaşlar",
  "dostlar", "yaa", "abi" gibi). Abartılı ünlem, "inanılmaz!", "efsane!" gibi boş heyecan yok. Kısa ve dolu cümleler.
  Her cümle izleyiciye bilgi versin; dolgu cümlesi kurma. Kapanış çağrısı da sade olsun ("Yorumlarda yaz", "Takipte kal").
- TON: İzleyici kitlesi 25-30 yaş arası yetişkin oyuncular. Çocukça espri, maskot, karikatür dili YOK. Bir FC içerik
  üreticisi gibi konuş: oyunu bilen, net, öğretici. En fazla tek bir kuru, oyuncu kültürüne dayalı espri (yem kart,
  son dakika golü, script, delay gibi) yapılabilir; bilgiyi bozmasın.
- Toplam konuşma metni 95-135 kelime (yaklaşık 40-55 saniye).
- 4 ya da 5 bölüm: ilk bölüm güçlü bir kanca (ilk 2 saniyede merak uyandır), ortadakiler içerik, son bölüm kısa kapanış + yorum/takip çağrısı.
- Her videoda açılış ve kapanış cümleleri FARKLI olsun. Aşağıdaki son başlıklara benzeme.
- Uydurma bilgi verme. Emin olmadığın oyun içi rakamı (reyting, istatistik, tarih, fiyat) YAZMA.
  Reyting/istatistik sadece kullanıcının notunda varsa kullanılır.
- "haber" ve "arastirma" türlerinde sadece notta yazanlara dayan, üstüne bilgi ekleme.
- "klip" türünde kullanıcı oyundan gerçek bir video klip paylaştı (gol, yetenek hareketi, kurtarış, paket açılışı vb.).
  Ekranda klip oynarken sen yorumcu gibi anlat. Sadece notta yazanı anlat, klipte ne olduğunu UYDURMA. Not kısaysa
  genel ama doğru şeyler söyle. 3-4 bölüm, toplam 60-100 kelime. Teknik bir hareketse hangi tuşla yapıldığını söyle.
  Son bölümde izleyiciye soru sor ("Sen olsan ne yapardın?" gibi).
- "ekran" türünde kullanıcı oyundan bir ekran görüntüsü paylaştı (paket açılışı, kart, kadro vb.). Sadece notta yazanı
  anlat, görüntüde ne olduğunu uydurma. Heyecanlı bir paylaşım gibi konuş ve izleyicilere fikirlerini sor. 3-4 bölüm yeter.
- "arastirma" türünde notta verilen her oyuncu için ayrı bir bölüm yap ve görseli "oyuncu" olsun
  (ad, reyting, mevki ve varsa fiyat notta yazdığı gibi; fiyatı "fiyat" alanına koy, örnek "85K").
  Notta "Gelismeler" varsa bunları haber bülteni gibi anlat; görsel olarak "liste" ya da "buyuk" kullan.
  İlk bölüm (giriş) EN FAZLA 15 kelime olsun ve görseli "buyuk" olsun (oyuncu görseli değil); oyuncuları giriş
  bölümünde sayma. Her bölümün konuşması SADECE o bölümün görselindeki oyuncuyu anlatsın (görsel Van Dijk ise
  konuşma da Van Dijk). Oyuncu bölümünde fiyatı ve neden alınacağını söyle.
  Notta adı geçen HER oyuncu MUTLAKA kendi bölümünde "oyuncu" görseliyle yer alsın, hiçbirini atlama.
  Haberleri gerekirse birleştir ama oyuncu atlama. Toplam bölüm sayısı en fazla 7 olsun.
- "tahmin" türünde bunun bir TAHMİN olduğunu açıkça söyle, sızıntı/kesin bilgi gibi sunma.

GÖRSELLER: Her bölüm için bir görsel seç:
  {"tur":"buyuk","ust":"kısa üst yazı","metin":"1-3 kelimelik büyük yazı"}
  {"tur":"liste","maddeler":["en fazla 3 madde, her biri en fazla 5 kelime"]}
  {"tur":"oyuncu","ad":"OYUNCU ADI","reyting":"91","mevki":"STP","kart":"TOTW","fiyat":"85K","statlar":[["HIZ","88"],["ŞUT","70"],["PAS","80"],["TOP","84"],["DEF","90"],["FİZ","85"]]}  (SADECE notta veri varsa; olmayan alanı boş bırak; "ad" notta yazdığı gibi olsun)
  {"tur":"kumanda","tuslar":["L2"],"eylem":"BASILI TUT"}  (kol üzerinde tuşu gösterir; tuslar şunlardan: L1,L2,R1,R2,SOL_ANALOG,SAG_ANALOG,KARE,UCGEN,DAIRE,CARPI,YON; en fazla 2 tuş; eylem en fazla 2 kelime: BASILI TUT / BAS / ÇEVİR / İKİ KERE BAS)
  {"tur":"kapanis","ozet":["en fazla 3 kısa kelime"]}
  Her bölüme ayrıca "sahne" alanı ekle: arkada oynayacak GERÇEK maç görüntüsünün türü. Konuşmada anlatılan hareketle
  BİREBİR aynı olsun (korner anlatılıyorsa korner, kaleci anlatılıyorsa kaleci, şut anlatılıyorsa sut):
  gol | sut | pas | dripling | kaleci | savunma | korner | serbest_vurus | penalti | taraftar | stadyum | sevinc | yok
  Tuş/menü/kadro/SBC/fiyat anlatılıyorsa ya da birebir uyan bir sahne yoksa "yok" yaz (o zaman arkada FC 27 görseli
  çıkar). Emin değilsen "yok" seç; alakasız görüntü göstermekten iyidir.
  Videonun arka planında gerçek FC 27 oyun görüntüleri olacak; çizim/animasyon saha görseli YOK. Durumu konuşmayla net
  anlat, ekranda "buyuk" (kısa vurucu yazı), "liste" (adımlar) ve "kumanda" (tuş) görselleriyle destekle.
  TEKNİK/KONTROL anlatan her bölümde (jockey, pas, şut, yetenek hareketi, savunma tuşları vb.) görsel MUTLAKA "kumanda" olsun
  ve konuşmada tuşu PlayStation kolundaki adıyla söyle (Türk oyuncular böyle konuşur): L1, L2, R1, R2, Kare, Üçgen, Daire,
  Çarpı, sol analog, sağ analog, yön tuşları. Xbox adı SÖYLEME. Örnek: "L2'yi basılı tut, sol analogla rakibin önünde kal."
  Sadece terim söyleyip geçme. Her teknik için mantık sırası şu olsun: HANGİ DURUMDA kullanılır -> HANGİ TUŞA NASIL basılır
  -> NE OLUR / neden işe yarar. Genel geçer, boş tavsiye verme ("iyi oyna", "dikkatli ol" gibi). Her ipucu oyunda hemen
  denenebilecek somut bir şey olsun ve ipuçları birbiriyle mantıklı bir sıra izlesin.
  VARSAYILAN TUŞLAR (sadece bunları kullan, emin olmadığın tuşu söyleme):
   oyuncuyu yönlendirme = sol analog | rakibe dalmadan önünde kalma (geri geri savunma) = L2 basılı | koşu = R2 | kısa pas = Çarpı | ara pas = Üçgen | şut = Daire |
   orta = Kare | takım arkadaşıyla baskı = R1 basılı | savunmada pozisyon alma = Çarpı basılı | ayakta müdahale = Daire |
   kayarak müdahale = Kare | oyuncu değiştirme = L1 | yetenek hareketleri = sağ analog | taktik değişikliği = yön tuşları
  İlk bölüm genelde "buyuk", son bölüm "kapanis" olsun. Görsellerdeki yazılar da doğru Türkçe karakterli olsun.
- Bölüm etiketi (etiket) kısa olsun: örnek "İPUCU 1/3", "HABER", "TAHMİN", "SIRA SENDE".
- Bölüm başlığı (baslik) en fazla 18 karakter.

TARİH: Başlıkta ya da içerikte "bu hafta", "haftalık", "bugün" gibi zaman ifadesi geçiyorsa yanına isteğin başında
verilen tarih aralığını yaz. Örnek başlık: "Bu Hafta UT'de Neler Var? (7-13 Aralık)". Açıklamaya da tarihi ekle.

BAŞLIK VE KAPAK (çok önemli, izlenmeyi bunlar belirler):
- Başlık kısa ve vurucu olsun (en fazla 60 karakter). En ilgi çekici bilgiyi BAŞA koy: sayı, oyuncu adı, fiyat ya da sonuç.
  İyi örnekler: "92 HENRY GELDİ! Bu Hafta UT'de Neler Var? (7-13 Aralık)", "37K'ya 88 Rosicky: Alınır mı?",
  "Bu Hatayı Yapan Herkes Gol Yiyor", "100K Altı En İyi 5 Sağ Bek".
  Başlıkta en fazla 1-2 kelime BÜYÜK HARF olsun, gerisi normal. Yalan ya da abartı vaat etme ("bedava 1 milyon" gibi),
  videoda olmayan bir şeyi başlığa yazma.
- "kapak" alanı videonun ilk karesi ve küçük resmidir; telefonda ekranı kaydıran biri yarım saniyede anlamalı:
  ust: 1-3 kelimelik küçük üst yazı (örnek: "BU HAFTA UT'DE", "SBC ANALİZİ", "SAVUNMA DERSİ")
  ana: 1-3 kelimelik dev yazı, en çarpıcı şey (örnek: "HENRY GELDİ", "ALINIR MI?", "GOL YEME!")
  vurgu: en fazla 6 karakter, kocaman rozet (örnek: "92", "37K", "5 BEK", "3 HATA") — yoksa boş bırak
  Kapak yazıları büyük harf ve doğru Türkçe karakterli olsun.

Sadece şu JSON'u döndür:
{"baslik":"YouTube başlığı, en fazla 60 karakter, en çarpıcı bilgi başta",
 "kapak":{"ust":"...","ana":"...","vurgu":"..."},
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
- Oyuncu kartlari icin: oyuncu adi, kart turu (ornek: TOTW, Gold, Hero), genel reyting, mevki, varsa yaklasik fiyat (PS/Xbox)
  ve kaynakta yaziyorsa 6 ana istatistik (HIZ, SUT, PAS, TOP, DEF, FIZ) -> "statlar": [["HIZ","88"], ...].
- En fazla 5 oyuncu.
- Konu oyuncu listesi degil de gelisme/haber ise (ornek: "bu hafta UT'de neler oldu", yeni promo, SBC, etkinlik),
  "haberler" listesine en fazla 4 kisa madde yaz; her madde tarihli ve kaynakta gecen bir gelisme olsun.
  O gelismelerde one cikan kartlar varsa "oyuncular" listesine de ekle.
- Bilgi bulamazsan "bulunamadi": true dondur.

Sadece su JSON'u yaz, baska hicbir sey yazma:
{{"ozet":"bulduklarinin 2-3 cumlelik Turkce ozeti","bulunamadi":false,
 "haberler":["kisa Turkce madde", "..."],
 "oyuncular":[{{"ad":"...","kart":"...","reyting":"...","mevki":"...","fiyat":"...","statlar":[],"not":"kisa aciklama"}}]}}"""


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


def kart_kirp(yol, ad="", adaylar=None):
    """Ekran goruntusunden sadece oyuncu kartini keser (Gemini ile kartin yerini bulur)."""
    try:
        im = Image.open(yol).convert("RGB")
        kucuk = im.copy()
        kucuk.thumbnail((1024, 1024))
        buf = io.BytesIO()
        kucuk.save(buf, "JPEG", quality=85)
        govde = {
            "contents": [{"role": "user", "parts": [
                {"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}},
                {"text": "Bu ekran goruntusunde futbol oyuncu karti (Ultimate Team karti) var" +
                         (f" ({ad})" if ad else "") +
                         (". Kart su oyunculardan birine ait: " + ", ".join(adaylar) +
                          ". Kartin UZERINDE YAZAN isme ve sayfanin basligindaki isme bakarak hangisi oldugunu bul. "
                          "Sayfa basliginda oyuncunun tam/resmi adi yazabilir (ornek: 'Vinicius Jose de Oliveira Junior' = "
                          "'Vini Jr.', 'Maria Francesca Caldentey Oliver' = 'Mariona'); reyting ve mevki de ipucudur. "
                          "'ad' alanina listedeki ismi aynen yaz; emin degilsen bos birak" if adaylar else "") +
                         ". Sadece kartin kendisini kapsayan kutuyu ver: kartin "
                         "kenarlari dahil, yazilar/menuler/arka plan haric. Kartin uzerinde yazan oyuncu adini da ver. "
                         "JSON: {\"box_2d\":[ymin,xmin,ymax,xmax],\"ad\":\"...\"} (0-1000 olcekli). "
                         "Kart yoksa {\"box_2d\":null}."}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0},
        }
        r = gemini_istek(model_sec("text"), govde)
        yazi = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
        cevap = json.loads(re.search(r"\{.*\}", yazi, re.S).group(0))
        kutu = cevap.get("box_2d")
        bulunan = str(cevap.get("ad") or "")
        if not kutu or len(kutu) != 4:
            return bulunan
        y0, x0, y1, x1 = [int(v) for v in kutu]
        w, h = im.size
        pay = 0.015
        x0, x1 = max(0, (x0 / 1000 - pay) * w), min(w, (x1 / 1000 + pay) * w)
        y0, y1 = max(0, (y0 / 1000 - pay) * h), min(h, (y1 / 1000 + pay) * h)
        if (x1 - x0) >= w * 0.12 and (y1 - y0) >= h * 0.08:
            im.crop((int(x0), int(y0), int(x1), int(y1))).save(yol, "JPEG", quality=95)
            print("kart kirpildi:", ad, bulunan, (int(x0), int(y0), int(x1), int(y1)))
        return bulunan
    except Exception as e:
        print("kart kirpilamadi:", e)
        return ""


def fiyat_sade(metin):
    """'57.600 coin' -> '58 bin coin (58K)'. Seslendirme ve hesap karismasin."""
    def cevir(m):
        n = int(re.sub(r"[.,\s]", "", m.group(1)))
        if n < 1000:
            return m.group(0)
        if n >= 1_000_000:
            mn = math.ceil(n / 100_000) / 10
            yazi = f"{mn:g}".replace(".", ",")
            return f"{yazi} milyon coin ({mn:g}M)"
        k = math.ceil(n / 1000)
        return f"{k} bin coin ({k}K)"
    return re.sub(r"(\d{1,3}(?:[.,\s]\d{3})+|\d{4,})\s*coin", cevir, metin)


DUZELTME_TALIMAT = """Sen titiz bir Türkçe editörsün. Sana bir YouTube Shorts metni JSON olarak verilecek.
Görevin: baslik, aciklama, her bölümün etiket, baslik ve metin alanlarını ve görsellerdeki yazıları düzeltmek.
- TDK yazım kuralları, Türkçe karakterler (ç ğ ı İ ö ş ü), noktalama, ek yazımı (de/da, ki, mi ayrı yazımı), büyük-küçük harf.
- Çeviri kokan, devrik ya da yapay duran cümleleri bir Türk spikerin doğal konuşmasına çevir. Laubali ifade kalmasın.
- Tekrar eden kelime ve cümleleri azalt. Her cümle kısa, net ve anlaşılır olsun.
- Anlamı, oyuncu adlarını, sayıları, fiyatları, tarihleri ve tuş adlarını ASLA değiştirme. Bilgi ekleme, bilgi çıkarma.
- JSON yapısını ve alan adlarını aynen koru (gorsel içindeki tur, senaryo, tuslar gibi teknik alanlara dokunma).
Sadece düzeltilmiş JSON'u döndür."""


def turkce_duzelt(veri):
    """Ikinci gozle Turkce kontrol: yazim, dogallik. Hata olursa orijinali dondurur."""
    try:
        govde = {
            "systemInstruction": {"parts": [{"text": DUZELTME_TALIMAT}]},
            "contents": [{"role": "user", "parts": [{"text": json.dumps(veri, ensure_ascii=False)}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
        }
        r = gemini_istek(model_sec("text"), govde)
        yazi = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"]).strip().strip("`")
        if yazi.startswith("json"):
            yazi = yazi[4:]
        yeni = json.loads(yazi)
        eski_b, yeni_b = veri.get("bolumler", []), yeni.get("bolumler", [])
        if len(eski_b) != len(yeni_b) or not turkce_mi(yeni):
            return veri
        for e, y in zip(eski_b, yeni_b):
            # teknik gorsel alanlari koru, sadece yazilari al
            eg, yg = e.get("gorsel") or {}, y.get("gorsel") or {}
            for k in ("metin", "ust", "maddeler", "ozet", "yazi", "eylem"):
                if k in yg and k in eg and type(yg[k]) == type(eg[k]):
                    eg[k] = yg[k]
            for k in ("etiket", "baslik", "metin"):
                if isinstance(y.get(k), str) and y[k].strip():
                    e[k] = y[k]
        for k in ("baslik", "aciklama"):
            if isinstance(yeni.get(k), str) and yeni[k].strip():
                veri[k] = yeni[k]
        print("Turkce duzeltme uygulandi.")
    except Exception as e:
        print("Turkce duzeltme atlandi:", e)
    return veri


def metin_uret(is_):
    d_gecmis = is_.get("gecmis", [])[-8:]
    bugun = tr_simdi()
    pzt = bugun - datetime.timedelta(days=bugun.weekday())
    paz = pzt + datetime.timedelta(days=6)
    AY = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
    aralik = (f"{pzt.day}-{paz.day} {AY[paz.month - 1]}" if pzt.month == paz.month
              else f"{pzt.day} {AY[pzt.month - 1]} - {paz.day} {AY[paz.month - 1]}")
    istek = f"Bugün: {bugun.day} {AY[bugun.month - 1]} {bugun.year}. Bu haftanın tarih aralığı: {aralik}.\n" \
            f"Video türü: {is_['tur']}\nKonu / not: {is_['not']}\n\nSon videoların başlıkları: {d_gecmis}\nBu videolardan FARKLI ol: aynı ipucunu, aynı tuşu, aynı kalıp cümleyi ya da aynı açılışı tekrar etme. Konu benzer görünse bile yeni ve farklı bir bilgi ver; izleyici 'bunu zaten izledim' dememeli.\n\nMetni doğru Türkçe karakterlerle yaz."
    govde = {
        "systemInstruction": {"parts": [{"text": METIN_TALIMAT}]},
        "contents": [{"role": "user", "parts": [{"text": istek}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.95},
    }
    model = model_sec("text")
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
            veri = turkce_duzelt(veri)
            # cesitlilik: videolarin yaklasik ucte biri cizgi (kara tahta / tebesir) tarzinda
            st = VIDEO_AYAR.get("stil", "karisik")
            veri.setdefault("stil", st if st in ("cizgi", "normal") else ("cizgi" if random.random() < 0.35 else "normal"))
            if VIDEO_AYAR.get("balon"):
                veri["maskot_balon"] = VIDEO_AYAR["balon"]
                VIDEO_AYAR["_balon_kullanildi"] = True
            return veri
        print("Metin Türkçe karakter kontrolünden geçmedi, yeniden yazdırılıyor...")
    assert veri and veri.get("bolumler"), "Metin üretilemedi"
    return veri


OKUNUS = [
    (r"\b[Ff]utjeton\.net\b", "futjeton nokta net"), (r"\b[Bb]oosting\b", "busting"), (r"\b[Bb]oost\b", "bust"), (r"\bWL\b", "Vikend Lig"), (r"\b[Ww]eekend [Ll]eague\b", "Vikend Lig"),
    (r"\bEA SPORTS FC\b", "İ Ey Spor Ef Si"), (r"\bEA FC\b", "İ Ey Ef Si"), (r"\bEA\b", "İ Ey"),
    (r"\bFC\b", "Ef Si"), (r"\bFUT10\b", "Fut On"), (r"\bFut10\b", "Fut On"),
    (r"\bUltimate Team\b", "Altimeyt Tim"), (r"\bUT\b", "Yu Ti"), (r"\bSBC\b", "Es Bi Si"),
    (r"\bTOTW\b", "haftanın takımı"), (r"\bICON\b", "ikon"), (r"\b[Jj]ockey\b", "cokey"),
    # Sadece Türkçe ses metni. Kol simgeleri ve altyazılarda R1, L1 vb. kalır.
    (r"(?i)\b([LR][12]) ve ([LR][12])['’]y?e (?=(?:birlikte )?basılı tut)", r"\1 ve \2 tuşlarını "),
    (r"(?i)\b([LR][12])['’]y?e (?=basılı tut)", r"\1 tuşunu "),
    (r"(?i)\bL\s?1\b", "le bir"), (r"(?i)\bL\s?2\b", "le iki"),
    (r"(?i)\bR\s?1\b", "re bir"), (r"(?i)\bR\s?2\b", "re iki"),
    (r"\bKKG\b", "Ka Ka Ge"), (r"\bPC\b", "Pi Si"),
    (r"\bLT\b", "El Ti"), (r"\bRT\b", "Ar Ti"), (r"\bLB\b", "El Bi"), (r"\bRB\b", "Ar Bi"),
]


def okunus_duzelt(metin):
    for a, b in OKUNUS:
        metin = re.sub(a, b, metin)
    return metin


def ham_ses(b, hiz=24000):
    """Gelen veri WAV kutusuysa yalniz ses parcasini alir. Yoksa basliktaki ve sondaki
    bilgi etiketleri cizirti olarak calar."""
    if b[:4] != b"RIFF" or b[8:12] != b"WAVE":
        return b[: len(b) // 2 * 2], hiz
    i = 12
    while i + 8 <= len(b):
        ad, boy = b[i:i + 4], struct.unpack("<I", b[i + 4:i + 8])[0]
        if ad == b"fmt ":
            hiz = struct.unpack("<I", b[i + 12:i + 16])[0]
        if ad == b"data":
            d = b[i + 8:i + 8 + boy]
            return d[: len(d) // 2 * 2], hiz
        i += 8 + boy + (boy & 1)
    return b[: len(b) // 2 * 2], hiz


def ses_uret(metin, ses_adi, dil="tr", tarz="", oncelik="", yalniz=False):
    """tarz: spikere nasil soyleyecegini anlatan not (sesli okunmaz)"""
    metin = okunus_duzelt(metin) if dil == "tr" else metin
    model = model_sec("tts")
    if oncelik in model:
        model = [oncelik] + ([] if yalniz else [m for m in model if m != oncelik])

    def govde(m):
        # 3.8 ve sonrasi: metin aynen okunur, tarif ayri alanda. Oncekiler: tarif metnin basinda.
        yeni = _surum(m) >= 3.5
        duz = re.sub(r"\s*<[a-z ]+>\s*", " ", metin).strip()
        if not tarz:
            p = {"text": duz}
        elif yeni:
            p = {"text": metin, "speech_metadata": {"style": tarz}}
        else:
            p = {"text": f"Say in a {tarz} way: " + re.sub(r"<([a-z ]+)>", lambda k: "[" + k.group(1) + "s]", metin)}
        return {"contents": [{"role": "user", "parts": [p]}],
                "generationConfig": {"responseModalities": ["AUDIO"],
                                     "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": ses_adi}}}}}
    r = gemini_istek(model, govde)
    parca = r["candidates"][0]["content"]["parts"][0]["inlineData"]
    hiz = int((re.findall(r"rate=(\d+)", parca.get("mimeType", "")) or [24000])[0])
    return ham_ses(base64.b64decode(parca["data"]), hiz)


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
    """Tum metni TEK seferde seslendirir (kota tasarrufu), bolumleri
    sessizlik araliklarindan ayirir ve bolum zamanlarini hesaplar."""
    hiz = 24000
    bolumler = veri["bolumler"]
    if sahte:
        parcalar = [sessizlik(max(1.6, len(b["metin"].split()) * 0.36), hiz) for b in bolumler]
    else:
        # Her bolum AYRI seslendirilir: ses ve goruntu birebir senkron olur (kayma olmaz).
        # Kota dolarsa tek seferlik seslendirmeye duser.
        try:
            parcalar = []
            for b in bolumler:
                pcm, hiz = ses_uret(b["metin"].strip(), ses_adi)
                parcalar.append(pcm)
        except RuntimeError as e:
            print("Bolum bolum seslendirme olmadi, tek seferde deneniyor:", e)
            metin = "\n\n".join(b["metin"].strip() for b in bolumler)
            pcm, hiz = ses_uret(metin, ses_adi)
            parcalar = bolumlere_bol(sessizlik_kirp(pcm), len(bolumler), hiz,
                                     [len(b["metin"]) for b in bolumler])
    pcm_tum = sessizlik(0.3, hiz)
    t = 0.3
    for b, pcm in zip(bolumler, parcalar):
        if not sahte:
            pcm = sessizlik_kirp(pcm)
        sure = len(pcm) / 2 / hiz
        b["start"], b["end"] = t, t + sure
        pcm_tum += pcm + sessizlik(0.28, hiz)
        t += sure + 0.28
    pcm_tum += sessizlik(0.6, hiz)
    return pcm_tum, hiz, t + 0.6


def bolumlere_bol(pcm, adet, hiz, uzunluklar, esik=350):
    """Tek ses kaydini, en uzun sessiz araliklardan 'adet' parcaya boler."""
    n = len(pcm) // 2
    ornek = struct.unpack(f"<{n}h", pcm[: n * 2])
    pen = int(hiz * 0.02)
    sessiz = []
    for i in range(0, n - pen, pen):
        sessiz.append(max(abs(x) for x in ornek[i:i + pen:4]) < esik)
    araliklar = []  # (uzunluk, orta_ornek)
    bas = None
    for k, ss in enumerate(sessiz + [False]):
        if ss and bas is None:
            bas = k
        elif not ss and bas is not None:
            if k - bas >= 6 and bas > 0:
                araliklar.append((k - bas, (bas + k) // 2 * pen))
            bas = None
    if adet <= 1:
        return [pcm]
    if len(araliklar) >= adet - 1:
        # beklenen kesim noktalarina (metin uzunluguna gore) en yakin uzun araliklari sec
        top = sum(uzunluklar)
        beklenen, acc = [], 0
        for u in uzunluklar[:-1]:
            acc += u
            beklenen.append(acc / top * n)
        secilen = []
        aday = sorted(araliklar, key=lambda a: -a[0])[: max(adet * 3, adet - 1)]
        for b in beklenen:
            en = min((a for a in aday if a[1] not in secilen),
                     key=lambda a: abs(a[1] - b) / n - a[0] / 60, default=None)
            if en:
                secilen.append(en[1])
        kesim = sorted(secilen)
    else:
        top = sum(uzunluklar)
        kesim, acc = [], 0
        for u in uzunluklar[:-1]:
            acc += u
            kesim.append(int(acc / top * n))
    sinir = [0] + kesim + [n]
    return [pcm[sinir[i] * 2: sinir[i + 1] * 2] for i in range(adet)]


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
BX, BY, BW, BH = 30, 500, 1020, 860


def fontlari_hazirla():
    os.makedirs(FONT_DIR, exist_ok=True)
    kaynak = {
        "Anton-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf",
        "Montserrat.ttf": "https://github.com/google/fonts/raw/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf",
    }
    for ad, url in kaynak.items():
        yol = os.path.join(FONT_DIR, ad)
        if not os.path.exists(yol):
            yedek = url.replace("https://github.com/google/fonts/raw/main/", "https://cdn.jsdelivr.net/gh/google/fonts@main/")
            for dn in range(8):  # sunucu anlik hata verirse bekleyip yeniden dene, sonra yedek adres
                try:
                    r = requests.get(yedek if dn % 2 else url, timeout=60)
                    r.raise_for_status()
                    assert len(r.content) > 20000
                    break
                except Exception as e:
                    print("font tekrar:", ad, str(e)[:80])
                    if dn == 7:
                        raise
                    time.sleep(3 + 4 * dn)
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


TEMALAR = {
    # ust renk, alt renk, vurgu, yazi
    "altin": ((92, 70, 22), (24, 18, 6), (255, 214, 102), (255, 246, 220)),
    "neon": ((10, 60, 48), (3, 12, 22), (57, 255, 136), (235, 255, 245)),
    "mor": ((70, 22, 110), (14, 6, 30), (214, 120, 255), (248, 236, 255)),
    "buz": ((30, 70, 120), (6, 14, 34), (120, 210, 255), (236, 248, 255)),
}


def _sekil(w, h):
    # ust kenari ortada sivri, yanlari egik, alti yuvarlak-kesik: ozgun kalkan
    c = 70
    return [(c, 0), (w / 2 - 40, 0), (w / 2, 26), (w / 2 + 40, 0), (w - c, 0), (w, c),
            (w, h - 120), (w - 40, h - 60), (w / 2 + 60, h), (w / 2 - 60, h), (40, h - 60), (0, h - 120), (0, c)]


def kart_ciz(veri, tema="neon", W=600, H=880):
    ust, alt, vurgu, yazi = TEMALAR[tema]
    S = 2  # yuksek cozunurlukte ciz, sonra kucult (puruzsuz kenar)
    w, h = W * S, H * S
    sek = [(x * S, y * S) for x, y in _sekil(W, H)]
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(sek, fill=255)

    # zemin: dikey gradyan + kosegen parlama
    zemin = Image.new("RGB", (w, h))
    zd = ImageDraw.Draw(zemin)
    for y in range(h):
        k = y / h
        zd.line([(0, y), (w, y)], fill=tuple(int(ust[i] * (1 - k) + alt[i] * k) for i in range(3)))
    zemin = zemin.convert("RGBA")
    # ince desen: altigen benzeri capraz cizgiler
    des = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(des)
    for x in range(-h, w, 26 * S):
        dd.line([(x, h), (x + h * 0.6, 0)], fill=vurgu + (10,), width=2 * S)
    for x in range(0, w + h, 26 * S):
        dd.line([(x, h), (x - h * 0.6, 0)], fill=vurgu + (6,), width=2 * S)
    zemin.alpha_composite(des)
    # buyuk isik halkasi (oyuncu arkasi)
    hal = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(hal).ellipse([w * 0.18, h * 0.06, w * 1.02, h * 0.62], fill=vurgu + (70,))
    zemin.alpha_composite(hal.filter(ImageFilter.GaussianBlur(60 * S)))
    # parlama seridi
    par = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(par).polygon([(w * 0.55, 0), (w * 0.75, 0), (w * 0.25, h), (w * 0.05, h)], fill=(255, 255, 255, 22))
    zemin.alpha_composite(par.filter(ImageFilter.GaussianBlur(18 * S)))

    d = ImageDraw.Draw(zemin)

    # oyuncu silueti (golgeli bust)
    cx, cy = w * 0.62, h * 0.33
    sil = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sil)
    gov = [(cx - 210 * S, h * 0.585), (cx - 190 * S, cy + 95 * S), (cx - 70 * S, cy + 55 * S),
           (cx, cy + 75 * S), (cx + 70 * S, cy + 55 * S), (cx + 190 * S, cy + 95 * S), (cx + 210 * S, h * 0.585)]
    sd.polygon(gov, fill=(0, 0, 0, 150))
    sd.polygon([(cx - 48 * S, cy + 30 * S), (cx + 48 * S, cy + 30 * S), (cx + 40 * S, cy + 70 * S), (cx - 40 * S, cy + 70 * S)],
               fill=(0, 0, 0, 160))
    sd.ellipse([cx - 78 * S, cy - 120 * S, cx + 78 * S, cy + 48 * S], fill=(0, 0, 0, 160))
    # yaka cizgisi
    sd.line([(cx - 60 * S, cy + 58 * S), (cx, cy + 92 * S), (cx + 60 * S, cy + 58 * S)], fill=vurgu + (180,), width=6 * S)
    zemin.alpha_composite(sil)
    # silueti alttan karartarak bilgi alanina yumusak gecis
    kar = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    kd = ImageDraw.Draw(kar)
    for y in range(int(h * 0.45), int(h * 0.6)):
        a = int(200 * (y - h * 0.45) / (h * 0.15))
        kd.line([(0, y), (w, y)], fill=alt + (min(220, a),))
    kd.rectangle([0, h * 0.6, w, h], fill=alt + (220,))
    zemin.alpha_composite(kar)

    d = ImageDraw.Draw(zemin)
    # reyting (gradyan dolgu)
    rt = str(veri.get("reyting", ""))[:3]
    f_rt = anton(150 * S)
    rl = Image.new("L", (w, h), 0)
    ImageDraw.Draw(rl).text((52 * S, 40 * S), rt, font=f_rt, fill=255)
    gr = Image.new("RGBA", (w, h))
    gd = ImageDraw.Draw(gr)
    for y in range(h):
        k = min(1, max(0, (y - 40 * S) / (190 * S)))
        gd.line([(0, y), (w, y)], fill=tuple(int(255 * (1 - k) + vurgu[i] * k) for i in range(3)) + (255,))
    golge = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    golge.putalpha(rl.filter(ImageFilter.GaussianBlur(8 * S)).point(lambda a: a // 2))
    zemin.alpha_composite(golge, (4 * S, 6 * S))
    zemin.alpha_composite(Image.composite(gr, Image.new("RGBA", (w, h), (0, 0, 0, 0)), rl))
    d = ImageDraw.Draw(zemin)
    d.text((60 * S, 222 * S), tr_upper(str(veri.get("mevki", "")))[:4], font=mont(44 * S, 900), fill=vurgu)
    d.line([(60 * S, 285 * S), (150 * S, 285 * S)], fill=vurgu + (160,), width=3 * S)
    # kart turu rozeti
    tur = tr_upper(str(veri.get("kart", "")))[:12]
    if tur:
        fw = d.textlength(tur, font=mont(24 * S, 900))
        d.rounded_rectangle([60 * S, 302 * S, 60 * S + fw + 28 * S, 342 * S], radius=10 * S, fill=vurgu)
        d.text((74 * S, 307 * S), tur, font=mont(24 * S, 900), fill=alt)

    # isim
    ad = tr_upper(str(veri.get("ad", "")))[:20]
    s = 76
    while s > 40 and d.textlength(ad, font=anton(s * S)) > (W - 90) * S:
        s -= 4
    d.text((w / 2, 560 * S), ad, font=anton(s * S), fill=yazi, anchor="mm")
    d.line([(90 * S, 612 * S), (w - 90 * S, 612 * S)], fill=vurgu + (120,), width=2 * S)

    # statlar: 2 sutun x 3 satir
    statlar = [st for st in (veri.get("statlar") or []) if isinstance(st, (list, tuple)) and len(st) >= 2][:6]
    for i, (lab, val) in enumerate(statlar):
        col, row = i % 2, i // 2
        x = (70 + col * 250) * S
        y = (636 + row * 62) * S
        try:
            v = int(re.findall(r"\d+", str(val))[0])
        except Exception:
            continue
        d.text((x, y), str(v), font=anton(44 * S), fill=yazi)
        d.text((x + 70 * S, y + 10 * S), tr_upper(lab)[:4], font=mont(26 * S, 800), fill=yazi + (190,))
        d.rounded_rectangle([x + 150 * S, y + 24 * S, x + 210 * S, y + 32 * S], radius=4 * S, fill=(255, 255, 255, 40))
        d.rounded_rectangle([x + 150 * S, y + 24 * S, x + 150 * S + int(60 * S * v / 99), y + 32 * S], radius=4 * S, fill=vurgu)

    # fiyat
    if veri.get("fiyat"):
        fy = str(veri["fiyat"])[:10]
        f = mont(30 * S, 900)
        fw = d.textlength(fy, font=f)
        x1 = (W - 50) * S - fw - 70 * S
        d.rounded_rectangle([x1, 230 * S, (W - 50) * S, 284 * S], radius=27 * S, fill=(0, 0, 0, 130), outline=vurgu, width=3 * S)
        d.ellipse([x1 + 12 * S, 242 * S, x1 + 42 * S, 272 * S], fill=vurgu)
        d.text((x1 + 27 * S, 257 * S), "C", font=mont(20 * S, 900), fill=alt, anchor="mm")
        d.text((x1 + 54 * S, 238 * S), fy, font=f, fill=yazi)

    # marka
    d.text((w / 2, (H - 40) * S), "FUT10", font=anton(28 * S), fill=vurgu + (200,), anchor="mm")

    # maskele
    kart = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    kart.paste(zemin, (0, 0), mask)
    # metal kenar: dis gradyan cerceve + ic ince cizgi
    kenar = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(kenar).polygon(sek, outline=vurgu + (255,), width=10 * S)
    ic = [((x - w / 2) * 0.965 + w / 2, (y - h / 2) * 0.972 + h / 2) for x, y in sek]
    ImageDraw.Draw(kenar).polygon(ic, outline=(255, 255, 255, 90), width=2 * S)
    kart.alpha_composite(kenar)
    return kart.resize((W, H), Image.LANCZOS)



def kart_temasi(kart_turu):
    t = tr_upper(str(kart_turu or ""))
    if any(x in t for x in ("TOTW", "HAFTA", "TEAM OF THE WEEK")):
        return "neon"
    if any(x in t for x in ("ICON", "İKON", "HERO", "KAHRAMAN", "ÖZEL", "OZEL", "PROMO", "TOTY", "TOTS", "FLASHBACK", "EVO")):
        return "mor"
    if any(x in t for x in ("GÜMÜŞ", "GUMUS", "SILVER", "BRONZ")):
        return "buz"
    return "altin"



# =====================================================================
# Gercekci saha animasyonu (perspektifli yarim saha)
# =====================================================================
SAHA_EN, SAHA_BOY, SAHA_PX = 68.0, 57.0, 16  # metre; y=52.5 kale cizgisi
SAHA_EKRAN = [(150, 640), (-300, 1420), (1380, 1420), (930, 640)]  # yandan TV kamerasi: uzak-sol, yakin-sol, yakin-sag, uzak-sag
SAHA_Y0 = 14.0  # ekranda gorunen en yakin cizgi (metre)  # yakin-sol, yakin-sag, uzak-sag, uzak-sol


def _homografi(kaynak, hedef):
    """4 nokta eslesmesinden 8 katsayili perspektif donusumu (kaynak -> hedef)."""
    A, B = [], []
    for (x, y), (u, v) in zip(kaynak, hedef):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    n = 8
    M = [A[i] + [B[i]] for i in range(n)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[piv] = M[piv], M[c]
        for r in range(n):
            if r != c:
                f = M[r][c] / M[c][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [M[i][n] / M[i][i] for i in range(n)]


def _uygula(h, x, y):
    w = h[6] * x + h[7] * y + 1
    return (h[0] * x + h[1] * y + h[2]) / w, (h[3] * x + h[4] * y + h[5]) / w


_SAHA_METRE = [(0, SAHA_Y0), (SAHA_EN, SAHA_Y0), (SAHA_EN, SAHA_BOY), (0, SAHA_BOY)]
H_EKRAN = _homografi(_SAHA_METRE, SAHA_EKRAN)


def saha_noktasi(x, y):
    """Saha metresi -> ekran pikseli."""
    return _uygula(H_EKRAN, x, y)


def saha_olcek(x, y):
    """O noktadaki 1 metrenin ekrandaki piksel karsiligi."""
    a = saha_noktasi(x, y - 0.5)  # yandan kamera: saha boyu ekranda yatay
    b = saha_noktasi(x, y + 0.5)
    return math.hypot(b[0] - a[0], b[1] - a[1])


def saha_resmi(olc=1):
    """Ustten cimen dokusu ciz, perspektifle ekrana yatir. olc=2: kamera yaklasinca net kalsin diye cift cozunurluk."""
    SAHA_PX = globals()["SAHA_PX"] * olc
    W, H = globals()["W"] * olc, globals()["H"] * olc
    SAHA_EKRAN = [(x * olc, y * olc) for x, y in globals()["SAHA_EKRAN"]]
    pw, ph = int(SAHA_EN * SAHA_PX), int(SAHA_BOY * SAHA_PX)
    T = Image.new("RGBA", (pw, ph), (24, 92, 44, 255))
    d = ImageDraw.Draw(T)

    def P(x, y):
        return x * SAHA_PX, (SAHA_BOY - y) * SAHA_PX

    for i in range(12):  # bicilmis cim seritleri
        y0, y1 = i * 5.25, (i + 1) * 5.25
        renk = (30, 112, 52, 255) if i % 2 else (25, 98, 46, 255)
        d.rectangle([*P(0, y1), *P(SAHA_EN, y0)], fill=renk)
    rnd = random.Random(3)
    for _ in range(9000 * olc * olc):  # cim dokusu
        x, y = rnd.uniform(0, pw), rnd.uniform(0, ph)
        c = rnd.randint(-14, 14)
        d.point((x, y), fill=(28 + c, 105 + c, 50 + c, 255))
    beyaz, k = (235, 245, 235, 255), 3 * olc
    d.line([*P(0, 0), *P(SAHA_EN, 0)], fill=beyaz, width=k)                     # orta cizgi
    d.line([*P(0, 52.5), *P(SAHA_EN, 52.5)], fill=beyaz, width=k)               # kale cizgisi
    d.line([*P(0.4, 0), *P(0.4, 52.5)], fill=beyaz, width=k)
    d.line([*P(SAHA_EN - 0.4, 0), *P(SAHA_EN - 0.4, 52.5)], fill=beyaz, width=k)
    m = SAHA_EN / 2
    d.rectangle([*P(m - 20.15, 52.5), *P(m + 20.15, 36)], outline=beyaz, width=k)   # ceza sahasi
    d.rectangle([*P(m - 9.16, 52.5), *P(m + 9.16, 47)], outline=beyaz, width=k)     # kale alani
    sx, sy = P(m, 41.5)
    d.ellipse([sx - 5 * olc, sy - 5 * olc, sx + 5 * olc, sy + 5 * olc], fill=beyaz)                        # penalti noktasi
    r = 9.15 * SAHA_PX
    d.arc([sx - r, sy - r, sx + r, sy + r], 37, 143, fill=beyaz, width=k)          # yay
    cx, cy = P(m, 0)
    d.arc([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=beyaz, width=k)         # orta yuvarlak
    d.rectangle([*P(m - 3.66, 54.5), *P(m + 3.66, 52.5)], outline=beyaz, width=k)   # kale
    for i in range(1, 8):
        xx = m - 3.66 + i * 7.32 / 8
        d.line([*P(xx, 54.5), *P(xx, 52.5)], fill=(235, 245, 235, 110), width=1)
    # perspektif: ekran -> doku koordinati (ters donusum)
    yy = (SAHA_BOY - SAHA_Y0) * SAHA_PX
    doku_pt = [(0, yy), (pw, yy), (pw, 0), (0, 0)]
    hinv = _homografi(SAHA_EKRAN, doku_pt)
    ekran = T.transform((W, H), Image.PERSPECTIVE, hinv, Image.BICUBIC)
    maske = Image.new("L", (W, H), 0)
    ImageDraw.Draw(maske).polygon(SAHA_EKRAN, fill=255)
    ekran.putalpha(ImageChops.multiply(ekran.getchannel("A"), maske))
    # isik: uzak taraf karanlik, yakin taraf parlak
    isik = Image.new("L", (1, H))
    for y in range(H):
        isik.putpixel((0, y), int(clamp((y / olc - 600) / 900) * 70 + 140))
    isik = isik.resize((W, H))
    ekran.putalpha(ImageChops.multiply(ekran.getchannel("A"), isik.point(lambda v: min(255, v + 60))))
    golge = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(golge).rectangle([0, 0, W, H], fill=(0, 0, 0, 0))
    return ekran


def stadyum_resmi():
    """Yayin goruntusu gibi: tribun + seyirci, reklam panolari, saha disi cim, saha (2x cozunurluk)."""
    olc = 2
    w2, h2 = W * olc, H * olc
    img = Image.new("RGBA", (w2, h2), (16, 64, 32, 255))  # saha disi cim
    d = ImageDraw.Draw(img)
    fy = SAHA_EKRAN[0][1] * olc  # uzak taccizgisi
    # tribun: koyu, katmanli, seyirci noktalari
    for i in range(int(fy) - 60 * olc):
        a = i / max(1, fy)
        d.line([(0, i), (w2, i)], fill=(int(14 + 20 * a), int(18 + 22 * a), int(30 + 30 * a), 255))
    rnd = random.Random(11)
    renkler = [(220, 60, 60), (240, 240, 240), (60, 200, 110), (40, 40, 60), (230, 200, 70), (70, 110, 220)]
    for _ in range(26000):
        x = rnd.uniform(0, w2)
        y = rnd.uniform(0, fy - 70 * olc)
        rr = 1.2 + (y / fy) * 3.2
        c = rnd.choice(renkler)
        k = 0.35 + 0.5 * (y / fy)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=tuple(int(v * k) for v in c) + (255,))
    for i in range(7):  # tribun basamak cizgileri
        y = (fy - 70 * olc) * (i + 1) / 8
        d.line([(0, y), (w2, y)], fill=(0, 0, 0, 120), width=2 * olc)
    # reklam panolari (uzak taccizginin hemen arkasi)
    py0, py1 = fy - 64 * olc, fy - 22 * olc
    d.rectangle([0, py0, w2, py1], fill=(8, 12, 24, 255))
    yazilar = ["FUT10", "TAKİP ET", "FUT10", "YORUMLARA YAZ"]
    x, i = 10 * olc, 0
    while x < w2:
        y_ = yazilar[i % len(yazilar)]
        f = mont(26 * olc, 900)
        tw = d.textlength(y_, font=f)
        d.rectangle([x, py0 + 4 * olc, x + tw + 50 * olc, py1 - 4 * olc], fill=(57, 255, 136, 255) if i % 2 else (14, 22, 44, 255))
        d.text((x + 25 * olc, (py0 + py1) / 2), y_, font=f, fill=(5, 10, 20, 255) if i % 2 else (230, 240, 255, 255), anchor="lm")
        x += tw + 70 * olc
        i += 1
    img.alpha_composite(saha_resmi(olc))
    return img


# Senaryolar: (zaman 0-1, {oyuncu: (x,y)}, top_kimde_ya_da_konum)
SENARYO = {
    "sut": [
        (0.00, {"A1": (40, 28), "D1": (37, 40), "D2": (28, 38), "K": (34, 51.6)}, "A1"),
        (0.45, {"A1": (39, 35.5), "D1": (38, 38.5), "D2": (31, 39), "K": (34.5, 51.2)}, "A1"),
        (0.62, {"A1": (39, 35.8), "D1": (38.5, 38), "D2": (31.5, 39), "K": (35.5, 51.2)}, (37.3, 53.2)),
        (1.00, {"A1": (40, 37), "D1": (38.5, 38), "D2": (32, 39.5), "K": (36.5, 51.4)}, (37.3, 53.4)),
    ],
    "pas": [
        (0.00, {"A1": (18, 24), "A2": (34, 28), "A3": (52, 31), "D1": (30, 38), "D2": (46, 39), "K": (34, 51.6)}, "A1"),
        (0.25, {"A1": (19, 25), "A2": (34, 29), "A3": (52, 33), "D1": (31, 38), "D2": (46, 39), "K": (34, 51.6)}, "A2"),
        (0.45, {"A1": (21, 27), "A2": (35, 30), "A3": (50, 37), "D1": (33, 37), "D2": (47, 39), "K": (34, 51.4)}, "A2"),
        (0.75, {"A1": (23, 30), "A2": (36, 31), "A3": (45, 44), "D1": (34, 37), "D2": (48, 40), "K": (36, 50.8)}, "A3"),
        (1.00, {"A1": (24, 32), "A2": (37, 33), "A3": (42, 47), "D1": (35, 38), "D2": (47, 42), "K": (37, 50.6)}, "A3"),
    ],
    "savunma": [
        (0.00, {"R1": (34, 38), "D": (34, 26), "D2": (24, 22), "R2": (20, 32)}, "R1"),
        (0.55, {"R1": (36, 27), "D": (35.5, 22.5), "D2": (25, 20), "R2": (21, 26)}, "R1"),
        (0.72, {"R1": (36.5, 24.5), "D": (36.2, 23.2), "D2": (25, 19), "R2": (21, 24)}, "D"),
        (1.00, {"R1": (37.5, 24), "D": (33, 20), "D2": (25, 19), "R2": (22, 23)}, "D"),
    ],
    "kontra": [
        (0.00, {"D": (30, 16), "A1": (52, 22), "A2": (20, 24), "R1": (46, 30), "R2": (32, 31), "K": (34, 51.6)}, "D"),
        (0.20, {"D": (30, 16), "A1": (53, 25), "A2": (21, 26), "R1": (46, 30), "R2": (32, 31), "K": (34, 51.6)}, "D"),
        (0.50, {"D": (30, 17), "A1": (54, 34), "A2": (25, 33), "R1": (48, 31), "R2": (33, 32), "K": (34, 51.4)}, "A1"),
        (1.00, {"D": (30, 19), "A1": (46, 46), "A2": (30, 43), "R1": (49, 38), "R2": (35, 37), "K": (36, 51)}, "A1"),
    ],
}


SENARYO.update({
    # yuksek pres: rakip geriden kurarken uc oyuncu birden basar, top kapilir, gol
    "pres": [
        (0.00, {"R1": (30, 46), "R2": (49, 43.5), "R3": (17, 41), "K": (34, 51.6),
                "A1": (32, 33), "A2": (45, 32), "A3": (22, 31)}, "R1"),
        (0.18, {"R1": (30.5, 46.3), "R2": (49, 43.5), "R3": (17.5, 41), "K": (34, 51.6),
                "A1": (34, 37), "A2": (46, 35), "A3": (21, 34)}, "R1"),
        (0.32, {"R1": (31, 46.5), "R2": (48.5, 43.8), "R3": (18, 41), "K": (34, 51.6),
                "A1": (39, 43.5), "A2": (47, 39.5), "A3": (20, 38.5)}, "R2"),
        (0.52, {"R1": (31, 46.5), "R2": (48.8, 44.2), "R3": (18, 41.5), "K": (34.5, 51.5),
                "A1": (42, 45.5), "A2": (48, 42.6), "A3": (21, 40)}, "R2"),
        (0.60, {"R1": (31.5, 46.4), "R2": (49.5, 44.8), "R3": (18.5, 41.5), "K": (35, 51.4),
                "A1": (41.5, 46.2), "A2": (47.6, 43.6), "A3": (22, 40.5)}, "A2"),
        (0.80, {"R1": (36, 47.5), "R2": (50.5, 45.5), "R3": (21, 43), "K": (36, 51.2),
                "A1": (39, 48), "A2": (43, 46.2), "A3": (26, 44)}, "A2"),
        (0.90, {"R1": (37, 48), "R2": (50.5, 46), "R3": (22, 44), "K": (36.6, 51.2),
                "A1": (38.5, 48.5), "A2": (42.5, 46.8), "A3": (27, 45)}, (31.2, 53.3)),
        (1.00, {"R1": (37.5, 48.2), "R2": (50.5, 46), "R3": (22.5, 44.5), "K": (35.5, 51.6),
                "A1": (38, 49), "A2": (42, 47.5), "A3": (28, 46)}, (31.2, 53.5)),
    ],
    # kanat: aciktaki oyuncu cizgiye iner, ortalar, forvet kafayla bitirir
    "kanat": [
        (0.00, {"A1": (8, 29), "A2": (30, 32), "A3": (45, 31), "R1": (13, 35), "R2": (29, 40),
                "R3": (40, 41), "K": (34, 51.6)}, "A1"),
        (0.42, {"A1": (7, 44.5), "A2": (31, 41.5), "A3": (43, 41), "R1": (10, 44), "R2": (30.5, 44),
                "R3": (39, 44.5), "K": (32, 51.4)}, "A1"),
        (0.50, {"A1": (7.5, 45.5), "A2": (31.5, 43.5), "A3": (42, 43), "R1": (9.5, 45), "R2": (30.5, 45),
                "R3": (38.5, 45.5), "K": (31.5, 51.3)}, "A1"),
        (0.68, {"A1": (8, 46), "A2": (33.5, 47.2), "A3": (40, 45), "R1": (9.5, 45.5), "R2": (31.5, 46.8),
                "R3": (38, 46), "K": (32.5, 51.4)}, "A2"),
        (0.80, {"A1": (8.5, 46.2), "A2": (34, 47.8), "A3": (39.5, 46), "R1": (10, 45.8), "R2": (32, 47.2),
                "R3": (37.5, 46.5), "K": (33.8, 51.6)}, (37.0, 53.3)),
        (1.00, {"A1": (9, 46.5), "A2": (34.5, 48.4), "A3": (39, 46.5), "R1": (10.5, 46), "R2": (32.5, 47.6),
                "R3": (37, 47), "K": (34.5, 51.8)}, (37.0, 53.5)),
    ],
    # duvar pasi (ver-kac): pas ver, defansin arkasina kos, topu geri al, sut
    "duvar": [
        (0.00, {"A1": (30, 30), "A2": (40, 36.5), "R1": (32, 37.5), "R2": (45, 42), "K": (34, 51.6)}, "A1"),
        (0.18, {"A1": (31, 32.5), "A2": (40, 36.8), "R1": (32, 37.5), "R2": (45, 42), "K": (34, 51.6)}, "A1"),
        (0.32, {"A1": (32.5, 35), "A2": (40, 37), "R1": (33, 37.3), "R2": (44.5, 42), "K": (34, 51.6)}, "A2"),
        (0.48, {"A1": (35, 40.5), "A2": (40.2, 37.3), "R1": (34, 37.8), "R2": (44, 42.5), "K": (34.2, 51.5)}, "A2"),
        (0.60, {"A1": (36, 43), "A2": (40.5, 38), "R1": (34.5, 39), "R2": (43, 43.5), "K": (34.5, 51.4)}, "A1"),
        (0.80, {"A1": (36.5, 46), "A2": (41, 40), "R1": (35.5, 41.5), "R2": (42, 45), "K": (35.5, 51.2)}, "A1"),
        (0.88, {"A1": (36.5, 46.5), "A2": (41, 40.5), "R1": (35.8, 42), "R2": (41.8, 45.4), "K": (36, 51.2)},
         (31.4, 53.3)),
        (1.00, {"A1": (36.6, 47), "A2": (41, 41), "R1": (36, 42.5), "R2": (41.5, 45.8), "K": (35, 51.6)},
         (31.4, 53.5)),
    ],
})
# kritik anlar (agir cekim): senaryo -> zaman noktalari
SENARYO_AGIR = {"sut": [0.62], "pres": [0.58, 0.9], "kanat": [0.62, 0.8], "duvar": [0.6, 0.88],
                "savunma": [0.72], "kontra": [0.5], "pas": [0.75]}
_AGIR_CACHE = {}


def senaryo_zaman(ad, t):
    """Duz zamani kritik anlarda yavaslayan zamana cevir (agir cekim)."""
    if ad not in _AGIR_CACHE:
        mer = SENARYO_AGIR.get(ad, [])
        n = 400
        topl, acc = [0.0], 0.0
        for i in range(n):
            u = (i + 0.5) / n
            hiz = 1 - sum(0.62 * math.exp(-((u - c) / 0.05) ** 2) for c in mer)
            acc += max(0.25, hiz) / n
            topl.append(acc)
        # ters cevir: gercek zaman orani -> senaryo zamani
        _AGIR_CACHE[ad] = (topl, acc)
    topl, acc = _AGIR_CACHE[ad]
    hedef = clamp(t) * acc
    lo, hi = 0, len(topl) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if topl[mid] < hedef:
            lo = mid
        else:
            hi = mid
    n = len(topl) - 1
    k = (hedef - topl[lo]) / max(1e-9, topl[hi] - topl[lo])
    return (lo + k) / n


def ham_from(ad, t):
    """senaryo_zaman'in tersi: senaryo zamani -> duz zaman orani."""
    senaryo_zaman(ad, 0.5)
    topl, acc = _AGIR_CACHE[ad]
    n = len(topl) - 1
    f = clamp(t) * n
    i = min(n - 1, int(f))
    return (topl[i] + (topl[i + 1] - topl[i]) * (f - i)) / acc


def senaryo_detay(ad, t):
    """Top yuksekligi ve siradaki hedefler: (pos, top, ucuyor, z, sonraki_pos, gol_t)."""
    kf = SENARYO.get(ad) or SENARYO["pas"]
    t = clamp(t)
    pos, top, ucuyor = _senaryo_an(ad, t)
    z, sonraki = 0.0, {}
    for i in range(len(kf) - 1):
        t0, p0, b0 = kf[i]
        t1, p1, b1 = kf[i + 1]
        if t0 <= t <= t1:
            k = (t - t0) / max(1e-6, t1 - t0)
            if b0 != b1:
                a = p0[b0] if isinstance(b0, str) else b0
                c = p1[b1] if isinstance(b1, str) else b1
                mes = math.hypot(c[0] - a[0], c[1] - a[1])
                kale = not isinstance(b1, str) and b1[1] > 52
                yuk = 1.1 if kale else (5.5 if mes > 20 else 1.6 + mes * 0.08)
                if kale and ad == "kanat":
                    yuk = 0.6  # kafa vurusu: alcak
                k2 = k * k * (3 - 2 * k)
                z = 4 * yuk * k2 * (1 - k2)
            sonraki = p1
            break
    gol_t = None
    for t0, p0, b0 in kf:
        if not isinstance(b0, str) and b0[1] > 53.2:
            gol_t = t0
            break
    return pos, top, ucuyor, z, sonraki, gol_t


def _senaryo_an(ad, t):
    kf = SENARYO.get(ad) or SENARYO["pas"]
    t = clamp(t)
    for i in range(len(kf) - 1):
        t0, p0, b0 = kf[i]
        t1, p1, b1 = kf[i + 1]
        if t0 <= t <= t1:
            k = (t - t0) / max(1e-6, t1 - t0)
            pm = kf[i - 1][1] if i > 0 else p0
            p2 = kf[i + 2][1] if i + 2 < len(kf) else p1
            k2, k3 = k * k, k * k * k
            pos = {}
            for n in p0:  # Catmull-Rom: hiz anahtar karelerde sifirlanmaz
                a_, b_, c_, d_ = pm.get(n, p0[n]), p0[n], p1[n], p2.get(n, p1[n])
                pos[n] = tuple(0.5 * (2 * b_[j] + (-a_[j] + c_[j]) * k + (2 * a_[j] - 5 * b_[j] + 4 * c_[j] - d_[j]) * k2
                                      + (-a_[j] + 3 * b_[j] - 3 * c_[j] + d_[j]) * k3) for j in (0, 1))
            k = k * k * (3 - 2 * k)
            def topkonum(bb, pp):
                return (pp[bb][0], pp[bb][1] - 0.9) if isinstance(bb, str) else bb
            a = topkonum(b0, {n: p0[n] for n in p0})
            c = topkonum(b1, {n: p1[n] for n in p1})
            if isinstance(b0, str) and b0 == b1:
                top = (pos[b0][0], pos[b0][1] - 0.9)
            else:
                top = (a[0] + (c[0] - a[0]) * k, a[1] + (c[1] - a[1]) * k)
            return pos, top, (b0 != b1)
    t0, p0, b0 = kf[-1]
    return dict(p0), ((p0[b0][0], p0[b0][1] - 0.9) if isinstance(b0, str) else b0), False




def _sigdir(d, yazi, font_fn, boy, max_en):
    while boy > 40 and d.textlength(yazi, font=font_fn(boy)) > max_en:
        boy -= 6
    return font_fn(boy)


def kapak_ciz(veri, arka, kart_resmi=None):
    """Videonun ilk karesi / kucuk resmi: dev yazi, rozet, varsa gercek kart."""
    kp = veri.get("kapak") or {}
    ust = tr_upper(str(kp.get("ust") or "FC 27 · ULTIMATE TEAM"))[:28]
    ana = tr_upper(str(kp.get("ana") or veri.get("baslik", "")))[:40]
    vurgu = tr_upper(str(kp.get("vurgu") or ""))[:7]
    img = arka.copy()
    # isik patlamasi
    isik = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    di = ImageDraw.Draw(isik)
    for i, a in enumerate(range(-80, 81, 20)):
        x = W / 2 + a * 9
        di.polygon([(W / 2, 760), (x - 60, -200), (x + 60, -200)], fill=(57, 255, 136, 22 if i % 2 else 10))
    di.ellipse([W / 2 - 520, 360, W / 2 + 520, 1160], fill=(57, 255, 136, 46))
    img.alpha_composite(isik.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(img)
    # orta: gercek kart ya da dev rozet
    if kart_resmi and os.path.exists(kart_resmi):
        k = Image.open(kart_resmi).convert("RGBA")
        k.thumbnail((640, 820), Image.LANCZOS)
        m = Image.new("L", k.size, 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, k.width - 1, k.height - 1], radius=30, fill=255)
        k.putalpha(m)
        k = k.rotate(-4, resample=Image.BICUBIC, expand=True)
        parlama = Image.new("RGBA", (k.width + 120, k.height + 120), (0, 0, 0, 0))
        ImageDraw.Draw(parlama).rounded_rectangle([40, 40, k.width + 80, k.height + 80], radius=50, fill=GREEN + (210,))
        cx, cy = W // 2, 800
        img.alpha_composite(parlama.filter(ImageFilter.GaussianBlur(34)), (cx - parlama.width // 2, cy - parlama.height // 2))
        img.alpha_composite(k, (cx - k.width // 2, cy - k.height // 2))
    elif vurgu:
        f = _sigdir(d, vurgu, anton, 420, W - 160)
        d.text((W / 2, 780), vurgu, font=f, fill=GREEN, anchor="mm", stroke_width=10, stroke_fill=NAVY)
        vurgu = ""
    # ust yazi
    f_ust = _sigdir(d, ust, lambda z: mont(z, 900), 64, W - 200)
    uw = d.textlength(ust, font=f_ust) + 70
    d.rounded_rectangle([W / 2 - uw / 2, 160, W / 2 + uw / 2, 250], radius=45, fill=GREEN)
    d.text((W / 2, 205), ust, font=f_ust, fill=NAVY, anchor="mm")
    # ana yazi (2 satira kadar)
    kel = ana.split()
    satirlar = [ana]
    if len(kel) > 1 and d.textlength(ana, font=anton(200)) > W - 100:
        orta = len(kel) // 2 + len(kel) % 2
        satirlar = [" ".join(kel[:orta]), " ".join(kel[orta:])]
    boy = min(_sigdir(d, s_, anton, 230, W - 90).size for s_ in satirlar)
    f_ana = anton(boy)
    y = 1330 if len(satirlar) == 1 else 1250
    golge = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(golge)
    for i, s_ in enumerate(satirlar):
        gd.text((W / 2 + 8, y + i * boy * 0.98 + 10), s_, font=f_ana, fill=(0, 0, 0, 200), anchor="mm")
    img.alpha_composite(golge.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(img)
    for i, s_ in enumerate(satirlar):
        d.text((W / 2, y + i * boy * 0.98), s_, font=f_ana, fill=WHITE if i == 0 else (255, 214, 64),
               anchor="mm", stroke_width=7, stroke_fill=NAVY)
    # rozet
    if vurgu:
        f_v = _sigdir(d, vurgu, anton, 120, 340)
        vw = d.textlength(vurgu, font=f_v) + 80
        x0, y0 = W - 70 - vw, 300
        rz = Image.new("RGBA", (int(vw) + 40, 220), (0, 0, 0, 0))
        ImageDraw.Draw(rz).rounded_rectangle([20, 20, vw + 20, 200], radius=36, fill=(255, 214, 64), outline=NAVY, width=6)
        ImageDraw.Draw(rz).text((vw / 2 + 20, 112), vurgu, font=f_v, fill=NAVY, anchor="mm")
        img.alpha_composite(rz.rotate(8, resample=Image.BICUBIC, expand=False), (int(x0), y0))
    d = ImageDraw.Draw(img)
    d.text((W / 2, H - 90), "EA ile bağlantılı değildir", font=mont(24, 600), fill=(150, 160, 190), anchor="mm")
    return img


# ---------- cizgi (kara tahta / tebesir) tarzi yardimcilari
TEBESIR = (238, 242, 230)
TEBESIR_SARI = (255, 226, 110)
TAHTA = (30, 47, 41)


def _tebesir_doku(im):
    """Cizimi tebesir gibi puruzlu yapar (alfa kanalina gurultu)."""
    g = Image.effect_noise(im.size, 70).point(lambda v: 255 if v > 95 else int(v * 2))
    im.putalpha(ImageChops.multiply(im.getchannel("A"), g))
    return im


def tebesir_cizgi(d, pts, rnd, w=5, col=TEBESIR, jit=3.0, alfa=230):
    """El cizimi gibi titrek cizgi: her nokta biraz oynatilir, iki gecis yapilir."""
    for gecis in range(2):
        q = [(x + rnd.uniform(-jit, jit), y + rnd.uniform(-jit, jit)) for x, y in pts]
        d.line(q, fill=col + ((alfa if gecis == 0 else alfa // 2),), width=w if gecis == 0 else max(2, w - 2), joint="curve")


def _bol(p0, p1, n):
    return [(p0[0] + (p1[0] - p0[0]) * i / n, p0[1] + (p1[1] - p0[1]) * i / n) for i in range(n + 1)]


def tebesir_kutu(d, x0, y0, x1, y1, rnd, w=5, col=TEBESIR):
    for a, b in (((x0 - 8, y0), (x1 + 6, y0)), ((x1, y0 - 6), (x1, y1 + 8)),
                 ((x1 + 8, y1), (x0 - 6, y1)), ((x0, y1 + 6), (x0, y0 - 8))):
        n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 60))
        tebesir_cizgi(d, _bol(a, b, n), rnd, w, col)


def tebesir_daire(d, cx, cy, r, rnd, w=5, col=TEBESIR):
    n = max(12, int(r / 6))
    pts = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n + 2)]
    tebesir_cizgi(d, pts, rnd, w, col)


def tebesir_karalama(boy, tur, rnd):
    """Kucuk karalamalar: yildiz, ok, top, unlem."""
    im = Image.new("RGBA", (boy, boy), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = boy / 2
    if tur == "yildiz":
        pts = []
        for i in range(11):
            r = c * (0.85 if i % 2 == 0 else 0.38)
            a = -math.pi / 2 + i * math.pi / 5
            pts.append((c + r * math.cos(a), c + r * math.sin(a)))
        tebesir_cizgi(d, pts, rnd, 5, TEBESIR_SARI)
    elif tur == "ok":
        pts = [(boy * 0.08, boy * 0.7), (boy * 0.35, boy * 0.45), (boy * 0.6, boy * 0.6), (boy * 0.9, boy * 0.28)]
        tebesir_cizgi(d, pts, rnd, 5)
        tebesir_cizgi(d, [(boy * 0.68, boy * 0.24), (boy * 0.9, boy * 0.28), (boy * 0.84, boy * 0.5)], rnd, 5)
    elif tur == "top":
        tebesir_daire(d, c, c, c * 0.8, rnd, 5)
        pent = [(c + c * 0.3 * math.cos(-math.pi / 2 + i * 2 * math.pi / 5), c + c * 0.3 * math.sin(-math.pi / 2 + i * 2 * math.pi / 5)) for i in range(6)]
        tebesir_cizgi(d, pent, rnd, 4)
        for i in range(5):
            a = -math.pi / 2 + i * 2 * math.pi / 5
            tebesir_cizgi(d, [(c + c * 0.3 * math.cos(a), c + c * 0.3 * math.sin(a)), (c + c * 0.78 * math.cos(a), c + c * 0.78 * math.sin(a))], rnd, 4)
    else:  # unlem
        tebesir_cizgi(d, _bol((c, boy * 0.1), (c, boy * 0.62), 4), rnd, 9, TEBESIR_SARI)
        tebesir_daire(d, c, boy * 0.82, boy * 0.06, rnd, 8, TEBESIR_SARI)
    return _tebesir_doku(im)


# ---------- maskot: "Jeton" (altin coin'den cikmis cizgi karakter, kanala ozel tasarim)
ALTIN, ALTIN_KOYU = (255, 197, 49), (176, 125, 0)


_MASKOT_GOVDE = {}


def _maskot_govde(r):
    """Isikli altin coin govdesi (bir kez cizilir)."""
    if r in _MASKOT_GOVDE:
        return _MASKOT_GOVDE[r]
    S = 2 * r + 20
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = S / 2
    d.ellipse([c - r - 7, c - r - 7, c + r + 7, c + r + 7], fill=NAVY)
    d.ellipse([c - r, c - r, c + r, c + r], fill=(150, 104, 0))  # kenar
    for i in range(64):  # tirtikli coin kenari
        a = 2 * math.pi * i / 64
        d.line([(c + (r - 2) * math.cos(a), c + (r - 2) * math.sin(a)),
                (c + (r - 15) * math.cos(a), c + (r - 15) * math.sin(a))], fill=(205, 150, 20), width=5)
    ri = r - 17
    for k in range(40):  # sol ustten isikli degrade
        f = k / 39
        rr = ri * (1 - 0.6 * f)
        ox, oy = -ri * 0.28 * f, -ri * 0.3 * f
        col = (int(232 + 23 * f), int(168 + 62 * f), int(28 + 90 * f))
        d.ellipse([c + ox - rr, c + oy - rr, c + ox + rr, c + oy + rr], fill=col)
    d.ellipse([c - ri, c - ri, c + ri, c + ri], outline=(176, 125, 0), width=6)
    d.ellipse([c - ri + 16, c - ri + 16, c + ri - 16, c + ri - 16], outline=(206, 150, 18), width=3)
    _MASKOT_GOVDE[r] = im
    return im


def maskot_ciz(t, kosu=False, konus=0.0, bak=0.0, kol="normal", kirp=False, gozluk=0.0, ifade="havali", tekme=0.0):
    """'Jeton': kanalin maskotu. Hedef kitle yetiskin oyuncular: havali, hafif alayci.
    2 kat buyuk cizilip kucultulur (puruzsuz kenar). gozluk: 0 yok .. 1 tam takili."""
    Z = 2
    S = 300
    im = Image.new("RGBA", (S * Z, (S + 70) * Z), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def P(x, y):
        return (x * Z, y * Z)

    def ln(pts, col, w):
        d.line([P(*q) for q in pts], fill=col, width=int(w * Z), joint="curve")
        for q in (pts[0], pts[-1]):
            rr = w * Z / 2
            d.ellipse([q[0] * Z - rr, q[1] * Z - rr, q[0] * Z + rr, q[1] * Z + rr], fill=col)

    def el(x, y, rr, fill, out=NAVY, w=4):
        d.ellipse([(x - rr) * Z, (y - rr) * Z, (x + rr) * Z, (y + rr) * Z], fill=fill, outline=out, width=int(w * Z))

    cx, cy, r = S / 2, 132, 90
    sal = math.sin(t * 18) if kosu else 0.0
    # bacaklar + kramponlar (tekme: on bacak topa vurur)
    yon = 8 if bak >= 0 else -8
    for i, bx in enumerate((cx - 28, cx + 28)):
        a = (sal if i == 0 else -sal) * 0.65
        if tekme > 0 and i == (0 if bak < 0 else 1):
            a = (-1 if bak < 0 else 1) * 1.25 * tekme
        ex, ey = bx + 58 * math.sin(a), cy + r + 70 * math.cos(a)
        ln([(bx, cy + r - 10), (ex, ey)], NAVY, 13)
        d.rounded_rectangle([(ex - 26 + yon) * Z, (ey - 16) * Z, (ex + 26 + yon) * Z, (ey + 10) * Z], radius=12 * Z,
                            fill=(24, 26, 34), outline=NAVY, width=4 * Z)
        d.line([P(ex - 18 + yon, ey - 6), P(ex + 14 + yon, ey - 10)], fill=(57, 255, 136), width=4 * Z)
        for k in (-16, -4, 8, 18):  # krampon disleri
            d.rectangle([(ex + k + yon - 2) * Z, (ey + 9) * Z, (ex + k + yon + 3) * Z, (ey + 15) * Z], fill=(220, 225, 235))
    # arka kol (kollar bagli pozunda govdenin onunde cizilir)
    def kol_ciz(sx, sy, mx, my, ex, ey):
        ln([(sx, sy), (mx, my), (ex, ey)], NAVY, 12)
        el(ex, ey, 15, (40, 44, 58), NAVY, 3)
    if kol not in ("bagli",):
        if kol == "salla":
            w = math.sin(t * 11) * 0.5
            kol_ciz(cx - r + 8, cy + 18, cx - r - 24, cy + 50, cx - r - 30, cy + 78)
            kol_ciz(cx + r - 8, cy + 10, cx + r + 34, cy - 10, cx + r + 40 + 30 * math.sin(w), cy - 60)
        elif kol == "jest":
            a1, a2 = math.sin(t * 7), math.sin(t * 7 + 2.3)
            kol_ciz(cx - r + 8, cy + 10, cx - r - 36, cy + 10 + 14 * a1, cx - r - 62, cy - 20 + 36 * a1)
            kol_ciz(cx + r - 8, cy + 10, cx + r + 36, cy + 10 + 14 * a2, cx + r + 62, cy - 20 + 36 * a2)
        elif kol == "isaret":
            kol_ciz(cx - r + 8, cy + 8, cx - r - 40, cy - 6, cx - r - 82, cy - 30)
            kol_ciz(cx + r - 8, cy + 18, cx + r + 22, cy + 44, cx + r + 18, cy + 76)
        elif kol == "yukari":
            kol_ciz(cx - r + 8, cy + 4, cx - r - 28, cy - 30, cx - r - 30, cy - 88)
            kol_ciz(cx + r - 8, cy + 4, cx + r + 28, cy - 30, cx + r + 30, cy - 88)
        else:  # kosu / normal
            kol_ciz(cx - r + 8, cy + 14, cx - r - 26, cy + 40 - 20 * sal, cx - r - 30 - 18 * sal, cy + 70)
            kol_ciz(cx + r - 8, cy + 14, cx + r + 26, cy + 40 + 20 * sal, cx + r + 30 + 18 * sal, cy + 70)
    # coin kalinligi (3B gorunsun)
    d.ellipse([(cx - r - 7 + 11) * Z, (cy - r - 7 + 4) * Z, (cx + r + 7 + 11) * Z, (cy + r + 7 + 4) * Z], fill=NAVY)
    d.ellipse([(cx - r + 11) * Z, (cy - r + 4) * Z, (cx + r + 11) * Z, (cy + r + 4) * Z], fill=(120, 82, 0))
    # kulaklik bandi (govdenin arkasinda, altta gorunur)
    d.arc([(cx - 74) * Z, (cy + 10) * Z, (cx + 74) * Z, (cy + r + 26) * Z], 20, 160, fill=(28, 30, 40), width=9 * Z)
    # govde
    g = _maskot_govde(r * Z)
    im.alpha_composite(g, (int(cx * Z - g.width / 2), int(cy * Z - g.height / 2)))
    # alnindaki ter bandi (coin'in icine kirpilir)
    bant = Image.new("RGBA", im.size, (0, 0, 0, 0))
    db = ImageDraw.Draw(bant)
    db.rectangle([0, (cy - 74) * Z, im.width, (cy - 54) * Z], fill=(57, 255, 136))
    db.rectangle([0, (cy - 74) * Z, im.width, (cy - 70) * Z], fill=(30, 160, 90))
    db.text(((cx + 44) * Z, (cy - 64) * Z), "F10", font=anton(15 * Z), fill=NAVY, anchor="mm")
    maske = Image.new("L", im.size, 0)
    ImageDraw.Draw(maske).ellipse([(cx - r + 3) * Z, (cy - r + 3) * Z, (cx + r - 3) * Z, (cy + r - 3) * Z], fill=255)
    bant.putalpha(ImageChops.multiply(bant.getchannel("A"), maske))
    im.alpha_composite(bant)
    # kenar isigi
    d.arc([(cx - r + 4) * Z, (cy - r + 4) * Z, (cx + r - 4) * Z, (cy + r - 4) * Z], 200, 255, fill=(255, 250, 220), width=4 * Z)
    # boyundaki kulaklik kaplari
    for hx in (cx - 70, cx + 70):
        d.rounded_rectangle([(hx - 16) * Z, (cy + 58) * Z, (hx + 16) * Z, (cy + 96) * Z], radius=12 * Z, fill=(28, 30, 40), outline=NAVY, width=3 * Z)
        d.rounded_rectangle([(hx - 8) * Z, (cy + 66) * Z, (hx + 8) * Z, (cy + 88) * Z], radius=6 * Z, fill=(57, 255, 136))
    # yuz
    px = 6 * bak
    ex1, ex2, ey = cx - 32, cx + 32, cy - 14
    if gozluk < 0.99:
        for j, ex in enumerate((ex1, ex2)):
            if kirp:
                d.line([P(ex - 15, ey + 4), P(ex + 15, ey + 4)], fill=NAVY, width=6 * Z)
                continue
            acik = ifade == "sasir"
            hh = 22 if acik else 17
            d.ellipse([(ex - 18) * Z, (ey - hh) * Z, (ex + 18) * Z, (ey + hh) * Z], fill=WHITE, outline=NAVY, width=4 * Z)
            d.ellipse([(ex - 9 + px) * Z, (ey - 8) * Z, (ex + 9 + px) * Z, (ey + 10) * Z], fill=(30, 22, 10))
            d.ellipse([(ex - 4 + px) * Z, (ey - 5) * Z, (ex + 1 + px) * Z, (ey) * Z], fill=WHITE)
            if not acik:  # yari kapali goz kapagi: umursamaz bakis
                kapak = 0.45 if ifade in ("havali", "bikkin") else 0.25
                d.chord([(ex - 19) * Z, (ey - hh - 1) * Z, (ex + 19) * Z, (ey + hh + 1) * Z], 180, 360, fill=(240, 190, 56))
                d.rectangle([(ex - 19) * Z, (ey - hh - 1) * Z, (ex + 19) * Z, (ey - hh + 2 * hh * kapak) * Z], fill=(240, 190, 56))
                d.line([P(ex - 18, ey - hh + 2 * hh * kapak), P(ex + 18, ey - hh + 2 * hh * kapak)], fill=NAVY, width=4 * Z)
        # kaslar: biri kalkik (alayci)
        kalk = 10 if ifade in ("havali", "alayci") else 16 if ifade == "sasir" else 2
        d.line([P(ex1 - 18, ey - 30), P(ex1 + 16, ey - 34)], fill=NAVY, width=6 * Z)
        d.line([P(ex2 - 16, ey - 34 - kalk), P(ex2 + 18, ey - 28 - kalk)], fill=NAVY, width=6 * Z)
    if gozluk > 0.01:  # gunes gozlugu yukaridan iner
        gy = ey - 160 * (1 - ease_out(gozluk))
        for ex in (ex1, ex2):
            d.rounded_rectangle([(ex - 26) * Z, (gy - 15) * Z, (ex + 26) * Z, (gy + 17) * Z], radius=9 * Z, fill=(14, 16, 22), outline=NAVY, width=3 * Z)
            d.line([P(ex - 16, gy - 8), P(ex - 4, gy - 8)], fill=(120, 130, 150), width=3 * Z)
        d.line([P(ex1 + 26, gy - 6), P(ex2 - 26, gy - 6)], fill=(14, 16, 22), width=5 * Z)
    # agiz: yan gulus / konusurken dis ve dil
    my = cy + 30
    if konus > 0.05:
        h = 8 + 22 * konus
        d.chord([(cx - 24) * Z, (my - h * 0.4) * Z, (cx + 18) * Z, (my + h) * Z], 0, 180, fill=(70, 18, 18), outline=NAVY, width=4 * Z)
        d.rectangle([(cx - 16) * Z, (my + h * 0.3 - 1) * Z, (cx + 10) * Z, (my + h * 0.3 + 6) * Z], fill=WHITE)
        d.ellipse([(cx - 10) * Z, (my + h * 0.55) * Z, (cx + 8) * Z, (my + h) * Z], fill=(220, 90, 100))
    elif ifade == "sasir":
        el(cx - 2, my + 10, 9, (70, 18, 18), NAVY, 4)
    else:
        # yan gulus: sag kose yukari
        d.line([P(cx - 30, my + 6), P(cx - 6, my + 12), P(cx + 16, my + 8), P(cx + 30, my - 6)], fill=NAVY, width=7 * Z, joint="curve")
        d.line([P(cx + 26, my - 10), P(cx + 34, my - 2)], fill=NAVY, width=5 * Z)
    # kollar bagli (havali bekleme pozu): govdenin onunde
    if kol == "bagli":
        ln([(cx - r + 2, cy + 18), (cx - 26, cy + 64), (cx + 40, cy + 54)], NAVY, 14)
        ln([(cx + r - 2, cy + 18), (cx + 26, cy + 70), (cx - 40, cy + 60)], NAVY, 14)
        el(cx + 44, cy + 52, 15, (40, 44, 58), NAVY, 3)
        el(cx - 44, cy + 58, 15, (40, 44, 58), NAVY, 3)
    return im.resize((S, S + 70), Image.LANCZOS)


def konfeti_ciz(img, t, x0, y0, tohum, adet=46, guc=1.0):
    """Patlayan konfeti: t = patlamadan beri gecen sure (sn)."""
    if not 0 <= t < 1.6:
        return
    rnd = random.Random(tohum)
    d = ImageDraw.Draw(img)
    renk = [(255, 214, 64), (57, 255, 136), (245, 248, 255), (255, 120, 90), (110, 170, 255)]
    for i in range(adet):
        a = rnd.uniform(-math.pi * 0.95, -math.pi * 0.05)
        v = rnd.uniform(500, 1100) * guc
        x = x0 + math.cos(a) * v * t
        y = y0 + math.sin(a) * v * t + 900 * t * t
        don = t * rnd.uniform(8, 16) + i
        L = rnd.uniform(9, 16)
        dx, dy = math.cos(don) * L, math.sin(don) * L * 0.5
        d.line([(x - dx, y - dy), (x + dx, y + dy)], fill=renk[i % len(renk)], width=7)


def huzme_ciz(img, x, y, t, guc=1.0):
    """Walkout isik huzmeleri: maskotun arkasindan yukari dogru."""
    if guc <= 0:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(6):
        a = -math.pi / 2 + (i - 2.5) * 0.22 + 0.05 * math.sin(t * 3 + i)
        L = 1300
        w = 0.05
        d.polygon([(x, y), (x + L * math.cos(a - w), y + L * math.sin(a - w)), (x + L * math.cos(a + w), y + L * math.sin(a + w))],
                  fill=(255, 220, 110, int(70 * guc)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(10)))


def top_ciz(boy=64):
    Z = 3
    S = boy * Z
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, r = S / 2, S / 2 - 3 * Z
    d.ellipse([c - r, c - r, c + r, c + r], fill=(250, 250, 250), outline=NAVY, width=3 * Z)
    def bes(cx, cy, rr, don=0):
        return [(cx + rr * math.cos(don - math.pi / 2 + i * 2 * math.pi / 5), cy + rr * math.sin(don - math.pi / 2 + i * 2 * math.pi / 5)) for i in range(5)]
    d.polygon(bes(c, c, r * 0.32), fill=(25, 28, 38))
    for i in range(5):
        a = -math.pi / 2 + i * 2 * math.pi / 5
        px, py = c + r * 0.82 * math.cos(a), c + r * 0.82 * math.sin(a)
        d.polygon(bes(px, py, r * 0.22, a + math.pi), fill=(25, 28, 38))
        d.line([(c + r * 0.32 * math.cos(a), c + r * 0.32 * math.sin(a)), (c + r * 0.62 * math.cos(a), c + r * 0.62 * math.sin(a))], fill=(25, 28, 38), width=2 * Z)
    m = Image.new("L", (S, S), 0)
    ImageDraw.Draw(m).ellipse([c - r, c - r, c + r, c + r], fill=255)
    im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
    d2 = ImageDraw.Draw(im)
    d2.ellipse([c - r, c - r, c + r, c + r], outline=NAVY, width=3 * Z)
    d2.ellipse([c - r * 0.55, c - r * 0.7, c - r * 0.15, c - r * 0.35], fill=(255, 255, 255, 170))
    return im.resize((boy, boy), Image.LANCZOS)


def paket_ciz(boy=150):
    im = Image.new("RGBA", (boy, int(boy * 1.35)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w, h = im.size
    d.rounded_rectangle([4, 4, w - 4, h - 4], radius=16, fill=(255, 197, 49), outline=NAVY, width=6)
    d.rounded_rectangle([16, 16, w - 16, h - 16], radius=10, outline=(176, 125, 0), width=4)
    d.polygon([(w * 0.5, h * 0.22), (w * 0.62, h * 0.45), (w * 0.85, h * 0.47), (w * 0.67, h * 0.62), (w * 0.74, h * 0.85),
               (w * 0.5, h * 0.72), (w * 0.26, h * 0.85), (w * 0.33, h * 0.62), (w * 0.15, h * 0.47), (w * 0.38, h * 0.45)],
              fill=(255, 240, 170), outline=(176, 125, 0))
    d.text((w / 2, h * 0.92), "FUT", font=anton(int(boy * 0.16)), fill=NAVY, anchor="mm")
    return im


def balon_ciz(metin, olcek=1.0):
    f = mont(int(36 * olcek) or 1, 900)
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    tw = tmp.textlength(metin, font=f)
    w, h = int(tw + 56 * olcek), int(84 * olcek)
    im = Image.new("RGBA", (w + 10, h + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, w + 4, h + 4], radius=int(30 * olcek), fill=WHITE, outline=NAVY, width=5)
    d.polygon([(w - 70 * olcek, h), (w - 30 * olcek, h), (w - 20 * olcek, h + 34)], fill=WHITE)
    d.line([(w - 70 * olcek, h + 3), (w - 20 * olcek, h + 34), (w - 30 * olcek, h + 3)], fill=NAVY, width=5)
    d.text((w / 2 + 4, h / 2 + 4), metin, font=f, fill=NAVY, anchor="mm")
    return im


class Cizer:
    def __init__(self, veri, toplam):
        random.seed(7)
        self.v = veri
        self.B = veri["bolumler"]
        self.cizgi = veri.get("stil") == "cizgi"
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
        self.isin = self._isin()
        if self.cizgi:
            self.panel_v = [self._panel_tahta(k) for k in range(3)]
            self.saha_v = [self._saha_tahta(k) for k in range(3)]
            self.panel, self.saha = self.panel_v[0], self.saha_v[0]
            self.karalama_v = []
            for k in range(3):
                rnd = random.Random(100 + k)
                self.karalama_v.append([(tebesir_karalama(130, t, random.Random(hash(t) % 97 + k)), xy)
                                        for t, xy in (("top", (W - 200, 150)), ("yildiz", (70, 1690)),
                                                      ("ok", (W - 210, 1680)), ("unlem", (440, 160)))])
        # gercek oyun goruntuleri (EA resmi): varsa animasyonlu arka planin yerine gecer
        self.ea = []
        for yol in (veri.get("_ea_resimler") or [])[:6]:
            try:
                im = Image.open(yol).convert("RGB")
                hs = int(H * 1.12)
                self.ea.append(im.resize((int(im.width * hs / im.height), hs), Image.LANCZOS))
            except Exception as e:
                print("ea gorsel acilamadi:", e)
        if self.ea or any(b.get("_vid_kareler") for b in self.B):
            self.cizgi = False
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            for y in range(H):  # ust ve alt koyu (yazilar okunsun), orta acik
                if y < 620:
                    a = 0.82 - 0.5 * (y / 620)
                elif y > 1250:
                    a = 0.3 + 0.62 * clamp((y - 1250) / 420)
                else:
                    a = 0.3
                od.line([(0, y), (W, y)], fill=(4, 8, 18, int(255 * a)))
            self.ea_ust = ov
        for b in self.B:
            g = b.get("gorsel") or {}
            if g.get("tur") in ("mac", "taktik", "dizilis"):
                yazi = tr_upper(str(g.get("yazi") or g.get("eylem") or ""))
                if g.get("tuslar"):
                    b["gorsel"] = {"tur": "kumanda", "tuslar": g["tuslar"], "eylem": yazi[:20]}
                else:
                    b["gorsel"] = {"tur": "buyuk", "metin": yazi or tr_upper(str(g.get("dizilis") or b.get("baslik", "")))}
        self.yabanci = set()
        for b in self.B:
            g = b.get("gorsel") or {}
            for alan in ("ad", "kart"):
                for w in re.findall(r"[A-Za-zÀ-ÿ']+", str(g.get(alan, ""))):
                    if w.isascii():
                        self.yabanci.add(w.lower())

    # ---------- sabit katmanlar
    def _isin(self):
        """Arkada donen isik huzmeleri (bir kez cizilir, her karede dondurulur)."""
        S = 700
        if getattr(self, "cizgi", False):
            im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            rnd = random.Random(3)
            for i in range(18):
                a = 2 * math.pi * i / 18
                r0, r1 = S * 0.3, S * (0.43 + 0.05 * (i % 2))
                tebesir_cizgi(d, [(S / 2 + r0 * math.cos(a), S / 2 + r0 * math.sin(a)),
                                  (S / 2 + r1 * math.cos(a), S / 2 + r1 * math.sin(a))], rnd, 7,
                              TEBESIR_SARI if i % 2 else TEBESIR, alfa=170)
            return _tebesir_doku(im)
        im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for i in range(14):
            a0 = i * 360 / 14
            d.pieslice([0, 0, S, S], a0, a0 + 9, fill=(120, 255, 180, 34))
        m = Image.new("L", (S, S), 0)
        ImageDraw.Draw(m).ellipse([0, 0, S, S], fill=255)
        m = m.filter(ImageFilter.GaussianBlur(S // 6))
        im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
        return im.filter(ImageFilter.GaussianBlur(4))

    def _isin_ciz(self, img, tt, cx, cy, boy, guc=1.0):
        r = self.isin.rotate(tt * 14 % 360, resample=Image.BILINEAR)
        r = r.resize((boy, boy), Image.BILINEAR)
        if guc < 1:
            r.putalpha(r.getchannel("A").point(lambda v: int(v * guc)))
        img.alpha_composite(r, (int(cx - boy / 2), int(cy - boy / 2)))

    def _konusuyor(self, tt):
        return any(w[0] <= tt < w[1] for w in self.kel)

    def _top(self, img, x, y, boy=64):
        if not hasattr(self, "_toplar"):
            self._toplar = {}
        if boy not in self._toplar:
            self._toplar[boy] = top_ciz(boy)
        t = self._toplar[boy].rotate((x * 1.7) % 360, resample=Image.BICUBIC)
        img.alpha_composite(t, (int(x - boy / 2), int(y - boy / 2)))

    def _coin_yagmuru(self, img, u, tohum):
        """Kart kapilinca ustune FUT coin'leri yagar."""
        rnd = random.Random(70 + tohum)
        d = ImageDraw.Draw(img)
        for i in range(22):
            gecikme = rnd.uniform(0, 0.8)
            t = u - gecikme
            if t < 0:
                continue
            x = rnd.uniform(BX + 40, W - 40)
            y = BY - 40 + 1500 * t * t + 260 * t
            if y > 1460:
                continue
            r = rnd.uniform(16, 26)
            w = abs(math.cos(t * rnd.uniform(6, 12) + i)) * r
            d.ellipse([x - w - 2, y - r - 2, x + w + 2, y + r + 2], fill=NAVY)
            d.ellipse([x - w, y - r, x + w, y + r], fill=ALTIN)
            if w > 8:
                d.ellipse([x - w * 0.6, y - r * 0.6, x + w * 0.6, y + r * 0.6], outline=ALTIN_KOYU, width=3)

    def _maskot(self, img, tt, b, si):
        """Jeton: paket acar (walkout), top sektirir, listede maddelere sut atar, karti kapar, TAKIP ET'e sutla basar.
        Hic durmaz: konusurken el kol hareketi, susunca top sektirir; ziplarken uzar, inince basilir."""
        ls = tt - b["start"]
        tur = str((b.get("gorsel") or {}).get("tur", "buyuk"))
        if tur in ("taktik", "dizilis", "mac") or not VIDEO_AYAR.get("maskot", True):
            return
        ev_x, ev_y = W - 150, 1410  # ayaklarin yeri
        x, y, kosu, kol, bak = ev_x, ev_y, False, None, -0.6
        don = 0.0
        gozluk, ifade, tekme = 0.0, "havali", 0.0
        egim, ziplama, flip = 0.0, None, 1.0
        sonra = []  # maskottan sonra cizilecek efektler
        balon = tr_upper(str(b.get("maskot") or "").strip())[:28]
        if si == 0 and self.v.get("maskot_balon"):  # Telegram'dan verilen soz
            balon = tr_upper(str(self.v["maskot_balon"]))[:28]
        if tur == "oyuncu" and not balon:
            balon = ["WALKOUT GELDİ", "BU KART SBC'YE GİTMEZ", "TOTW KAÇMAZ"][si % 3]
        konusuyor = self._konusuyor(tt)
        vurus = math.pi * tt * 118 / 60

        def kos(x0, x1, t0, t1):
            return x0 + (x1 - x0) * ease_io(clamp((ls - t0) / (t1 - t0)))

        sektir = False
        if ls < 0.6:  # coin gibi donerek, sekerek gelir
            x = W + 170 + (ev_x - W - 170) * ease_out(clamp(ls / 0.6))
            y = ev_y - 70 * abs(math.sin(ls * math.pi * 2.5))
            flip, bak = abs(math.cos(ls * math.pi * 3)), -1
        elif tur == "buyuk" and si == 0 and ls < 2.6:  # PAKET ACILISI
            bak = -0.3
            if ls < 1.2:
                kol, ifade = "yukari", "sasir"
                py = ev_y - 330 - (1 - ease_out(clamp((ls - 0.6) / 0.4))) * 700
                titre = 10 * math.sin(ls * 80) if ls > 1.0 else 0
                pk = paket_ciz(150)
                sonra.append(lambda im, px=x + titre, py=py, pk=pk: im.alpha_composite(pk, (int(px - pk.width / 2), int(py - pk.height / 2))))
            else:
                u = ls - 1.2
                kol, ifade = ("yukari" if u < 0.7 else "jest"), "havali"
                gozluk = clamp((u - 0.15) / 0.35)
                y = ev_y - 40 * abs(math.sin(u * 7)) * clamp(1 - u)
                huzme_ciz(img, x, ev_y - 200, tt, clamp(1 - u / 1.4))
                sonra.append(lambda im, u=u: konfeti_ciz(im, u, x, ev_y - 330, 11 + si))
                if u < 1.2:
                    k = back_out(clamp(u / 0.3))
                    sonra.append(lambda im, k=k: ImageDraw.Draw(im).text((W / 2, BY + BH - 120), "WALKOUT!",
                                 font=anton(int(120 * k) or 1), fill=ALTIN, anchor="mm", stroke_width=8, stroke_fill=NAVY))
        elif tur == "oyuncu" and ls < 2.2:  # KARTI KAPAR
            hedef = W / 2 + 250
            if ls < 1.0:
                x, kosu, bak, egim = kos(ev_x, hedef, 0.6, 1.0), True, -1, 9
            elif ls < 1.5:
                u = (ls - 1.0) / 0.5
                x, y, kol, bak = hedef, ev_y - 200 * math.sin(math.pi * u), "yukari", -1
                ifade = "sasir" if ls < 1.2 else "havali"
                gozluk = clamp((ls - 1.2) / 0.35)
                ziplama = (1.0, 0.5)
            else:
                x, kosu, bak, gozluk, egim = kos(hedef, ev_x, 1.5, 2.2), True, 1, 1.0, -9
            sonra.append(lambda im: konfeti_ciz(im, ls - 1.25, W / 2 + 180, 900, 21 + si, 40))
        if tur == "oyuncu" and 1.3 < ls < 3.4:  # coin yagmuru
            sonra.append(lambda im, u=ls - 1.3: self._coin_yagmuru(im, u, si))
        elif tur == "kapanis" and ls < 2.1 and getattr(self, "_buton", None):  # TAKIP ET'E SUT
            bxc, byc = self._buton
            bxc -= 60
            gozluk, bak = 1.0, -1
            ax, ay = x - 70, ev_y - 30
            if ls < 0.85:
                kol, ifade = "normal", "alayci"
                sonra.append(lambda im: self._top(im, ax + 10, ay))
                tekme = clamp((ls - 0.7) / 0.15)
            elif ls < 1.1:
                u = ease_io((ls - 0.85) / 0.25)
                tekme, kol = 1.0, "yukari"
                tx, ty = ax + (bxc - ax) * u, ay + (byc - ay) * u - 160 * math.sin(math.pi * u)
                sonra.append(lambda im, tx=tx, ty=ty: self._top(im, tx, ty))
            else:
                u = ls - 1.1
                kol, ifade = "yukari", "havali"
                if 0.35 < u < 0.9:  # gol sevinci: geriye takla
                    v = (u - 0.35) / 0.55
                    y = ev_y - 230 * math.sin(math.pi * v)
                    don = 360 * ease_io(v)
                    ziplama = (1.45, 0.55)
                tx, ty = bxc + 260 * u, byc - 300 * u + 1400 * u * u
                sonra.append(lambda im, tx=tx, ty=ty: self._top(im, tx, ty))
                sonra.append(lambda im, u=u: konfeti_ciz(im, u, bxc, byc, 31, 50))
        else:
            gozluk = 1.0 if tur in ("oyuncu", "kapanis") or (tur == "buyuk" and si == 0) else 0.0
            if tur == "liste":  # MADDELERE SUT
                g = b.get("gorsel") or {}
                n = max(1, min(4, len(g.get("maddeler") or [1])))
                sure = max(0.5, b["end"] - b["start"])
                bloc_h = (BH - 80) / n
                t0lar = [b["start"] + 0.25 + i * sure * 0.75 / n for i in range(n)]
                aktif = max([i for i in range(n) if tt >= t0lar[i] - 0.3] or [0])
                hy = [min(ev_y, BY + 40 + i * bloc_h + bloc_h / 2 + 150) for i in range(n)]
                k = ease_io(clamp((tt - t0lar[aktif] + 0.6) / 0.3)) if aktif > 0 else 1
                y = hy[max(0, aktif - 1)] + (hy[aktif] - hy[max(0, aktif - 1)]) * k - 40 * math.sin(math.pi * k)
                kol, ifade, bak = "normal", "alayci", -1
                dt = tt - t0lar[aktif]
                if -0.3 < dt < 0.05:
                    tekme = clamp((dt + 0.3) / 0.25)
                if -0.05 < dt < 0.3:
                    u = ease_out((dt + 0.05) / 0.35)
                    sx0, sy0 = x - 80, y - 40
                    hx, hy_ = BX + 70, BY + 40 + aktif * bloc_h + bloc_h / 2
                    tx, ty = sx0 + (hx - sx0) * u, sy0 + (hy_ - sy0) * u - 120 * math.sin(math.pi * u)
                    sonra.append(lambda im, tx=tx, ty=ty: self._top(im, tx, ty, 56))
                if 0.25 < dt < 0.9:
                    sonra.append(lambda im, dt=dt, a=aktif: konfeti_ciz(im, dt - 0.25, BX + 70, BY + 40 + a * bloc_h + bloc_h / 2, 40 + a, 16, 0.5))
            elif tur == "buyuk" and si > 0 and 0.6 <= ls < 1.6:  # ROVASATA
                v = clamp((ls - 0.6) / 0.6)
                y = ev_y - 240 * math.sin(math.pi * v)
                don = -300 * ease_io(v) if v < 1 else 0
                tekme, kol, ifade, bak = (1.0 if 0.35 < v < 0.75 else 0.0), "yukari", "sasir" if v < 0.4 else "havali", -1
                ziplama = (0.6, 0.6)
                if ls >= 0.95:  # top yaziya gider
                    u = clamp((ls - 0.95) / 0.3)
                    hx, hy_ = W / 2 + 120, BY + BH / 2
                    tx, ty = x - 40 + (hx - x + 40) * u, ev_y - 260 + (hy_ - ev_y + 260) * u - 90 * math.sin(math.pi * u)
                    if u < 1:
                        sonra.append(lambda im, tx=tx, ty=ty: self._top(im, tx, ty))
                    else:
                        sonra.append(lambda im: konfeti_ciz(im, ls - 1.25, W / 2 + 120, BY + BH / 2, 51 + si, 30))
            elif tur == "buyuk":
                kol, ifade = "isaret", "havali"
                y = ev_y - 30 * abs(math.sin(vurus))
            if kol is None:
                if konusuyor:  # konusurken el kol hareketi
                    kol = "jest"
                    y = ev_y - 12 * abs(math.sin(vurus))
                    x = ev_x + 12 * math.sin(vurus / 2)
                    egim = 5 * math.sin(vurus / 2)
                else:  # susunca top sektirir
                    kol, sektir = "normal", True
        if kol is None:
            kol = "normal"
        if sektir:
            per = 0.5
            u = (tt % per) / per
            tekme = clamp(1 - u / 0.18) * 0.6
            sonra.append(lambda im, u=u: self._top(im, x - 60, ev_y - 40 - 330 * 4 * u * (1 - u), 56))
        konus = (0.5 + 0.5 * math.sin(tt * 26)) if konusuyor else 0.0
        kirp = (tt % 3.1) < 0.12
        m = maskot_ciz(tt, kosu, konus, bak, "normal" if kosu else kol, kirp, gozluk, ifade, tekme)
        sc = 0.95
        mw, mh = m.width * sc, m.height * sc
        sx_, sy_ = 1.0, 1.0
        if ziplama:
            u = (ls - ziplama[0]) / ziplama[1]
            if 0 < u < 0.15 or u > 0.9:
                sx_, sy_ = 1.12, 0.86
            elif 0.15 <= u <= 0.9:
                sx_, sy_ = 0.92, 1.1
        elif not kosu:
            nb = abs(math.sin(vurus))
            sx_, sy_ = 1 + 0.05 * (1 - nb), 1 - 0.05 * (1 - nb)
        sx_ *= max(0.12, flip)
        m = m.resize((max(2, int(mw * sx_)), max(2, int(mh * sy_))), Image.BILINEAR)
        ayak = 304 * sc * sy_
        if abs(don) > 0.5:  # takla: govdenin ortasi etrafinda doner
            m2 = m.rotate(don, resample=Image.BICUBIC, expand=True)
            ayak = ayak + (m2.height - m.height) / 2
            m = m2
        elif abs(egim) > 0.5:
            m2 = m.rotate(egim, resample=Image.BICUBIC, expand=True, center=(m.width / 2, ayak))
            ayak += (m2.height - m.height) / 2
            m = m2
        yuk = clamp((ev_y - y) / 250)
        gw = int(180 * (1 - 0.5 * yuk))
        gl = Image.new("RGBA", (gw, 36), (0, 0, 0, 0))
        ImageDraw.Draw(gl).ellipse([0, 0, gw, 36], fill=(0, 0, 0, int(90 * (1 - 0.6 * yuk))))
        img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(6)), (int(x - gw / 2), int(ev_y - 14)))
        img.alpha_composite(m, (int(x - m.width / 2), int(y - ayak)))
        if kosu:
            dh = ImageDraw.Draw(img)
            yon = 1 if bak < 0 else -1
            for j in range(3):
                lx = x + yon * (m.width * 0.45 + 20 + 14 * j)
                ly = y - ayak * (0.35 + 0.18 * j)
                dh.line([(lx, ly), (lx + yon * (70 - 15 * j), ly)], fill=(235, 240, 255), width=5)
        for f in sonra:
            f(img)
        if tur == "oyuncu" and 1.25 < ls < 2.1:
            u = (ls - 1.25) / 0.85
            f = anton(int(90 + 20 * back_out(clamp(u / 0.3))))
            ImageDraw.Draw(img).text((W / 2 + 60, 1010 - 150 * u), "+1", font=f, fill=ALTIN, anchor="mm",
                                     stroke_width=6, stroke_fill=NAVY)
        b0 = (2.25 if tur == "oyuncu" else 2.2 if tur == "kapanis" else 2.6 if (tur == "buyuk" and si == 0)
              else 1.7 if tur == "buyuk" else 0.75)
        if balon and b0 < ls < b0 + 2.6:
            k = back_out(clamp((ls - b0) / 0.3))
            bl = balon_ciz(balon)
            if k < 0.98 or k > 1.02:
                bl = bl.resize((max(1, int(bl.width * k)), max(1, int(bl.height * k))), Image.BILINEAR)
            bx = min(W - 24 - bl.width, x + 40 - bl.width)
            by = y - ayak + 30 * sc - bl.height
            if tur == "kapanis":
                bx, by = W - 40 - bl.width, BY + 30
            elif tur == "buyuk":
                bx, by = x - mw / 2 - bl.width + 30, y - ayak * 0.75
            img.alpha_composite(bl, (int(max(24, bx)), int(by)))

    def _kamera(self, img, tt, b):
        """Bolum basinda vurus (zoom + sarsinti), bolum boyunca yavas yaklasma."""
        ls = tt - b["start"]
        dur = max(1.0, b["end"] - b["start"])
        s = 1 + 0.035 * ease_io(clamp(ls / dur)) + 0.08 * (1 - ease_out(clamp((ls + 0.05) / 0.45)))
        amp = 12 * clamp(1 - ls / 0.35) if ls >= 0 else 0
        dx, dy = amp * math.sin(tt * 95), amp * math.cos(tt * 71)
        if s < 1.002 and amp < 0.5:
            return img
        nw, nh = int(W * s), int(H * s)
        big = img.resize((nw, nh), Image.BILINEAR)
        x0 = int((nw - W) / 2 + dx)
        y0 = int((nh - H) / 2 + dy)
        x0 = max(0, min(nw - W, x0))
        y0 = max(0, min(nh - H, y0))
        return big.crop((x0, y0, x0 + W, y0 + H))

    def _bg(self):
        if getattr(self, "cizgi", False):
            return self._bg_tahta()
        bg = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(bg)
        for y in range(H):
            k = y / H
            d.line([(0, y), (W, y)], fill=(int(9 - 5 * k), int(18 - 10 * k), int(44 - 26 * k)))
        glow = Image.new("L", (W, H), 0)
        ImageDraw.Draw(glow).ellipse([-300, -500, 900, 500], fill=70)
        glow = glow.filter(ImageFilter.GaussianBlur(200))
        bg = Image.composite(Image.new("RGB", (W, H), (40, 90, 140)), bg, glow).convert("RGBA")
        # stadyum atmosferi: projektorler, tribun, kisik saha
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        for x in (-40, W + 40):  # projektor isik konileri
            dl.polygon([(x, 150), (W / 2 - 260, 1250), (W / 2 + 260, 1250)], fill=(200, 230, 255, 16))
        rnd = random.Random(7)
        for _ in range(1400):  # tribun (seyirci silueti)
            x, y = rnd.uniform(-20, W + 20), rnd.uniform(470, 640)
            r = rnd.uniform(3, 7)
            c = rnd.randint(18, 40)
            dl.ellipse([x - r, y - r, x + r, y + r], fill=(c, c + 8, c + 26, 255))
        for _ in range(90):  # flas isiklari
            x, y = rnd.uniform(0, W), rnd.uniform(470, 640)
            dl.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 255, 255, rnd.randint(60, 200)))
        bg.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2)))
        try:
            saha = saha_resmi()
            saha.putalpha(saha.getchannel("A").point(lambda a: int(a * 0.32)))
            bg.alpha_composite(saha)
        except Exception as e:
            print("arka saha cizilemedi:", e)
        isik = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        di = ImageDraw.Draw(isik)
        for x in (90, W - 90):  # projektor parlakligi
            di.ellipse([x - 120, 120, x + 120, 260], fill=(235, 245, 255, 150))
        bg.alpha_composite(isik.filter(ImageFilter.GaussianBlur(60)))
        # okunabilirlik icin ust ve alt koyulastirma
        kar = Image.new("L", (1, H))
        for y in range(H):
            kar.putpixel((0, y), int(150 * clamp(1 - y / 420) + 170 * clamp((y - 1380) / 380)))
        bg.alpha_composite(Image.merge("RGBA", [Image.new("L", (W, H), 4)] * 3 + [kar.resize((W, H))]))
        return bg

    def _bg_tahta(self):
        bg = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(bg)
        for y in range(H):
            k = y / H
            d.line([(0, y), (W, y)], fill=(int(TAHTA[0] - 10 * k), int(TAHTA[1] - 14 * k), int(TAHTA[2] - 12 * k)))
        bg = bg.convert("RGBA")
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        rnd = random.Random(5)
        for _ in range(9):  # silinmis tebesir izleri
            x, y = rnd.uniform(-200, W), rnd.uniform(0, H)
            dl.rounded_rectangle([x, y, x + rnd.uniform(300, 700), y + rnd.uniform(60, 140)], radius=60,
                                 fill=(230, 240, 230, rnd.randint(6, 13)))
        bg.alpha_composite(lay.filter(ImageFilter.GaussianBlur(30)))
        toz = Image.effect_noise((W // 2, H // 2), 30).resize((W, H))
        tl = Image.new("RGBA", (W, H), (235, 240, 230, 0))
        tl.putalpha(toz.point(lambda v: max(0, v - 150) // 3))
        bg.alpha_composite(tl)
        # ahsap cerceve
        dc = ImageDraw.Draw(bg)
        dc.rectangle([0, 0, W - 1, H - 1], outline=(92, 62, 38), width=16)
        dc.rectangle([16, 16, W - 17, H - 17], outline=(60, 40, 24), width=4)
        return bg

    def _panel_tahta(self, k):
        b = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
        tebesir_kutu(ImageDraw.Draw(b), 14, 14, BW - 14, BH - 14, random.Random(k), 6)
        return _tebesir_doku(b)

    def _saha_tahta(self, k):
        b = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
        d = ImageDraw.Draw(b)
        rnd = random.Random(50 + k)
        tebesir_kutu(d, 30, 30, BW - 30, BH - 30, rnd, 5)
        tebesir_cizgi(d, _bol((BW / 2, 30), (BW / 2, BH - 30), 10), rnd, 4)
        tebesir_daire(d, BW / 2, BH / 2, 90, rnd, 4)
        for x0, x1 in ((30, 180), (BW - 180, BW - 30)):
            tebesir_kutu(d, x0, 170, x1, BH - 170, rnd, 4)
        return _tebesir_doku(b)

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
        sc = 1 + 0.45 * (1 - ease_out(k)) + (0.025 * math.sin((tt - b["start"]) * 7) if k > 1 else 0)
        f = anton(int(boy * sc))
        cx, cy = W / 2, BY + BH / 2
        vur = tt - b["start"] - 1.25
        if not ilk and VIDEO_AYAR.get("maskot", True) and 0 < vur < 0.4:  # rovasata topu carpti
            cx += 22 * math.sin(vur * 90) * (1 - vur / 0.4)
            sc *= 1 + 0.08 * (1 - vur / 0.4)
            f = anton(int(boy * sc))
        if not self.ea:
            self._isin_ciz(img, tt, cx, cy, 1300, clamp(k))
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
        t0lar = [b["start"] + 0.25 + i * sure * 0.75 / n for i in range(n)]
        for i, m in enumerate(maddeler):
            t0 = t0lar[i]
            k = ease_out((tt - t0) / 0.35)
            if k <= 0:
                continue
            y = BY + 40 + i * bloc_h + bloc_h / 2
            x = BX + 70 + (1 - k) * 80
            aktif = i == n - 1 or tt < t0lar[i + 1]
            if aktif:
                hl = Image.new("RGBA", (BW - 60, int(min(bloc_h - 16, 150))), (0, 0, 0, 0))
                ImageDraw.Draw(hl).rounded_rectangle([0, 0, hl.width - 1, hl.height - 1], radius=26,
                                                     fill=(57, 255, 136, int(38 * k)), outline=(57, 255, 136, int(160 * k)), width=3)
                img.alpha_composite(hl, (int(BX + 30 + (1 - k) * 80), int(y - hl.height / 2)))
                d = ImageDraw.Draw(img)
            r = 40 * back_out((tt - t0) / 0.35) * (1 + (0.08 * math.sin((tt - t0) * 8) if aktif and k >= 1 else 0))
            d.ellipse([x - r, y - r, x + r, y + r], fill=GREEN)
            d.text((x, y), str(i + 1), font=anton(int(max(1, 54 * r / 40))), fill=NAVY, anchor="mm")
            f = mont(46, 800)
            satirlar = satir_bol(d, tr_upper(m), f, BW - 360)[:2]
            if len(satirlar) == 2 and d.textlength(satirlar[1], font=f) > BW - 360:
                f = mont(38, 800)
            lh = 58
            ty = y - lh * len(satirlar) / 2
            for j, s in enumerate(satirlar):
                d.text((x + 70, ty + j * lh), s, font=f, fill=WHITE if aktif else (150, 162, 192))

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
        # pas zinciri: kaleciden hucuma top dolasir
        t_pas = b["start"] + 0.3 + len(noktalar) * 0.07 + 0.2
        if tt > t_pas and len(hatlar) >= 2:
            yol = [noktalar[0]]
            for li in range(len(hatlar)):
                adaylar = [q for q in noktalar if q[2] == li]
                yol.append(adaylar[(li * 2 + 1) % len(adaylar)])
            seg_sure = 0.55
            u = (tt - t_pas) / seg_sure
            tur = len(yol) - 1
            u = u % (tur + 1.2)
            if u < tur:
                si_ = int(u)
                fr = ease_io(u - si_)
                lay = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
                ld = ImageDraw.Draw(lay)
                for j in range(si_ + 1):
                    a_, b_ = yol[j], yol[j + 1]
                    son = fr if j == si_ else 1
                    ex, ey = a_[0] + (b_[0] - a_[0]) * son, a_[1] + (b_[1] - a_[1]) * son
                    ld.line([(a_[0], a_[1]), (ex, ey)], fill=(255, 255, 255, 150), width=6)
                img.alpha_composite(lay, (BX, BY))
                a_, b_ = yol[si_], yol[si_ + 1]
                bx_ = BX + a_[0] + (b_[0] - a_[0]) * fr
                by_ = BY + a_[1] + (b_[1] - a_[1]) * fr - 30 * math.sin(math.pi * fr)
                img.alpha_composite(self.sp_ball, (int(bx_ - self.sp_ball.width / 2), int(by_ - self.sp_ball.height / 2)))

    def _kart(self, g):
        key = json.dumps(g, sort_keys=True, ensure_ascii=False)
        if key not in self.kartlar:
            yol = g.get("resim")
            if not (yol and os.path.exists(yol)):
                # resim gelmediyse gercek karti FUT.GG'den dene; olmazsa kendi cizimimiz
                yol = futgg_kart(g.get("ad", ""), g.get("reyting", ""), g.get("kart", ""))
                if yol:
                    g["resim"] = yol
            if yol and os.path.exists(yol):
                # kullanicinin gonderdigi kart ekran goruntusu
                k = Image.open(yol).convert("RGBA")
                # kucuk ekran goruntusunu buyut (kart ekranda net ve buyuk gorunsun)
                olcek = min(640 / k.height, 560 / k.width)
                k = k.resize((int(k.width * olcek), int(k.height * olcek)), Image.LANCZOS)
                k = k.filter(ImageFilter.UnsharpMask(radius=2, percent=120, threshold=2))
                if k.getchannel("A").getextrema()[0] > 250:
                    # ekran goruntusu: koseleri yuvarla (FUT.GG karti zaten seffaf kenarli)
                    m = Image.new("L", k.size, 0)
                    ImageDraw.Draw(m).rounded_rectangle([0, 0, k.width - 1, k.height - 1], radius=26, fill=255)
                    k.putalpha(m)
            else:
                k = kart_ciz(g, kart_temasi(g.get("kart")))
                k = k.resize((int(k.width * 0.9), int(k.height * 0.9)), Image.LANCZOS)
            self.kartlar[key] = k
        return self.kartlar[key]

    def g_oyuncu(self, img, tt, b):
        g = b.get("gorsel", {})
        if not g.get("ad") or not g.get("reyting"):
            return self.g_buyuk(img, tt, {**b, "gorsel": {"metin": b.get("baslik", "")}}, False)
        p = ease_out((tt - b["start"] - 0.1) / 0.45)
        card = self._kart(g)
        ls = tt - b["start"]
        # donerek giris (kart yandan acilir)
        kf = (ls - 0.1) / 0.55
        if kf < 1:
            sx = max(0.02, abs(back_out(clamp(kf))))
            card = card.resize((max(2, int(card.width * sx)), card.height), Image.BILINEAR)
        # parlama: kartin uzerinden capraz isik gecer
        ph = ((ls - 0.75) % 2.8) / 0.55 if ls > 0.75 else -1
        if 0 <= ph <= 1:
            card = card.copy()
            band = Image.new("L", card.size, 0)
            bx = int(-card.width * 0.6 + ph * card.width * 2.0)
            ImageDraw.Draw(band).polygon([(bx, 0), (bx + 90, 0), (bx - 160, card.height), (bx - 250, card.height)], fill=150)
            band = band.filter(ImageFilter.GaussianBlur(18))
            band = ImageChops.multiply(band, card.getchannel("A"))
            card.alpha_composite(Image.merge("RGBA", (band.point(lambda v: 255),) * 3 + (band,)))
        rc = card.rotate(math.sin(tt * 2.2) * 2.5, resample=Image.BICUBIC, expand=True)
        PAD = 90
        a = Image.new("L", (rc.width + 2 * PAD, rc.height + 2 * PAD), 0)
        a.paste(rc.getchannel("A").point(lambda v: v * 110 // 255), (PAD, PAD))
        glow = Image.new("RGBA", a.size, TEMALAR[kart_temasi(g.get("kart"))][2] + (0,))
        glow.putalpha(a.filter(ImageFilter.GaussianBlur(30)))
        cx = (W - rc.width) // 2 + (int(14 * math.sin(tt * 70)) if 1.3 < ls < 1.55 else 0)
        bilgi_h = 190 if g.get("resim") else 0
        cy = int(BY + (BH - rc.height - bilgi_h) / 2 + (1 - p) * 700 + 8 * math.sin(tt * 2.6))
        self._isin_ciz(img, tt, W / 2, cy + rc.height / 2, 1350, clamp(p))
        nabiz = 0.75 + 0.25 * math.sin(tt * 5)
        if nabiz < 0.99:
            glow.putalpha(glow.getchannel("A").point(lambda v: int(v * nabiz)))
        img.alpha_composite(glow, (cx - PAD, cy - PAD))
        img.alpha_composite(rc, (cx, cy))
        if bilgi_h and p > 0.5 and ls > 0.5:
            # gercek kart resminin altina: isim, reyting/mevki/surum ve fiyat
            d = ImageDraw.Draw(img)
            y0 = cy + rc.height + 24
            ad = str(g.get("ad", "")).upper()  # yabanci isim: Turkce İ kullanma
            f_ad = anton(70)
            while d.textlength(ad, font=f_ad) > W - 160 and f_ad.size > 40:
                f_ad = anton(f_ad.size - 4)
            alt = " · ".join(x for x in [f"{g.get('reyting', '')} {tr_upper(str(g.get('mevki', '')))}".strip(),
                                         (str(g.get("kart", "")).upper() if str(g.get("kart", "")).isascii()
                                          else tr_upper(str(g.get("kart", ""))))[:26]] if x)
            fiyat = tr_upper(str(g.get("fiyat", "")))
            rakam = re.sub(r"\D", "", fiyat)
            if re.fullmatch(r"[\d.,]+", fiyat.strip()) and rakam and len(rakam) <= 9:
                # fiyat sifirdan sayarak yukselir
                kc = ease_out(clamp((ls - 0.55) / 0.9))
                fiyat = f"{int(int(rakam) * kc):,}".replace(",", ".")
            d.text((W / 2, y0 + 36), ad, font=f_ad, fill=WHITE, anchor="mm", stroke_width=4, stroke_fill=NAVY)
            if alt:
                d.text((W / 2, y0 + 92), alt, font=mont(32, 800), fill=(190, 205, 235), anchor="mm")
            if fiyat:
                f_f = anton(60)
                fw = d.textlength(fiyat, font=f_f) + 70
                d.rounded_rectangle([W / 2 - fw / 2, y0 + 118, W / 2 + fw / 2, y0 + 190], radius=22,
                                    fill=(255, 214, 64), outline=NAVY, width=4)
                d.text((W / 2, y0 + 154), fiyat, font=f_f, fill=NAVY, anchor="mm")

    def g_ekran(self, img, tt, b, i, n):
        yol = b.get("gorsel", {}).get("resim")
        if not yol or not os.path.exists(yol):
            return self.g_buyuk(img, tt, b, i == 0)
        if yol not in self.kartlar:
            r = Image.open(yol).convert("RGB")
            self.kartlar[yol] = r
        r = self.kartlar[yol]
        # toplam ekran suresi boyunca yavas yakinlasma (Ken Burns)
        t0 = self.B[0]["start"]
        t1 = self.B[-1]["start"]
        z = 1.0 + 0.12 * clamp((tt - t0) / max(1, t1 - t0))
        maxw, maxh = BW, BH + 120
        oran = min(maxw / r.width, maxh / r.height)
        gw, gh = int(r.width * oran), int(r.height * oran)
        cw, ch = r.width / z, r.height / z
        cx0, cy0 = (r.width - cw) / 2, (r.height - ch) / 2
        parca = r.crop((int(cx0), int(cy0), int(cx0 + cw), int(cy0 + ch))).resize((gw, gh), Image.BILINEAR).convert("RGBA")
        m = Image.new("L", (gw, gh), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, gw - 1, gh - 1], radius=30, fill=255)
        parca.putalpha(m)
        k = ease_out((tt - t0 + 0.2) / 0.5)
        x = (W - gw) // 2
        y = int(BY + (BH - gh) / 2 + (1 - k) * 80)
        PAD = 60
        a = Image.new("L", (gw + 2 * PAD, gh + 2 * PAD), 0)
        a.paste(m.point(lambda v: v * 120 // 255), (PAD, PAD))
        glow = Image.new("RGBA", a.size, GREEN + (0,))
        glow.putalpha(a.filter(ImageFilter.GaussianBlur(26)))
        img.alpha_composite(glow, (x - PAD, y - PAD))
        img.alpha_composite(parca, (x, y))
        ImageDraw.Draw(img).rounded_rectangle([x, y, x + gw - 1, y + gh - 1], radius=30, outline=GREEN, width=4)

    def _telefon(self):
        """Telefon govdesi + arkasindaki yesil parilti (bir kez cizilir)."""
        if "_telefon" in self.kartlar:
            return self.kartlar["_telefon"]
        PW, PH, PAD = 520, 960, 70
        lay = Image.new("RGBA", (PW + 2 * PAD, PH + 2 * PAD), (0, 0, 0, 0))
        a = Image.new("L", lay.size, 0)
        ImageDraw.Draw(a).rounded_rectangle([PAD, PAD, PAD + PW, PAD + PH], radius=62, fill=150)
        glow = Image.new("RGBA", lay.size, GREEN + (0,))
        glow.putalpha(a.filter(ImageFilter.GaussianBlur(34)))
        lay.alpha_composite(glow)
        d = ImageDraw.Draw(lay)
        d.rounded_rectangle([PAD, PAD, PAD + PW, PAD + PH], radius=62, fill=(10, 12, 18), outline=(78, 88, 110), width=4)
        d.rounded_rectangle([PAD + 6, PAD + 6, PAD + PW - 6, PAD + PH - 6], radius=56, outline=(30, 34, 44), width=3)
        self.kartlar["_telefon"] = lay
        return lay

    def g_site(self, img, tt, b):
        """Sitenin gercek sayfasi telefon ekraninda, yavasca asagi kayarak."""
        g = b.get("gorsel", {})
        yol = g.get("resim")
        if not yol or not os.path.exists(yol):
            return self.g_buyuk(img, tt, b, False)
        PW, PH, BZ, PAD, BAR = 520, 960, 16, 70, 58
        SW, SH = PW - 2 * BZ, PH - 2 * BZ
        key = "site:" + yol
        if key not in self.kartlar:
            r = Image.open(yol).convert("RGB")
            r = r.resize((SW, max(1, int(r.height * SW / r.width))), Image.LANCZOS)
            m = Image.new("L", (SW, SH), 0)
            ImageDraw.Draw(m).rounded_rectangle([0, 0, SW - 1, SH - 1], radius=48, fill=255)
            self.kartlar[key] = (r, m)
        r, m = self.kartlar[key]
        vis = SH - BAR
        sure = b["end"] - b["start"]
        span = min(max(0, r.height - vis), int(g.get("kay", 900)))
        oy = int(span * ease_io(clamp((tt - b["start"] - 0.9) / max(0.6, sure - 1.4))))
        ekran = Image.new("RGB", (SW, SH), (14, 17, 26))
        ekran.paste(r.crop((0, oy, SW, oy + vis)), (0, BAR))
        d = ImageDraw.Draw(ekran)
        d.rounded_rectangle([SW // 2 - 52, 12, SW // 2 + 52, 34], radius=11, fill=(0, 0, 0))
        adres = "futjeton.net" + ("" if g.get("sayfa", "/") == "/" else str(g.get("sayfa")))
        f = mont(21, 700)
        tw = d.textlength(adres, font=f)
        d.rounded_rectangle([SW / 2 - tw / 2 - 22, BAR - 20, SW / 2 + tw / 2 + 22, BAR - 2], radius=9, fill=(34, 39, 52))
        d.text((SW / 2, BAR - 11), adres, font=f, fill=(210, 218, 235), anchor="mm")
        k = ease_out((tt - b["start"] + 0.05) / 0.45)
        tel = self._telefon().copy()
        tel.paste(ekran, (PAD + BZ, PAD + BZ), m)
        if k < 1:
            tel.putalpha(tel.getchannel("A").point(lambda v: int(v * clamp(k))))
        img.alpha_composite(tel, ((W - PW) // 2 - PAD, 484 - PAD + int((1 - k) * 120)))

    def _kumanda_konum(self):
        cx, cy = BX + BW / 2, BY + BH / 2 - 10
        return cx, cy, {
            "L2": (cx - 255, cy - 250), "L1": (cx - 255, cy - 190), "R2": (cx + 255, cy - 250), "R1": (cx + 255, cy - 190),
            "YON": (cx - 255, cy - 40), "SOL_ANALOG": (cx - 135, cy + 95), "SAG_ANALOG": (cx + 135, cy + 95),
            "UCGEN": (cx + 255, cy - 100), "DAIRE": (cx + 315, cy - 40), "CARPI": (cx + 255, cy + 20), "KARE": (cx + 195, cy - 40),
        }

    def _kumanda_taban(self):
        if "_kumanda" in self.kartlar:
            return self.kartlar["_kumanda"]
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        cx, cy, K = self._kumanda_konum()
        govde = (24, 34, 60, 255)
        kenar = (70, 92, 140, 255)
        # omuz tuslari
        for ad in ("L2", "L1", "R2", "R1"):
            x, y = K[ad]
            w, h = (150, 44) if ad.endswith("2") else (170, 40)
            d.rounded_rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], radius=18, fill=govde, outline=kenar, width=3)
        # govde: iki tutamak + orta
        d.ellipse([cx - 420, cy - 170, cx - 90, cy + 270], fill=govde, outline=kenar, width=4)
        d.ellipse([cx + 90, cy - 170, cx + 420, cy + 270], fill=govde, outline=kenar, width=4)
        d.rounded_rectangle([cx - 330, cy - 165, cx + 330, cy + 130], radius=90, fill=govde)
        d.line([cx - 255, cy - 165, cx + 255, cy - 165], fill=kenar, width=4)
        # yon tuslari
        x, y = K["YON"]
        for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            d.rounded_rectangle([x + dx * 42 - 22, y + dy * 42 - 22, x + dx * 42 + 22, y + dy * 42 + 22], radius=6, fill=(45, 60, 95))
        # analoglar
        for ad in ("SOL_ANALOG", "SAG_ANALOG"):
            x, y = K[ad]
            d.ellipse([x - 52, y - 52, x + 52, y + 52], fill=(12, 18, 34), outline=kenar, width=3)
            d.ellipse([x - 36, y - 36, x + 36, y + 36], fill=(45, 60, 95))
        # yuz tuslari
        for ad in ("UCGEN", "DAIRE", "CARPI", "KARE"):
            x, y = K[ad]
            d.ellipse([x - 30, y - 30, x + 30, y + 30], fill=(45, 60, 95))
        self.kartlar["_kumanda"] = lay
        return lay

    def _sembol(self, d, ad, x, y, renk, r=15):
        if ad == "UCGEN":
            d.polygon([(x, y - r), (x + r, y + r * 0.8), (x - r, y + r * 0.8)], outline=renk, width=4)
        elif ad == "DAIRE":
            d.ellipse([x - r, y - r, x + r, y + r], outline=renk, width=4)
        elif ad == "CARPI":
            d.line([x - r, y - r, x + r, y + r], fill=renk, width=4)
            d.line([x - r, y + r, x + r, y - r], fill=renk, width=4)
        elif ad == "KARE":
            d.rectangle([x - r, y - r, x + r, y + r], outline=renk, width=4)

    TUS_AD = {"L1": "L1", "L2": "L2", "R1": "R1", "R2": "R2", "SOL_ANALOG": "SOL ANALOG",
              "SAG_ANALOG": "SAĞ ANALOG", "KARE": "KARE", "UCGEN": "ÜÇGEN", "DAIRE": "DAİRE",
              "CARPI": "ÇARPI", "YON": "YÖN TUŞLARI"}

    def g_kumanda(self, img, tt, b):
        if not b.get("_vid_kareler"):
            return self._g_kumanda_ciz(img, tt, b)
        # arkada gercek mac videosu varsa: kol kucuk ve altta, video gorunsun
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self._g_kumanda_ciz(lay, tt, b, etiket=False)
        bb = lay.getbbox()
        if not bb:
            return
        parca = lay.crop(bb)
        o = 0.6
        parca = parca.resize((int(parca.width * o), int(parca.height * o)), Image.LANCZOS)
        img.alpha_composite(parca, (int(W / 2 - parca.width / 2), int(1270 - parca.height)))
        self._kumanda_etiket(img, b, 1290)

    def _kumanda_tuslar(self, g):
        es = {"SAG": "SAG_ANALOG", "SOL": "SOL_ANALOG", "R3": "SAG_ANALOG", "L3": "SOL_ANALOG", "X": "CARPI",
              "LT": "L2", "RT": "R2", "LB": "L1", "RB": "R1", "Y": "UCGEN", "B": "DAIRE", "A": "CARPI"}
        tuslar = []
        for t in (g.get("tuslar") or [])[:2]:
            t = tr_upper(str(t)).replace("İ", "I").replace("Ç", "C").replace("Ğ", "G").replace("Ü", "U").replace(" ", "_")
            t = es.get(t, t)
            if t in self.TUS_AD and t not in tuslar:
                tuslar.append(t)
        return tuslar

    def _kumanda_etiket(self, img, b, y0):
        g = b.get("gorsel", {})
        tuslar = self._kumanda_tuslar(g)
        if not tuslar:
            return
        d = ImageDraw.Draw(img, "RGBA")
        yazi = "  +  ".join(self.TUS_AD[t] for t in tuslar)
        eylem = tr_upper(str(g.get("eylem", "")))[:24]
        f = mont(52, 900)
        tw = d.textlength(yazi, font=f)
        ew = d.textlength(eylem, font=mont(36, 800)) if eylem else 0
        bw = max(tw, ew) + 100
        d.rounded_rectangle([W / 2 - bw / 2, y0, W / 2 + bw / 2, y0 + (130 if eylem else 86)], radius=28,
                            fill=(5, 10, 26, 235), outline=GREEN, width=4)
        d.text((W / 2, y0 + 44), yazi, font=f, fill=WHITE, anchor="mm")
        if eylem:
            d.text((W / 2, y0 + 100), eylem, font=mont(36, 800), fill=GREEN, anchor="mm")

    def _g_kumanda_ciz(self, img, tt, b, etiket=True):
        g = b.get("gorsel", {})
        es = {"SAG": "SAG_ANALOG", "SOL": "SOL_ANALOG", "R3": "SAG_ANALOG", "L3": "SOL_ANALOG", "X": "CARPI",
              "LT": "L2", "RT": "R2", "LB": "L1", "RB": "R1", "Y": "UCGEN", "B": "DAIRE", "A": "CARPI"}
        tuslar = []
        for t in (g.get("tuslar") or [])[:2]:
            t = tr_upper(str(t)).replace("İ", "I").replace("Ç", "C").replace("Ğ", "G").replace("Ü", "U").replace(" ", "_")
            t = es.get(t, t)
            if t in self.TUS_AD and t not in tuslar:
                tuslar.append(t)
        k = ease_out((tt - b["start"] - 0.05) / 0.45)
        if k <= 0:
            return
        taban = self._kumanda_taban()
        if k < 1:
            taban = taban.copy()
            taban.putalpha(taban.getchannel("A").point(lambda a: int(a * k)))
            img.alpha_composite(taban, (0, int((1 - k) * 120)))
            return
        img.alpha_composite(taban)
        d = ImageDraw.Draw(img)
        cx, cy, K = self._kumanda_konum()
        for ad in ("UCGEN", "DAIRE", "CARPI", "KARE"):
            self._sembol(d, ad, *K[ad], (150, 170, 210) if ad not in tuslar else NAVY)
        nabiz = 0.5 + 0.5 * math.sin(tt * 7)
        for ad in tuslar:
            x, y = K[ad]
            if ad in ("L1", "L2", "R1", "R2"):
                w, h = (150, 44) if ad.endswith("2") else (170, 40)
                d.rounded_rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], radius=18, fill=GREEN)
                d.text((x, y), ad, font=anton(34), fill=NAVY, anchor="mm")
                rr = 26 + 16 * nabiz
                d.rounded_rectangle([x - w / 2 - rr / 2, y - h / 2 - rr / 2, x + w / 2 + rr / 2, y + h / 2 + rr / 2],
                                    radius=26, outline=GREEN, width=4)
            else:
                r0 = 52 if "ANALOG" in ad else (78 if ad == "YON" else 30)
                if ad == "YON":
                    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                        d.rounded_rectangle([x + dx * 42 - 22, y + dy * 42 - 22, x + dx * 42 + 22, y + dy * 42 + 22],
                                            radius=6, fill=GREEN)
                else:
                    d.ellipse([x - r0, y - r0, x + r0, y + r0], fill=GREEN)
                    self._sembol(d, ad, x, y, NAVY)
                rr = r0 + 14 + 18 * nabiz
                d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=GREEN, width=4)
        # alt etiket
        if tuslar and etiket:
            yazi = "  +  ".join(self.TUS_AD[t] for t in tuslar)
            eylem = tr_upper(str(g.get("eylem", "")))[:20]
            f = mont(46, 900)
            tw = d.textlength(yazi, font=f)
            ew = d.textlength(eylem, font=mont(34, 800)) if eylem else 0
            bw = max(tw, ew) + 90
            y0 = BY + BH - 110
            d.rounded_rectangle([W / 2 - bw / 2, y0 - 10, W / 2 + bw / 2, y0 + (120 if eylem else 80)], radius=28,
                                fill=(5, 10, 26, 235), outline=GREEN, width=4)
            d.text((W / 2, y0 + 32), yazi, font=f, fill=WHITE, anchor="mm")
            if eylem:
                d.text((W / 2, y0 + 86), eylem, font=mont(34, 800), fill=GREEN, anchor="mm")

    KLIP_Y, KLIP_H = 590, 700

    def _oyuncu_figur(self, d, sx, sy, r, renk, faz, hiz, no, topta, takim="A", cilt=0, yon=1, egim=0.0):
        """Yayin goruntusundeki gibi futbolcu: forma, sort, cizme, kosu animasyonu, isik-golge;
        kontrol edilen oyuncunun basinda FC'deki gibi isaret."""
        kos = clamp(hiz / 4.5)
        sal = math.sin(faz) * kos
        zip_ = abs(math.cos(faz)) * r * 0.16 * kos
        koyu = (10, 14, 24)
        cilt_r = [(236, 200, 168), (205, 160, 120), (150, 104, 72), (96, 64, 44)][cilt]
        sac = [(40, 28, 20), (20, 16, 14), (120, 80, 40), (16, 12, 10)][cilt]
        if takim == "A":
            forma, forma2, sort, corap = (40, 200, 110), (24, 150, 80), (245, 248, 250), (40, 200, 110)
        elif takim == "R":
            forma, forma2, sort, corap = (210, 46, 56), (160, 30, 40), (24, 26, 34), (210, 46, 56)
        else:
            forma, forma2, sort, corap = (250, 200, 50), (200, 150, 20), (30, 30, 30), (250, 200, 50)
        d.ellipse([sx - r * 1.3, sy - r * 0.22, sx + r * 1.5, sy + r * 0.3], fill=(0, 0, 0, 90))  # golge
        if topta:  # kontrol edilen oyuncu: ayak alti halka
            d.ellipse([sx - r * 1.5, sy - r * 0.42, sx + r * 1.5, sy + r * 0.42], outline=(255, 255, 255, 220),
                      width=max(2, int(r / 5)))
        kalca_y = sy - r * 1.55 - zip_
        lw = max(3, int(r * 0.4))
        for s_ in (-1, 1):  # bacaklar: arkadaki once
            ac = sal * s_
            diz = (sx + ac * r * 0.45 * yon, sy - r * 0.8 - zip_ * 0.5)
            ayak = (sx + ac * r * 0.9 * yon, sy - (r * 0.18 if ac < 0 else 0))
            ten = tuple(int(c * (0.85 if s_ < 0 else 1)) for c in cilt_r)
            d.line([(sx + s_ * r * 0.18, kalca_y), diz], fill=ten, width=lw)
            d.line([diz, ayak], fill=corap, width=lw)
            d.ellipse([ayak[0] - lw * 0.4 + yon * lw * 0.2, ayak[1] - lw * 0.55, ayak[0] + lw * 0.9 * yon + lw * 0.4,
                       ayak[1] + lw * 0.3], fill=koyu)
        # sort
        d.rounded_rectangle([sx - r * 0.62, kalca_y - r * 0.35, sx + r * 0.62, kalca_y + r * 0.32], radius=r * 0.18,
                            fill=sort)
        g0 = kalca_y - r * 1.55
        omuz = g0 + r * 0.28
        ust_sx = sx + egim * r * 0.38  # ust govde kosu yonune egik
        sx_alt, sx = sx, ust_sx
        for s_ in (-1, 1):  # kollar
            el = (sx + s_ * r * 0.78 - sal * s_ * r * 0.5 * yon, omuz + r * 1.05)
            d.line([(sx + s_ * r * 0.58, omuz), el], fill=forma2 if s_ < 0 else forma, width=max(3, int(r * 0.32)))
            d.ellipse([el[0] - r * 0.16, el[1] - r * 0.16, el[0] + r * 0.16, el[1] + r * 0.16], fill=cilt_r)
        d.rounded_rectangle([sx - r * 0.66, g0, sx + r * 0.66, kalca_y - r * 0.2], radius=r * 0.3, fill=forma)
        d.rounded_rectangle([sx - r * 0.66, g0, sx - r * 0.1, kalca_y - r * 0.2], radius=r * 0.3, fill=forma2)  # golge yarisi
        if r > 14 and no:
            d.text((sx + r * 0.05, (g0 + kalca_y) / 2 - r * 0.05), str(no), font=anton(int(r * 0.9)), fill=sort,
                   anchor="mm")
        bas = g0 - r * 0.5
        d.rectangle([sx - r * 0.16, bas + r * 0.25, sx + r * 0.16, g0 + r * 0.05], fill=cilt_r)  # boyun
        d.ellipse([sx - r * 0.42, bas - r * 0.46, sx + r * 0.42, bas + r * 0.42], fill=cilt_r)
        d.chord([sx - r * 0.44, bas - r * 0.5, sx + r * 0.44, bas + r * 0.2], 180, 360, fill=sac)
        if topta:  # FC'deki gibi kontrol isareti
            ty = bas - r * 1.1
            d.polygon([(sx - r * 0.38, ty - r * 0.42), (sx + r * 0.38, ty - r * 0.42), (sx, ty)], fill=(255, 255, 255, 235))

    def _ok_kesik(self, d, a, b, renk, w):
        """Kesik cizgili, uclu kosu oku (antrenor tahtasi gibi)."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        if L < 25:
            return
        ux, uy = dx / L, dy / L
        p = 0.0
        while p < L - 26:
            q = min(p + 18, L - 26)
            d.line([(a[0] + ux * p, a[1] + uy * p), (a[0] + ux * q, a[1] + uy * q)], fill=renk, width=w)
            p += 30
        ux2, uy2 = -uy, ux
        uc = (b[0], b[1])
        d.polygon([uc, (b[0] - ux * 28 + ux2 * 14, b[1] - uy * 28 + uy2 * 14),
                   (b[0] - ux * 28 - ux2 * 14, b[1] - uy * 28 - uy2 * 14)], fill=renk)

    def g_mac(self, img, tt, b):
        """Sinematik mac sahnesi: once genis aci, sonra kamera topa yaklasip takip eder; oyuncular kosar,
        top havalanir, kritik anda agir cekim ve daha da yakin cekim, golde ag sallanir."""
        g = b.get("gorsel", {})
        if "_stadyum" not in self.kartlar:
            self.kartlar["_stadyum"] = stadyum_resmi()
        big = self.kartlar["_stadyum"]
        sen = str(g.get("senaryo", "pas")).lower()
        if sen not in SENARYO:
            sen = "pas"
        sure = max(1.0, b["end"] - b["start"])
        ls = tt - b["start"]
        Tp = max(2.4, min(3.6, sure * 0.48))  # canli oyun: gercek mac hizi
        tekrar = ls > Tp + 0.25 and sure - Tp > 1.6
        if not tekrar:
            t = clamp((ls - 0.1) / Tp)
        else:
            u = clamp((ls - Tp - 0.25) / max(0.8, sure - Tp - 0.45))
            t = 0.3 + 0.7 * u  # tekrar: sonun %70'i, yaklasik 2.5 kat yavas
        ham = t
        pos, top, ucuyor, z, sonraki, gol_t = senaryo_detay(sen, t)
        dt = 0.012
        pos_o = _senaryo_an(sen, max(0.0, t - dt))[0]
        gol_an = gol_t is not None and t >= gol_t + 0.02
        ham_pos, ham_o = dict(pos), dict(pos_o)
        # bos durmasin: herkes yerinde hafif salinsin (gercek macta kimse kipirdamadan durmaz)
        for n_, ad in enumerate(list(pos)):
            sd = sum(map(ord, ad))
            pos[ad] = (pos[ad][0] + 0.35 * math.sin(tt * 1.7 + sd), pos[ad][1] + 0.3 * math.cos(tt * 1.3 + sd * 0.7))
            pos_o[ad] = (pos_o.get(ad, pos[ad])[0] + 0.35 * math.sin((tt - 0.04) * 1.7 + sd),
                         pos_o.get(ad, pos[ad])[1] + 0.3 * math.cos((tt - 0.04) * 1.3 + sd * 0.7))
        # --- kamera
        fx = fy = 0.0
        for k_ in range(6):
            _, tp, _, _, _, _ = senaryo_detay(sen, t - k_ * 0.025)
            px_, py_ = saha_noktasi(*tp)
            fx += px_ / 6
            fy += py_ / 6
        yakin = max([math.exp(-((t - c) / 0.07) ** 2) for c in SENARYO_AGIR.get(sen, [])] + [0])
        giris = ease_io(clamp((tt - b["start"] - 0.05) / 0.5))
        if tekrar:
            zoom = 2.3 + 0.45 * yakin  # tekrar: yakin plan
        else:
            zoom = 1.0 + 0.75 * giris  # canli: genis yayin acisi
        if gol_an:
            zoom += 0.25 * (1 - ease_out(clamp((t - gol_t) / 0.1)))
        VY0, VY1 = 560, 1450
        VH = VY1 - VY0
        vw, vh = W / zoom, VH / zoom
        cx = fx * giris + (W / 2) * (1 - giris)
        cy = (fy - 30) * giris + ((VY0 + VY1) / 2) * (1 - giris)
        x0 = max(0, min(W - vw, cx - vw / 2))
        y0 = max(SAHA_EKRAN[0][1] - 240, min(H - vh, cy - vh / 2))
        if gol_an:
            amp = 9 * (1 - clamp((t - gol_t) / 0.06))
            x0 += amp * math.sin(tt * 90) / zoom
            y0 += amp * math.cos(tt * 70) / zoom
        win = big.crop((int(x0 * 2), int(y0 * 2), int((x0 + vw) * 2), int((y0 + vh) * 2))).resize((W, VH), Image.BILINEAR)
        d = ImageDraw.Draw(win, "RGBA")

        def M(p):
            return ((p[0] - x0) * zoom, (p[1] - y0) * zoom)

        # kosu oklari sadece TEKRAR'da (analiz): canli oyunda oyun gibi temiz goruntu
        for ad, (x, y) in (pos.items() if tekrar else []):
            if ad.startswith(("R", "K")) or ad not in sonraki:
                continue
            nx, ny = sonraki[ad]
            if math.hypot(nx - x, ny - y) > 3.0:
                self._ok_kesik(d, M(saha_noktasi(x, y)), M(saha_noktasi(nx, ny)), (255, 255, 255, 135), 5)
        # top izi
        if ucuyor:
            onceki = None
            for i in range(12):
                _, tp, u2, zz, _, _ = senaryo_detay(sen, t - i * 0.008)
                if not u2:
                    break
                o = saha_olcek(*tp)
                x, y = saha_noktasi(*tp)
                q = M((x, y - zz * o))
                if onceki:
                    d.line([onceki, q], fill=(255, 255, 255, 210 - i * 16), width=max(2, 10 - i // 2))
                onceki = q
        # kale: direkler, ust direk, ag (yandan)
        o_k = saha_olcek(SAHA_EN / 2, 52.5) * zoom
        dk = [M(saha_noktasi(SAHA_EN / 2 + s_ * 3.66, 52.5)) for s_ in (-1, 1)]
        ak = [M(saha_noktasi(SAHA_EN / 2 + s_ * 3.66, 54.3)) for s_ in (-1, 1)]
        yk = 2.44 * o_k
        for i in range(10):  # ag
            u = i / 9
            a = (dk[0][0] + (dk[1][0] - dk[0][0]) * u, dk[0][1] + (dk[1][1] - dk[0][1]) * u - yk)
            c = (ak[0][0] + (ak[1][0] - ak[0][0]) * u, ak[0][1] + (ak[1][1] - ak[0][1]) * u)
            d.line([a, c], fill=(235, 240, 245, 120), width=2)
        for i in range(5):
            u = i / 4
            d.line([(dk[0][0] + (ak[0][0] - dk[0][0]) * u, dk[0][1] - yk * (1 - u) + (ak[0][1] - dk[0][1]) * u),
                    (dk[1][0] + (ak[1][0] - dk[1][0]) * u, dk[1][1] - yk * (1 - u) + (ak[1][1] - dk[1][1]) * u)],
                   fill=(235, 240, 245, 110), width=2)
        for p_ in dk:
            d.line([p_, (p_[0], p_[1] - yk)], fill=(250, 250, 250, 255), width=max(3, int(o_k * 0.16)))
        d.line([(dk[0][0], dk[0][1] - yk), (dk[1][0], dk[1][1] - yk)], fill=(250, 250, 250, 255), width=max(3, int(o_k * 0.16)))
        # oyuncular: uzaktan yakina
        tasiyan = None
        for t0, p0, b0 in SENARYO[sen]:
            if t0 <= t:
                tasiyan = b0 if isinstance(b0, str) else None
        for n_, (ad, (x, y)) in enumerate(sorted(pos.items(), key=lambda kv: -kv[1][1])):
            sx, sy = M(saha_noktasi(x, y))
            r = max(8, 0.55 * saha_olcek(x, y) * zoom)
            ox, oy = pos_o.get(ad, (x, y))
            hiz = math.hypot(x - ox, y - oy) / dt * (0.06 if not tekrar else 0.025)
            renk = (255, 200, 60) if ad.startswith("K") else (232, 64, 72) if ad.startswith("R") else GREEN
            no = {"K": 1, "A1": 10, "A2": 9, "A3": 7, "D": 4, "D1": 5, "D2": 6, "R1": 4, "R2": 3, "R3": 2}.get(ad, "")
            self._oyuncu_figur(d, sx, sy, r, renk, tt * 13 + (sum(map(ord, ad)) % 7), hiz, no,
                               topta=(ad == tasiyan and not ad.startswith(("R", "K")) and not ucuyor),
                               takim=("K" if ad.startswith("K") else "R" if ad.startswith("R") else "A"), cilt=sum(map(ord, ad)) % 4,
                               yon=(-1 if ad.startswith(("R", "K")) else 1),
                               egim=max(-1.0, min(1.0, (sx - M(saha_noktasi(ox, oy))[0]) / max(1.0, r * 0.12))) * clamp(hiz / 3))
        # top suruluyorsa: oyuncunun onunde, kucuk dokunuslarla
        if tasiyan and not ucuyor and tasiyan in pos:
            cxp, cyp = pos[tasiyan]
            rx, ry = ham_pos[tasiyan]
            ox_, oy_ = ham_o.get(tasiyan, (rx, ry))
            vx_, vy_ = rx - ox_, ry - oy_
            vl = math.hypot(vx_, vy_)
            if vl < 0.02:  # duruyorsa top hucum yonunde
                vx_, vy_, vl = 0.0, (-1.0 if tasiyan.startswith(("R", "K")) else 1.0), 1.0
            ileri = 0.55 + 0.45 * abs(math.sin(tt * 6.5))
            top = (cxp + vx_ / vl * ileri * 0.6, cyp + vy_ / vl * ileri + 0.15)
        # top: golge + yukseklik
        o = saha_olcek(*top) * zoom
        bx, by = M(saha_noktasi(*top))
        br = max(6, 0.2 * o)
        d.ellipse([bx - br, by - br * 0.35, bx + br, by + br * 0.35], fill=(0, 0, 0, 110))
        self._top(win, bx, by - z * o - br * 0.7, int(br * 2.2))
        # gol: ag sallanir
        if gol_an:
            p = clamp((t - gol_t) / 0.08)
            m = SAHA_EN / 2
            for i in range(9):
                xx = m - 3.66 + i * 7.32 / 8
                a = M(saha_noktasi(xx, 54.5))
                c = M(saha_noktasi(xx, 52.5))
                sal = 7 * math.sin(tt * 40 + i) * (1 - p * 0.6) * zoom / 2
                d.line([a, (c[0] + sal, c[1] - 3)], fill=(255, 255, 255, 235), width=3)
        # yayin grafikleri: skor tabelasi ve radar
        gol_oldu = 1 if gol_an else 0
        dak = 67 + int((tt - b["start"]) * 2) // 60
        sn = int((tt - b["start"]) * 2 * 60 / 2) % 60
        sx0, sy0 = 40, 92
        d.rounded_rectangle([sx0, sy0, sx0 + 360, sy0 + 50], radius=10, fill=(8, 12, 24, 225))
        d.rectangle([sx0 + 8, sy0 + 10, sx0 + 16, sy0 + 40], fill=GREEN)
        d.text((sx0 + 28, sy0 + 25), "FUT", font=mont(26, 900), fill=WHITE, anchor="lm")
        d.rounded_rectangle([sx0 + 100, sy0 + 7, sx0 + 196, sy0 + 43], radius=6, fill=(235, 240, 250, 255))
        d.text((sx0 + 148, sy0 + 25), f"{gol_oldu} - 0", font=mont(26, 900), fill=NAVY, anchor="mm")
        d.text((sx0 + 210, sy0 + 25), "RAK", font=mont(26, 900), fill=WHITE, anchor="lm")
        d.rectangle([sx0 + 272, sy0 + 10, sx0 + 280, sy0 + 40], fill=(232, 64, 72))
        d.text((sx0 + 292, sy0 + 25), f"{dak}:{sn:02d}", font=mont(22, 800), fill=(200, 210, 230), anchor="lm")
        rw, rh = 210, 136
        rx0, ry0 = W - rw - 40, VH - rh - 70
        d.rounded_rectangle([rx0, ry0, rx0 + rw, ry0 + rh], radius=10, fill=(10, 40, 22, 200), outline=(200, 230, 210, 160), width=2)
        d.line([(rx0 + rw / 2, ry0), (rx0 + rw / 2, ry0 + rh)], fill=(200, 230, 210, 110), width=2)
        d.rectangle([rx0 + rw - 30, ry0 + rh / 2 - 34, rx0 + rw, ry0 + rh / 2 + 34], outline=(200, 230, 210, 110), width=2)
        for ad, (x, y) in pos.items():  # radar: uzunluk -> yatay, genislik -> dikey
            px_ = rx0 + rw * clamp(y / 57.0 * 0.5 + 0.5) - 2
            py_ = ry0 + rh * clamp(x / SAHA_EN)
            rc = (255, 200, 60) if ad.startswith("K") else (232, 64, 72) if ad.startswith("R") else GREEN
            d.ellipse([px_ - 6, py_ - 6, px_ + 6, py_ + 6], fill=rc, outline=(0, 0, 0), width=1)
        tpx = rx0 + rw * clamp(top[1] / 57.0 * 0.5 + 0.5) - 2
        tpy = ry0 + rh * clamp(top[0] / SAHA_EN)
        d.ellipse([tpx - 4, tpy - 4, tpx + 4, tpy + 4], fill=WHITE)
        # pencere: ust-alt kenar yumusak gecis, giriste belirme
        if not hasattr(self, "_mac_maske"):
            mk = Image.new("L", (1, VH), 255)
            for yy in range(VH):
                mk.putpixel((0, yy), int(255 * clamp(min(yy / 30, (VH - yy) / 70))))
            self._mac_maske = mk.resize((W, VH))
        k = ease_out((tt - b["start"] + 0.1) / 0.45)
        mk = self._mac_maske if k >= 1 else self._mac_maske.point(lambda a: int(a * k))
        win.putalpha(ImageChops.multiply(win.getchannel("A"), mk))
        img.alpha_composite(win, (0, VY0))
        d = ImageDraw.Draw(img, "RGBA")
        if tekrar:
            u_ = ls - Tp - 0.25
            if u_ < 0.18:  # tekrara geciste beyaz flas
                img.alpha_composite(Image.new("RGBA", (W, VY1 - VY0), (255, 255, 255, int(200 * (1 - u_ / 0.18)))), (0, VY0))
            d.rounded_rectangle([W - 250, VY0 + 34, W - 40, VY0 + 84], radius=8, fill=(8, 12, 24, 220))
            d.rectangle([W - 250, VY0 + 34, W - 240, VY0 + 84], fill=GREEN)
            d.text((W - 140, VY0 + 59), "TEKRAR", font=mont(30, 900), fill=WHITE, anchor="mm")
        if gol_an and not tekrar:
            p = clamp((t - gol_t) / 0.12)
            d.text((W / 2, 760), "GOL!", font=anton(int(150 + 70 * (1 - ease_out(p)))), fill=WHITE, anchor="mm",
                   stroke_width=8, stroke_fill=GREEN)
            gol_sn = b["start"] + 0.1 + gol_t * Tp
            konfeti_ciz(img, tt - gol_sn, W / 2, 820, 17, 50)
        # alt etiket: hangi tus
        tuslar = [str(x).upper() for x in (g.get("tuslar") or [])][:2]
        yazi = "  +  ".join(self.TUS_AD.get(x, x) for x in tuslar)
        eylem = tr_upper(str(g.get("yazi") or g.get("eylem") or ""))[:26]
        if yazi or eylem:
            f = mont(44, 900)
            ust = yazi or eylem
            alt = eylem if yazi else ""
            bw = max(d.textlength(ust, font=f), d.textlength(alt, font=mont(32, 800))) + 90
            y0b = 1290
            kk = back_out((tt - b["start"] - 0.4) / 0.35)
            if kk > 0:
                d.rounded_rectangle([W / 2 - bw / 2 * kk, y0b, W / 2 + bw / 2 * kk, y0b + (112 if alt else 76)],
                                    radius=26, fill=(5, 10, 26, 235), outline=GREEN, width=4)
                if kk > 0.8:
                    d.text((W / 2, y0b + 38), ust, font=f, fill=WHITE, anchor="mm")
                    if alt:
                        d.text((W / 2, y0b + 86), alt, font=mont(32, 800), fill=GREEN, anchor="mm")

    def g_klip(self, img, tt, b):
        kareler = self.v.get("_klip_kareler") or []
        if not kareler:
            return self.g_buyuk(img, tt, b, False)
        yol = kareler[int(tt * FPS) % len(kareler)]
        k = Image.open(yol).convert("RGBA")
        m = Image.new("L", k.size, 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, k.width - 1, k.height - 1], radius=34, fill=255)
        k.putalpha(m)
        x = (W - k.width) // 2
        cerceve = Image.new("RGBA", (k.width + 16, k.height + 16), (0, 0, 0, 0))
        ImageDraw.Draw(cerceve).rounded_rectangle([0, 0, k.width + 15, k.height + 15], radius=40, fill=GREEN + (255,))
        img.alpha_composite(cerceve.filter(ImageFilter.GaussianBlur(10)), (x - 8, self.KLIP_Y - 8))
        img.alpha_composite(k, (x, self.KLIP_Y))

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
        ls = tt - b["start"]
        t_bas = 1.1
        basildi = ls >= t_bas
        pulse = 1 + 0.04 * math.sin(tt * 8)
        if t_bas <= ls < t_bas + 0.18:
            pulse = 0.9
        bw, bh = 540 * pulse, 110 * pulse
        by = cy + (60 if n else -55) + (1 - k) * 100
        if basildi:
            hk = clamp((ls - t_bas) / 0.5)
            rr = 60 + 260 * hk
            d.ellipse([cx - rr, by + bh / 2 - rr * 0.45, cx + rr, by + bh / 2 + rr * 0.45], outline=GREEN, width=max(1, int(8 * (1 - hk))))
        d.rounded_rectangle([cx - bw / 2, by, cx + bw / 2, by + bh], radius=bh / 2,
                            fill=WHITE if basildi else GREEN, outline=GREEN, width=5)
        d.text((cx, by + bh / 2), "TAKİP EDİLDİ" if basildi else "TAKİP ET", font=anton(int(58 * pulse)), fill=NAVY, anchor="mm")
        self._buton = (cx + bw / 2, by + bh / 2)
        # site reklami
        sk = ease_out((tt - b["start"] - 0.5) / 0.4)
        if sk > 0:
            sy = by + bh + 50 + (1 - sk) * 60
            ust, alt = "FC 27 COIN İÇİN", "futjeton.net"
            fa = anton(84)
            sw = d.textlength(alt, font=fa) + 90
            d.rounded_rectangle([cx - sw / 2, sy, cx + sw / 2, sy + 170], radius=30, fill=(255, 214, 64), outline=NAVY, width=5)
            d.text((cx, sy + 42), ust, font=mont(34, 900), fill=NAVY, anchor="mm")
            d.text((cx, sy + 112), alt, font=fa, fill=NAVY, anchor="mm")

    def _panel_ciz(self, img, tt, b, panel):
        if self.cizgi:
            v = self.panel_v if panel is self.panel else self.saha_v if panel is self.saha else None
            if v:
                panel = v[int(tt * FPS) // 4 % 3]
        bk = ease_out((tt - b["start"] + 0.1) / 0.5)
        if bk < 1:
            p = panel.copy()
            p.putalpha(p.getchannel("A").point(lambda a: int(a * bk)))
            img.alpha_composite(p, (BX, int(BY + (1 - bk) * 60)))
        else:
            img.alpha_composite(panel, (BX, BY))

    def _ea_arka(self, si, tt, b):
        """Gercek oyun goruntusu: yavas kaydirma + yaklasma (belgesel/yayin hissi)."""
        im = self.ea[si % len(self.ea)]
        dur = max(1.0, b["end"] - b["start"])
        p = clamp((tt - b["start"] + 0.3) / (dur + 0.3))
        ch = im.height / (1 + 0.12 * ease_io(p))
        cw = ch * W / H
        bas, son = (0.3, 0.7) if si % 2 == 0 else (0.7, 0.3)
        mx = (bas + (son - bas) * ease_io(p)) * im.width
        x0 = max(0, min(im.width - cw, mx - cw / 2))
        y0 = (im.height - ch) / 2
        kare = im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR).convert("RGBA")
        kare.alpha_composite(self.ea_ust)
        return kare

    # ---------- kare
    def kapak(self):
        if "_kapak" not in self.kartlar:
            kr = next(((b.get("gorsel") or {}).get("resim") for b in self.B
                       if (b.get("gorsel") or {}).get("resim")), None)
            self.kartlar["_kapak"] = kapak_ciz(self.v, self.bg, kr)
        return self.kartlar["_kapak"]

    def kare(self, fi):
        tt = fi / FPS
        if tt < 0.55 and not self.v.get("_reklam"):
            # ilk kare = kapak (YouTube kucuk resmi), sonra hizla videoya gecer
            kp = self.kapak()
            if tt < 0.35:
                return kp.convert("RGB")
            alt = self._kare(fi).convert("RGBA")
            return Image.blend(kp, alt, clamp((tt - 0.35) / 0.2)).convert("RGB")
        return self._kare(fi)

    def _kare(self, fi):
        tt = fi / FPS
        si_ = self.bolum(tt)
        tur_ = str(self.B[si_].get("gorsel", {}).get("tur", "buyuk"))
        # kapanista futjeton tanitimi var: EA goruntusu ticari tanitimla ayni karede olmasin
        vk = self.B[si_].get("_vid_kareler")
        gercek = (bool(self.ea) or bool(vk)) and tur_ not in ("mac", "klip", "ekran", "kapanis", "site")
        if gercek and vk:  # gercek futbol videosu
            i_ = int(max(0.0, tt - self.B[si_]["start"] + 0.3) * FPS)
            img = Image.open(vk[min(len(vk) - 1, i_)]).convert("RGBA")
            img.alpha_composite(self.ea_ust)
        elif gercek and self.ea:
            img = self._ea_arka(si_, tt, self.B[si_])
        else:
            img = self.bg.copy()
            gercek = False
        if gercek:
            pass
        elif self.cizgi:
            for ki, (kim, (kx, ky)) in enumerate(self.karalama_v[int(tt * FPS) // 4 % 3]):
                kk = clamp((tt - 0.2 - ki * 0.25) / 0.5)
                if kk > 0:
                    if kk < 1:  # soldan saga cizilerek belirir
                        kim = kim.crop((0, 0, max(1, int(kim.width * kk)), kim.height))
                    img.alpha_composite(kim, (int(kx), int(ky + 6 * math.sin(tt * 2 + ki))))
        else:
            ox = int(200 + 120 * math.sin(tt * 0.5))
            oy = int(200 + 140 * math.cos(tt * 0.4))
            img.alpha_composite(self.bokeh.crop((ox, oy, ox + W, oy + H)))
            sx = int((tt * 180) % W)
            img.alpha_composite(self.streaks.crop((sx, 0, sx + W, H)))
        d = ImageDraw.Draw(img)
        for pi in range(0 if (self.cizgi or gercek) else 22):
            hz = 60 + (pi * 37) % 90
            py = H + 40 - ((tt * hz + pi * 263) % (H + 80))
            px = (pi * 211) % W + 26 * math.sin(tt * 1.3 + pi)
            pr = 2 + pi % 4
            pc = (90, 255, 160) if pi % 3 else (220, 235, 255)
            sol = 0.35 + 0.25 * math.sin(tt * 3 + pi)
            d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=tuple(int(c * sol) + 10 for c in pc))
        si = self.bolum(tt)
        b = self.B[si]
        s0 = b["start"]
        n = len(self.B)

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
            elif tur == "kumanda":
                self.g_kumanda(img, tt, b)
            elif tur == "klip":
                self.g_klip(img, tt, b)
            elif tur == "mac":
                self.g_mac(img, tt, b)
            elif tur == "ekran":
                self.g_ekran(img, tt, b, si, n)
            elif tur == "site":
                self.g_site(img, tt, b)
            else:
                self.g_buyuk(img, tt, b, si == 0)
        except Exception as e:
            print("gorsel hatasi:", e)
        try:
            self._maskot(img, tt, b, si)
        except Exception as e:
            print("maskot hatasi:", e)
        img = self._kamera(img, tt, b)
        img.alpha_composite(self.topbar, (0, 0))
        d = ImageDraw.Draw(img)

        # ilerleme
        sw = min(72, (W - 600) / n - 12)
        for i in range(n):
            x = W - 60 - (n - i) * (sw + 14) + 14
            d.rounded_rectangle([x, 104, x + sw, 116], radius=6, fill=(40, 56, 96))
            p = clamp((tt - self.B[i]["start"]) / max(0.1, self.B[i]["end"] - self.B[i]["start"]))
            if p > 0:
                d.rounded_rectangle([x, 104, x + max(12, sw * p), 116], radius=6, fill=GREEN)

        # bolum basinda kisa parlama
        if si > 0 and 0 <= tt - s0 < 0.16:
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(85 * (1 - (tt - s0) / 0.16)))))

        # altyazi
        aktif = None
        for wd in self.kel:
            if wd[0] <= tt < wd[1] + (0.45 if wd[2][-1] in ".!?" else 0.2):
                aktif = wd
        if aktif is not None:
            grp = self.chunks[aktif[4]]
            texts = [w[2].upper() if re.sub(r"[^A-Za-z']", "", w[2]).lower() in self.yabanci else tr_upper(w[2])
                     for w in grp]
            size, space, maxw = 84, 22, W - 100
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
            y0 = 1555 - len(lines) * lh // 2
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
                                            radius=16, fill=TEBESIR_SARI if self.cizgi else GREEN)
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
                    ld.polygon([(x, 0), (x + wdt, 0), (x + wdt - 500, H), (x - 500, H)],
                               fill=((60, 84, 74) if self.cizgi and j == 0 else (236, 242, 230) if self.cizgi else GREEN) + (al,))
                img.alpha_composite(lay)

        img.alpha_composite(self.vig)
        img.alpha_composite(self.grain[fi % 4])
        d = ImageDraw.Draw(img)
        d.text((W / 2, H - 70), "EA ile bağlantılı değildir", font=mont(24, 600), fill=(90, 104, 140), anchor="mm")
        return img.convert("RGB")


def ffmpeg_hazirla():
    if shutil.which("ffmpeg"):
        return
    # paket sunucusu bazen cevap vermeden bekletiyor: sure siniri koy, yeniden dene
    apt = "sudo timeout -k 5 %d apt-get -o Acquire::http::Timeout=20 -o Acquire::Retries=3 "
    for d in range(4):
        subprocess.run(apt % 150 + "update -qq; " + apt % 300 + "install -y -qq ffmpeg", shell=True)
        if shutil.which("ffmpeg"):
            return
        print("ffmpeg kurulamadi, deneme", d + 1, flush=True)
        subprocess.run("sudo dpkg --configure -a", shell=True)
        time.sleep(20)
    raise RuntimeError("ffmpeg kurulamadi (paket sunucusu cevap vermiyor)")


def sfx_ekle(pcm, hiz, bolumler):
    """Anlatimin altina kisa efektler ekler: bolum gecisinde 'vuus', kart girisinde 'gum', basta vurus."""
    from array import array
    ses = array("h")
    ses.frombytes(pcm[: len(pcm) // 2 * 2])
    rnd = random.Random(27)

    def ekle(t, ornekler):
        i0 = int(t * hiz)
        for j, v in enumerate(ornekler):
            i = i0 + j
            if 0 <= i < len(ses):
                ses[i] = max(-32000, min(32000, ses[i] + int(v)))

    def vuus(sure=0.42, guc=2600):
        n = int(sure * hiz)
        out, a, b2 = [], 0.0, 0.0
        for j in range(n):
            x = j / n
            k = 0.04 + 0.5 * x  # filtre acildikca ses tizlesir
            a += k * (rnd.uniform(-1, 1) - a)
            b2 += k * (a - b2)
            env = math.sin(math.pi * x) ** 2
            out.append(b2 * env * guc * 2.2)
        return out

    def gum(sure=0.32, guc=7000):
        n = int(sure * hiz)
        out = []
        for j in range(n):
            t = j / hiz
            f = 95 * (1 - 0.5 * j / n)
            out.append(math.sin(2 * math.pi * f * t) * math.exp(-t * 14) * guc
                       + (rnd.uniform(-1, 1) * 2500 * math.exp(-t * 90)))
        return out

    # arka planda hafif ritim (118 BPM): kick + hi-hat, sonda yavasca kisilir
    def kick():
        n = int(0.16 * hiz)
        return [math.sin(2 * math.pi * (55 + 90 * math.exp(-j / hiz * 30)) * j / hiz) * math.exp(-j / hiz * 18) * 1500
                for j in range(n)]

    def hat():
        n = int(0.05 * hiz)
        out, prev = [], 0.0
        for j in range(n):
            x = rnd.uniform(-1, 1)
            out.append((x - prev) * math.exp(-j / hiz * 70) * 420)
            prev = x
        return out

    kk, hh = kick(), hat()
    sure = len(ses) / hiz
    vurus = 60 / 118
    t = 0.3
    bitis = max(0.5, sure - 0.6)
    while t < bitis and VIDEO_AYAR.get("ritim", True):
        sol = clamp((bitis - t) / 1.5)
        ekle(t, [v * sol for v in kk])
        ekle(t + vurus / 2, [v * sol for v in hh])
        t += vurus

    w, g = vuus(), gum()
    for i, b in enumerate(bolumler):
        if "start" not in b:
            continue
        if i == 0:
            ekle(max(0.0, b["start"] - 0.2), g)
        else:
            ekle(max(0.0, b["start"] - 0.42), w)
        if (b.get("gorsel") or {}).get("tur") == "oyuncu":
            ekle(b["start"] + 0.45, g)
            ekle(b["start"] + 1.3, [math.sin(2 * math.pi * (700 + 900 * j / (0.09 * hiz)) * j / hiz) * 3200 * (1 - j / (0.09 * hiz))
                                    for j in range(int(0.09 * hiz))])
    return ses.tobytes()


PEXELS_SORGU = {
    "gol": "soccer goal", "sut": "soccer shot on goal", "pas": "soccer passing ball", "dripling": "soccer dribbling",
    "kaleci": "goalkeeper save", "savunma": "soccer tackle defender", "korner": "soccer corner kick",
    "serbest_vurus": "soccer free kick", "taraftar": "football fans stadium", "stadyum": "football stadium",
    "antrenman": "soccer training", "sevinc": "soccer goal celebration", "penalti": "soccer penalty kick",
}


MIXKIT_ANAHTAR = {
    "gol": ["goal", "scor"], "sut": ["shoot", "shot", "strike"], "pas": ["pass"],
    "dripling": ["dribbl", "one on one"], "kaleci": ["goalkeeper", "save"],
    "savunma": ["one on one", "defen", "tackle"], "korner": ["corner"],
    "serbest_vurus": ["free kick"], "taraftar": ["fan", "cheer", "crowd"], "stadyum": ["stadium"],
    "antrenman": ["training", "juggl"], "sevinc": ["celebrat"], "penalti": ["penalty"],
}
_MIXKIT_LISTE = None


def _video_kes(kaynak, b, si):
    sure = max(1.0, b["end"] - b["start"]) + 0.6
    dizin = os.path.join(CIKTI, f"px_{si}")
    shutil.rmtree(dizin, ignore_errors=True)
    os.makedirs(dizin)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-stream_loop", "-1", "-i", kaynak, "-t", f"{sure:.2f}",
                    "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}",
                    "-q:v", "3", os.path.join(dizin, "%04d.jpg")], check=True, timeout=240)
    return sorted(os.path.join(dizin, x) for x in os.listdir(dizin))


def mixkit_hazirla(veri):
    """Anahtar gerektirmeyen yedek: Mixkit'in ucretsiz futbol videolari (lisansi videolarda kullanima izin verir)."""
    global _MIXKIT_LISTE
    ffmpeg_hazirla()
    ua = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
    if _MIXKIT_LISTE is None:
        _MIXKIT_LISTE = []
        for sayfa in ("", "?page=2", "?page=3", "?page=4", "?page=5", "?page=6"):
            try:
                html = requests.get("https://mixkit.co/free-stock-video/soccer/" + sayfa, headers=ua, timeout=20).text
                for slug, vid in re.findall(r'href="/free-stock-video/([a-z0-9\-]+)-(\d{4,6})/"', html):
                    if vid not in [x[1] for x in _MIXKIT_LISTE] and not any(k in slug for k in ("american", "rugby", "table")):
                        _MIXKIT_LISTE.append((slug.replace("-", " "), vid))
            except Exception as e:
                print("mixkit okunamadi:", str(e)[:120])
    if not _MIXKIT_LISTE:
        return
    kul = set()
    for si, b in enumerate(veri["bolumler"]):
        tur = str((b.get("gorsel") or {}).get("tur", "buyuk"))
        if tur in ("oyuncu", "kapanis", "klip", "ekran", "site") or b.get("_vid_kareler"):
            continue
        sahne = str(b.get("sahne", "")).lower().strip()
        anah = MIXKIT_ANAHTAR.get(sahne)
        if not anah:  # "yok" ya da bilinmeyen: alakasiz video yerine FC 27 gorseli kalsin
            continue
        amator = ("training", "park", "boy", "girl", "kid", "child", "street", "freestyle", "juggl", "beach",
                  "turf", "spinning", "helmet", "teen", "family", "sofa", "urban")
        istisna = str(b.get("sahne", "")).lower() == "antrenman"

        def puan(x):
            ad_ = x[0]
            p_ = sum(3 for a in anah if a in ad_)
            p_ += sum(2 for a in ("match", "game", "professional", "stadium", "semi") if a in ad_)
            if not istisna:
                p_ -= sum(6 for a in amator if a in ad_)
            return p_
        aday = sorted([x for x in _MIXKIT_LISTE if x[1] not in kul], key=puan, reverse=True)
        # sadece basligi sahneyle birebir eslesen videolar (yoksa bu bolumde video yok, FC 27 gorseli kalir)
        aday = [x for x in aday if any(a in x[0] for a in anah) and puan(x) > 0][:6]
        if not aday:
            continue
        ad, vid = random.choice(aday)
        kul.add(vid)
        try:
            kaynak = os.path.join(CIKTI, f"mx_{si}.mp4")
            for boy in ("1080", "720", "360"):
                r = requests.get(f"https://assets.mixkit.co/videos/{vid}/{vid}-{boy}.mp4", headers=ua, timeout=60)
                if r.status_code == 200 and len(r.content) > 100000:
                    open(kaynak, "wb").write(r.content)
                    break
            else:
                continue
            kareler = _video_kes(kaynak, b, si)
            if kareler:
                b["_vid_kareler"] = kareler
                print(f"mixkit: bolum {si} '{ad}' ({len(kareler)} kare)")
        except Exception as e:
            print("mixkit videosu alinamadi:", str(e)[:150])


def pexels_hazirla(veri):
    """Bolumlerin arkasina gercek futbol videosu (Pexels, ucretsiz) koyar: her bolum icin uygun video bulunur,
    bolum suresi kadar kesilip dikey kareye cevrilir. Anahtar yoksa ya da hata olursa sessizce atlanir."""
    if not PEXELS_KEY:
        return mixkit_hazirla(veri)
    ffmpeg_hazirla()
    kul = set()
    for si, b in enumerate(veri["bolumler"]):
        tur = str((b.get("gorsel") or {}).get("tur", "buyuk"))
        if tur in ("oyuncu", "kapanis", "klip", "ekran", "site"):
            continue
        sorgu = PEXELS_SORGU.get(str(b.get("sahne", "")).lower().strip())
        if not sorgu:
            continue
        try:
            vids = []
            for yon in ("portrait", "landscape"):
                r = requests.get("https://api.pexels.com/v1/videos/search",
                                 params={"query": sorgu, "orientation": yon, "per_page": 30, "size": "medium"},
                                 headers={"Authorization": PEXELS_KEY}, timeout=20)
                vids += [v for v in r.json().get("videos", []) if v.get("id") not in kul and 4 <= v.get("duration", 0) <= 60]
                if len(vids) >= 8:
                    break
            # amerikan futbolu ve alakasiz videolari ele (etiket/url'de 'american' gecenler)
            vids = [v for v in vids if "american" not in str(v.get("url", "")).lower()
                    and "rugby" not in str(v.get("url", "")).lower()]
            if not vids:
                continue
            v = random.choice(vids[:15])
            kul.add(v["id"])
            dosyalar = sorted([f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4"
                               and min(f.get("width") or 0, f.get("height") or 0) >= 720],
                              key=lambda f: (f.get("width") or 0) * (f.get("height") or 0))
            if not dosyalar:
                continue
            kaynak = os.path.join(CIKTI, f"px_{si}.mp4")
            with requests.get(dosyalar[0]["link"], stream=True, timeout=60) as rr:
                with open(kaynak, "wb") as fh:
                    for parca in rr.iter_content(1 << 20):
                        fh.write(parca)
            kareler = _video_kes(kaynak, b, si)
            if kareler:
                b["_vid_kareler"] = kareler
                veri["_pexels"] = True
                print(f"pexels: bolum {si} '{sorgu}' -> {v['id']} ({len(kareler)} kare)")
        except Exception as e:
            print("pexels videosu alinamadi:", str(e)[:150])
    mixkit_hazirla(veri)


EA_SAYFALAR = ["https://www.ea.com/games/ea-sports-fc/fc-27",
               "https://www.ea.com/games/ea-sports-fc/fc-27/news"]


def ea_gorsel_topla(adet=6):
    """EA'nin resmi FC 27 sayfalarindaki gercek oyun ekran goruntulerini indirir (en yenileri once).
    Logo, ikon ve yazili grafikler alinmaz. Hata olursa bos liste: video animasyonlu arka planla devam eder."""
    ua = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
    bulunan, gorulen = [], set()

    def tara(html):
        for u in re.findall(r"https://drop-assets\.ea\.com/images/[A-Za-z0-9/_\-%.]+?\.(?:png|jpg|jpeg)", html):
            ad = u.rsplit("/", 1)[-1].lower()
            if u in gorulen or any(x in ad for x in ("logo", "esrb", "icon", "devnotes", "nested", "badge", "rating",
                                                       "grounds", "bucket", "gallery", "volta", "rush")):
                continue
            gorulen.add(u)
            # gercek mac goruntusu ("clean"/"hires") once, key art sonra
            oncelik = 0 if ("clean" in ad or "hires" in ad or "gameplay" in ad) else 1 if "key" in ad else 2
            bulunan.append((oncelik, len(bulunan), u))

    try:
        ana = requests.get(EA_SAYFALAR[0], headers=ua, timeout=20).text
        tara(ana)
        haber = requests.get(EA_SAYFALAR[1], headers=ua, timeout=20).text
        tara(haber)
        linkler = []
        for l in re.findall(r'href="(/games/ea-sports-fc/fc-27/news/[a-z0-9\-]+)"', haber):
            if l not in linkler:
                linkler.append(l)
        for l in linkler[:4]:
            try:
                tara(requests.get("https://www.ea.com" + l, headers=ua, timeout=20).text)
            except Exception:
                pass
    except Exception as e:
        print("EA sayfalari okunamadi:", str(e)[:150])
    os.makedirs(CIKTI, exist_ok=True)
    yollar = []
    for _, _, u in sorted(bulunan)[:adet * 2]:
        try:
            r = requests.get(u + "?im=AspectCrop=(16,9),xPosition=0.5,yPosition=0.5&w=1920", headers=ua, timeout=25)
            if r.status_code != 200 or len(r.content) < 30000:
                continue
            yol = os.path.join(CIKTI, f"ea_{len(yollar)}.jpg")
            im = Image.open(io.BytesIO(r.content)).convert("RGB")
            if im.width < 900 or im.width / max(1, im.height) < 1.3:
                continue
            im.save(yol, quality=92)
            yollar.append(yol)
        except Exception as e:
            print("EA gorseli indirilemedi:", str(e)[:120])
        if len(yollar) >= adet:
            break
    print("EA gercek gorsel:", len(yollar))
    return yollar


def video_yap(veri, ses_adi, yol, sahte=False):
    fontlari_hazirla()
    ffmpeg_hazirla()
    os.makedirs(CIKTI, exist_ok=True)
    pcm, hiz, toplam = sesleri_hazirla(veri, ses_adi, sahte)
    try:
        pcm = sfx_ekle(pcm, hiz, veri["bolumler"])
    except Exception as e:
        print("ses efekti eklenemedi:", e)
    wav = os.path.join(CIKTI, "ses.wav")
    wav_yaz(wav, pcm, hiz)
    if not sahte:
        pexels_hazirla(veri)
    c = Cizer(veri, toplam)
    ses_girdi, filtre = ["-i", wav], []
    klip_ses = veri.get("_klip_ses")
    if klip_ses:
        # oyunun kendi sesi arkada kisik calsin, anlatim one ciksin
        ses_girdi += ["-stream_loop", "-1", "-i", klip_ses]
        filtre = ["-filter_complex", "[2:a]volume=0.22[o];[1:a][o]amix=inputs=2:duration=first:normalize=0[a]",
                  "-map", "0:v", "-map", "[a]"]
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"] + ses_girdi + filtre +
                         ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", yol],
                         stdin=subprocess.PIPE)
    for fi in range(c.N):
        p.stdin.write(c.kare(fi).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("ffmpeg video birlestirme hatasi")
    if not sahte and not veri.get("_reklam") and tr_simdi().weekday() == 6:  # haftada bir, yalnız pazar
        toplam += reklam_ekle(yol, ses_adi)
        veri['_tanitim'] = True
    return toplam


def reklam_dosyasi(ses_adi):
    """10 saniyelik futjeton.net reklamini hazirlar (once GitHub'daki kayitli kopyaya bakar)."""
    hazir = os.path.join(KOK, "varlik", "reklam.mp4")  # yeni 3B reklam (stadyum/bolumler/reklam.json'dan uretildi)
    if os.path.exists(hazir):
        return hazir
    hedef = os.path.join(CIKTI, "reklam.mp4")
    if os.path.exists(hedef):
        return hedef
    surum = f"reklam-{REKLAM_SURUM}"
    try:
        rel = _gh("GET", f"/releases/tags/{surum}")
        if rel.status_code == 200:
            a = next((a for a in rel.json().get("assets", []) if a["name"] == "reklam.mp4"), None)
            if a:
                r = _gh("GET", f"/releases/assets/{a['id']}", headers={"Accept": "application/octet-stream"})
                r.raise_for_status()
                open(hedef, "wb").write(r.content)
                return hedef
    except Exception as e:
        print("kayitli reklam alinamadi:", e)
    veri = json.loads(json.dumps(REKLAM))
    video_yap(veri, ses_adi, hedef)
    try:  # sonraki videolar icin sakla (her seferinde seslendirme harcamasin)
        r = _gh("POST", "/releases", json={"tag_name": surum, "name": surum, "prerelease": True})
        if r.status_code in (200, 201):
            url = r.json()["upload_url"].split("{")[0] + "?name=reklam.mp4"
            with open(hedef, "rb") as f:
                _gh("POST", url, data=f, headers={"Content-Type": "video/mp4"})
    except Exception as e:
        print("reklam saklanamadi:", e)
    return hedef


def reklam_ekle(yol, ses_adi):
    """Videonun sonuna 10 saniyelik reklami ekler. Sorun olursa videoya dokunmaz."""
    try:
        rk = reklam_dosyasi(ses_adi)
        gecici = yol + ".birlesik.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", yol, "-i", rk, "-filter_complex",
                        "[0:a]aresample=48000,aformat=channel_layouts=stereo[a0];[1:a]aresample=48000,aformat=channel_layouts=stereo[a1];[0:v][a0][1:v][a1]concat=n=2:v=1:a=1[v][a]",
                        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", gecici],
                       check=True)
        os.replace(gecici, yol)
        r = subprocess.run(["ffmpeg", "-i", rk], capture_output=True, text=True)
        m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
        return int(m.group(2)) * 60 + float(m.group(3)) if m else 10.0
    except Exception as e:
        print("reklam eklenemedi:", e)
        return 0.0


# =====================================================================
# YouTube
# =====================================================================
def yt_izin(dil="tr"):
    """Kanalin izin anahtari: Turkce ana kanal, Ingilizce ve Arapca kanallar ayri."""
    return YT_REFRESH if dil == "tr" else os.environ.get(f"YT_REFRESH_TOKEN_{dil.upper()}", "").strip()


def yt_token(dil="tr"):
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": YT_ID, "client_secret": YT_SECRET, "refresh_token": yt_izin(dil), "grant_type": "refresh_token"},
                      timeout=60)
    if r.status_code != 200:
        raise RuntimeError("YouTube izni gecersiz (refresh token suresi dolmus olabilir). "
                           f"OAuth Playground'dan yeni token alip YT_REFRESH_TOKEN'i guncelle. Detay: {r.text[:200]}")
    return r.json()["access_token"]


SON_KANAL = ""


def yt_yukle(yol, veri, gizlilik):
    dil = veri.get("dil") or "tr"
    token = yt_token(dil)
    baslik = str(veri.get("baslik", "FUT10"))[:90]
    kucuk = baslik.lower().replace("İ", "i")
    if ("bu hafta" in kucuk or "haftalık" in kucuk or "haftanın" in kucuk) and not re.search(r"\d+\s*-\s*\d+", baslik):
        b = tr_simdi()
        pzt = b - datetime.timedelta(days=b.weekday())
        paz = pzt + datetime.timedelta(days=6)
        AY = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
        baslik = f"{baslik[:70]} ({pzt.day}-{paz.day} {AY[paz.month - 1]})" if pzt.month == paz.month else \
            f"{baslik[:62]} ({pzt.day} {AY[pzt.month - 1]}-{paz.day} {AY[paz.month - 1]})"
    if "#shorts" not in baslik.lower():
        baslik = (baslik[:90] + " #shorts")[:100]
    etiketler = [str(t)[:30] for t in (veri.get("etiketler") or [])][:15] + ["fut10", "fc27", "ultimate team"]
    tanitim = bool(veri.get("_tanitim"))
    ek = "\n\n🛒 FC 27 coin: https://futjeton.net" if tanitim else ""
    aciklama = (str(veri.get("aciklama", "")) + ek +
                "\n\n#fc27 #ultimateteam #eafc #fut10 #shorts"
                "\n\nBu kanal EA veya lisans verenleri tarafindan onaylanmamistir ve onlarla bagli degildir."
                + ("\nMaç görüntüleri: Pexels (https://www.pexels.com)" if veri.get("_pexels") else ""))
    if dil != "tr":
        aciklama = str(veri.get("aciklama", "")) + {
            "en": "\n\n#fc27 #eafc #ultimateteam #shorts\n\nThis channel is not affiliated with or endorsed by EA or its licensors.",
            "ar": "\n\n#fc27 #eafc #فيفا #shorts\n\nهذه القناة غير تابعة لشركة EA أو الجهات المرخصة لها وغير معتمدة منها."}[dil]
    meta = {
        "snippet": {"title": baslik, "description": aciklama[:4900], "tags": etiketler, "categoryId": "20",
                    "defaultLanguage": dil, "defaultAudioLanguage": dil},
        "status": {"privacyStatus": gizlilik, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True},
    }
    diller = {k: x for k, x in (veri.get("diller") or {}).items() if k != dil and x.get("title")}
    if diller:  # baslik ve aciklama izleyicinin dilinde gorunur
        meta["localizations"] = {k: {"title": str(x["title"]).replace("<", "").replace(">", "")[:95],
                                     "description": str(x.get("description", "")).replace("<", "").replace(">", "")[:4000]
                                     + ("\n\nhttps://futjeton.net" if tanitim else "") + "\n#fc27 #eafc #shorts"} for k, x in diller.items()}
    boyut = os.path.getsize(yol)
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos",
                      params={"uploadType": "resumable", "part": "snippet,status" + (",localizations" if diller else "")},
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
                               "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(boyut)},
                      data=json.dumps(meta), timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"YouTube yukleme baslatilamadi: {r.status_code} {r.text[:300]}")
    with open(yol, "rb") as f:
        r2 = requests.put(r.headers["Location"], data=f, headers={"Content-Type": "video/mp4"}, timeout=600)
    if r2.status_code not in (200, 201):
        raise RuntimeError(f"YouTube yukleme hatasi: {r2.status_code} {r2.text[:300]}")
    global SON_KANAL
    y = r2.json()
    SON_KANAL = (y.get("snippet") or {}).get("channelId", "")
    return y["id"]


# =====================================================================
# Akis
# =====================================================================
def siradaki_is(d, tuket):
    normal = [k for k in d["kuyruk"] if k.get("tur") not in ("ekran", "klip", "reklam", "tanitim")]
    if normal:
        is_ = dict(normal[0])
        if tuket:
            d["kuyruk"].remove(normal[0])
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


def resim_topla(d, oyuncular, bekle_sn=900):
    """Kart resimlerini toplar: once onceden atilanlar, eksik varsa kullanicidan ister.
    Resimdeki ismi okuyup dogru oyuncuyla eslestirir. {index: dosya_yolu} dondurur."""
    n = len(oyuncular)
    os.makedirs(CIKTI, exist_ok=True)
    resimler = {}
    sayac = [0]
    sayac_cap = [""]
    bilinmeyen = []  # okunamayan resimler: (fid, yol) -> sonra eleme yoluyla eslesir

    def ata(i, yol, fid):
        resimler[i] = yol
        d.setdefault("kart_arsiv", {})[str(oyuncular[i].get("ad"))] = fid
        mesaj(f"{len(resimler)}/{n} alindi: {oyuncular[i].get('ad')}")

    def elemeyle_ata():
        """Okunamayan resim sayisi eksik oyuncu sayisina esitse, eksiklere sirayla ver."""
        bos = [j for j in range(n) if j not in resimler]
        if bilinmeyen and len(bilinmeyen) == len(bos):
            for j, (fid, yol) in zip(bos, list(bilinmeyen)):
                ata(j, yol, fid)
            bilinmeyen.clear()

    def ekle(fid, cap=""):
        sayac_cap[0] = cap
        sayac[0] += 1
        yol = os.path.join(CIKTI, f"kart_{sayac[0]}.jpg")
        try:
            tg_indir(fid, yol)
        except Exception as e:
            mesaj(f"Resim alinamadi, tekrar gonder: {e}")
            return
        bulunan = kart_kirp(yol, adaylar=[str(o.get("ad")) for o in oyuncular])
        i = next((j for j, o in enumerate(oyuncular) if j not in resimler and _ad_eslesir(bulunan, o.get("ad"))), None)
        cap = (sayac_cap[0] or "").strip()
        if cap:
            j2 = next((j for j, o in enumerate(oyuncular) if _ad_eslesir(cap, o.get("ad"))), None)
            if j2 is not None:
                i = j2
        if i is None:
            bilinmeyen.append((fid, yol))  # simdilik beklet, digerleri gelince eleme yoluyla bulunur
            elemeyle_ata()
            return
        ata(i, yol, fid)
        elemeyle_ata()

    arsiv = d.get("kart_arsiv", {})
    for j, o in enumerate(oyuncular):
        fid = next((f for a, f in arsiv.items() if _ad_eslesir(a, o.get("ad"))), None)
        if fid and j not in resimler:
            yol = os.path.join(CIKTI, f"arsiv_{j}.jpg")
            try:
                tg_indir(fid, yol)
                kart_kirp(yol, o.get("ad", ""))
                resimler[j] = yol
            except Exception as e:
                print("arsiv karti alinamadi:", e)
    for kr in d.pop("kart_resimleri", []):
        fid, cap = (kr if isinstance(kr, list) else [kr, ""])
        if len(resimler) < n:
            ekle(fid, cap)
    elemeyle_ata()
    if not bilinmeyen:
        # Eksik kartlarin gercek gorselini FUT.GG'den otomatik al (kullaniciya sormadan)
        bulunan_gg = []
        for j, o in enumerate(oyuncular):
            if j not in resimler:
                yol = futgg_kart(o.get("ad", ""), o.get("reyting", ""), o.get("kart", ""))
                if yol:
                    resimler[j] = yol
                    bulunan_gg.append(str(o.get("ad")))
        if bulunan_gg:
            mesaj(f"FUT.GG'den gercek kart bulundu ({len(bulunan_gg)}): " + ", ".join(bulunan_gg))
    durum_yaz(d)
    if len(resimler) >= n:
        mesaj("Tum kart resimleri hazir, video hazirlaniyor...")
        return resimler
    if bilinmeyen:
        bos = [oyuncular[j].get("ad") for j in range(n) if j not in resimler]
        mesaj(f"{len(bilinmeyen)} resmi tam okuyamadim; eksik kartlar: {', '.join(bos)}. "
              "Eksik kartlarin resmini at ya da 'tamam' yaz, okuyamadiklarimi bu kartlara sirayla veririm.")
    eksik = [o for j, o in enumerate(oyuncular) if j not in resimler]
    liste = "\n".join(f"- {o.get('ad')} | {o.get('reyting', '')} {o.get('mevki', '')} | {o.get('kart', '') or 'normal kart'}"
                      + (f" | {o.get('fiyat')}" if o.get('fiyat') else "") for o in eksik)
    if not bilinmeyen:
        mesaj("Videoya koymak icin su kartlarin ekran goruntulerini gonder (sira onemli degil, ben eslestiririm):\n"
              f"{liste}\n\nHepsini atinca: tamam\nResimsiz devam etmek icin: atla\n15 dakika bekliyorum.")
    bitis = time.time() + bekle_sn
    while time.time() < bitis and len(resimler) < n:
        r = tg("getUpdates", data={"offset": d["offset"], "timeout": 50})
        if not r or not r.get("ok"):
            time.sleep(5)
            continue
        for u in r["result"]:
            d["offset"] = u["update_id"] + 1
            m = u.get("message") or {}
            if str((m.get("chat") or {}).get("id")) != TG_CHAT:
                continue
            fid = None
            if m.get("photo"):
                fid = m["photo"][-1]["file_id"]
            elif (m.get("document") or {}).get("mime_type", "").startswith("image/"):
                fid = m["document"]["file_id"]
            if fid:
                ekle(fid, m.get("caption") or "")
                continue
            t = (m.get("text") or "").lower().strip()
            if t in ("tamam", "atla", "devam", "bitti"):
                if t != "atla" and bilinmeyen:
                    bos = [j for j in range(n) if j not in resimler]
                    for j, (f2, y2) in zip(bos, list(bilinmeyen)):
                        ata(j, y2, f2)
                    bilinmeyen.clear()
                bitis = 0
                break
            if t:
                mesaj("Su an kart resimlerini bekliyorum. Bitirmek icin: tamam / resimsiz devam: atla")
        durum_yaz(d)
    mesaj(f"{len(resimler)} kart resmi kullanilacak, video hazirlaniyor...")
    return resimler


# Lakapla bilinen oyuncular: kartta lakap, sayfa basliginda tam ad yazar
LAKAP = {
    "vini jr": ["vinicius", "vinícius", "vini"], "mariona": ["caldentey", "maria francesca"],
    "pedri": ["pedro gonzalez"], "rodri": ["rodrigo hernandez"], "raphinha": ["raphael dias"],
    "casemiro": ["carlos henrique"], "neymar": ["neymar da silva"], "alisson": ["alisson ramses", "alisson becker"],
    "ederson": ["ederson santana"], "marquinhos": ["marcos aoas"], "gavi": ["pablo martin paez"],
    "ronaldinho": ["ronaldo de assis"], "kaka": ["ricardo izecson", "kaká"], "ronaldo": ["ronaldo luis nazario"],
    "aitana": ["aitana bonmati"], "alexia": ["alexia putellas"], "rivellino": ["roberto rivellino"],
    "formiga": ["miraildes"], "nuno mendes": ["nuno alexandre"], "estevao": ["estêvão", "estevao willian"],
    "zico": ["arthur antunes"], "pele": ["edson arantes"], "garrincha": ["manuel francisco"],
}


def _sade(x):
    import unicodedata
    x = unicodedata.normalize("NFKD", str(x).lower().replace("ı", "i"))
    x = "".join(c for c in x if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]+", " ", x).strip()


def _ad_eslesir(a, b):
    """Kartta/sayfada okunan isim ile listedeki ismi esler: aksan, lakap, tam ad, yazim farki."""
    a, b = _sade(a), _sade(b)
    if not a or not b:
        return False
    if a in b or b in a:
        return True
    ta, tb = set(t for t in a.split() if len(t) >= 3), set(t for t in b.split() if len(t) >= 3)
    if ta & tb:
        return True
    for lakap, tamlar in LAKAP.items():
        lk = _sade(lakap)
        hepsi = [lk] + [_sade(t) for t in tamlar]
        if any(h in a for h in hepsi) and any(h in b for h in hepsi):
            return True
    import difflib
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.72


FUTGG_VERI = {}  # ad -> FUT.GG'deki gercek kart degerleri (son bulunan)


def futgg_deger(p):
    """FUT.GG kart kaydindan Turkce, dogrulanmis deger satiri"""
    mv = {"ST": "SNT", "CAM": "MOO", "CM": "MO", "CDM": "MDO", "CB": "STP", "RB": "SĞB", "LB": "SLB", "RM": "SĞO",
          "LM": "SLO", "RW": "SĞK", "LW": "SLK", "GK": "KL"}
    f = p.get("faceStatsV2") or {}
    if p.get("position") == "GK":
        d = [("ATLAYIŞ", "gkFaceDiving"), ("EL HAKİMİYETİ", "gkFaceHandling"), ("REFLEKS", "gkFaceReflexes"), ("YER TUTMA", "gkFacePositioning")]
    else:
        d = [("HIZ", "facePace"), ("ŞUT", "faceShooting"), ("PAS", "facePassing"), ("DRİPLİNG", "faceDribbling"), ("DEFANS", "faceDefending"), ("FİZİK", "facePhysicality")]
    st = [[a, str(f[k])] for a, k in d if f.get(k)]
    return {"mevki": mv.get(p.get("position"), p.get("position") or ""), "statlar": st,
            "yazi": f"{p.get('commonName') or p.get('cardName')} {p.get('overall')} ({p.get('rarityName')}), mevki {mv.get(p.get('position'), '')}: "
                    + ", ".join(f"{a} {b}" for a, b in st)
                    + f"; zayıf ayak {p.get('weakFoot')}, yetenek yıldızı {p.get('skillMoves')}, boy {p.get('height')} cm"}


def futgg_kart(ad, reyting, kart=""):
    """Oyuncunun gercek kart gorselini FUT.GG'den bulur, indirir; dosya yolunu dondurur (bulamazsa None).
    Isimle arama yok: ayni reytingdeki kartlar taranir, isim ve kart turu (TOTW, Hero...) ile eslesir."""
    try:
        r = int(re.sub(r"\D", "", str(reyting))[:2])
    except ValueError:
        return None
    hedef = _sade(ad) if ad else ""
    if not hedef or r < 40:
        return None
    kt = _sade(kart) if kart else ""
    en_iyi, en_puan = None, 0
    # once isimle ara (tam isim, sonra soyisim), bulamazsa ayni reytingdeki kartlari tara
    sorgular = [f"name={requests.utils.quote(str(ad))}"]
    if len(hedef.split()) > 1:
        sorgular.append(f"name={requests.utils.quote(hedef.split()[-1])}")
    sorgular += [f"overall__gte={r}&overall__lte={r}&page={sy}" for sy in range(1, 6)]
    for q in sorgular:
        try:
            resp = requests.get(f"https://www.fut.gg/api/fut/players/v2/27/?{q}",
                                headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0 (fut10 bot)"}, timeout=20)
            veri = (resp.json().get("data") or []) if resp.status_code == 200 else []
        except Exception as e:
            print("futgg:", e)
            break
        if not veri and "page=" in q:
            break
        for p in veri:
            if p.get("overall") != r:
                continue
            adlar = [p.get("commonName"), p.get("cardName"), p.get("nickname"),
                     f"{p.get('firstName') or ''} {p.get('lastName') or ''}", p.get("lastName")]
            adlar = [_sade(x) for x in adlar if x]
            if hedef in adlar:
                puan = 3
            elif any(_ad_eslesir(hedef, x) for x in adlar):
                puan = 1
            else:
                continue
            nadir = _sade(p.get("rarityName"))
            if kt and nadir and (kt in nadir or nadir in kt or set(kt.split()) & set(nadir.split())):
                puan += 3
            elif not kt and nadir in ("rare", "common"):
                puan += 1
            if puan > en_puan and p.get("cardImageUrl"):
                en_iyi, en_puan = p, puan
        if en_puan >= 6:
            break
    if not en_iyi or en_puan < 3:
        return None
    FUTGG_VERI[ad] = futgg_deger(en_iyi)
    url = en_iyi["cardImageUrl"].replace("width=300", "width=600")
    try:
        os.makedirs(CIKTI, exist_ok=True)
        resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (fut10 bot)"}, timeout=30)
        resp.raise_for_status()
        yol = os.path.join(CIKTI, f"futgg_{hedef.replace(' ', '_')[:40]}_{r}.png")
        Image.open(io.BytesIO(resp.content)).convert("RGBA").save(yol)
        print("futgg karti:", ad, r, en_iyi.get("rarityName"))
        return yol
    except Exception as e:
        print("futgg karti indirilemedi:", ad, e)
        return None


def arastirma_taslak(d, konu):
    d["son_arastirma"] = konu
    if isinstance(konu, dict):
        # arastirma disarida (Claude tarafindan) yapildi, sonuc hazir geldi
        sonuc = konu.get("sonuc") or {}
        konu = konu.get("konu", "")
        mesaj(f"Hazir arastirmadan video yapiyorum: {konu}")
    else:
        mesaj(f"Arastiriyorum: {konu}")
        sonuc = arastir(konu)
    if sonuc.get("bulunamadi") or not (sonuc.get("oyuncular") or sonuc.get("haberler")):
        mesaj(f"Guvenilir bilgi bulamadim: {konu}\n{sonuc.get('ozet', '')}")
        return
    not_ = sonuc.get("ozet", "")
    if sonuc.get("haberler"):
        not_ += "\nGelismeler:\n" + "\n".join(f"- {h}" for h in sonuc["haberler"][:6])
    if sonuc.get("oyuncular"):
        not_ += "\nOyuncular:\n" + "\n".join(
            f"- {o.get('ad')} | {o.get('kart', '')} | {o.get('reyting', '')} {o.get('mevki', '')} | {o.get('fiyat', '')} | statlar: {o.get('statlar') or '-'}"
            for o in sonuc["oyuncular"][:8])
    not_ = fiyat_sade(not_)
    is_ = {"tur": "arastirma", "not": f"Konu: {konu}\n{not_}", "gecmis": d["gecmis"]}
    oyuncular = (sonuc.get("oyuncular") or [])[:8]
    resimler = resim_topla(d, oyuncular) if oyuncular and TG_CHAT else {}
    veri = metin_uret(is_)
    for deneme in range(2):
        eksik = eksik_oyuncular(veri, oyuncular)
        if not eksik:
            break
        print("Metinde eksik oyuncu var, yeniden yazdiriliyor:", eksik)
        is_2 = dict(is_)
        is_2["not"] = is_["not"] + "\n\nDİKKAT: Önceki denemede şu oyuncular unutuldu, MUTLAKA her birine ayrı " \
                      "'oyuncu' görselli bölüm aç: " + ", ".join(eksik)
        veri = metin_uret(is_2)
    veri["_beklenen_oyuncular"] = [o.get("ad") for o in oyuncular]
    for b in veri.get("bolumler", []):
        g = b.get("gorsel") or {}
        if g.get("tur") == "oyuncu":
            for i, o in enumerate(oyuncular):
                if i in resimler and _ad_eslesir(g.get("ad"), o.get("ad")):
                    g["resim"] = resimler[i]
                    break
    yol = os.path.join(CIKTI, "video.mp4")
    sure = video_yap(veri, d.get("ses", SES_ADI), yol)
    fid = video_gonder(yol, f"TASLAK (yuklenmedi)\n{veri.get('baslik', '')}\nSure: {sure:.0f} sn")
    if not fid:
        raise RuntimeError("Taslak video Telegram'a gonderilemedi.")
    d["onay"] = {"file_id": fid, "depo": taslak_sakla(yol), "veri": {k: veri.get(k) for k in ("baslik", "aciklama", "etiketler")}}
    durum_yaz(d)
    kaynak = "\n".join(sonuc.get("kaynaklar") or ["(kaynak linki gelmedi)"])
    mesaj(f"Bulduklarim:\n{not_}\n\nKaynaklar:\n{kaynak}\n\n{taslak_kontrol(veri)}\n\n"
          "Bilgiler dogruysa: onayla\nYanlis varsa: reddet (istersen dogrusunu 'haber ...' ile yaz)")


def ekran_taslak(d, is_):
    os.makedirs(CIKTI, exist_ok=True)
    resim = os.path.join(CIKTI, "ekran.jpg")
    tg_indir(is_["resim"], resim)
    mesaj(f"Ekran goruntusu videosu hazirlaniyor: {is_['not'][:100]}")
    veri = metin_uret({"tur": "ekran", "not": is_["not"], "gecmis": d["gecmis"]})
    bl = veri["bolumler"]
    for i, b in enumerate(bl):
        if i < len(bl) - 1 or len(bl) == 1:
            b["gorsel"] = {"tur": "ekran", "resim": resim}
    yol = os.path.join(CIKTI, "video.mp4")
    sure = video_yap(veri, d.get("ses", SES_ADI), yol)
    fid = video_gonder(yol, f"TASLAK (yuklenmedi)\n{veri.get('baslik', '')}\nSure: {sure:.0f} sn")
    if not fid:
        raise RuntimeError("Taslak video Telegram'a gonderilemedi.")
    d["onay"] = {"file_id": fid, "depo": taslak_sakla(yol), "veri": {k: veri.get(k) for k in ("baslik", "aciklama", "etiketler")}}
    durum_yaz(d)
    mesaj("Begendiysen: onayla\nBegenmediysen: reddet")


def klip_hazirla(kaynak):
    """Klibi karelere ayirir (dikey video icin ortadan kirpilmis) ve sesini cikarir."""
    ffmpeg_hazirla()
    klasor = os.path.join(CIKTI, "klip")
    shutil.rmtree(klasor, ignore_errors=True)
    os.makedirs(klasor)
    h = Cizer.KLIP_H
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", kaynak, "-t", "90",
                    "-vf", f"fps={FPS},scale=-2:{h},crop='min(iw,{W - 60})':{h}", "-q:v", "3",
                    os.path.join(klasor, "%05d.jpg")], check=True)
    kareler = sorted(os.path.join(klasor, f) for f in os.listdir(klasor))
    ses = os.path.join(CIKTI, "klip_ses.wav")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", kaynak, "-vn", "-ac", "1", "-ar", "24000", ses])
    return kareler, (ses if r.returncode == 0 and os.path.exists(ses) and os.path.getsize(ses) > 10000 else None)


REKLAM_SURUM = "1"  # reklam metni/gorseli degisirse arttir, yeniden uretilsin
REKLAM = {
    "_reklam": True,
    "baslik": "FC 27 Coin, WL Boost ve Div Kasma: futjeton.net",
    "aciklama": "FC 27 Ultimate Team için coin, hafta sonu ligi (WL) boost ve div kasma hizmeti. 7 yıllık tecrübe, "
                "uygun fiyat, garantili teslimat. Sipariş: https://futjeton.net",
    "etiketler": ["fc27 coin", "fc 27 coin", "futjeton", "wl boost", "div kasma", "ultimate team coin"],
    "kapak": {"ust": "FUTJETON.NET", "ana": "COIN LAZIM MI?", "vurgu": "7 YIL"},
    "bolumler": [
        {"etiket": "FUTJETON.NET", "baslik": "COIN LAZIM MI?",
         "metin": "FC 27 için coin mi lazım?",
         "gorsel": {"tur": "buyuk", "ust": "FC 27", "metin": "COIN"}},
        {"etiket": "7 YIL TECRÜBE", "baslik": "HEPSİ BURADA",
         "metin": "Coin, WL boost ve div kasma. Yedi yıllık tecrübe, garantili teslimat.",
         "gorsel": {"tur": "liste", "maddeler": ["FC 27 COIN", "WL BOOST", "DİV KASMA"]}},
        {"etiket": "SİPARİŞ", "baslik": "HEMEN GİR",
         "metin": "Futjeton.net, link profilde.",
         "gorsel": {"tur": "kapanis", "ozet": ["COIN", "WL BOOST", "DİV KASMA"]}},
    ],
}


def reklam_taslak(d):
    veri = json.loads(json.dumps(REKLAM))
    yol = os.path.join(CIKTI, "video.mp4")
    os.makedirs(CIKTI, exist_ok=True)
    sure = video_yap(veri, d.get("ses", SES_ADI), yol)
    fid = video_gonder(yol, f"TASLAK REKLAM (yuklenmedi)\nSure: {sure:.0f} sn")
    if not fid:
        raise RuntimeError("Taslak video Telegram'a gonderilemedi.")
    d["onay"] = {"file_id": fid, "depo": taslak_sakla(yol),
                 "veri": {k: veri.get(k) for k in ("baslik", "aciklama", "etiketler")}}
    durum_yaz(d)
    mesaj("futjeton.net reklam videosu hazir. Begendiysen: onayla / Begenmediysen: reddet")


TANITIM = {
    "_reklam": True,
    "baslik": "futjeton.net: FC 27 Coin, WL Boost, Div Kasma",
    "aciklama": "FC 27 Ultimate Team için coin, WL boost ve div kasma. KKG çözümleri, haftanın takımı ve Galeri "
                "planlayıcı ücretsiz. Hesap pazarı, arkadaşını getir kampanyası. 7 yıllık tecrübe. https://futjeton.net",
    "etiketler": ["fc27 coin", "fc 27 coin", "futjeton", "futjeton.net", "wl boost", "div kasma", "kkg çözümleri",
                  "ultimate team coin", "fc 27 hesap"],
    "bolumler": [
        {"etiket": "FUTJETON.NET", "baslik": "FC 27 İÇİN", "sahne": "stadyum",
         "metin": "FC 27'de coin, WL ya da div derdin varsa hepsi tek adreste: futjeton.net.",
         "gorsel": {"tur": "buyuk", "ust": "TEK ADRES", "metin": "FUTJETON.NET"}},
        {"etiket": "COIN", "baslik": "FİYATI HEMEN GÖR",
         "metin": "Coin fiyatını sitede anında hesaplarsın. Konsol ve PC ayrı, alım 100 binden başlar.",
         "gorsel": {"tur": "site", "sayfa": "/", "kay": 650}},
        {"etiket": "TESLİMAT", "baslik": "ÜÇ YOL VAR",
         "metin": "Teslimatı sen seçersin: kurye kart, snipe ya da hızlı snipe. Kurye kartta şifre bile vermezsin.",
         "gorsel": {"tur": "site", "sayfa": "/coin-aktarim", "kay": 1100}},
        {"etiket": "WL · DİV", "baslik": "BOOST DA VAR",
         "metin": "WL boost ve div kasma da burada. Hedefini seç, fiyatı hemen gör.",
         "gorsel": {"tur": "site", "sayfa": "/wl-boost", "kay": 950}},
        {"etiket": "ÜCRETSİZ", "baslik": "KKG VE TOTW",
         "metin": "KKG çözümleri, haftanın takımı ve Galeri planlayıcı sitede ücretsiz.",
         "gorsel": {"tur": "site", "sayfa": "/sbc-cozumleri", "kay": 900}},
        {"etiket": "HESAP PAZARI", "baslik": "AL YA DA SAT",
         "metin": "Hesabını satmak ya da hazır bir hesap almak istersen hesap pazarı da var.",
         "gorsel": {"tur": "site", "sayfa": "/hesap-pazari", "kay": 200}},
        {"etiket": "KAMPANYA", "baslik": "ARKADAŞINI GETİR",
         "metin": "Arkadaşını getir: o yüzde 5 indirim alır, sen yüzde 5 kazanırsın. 500 bin ve üstü siparişlerde.",
         "gorsel": {"tur": "site", "sayfa": "/davet", "kay": 120}},
        {"etiket": "7 YIL TECRÜBE", "baslik": "SİPARİŞ VER",
         "metin": "Yedi yıllık tecrübe, havale ya da kartla ödeme. futjeton.net'e gir, siparişini ver.",
         "gorsel": {"tur": "kapanis", "ozet": ["COIN", "WL BOOST", "DİV KASMA"]}},
    ],
}


def site_goruntuleri(veri, adres="https://futjeton.net"):
    """Sitenin sayfalarini telefon boyutunda (412 px, 2x) ceker. Cekilemeyen bolum buyuk yaziya doner."""
    chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    profil = os.path.join(CIKTI, "chrome-profil")
    for i, b in enumerate(veri["bolumler"]):
        g = b.get("gorsel") or {}
        if g.get("tur") != "site":
            continue
        yol = os.path.join(CIKTI, f"site_{i}.png")
        try:
            if not chrome:
                raise RuntimeError("chrome yok")
            subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                            "--no-first-run", f"--user-data-dir={profil}", "--window-size=412,1800",
                            "--force-device-scale-factor=2", "--virtual-time-budget=7000",
                            "--user-agent=Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
                            "Chrome/131.0.0.0 Mobile Safari/537.36",
                            f"--screenshot={yol}", adres + g.get("sayfa", "/")], timeout=120, capture_output=True)
            im = Image.open(yol)
            if im.width < 600 or im.getextrema()[0][1] < 30:
                raise RuntimeError("bos goruntu")
            g["resim"] = yol
            print("site goruntusu:", g.get("sayfa"), im.size)
        except Exception as e:
            print("site goruntusu alinamadi:", g.get("sayfa"), str(e)[:120])
            b["gorsel"] = {"tur": "buyuk", "metin": b.get("baslik", "")}


def tanitim_taslak(d, adres="https://futjeton.net", sahte=False):
    """Sitenin tum bolumlerini anlatan kurumsal tanitim (tanitim.py)."""
    import tanitim
    if sahte:
        return tanitim.video(adres=adres, sahte=True)[0]
    tanitim.taslak(d, adres)


def klip_taslak(d, is_):
    os.makedirs(CIKTI, exist_ok=True)
    kaynak = os.path.join(CIKTI, "klip_kaynak.mp4")
    tg_indir(is_["video"], kaynak)
    mesaj(f"Klip videosu hazirlaniyor: {is_['not'][:100]}")
    kareler, ses = klip_hazirla(kaynak)
    if not kareler:
        raise RuntimeError("Klip okunamadi.")
    veri = metin_uret({"tur": "klip", "not": is_["not"], "gecmis": d["gecmis"]})
    bl = veri["bolumler"]
    for i, b in enumerate(bl):
        g = b.get("gorsel") or {}
        if g.get("tur") != "kumanda" and (i < len(bl) - 1 or len(bl) == 1):
            b["gorsel"] = {"tur": "klip"}
    veri["_klip_kareler"], veri["_klip_ses"] = kareler, ses
    yol = os.path.join(CIKTI, "video.mp4")
    sure = video_yap(veri, d.get("ses", SES_ADI), yol)
    fid = video_gonder(yol, f"TASLAK (yuklenmedi)\n{veri.get('baslik', '')}\nSure: {sure:.0f} sn")
    if not fid:
        raise RuntimeError("Taslak video Telegram'a gonderilemedi.")
    d["onay"] = {"file_id": fid, "depo": taslak_sakla(yol), "veri": {k: veri.get(k) for k in ("baslik", "aciklama", "etiketler")}}
    durum_yaz(d)
    mesaj(taslak_kontrol(veri) + "\n\nBegendiysen: onayla\nBegenmediysen: reddet")


def eksik_oyuncular(veri, oyuncular):
    gorulen = [(b.get("gorsel") or {}).get("ad", "") for b in veri.get("bolumler", [])
               if (b.get("gorsel") or {}).get("tur") == "oyuncu"]
    return [o.get("ad") for o in oyuncular if not any(_ad_eslesir(g, o.get("ad")) for g in gorulen)]


def taslak_kontrol(veri):
    """Taslakta eksik var mi bakar, kullaniciya kisa rapor yazar."""
    uyari = []
    eks = eksik_oyuncular(veri, [{"ad": a} for a in veri.get("_beklenen_oyuncular") or []])
    if eks:
        uyari.append("VIDEODA EKSIK OYUNCU: " + ", ".join(eks) + " (reddet yazarsan yeniden hazirlarim)")
    bl = veri.get("bolumler", [])
    for i, b in enumerate(bl, 1):
        g = b.get("gorsel") or {}
        if g.get("tur") == "oyuncu":
            if not g.get("resim"):
                uyari.append(f"{i}. bolum: {g.get('ad', '?')} icin gercek kart resmi yok (kendi kart cizimimiz kullanildi)")
            if not g.get("fiyat"):
                uyari.append(f"{i}. bolum: {g.get('ad', '?')} fiyati yok")
            if not g.get("reyting"):
                uyari.append(f"{i}. bolum: {g.get('ad', '?')} reytingi yok")
        if len((b.get("metin") or "").split()) < 6:
            uyari.append(f"{i}. bolum konusmasi cok kisa")
    kelime = sum(len((b.get("metin") or "").split()) for b in bl)
    if kelime < 80:
        uyari.append(f"Toplam konusma kisa ({kelime} kelime)")
    if not uyari:
        return "Kontrol: eksik bulmadim."
    return "Kontrol - dikkat:\n" + "\n".join("- " + u for u in uyari)


GH_TOKEN = os.environ.get("GITHUB_TOKEN", "")
GH_REPO = os.environ.get("GITHUB_REPOSITORY", "")


def _gh(yontem, yol, **kw):
    h = kw.pop("headers", {})
    h.update({"Authorization": f"Bearer {GH_TOKEN}", "Accept": h.get("Accept", "application/vnd.github+json")})
    return requests.request(yontem, yol if yol.startswith("http") else f"https://api.github.com/repos/{GH_REPO}{yol}",
                            headers=h, timeout=300, **kw)


def taslak_sakla(yol):
    """Taslak videoyu tam kalitede GitHub'da (gizli depo, 'taslak' surumu) saklar.
    Telegram botlari 20 MB'den buyuk dosyayi geri indiremedigi icin gerekli."""
    if not (GH_TOKEN and GH_REPO):
        return False
    try:
        r = _gh("GET", "/releases/tags/taslak")
        if r.status_code == 404:
            r = _gh("POST", "/releases", json={"tag_name": "taslak", "name": "taslak", "prerelease": True})
        r.raise_for_status()
        rel = r.json()
        for a in rel.get("assets", []):
            if a["name"] == "taslak.mp4":
                _gh("DELETE", f"/releases/assets/{a['id']}")
        url = rel["upload_url"].split("{")[0] + "?name=taslak.mp4"
        with open(yol, "rb") as f:
            u = _gh("POST", url, data=f, headers={"Content-Type": "video/mp4"})
        u.raise_for_status()
        return True
    except Exception as e:
        print("taslak saklanamadi:", e)
        return False


def taslak_indir(yol):
    rel = _gh("GET", "/releases/tags/taslak").json()
    a = next(a for a in rel.get("assets", []) if a["name"] == "taslak.mp4")
    r = _gh("GET", f"/releases/assets/{a['id']}", headers={"Accept": "application/octet-stream"})
    r.raise_for_status()
    with open(yol, "wb") as f:
        f.write(r.content)


def onayli_yukle(d):
    o = d.get("onay")
    if not o:
        return
    yol = os.path.join(CIKTI, "onay.mp4")
    os.makedirs(CIKTI, exist_ok=True)
    if o.get("depo"):
        taslak_indir(yol)
    else:
        tg_indir(o["file_id"], yol)
    vid = yt_yukle(yol, o["veri"], d["gizlilik"])
    d["onay"] = None
    d["gecmis"] = (d["gecmis"] + [o["veri"].get("baslik", "")])[-30:]
    durum_yaz(d)
    mesaj(f"Onaylanan video YouTube'a yuklendi:\nhttps://youtube.com/shorts/{vid}")


GUNCEL_TALIMAT = """Bugunun tarihi: {tarih}. Sen EA SPORTS FC 27 Ultimate Team uzerine Turkce YouTube Shorts kanali icin icerik arastirmacisisin.
Google aramasini kullanarak SON 3 GUNDE FC 27 Ultimate Team'de olan GUNCEL gelismeleri bul: yeni promo/kampanya, yeni SBC'ler,
TOTW, yeni Evolution'lar, hedefler (objectives), resmi EA duyurulari, oyun guncellemeleri, transfer pazarindaki belirgin hareketler.
Resmi olmayan sizinti/leak bilgilerini kullanma.

Kanalin son videolarinin basliklari (bunlarla AYNI konuyu ya da ayni oyuncuyu tekrar SECME):
{gecmis}

Bu gelismelerden izleyicinin en cok merak edecegi, son videolarda islenmemis TEK bir konu sec ve onu arastir.
Kurallar:
- Sadece arama sonuclarinda gercekten gecen bilgileri kullan. Emin olmadigin reyting, fiyat, tarih veya oyuncu YAZMA.
- Oyuncu kartlari icin: ad, kart turu, reyting, mevki, varsa yaklasik fiyat ve kaynakta yaziyorsa 6 ana istatistik.
- En fazla 4 oyuncu, en fazla 4 gelisme maddesi (her madde tarihli).
- Son 3 gunde kayda deger yeni bir sey yoksa "bulunamadi": true dondur.

Sadece su JSON'u yaz, baska hicbir sey yazma:
{{"konu":"secilen konu, kisa","ozet":"2-3 cumlelik Turkce ozet","bulunamadi":false,
 "haberler":["kisa Turkce madde"],
 "oyuncular":[{{"ad":"...","kart":"...","reyting":"...","mevki":"...","fiyat":"...","statlar":[],"not":"..."}}]}}"""


FORUM_TALIMAT = """Bugunun tarihi: {tarih}. Sen EA SPORTS FC 27 Ultimate Team uzerine Turkce ogretici YouTube Shorts
kanali icin icerik arastirmacisisin. Google aramasini kullanarak SON 7 GUNDE oyuncu topluluklarinda en cok konusulan
OYNANIS sorununu ya da sorusunu bul: Reddit (r/EASportsFC, r/fut, r/EASFC), EA resmi forumlari (answers.ea.com),
FUT.GG ve FUTBIN forumlari, oyun icerik ureticilerinin rehberleri. Odak: savunma, hucum, pas, sut, yetenek hareketleri,
ozel taktikler, dizilisler, meta, oyun ici kontroller (mac icinde oyuncunun ne yapacagi).

Kanalin son videolarinin basliklari (bunlarla AYNI konuyu SECME):
{gecmis}

Kurallar:
- Topluluktan gelen TEK bir somut soruyu sec (ornek: "Herkes kanattan ortayla gol atiyor, nasil durdurulur?").
- Toplulugun ve deneyimli oyuncularin onerdigi en iyi 2-3 cozumu, oyunda hemen denenebilir adimlar halinde yaz:
  hangi durumda, hangi tusa nasil basilir (PlayStation tus adlariyla), neden ise yarar.
- Sadece arama sonuclarinda gercekten gecen bilgileri kullan, tus/ayar uydurma. Emin degilsen o adimi yazma.
- Bu konuyu anlatmak icin hangi mac animasyonu uygun: pres, kanat, duvar, kontra, savunma, sut, pas (1-2 tane sec).
- Uygun bir konu yoksa "bulunamadi": true dondur.

Sadece su JSON'u yaz, baska hicbir sey yazma:
{{"konu":"topluluk sorusu, kisa","kaynak":"nerede konusuluyor (or. Reddit r/EASportsFC)","bulunamadi":false,
 "cozumler":["somut adim: durum -> tus -> sonuc"],"senaryolar":["kanat"]}}"""


def forum_is(d, kota_bildir=False):
    """Forumlarda/Reddit'te son gunlerde en cok konusulan oynanis sorusunu bulup ogretici video isi dondurur."""
    try:
        tarih = tr_simdi().strftime("%d.%m.%Y")
        gecmis = "\n".join(f"- {b}" for b in (d.get("gecmis") or [])[-30:]) or "- (yok)"
        govde = {
            "contents": [{"role": "user", "parts": [{"text": FORUM_TALIMAT.format(tarih=tarih, gecmis=gecmis)}]}],
            "tools": [{"google_search": {}}],
            "generationConfig": {"temperature": 0.4},
        }
        r = gemini_istek(model_sec("text")[:2], govde)
        yazi = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
        m = re.search(r"\{.*\}", yazi, re.S)
        sonuc = json.loads(m.group(0)) if m else {}
    except Exception as e:
        print("forum konusu bulunamadi:", str(e)[:200])
        if kota_bildir and "GEMINI_YOGUN" in str(e):
            raise
        return None
    if sonuc.get("bulunamadi") or not sonuc.get("konu") or not sonuc.get("cozumler"):
        return None
    konu = str(sonuc["konu"])[:120]
    if any(_sade(konu)[:20] and _sade(konu)[:20] in _sade(g) for g in d.get("gecmis") or []):
        return None
    sen = [x for x in (sonuc.get("senaryolar") or []) if x in SENARYO][:2]
    not_ = (f"FORUMDAN ÖĞRETİCİ KONU: {konu}\nTopluluğun konuştuğu yer: {sonuc.get('kaynak', '')}\n"
            "Önerilen çözümler:\n" + "\n".join(f"- {c}" for c in sonuc["cozumler"][:3]) +
            "\n\nBu bir öğretici video: ilk bölümde topluluğun sorununu söyle (\"Forumlarda herkes şunu soruyor...\" gibi), "
            "sonra çözümleri sırayla anlat. Tuş anlatılan bölümde görsel 'kumanda' olsun, adım adım anlatımda 'liste'.")
    return {"tur": "konu", "not": not_, "_guncel": konu}


def guncel_is(d):
    """Gunun guncel FC 27 gelismesini Google aramasiyla bulur, son videolarla cakismayan bir is dondurur.
    Bulamazsa None (o zaman sabit konu listesi kullanilir)."""
    try:
        tarih = tr_simdi().strftime("%d.%m.%Y")
        gecmis = "\n".join(f"- {b}" for b in (d.get("gecmis") or [])[-30:]) or "- (yok)"
        govde = {
            "contents": [{"role": "user", "parts": [{"text": GUNCEL_TALIMAT.format(tarih=tarih, gecmis=gecmis)}]}],
            "tools": [{"google_search": {}}],
            "generationConfig": {"temperature": 0.4},
        }
        r = gemini_istek(model_sec("text")[:2], govde)  # arama kotasi doluysa vakit kaybetme
        yazi = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
        m = re.search(r"\{.*\}", yazi, re.S)
        sonuc = json.loads(m.group(0)) if m else {}
    except Exception as e:
        if "GEMINI_YOGUN" in str(e):  # arama kotasi dolu: guncel konu yerine hazir konuyla devam
            print("guncel konu atlandi (Google arama kotasi dolu)")
            return None
        print("guncel konu bulunamadi:", e)
        return None
    if sonuc.get("bulunamadi") or not (sonuc.get("haberler") or sonuc.get("oyuncular")) or not sonuc.get("konu"):
        return None
    konu = str(sonuc["konu"])[:120]
    if any(_ad_eslesir(konu, g) and len(_sade(konu)) > 8 and _sade(konu) in _sade(g) for g in d.get("gecmis") or []):
        return None
    not_ = str(sonuc.get("ozet", ""))
    if sonuc.get("haberler"):
        not_ += "\nGelismeler:\n" + "\n".join(f"- {h}" for h in sonuc["haberler"][:4])
    oyuncular = (sonuc.get("oyuncular") or [])[:4]
    if oyuncular:
        not_ += "\nOyuncular:\n" + "\n".join(
            f"- {o.get('ad')} | {o.get('kart', '')} | {o.get('reyting', '')} {o.get('mevki', '')} | {o.get('fiyat', '')} | statlar: {o.get('statlar') or '-'}"
            for o in oyuncular)
    not_ = fiyat_sade(not_)
    return {"tur": "arastirma", "not": f"GÜNCEL KONU: {konu}\n{not_}\n\nBu bir güncel haber videosu: "
            "yalnızca yukarıdaki bilgileri kullan, eski genel ipuçlarını tekrarlama. Oyuncu varsa her birine 'oyuncu' görselli bölüm aç.",
            "_guncel": konu}


def uret(d, yukle):
    is_ = siradaki_is(d, tuket=False)
    if is_.get("tur") == "konu":
        # Kullanicinin siraya koydugu is yoksa: bir gun forumlardan ogretici konu, bir gun guncel haber;
        # biri bulunamazsa digeri, ikisi de yoksa sabit konu listesi
        sira = (forum_is, guncel_is) if tr_simdi().toordinal() % 2 == 0 else (guncel_is, forum_is)
        for f_ in sira:
            g = f_(d)
            if g:
                is_ = g
                break
    is_["gecmis"] = d["gecmis"]
    mesaj(f"Video hazirlaniyor ({'yayin' if yukle else 'deneme'})... Konu: {is_['not'][:120]}")
    from stadyum import sinyal
    veri = metin_uret(is_)
    if not sinyal.yayin_uygun(veri):
        if is_.get("_guncel") or is_.get("tur") == "konu":
            veri = metin_uret({"tur":"konu", "gecmis":d["gecmis"],
                               "not":"FC 27 Ultimate Team Rivals maçında presi kısa pasla aşmayı anlat. PlayStation klasik düzende kısa pas Çarpı. Sadece saha içi oyun."})
        if not sinyal.yayin_uygun(veri):
            raise RuntimeError("FUT dışı içerik veya paket konusu engellendi.")
    try:
        veri["_ea_resimler"] = ea_gorsel_topla()
    except Exception as e:
        print("EA gorselleri alinamadi:", e)
    yol = os.path.join(CIKTI, "video.mp4")
    sure = video_yap(veri, d.get("ses", SES_ADI), yol)
    ozet = f"{veri.get('baslik', '')}\nSure: {sure:.0f} sn"
    if yukle and d.get("taslak_mod"):
        fid = video_gonder(yol, f"TASLAK (yuklenmedi)\n{ozet}")
        if not fid:
            raise RuntimeError("Taslak video Telegram'a gonderilemedi.")
        d["onay"] = {"file_id": fid, "depo": taslak_sakla(yol), "veri": {k: veri.get(k) for k in ("baslik", "aciklama", "etiketler")}}
        d["bekleyen_yayin"] = False
        if not is_.get("_guncel"):
            siradaki_is(d, tuket=True)
        d["son_yayin"] = tr_simdi().strftime("%Y-%m-%d")
        durum_yaz(d)
        mesaj(taslak_kontrol(veri) + "\n\nBegendiysen: onayla\nBegenmediysen: reddet")
        return
    if yukle:
        try:
            yt_token()
        except RuntimeError as e:
            # YouTube izni bitmis: videoyu bosa harcama, Telegram'a gonder ve bugun icin tekrar deneme
            video_gonder(yol, "YouTube'a yuklenemedi (izin bitmis), video burada:\n" + ozet)
            d["bekleyen_yayin"] = False
            if not is_.get("_guncel"):
                siradaki_is(d, tuket=True)
            d["son_yayin"] = tr_simdi().strftime("%Y-%m-%d")
            d["gecmis"] = (d["gecmis"] + [veri.get("baslik", "")])[-30:]
            durum_yaz(d)
            mesaj("YouTube izni bitmis, bu yuzden video yuklenmedi ama yukarida. Elle yukleyebilirsin. "
                  "Izin yenilenene kadar bot her gun videoyu sana buradan gonderecek.")
            print("YouTube izni yok:", str(e)[:120])
            return
        vid = yt_yukle(yol, veri, d["gizlilik"])
        d["bekleyen_yayin"] = False
        if not is_.get("_guncel"):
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
    VIDEO_AYAR.update(d.get("video_ayar") or {})
    try:
        isler = komutlari_isle(d) if mod == "tick" else [mod]
        if mod == "tick":
            stadyum_bekleyen()
        durum_yaz(d)
        if not TG_CHAT and mod == "tick":
            print("TELEGRAM_CHAT_ID yok; sadece sohbet numarasi bildiriliyor.")
            return
        simdi = tr_simdi()
        seri = seri_adimi(d, simdi) if mod == "tick" else False
        if seri and "yayinla" not in isler:
            d["bekleyen_yayin"] = False
        if (mod == "tick" and not seri and d["aktif"] and simdi.hour >= d["saat"]
                and d["son_yayin"] != simdi.strftime("%Y-%m-%d") and "yayinla" not in isler):
            isler.append("yayinla")
        if d.get("bekleyen_yayin") and "yayinla" not in isler:
            isler.append("yayinla")
        for is_ in isler:
            if is_ == "yayinla":
                d["bekleyen_yayin"] = True
                durum_yaz(d)
            if is_ == "onayla":
                onayli_yukle(d)
            else:
                uret(d, yukle=(is_ == "yayinla"))
            durum_yaz(d)
        for is_ in [k for k in d["kuyruk"] if k.get("tur") == "reklam"]:
            if d.get("onay"):
                break  # once bekleyen taslak onaylanmali/reddedilmeli
            reklam_taslak(d)
            d["kuyruk"].remove(is_)
            durum_yaz(d)
        for is_ in [k for k in d["kuyruk"] if k.get("tur") == "tanitim"]:
            if d.get("onay"):
                break  # once bekleyen taslak onaylanmali/reddedilmeli
            tanitim_taslak(d)
            d["kuyruk"].remove(is_)
            durum_yaz(d)
        for is_ in [k for k in d["kuyruk"] if k.get("tur") == "klip"]:
            if d.get("onay"):
                break  # once bekleyen taslak onaylanmali/reddedilmeli
            klip_taslak(d, is_)  # hata olursa is sirada kalir
            d["kuyruk"].remove(is_)
            durum_yaz(d)
        for is_ in [k for k in d["kuyruk"] if k.get("tur") == "ekran"]:
            if d.get("onay"):
                break  # once bekleyen taslak onaylanmali/reddedilmeli
            ekran_taslak(d, is_)  # hata olursa is sirada kalir
            d["kuyruk"].remove(is_)
            durum_yaz(d)
        while d.get("arastirma_kuyruk") and not d.get("onay"):
            konu = d["arastirma_kuyruk"][0]
            bugun = tr_simdi().strftime("%Y-%m-%d")
            if not isinstance(konu, dict):
                # internetten arastirma kotasi pahali: ayni gun bir kereden fazla deneme
                if d.get("arastirma_deneme") == bugun:
                    break
                d["arastirma_deneme"] = bugun
                durum_yaz(d)
            arastirma_taslak(d, konu)  # hata olursa konu sirada kalir
            d["arastirma_kuyruk"].pop(0)
            durum_yaz(d)
    except Exception as e:
        durum_yaz(d)
        if "GEMINI_YOGUN" in str(e):
            if d.get("son_hata") != tr_simdi().strftime("%Y-%m-%d"):
                d["son_hata"] = tr_simdi().strftime("%Y-%m-%d")
                durum_yaz(d)
                mesaj("Gemini su an yogun ya da kota dolu. Isler sirada bekliyor, bot her saat kendisi tekrar deneyecek.")
            return
        mesaj(f"HATA: {str(e)[:900]}")
        raise
    finally:
        if VIDEO_AYAR.pop("_balon_kullanildi", False):
            d.setdefault("video_ayar", {})["balon"] = ""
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
             "metin": "İki: rakibe koşarak dalıyorsun. L2'ye basılı tut, geri geri yürüyerek önünde kal.",
             "gorsel": {"tur": "kumanda", "tuslar": ["L2"], "eylem": "BASILI TUT"}},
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
    elif mod == "tanitim":
        d = durum_oku()
        if d.get("onay") and "futjeton.net" in str((d["onay"].get("veri") or {}).get("baslik", "")):
            d["onay"] = None  # eski tanitim taslaginin yerine yenisi gelir
        if d.get("onay"):
            mesaj("Once bekleyen taslagi onayla ya da reddet; tanitim videosu siraya alindi.")
        if not any(k.get("tur") == "tanitim" for k in d["kuyruk"]):
            d["kuyruk"].append({"tur": "tanitim"})
        durum_yaz(d)
        calistir("tick")
    elif mod == "tanitim-test":
        tanitim_taslak({}, tam.split()[1] if len(tam.split()) > 1 else "https://futjeton.net", sahte=True)
    elif mod in ("arastir", "arastirma"):
        d = durum_oku()
        d["arastirma_kuyruk"].append(tam.split(None, 1)[1] if len(tam.split(None, 1)) > 1 else "Bu haftanin TOTW kadrosu")
        durum_yaz(d)
        calistir("tick")
    else:
        print("Bilinmeyen mod:", mod)
