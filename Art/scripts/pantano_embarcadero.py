"""Carpintería y botánica de C06. Metros de Unity, x transversal, y hacia arriba.

El dintel medido se ve de tres cuartos: poste grueso izquierdo con pie abierto,
jabalcón diagonal, traviesa inclinada, musgo colgante, poste derecho fino,
dos abrazaderas negras, anilla curva, cuatro vidrios de miel y tapadera.
El candil de senda repite la linterna sobre una ménsula más baja; su pie baja
hasta el agua. La bobina tiene grada, hornacina, sillar, tapa saliente, aislador
oscuro, tres vueltas de latón crecientes, bola y engarce inferior.
Las tablas llevan cantos gastados, tres tonos, puntas desiguales, clavos
hundidos, junta negra, veta fina, astillas y alguna reparación transversal.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_formas import MATERIALS, bloque, tubo, tabla, musgo, maroma, elipsoide, termina, piece, brizna
from pantano_piece_library import farol_colgante, nenufares, rodillas

MATERIALS["VerdeEnea"]=(.32,.55,.46)
MATERIALS["FiloDeEnea"]=(.53,.59,.35)
MATERIALS["EspumaPantano"] = (.68,.84,.85)

MATERIALS.update({"SillarCoro":(.38,.35,.43),"PizarraMalva":(.40,.34,.45),"IrisAzul":(.19,.29,.59), "IrisClaro":(.42,.50,.77),"LiquenDorado":(.54,.47,.18)})

def carpinteria():
    # X va de una orilla a otra. Las puntas encajan en la caja de 1 × 0,236 m
    # con la que Unity corta el abanico de cada curva. El bisel y las muescas
    # pertenecen al mismo sólido que la huella, incluso dentro de una raja.
    contornos = {
        "A": [(-.487,-.116),(.491,-.114),(.498,.064),(.444,.076),
              (.488,.084),(.472,.117),(-.475,.116),(-.499,.071)],
        "B": [(-.498,-.114),(.442,-.111),(.499,-.050),(.491,.117),
              (-.439,.111),(-.489,.077),(-.479,.024)],
        "C": [(-.488,-.113),(.454,-.115),(.486,-.061),(.499,.047),
              (.461,.087),(.310,.092),(.242,.065),(.269,.111),
              (-.449,.116),(-.499,.073)],
    }
    for variante, perfil in contornos.items():
        p = piece("Tabla_Ponton_"+variante)
        tono = "MaderaClara" if variante == "B" else "MaderaPantano"
        # En un tablón aserrado sólo se abre la junta en el pequeño chaflán que
        # quitan las pisadas. Conservar el color seco de toda la cara superior.
        rng = random.Random(910 + ord(variante))
        bordes = []
        for k,(x,z) in enumerate(perfil):
            bordes.append((x,z,k))
            u,v = perfil[(k+1) % len(perfil)]
            if abs(u-x) > .48:
                for t in (rng.uniform(.21,.36), rng.uniform(.61,.80)):
                    bordes.append((x+(u-x)*t, z+(v-z)*t+rng.uniform(-.002,.002), k))
        vertices=[]
        for nivel in range(3):
            for x,z,_ in bordes:
                alabeo=.004*x*z/.118 if variante=="B" else .0016*x
                if nivel == 0:
                    vertices.append((x*.984,-.069+alabeo,z*.92))
                elif nivel == 1:
                    vertices.append((x,-.014+alabeo,z))
                else:
                    # En la huella los chaflanes conservan un ancho de 8 a 17 mm.
                    retiro = rng.uniform(.008,.017)
                    vertices.append((x*.992, alabeo, z*(1-retiro/.118)))
        n=len(bordes)
        caras=[list(reversed(range(n))),list(range(2*n,3*n))]
        for nivel in (0,1):
            st=n*nivel
            for k in range(n):
                j=(k+1)%n
                caras.append([st+k,st+j,st+n+j,st+n+k])
        fs=p.mesh(vertices,caras,tono)
        sombra = p.slot("MaderaHumeda")
        mellas = {"A":(2,3), "B":(1,), "C":(5,6)}[variante]
        for k,(x,z,borde) in enumerate(bordes):
            u,v,_ = bordes[(k+1)%n]
            # Caras inclinadas longitudinales: la sombra recorre la fibra incluso
            # al abrirse la tabla en abanico. Las dos testas siguen tomando luz.
            if abs(u-x)>abs(v-z)*2:
                fs[2+n+k].material_index=sombra
            if borde in mellas:
                fs[2+k].material_index=sombra
        if variante!="C":
            # Un perno de hierro envejecido o una clavija de madera cerca de una
            # sola testa. La base queda hundida; la cara superior es una pirámide.
            x,z=(-.394,-.021) if variante=="A" else (.380,.023)
            h=.007 if variante=="A" else .006
            rx=.014 if variante=="A" else .016
            pts=[(x-rx,-.004,z-.012),(x+rx*.9,-.004,z-.012),
                 (x+rx,-.004,z+.011),(x-rx*.85,-.004,z+.013),(x+.001,h,z)]
            p.mesh(pts,[[0,1,4],[1,2,4],[2,3,4],[3,0,4],[3,2,1,0]],
                   "MetalPantano" if variante=="A" else "MaderaHumeda")
    # Las tablas exteriores se apoyan en un durmiente y cada poste conserva su amarre.
    p = piece("Pilote_Atado")
    # Un único madero de sección cuadrada, escuadrado con hacha. La caña no
    # recibe una textura transversal de tablas: su sombra tostada va limpia.
    # El pardo mate ya usado para el cuero tiene el tono del fuste aserrado.
    MATERIALS.setdefault("TimoCuero",(.471,.329,.251))
    seco = "TimoCuero"
    perfil = [(-.056,-.045),(-.045,-.055),(.045,-.053),(.056,-.043),
              (.054,.044),(.043,.055),(-.046,.053),(-.056,.041)]
    niveles = [(-.90,.85,-.005,-.003),(-.13,.95,-.004,.005),
               (.32,1.01,.004,.006),(.446,1.03,.007,.005),(.473,.94,.007,.005)]
    vertices=[(x*radio+dx,y,z*radio+dz) for y,radio,dx,dz in niveles for x,z in perfil]
    caras = [list(reversed(range(8)))]
    for i in range(len(niveles)-1):
        for k in range(8):
            j=(k+1)%8
            caras.append([8*i+k,8*i+j,8*i+j+8,8*i+k+8])
    caras.append(list(range(32,40)))
    fs=p.mesh(vertices,caras,seco)
    # Los cantos recortados del corte toman el mismo sol que las testas pintadas.
    for k in range(8):
        fs[1+24+k].material_index=p.slot("MaderaPantano")
    fs[-1].material_index=p.slot("MaderaClara")
    # Dos vueltas de un único cabo delgado, ceñido al fuste, cruzan la amarra
    # del constructor a y=.20 m. La cuerda se aplana ligeramente en las esquinas.
    cabo=[]
    for i in range(18):
        x,z=perfil[(i+2)%8]
        cabo.append((.003+x*1.10, .182+.00227*i, .006+z*1.10))
    tubo(p,cabo,[.008],"CuerdaPantano",pasos=2,segmentos=5)
    p = piece("Durmiente")
    bloque(p, (.50,0,0),(1,.14,.12),"MaderaHumeda",bisel=.015,azar=.009,semilla=12)
    # El musgo prende junto al canto donde se remansa el agua. Cojines romos
    # separados por madera visible, con unas pocas hebras que caen sobre la cara.
    for i,(x,r,y) in enumerate(((.281,.031,.067),(.324,.024,.070),
                                 (.546,.037,.066),(.582,.026,.062),(.616,.019,.066))):
        elipsoide(p,(x,y,-.047),(r,.012+r*.12,r*.66),"MusgoPantano",
                  semilla=536+i, relieve=.12,subdiv=1)
    for i,(x,largo) in enumerate(((.28,.032),(.538,.046),(.564,.021),(.607,.034))):
        tubo(p, [(x,.068,-.052),(x+.002,.061,-.063),(x-.001,.065-largo,-.063)],
             [.008,.010,.0045],"MusgoPantano",pasos=2,segmentos=5)
    p = piece("Cordon_De_Canamo")
    maroma(p,(0,0,0),(1,0,0),comba=.075,grosor=.016,mat="CuerdaPantano",paso=.065)

def candil(nombre, portal):
    p = piece(nombre)
    # El umbral es un pescante de madera con el dintel detrás del sendero.
    if portal:
        pies = [(-.47,0,.05),(.62,0,.19)]
        alto = 1.27
        longitudes = (-.61,.76)
        espesor = .117
    else:
        pies = [(0,0,0)]
        alto = .87
        longitudes = (-.07,.28)
        espesor = .07
    for i,(x,y,z) in enumerate(pies):
        tabla(p,(x-.052,z),(x+.052,z),espesor,.08,"MaderaPantano",y=alto-.04,semilla=40+i)
        tubo(p,[(x,-.56,z),(x-.015,.12,z),(x+.013,alto*.68,z),(x,alto,z)],
             [espesor*.68,espesor*.84,espesor*.70,espesor*.67],"MaderaPantano",pasos=2,segmentos=5)
        for h in (.14,alto-.13,alto-.105):
            p.lathe([(espesor*.81,h),(espesor*.83,h+.019)],"CuerdaPantano",center=(x,0,z),segments=6)
    x0,x1=longitudes
    tubo(p, [(x0,alto,.04),(x1,alto-.055,.19)],
         [espesor,espesor*.96], "MaderaClara",pasos=1,segmentos=4)
    x=pies[0][0]
    tubo(p,[(x,alto*.53,.055),(x+.23,alto-.07,.085)],[espesor*.58,espesor*.61],"MaderaHumeda",pasos=1,segmentos=4)
    for fraction in (.16,.68,.78):
        xx=x0+(x1-x0)*fraction
        bloque(p,(xx,alto-.05*fraction,.04+.15*fraction),(.025,espesor*1.57,espesor*1.55),"MetalPantano",bisel=.006)
    musgo(p,(x0+.18,alto+espesor*.62,.055),(.23 if portal else .09,.027,.062),
          515 if portal else 514,fleco=12,largo=.12,mat="MusgoPantano")
    farol_colgante(p, (.32 if portal else .24,alto-.07,.12))

def bobina():
    p=piece("Bobina_De_Junco")
    for i,(y,ancho,alto) in enumerate(((.045,.46,.09),(.13,.39,.09),(.30,.34,.29),(.49,.43,.095))):
        bloque(p,(0,y,0),(ancho,alto,ancho*.9),"PiedraPantano",bisel=.022,azar=.009,semilla=i+73)
    bloque(p,(0,.30,-.155),(.135,.18,.024),"MetalPantano",bisel=.026)
    p.lathe([(.10,.54),(.085,.62),(.066,.69),(.058,1.01),(.093,1.035)],
            "MetalPantano",segments=14)
    for y,r in ((.61,.16),(.75,.145),(.89,.12)):
        p.lathe([(r-.035,y-.025),(r,y-.012),(r+.008,y+.012),(r-.03,y+.03)],
                "OroPantano",segments=24)
    elipsoide(p,(0,1.075,0),(.083,.078,.083),"OroPantano",subdiv=2)
    musgo(p,(-.11,.54,.062),(.09,.035,.095),142,fleco=7,largo=.095,mat="MusgoPantano")

def esquisto(nombre, seed, formacion):
    """Peñas quebradas: frente azul, hombros inclinados, lasca clara, fisuras y verdín.
    La roca aislada es alta y la segunda se tumba hacia la corriente. El musgo
    tapiza sus planos y cae en lenguas irregulares por las grietas.
    """
    p = piece(nombre)
    rng = random.Random(seed)
    for cx, cz, rx, rz, height in formacion:
        n = rng.choice((6,7,8))
        phase = rng.uniform(-.6,.6)
        rim = []
        toe = []
        mid = []
        for i in range(n):
            a = phase + math.tau*i/n + rng.uniform(-.12,.12)
            x, z = rx*math.cos(a), rz*math.sin(a)
            rim.append((cx + x*rng.uniform(.67,.91) + .08*rx, height*rng.uniform(.73,.99), cz+z*.75))
            mid.append((cx+x, height*rng.uniform(.09,.33), cz+z))
            toe.append((cx+x*.92, -.22, cz+z*.93))
        peak = (cx-rx*.19, height*1.01, cz+rz*.21)
        for i, v in enumerate(rim):
            j=(i+1)%n
            mat = rng.choice(('PiedraPantano','PiedraPantano','SillarCoro','PizarraMalva'))
            p.mesh([toe[i],toe[j],mid[j],mid[i]],[[0,1,2,3]],'PiedraPantano',double=True)
            p.mesh([mid[i],mid[j],rim[j],v],[[0,1,2],[2,3,0]],mat,double=True)
            p.mesh([peak,v,rim[j]],[[0,1,2]],'PiedraPantano',double=True)
            if rng.random()<.20: continue
            # Polígonos sobre cada faceta, con piedra descubierta entre ellos.
            def mix(a,b,t):
                return tuple(u+(w-u)*t for u,w in zip(a,b))
            def lift(a):
                return (a[0]+(a[0]-cx)*.016,a[1]+.007,a[2]+(a[2]-cz)*.016)
            a=mix(v,rim[j],rng.uniform(.03,.22))
            b=mix(v,rim[j],rng.uniform(.71,.95))
            c=lift(mix(a,peak,rng.uniform(.50,.98)))
            d=lift(mix(b,peak,rng.uniform(.37,.88)))
            a,b=lift(a),lift(b)
            p.mesh([a,b,d,c],[[0,1,2,3]],'MusgoPantano',double=True)
            for k in range(rng.randrange(3,7)):
                t=k/6+rng.uniform(0,.10)
                base=mix(a,b,t); right=mix(a,b,min(t+.15,1))
                end=lift(mix(mix(v,rim[j],t),mix(mid[i],mid[j],t),rng.uniform(.13,.75)))
                p.mesh([base,right,end],[[0,1,2]],'MusgoPantano',double=True)
        for k in range(13):
            i=rng.randrange(n)
            tip=tuple(.38*v+.62*w for v,w in zip(rim[i],peak))
            d=rng.uniform(.009,.025)
            elipsoide(p,(tip[0]+rng.uniform(-.045,.045),tip[1]+.012,tip[2]),(d,.009,d*.7),
                       'LiquenDorado' if k%4==0 else 'MusgoPantano',subdiv=1)
    return p


def lirios(nombre):
    """Pequeño iris junto al agua: hojas de espada, tallo, tres pétalos caídos,
    pétalos erguidos, vena clara, señal amarilla y botón de una flor todavía cerrada."""
    p = piece(nombre)
    rng = random.Random(1699)
    for i in range(7):
        x,z=rng.uniform(-.21,.21),rng.uniform(-.12,.12)
        height=rng.uniform(.28,.46)
        tubo(p,[(x,-.04,z),(x+.01,height*.6,z),(x+.016,height,z+.01)],
             [.008,.006,.004],'JuncoPantano',pasos=3,segmentos=5)
        for j in range(4):
            a=i+j*2.4
            brizna(p,(x,-.01,z),(math.cos(a),0,math.sin(a)),rng.uniform(.23,.36),.027,
                   'JuncoPantano',(x,.14,z),arco=.42)
        for j in range(3):
            a=(j/3+i*.41)*math.tau
            dx,dz=math.cos(a),math.sin(a)
            for petal in range(2):
                y=height
                length=.061 if petal==0 else .029
                side=.024 if petal==0 else .014
                apex=-.029 if petal==0 else .056
                tip=(x+dx*length,y+apex,z+dz*length)
                pts=[(x,y,z),(x+dx*length*.55-dz*side,y+.018,z+dz*length*.55+dx*side),
                     tip,(x+dx*length*.55+dz*side,y+.018,z+dz*length*.55-dx*side),
                     (x+dx*length*.56,y+.023,z+dz*length*.56)]
                p.mesh(pts,[[0,1,4],[1,2,4],[2,3,4],[3,0,4]],
                       'IrisClaro' if petal else 'IrisAzul',double=True)
            tubo(p,[(x,y+.004,z),(x+dx*.033,y+.025,z+dz*.033)],
                 [.003,.001],'LiquenDorado',pasos=1,segmentos=3)

def eneas(nombre,seed,ladeada):
    # Espigas ámbar sueltas sobre abanicos de hojas. El recorte deja ver el agua entre matas.
    p=piece(nombre)
    rng=random.Random(seed)
    for k in range(7 if ladeada else 6):
        x=rng.uniform(-.40,.38); z=rng.uniform(-.18,.16)
        for j in range(7):
            a=rng.uniform(0,math.tau)
            length=rng.uniform(.49,1.03)
            brizna(p,(x,-.025,z),(math.cos(a),0,math.sin(a)),length,rng.uniform(.034,.058),
                   rng.choice(("JuncoPantano","VerdeEnea","VerdeEnea","FiloDeEnea")),
                   (x,-.18,z),arco=rng.uniform(.17,.46))
        for j in range(1+(k in (1,4))):
            h=rng.uniform(.56,1.02)
            lean=rng.uniform(.026,.15)*(1 if ladeada else -1)
            x0=x+rng.uniform(-.05,.05)
            z0=z+rng.uniform(-.06,.06)
            p.sweep([(x0,-.035,z0),(x0+lean*.31,h*.60,z0+.026),(x0+lean,h,z0+.045)],
                    [.008,.009,.006],"VerdeEnea",segments=5)
            center=(x0+lean,h-.012,z0+.045)
            p.lathe([(.009,-.14),(.025,-.135),(.028,-.09),(.025,.03),(.015,.041)],
                    "CabezaJunco",center=center,segments=8)
            p.lathe([(.009,.03),(.006,.082),(.002,.095)],"FiloDeEnea",center=center,segments=5)

def ribera():
    # La escala de las recetas antiguas se contrasta con el diámetro de los nenúfares.
    def a_medida(crear, nombre, escala, semilla, **opciones):
        p = piece(nombre)
        p.push(scale=escala)
        crear(nombre, semilla, destino=p, **opciones)
        p.pop()
    for i,sufijo in enumerate(("A","B")):
        eneas("Enea_"+sufijo,121+i,i==1)
        a_medida(nenufares,"Loto_"+sufijo,.46,142+i)
        a_medida(rodillas,"Neumatoforo_"+sufijo,.54 if i==0 else .40,185+i)
    esquisto("Pena_A", 292, [(0,0,.37,.32,.49),(-.22,-.15,.19,.16,.23),(.30,.02,.16,.22,.28)])
    esquisto("Pena_B", 304, [(-.32,0,.39,.28,.46),(.13,.11,.38,.25,.58),(.42,-.04,.28,.24,.32),
                                (-.14,-.19,.22,.18,.20),(.28,-.26,.15,.14,.15)])
    lirios("Iris_De_Agua")
    p=piece("Saltito_Espuma")
    azar=random.Random(2026)
    for i in range(25):
        x=azar.uniform(-.62,.62)
        z=azar.uniform(-.08,.05)
        fondo=azar.uniform(.12,.23)
        tubo(p,[(x,-.005,z+.16),(x+.004,.013,z+.03),(x+.01,-.052,z-.06),(x+.018,-fondo,z-.12)],
             [.003,.013,.011,.002],"EspumaPantano",pasos=3,segmentos=4)
    for i in range(17):
        x=azar.uniform(-.64,.64)
        z=azar.uniform(-.18,-.09)
        elipsoide(p,(x,-.17,z),(.052,.014,.026),"EspumaPantano",subdiv=1)

carpinteria()
candil("Lintel_Del_Paso",True)
candil("Candil_De_Orilla",False)
bobina()
ribera()
termina("PantanoEmbarcadero",fondo=(.12,.24,.28))
