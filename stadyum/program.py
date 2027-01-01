"""Haftalık 19.00 serisi. Dış metinler yalnız konu eşleştirmede kullanılır."""
import json
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit

import fut10 as F
import kartgunu
import seri
import sinyal
import yaz
import kalite
from stadyum import fayda

_DIZIN = Path(__file__).parent / 'bolumler'
_KISA = ('SORU CEVAP', 'ARAMA REHBERİ', 'KART DERSİ', 'SİZ SORDUNUZ',
         'TAKTİK', 'KOMİK ANLAR', 'OYUN İÇİ')
_SITELER = {'forum': ('forums.ea.com', 'reddit.com', 'forum.donanimhaber.com'),
            'soru': ('x.com', 'twitter.com')}


def yarin(gun, saat=19, tur=None):
    if tur:
        ad = dict(zip(seri.TAKVIM, _KISA)).get(tur, seri.AD[tur])
        return f'YARIN {int(saat):02d}.00 • {ad}'
    return f'YARIN {int(saat):02d}.00 • {_KISA[(gun.weekday()+1)%7]}'


def _arama(gun, gecmis, model=None):
    """Yalnız bu kanala izlenme getiren sorgular. Sorgu veya sayıyı dışarı iletme."""
    if not F.yt_izin():
        return None
    try:
        r = F.requests.get('https://youtubeanalytics.googleapis.com/v2/reports',
            params=dict(ids='channel==MINE', startDate=str(gun-timedelta(days=29)),
                        endDate=str(gun-timedelta(days=2)), dimensions='insightTrafficSourceDetail',
                        filters='insightTrafficSourceType==YT_SEARCH', metrics='views',
                        sort='-views', maxResults=25),
            headers={'Authorization': 'Bearer '+F.yt_token()}, timeout=12, allow_redirects=False)
        if r.status_code != 200:
            return None
        konular = {}
        for metin, sayi in r.json().get('rows', []):
            if isinstance(metin, str) and isinstance(sayi, (int,float)) and sayi > 0:
                aday = sinyal.oner([metin+'?'], [], gecmis)
                if aday:
                    k = aday[0]['konu']
                    konular[k] = konular.get(k,0) + sayi
        if konular:
            liste = [dict(konu=k, izl=n) for k,n in konular.items()]
            return fayda.en_iyi(liste, gecmis, model)['konu']
    except Exception:
        print('Kanal arama raporu alınamadı.')
    return None


def _site(web, alanlar):
    adres = urlsplit(str(web.get('uri') or ''))
    if adres.scheme != 'https' or not adres.hostname:
        return False
    alan = adres.hostname.lower()
    if alan == 'vertexaisearch.cloud.google.com' and adres.path.startswith('/grounding-api-redirect/'):
        alan = str(web.get('title','')).lower().strip()
    return any(alan == x or alan.endswith('.'+x) for x in alanlar)


def _web(tur, gun):
    """Yalnız istenen siteye atıfla desteklenmiş soru cümlelerini say."""
    alanlar = _SITELER[tur]
    hedef = ' OR '.join('site:'+x for x in alanlar)
    p = (f'{gun} itibarıyla son 14 günde ({hedef}) içinde FC 27 Ultimate Team '
         'oyuncularının gerçekten sorduğu farklı oynanış sorularını ara. Her satırda '
         'tek kısa soru ve kendi kaynak atfı. Türkçe veya İngilizce. Başlık dışında '
         'kişisel bilgi, yanıt, bağlantı ya da hesabın adını yazma. Kanıt yoksa boş bırak.')
    try:
        r = F.gemini_istek(F.model_sec('text')[:3], {
            'contents':[{'role':'user','parts':[{'text':p}]}],
            'tools':[{'google_search':{}}], 'generationConfig':{'temperature':.15}})
        m = r['candidates'][0]['groundingMetadata']
        iyi = {i for i, c in enumerate(m['groundingChunks']) if _site(c.get('web',{}), alanlar)}
        sorular = []
        for a in m['groundingSupports']:
            if iyi.intersection(a.get('groundingChunkIndices',[])):
                sorular.extend(a['segment']['text'].splitlines())
        return sorular[:30]
    except Exception:
        print('Doğrulanmış web sorusu alınamadı.')
        return []


def _icerik(v):
    import sinyal
    return sinyal.yayin_uygun(v) and not kalite.icerik(v)


