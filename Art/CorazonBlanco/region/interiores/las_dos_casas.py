"""Mallas en coordenadas de la cocina (C13.02) y la visita a Nara (E02–03).

Ejecutar en Blender con --background --factory-startup --python ... -- salida.blend salida.fbx
Cada pieza se monta en el origen de la habitación. Los bancos interactivos, la mesa y los
dos juegos de tazas pertenecen al juego. El taller de Cumbres comparte su vocabulario de objetos.
"""
import sys
from pathlib import Path
from math import pi, sin, cos, tau

art = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(art/'CumbresEco'/'expedicion'))
from casa_nara_invierno import (
    MATERIALS, PALETA, NOGAL, MIEL, ROJO, OSC, TEAL, HIERRO, LATON, CREMA, PAPEL, VERDE, LUZ,
    AZUL, TERR, piece, tabla, conserva, torno, rombo, ovalo, rama, jarra, chapa, hilo, libro)
from kit_base import finish

MATERIALS.update(PALETA)
MATERIALS.update(ComunalRoble=(.32,.145,.07), ComunalCal=(.66,.54,.39), PactoVela=(1,.64,.236),
                 ComunalVidrioMiel=(1,.63,.2), PactoSombra=(.116,.2,.26))
ROBLE='ComunalRoble'
CAL='ComunalCal'
VIDRIO='ComunalVidrioMiel'
VELA='PactoVela'


def t(p,x,y,z,w,h,d,mat,b=.008):
    tabla(p,(x,y,z),(w,h,d),mat,b)


def disco(p,x,y,z,r,mat):
    p.frustum((x,y,z),(0,0,-1),r,r,.008,28,mat)


def bordado(p,x,y,z,r):
    for k in range(8):
        a=k*tau/8
        u,v=cos(a)*r,sin(a)*r
        chapa(p,[(x+u*.11,y+v*.11),(x+u*.6-v*.17,y+v*.6+u*.17),(x+u,y+v),
                 (x+u*.60+v*.17,y+v*.60-u*.17)],z,z+.002,CREMA if k%2 else LUZ)
    disco(p,x,y,z-.002,r*.19,TERR)


def linterna(p,x,y,z):
    # Luminaria de vidrio soplado, gajos en nervios, coronilla y argolla.
    hilo(p,[(x,2.98,z),(x,y+.24,z)],.014,HIERRO)
    torno(p,(x,y,z),[(.073,-.206),(.164,-.104),(.17,.025),(.104,.118)],VIDRIO,10)
    torno(p,(x,y,z),[(.185,.009),(.175,.044),(.118,.14),(.05,.16),(.04,.227)],LATON,10)
    torno(p,(x,y,z),[(.021,-.247),(.038,-.225),(.084,-.21),(.105,-.158)],NOGAL,10)
    for i in range(5):
        a=i*tau/5
        hilo(p,[(x+cos(a)*r,y+h,z+sin(a)*r) for r,h in
                ((.106,.119),(.179,.025),(.177,-.103),(.083,-.201))],.009,LATON)


def faldon(p,ancho,y=.78):
    n=round(ancho/.28)
    for k in range(n):
        t(p,(k+.5)*ancho/n-ancho/2,y/2,-.021,ancho/n-.003,y,.038,
          ROBLE if k%5!=2 else MIEL)
    for h,w,d,m in [(.084,.155,.085,NOGAL),(y,.091,.076,NOGAL),(y+.062,.036,.091,MIEL)]:
        t(p,0,h,-.035,ancho,w,d,m)


