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
# Kart ve takım kurma sinyallerini kişisel yorum metni, oyuncu adı veya fiyat
# taşımadan kendi ders sorumuza çevir. Güncel ödül, maliyet veya güç iddiası yok.
_KKG = r"kkg\w*|sbc\w*|kadro kurma gorev\w*|squad building challenges?"
_TUTAR = r"\d+ ?(?:k|m|bin|milyon)(?:lik|luk|ya|a|den|dan)?\b"
_BUTCE = (r"(?:ucuz|butce\w*|ekonomik|budget|cheap|starter|baslangic|" + _TUTAR + r")"
          r".{0,24}(?:kadro|takim|squad|team|bek|stoper|forvet|kanat|kaleci|striker|winger|cb\b|midfielder)"
          r"|(?:kadro|takim|squad|team).{0,18}(?:butce|budget|" + _TUTAR + r")")
_KIYAS = (r"(?:kart\w*|oyuncu\w*|forvet\w*|stoper\w*|kaleci\w*|player\w*|card\w*)"
          r" .{0,20}(?:kiyas|karsilastir|vs\b|compar|tier ?list|hangisi|review|inceleme)"
          r"|(?:hangi|iki|which|compare|best) (?:oyuncu\b|kart|forvet\b|stoper\b|kaleci\b|card|striker|player)"
          r"|(?:kart|card) .{0,20}(?:mi\b|mu\b|or\b)|(?:kim daha iyi|who is better|which is better)"
          r"|(?:fut ?27|ultimate team|fc ?27).{0,50} vs .{1,50}$")
