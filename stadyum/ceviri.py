"""Hazir sahnelerin Ingilizce ve Arapca surumu. bolum(id,dil,hedef) cevrilmis senaryo dosyasini yazar.
Her satir: (okunan, ekrandaki, {tus:(ad,alt), damga, soru:(ust,yazi), secim:(yazi,A,B)})"""
import json,os,sys
KOK=os.path.dirname(os.path.abspath(__file__))
L,R,D='إل وان','آر وان','دائرة'
C={
'tek-sert-sut':{
 'en':('Power Shot Tutorial FC 27','POWER SHOT',"The shot keepers can't see coming. Hold L1 + R1, press Circle.",[("The shot keepers never see.",0,{}),("L1, R1, and Circle.",0,{'tus':('POWER SHOT','Hold both, then shoot'),'damga':'GOAL'}),("Only from distance, with space.",0,{})]),
 'ar':('طريقة التسديدة القوية في FC 27','تسديدة قوية','اضغط L1 و R1 مع الدائرة. استخدمها من بعيد وأمامك مساحة.',[('تسديدة لا يراها الحارس.',0,{}),(f'{L}، {R}، ثم {D}.','L1، R1، ثم دائرة.',{'tus':('تسديدة قوية','اضغط الزرين معاً'),'damga':'هدف'}),('من بعيد، وأمامك مساحة.',0,{})])},
'tek-plase':{
 'en':('Finesse Shot Tutorial FC 27','FINESSE SHOT','Curl it into the far corner. Hold R1, press Circle.',[("Curl it far corner.",0,{}),("R1 and Circle.",0,{'tus':('FINESSE SHOT','Hold R1, then shoot'),'damga':'GOAL'}),("From an angle, aim far post.",0,{})]),
 'ar':('طريقة التسديدة المقوسة في FC 27','تسديدة مقوسة','اضغط R1 مع الدائرة وسدد في الزاوية البعيدة.',[('كرة مقوسة في الزاوية البعيدة.',0,{}),(f'{R} مع {D}.','R1 مع دائرة.',{'tus':('تسديدة مقوسة','ثبّت R1 ثم سدد'),'damga':'هدف'}),('من الجانب، إلى الزاوية البعيدة.',0,{})])},
'tek-yerden-plase':{
 'en':('NEW Low Finesse Shot FC 27','NEW SHOT','New this year. Hold R1, press Circle to power up, then Circle again.',[("The new shot this year.",0,{}),("R1, Circle, Circle again.",0,{'tus':('LOW FINESSE','Power up, tap again'),'damga':'GOAL'}),("Far corner. Keepers can't reach it.",0,{})]),
 'ar':('التسديدة الجديدة في FC 27','تسديدة جديدة','جديدة هذا العام: ثبّت R1، اضغط الدائرة، ثم اضغطها مرة ثانية.',[('تسديدة جديدة هذا العام.',0,{}),(f'{R}، {D}، ثم {D} مرة ثانية.','R1، دائرة، ثم دائرة مرة ثانية.',{'tus':('مقوسة أرضية','حدد القوة واضغط ثانية'),'damga':'هدف'}),('الحارس لا يصل إلى الزاوية البعيدة.',0,{})])},
'tek-asirtma':{
 'en':('Chip Shot Tutorial FC 27','CHIP SHOT','Keeper off his line? Hold L1, press Circle.',[("Keeper's out? Chip him.",0,{}),("L1 and Circle.",0,{'tus':('CHIP SHOT','When the keeper rushes'),'damga':'GOAL'}),("Keeper on his line? Don't try it.",0,{})]),
 'ar':('طريقة اللوب في FC 27','لوب','خرج الحارس؟ اضغط L1 مع الدائرة.',[('خرج الحارس؟ ارفعها فوقه.',0,{}),(f'{L} مع {D}.','L1 مع دائرة.',{'tus':('لوب','عندما يخرج الحارس'),'damga':'هدف'}),('الحارس لم يخرج؟ لا تجربها.',0,{})])},
'tek-yerden-sert':{
 'en':('Low Power Shot Tutorial FC 27','LOW ROCKET','Hold L1 + R1, press Circle to power up, then Circle again.',[("A rocket along the ground.",0,{}),("L1, R1, Circle, Circle again.",0,{'tus':('LOW ROCKET','Power up, tap again'),'damga':'GOAL'}),("Mid range, bottom corner.",0,{})]),
 'ar':('طريقة الصاروخ الأرضي في FC 27','صاروخ أرضي','ثبّت L1 و R1، اضغط الدائرة، ثم اضغطها مرة ثانية.',[('صاروخ على الأرض.',0,{}),(f'{L}، {R}، {D}، ثم {D} مرة ثانية.','L1، R1، دائرة، ثم دائرة مرة ثانية.',{'tus':('صاروخ أرضي','حدد القوة واضغط ثانية'),'damga':'هدف'}),('من مسافة متوسطة، في الزاوية السفلى.',0,{})])},
'tek-karsi-karsiya':{
 'en':('Never Miss a 1v1 in FC 27','ONE ON ONE','One on one with the keeper: Circle, then Circle again for a low shot.',[("One on one with the keeper.",0,{}),("Circle, then Circle again.",0,{'tus':('LOW SHOT','Power up, tap again'),'damga':'GOAL'}),("Keep it low, far corner.",0,{})]),
 'ar':('لا تضيع الانفراد في FC 27','انفراد','انفراد بالحارس: اضغط الدائرة، ثم اضغطها مرة ثانية لتسديدة أرضية.',[('أنت وحدك أمام الحارس.',0,{}),(f'{D}، ثم {D} مرة ثانية.','دائرة، ثم دائرة مرة ثانية.',{'tus':('تسديدة أرضية','حدد القوة واضغط ثانية'),'damga':'هدف'}),('أرضية، إلى الزاوية البعيدة.',0,{})])},
'tek-panenka':{
 'en':('Panenka Penalty Tutorial FC 27','PANENKA','Hold L1, press Circle, keep it down the middle. Only if the keeper dives early.',[("Send the keeper flying.",0,{}),("L1 and Circle, down the middle.",0,{'tus':('PANENKA','Middle, stay calm'),'damga':'GOAL'}),("Risky. Only if he dives early.",0,{})]),
 'ar':('ضربة جزاء بانينكا في FC 27','بانينكا','اضغط L1 مع الدائرة في منتصف المرمى. فقط إذا كان الحارس يقفز مبكراً.',[('اخدع الحارس في ضربة الجزاء.',0,{}),(f'{L} مع {D}، في المنتصف.','L1 مع دائرة، في المنتصف.',{'tus':('بانينكا','في المنتصف وبهدوء'),'damga':'هدف'}),('فيها خطورة. جربها إذا كان يقفز مبكراً.',0,{})])},
'tek-top-cekme':{
 'en':('Ball Roll Tutorial FC 27','BALL ROLL','Hold the right stick to the side you want to go. Needs 2-star skill moves.',[("Beat your man with one stick.",0,{}),("Hold the right stick to the side.",0,{'tus':('BALL ROLL','Hold it sideways'),'damga':'GOAL'}),("Use it when he lunges in.",0,{})]),
 'ar':('مهارة سحب الكرة في FC 27','سحب الكرة','ثبّت العصا اليمنى نحو الجهة التي تريدها. تحتاج نجمتين في المهارات.',[('راوغ المدافع بحركة واحدة.',0,{}),('ثبّت العصا اليمنى إلى الجانب.',0,{'tus':('سحب الكرة','ثبّتها إلى الجانب'),'damga':'هدف'}),('استخدمها عندما يندفع المدافع.',0,{})])},
'tek-makas':{
 'en':('Stepover Tutorial FC 27','STEPOVER','Roll the right stick from forward to the side, then sprint into space. Needs 2-star skill moves.',[("One stepover, wide open space.",0,{}),("Right stick, forward to the side.",0,{'tus':('STEPOVER','Forward, then sideways'),'damga':'GOAL'}),("Then sprint right away.",0,{})]),
 'ar':('مهارة المقص في FC 27','المقص','حرّك العصا اليمنى من الأمام إلى الجانب ثم انطلق. تحتاج نجمتين في المهارات.',[('حركة مقص، والمساحة لك.',0,{}),('العصا اليمنى، من الأمام إلى الجانب.',0,{'tus':('المقص','من الأمام إلى الجانب'),'damga':'هدف'}),('ثم انطلق فوراً.',0,{})])},
'tek-sahte-sut':{
 'en':('Fake Shot Tutorial FC 27','FAKE SHOT','Press Circle, then Cross straight away. Use the left stick to pick your exit. Every player can do it.',[("He bought the fake shot.",0,{}),("Circle, then Cross right after.",0,{'tus':('FAKE SHOT','Press them back to back'),'damga':'GOAL'}),("Left stick picks your exit.",0,{})]),
 'ar':('التسديدة الوهمية في FC 27','تسديدة وهمية','اضغط الدائرة ثم إكس مباشرة، واختر اتجاه الخروج بالعصا اليسرى. كل لاعب يستطيع تنفيذها.',[('المدافع صدّق التسديدة الوهمية.',0,{}),(f'{D}، ثم إكس مباشرة.','دائرة، ثم إكس مباشرة.',{'tus':('تسديدة وهمية','اضغطهما بالتتابع'),'damga':'هدف'}),('العصا اليسرى تختار اتجاه الخروج.',0,{})])},
'tek-frikik-falso':{
 'en':('Free Kick Over the Wall Tutorial FC 27','FREE KICK','Left stick to aim. Right stick: strike the lower right of the ball. Then Circle, about a third of the power.',[("Free kick, over the wall.",0,{}),("Lower right of the ball, then Circle.",0,{'tus':('CURLED','Hit the lower right side'),'damga':'GOAL'}),("A third of the power is enough.",0,{})]),
 'ar':('ركلة حرة فوق الحائط في FC 27','ركلة حرة','العصا اليسرى للتصويب. بالعصا اليمنى اختر أسفل يمين الكرة، ثم الدائرة بثلث القوة تقريباً.',[('ركلة حرة فوق الحائط.',0,{}),(f'أسفل يمين الكرة، ثم {D}.','أسفل يمين الكرة، ثم دائرة.',{'tus':('مقوسة','اضرب أسفل يمين الكرة'),'damga':'هدف'}),('ثلث القوة يكفي.',0,{})])},
'tek-frikik-fuze':{
 'en':('Knuckleball Free Kick Tutorial FC 27','KNUCKLEBALL','Long range free kick. Keep the strike point dead centre, hold Circle for about three quarters of the power. Not for close range.',[("Long range free kick? Knuckleball.",0,{}),("Dead centre of the ball, then Circle.",0,{'tus':('KNUCKLEBALL','Hit the dead centre'),'damga':'GOAL'}),("Three quarters power. Never up close.",0,{})]),
 'ar':('ركلة حرة صاروخية في FC 27','صاروخ','ركلة حرة من بعيد. اترك نقطة الضرب في منتصف الكرة، ثم الدائرة بثلاثة أرباع القوة تقريباً. لا تنفع من قريب.',[('ركلة حرة من بعيد؟ أطلق صاروخاً.',0,{}),(f'منتصف الكرة تماماً، ثم {D}.','منتصف الكرة تماماً، ثم دائرة.',{'tus':('صاروخ','اضرب منتصف الكرة'),'damga':'هدف'}),('ثلاثة أرباع القوة. ولا تجربها من قريب.',0,{})])},
'bos-kale':{
 'en':('Every FC 27 Player Has Missed This 😂','90+3 CLASSIC','90+3, empty net. What would you do after this one?',[("Ninety plus three. One, one.","90+3. It's 1-1.",{'soru':('BEEN THERE?','Missing an open goal at 90+3')}),("Past the defender, past the keeper.",0,{}),("Empty net. Can't miss.",0,{'damga':'OPEN GOAL'}),("The post! No way.",0,{'damga':'POST'}),("One long ball. Of course they score.",0,{'damga':'CONCEDED'}),("What would you do? Tell me in the comments.",0,{'secim':('AFTER THIS MATCH?','CONTROLLER','NEXT GAME')})]),
 'ar':('كل لاعب FC 27 أضاع هذه الكرة 😂','90+3','الدقيقة 90+3 والمرمى فارغ. ماذا تفعل بعد هذه المباراة؟',[('نحن في الدقيقة تسعين زائد ثلاثة الآن. والنتيجة تعادل.','نحن في الدقيقة 90+3 الآن. والنتيجة تعادل.',{'soru':('حصلت معك؟','تضييع مرمى فارغ في آخر دقيقة')}),('راوغت المدافع، وراوغت الحارس.',0,{}),('المرمى فارغ. مستحيل تضيع.',0,{'damga':'مرمى فارغ'}),('القائم! لا أصدق.',0,{'damga':'القائم'}),('كرة طويلة واحدة، وطبعاً هدف.',0,{'damga':'هدف عليك'}),('ماذا كنت ستفعل؟ اكتب في التعليقات.',0,{'secim':('بعد هذه المباراة؟','أغلق اللعبة','مباراة ثانية')})])},
'kaleci-duvar':{
 'en':('Rival Keepers vs Your Keeper in FC 27 😂','KEEPER ON FIRE','Why is the other keeper always a wall?',[("First shot. Saved.",0,{'damga':'SAVED','soru':('BEEN THERE?','Why is their keeper always a wall?')}),("Second shot. Saved again.",0,{'damga':'SAVED AGAIN'}),("Third shot. We're used to it.",0,{'damga':'COME ON'}),("They shoot once. Ours just watches.",0,{'damga':'CONCEDED'}),("Keeper's fault, or yours? Comment below.",0,{'secim':('WHOSE FAULT?','KEEPER','MINE')})]),
 'ar':('حارس الخصم ضدك في FC 27 😂','حارس خارق','لماذا حارس الخصم جدار دائماً؟',[('التسديدة الأولى. تصدى لها.',0,{'damga':'تصدى','soru':('حصلت معك؟','لماذا حارس الخصم جدار دائماً؟')}),('التسديدة الثانية. تصدى مرة أخرى.',0,{'damga':'تصدى مجدداً'}),('التسديدة الثالثة. تعودنا.',0,{'damga':'يكفي'}),('الخصم سدد مرة، وحارسنا يتفرج.',0,{'damga':'هدف عليك'}),('الخطأ من الحارس أم منك؟ اكتب في التعليقات.',0,{'secim':('من المخطئ؟','الحارس','أنا')})])},
'tekrar-izleten':{
 'en':('Rivals Who Make You Watch 3 Replays 😂','SKIP IT','Do you skip, or make them watch?',[("A tap in. Empty net.",0,{'damga':'CONCEDED','soru':('BEEN THERE?','Rivals who never skip the replay')}),("Okay, we saw it.",0,{'damga':'REPLAY 1'}),("We said, we saw it.",0,{'damga':'REPLAY 2'}),("Bro, skip it already!",0,{'damga':'REPLAY 3'}),("Would you skip, or make them watch?",0,{'secim':('AFTER YOU SCORE?','SKIP','WATCH IT')})]),
 'ar':('خصم يجبرك على مشاهدة الإعادة 3 مرات 😂','تخطَّ الإعادة','هل تتخطى الإعادة أم تجعله يشاهد؟',[('لمسة واحدة، والمرمى فارغ.',0,{'damga':'هدف عليك','soru':('حصلت معك؟','الخصم الذي لا يتخطى الإعادة')}),('حسناً، شاهدناه.',0,{'damga':'إعادة 1'}),('قلنا لك، شاهدناه.',0,{'damga':'إعادة 2'}),('يا أخي، تخطَّ الإعادة!',0,{'damga':'إعادة 3'}),('أنت تتخطى، أم تجعله يشاهد؟',0,{'secim':('بعد أن تسجل؟','أتخطى','يشاهد')})])},
'pas-vermeyen':{
 'en':('That Friend Who Never Passes in FC 27 😂','PASS IT','Tag that friend.',[("Your mate's wide open, arms up.",0,{'soru':('BEEN THERE?','That friend who never passes')}),("But you've got other plans.",0,{}),("You shoot. Row Z.",0,{'damga':'WIDE'}),("The party chat goes silent.",0,{}),("Would you have passed?",0,{'secim':('WOULD YOU PASS?','YES','NEVER')})]),
 'ar':('الصديق الذي لا يمرر في FC 27 😂','مرر الكرة','أرسلها لذلك الصديق.',[('صديقك وحده، ويرفع يديه.',0,{'soru':('حصلت معك؟','الصديق الذي لا يمرر أبداً')}),('لكن عندك خطة أخرى.',0,{}),('سددت. إلى المدرجات.',0,{'damga':'خارج'}),('صمت في المحادثة الصوتية.',0,{}),('هل كنت ستمرر الكرة؟',0,{'secim':('هل تمرر؟','نعم','مستحيل')})])},
}
EK={'en':'\n\nButtons shown for PlayStation, default controls. Which move next?','ar':'\n\nالأزرار على بلايستيشن بالإعدادات الافتراضية. ما الحركة التالية؟'}
ETK={'en':['fc 27','fc 27 tutorial','ea fc 27','fc 27 tips','fifa','ultimate team','fc 27 shooting','fc 27 funny'],'ar':['fc 27','اف سي 27','شرح fc 27','فيفا','التميت تيم','مهارات fc 27','ea fc 27']}
AD={'en':{'BOŞTA':'OPEN','FORVET':'STRIKER','KANAT':'WINGER','STOPER':'DEFENDER','KALECİ':'KEEPER','ORTA SAHA':'MIDFIELD','BEK':'FULL BACK','SEN':'YOU','RAKİP':'RIVAL'},'ar':{'BOŞTA':'بلا رقابة','FORVET':'مهاجم','KANAT':'جناح','STOPER':'مدافع','KALECİ':'حارس','ORTA SAHA':'وسط','BEK':'ظهير','SEN':'أنت','RAKİP':'الخصم'}}
def var(id_,dil): return dil in C.get(id_,{})
def bolum(id_,dil,hedef):
    v=json.load(open(os.path.join(KOK,'bolumler',id_+'.json'))); b,p,a,S=C[id_][dil]; assert len(S)==len(v['bolumler']),id_
    v.update(id=f'{id_}-{dil}',dil=dil,baslik=b,pano=p,aciklama=a+(EK[dil] if id_.startswith('tek-') else ''),etiketler=ETK[dil],vurgu=[])
    for q,(ok,ek,x) in zip(v['bolumler'],S):
        q['metin']=ok; q['yazi']=ek or ok
        for k in ('tus','damga','soru','secim'): assert bool(q.get(k))==(k in x),(id_,dil,k)
        for t in q.get('tus',[]): t['ad'],t['alt']=x['tus']
        for t in q.get('damga',[]): t['gol']='GOL' in t['yazi']; t['yazi']=x['damga']
        for t in q.get('soru',[]): t['ust'],t['yazi']=x['soru']
        for t in q.get('secim',[]): t['yazi']=x['secim'][0]; t['sik']=[['A',x['secim'][1]],['B',x['secim'][2]]]
    v['adlar']={k:AD[dil].get(x,x) for k,x in v.get('adlar',{}).items()}
    if '"@' in json.dumps(v): _oran(id_,v)
    json.dump(v,open(hedef,'w'),ensure_ascii=False,indent=1); return v
def _oran(id_,v):
    """Turkce kelimeye bagli zamanlari bolumun yuzdesine cevirir (ceviride o kelime yok)"""
    import re; sys.path.insert(0,KOK); from oynat import Film
    f=Film(os.path.join(KOK,'bolumler',id_+'.json'),'/yok')
    def yur(o,i):
        if isinstance(o,str) and o.startswith('@'):
            m=re.match(r"^(@.+?)([+-]\d*\.?\d+)?$",o); return f"%{100*(f.z(i,m.group(1))-f.S[i])/(f.SS[i+1]-f.S[i]):.1f}{m.group(2) or ''}"
        return {k:yur(x,i) for k,x in o.items()} if isinstance(o,dict) else [yur(x,i) for x in o] if isinstance(o,list) else o
    v['bolumler']=[yur(b,i) for i,b in enumerate(v['bolumler'])]
if __name__=='__main__': bolum(*sys.argv[1:4])