def carpinteria(p,x,z,h,real):
    for lado in (-1,1):
        for d in (-1,1):
            t(p,lado*(x-.07),h/2,d*(z-.09),.16,h,.17,NOGAL)
        for pos in (-z*.48,z*.49):
            t(p,lado*(x-.042),h/2,pos,.12,h,.145,ROBLE)
            t(p,lado*(x-.066),h-.26,pos,.18,.34,.19,NOGAL)
        t(p,lado*(x-.055),h-.10,0,.15,.22,2*z,NOGAL)
        t(p,lado*(x-.04),h-.225,0,.16,.033,2*z,MIEL)
        t(p,0,h-.085,lado*(z-.056),x*2,.206,.16,NOGAL)
        t(p,0,h-.2,lado*(z-.057),x*2,.03,.17,MIEL)
        p.push(lado*x,0,0,yaw=lado*90)
        if real or lado==-1:
            faldon(p,2*z)
        else:
            for d in [-1,1]:
                p.push(d*(z+.87)/2,0,0)
                faldon(p,z-.87)
                p.pop()
        p.pop()
    p.push(0,0,z)
    faldon(p,2*x)
    p.pop()
    for side in [-1,1]:
        ancho=x-(.72 if real else 1.13)
        p.push(side*(x-ancho*.5),0,-z,yaw=180)
        faldon(p,ancho)
        p.pop()
    if not real:
        # Techo visto desde el suelo. El vano de salida sigue libre para la estación de vuelta.
        for i in range(20):
            t(p,(i-9.5)*.29,2.993,0,.289,.07,6.05,ROBLE if i%4==0 else MIEL)
    for pos in (-z*.48,z*.49):
        t(p,0,h-.042,pos,x*2,.19,.165,NOGAL)
        t(p,0,h-.142,pos,x*2,.018,.139,MIEL)
        for side in [-1,1]:
            a=side*(x-.13)
            chapa(p,[(a,h-.13),(a-side*.63,h-.13),(a-side*.37,h-.2),
                     (a-side*.15,h-.39),(a,h-.68)],pos-.06,pos+.06,ROBLE)


def estante(p,x,y,z,ancho):
    t(p,x,y,z,ancho,.068,.29,ROBLE)
    t(p,x,y-.014,z-.143,ancho+.012,.036,.035,MIEL)
    for s in [-1,1]:
        u=x+s*(ancho*.415)
        t(p,u,y-.135,z+.107,.062,.211,.074,NOGAL)
        hilo(p,[(u,y-.237,z+.084),(u,y-.087,z-.061),(u,y-.049,z-.086)],.019,LATON)