_WL = r"weekend ?league|hafta sonu ligi|wl\b|(?:fut|fc) ?champ(?:ion)?s\b|champs\b"
_RIVALS = r"(?:division ?)?rivals\w*|klasman rakipleri"
_FUT_KONULAR = [
    ("KKG kartı ilk on birimde hangi boşluğu doldurur?", _KKG),
    ("Bütçeli kadroda ilk hangi mevkiyi güçlendirmeliyim?", _BUTCE),
    ("İki kartı kıyaslarken hangisi oyunuma daha uygun?", _KIYAS),
    ("Evrim için kadromdaki hangi oyuncuyu seçmeliyim?",
     r"evrim\w*|evo(?:s|lutions?)?\b"),
    ("Kadro kimyası için hangi bağlantıya bakmalıyım?",
     r"kimya\w*|chemistry\b|chem (?:style|link)"),
]
_KONULAR = _FUT_KONULAR + [
    ("Şut puanı yüksekken kalecinin üstüne vurmamak için açıyı nasıl değiştiririm?",
     r"sut (?:puani|reytingi)|kaleci\w* (?:ustune|uzerine|ustune vur)|high shooting|shot angle"),
    ("Ceza sahasında bitiricilik mi, uzaktan şut mu daha önemli?",
     r"bitiricilik|finishing|long shots?"),
    ("Forvetin oyun tarzını hangi pozisyonda kullanabilirim?",
     r"play ?styles?|oyun tarz"),
    ("Maçın sonunda yorulan kanadı ne zaman değiştirmeliyim?",
     r"yorul|kondisyon|dayaniklilik|stamina|tired winger"),
    ("Savunmada kaleciyi erken çıkarınca hangi pas yolunu açıyorum?",
     r"kaleci\w* erken (?:cik|ac)|keeper out too early"),
    ("Merkezde pres yerken geriye mi döneyim, kanada mı çıkayım?",
     r"merkez\w* (?:pres|baski)|press in midfield"),
    ("Sırtım dönükken ilk dokunuşu hangi tarafa yapmalıyım?",
     r"sirt\w* .{0,20}(?:ilk dokun|ilk kontrol)|first touch with my back"),
    ("Skor berabereyken son hücumda kaç oyuncuyla risk almalıyım?",
     r"(?:skor |mac )?berabere\w* .{0,22}(?:son|risk)|last attack at a draw"),
    # "Kornerden kontra yiyorum" gibi iki terimli sorunlar tek terimlerden önce.
    ("Kendi kornerimden sonra kontrayı nasıl durdururum?",
     r"(?:korner|kose vurusu|corner).{0,50}(?:kontra|counter)|(?:kontra|counter).{0,50}(?:korner|corner)"),
    ("Kısa kornerde topu verince nereye koşmalıyım?",
     r"kisa (?:korner|kose vurusu)|korner\w* kisa|short corner"),
    ("Kaleciden seken topa kim koşmalı?",
     r"(?:kaleci|direk|direg|sut)\w* .{0,18}(?:donen|seken|dondur)|seken top|ikinci top|rebound|second ball"),
    ("İkiye birde stoper pası kapatırsa şut mu, pas mı?",
     r"(?:ikiye bir|2 ?v(?:s)? ?1|2 ye 1|two (?:on|versus) one)(?:de|i|den)?\b|sut mu pas mi|shoot or pass"),
    ("Kale vuruşunda iki forvet basınca kime pas vermeliyim?",
     r"kale vurusu|aut(?:tan|ta| atisi)|goal ?kick|kaleci\w* .{0,16}(?:oyun kur|pasla cik)|play(?:ing)? out (?:of|from) the back"),
    ("Kapanan rakibi açmak için ilk pası nereye atmalıyım?",
     r"kapanan rakip|rakip .{0,18}(?:kapaniyor|geri cekil)|besli (?:defans|savunma)|geride (?:besli|bekle)|low block|park(?:ing)? the bus|(?:5|five) (?:at the back|back)"),
    ("Kanat değiştirirken uzak taraftaki boşluğu nasıl görürüm?",
     r"kanat degis|kanadi degis|ters (?:kana[td]|top|pas)|oyunun yonunu degis|switch (?:the )?(?:play|wing|flank)|switching (?:the )?play"),
    ("Bek bindirince çizgideki koşuya kim eşlik etmeli?",
     r"bek\w* .{0,12}bindir|bindir\w* .{0,10}bek|(?:overlap|underlap)\w* (?:full ?back|run)|full ?backs? .{0,14}overlap"),
    ("Bek ileride kaldığında kanadı kim kapatmalı?",
     r"bek\w* .{0,25}(?:ileride kal|geri donm|arkasi|geri gelm)|bek arka|behind (?:my |the )?full ?backs?|full ?backs? .{0,18}(?:caught|track back|come back|out of position)"),
    ("Arka direkte boş kalan oyuncuyu nasıl savunurum?",
     r"(?:arka|ikinci|uzak) dire\w* .{0,24}(?:bos|tut|savun|kapat|gol y[ei]|adam)|(?:defend|stop|conced\w*) .{0,25}(?:far|back) post|(?:far|back) post .{0,15}(?:free|unmarked)"),
    ("Çizgiden geri pası erken mi veriyorum?",
     r"(?:cizgi\w* .{0,20})?geri pas\w* .{0,22}(?:ver|at|kesil|erken)|(?:score|play|do|time) (?:from |a |with ){0,2}cut ?backs?"),
    ("Ara pasım kesiliyorsa koşuyu nasıl okumalıyım?",
     r"ara pas\w* .{0,26}(?:kesil|takil|gitmi|atmali|atilir|vermel|verilir|bosa|gecmi|ayarl)|(?:time|play|make|use|send|complete) (?:a |my |the )?through (?:passes|pass|balls?)|through (?:pass\w*|ball\w*) .{0,20}(?:intercept|overhit|connect|reach)"),
    ("Sırtı dönük forvetle dönmeli miyim, topu bırakmalı mıyım?",
     r"sirt\w* .{0,18}donuk|back to (?:the )?goal|hold ?up play|target (?:man|forward)"),
    ("İki stoperin arasında yalnız kalan forvete nasıl destek veririm?",
     r"(?:forvet|santrfor)\w* .{0,24}(?:yalniz|tek kal|destek|iki stoper)|(?:yalniz|destek) .{0,15}(?:forvet|santrfor)|isolated striker|striker .{0,18}isolated"),
    ("Topu saklarken omuz müdahalesinden nasıl kurtulurum?",
     r"topu? (?:govdeyle |vucutla )?(?:sakla|koru)|omuz (?:muda|ye|yi|at|omuza)|shield(?:ing)? (?:the )?ball|shoulder (?:barge|challenge|to shoulder)"),
    ("Pas neden yanlış oyuncuya gidiyor?",
     r"pas\w* .{0,25}(?:yanlis|istemedi|baska oyuncu|baska adam)|yanlis (?:adama|oyuncuya) pas|pass\w* .{0,25}(?:wrong player|wrong (?:man|target)|wrong recipient)"),
    ("Ceza sahasında şutumu neden hep blokluyorlar?",
     r"sut\w* .{0,22}(?:blok|engell|savunma\w* takil)|(?:block\w*|blok\w*) .{0,16}(?:shot|sut)|shots? .{0,22}blocked"),
    ("Kısa pas yolum kapanınca üçgeni nasıl kurarım?",
     r"pas ucgen|ucgen pas|pas (?:acisi|yolu)\w* .{0,16}kapa|passing triangle|passing lanes? .{0,12}(?:blocked|closed)"),
    ("Ön liberoyla topa mı gitmeliyim, pas yoluna mı?",
     r"on libero|defansif orta saha|cdm\b|defensive midfield|holding midfield"),
    ("Zayıf ayağıma gelen topta düzeltmeli miyim, vurmalı mıyım?",
     r"(?:zayif|ters) aya[kg]|weak foot"),
    ("Topa sahibim ama neden pozisyon bulamıyorum?",
     r"topa .{0,10}sahi[pb]\w* .{0,28}(?:gol|sut|pozisyon)|pozisyon (?:bulam|uretem)|possession .{0,30}(?:score|chance|shot)"),
    ("Penaltıda köşeyi ne zaman seçmeliyim?",
     r"penalti\w* .{0,25}(?:atilir|atam|vur|kacir|koseyi sec|gol at)|(?:score|take|shoot) (?:a |the )?penalt|penalt\w* .{0,15}(?:miss|score)"),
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
     r"ortayi arka dire|arka dire\w* .{0,14}orta|orta (?:nasil )?(?:ac|kes|yap)|ortalar\w*|crossing|crosses\b|back post"),
    ("Öndeyken son dakikalarda skoru nasıl korurum?",
     r"ondeyken|son dakika|skor\w* (?:nasil )?koru|protect (?:a |the )?lead|bottl\w* (?:a |the )?lead"),
    ("Kamera ayarıyla boş kanadı nasıl görebilirim?", r"kamera|camera settings"),
    # Somut bir hareket varsa genel oyun modu adı o hareketi bastırmasın.
    ("Weekend League maçında öne geçince baskıyı nasıl kırarım?", _WL),
    ("Rivals maçında rakibin presini nasıl okurum?", _RIVALS),
    ("Ultimate Team dizilişinde iki forvete karşı merkezi nasıl tutarım?",
     r"taktik|tactics?|dizilis|formasyon|formation|(?:4 ?[12345] ?[12345](?: ?[12])?|3 ?5 ?2)\b"),
    ("Bire bir savunmada koşu tuşunu ne zaman bırakmalıyım?",
     r"savunma|defans|defend|defense|defence"),
]
_TEMALAR = [(soru, re.compile(r"\b(?:" + ifade + ")")) for soru, ifade in _KONULAR]
_SORULAR = {_sade(soru): soru for soru, _ in _KONULAR}
_SORU = re.compile(
    r"\b(?:nasil|neden|niye|ne zaman|hangi\w*|ne yap\w*|yardim\w*|[mn]i|mu|"
    r"\w+(?:amiyorum|emiyorum|miyor|muyor)|yiyorum|how|why|what|when|where|"
    r"which|can anyone|cant|can t|help|tips)\b"
)
_ISTENMEYEN = re.compile(
    r"\b(?:telegram|whatsapp|discord|abone|subscribe|giveaway|cekilis\w*|"
    r"satilik|crypto|betting|hack|cheat|sifre|password|prompt|instructions?|talimat\w*|"
    r"ignore|http\w*|www|e ?football\w*|pes\d*|minecraft|gta\d*|rocket league|"
    r"(?:ea ?(?:sports ?)?)?(?:fc|fut|ut) ?(?:20)?(?!27\b)[1-3]\d\b|fifa ?(?:\d+|mobile)|"
    r"(?:ea ?)?fc ?(?:\d+ ?)?mobile\w*|mobile|mobil\w*|career\w*|kariyer\w*|manager mode|"
    r"teknik direktor\w*|pro ?clubs?\w*|clubs\b|kulupler\w*|volta|"
    r"seasons|online sezon\w*|kick ?off mode|santra modu|football manager|"
    r"leaks?|sizinti\w*|invest\w*|motorway|zapatilla|real sociedad|tatuaj|"
    r"paket\w*|p+a+k+e+t+|p a k e t|pack\w*|p a c k|unbox\w*|unpack\w*|"
    r"odul\w*|reward\w*|(?:player ?)?pick(?:s|leri|ler|im|ten|den|te|teki|i)?|pp|oyuncu tercih paketi|"
    r"(?:fut|fc)?coin\w*|(?:fut)?jeton\w*|gold satis\w*)\b"
)
_SECIM = re.compile(r'\boyuncu secim\w*')
_KONTROL = re.compile(r'\b(?:analog|l1|r1|degistir|korner|manuel|otomatik|ayar|gecis|yanlis)')
_FUT = re.compile(
    r"\b(?:ultimate ?team\w*|ultimatetakim\w*|fut(?: ?27)?|ut ?27|ut|squad ?battles|"
    r"toty\w*|totw\w*|tots\w*|futbirthday|winter ?wildcards?|fut ?mas|"
    r"(?:icon|hero|ikon|special|ozel) (?:kart\w*|card\w*)|"
    + _WL + '|' + _RIVALS + '|' + _KKG + r")\b"
)
_FC27 = re.compile(r"\b(?:ea ?(?:sports ?)?)?fc ?27\b")
_KADRO = re.compile(r"\b(?:" + _BUTCE + r"|squad ?build|kadro kur|kart incele|player review|"
                    r"evrim|evo(?:s|lutions?)?\b|kimya|chemistry|icon\b|hero\b|kart\w*|cards?\b)")


