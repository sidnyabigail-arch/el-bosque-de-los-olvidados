"""Restos de los dos pontones y pequeño testigo del centro de C06.

Cada punto de control de las vigas sale del detalle de la pintura, encuadrado
con la cámara común. La rotura deja pasar luz entre las fibras. Son tres
piezas visuales; la cinta jugable termina en cada orilla.

blender -b --factory-startup -P pantano_estribos.py -- estribos.blend estribos.fbx
blender -b estribos.blend -P pantano_estribos.py -- directorio_de_vistas --vistas
"""
import math
import os
import random
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if __name__!='__main__' or '--vistas' not in sys.argv:
    from kit_formas import MATERIALS, elipsoide, maroma, musgo, piece, ring, termina, tubo
    from pantano_ribera import Ancla, v, viga

    MATERIALS.update({"LozaTe":(.75,.71,.66),"SillarCoro":(.37,.34,.39),
                      "MascaraTrazo":(.13,.10,.12),"MascaraLuz":(.72,.83,.87)})

MADERA="MaderaPantano"
CANTO="MaderaHumeda"
CORTE="MaderaClara"
CABO="CuerdaPantano"
METAL="MetalPantano"

def madero_partido(p,a,b,ancho,peralte,semilla):
    """Madero con tres o cuatro lengüetas, largo deformado entre costillas."""
    rng=random.Random(semilla)
    along=(b-a).normalized()
    across=v(-along.z,0,along.x).normalized()
    up=along.cross(across).normalized()
    if up.y<0: up=-up
    cortes=rng.randint(3,4)
    for i in range(cortes):
        izquierda=ancho*(i/cortes-.5)
        derecha=ancho*((i+1)/cortes-.5)
        medio=(izquierda+derecha)/2
        h=peralte*.5
        # Mismo extremo empotrado, frente de fractura a distinta distancia.
        tip=b+along*rng.uniform(-.045,.055)+up*rng.uniform(-.027,.014)
        broken=b-along*rng.uniform(.06,.17)
        corners=[a+across*izquierda-up*h,a+across*derecha-up*h,
                 a+across*derecha+up*h,a+across*izquierda+up*h,
                 broken+across*izquierda-up*h,broken+across*derecha-up*h,
                 broken+across*derecha+up*h,broken+across*izquierda+up*h,
                 tip+across*(medio+(derecha-izquierda)*.19)+up*rng.uniform(-h,h)]
        faces=[[0,1,2,3],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]
        p.mesh([tuple(q) for q in corners],faces,MADERA if i!=0 else CANTO)
        p.mesh([tuple(q) for q in corners[4:]],[[0,1,4],[1,2,4],[2,3,4],[3,0,4]],
               CORTE if i%2 else MADERA)
        if i==1:
            tubo(p,[tuple(broken+up*h),tuple(broken.lerp(tip,.7)+up*h*.3),tuple(tip+along*.038)],
                 [.007,.005,.001],CORTE,pasos=2,segmentos=4)
    for zz in (-.31,.29):
        at=a.lerp(b,.09)+across*ancho*zz+up*(peralte*.5)
        p.frustum(tuple(at),(0,1,0),.008,.007,.009,6,METAL)
    # Dos vetas largas y espaciadas, en bloques de color como las tablas del concepto.
    for lado,mat in ((-.31,CORTE),(.16,CANTO)):
        altura=up*(peralte*.5+.0018)
        q=[a.lerp(b,.14)+across*(ancho*lado),a.lerp(b,.45)+across*(ancho*(lado+.045)),
           a.lerp(b,.71)+across*(ancho*(lado+.01)),a.lerp(b,.45)+across*(ancho*(lado-.035))]
        p.card([tuple(x+altura) for x in q],mat)

def deshilachado(p,desde,hasta):
    mid=desde.lerp(hasta,.62)-v(.016,.06,0)
    tubo(p,[tuple(desde),tuple(mid),tuple(hasta)],[.014,.012,.008],CABO,pasos=5,segmentos=7)
    for i in range(5):
        ang=math.tau*i/5
        fin=hasta+v(.024*math.cos(ang),-.050-.007*i,.016*math.sin(ang))
        tubo(p,[tuple(hasta),tuple(hasta.lerp(fin,.4)-v(.004,.012,0)),tuple(fin)],
             [.0048,.003,.001],CABO,pasos=3,segmentos=4)

def listones(p,ancla,datos):
    for i,(a,b,w,d) in enumerate(datos):
        madero_partido(p,ancla.punto(*a),ancla.punto(*b),w,d,134+i)

def estacas(p,ancla,apoyo,punta,base):
    a,b=ancla.punto(*apoyo),ancla.punto(*punta)
    eje=(b-a).normalized()
    viga(p,a,b,.031,.035,CANTO)
    for t in (.85,.90):
        ring(p,tuple(a.lerp(b,t)),tuple(eje),.032,.008,.012,9,CABO)
    inicio=ancla.punto(*base)
    maroma(p,tuple(inicio),tuple(a.lerp(b,.87)),.036,.012,CABO,paso=.026)
    deshilachado(p,a.lerp(b,.87),a.lerp(b,.20)+v(-.035,-.01,0))

