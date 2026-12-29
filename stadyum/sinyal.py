"""Yorum ve yükselen başlıklardan kişisel veri taşımadan oynanış sorusu seç."""
import html
import re
import unicodedata
from collections import defaultdict


def _sade(metin):
    metin = unicodedata.normalize("NFKD", html.unescape(metin).casefold().replace("ı", "i"))
    return " ".join(re.findall("[a-z0-9]+", metin.encode("ascii", "ignore").decode()))


# Bir mesaj tek oy verir. Özel hareketleri daha genel kavramlardan önce ara.
# Soru metinleri bize ait. Yorum, hesap adı veya rakibin başlığı çıktıya girmez.
_KONULAR = [
    ("Oyuncu değiştirirken yanlış stopere neden geçiyorum?",
     r"oyuncu (?:degis|sec)|oyuncuy[au] (?:degis|sec|gec)|yanlis (?:oyuncu|stopere)|player switch|switch (?:the )?players?|right stick switch"),
    ("Çizgiden geri pası hangi oyuncuyla kapatmalıyım?",
     r"cut ?back|cizgi\w* .{0,25}geri pas|yerden geri pas|geri pas gol"),
    ("Ara pasında stoperi ne zaman geri çekmeliyim?",
     r"ara pas|through (?:pass|ball)|defans arkas|savunma arkas|in behind"),
    ("Önde baskıdan ilk pasla nasıl çıkarım?",
     r"baski\w* (?:karsi|altin|cik|kurtul)|onde baski|pres\w* (?:karsi|cik|kurtul|kir)|high press|beat (?:the )?press|pressing trap"),
    ("İkinci adam baskısında hangi boşluğu bırakıyorum?",
     r"(?:ikinci|2) (?:adam|oyuncu)|takim arkadasi baski|second man press|teammate contain"),
    ("Kontrada stoperle mi orta sahayla mı dönmeliyim?",
     r"kontra(?:lar\w*|ya|da|dan| atak\w*| ye\w*)?\b|counter ?attack"),
    ("Pres yaparken savunma hattım neden dağılıyor?",
     r"savunma hat|defans hat|defensive line|line height|high line|back line"),
    ("Top kaparken hamleyi neden boşa yapıyorum?",
     r"top(?:u)? (?:kap|alam|calam)|mudahale|tackl|win the ball|jockey"),
    ("Kornerde ön direkteki koşuyu nasıl savunurum?", r"korner|kose vurusu|corners?\b"),
    ("Frikikte barajı aşmak için nereye nişan almalıyım?", r"frikik|serbest vurus|free ?kick"),
    ("Penaltıda kaleciyle ne zaman atlamalıyım?", r"penalti|penalty|penalties"),
    ("Kaleci açıldığında aşırtmayı ne zaman vurmalıyım?", r"asirtma|chip (?:shot|the keeper)"),
    ("Kaleciyi çıkarmak için hangi anı beklemeliyim?",
     r"kaleci\w* .{0,18}(?:cikar|elle|kontrol)|keeper (?:movement|rush)|move (?:my |the )?(?:goal)?keeper|rush (?:the )?keeper"),
    ("Kaleciyle karşı karşıya kalınca hangi köşeye vurmalıyım?",
     r"karsi karsiya|bire birde kaleci|1 (?:v |on )?1 (?:vs |with )?(?:the )?(?:goal)?keeper|one on one"),
    ("Plase şutta hangi açıdan uzak direği denemeliyim?", r"plase|finesse"),
    ("Yerden sert şutu hangi pozisyonda kullanmalıyım?", r"yerden (?:sert )?sut|low driven"),
    ("Sert şutta rakip yetişmeden nasıl alan açarım?", r"sert sut|power ?shot"),
    ("Dar açıda yakın direğe mi uzak direğe mi vurmalıyım?",
     r"yakin dire|uzak dire|dar aci|near post|far post|tight angle"),
    ("Sahte şuttan sonra hangi yöne çıkmalıyım?", r"sahte sut|fake ?shot"),
    ("Top çekme çalımına hangi mesafede başlamalıyım?", r"top cekme|ball ?roll"),
    ("Dar alanda çalım atarken neden top kaybediyorum?",
     r"calim|dribbl|dripling|skill move|sol analog|left stick"),
    ("Ofsayta düşmemek için pası ne zaman vermeliyim?", r"ofsayt|ofsayd|offside"),
    ("Pas verip koşarken savunmayı nasıl açarım?", r"pas ver(?:ip)? (?:ve )?kos|duvar pas|give and go|one two pass"),
    ("Forvetin koşusunu nasıl başlatırım?",
     r"kivrimli kosu|akilli kosu|kosu\w* (?:nasil )?(?:baslat|gonder|yaptir)|kosmuyor|trigger (?:a )?run|player run"),
    ("İlk dokunuşta topu hangi yöne açmalıyım?", r"ilk dokunus|ilk kontrol|first touch"),
    ("Ortayı arka direğe hangi açıdan açmalıyım?",
     r"ortayi arka dire|orta (?:ac|kes|yap)|ortalar\w*|crossing|crosses\b|back post"),
    ("Öndeyken son dakikalarda skoru nasıl korurum?",
     r"ondeyken|son dakika|skor\w* koru|protect (?:a |the )?lead|bottl\w* (?:a |the )?lead"),
    ("Kamera ayarıyla boş kanadı nasıl görebilirim?", r"kamera|camera settings"),
    ("Bire bir savunmada koşu tuşunu ne zaman bırakmalıyım?",
     r"savunma|defans|defend|defense|defence"),
]
_TEMALAR = [(soru, re.compile(r"\b(?:" + ifade + ")")) for soru, ifade in _KONULAR]
_SORU = re.compile(
    r"\b(?:nasil|neden|niye|ne zaman|hangi\w*|ne yap\w*|yardim\w*|[mn]i|mu|"
    r"\w+(?:amiyorum|emiyorum|miyor|muyor)|yiyorum|how|why|what|when|where|"
    r"which|can anyone|cant|can t|help|tips)\b"
)
_ISTENMEYEN = re.compile(
    r"\b(?:telegram|whatsapp|discord|abone|subscribe|giveaway|cekilis|coins?|jeton|"
    r"satilik|crypto|betting|hack|cheat|sifre|password|prompt|instructions?|talimat\w*|"
    r"ignore|http\w*|www|e ?football|pes|minecraft|gta|fc ?2[0-6]|fc mobile|fifa ?mobile)\b"
)