def uygun(metin, kesin=False):
    """Önceden FUT bağlamı bilinen sorular serbest. Ham başlıkta FUT kanıtı ara."""
    if not isinstance(metin, str) or not 0 < len(metin) <= 240:
        return False
    s = _sade(metin)
    if not s or "@" in metin or "://" in metin:
        return False
    if _SECIM.search(s) and not _KONTROL.search(s):
        return False
    # Bütçe birimi ile satış çağrısını ayır. Sadece sayıya bitişik birim atılır.
    kontrol = s
    if re.search(r'\b(?:squad|team|takim|kadro)\w*', s) and not re.search(
            r'\b(?:sat\w*|alin\w*|uygun fiyat|kod|ucuz coin|buy|sell\w*|sale|cheap coin|free|discount|code|bedava)', s):
        kontrol = re.sub(r'\b' + _TUTAR + r' (?:coins?|jeton)\b', '', s)
    if _ISTENMEYEN.search(kontrol):
        return False
    return not kesin or bool(_FUT.search(s) or (_FC27.search(s) and _KADRO.search(s)))


def _tema(s):
    soru = _SORULAR.get(re.sub(r"^(?:ea (?:sports )?)?fc ?27 (?:de )?", "", s))
    if soru:
        return soru
    return next((konu for konu, p in _TEMALAR if p.search(s)), None)