def cocina():
    p=piece('CocinaDelRecuerdo')
    carpinteria(p,2.83,2.83,2.95,False)
    # El costado oriental del falso ventanal tenía una colisión sin piedra. Se conserva el punto de cotejo.
    t(p,3.00,1.5,0,.085,3,2.16,CAL)
    for s in [-1,1]:
        t(p,2.868,1.5,s*.91,.184,3,.145,ROBLE)
    t(p,2.848,.327,0,.25,.098,1.62,MIEL)
    t(p,2.84,1.925,0,.21,.111,1.97,NOGAL)
    t(p,2.829,1.88,0,.214,.023,1.78,LATON)
    # Salida de la recreación. La luz fría del archivo cae tras el arco y el escalón.
    for s in (-1,1):
        t(p,s*1.03,1.42,-4.06,.16,2.9,2.03,'PactoSombra')
        for z in (-3.36,-4.36):
            t(p,s*.92,1.4,z,.13,2.8,.13,NOGAL)
    t(p,0,2.86,-4.02,2.18,.17,2.16,NOGAL)
    t(p,0,1.43,-5.02,2.15,2.97,.096,'NaraCielo')
    for i in range(-3,4):
        u=i*.284
        t(p,u,1.41,-4.941,.012,2.88,.012,'NaraNieve')
        for j in range(3):
            rombo(p,u,.39+.67*j+.21*sin(i*11+j*4),-4.926,.056,.097,VELA)
    # Pared del aparador. Paños alternos de cal y junquillos en el testero del hogar.
    t(p,0,1.75,2.836,5.52,2.09,.05,CAL)
    for s in [-1,1]:
        t(p,s*1.13,1.74,2.789,.103,2.08,.134,ROBLE)
    # Aparador con puertas acanaladas y cajones de cocina. Poco fondo en el lado del paso.
    t(p,0,.41,2.622,2.08,.755,.391,ROBLE)
    for s in (-1,1):
        x=s*.515
        t(p,x,.349,2.42,.95,.477,.044,MIEL)
        t(p,x,.349,2.39,.85,.391,.027,TEAL)
        t(p,x,.653,2.408,.95,.156,.054,ROBLE)
        t(p,x,.653,2.374,.24,.038,.047,LATON)
        t(p,x,.091,2.61,1.07,.138,.446,NOGAL)
        for k in range(7):
            t(p,x+(k-3)*.121,.347,2.370,.013,.374,.015,NOGAL)
        ovalo(p,(s*.187,.434,2.34),(.035,.035,.028),LATON)
        estante(p,s*1.937,1.494,2.676,1.219)
        p.push(s*1.937,1.53,2.668)
        for k in range(4):
            conserva(p,-.444+.291*k,0,.115,.239+.032*((k+int(s))%3),[TEAL,TERR,ROJO,AZUL][k],
                     'baya' if k==1 else OSC,CREMA if k%2 else VERDE)
        p.pop()
    t(p,0,.791,2.58,2.26,.089,.59,NOGAL)
    t(p,0,.837,2.58,2.27,.031,.592,MIEL)
    # Zócalo de azulejo en damero. La flor aparece también en la repisa de vajilla.
    for j in range(3):
        for i in range(10):
            x=(i-4.5)*.21
            t(p,x,.97+j*.211,2.781,.205,.205,.031,TEAL if (i+j)%2 else AZUL)
            rombo(p,x,.97+j*.211,2.759,.036,.036,CREMA if (i+j)%2 else MIEL)
    estante(p,0,1.66,2.666,2.13)
    for i in [-1,0,1]:
        r=.278 if not i else .205
        for dr,m in [(1,NOGAL),(.956,CREMA),(.87,TEAL),(.68,AZUL)]:
            disco(p,i*.574,1.708+r,2.737+dr*.082-.17,r*dr,m)
        bordado(p,i*.574,1.708+r,2.605,r*.67)
    p.push(0,.854,2.60)
    jarra(p,-.862,.002,.37,.121,TEAL)
    for k in range(6):
        a=k*tau/6
        rama(p,(-.862,.339,.002),(.157*cos(a),.34+.073*sin(a*4),.086*sin(a)),.095,OSC,23+k)
    for x,r in [(.36,.124),(.684,.156)]:
        torno(p,(x,0,-.04),[(r*.78,.003),(r,.19),(r*.81,.241),(r*.73,.252)],TERR,16)
        torno(p,(x,0,-.04),[(r*.77,.252),(r*.896,.27),(r*.63,.30)],MIEL,16)
    p.pop()
    # Campana de la chimenea, leña y olla a la izquierda de la mesa.
    p.push(-2.42,0,-1.0,yaw=-90)
    t(p,0,1.16,.096,1.55,.127,.64,ROBLE)
    t(p,0,1.08,.09,1.41,.057,.56,NOGAL)
    p.hull([(s*w,h,d) for w,h,dep in ((.682,1.218,-.148),(.33,2.25,.084)) for s in (-1,1) for d in (dep,.40)],CAL)
    t(p,0,2.60,.255,.64,.78,.344,CAL)
    t(p,0,2.245,.224,.73,.126,.425,ROBLE)
    for j in [-1,0,1]:
        rombo(p,j*.24,1.49,-.098,.071,.089,TEAL)
    for k in range(3):
        p.frustum((-.33,.054+k*.053,-.12+.098*k),(1,.015,0),.068,.062,.68,9,NOGAL)
    for k in range(6):
        p.blob((-.25+.101*k,.18,-.115),.073,VELA,scale=(1,.62+.44*(k%3),.83),subdivisions=1)
    torno(p,(0,.275,0),[(.137,.01),(.187,.051),(.198,.165),(.16,.187),(.19,.213),(.164,.220)],HIERRO,18)
    hilo(p,[(-.18*cos(j*pi/15),.46+.19*sin(j*pi/15),0) for j in range(16)],.012,HIERRO)
    hilo(p,[(0,.636,0),(0,.98,0)],.009,HIERRO)
    p.pop()
    linterna(p,.10,2.255,.314)
    # Repisa sobre el arcón. Las hierbas cuelgan del mismo listón.
    p.push(-2.65,0,1.236,yaw=-90)
    estante(p,0,1.877,0,1.58)
    for i in range(6):
        libro(p,-.55+i*.106,1.914,-.017,.094,.23+.036*(i%3),[ROJO,TEAL,OSC][i%3],.045)
    for j in range(3):
        x=.30+j*.146
        hilo(p,[(x,1.838,-.076),(x,1.67,-.089)],.009,CREMA)
        for n in range(5):
            rama(p,(x,1.69,-.092),(.086*sin(n*4),-.217-.062*(n%3),.048*cos(n)),.067,VERDE,n+j)
    p.pop()