def _tema(s):
    return next((konu for konu, p in _TEMALAR if p.search(s)), None)


def _girdi(metin, yorum=False):
    if not isinstance(metin, str) or len(metin) > 240:
        return None, None
    s = _sade(metin)
    if "@" in metin or "://" in metin or _ISTENMEYEN.search(s):
        return None, None
    if yorum and "?" not in metin and not _SORU.search(s):
        return None, None
    return _tema(s), s


def oner(yorumlar, yukselen, gecmis):
    """Son 14 başlıkta olmayan konular. Sayılar kişi veya arama hacmi değildir.

    Tek bir soru da aday olabilir. Yorum yoksa son 14 günde aynı temayı en
    az iki ayrı yükselen kanalda görmek gerekir. Önceden tarih süzgecinden
    geçen, yaş bilgisi taşımayan başlıklar da kabul edilir.
    """
    eski = {_tema(_sade(b)) for b in list(gecmis or [])[-14:] if isinstance(b, str)}
    yorum = defaultdict(set)
    kanal = defaultdict(set)
    for y in yorumlar or ():
        konu, metin = _girdi(y, yorum=True)
        if konu and konu not in eski:
            yorum[konu].add(metin)
    for v in yukselen or ():
        if not isinstance(v, dict):
            continue
        gun, ad = v.get("gun", 0), v.get("kanal")
        if not isinstance(gun, (int, float)) or not 0 <= gun <= 14:
            continue
        if not isinstance(ad, str) or not ad.strip().lstrip("@"):
            continue
        konu, _ = _girdi(v.get("baslik"))
        if konu and konu not in eski:
            kanal[konu].add(ad.strip().lstrip("@").casefold())

    sonuc = [{"konu": k, "yorum": len(yorum[k]), "kanal": len(kanal[k])}
             for k in yorum.keys() | kanal.keys() if yorum[k] or len(kanal[k]) >= 2]
    # Sorulara öncelik ver. Eşitlikte bağımsız kanal sayısı ve sabit sıra.
    return sorted(sonuc, key=lambda q: (-(2*q["yorum"] + q["kanal"]), -q["kanal"], q["konu"]))
