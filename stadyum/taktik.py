"""Dizilis videolari: rol, oyun kurma ve hat sayilari FUT.GG taktik sayfalarindan (27 Aralik 2026); mevki ve rol adlari oyunun Turkce ekranindaki gibi (STP, MDO, Tutucu). Sahneyi kural kurar, yapay zeka yazmaz."""
import json,os,sys
KOK=os.path.dirname(os.path.abspath(__file__))
D4={'b2':(16.5,33,'SĞB'),'b4':(5.8,36,'STP'),'b5':(-5.8,36,'STP'),'b3':(-16.5,33,'SLB')}; KL={'bgk':(0,44.5,'KL')}
# x saga pozitif; kale z=0
T={
'taktik-433-defansif':dict(ad='4-3-3 DEFANSİF',ok='dört üç üç defansif',kur='KONTRA',sav='EKSTREM',kaynak='emreriv9',yer={'b9':(0,9,'SNT'),'b11':(-16,12.5,'SLK'),'b7':(16,12.5,'SĞK'),'b10':(0,21,'MO'),'b8':(7.5,27,'MDO'),'b6':(-7.5,26.5,'MDO')},
  gir='Önde basarken arkada boşluk mu bırakıyorsunuz? 4-3-3 Defansif’i deneyin.',ayar_c='Oyun kurma kontra, savunma ekstrem; rakibe kendi sahasında basıyorsunuz.',
  r=[dict(m='Forvet sahte dokuz, geri gelip stoperi çekiyor; iç forvetler boşluğa koşuyor.',yz='Forvet sahte 9, geri gelip stoperi çekiyor; iç forvetler boşluğa koşuyor.',k={'b9':(0,13.6),'b7':(7.5,8),'b11':(-7.5,8)},rol='SAHTE 9',od='Oyun Kur',kel='sahte',ro=['b9'],ro2=[dict(kel='iç',ro=['b7'],rol='İÇ FORVET',od='Gezici')]),
     dict(m='Ters kanat bekleri hücuma çıkarken iki tutucu arkanızı kapatıyor.',k={'b2':(11,22),'b3':(-11,22),'b8':(5,30.5),'b6':(-5,30.5)},rol='TERS KANAT BEKİ',od='Hücum Yap',kel='Ters',ro=['b2'],ro2=[dict(kel='tutucu',ro=['b6'],rol='TUTUCU',od='Savun')]),
     dict(m='Bu baskı takımı yorar, hızlı stoperiniz yoksa savunmayı dengeliye çekin.',k={'b4':(5,32),'b5':(-5,32)},rol='DEFANS OYUNCUSU',od='Savun',kel='hızlı',ro=['b4'])],bit='kanat'),
'taktik-433-atak':dict(ad='4-3-3 ATAK',ok='dört üç üç atak',kur='DENGELİ',hat=57,yer={'b9':(0,9,'SNT'),'b11':(-16,12.5,'SLK'),'b7':(16,12.5,'SĞK'),'b10':(0,18,'MOO'),'b8':(9,26,'MO'),'b6':(-9,26,'MO')},
  gir='Kanat oyuncularınıza güveniyorsanız 4-3-3 Atak tam size göre.',
  r=[dict(m='Kanatları iç forvet yapın, topu alınca içeri kesip şut açısı buluyorlar.',k={'b7':(8.5,11),'b11':(-8.5,11)},rol='İÇ FORVET',od='Dengeli',kel='iç',ro=['b7']),
     dict(m='On numarayı gölge santrfor yapın, forvetin açtığı boşluğa o koşuyor.',k={'b10':(1.2,9.5),'b9':(-5,7.5)},rol='GÖLGE SANTRFOR',od='Hücum Yap',kel='gölge',ro=['b10'])],bit='kanat'),
'taktik-4312':dict(ad='4-3-1-2',ok='dört üç bir iki',kur='DENGELİ',hat=60,yer={'b9':(4.6,9,'SNT'),'b7':(-4.6,9,'SNT'),'b10':(0,16.5,'MOO'),'b8':(9.5,24,'MO'),'b11':(-9.5,24,'MO'),'b6':(0,28,'MO')},
  gir='İki forvetin arasına üçüncü bir koşu istiyorsanız 4-3-1-2’yi deneyin.',
  r=[dict(m='Ortadaki orta sahayı tutucu yapın, savunmanın önünden ayrılmıyor.',k={'b6':(0,30.5)},rol='TUTUCU',od='Savun',kel='tutucu',ro=['b6']),
     dict(m='On numara gölge santrfor olsun, iki forvetin arasından ceza sahasına giriyor.',k={'b10':(0,8.6),'b9':(8,8),'b7':(-8,8)},rol='GÖLGE SANTRFOR',od='Hücum Yap',kel='gölge',ro=['b10'])],bit='orta'),
'taktik-4213':dict(ad='4-2-1-3',ok='dört iki bir üç',kur='DENGELİ',hat=60,yer={'b9':(0,9,'SNT'),'b11':(-16,12,'SLK'),'b7':(16,12,'SĞK'),'b10':(0,18.5,'MOO'),'b8':(6.5,27,'MDO'),'b6':(-6.5,27,'MDO')},
  gir='Hem sağlam durup hem hızlı çıkmak istiyorsanız 4-2-1-3 deneyin.',
  r=[dict(m='Ön liberoları derin oyun kurucu yapın, topu savunmadan onlar çıkarıyor.',k={'b8':(7.5,30),'b6':(-7.5,30)},rol='DERİN OYUN KURUCU',od='Oyun Kur',kel='derin',ro=['b8']),
     dict(m='Bekleri savunda bırakın, hücumda top kaybedince arkanız boş kalmıyor.',k={'b2':(14,35),'b3':(-14,35)},rol='BEK',od='Savun',kel='Bekleri',ro=['b2','b3'])],bit='kanat'),
'taktik-433-rolanti':dict(ad='4-3-3 RÖLANTİ',ok='dört üç üç rölanti',kur='DENGELİ',hat=60,yer={'b9':(0,9,'SNT'),'b11':(-16,12.5,'SLK'),'b7':(16,12.5,'SĞK'),'b8':(8,21,'MO'),'b10':(-8,21,'MO'),'b6':(0,28,'MDO')},
  gir='Orta sahayı kaybediyorsanız 4-3-3 Rölanti işinizi kolaylaştırır.',
  r=[dict(m='Forveti sahte dokuz yapın, geri gelip topu alıyor ve stoperi peşine takıyor.',k={'b9':(0,15),'b7':(11,9),'b11':(-11,9)},rol='SAHTE 9',od='Hücum Yap',kel='sahte',ro=['b9']),
     dict(m='Tek ön libero tutucu kalsın, kontrada stoperlerin önünü o kapatıyor.',k={'b6':(0,30.5)},rol='TUTUCU',od='Savun',kel='tutucu',ro=['b6'])],bit='kanat'),
'taktik-41212':dict(ad='4-1-2-1-2 DAR',ok='dört bir iki bir iki dar',kur='DENGELİ',hat=60,yer={'b9':(4.6,9,'SNT'),'b7':(-4.6,9,'SNT'),'b10':(0,16,'MOO'),'b8':(8,22.5,'MO'),'b11':(-8,22.5,'MO'),'b6':(0,29,'MDO')},
  gir='Kısa pasla ortadan oynamayı seviyorsanız 4-1-2-1-2 Dar’a bakın.',
  r=[dict(m='Orta sahaları iki yönlü yapın, hem hücuma katılıyor hem geri dönüyorlar.',k={'b8':(7,14.5),'b11':(-7,14.5)},rol='İKİ YÖNLÜ',od='Dengeli',kel='iki',ro=['b8']),
     dict(m='Forvetler öncü forvet olsun, sürekli stoperlerin arkasına koşuyorlar.',k={'b9':(5.4,4.8),'b7':(-5.4,4.8)},rol='ÖNCÜ FORVET',od='Hücum Yap',kel='öncü',ro=['b9'])],bit='orta'),
'taktik-442':dict(ad='4-4-2',ok='dört dört iki',kur='DENGELİ',hat=56,yer={'b9':(4.6,9,'SNT'),'b10':(-4.6,9,'SNT'),'b7':(16.5,18,'SĞO'),'b11':(-16.5,18,'SLO'),'b8':(5.8,24,'MO'),'b6':(-5.8,24,'MO')},
  gir='Diziliş kafanızı karıştırıyorsa en sade seçenek 4-4-2.',
  r=[dict(m='Kanatları iç forvet yapın, forvetlere yaklaşıp dört kişi hücum ediyorsunuz.',k={'b7':(11,11),'b11':(-11,11)},rol='İÇ FORVET',od='Dengeli',kel='iç',ro=['b7']),
     dict(m='Orta sahalar iki yönlü kalsın, biri çıkınca öteki yerini koruyor.',k={'b8':(5,15.5),'b6':(-3,27)},rol='İKİ YÖNLÜ',od='Dengeli',kel='iki',ro=['b8'])],bit='orta'),
'taktik-4231':dict(ad='4-2-3-1',ok='dört iki üç bir',kur='DENGELİ',hat=60,yer={'b9':(0,8.5,'SNT'),'b7':(8.5,15.5,'MOO'),'b11':(-8.5,15.5,'MOO'),'b10':(0,18.5,'MOO'),'b8':(6,27,'MDO'),'b6':(-6,27,'MDO')},
  gir='Öndeyken skoru korumak istiyorsanız 4-2-3-1’e geçin.',
  r=[dict(m='İki ön liberoyu tutucu yapın, ceza sahasının önü kapanıyor.',k={'b8':(4.5,30.5),'b6':(-4.5,30.5)},rol='TUTUCU',od='Savun',kel='tutucu',ro=['b8']),
     dict(m='Yanlardaki on numaralar gölge santrfor olsun, kontrada forveti yalnız bırakmıyorlar.',k={'b7':(5.2,8.5),'b11':(-5.2,8.5),'b9':(0,6)},rol='GÖLGE SANTRFOR',od='Hücum Yap',kel='gölge',ro=['b7'])],bit='orta')}