def paisaje(p):
    # Bordado familiar. Camino de tierra entre las dos laderas y tres hileras de pinos.
    t(p,0,1.60,-.008,1.885,1.35,.063,NOGAL)
    t(p,0,1.6,-.05,1.75,1.221,.033,MIEL)
    t(p,0,1.6,-.07,1.651,1.125,.021,'NaraCielo')
    disco(p,-.37,1.929,-.082,.125,LUZ)
    for j,(color,perfil) in enumerate([
            ('NaraHorizonte',[1.7,1.83,1.72,1.65,1.85,2.062,1.88,1.73,1.78]),
            ('NaraNieve',[1.69,1.80,1.684,1.585,1.794,2.027,1.808,1.66,1.752]),
            (VERDE,[1.56,1.5,1.45,1.51,1.54,1.53,1.64,1.60,1.56]),
            (OSC,[1.32,1.33,1.38,1.36,1.31,1.29,1.35,1.43,1.45])]):
        z=-.10-.013*j
        chapa(p,[(-.82,1.046),(.82,1.046)]+list(reversed([(-.82+.205*i,v) for i,v in enumerate(perfil)])),z,z+.005,color)
    chapa(p,[(-.35,1.048),(.19,1.048),(.02,1.15),(-.07,1.28),(.13,1.414),
             (.08,1.43),(-.178,1.30),(-.11,1.20)],-.157,-.151,MIEL)
    for x,y,h in [(-.67,1.17,.57),(-.51,1.235,.41),(.68,1.234,.722),(.47,1.28,.53),(.29,1.246,.38)]:
        t(p,x,y+h*.38,-.167,.025,h*.73,.016,NOGAL)
        for i in range(3):
            u=h*(.26-.055*i)
            chapa(p,[(x-u,y+h*(.17+i*.213)),(x,y+h*(.606+i*.205)),(x+u,y+h*(.17+i*.213))],-.173-i*.008,-.169-i*.008,TEAL)
    for x in [-.885,.885]:
        for i in range(7):
            rombo(p,x,1.145+i*.145,-.056,.026,.043,LATON)