def arsiv(gun,kullanilan,gecmis,model=None):
    # Hafta boyunca değişen ihtiyaçlar. Yakın tarihteki dersi başka isimle tekrarlama.
    konu = [
        'Kendi kornerimden sonra kontrayı nasıl durdururum? || İki oyuncuyla topa koşunca boş kalan merkezi göster. İkincisiyle pas yolunu tut.',
        'Zayıf ayağıma gelen topta düzeltmeli miyim, vurmalı mıyım? || Stoper uzaktayken bir dokunuşla güçlü ayağa al. Rakip yakınsa boş oyuncuya bırak.',
        'Merkezde pres yerken geriye mi döneyim, kanada mı çıkayım? || İkinci rakibi merkeze çekip boş beki bul. Zorlanan dikine pasla kıyasla.',
        'Skor berabereyken son hücumda kaç oyuncuyla risk almalıyım? || İki beki aynı anda çıkarınca kaybedilen topu ve birini geride tutmanın sonucunu göster.',
        'Savunmada kaleciyi erken çıkarınca hangi pas yolunu açıyorum? || Rakibin ikinci forvetine bıraktığı boş kaleyi göster. Bekleyen kaleciyle karşılaştır.',
        'Maçın sonunda yorulan kanadı ne zaman değiştirmeliyim? || Aynı bek bindirmesinde geriye koşu mesafesini incele. Puan veya süre uydurma.',
        'Şut puanı yüksekken kalecinin üstüne vurmamak için açıyı nasıl değiştiririm? || Aynı oyuncuyla iki deneme göster. Kaleci dar köşedeyse içeri çık ve uzak köşeyi hedefle.',
        'Sırtım dönükken ilk dokunuşu hangi tarafa yapmalıyım? || Önce baskı olan tarafa dönüp topu kaybet. İkinci denemede boş tarafa çık.',
        'KKG kartı ilk on birimde hangi boşluğu doldurur? || Önce aynı mevkide kimi keseceğini göster. '
        'Sonra aynı hücumu iki farklı oyuncu rolüyle göster. Güncel görev ve maliyet iddia etme.',
        'Bütçeli kadroda ilk hangi mevkiyi güçlendirmeliyim? || Rivals maçında iki golü aynı boşluktan '
        'yiyorsan önce o mevkide alternatif dene. Fiyat, isim veya reyting verme.',
        'Champions maçında tek pasla baskıyı nasıl kırarsın? || İkinci rakip yaklaşınca geri dönüp boş kanada çık.',
        'İki kartı kıyaslarken hangisi oyunuma daha uygun? || Arkaya koşan ve sırtı dönük pas alan forveti aynı hücumda göster.',
        'Rivals maçında topu kazanınca ilk nereye bakarsın? || Bir riskli pas ve yakındaki boş oyuncu üzerinden güvenli çıkış göster.',
        'KKG için yedek oyuncumu vermeli miyim? || Oyuna sonradan girecek yedek olmadan kanatta kalan boşluğu göster.'
    ]
    bas=(gun.isocalendar().week*3+{0:0,1:1,3:2}.get(gun.weekday(),0))%len(konu)
    havuz=konu[bas:]+konu[:bas]+list(seri.KONU.get('soru',[]))
    yakin = {sinyal.tema(b) for b in list(gecmis)[-14:]+kullanilan[-14:]}-{None}
    if seri.DEVAM not in kullanilan:
        # İki bölümlük pas kararını arşiv bir gün önce anlatmasın.
        yakin.add(sinyal.tema("İkiye birde şut mu pas mı?"))
    kalan=[k for k in havuz if k not in kullanilan and not kalite.kkg(k) and sinyal.uygun(k.split('||')[0])]
    yeni = [k for k in kalan if sinyal.tema(k) not in yakin]
    return max(yeni or kalan, key=lambda k:fayda.puan(k,gecmis,model), default=None) or seri.sec('soru',gun,kullanilan)