SAYI={56:'elli altı',57:'elli yedi',60:'altmış'}
def oku(s,v):
    return (s.replace(v['yazi_ad'],v['ok']).replace('FC 27’de','FC yirmi yedide')
            .replace('dört üç bir iki’yi','dört üç bir ikiyi')
            .replace('? dört üç üç defansif’i','? Dört üç üç defansifi'))
def don(p): return [round(-p[0]*.80,2),round(47.1-p[1],2)]      # dizilis ekrani: kaleci kendi kalesinde (z=0), hucum yukari

# Dizilişin sahada çözdüğü soru ve o derse özgü kapanış.
SORULAR={
    'taktik-41212': ('Merkezde kısa pas için kime koşu verirsin?', 'Dar alanda kısa pas mı, kanada çıkış mı?'),
    'taktik-4213': ('Topu kaybedince beklerin nerede kalıyor?', 'Sen iki beki de geride tutar mısın?'),
    'taktik-4231': ('Bir gol öndeyken merkezi nasıl kapatırsın?', 'Tek farkla öndesin. Pres mi, geri çekilmek mi?'),
    'taktik-4312': ('İki forvetin arasına kim koşmalı?', 'Senin on numaran koşu mu yapıyor, pas mı dağıtıyor?'),
    'taktik-433-atak': ('Kanattan içeri kat edince boşluğa kim koşar?', 'Burada kanattan içeri mi girersin, pas mı verirsin?'),
    'taktik-433-defansif': ('Önde basarken savunmanın arkasını kim kapatır?', 'Sen bu kadroyla önde basar mıydın?'),
    'taktik-433-rolanti': ('Sahte dokuz stoperi nasıl peşinden çeker?', 'Sen sahte dokuzla mı, koşucu forvetle mi oynarsın?'),
    'taktik-442': ('İki forvete kanatlardan nasıl destek verirsin?', 'Sen kanatları çizgide mi tutarsın, içeri mi çekersin?'),
}
def sahne(ad):
    v=T[ad]; yer={**v['yer'],**D4,**KL}; hep=list(yer); D={k:don(yer[k]) for k in hep}; al={k:[[0,*D[k]],['son',D[k][0],D[k][1]+.35]] for k in hep}
    isim={'4-3-3 ATAK':'4-3-3 Atak','4-3-3 RÖLANTİ':'4-3-3 Rölanti','4-3-3 DEFANSİF':'4-3-3 Defansif','4-1-2-1-2 DAR':'4-1-2-1-2 Dar'}.get(v['ad'],v['ad']); v={**v,'yazi_ad':isim}
    kam={"tip":"genis","yon":-1,"kim":[k for k in hep if k!='bgk']+[[0,2.4]],"egim":50,"kadraj":[690,1470]}; mv={k:yer[k][2] for k in hep}; hat=v.get('hat'); ks=v.get('kaynak'); B=[]
    es=lambda a: [k for k in hep if k in a or any(abs(yer[k][0]+yer[z][0])<.1 and abs(yer[k][1]-yer[z][1])<1 for z in a)]      # rol iki kanada birden verilir
    B.append({'metin':oku(v['gir'],v),'yazi':v['gir'],'kes':True,'sonra':.12,'duygu':'heyecan','oyuncular':{'b10':[[0,-3,30],['son',2.5,11]],'b7':[[0,9,31],['son',9.5,13]],'k4':[[0,2.5,14],['son',3.6,7.5]],'k5':[[0,-7,15],['son',-4,8.5]],'k6':[[0,-7.5,31.5],['son',-1.2,14.2]],'gk':[[0,0,2.8],['son',.5,2.6]]},
      'top':[{'t':0,'kim':'b10'}],'kamera':[{'t':0,'tip':'yuz','kim':'b10','aci':.35,'uzak':7,'yuk':2.2,'by':2.1},{'t':'%46','tip':'omuz','kim':'b10','hedef':'kale','uzak':12,'yuk':4.6,'yan':1,'ileri':7,'fov':1.0}],'damga':[{'t':'%30','bit':'son','yazi':v['ad'],'renk':'yesil','y':455}]})
    ust=f'TAKTİK: {ks.upper() if ks!="emreriv9" else "EMRERIV9"}' if ks else 'DİZİLİŞ'
    tb=lambda rol: [{'t':0,'bit':'son','ad':v['ad'],'ust':ust,'mevki':mv,'ayar':[['OYUN KURMA',v['kur'],0],['SAVUNMA HATTI' if hat else 'SAVUNMA',str(hat or v['sav']),0]],'rol':rol}]
    m=v.get('ayar_c') or f"Oyun kurma dengeli, savunma hattı {hat} olsun."; x=tb([]); x[0]['ayar'][0][2]='@'+v['kur'].replace('İ','i').lower()+'-0.05'; x[0]['ayar'][1][2]='@savunma-0.05'
    hz=D['b4'][1]-.9
    B.append({'metin':m.replace(str(hat),SAYI[hat]) if hat else m,'yazi':m,'kes':True,'sonra':.18,'duygu':'net','oyuncular':al,'top':[{'t':0,'kim':'b9'}],'kamera':[kam],'tahta':x,'cizim':[{'tur':'cizgi','a':[-19,hz],'b':[19,hz],'renk':'yesil','t':'@savunma','bit':'son'}]})
    son={k:[D[k][0],D[k][1]+.35] for k in hep}
    for i,r in enumerate(v['r']):
        oy={}; ck=[]; t0='@'+r['kel']
        for k in hep:
            p=son[k]; h=r['k'].get(k)
            if h: h=don(h); oy[k]=[[0,*p],[t0+'-0.1',*p],['%88',*h],['son',*h]]; ck.append({'tur':'ok','a':p,'b':h,'renk':'yesil','t':t0+'-0.1','bit':'son','ofs':.2,'egri':.6 if h[0]<p[0] else -.6})
            elif i and k in v['r'][i-1]['k']: h=[D[k][0],D[k][1]+.35]; oy[k]=[[0,*p],['%55',*h],['son',*h]]      # onceki rolun kosusu biter, yerine doner
            else: h=[p[0]+(.4 if i%2 else -.4)*(1 if hep.index(k)%2 else -1),p[1]+(.3 if i%2 else -.3)]; oy[k]=[[0,*p],['son',*h]]
            son[k]=list(h)
        R=[{'t':t0+'-0.1','kim':es(r['ro']),'yazi':r['rol'],'alt':r['od']}]
        for q in r.get('ro2',[]): R[-1]['bit']='@'+q['kel']+'-0.1'; R.append({'t':'@'+q['kel']+'-0.1','kim':es(q['ro']),'yazi':q['rol'],'alt':q['od']})
        B.append({'metin':r['m'],'yazi':r.get('yz',r['m']),'sonra':.18,'duygu':'net' if i else 'merak','oyuncular':oy,'kamera':[kam],'cizim':ck,'tahta':tb(R),'top':[{'t':0,'kim':'b9'}]})
    # 5) macta sonuc
    baslik,y=SORULAR[ad]
    if v['bit']=='kanat': oy={'b7':[[0,15,17],['%22',11,12.5],['%42',6.6,12.6],['son',5.4,12.0]],'b9':[[0,-1,10],['son',-3,6.5]],'b10':[[0,-3,19],['son',-1.5,12.5]],'k3':[[0,12.6,12.5],['%22',9.0,10.3],['son',8.8,9.6]],'k4':[[0,2.6,8.5],['son',1.8,7.8]],'k5':[[0,-4,8.6],['son',-4.8,5]],'gk':[[0,1.6,2.4],['%46',.8,2.4],['%62',-2.6,1.9],['son',-2.6,1.9]]}; at='b7'
    else: oy={'b10':[[0,-1,20],['%22',.4,15.5],['%42',.9,12.0],['son',.8,11.0]],'b9':[[0,5,12],['son',6.4,7]],'b7':[[0,-6,12],['son',-6.6,7]],'k4':[[0,4,11.5],['son',5,7.8]],'k5':[[0,-3.8,11],['son',-4.9,7.6]],'k6':[[0,-3.6,22],['son',-1.8,14.4]],'gk':[[0,0,2.8],['%46',0,2.8],['%62',-2.6,2],['son',-2.6,2]]}; at='b10'
    B.append({'metin':y,'yazi':y,'kes':True,'sonra':1.0,'duygu':'gulerek','oyuncular':oy,'poz':{'gk':[['%46','ucus']]},'top':[{'t':0,'kim':at},{'t':'%42','hedef':[-4.5,-2.3],'sure':.6,'yuk':.9,'son_yuk':2.0,'ps':'DAİRE'}],
      'kamera':[{'t':0,'tip':'omuz','kim':at,'hedef':'kale','uzak':11,'yuk':4.0,'yan':1,'ileri':7,'fov':1.0}],'cizim':[{'tur':'halka','kim':at,'t':0,'bit':'%60'}],'damga':[{'t':'%42+0.62','bit':'son','yazi':'GOL','renk':'yesil','y':720}]})
    return {'id':ad,'baslik':f"FC 27 Ultimate Team | {isim} | {baslik}",'aciklama':(f"emreriv9'un paylaştığı {isim} taktiği: oyun kurma kontra, savunma ekstrem. " if ks else f"FC 27 Ultimate Team için {isim} taktiği: oyun kurma dengeli, savunma hattı {hat}. ")+("Hangi mevkiye hangi rol verilir, sahada ne işe yarar ve kimlere uygun değil, videoda. Taktiğin sahibi: emreriv9." if ks else "Hangi mevkiye hangi rol verilir ve sahada ne işe yarar, videoda."),
      'etiketler':[f'fc 27 {isim.lower()}','fc 27 taktik','fc 27 diziliş','fc 27 roller','weekend league taktik','ultimate team taktik','fc 27 savunma hattı','ea fc 27'],
      'ust':['TAKTİK',v['ad'][:16]],'pano':v['ad'][:14],'cipler':[],'skor':{'dakika':12,'saniye':20,'skor':'0 - 0','gol':'1 - 0'},'adlar':{at:'FORVET'},'vurgu':[r['kel'] for r in v['r']]+([str(hat)] if hat else ['kontra','ekstrem']),'rakip_savunur':True,'kadro_yok':True,'bolumler':B}