def oeste():
    p=piece('Estribo_Hendido_Oeste'); ancla=Ancla(821,686)
    listones(p,ancla,[
        ((804,678,-.03),(860,690,-.07),.107,.068),
        ((814,681,-.035),(864,720,-.252),.14,.10),
        ((823,682,-.08),(865,731,-.325),.054,.057),
        ((794,697,-.055),(843,695,-.069),.12,.085),
    ])
    a,b=ancla.punto(816,702,-.12),ancla.punto(811,674,-.12)
    viga(p,a,b,.11,.10,CANTO)
    estacas(p,ancla,(879,743,-.35),(882,663,.25),(806,674,.13))
    deshilachado(p,ancla.punto(857,684,-.04),ancla.punto(862,716,-.22))
    maroma(p,tuple(ancla.punto(850,681,.03)),tuple(ancla.punto(882,672,.17)),
           .103,.009,CABO,paso=.030)
    for x,y in [(818,677),(817,696)]:
        q=ancla.punto(x,y,-.04)
        musgo(p,tuple(q),(.044,.018,.035),x,fleco=3,largo=.048,mat="MusgoPantano")

def este():
    p=piece('Estribo_Hendido_Este');ancla=Ancla(923,691)
    listones(p,ancla,[
        ((934,682,-.03),(886,715,-.15),.11,.086),
        ((932,690,-.04),(908,728,-.24),.13,.095),
        ((930,691,-.09),(901,743,-.341),.052,.043),
        ((903,712,-.13),(878,739,-.314),.045,.039),
        ((936,681,-.055),(897,701,-.095),.082,.052),
    ])
    a,b=ancla.punto(921,700,-.14),ancla.punto(919,679,-.14)
    viga(p,a,b,.095,.11,CANTO)
    estacas(p,ancla,(914,698,-.19),(916,667,.20),(940,679,.16))
    deshilachado(p,ancla.punto(909,685,.09),ancla.punto(886,724,-.238))
    a=ancla.punto(897,702,-.09);b=ancla.punto(886,718,-.20)
    maroma(p,tuple(a),tuple(b),.053,.009,CABO,paso=.025)
    # Traviesa caída que asoma casi al nivel del agua. No cierra el paso.
    a=ancla.punto(876,743,-.286); b=ancla.punto(931,750,-.301)
    viga(p,a,b,.050,.059,MADERA)
    for t in (.055,.087,.91):
        ring(p,tuple(a.lerp(b,t)),tuple((b-a).normalized()),.040,.009,.012,9,CABO)
    deshilachado(p,a.lerp(b,.08),a.lerp(b,.10)-v(.012,.032,0))

def bobina():
    p=piece('Bobina_Baja')
    # El octógono inferior queda bajo el borde de musgo. El eje de la pieza
    # es el centro de la losa, la altura total corresponde al diámetro de la perla pintada.
    for mat,profile in (
        ('PiedraPantano',[(.179,-.014),(.190,.010),(.182,.042),(.155,.053)]),
        ('SillarCoro',[(.161,.048),(.158,.071),(.117,.244),(.122,.253)]),
        ('PiedraPantano',[(.154,.250),(.160,.267),(.151,.297),(.134,.305)])):
        p.lathe(profile,mat,segments=8,phase=math.pi/8,smooth=False)
    # Hueco en forma de arco truncado, pintado en el plano frontal de la columna.
    q=[(-.032,.081,-.152),(.032,.081,-.152),(.031,.169,-.134),
       (.016,.193,-.129),(-.014,.193,-.129),(-.032,.170,-.134)]
    p.card(q,'MascaraTrazo')
    for lado in (-1,1):
        tubo(p,[(lado*.037,.078,-.141),(lado*.035,.16,-.127),(lado*.023,.192,-.12)],
             [.006,.006,.003],'PiedraPantano',pasos=2,segmentos=4)
    p.lathe([(.092,.303),(.093,.328),(.073,.341),(.083,.378),(.058,.395),
             (.061,.431),(.077,.453),(.057,.466),(.049,.49)],METAL,segments=16)
    for j,(y,r) in enumerate(((.375,.100),(.452,.115))):
        p.lathe([(r*.79,y-.010),(r*.98,y-.006),(r,y+.007),(r*.83,y+.015)],
                'OroPantano',segments=20)
    p.lathe([(.038,.488),(.040,.509),(.031,.519)],'OroPantano',segments=12)
    p.lathe([(.028,.510),(.031,.528),(.037,.534)],METAL,segments=12)
    elipsoide(p,(0,.574,0),(.049,.054,.049),'LozaTe',subdiv=3,relieve=.02,semilla=325)
    elipsoide(p,(-.015,.590,-.038),(.019,.019,.014),'MascaraLuz',subdiv=2)
    musgo(p,(-.109,.057,.063),(.036,.018,.051),265,fleco=4,largo=.048,mat='MusgoPantano')

if __name__=='__main__':
    if '--vistas' in sys.argv:
        import pantano_ribera_vistas as vistas
        vistas.SITIOS=[
            ('Estribo_Hendido_Oeste',821,686,0,0,(116,102,775,654)),
            ('Estribo_Hendido_Este',923,691,0,0,(90,104,869,655)),
            ('Bobina_Baja',763,532,.08,0,(48,79,738,457)),
        ]
        vistas.capturar()
    else:
        oeste()
        este()
        bobina()
        termina(collection_name='Espigones y testigo menor', fondo=(.06,.14,.14))