def _hazir(kodlar, kullanilan, gecmis, model=None):
    adaylar = []
    son = {sinyal.tema(b) for b in list(gecmis)[-3:]} - {None}
    eski = {sinyal._sade(b) for b in gecmis if isinstance(b,str)}
    yakin = {sinyal.tema(b) for b in list(gecmis)[-14:]} - {None}
    for kod in kodlar:
        if kod in kullanilan:
            continue
        v = json.loads((_DIZIN/(kod+'.json')).read_text(encoding='utf-8'))
        if not _icerik(v) or fayda.yalniz_puan(v):
            continue
        # Aynı olayın ikinci bölümünde sonuç değişir. Diğerlerinde yakın temayı atla.
        if kod!='karar-ikiye-bir' and sinyal.tema(v['baslik']) in yakin and kod.startswith('tek-'):
            continue
        if sinyal._sade(v['baslik']) in eski:
            continue
        if not model or not model.etkin or kod in (seri.ILK, seri.DEVAM):
            return v, kod
        tema = sinyal.tema(v['baslik'])
        adaylar.append((tema not in son, fayda.puan(v['baslik'],gecmis,model), v, kod))
    if adaylar:
        return max(adaylar, key=lambda a: a[:2])[2:]
    return None


def _esles(konu):
    k = sinyal._sade(konu)
    for ifade, kod in [('sahte sut','tek-sahte-sut'), ('karsi karsiya','tek-karsi-karsiya'),
            ('plase','tek-plase'), ('yerden sert','tek-yerden-sert'), ('sert sut','tek-sert-sut'),
            ('asirtma','tek-asirtma'), ('top cekme','tek-top-cekme'),
            ('pas verip kos','ic-pas-ver-kos'), ('kamera','ic-kamera-ayari'),
            ('skoru nasil koru','soru-iki-sifir')]:
        if ifade in k:
            return [kod]
    return []


def _en_iyi(aday, model, gecmis=()):
    return fayda.en_iyi(aday, gecmis, model)


def _soru(tur, gun, gecmis, kullanilan, yukselen, sorular, model=None):
    if tur == 'arama':
        konu = _arama(gun, gecmis, model)
        if konu:
            return konu, 'YouTube aramasından kanalımıza gelen izlenmeler'
        aday = sinyal.oner([], yukselen(), gecmis)
        if aday:
            secim = _en_iyi(aday, model, gecmis)
            return secim['konu'], f"Arama raporu yerine {secim['kanal']} kanalda yükselen konu"
    else:
        web = _web(tur,gun)
        yorumlar = sorular() if tur == 'soru' else []
        aday = sinyal.oner(web + yorumlar, [], gecmis)
        if aday:
            secim = _en_iyi(aday, model, gecmis)
            konu = secim['konu']
            kaynak = []
            for liste,ad in [(web, 'Forum' if tur=='forum' else 'X'),(yorumlar,'YouTube yorumları')]:
                if any(a['konu']==konu for a in sinyal.oner(liste, [], gecmis)):
                    kaynak.append(ad)
            return konu, ' ve '.join(kaynak) + f" · {secim['yorum']} farklı soru metni"
    return arsiv(gun,kullanilan,gecmis,model), 'Güncel eşleşme yok · soru arşivi'


def sahne(plan, gun, model, kullanilan, gecmis):
    """Ağ veya üretim çağrısı olmadan uygun hazır sahneyi bul."""
    if plan == 'komik':
        baslat = seri.ikili(gun, model, kullanilan) and _hazir([seri.DEVAM], kullanilan, gecmis)
        kodlar = ([seri.ILK] if baslat else []) + seri.KOMIK + ['bos-kale','tek-basina-gol']
    elif plan == 'oyunici':
        devam = [seri.DEVAM] if not model.etkin or seri.ILK in kullanilan else []
        kodlar = [*devam, *seri.OYUNICI, 'tek-sahte-sut', 'tek-makas']
    elif plan == 'taktik':
        kodlar = ['taktik-4213', 'taktik-4231', 'taktik-442', *seri.TAKTIK]
    elif plan == 'tek':
        kodlar = seri.TEK
    else:
        return None
    return _hazir(dict.fromkeys(kodlar), kullanilan, gecmis, model)