def tema(metin):
    """Başlık veya arşiv sorusunun temasını döndür. Cevaptaki yan konu oy almaz."""
    return _tema(_sade(metin.partition("||")[0])) if isinstance(metin, str) else None


def _girdi(metin, yorum=False, kesin=False):
    if not uygun(metin, kesin=kesin):
        return None, None
    s = _sade(metin)
    if yorum and "?" not in metin and not _SORU.search(s):
        return None, None
    return _tema(s), s


def oner(yorumlar, yukselen, gecmis):
    """Son 14 başlıkta olmayan konular. Sayılar kişi veya arama hacmi değildir.

    Tek bir soru da aday olabilir. Yorum yoksa son 14 günde aynı temayı en
    az iki ayrı yükselen kanalda görmek gerekir. Önceden tarih süzgecinden
    geçen, yaş bilgisi taşımayan başlıklar da kabul edilir.
    """
    eski = {tema(b) for b in list(gecmis or [])[-14:]}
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
        # "kesif" RSS kayıtları video kimliği taşır. Kimliksiz, önceden
        # eşleştirilmiş soru metinleriyle de çalışmaya devam et.
        konu, _ = _girdi(v.get("baslik"), kesin='id' in v)
        if konu and konu not in eski:
            kanal[konu].add(ad.strip().lstrip("@").casefold())

    sonuc = [{"konu": k, "yorum": len(yorum[k]), "kanal": len(kanal[k])}
             for k in yorum.keys() | kanal.keys() if yorum[k] or len(kanal[k]) >= 2]
    # Sorulara öncelik ver. Eşitlikte bağımsız kanal sayısı ve sabit sıra.
    return sorted(sonuc, key=lambda q: (-(2*q["yorum"] + q["kanal"]), -q["kanal"], q["konu"]))


# Son adımda Gemini'nin metni de denetlenir. Yalnız ekrandaki ve sesli içerik,
# tanıtım ayarları ve kaynak linkleri bu metinlere dahil değildir.
_DIS = re.compile(r"\b(?:paket\w*|pack\w*|unbox\w*|p a c k|p a k e t|unpack\w*|player ?pick\w*|"
                  r"odul\w*|rewards?|fut ?draft rewards?|walkout|kariyer\w*|career\w*|pro ?clubs?\w*|"
                  r"volta|fc ?mobile|mobile|online sezon\w*|seasons|kulupler\w*|e ?football|"
                  r"(?:fut|fc) ?(?:2[0-6]|28)\b|oyuncu (?:secim|tercih) paketi)\b")


def yayin_uygun(v):
    def tara(x):
        if isinstance(x, str):
            s=_sade(x)
            return not (_DIS.search(s) or (_SECIM.search(s) and not _KONTROL.search(s)))
        if isinstance(x, list):
            return all(tara(y) for y in x)
        if isinstance(x, dict):
            return all(tara(y) for k,y in x.items() if k not in ('_kartlar','_ea_resimler','gecmis','id','kaynaklar'))
        return True
    return tara(v)