def regreso():
    p=piece('RegresoDeAlma')
    carpinteria(p,2.669,3.209,2.60,True)
    for s in (-1,1):
        t(p,0,2.63,s*3.194,5.36,.14,.128,ROBLE)
        t(p,s*1.079,1.288,3.158,.096,2.57,.12,ROBLE)
        t(p,s*.731,1.04,-3.114,.112,2.08,.147,NOGAL)
        # Perchas con la ropa de viaje justo al lado de la puerta.
        p.push(s*1.61,0,-3.141,yaw=180)
        estante(p,0,1.804,-.083,1.31)
        for i in range(3):
            x=(i-1)*.39
            hilo(p,[(x,1.806,-.045),(x,1.616,-.091),(x,1.619,-.149)],.021,MIEL)
            if (s<0 and i!=2) or (s>0 and i!=0):continue
            for k in range(7):
                y=1.65-k*.106
                d=-.139-.037*sin(k*.76)
                t(p,x-.04*sin(k*.58),y,d,.174,.127,.051,ROJO if s==1 else TEAL)
                if k in (4,6):
                    t(p,x-.04*sin(k*.58),y,d-.026,.17,.023,.012,LUZ)
        p.push(0,1.847,-.076)
        if s>0:
            jarra(p,.249,0,.30,.098,TERR)
            jarra(p,-.248,0,.243,.085,'NaraCielo')
        else:
            for k in range(5):
                libro(p,-.214+k*.086,0,0,.077,.21+.023*(k%3),[TEAL,TERR,NOGAL][k%3],-.12)
        p.pop()
        p.pop()
    # La carpintería se apoya en la fachada original, sin cambiar el tirador jugable.
    t(p,0,1.03,-3.176,1.39,2.06,.114,NOGAL)
    for j in range(9):
        t(p,(j-4)*.142,.966,-3.098,.139,1.917,.077,MIEL if j%3 else ROBLE)
    for y in [.275,1.544]:
        t(p,0,y,-3.043,1.32,.077,.06,NOGAL)
        for x in [-.54,-.33,.33,.54]:
            ovalo(p,(x,y,-3.006),(.015,.015,.01),LATON)
    t(p,0,2.05,-3.11,1.69,.137,.189,ROBLE)
    t(p,0,2.128,-3.109,1.76,.043,.209,MIEL)
    ovalo(p,(.49,.944,-3.018),(.061,.061,.06),LATON)
    # Recibidor y mesa conectados por una sola alfombra corta sin nueva colisión.
    for k,(w,d,m) in enumerate([(1.39,2.85,ROJO),(1.286,2.75,CREMA),(1.228,2.70,TEAL)]):
        t(p,0,.005+k*.004,-1.127,w,.005,d,m,.001)
    for s in [-1,1]:
        for k in range(13):
            x=s*.514;z=-2.34+.204*k
            p.card([(x-.057,.017,z),(x,.017,z+.082),(x+.057,.017,z),(x,.017,z-.082)],LUZ)
    p.push(0,0,3.173)
    paisaje(p)
    p.pop()
    # Apliques y vigas del comedor. El abrazo ocurre por debajo de las vigas.
    linterna(p,0,2.292,-1.248)
    for side in [-1,1]:
        x=1.18*side
        hilo(p,[(x,2.344,3.136),(x,2.344,2.883),(x,2.19,2.883)],.024,NOGAL)
        torno(p,(x,2.185,2.883),[(.078,-.251),(.129,-.21),(.129,-.033),(.065,.003)],VIDRIO,8)
        torno(p,(x,2.185,2.883),[(.163,-.039),(.066,.025),(.059,.057)],LATON,8)
        torno(p,(x,2.185,2.883),[(.04,-.26),(.148,-.231),(.146,-.217)],LATON,8)
    p.push(-2.494,0,-.114,yaw=-90)
    estante(p,0,1.766,0,1.8)
    for i in range(5):
        libro(p,-.612+i*.091,1.806,-.035,.079,.225+.032*(i%3),[TEAL,ROJO,AZUL][i%3],-.105)
    for i in range(3):
        a=i*tau/3
        rama(p,(.501,1.995,.0),(.224*cos(a),.345,.079*sin(a)),.106,OSC,99+i)
    p.push(0,1.81,-.018)
    jarra(p,.502,0,.268,.118,TERR)
    p.pop()
    p.pop()


cocina()
regreso()
finish('Las dos casas · cocina de Alma y comedor de Nara')