def hazirla(gun, sd, gecmis, yol, yukselen, sorular, plan=None, model=None):
    """Senaryo, gerçek bölüm türü, tekrar anahtarı, özel Telegram kaynak notu."""
    kullanilan = list(sd.get('konular') or [])
    model = model or seri.performans.hesapla(gun, sd.get('yayinlar'))
    plan = plan or seri.bugun_tur(gun, model=model, kullanilan=kullanilan)
    def hazir(kodlar):
        return _hazir(kodlar, kullanilan, gecmis)
    if plan == 'kart':
        # Son 28 başlıktaki oyuncular ve sahneler de elenir.
        kart = kartgunu.bolum(kullanilan[-28:], gecmis)
        if kart and _icerik(kart[0]) and not fayda.yalniz_puan(kart[0]):
            v, kod = kart
            if v['id'].startswith('kiyas-'):
                return v, plan, kod, 'FUT.GG · aynı mevkide iki oyun profili ve saha uygulaması'
            return v, plan, kod, 'FUT.GG · kartın rolü ve maç içi karar'
        kaynak = 'Kart doğrulanamadı veya tekrar · yedek oyun dersi'
        aday = _hazir(['tek-sahte-sut','tek-makas','tek-karsi-karsiya','tek-yerden-plase','tek-sert-sut'], kullanilan, gecmis, model)
        if aday:
            return aday[0], 'tek', aday[1], kaynak
        konu = 'Şut öncesinde vücut yönü ve kalecinin konumuna göre köşe seçimi'
        tur = 'oynanis'
    elif plan in ('forum','soru','arama'):
        konu,kaynak = _soru(plan,gun,gecmis,kullanilan,yukselen,sorular,model)
        if kalite.kkg(konu) or konu in kullanilan[-14:]:
            konu,kaynak = arsiv(gun,kullanilan,gecmis,model), 'Yakın zamanda işlendi · soru arşivi'
        tur = 'soru' if 'arşivi' in kaynak else plan
        aday = hazir(_esles(konu))
        if aday:
            return aday[0], tur, aday[1], kaynak
    else:
        aday = sahne(plan, gun, model, kullanilan, gecmis)
        if aday:
            return aday[0], plan, aday[1], 'Sahada anlatım · yeni bölüm'
        tur = {'taktik':'dizilis', 'tek':'calim'}.get(plan, plan)
        konu = seri.sec(tur, gun, kullanilan)
        kaynak = 'Haftalık bölüm havuzu'
    hedef = ('Bilgi veya tuş öğretme. Tek bir komik maç anı ve beklenmedik son.'
             if tur=='komik' else
             'İlk iki saniyede hatayı ya da sonucu göster. Aynı pozisyonda uygulanabilir '
             'tek çözümü göster. Rakibin hangi hareketini görünce kararın değişir? '
             'Önce hatanın bedelini, sonra farklı kararın sonucunu göster. '
             'Kart kıyasında oyuncunun rolünü, en az iki ilgili özelliği ve bu maçtaki tercihi anlat. '
             'Bilinmeyen oyuncu özelliği uydurma. Sadece puan sorusu sorma. '
             'Sonunda iki olası kararı sor. Kaynak ya da popülerlik '
             'iddiası yok. Yeni yama, gerçek kişi veya kart puanı uydurma.')
    not_ = (f"KONU: {konu}\n{hedef}\nSadece FC 27 Ultimate Team. Pozisyonu Rivals veya FUT Champions içinden "
            "bir kullanıcının kararına bağla. Paket, ödül, oyuncu seçim paketi, başka mod ya da canlı piyasa "
            "fiyatı yok. İki farklı tercihin sonuçlarını sahada göster. Başlıkta maç durumunu açıkça belirt. "
            "Uygulanabilen hareketlerde klasik PlayStation tuşunu göster, sadece kadro kararlarında tuş uydurma.")
    try:
        v = yaz.yaz(not_,gecmis,yol,{},[],seri.AD[tur],tur)
        if fayda.yalniz_puan(v) or not _icerik(v) or v['baslik'] in gecmis or v['id'] in kullanilan:
            raise RuntimeError('Bölüm tekrar ediyor')
        return v, tur, konu, kaynak
    except RuntimeError:
        # Yazım kotası veya denetim hatası. Tek bir kalıbı her gün tekrarlama.
        yedek = {'forum':['ic-savunma-sende','soru-iki-sifir','ic-pas-ver-kos'],
                 'soru':['ic-pas-ver-kos','soru-iki-sifir','ic-savunma-sende'],
                 'arama':['tek-sahte-sut','ic-kamera-ayari','tek-makas'],
                 'kart':['tek-yerden-sert','tek-frikik-fuze'],
                 'taktik':['ic-savunma-sende','ic-pas-ver-kos'],
                 'oyunici':seri.TEK, 'komik':seri.MEYDAN, 'tek':seri.OYUNICI}
        aday = hazir(yedek[plan])
        if not aday:
            raise
        v,kod = aday
        asil = next((k for k,ids in seri.HAZIR.items() if kod in ids),'oynanis')
        return v,asil,kod,'Senaryo üretilemedi · sahadan yedek bölüm'