def soru20():
    """oyuncu sorusu: 2-0'dan mac verme"""
    w=sahne('taktik-4231')['bolumler']; ta=json.loads(json.dumps(w[1])); r=w[2]
    y='Son 20 dakikada 4-2-3-1’e geçin, iki tutucu savunmanın önünü kapatsın.'
    ta.update(metin='Son yirmi dakikada dört iki üç bire geçin, iki tutucu savunmanın önünü kapatsın.',yazi=y,duygu='net')
    q=ta['tahta'][0]; q['ust']='SON 20 DAKİKA'; q['ayar']=[['OYUN KURMA','DENGELİ',0],['SAVUNMA HATTI','60',.2]]; q['rol']=[{'t':'@tutucu-0.1','bit':'son','kim':['b6','b8'],'yazi':'TUTUCU','alt':'Savun'}]; ta['cizim']=[]
    for k in ('b8','b6'):
        a=ta['oyuncular'][k][0][1:]; h=don(T['taktik-4231']['r'][0]['k'][k]); ta['oyuncular'][k]=[[0,*a],['@tutucu-0.1',*a],['%90',*h],['son',*h]]; ta['cizim'].append({'tur':'ok','a':a,'b':h,'renk':'yesil','t':'@tutucu-0.1','bit':'son','ofs':.2,'egri':0})
    B=[{'metin':'İki sıfır öndeyken gol yiyip maçı mı veriyorsunuz?','yazi':'2-0 öndeyken gol yiyip maçı mı veriyorsunuz?','kes':True,'sonra':.9,'duygu':'merak','oyuncular':{'k9':[[0,2.5,24],['%62',.6,11.5],['son',.4,9.2]],'b4':[[0,7,21],['son',4.2,10.5]],'b5':[[0,-6,20],['son',-4.0,10.2]],'k7':[[0,13,24],['son',11,12]],'b6':[[0,-1.5,29],['son',-1.0,15.4]],'bgk':[[0,0,2.8],['%62',0,3.0],['son',2.4,2.2]]},'poz':{'bgk':[['%66','ucussol']]},
        'top':[{'t':0,'kim':'k9'},{'t':'%62','hedef':[-4.3,-2.2],'sure':.5,'yuk':.4,'son_yuk':.8}],'kamera':[{'t':0,'tip':'omuz','kim':'k9','hedef':'kale','uzak':12,'yuk':4.4,'yan':1,'ileri':7,'fov':1.0}],'soru':[{'t':.05,'bit':'%60','ust':'OYUNCU SORUSU','yazi':'2-0’dan maç veriyorum, ne yapabilirim?','y':440}],'damga':[{'t':'%62+0.52','bit':'son','yazi':'GOL YEDİN','renk':'kirmizi','y':470}]},
       {'metin':'Golü yiyince oyunu durdurun, on saniye bekleyip kafanızı toplayın.','yazi':'Golü yiyince oyunu durdurun, 10 saniye bekleyip kafanızı toplayın.','kes':True,'sonra':.2,'duygu':'net','oyuncular':{'b10':[[0,0,24],['son',.3,23.2]],'b7':[[0,4.2,26.5],['son',3.8,25.5]],'k9':[[0,-5,33],['son',-6.5,38]],'k7':[[0,-8.5,34],['son',-8.8,39]],'bgk':[[0,0,2.8],['son',.2,2.8]]},'poz':{'b10':[[0,'yikil']],'k9':[[0,'sevinc']]},
        'top':[{'t':0,'hedef':[1.6,21.0],'sure':.01,'yuk':0,'hafif':True}],'kamera':[{'t':0,'tip':'yuz','kim':'b10','aci':2.6,'uzak':8.5,'yuk':2.4,'by':1.9}],'damga':[{'t':'@durdurun','bit':'son','yazi':'10 SANİYE','renk':'yesil','y':455}]},
       {'metin':'Sonra acele etmeyin, L iki ile topu saklayıp en yakın adama kısa pas verin.','yazi':'Sonra acele etmeyin, L2 ile topu saklayıp en yakın adama kısa pas verin.','kes':True,'sonra':.35,'duygu':'net','oyuncular':{'b8':[[0,2,25],['@kısa',2.6,26.2],['son',3.4,24.5]],'k6':[[0,1.2,22.4],['@kısa',1.7,23.8],['son',.2,26]],'b6':[[0,-8,29],['son',-6.4,27.5]],'b10':[[0,-3,17],['son',-1.5,15.5]],'k8':[[0,-6,20.5],['son',-6.6,22.5]],'gk':[[0,0,2.6],['son',.3,2.6]]},
        'top':[{'t':0,'kim':'b8'},{'t':'@kısa','hedef':'b6','sure':.6,'yuk':0},{'t':'@kısa+0.6','kim':'b6'}],'kamera':[{'t':0,'tip':'yan','kim':['b8','k6'],'uzak':12,'yuk':4.2,'aci':.9,'by':-.4},{'t':'@kısa-0.1','tip':'oyun','uzak':23,'yuk':12,'kay':-1.5,'gec':.5}],'cizim':[{'tur':'halka','kim':'b8','t':0,'bit':'@kısa'}],
        'tus':[{'t':'@L2-0.05','bit':'@kısa-0.05','tuslar':['L2'],'basili':True,'ad':'L2','alt':'Topu sakla'},{'t':'@kısa','bit':'son','tuslar':['ÇARPI'],'ad':'ÇARPI','alt':'Kısa pas'}]},
       {'metin':'Omuz yememek için adam yaklaşınca düz koşmayın, topu ters tarafa çekin.','yazi':'Omuz yememek için adam yaklaşınca düz koşmayın, topu ters tarafa çekin.','kes':True,'sonra':.5,'duygu':'net','oyuncular':{'b10':[[0,0,30],['son-1.9',0,21.5],['son-1.25',1.5,20.2],['son',3.2,14.2]],'k4':[[0,-1.6,14.5],['son-1.9',-.4,18.9],['son-1.2',-1.6,19.6],['son',-2.2,20.4]],'b7':[[0,11,25],['son',10,14]],'k5':[[0,8,13],['son',7.4,10]],'gk':[[0,0,2.6],['son',.6,2.6]]},'poz':{'k4':[['son-1.75','hamle']]},
        'top':[{'t':0,'kim':'b10'},{'t':'son-1.9','kim':'b10','calim':'cek'}],'kamera':[{'t':0,'tip':'omuz','kim':'b10','hedef':'k4','uzak':10.5,'yuk':3.8,'yan':1,'by':-.3},{'t':'son-1.0','tip':'omuz','kim':'b10','hedef':'kale','uzak':11,'yuk':4.0,'yan':1,'gec':.4,'by':-.1}],'cizim':[{'tur':'halka','kim':'b10','t':0,'bit':'son'}],
        'tus':[{'t':'@ters-0.05','bit':'son','tuslar':['SAĞ ANALOG'],'basili':True,'sag':[1,0],'ad':'TOP ÇEKME','alt':'Yana basılı tut'}]},
       ta,
       {'metin':'Siz en çok hangi skordan maç veriyorsunuz, yorumlara yazın.','yazi':'Siz en çok hangi skordan maç veriyorsunuz, yorumlara yazın.','kes':True,'sonra':.7,'duygu':'gulerek','oyuncular':{'b10':[[0,0,24],['son',1.2,18.5]],'b7':[[0,4.4,26],['son',4.6,20.4]],'b8':[[0,-3.6,27],['son',-2.6,21.2]],'k4':[[0,8,16],['son',8.6,15]],'gk':[[0,0,2.6],['son',.3,2.6]]},'poz':{'b10':[['%35','sevinc']],'b7':[['%45','sevinc']],'b8':[['%55','sevinc']]},'top':[{'t':0,'kim':'b10'},{'t':'%34','hedef':[-6,20],'sure':.6,'yuk':0,'hafif':True}],'kamera':[{'t':0,'tip':'yuz','kim':'b10','aci':.45,'uzak':9,'yuk':2.4,'by':1.9}],'damga':[{'t':.25,'bit':'son','yazi':'SKORU KORUDUN','renk':'yesil','y':1215}]}]
    return {'id':'soru-iki-sifir','baslik':'FC 27: 2-0 Öndeyken Neden Maç Veriyorsunuz?','aciklama':'Oyuncu sorusu: "2-0’dan çok maç veriyorum, bir de çok omuz yiyorum." FC 27’de öndeyken skoru koruma: oyunu durdurma, topu saklama, omuzdan kaçma ve son 20 dakikada diziliş değişikliği.','etiketler':['fc 27 skor koruma','fc 27 maç kaybetme','fc 27 taktik','fc 27 omuz','weekend league ipuçları','fc 27 4-2-3-1','fc 27 savunma','ultimate team ipuçları','ea fc 27'],
      'ust':['SORU','2-0’DAN MAÇ VERME'],'pano':'2 - 0','cipler':[],'skor':{'dakika':68,'saniye':12,'skor':'2 - 0','gol':'2 - 1'},'skor_kal':True,'adlar':{'b8':'ORTA SAHA','b10':'FORVET'},'vurgu':['L2','ters','tutucu'],'rakip_savunur':True,'kadro_yok':True,'bolumler':B}
def yazdir():
    json.dump(soru20(),open(os.path.join(KOK,'bolumler','soru-iki-sifir.json'),'w'),ensure_ascii=False,indent=1)
    for k in T: json.dump(sahne(k),open(os.path.join(KOK,'bolumler',k+'.json'),'w'),ensure_ascii=False,indent=1)
if __name__=='__main__': yazdir(); print(len(T),'dizilis yazildi')
