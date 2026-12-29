"""Dikey görüntü için kesme, top takibi ve raylı çekimler. Zamanlar maç saatindedir."""
import math
import numpy as np


def ray(c, u):
    # Uçlarda sıfır hız. Kareler sıra dışı veya paralel üretilse de sonuç aynı.
    k = u*u*(3-2*u)
    def kay(ilk, son):
        a = np.array(c[ilk], float)
        return a + (np.array(c.get(son, a), float)-a)*k
    e, g = kay('goz', 'goz_son'), kay('bak', 'bak_son')
    f = float(c.get('fov', .92))
    f += (float(c.get('fov_son', f))-f)*k
    return [e, g, f, float(c.get('odak', np.linalg.norm(e-g))),
            float(c.get('bulanik', .04)), 0.]


def detay(film, c, t):
    # Ayak planında topun zıplaması kamerayı zıplatmasın.
    a = film.donem(t)
    b = min([x-.004 for x in film.kes if x>a+1e-6]+[film.TOP])
    orta = np.average([film.topyer(min(b,max(a,t+x))) for x in (-.08,0,.08)],
                      axis=0, weights=(1,3,1))
    g = np.array([orta[0], .69, orta[2]])
    e = g + np.array([float(c.get('taraf',1))*3.4, .73, -2.55])
    return [e, g, .84, float(np.linalg.norm(e-g)), .044, 0.]


def bitiris(film, c, t):
    # Karşı direkten çapraz bakış. Önce gelen topa, sonra topun ağla buluştuğu köşeye.
    hedef = float(c['x'])
    k = min(1.,max(0.,(t-c['t'])/c['sure']))
    k = k*k*(3-2*k)
    e = np.array([-math.copysign(3.2, hedef), 4.6-.45*k, 13.4-.5*k])
    top = film.topyer(t)
    g = np.array([.72*top[0]+.28*hedef, max(.65, top[1]*.8), max(.2,top[2]*.85)])
    return [e, g, .94-.12*k, float(np.linalg.norm(e-g)), .018, 0.]


def bitiris_ekle(film):
    # Kısa ve temiz bir kesme için şutun son kısmına, kalecinin hamlesinden hemen önce geç.
    for q in film.top:
        hedef = q.get('hedef')
        if not (isinstance(hedef,list) and hedef[1]<-.5 and abs(hedef[0])<5.7):
            continue
        sure = float(q.get('sure',.6))
        gol = q['t']+sure
        a = gol-min(.26, sure*.5)
        b = min([c['t'] for c in film.kam if c['t']>q['t']]+[film.TOP])
        if b-gol<.36 or any(q['t'] < k < b for k in film.kes):
            continue
        film.kam.append(dict(t=a, tip='bitiris', x=hedef[0], sure=gol-a, gec=0))
    film.kam.sort(key=lambda q:q['t'])


def takip(film,c,t,u):
    """Kale yanındaki hareketli maç kamerası topu uçuş boyunca izler."""
    e = np.array(c['goz'])+(np.array(c['goz_son'])-np.array(c['goz']))*u
    a=film.donem(t)
    b=min([x-.002 for x in film.kes if x>a+1e-6]+[film.TOP])
    top=np.average([film.topyer(min(b,max(a,t+dt))) for dt in (-.1,0,.1)],
                   axis=0,weights=(1,2,1))
    g=top+np.array([0,.78,0])
    return [e,g,float(c.get('fov',.86)),float(np.linalg.norm(e-g)),.021,0.]


def saha(film,c,t,u):
    """Çimden omza yükselen arkadan takip. Adım salınımını kameraya aktarma."""
    k=c['kim']
    d=film.donem(t)
    b=min([a-.003 for a in film.kes if a>d+.001]+[film.TOP])
    p=np.average([film.yer(k,min(b,max(d,t+dt))) for dt in (-.15,0,.15)],axis=0,weights=(1,4,1))
    l=u*u*(3-2*u)
    taraf=float(c.get('taraf',-1))
    e=np.array([p[0]+taraf*(2.22+1.55*l),1.01+1.26*l,p[1]+4.96+.56*l])
    g=np.array([p[0]-.13*taraf,1.02+.11*l,p[1]-.55])
    return [e,g,1.015-.055*l,float(np.linalg.norm(e-g))-.34,.106,.008*(1-l)*taraf]
