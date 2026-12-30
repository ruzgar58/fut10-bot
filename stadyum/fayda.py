"""Konu başlığını maçtaki karara bağla. Dış kaynaklardan ham metin taşıma."""
import re
from math import log1p
from stadyum import sinyal

# Sıra önemli. Örneğin kornerden sonra kontra, önce duran top dersi sayılır.
_ALAN = {
    'duran': r'korner|frikik|penalti|duran top|kale vurusu',
    'kadro': r'butce|kimya|evrim|kkg|kart|playstyle|oyun tarzi|kadro',
    'savunma': r'savun|stoperle|kapatmali|mudahale|pres yap|gol yi|defans|on libero|top kap|geri cek|baski yap|arkama kac|karsi ne yap|takim baskisi|rakip hep kanat|r1 e basili',
    'yonetim': r'ondeyken|skor|son dakika|beraber|mac ver|son atak|yorul|mac kayb|div [1-9]',
    'taktik': r'dizilis|taktik|4 [12345] [12345]|uc stoper|orta sahayi|yalniz kal',
    'ayar': r'kamera|ayar|oyuncu degis|oyuncu sec|analogla oyuncu',
    'pas': r'pas|kosu|ofsayt|baski|pres|orta ac|kanat degis|bindir|rakip surekli bas|ikiye bir|duvar pas',
    'kontrol': r'calim|makas|sahte sut|top cek|ilk dokun|topu sak|topu koru|omuz|sirt[ia] donuk|dripling',
    'bitiris': r'sut|kaleci|gol|dire[kg]|plase|asirtma|kose|vurmali|bitiricilik|zayif aya',
}


def alan(konu):
    s = sinyal._sade(konu.partition('||')[0]) if isinstance(konu,str) else ''
    return next((k for k,p in _ALAN.items() if re.search(r'\b(?:'+p+')',s)), None)


def puan(konu, gecmis, model=None):
    """Somut sorun, seçim ve denenebilir hareket. İzlenme tahmini değildir."""
    s = sinyal._sade(konu.partition('||')[0])
    a = alan(konu)
    sorun = bool(re.search(r'\b(?:neden|niye|kaybed|takil|kapat|kapan|kesil|blok|bos|yanlis|kacir|gol yi|baski|sikisi|yetis|durd|gec kal)',s))
    karar = bool(re.search(r'\b(?:mi|mu|ne zaman|hangi\w*|ner\w*|kim\w*|yoksa)\b',s))
    dene = bool(re.search(r'\b(?:nasil|pas|kos|kapat|vur|aci|sut|savun|hamle|dokun|tut|cek|degis|koru|calim|don|oyna|bas|sec|cik)',s))
    yakin = [alan(b) for b in list(gecmis)[-4:]]
    tekrar = yakin.count(a) if a else 0
    tema = sinyal.tema(konu)
    eski = model.tema.get(tema,0.) if tema and model and model.etkin else 0.
    return .12*sorun + .12*karar + .12*dene + eski - .25*tekrar


def en_iyi(aday, gecmis, model=None):
    def deger(a):
        destek = 2*a.get('yorum',0) + a.get('kanal',0) + a.get('izl',0)
        return 1.2*log1p(destek) + puan(a['konu'],gecmis,model)
    return max(aday,key=deger)


def yalniz_puan(v):
    """Kart puanı bilmecesinin senaryo olarak geri gelmesini engelle."""
    metin = ' '.join([str(v.get('baslik',''))] +
                     [str(b.get('metin','')) for b in v.get('bolumler',[])])
    s = sinyal._sade(metin)
    return bool(re.search(r'\b(?:sut|pas|hiz|dripling|fizik|genel|reyting)\w* .{0,30}(?:kim\w*|hangi\w*) .{0,24}(?:yuksek|fazla|onde)|'
                          r'\b(?:kim\w*|hangi\w*) .{0,30}(?:sut|pas|hiz|reyting)\w* .{0,16}(?:yuksek|fazla)',s))
