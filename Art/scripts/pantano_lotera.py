"""Hojas flotantes y tres fases de floración del Pantano del Olvido.

Cada malla se instancia por su cuenta en los apoyos medidos de lotera-medida.csv.
El origen está sobre el agua. Las marcas de color siguen los pliegues del limbo.
"""
import math
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_formas import MATERIALS, elipsoide, lamina, piece, termina, tubo

TAU = math.tau
TONOS = {
    'NenufarPantano': '9ba878', 'NenufarMostaza': 'a79b60', 'NenufarNervio': 'c8c490',
    'NenufarSumergido': '686744',
    'NenufarMalva': '786674', 'LotoPantano': 'd789b3', 'LotoClaro': 'f6c6d9',
    'LotoCentro': 'efb75f',
}


def lineal(s):
    valores=[((int(s[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)]
    # La luz de estudio de ambos comparadores cae de lado. El material conserva el tono
    # del pigmento medido, con el valor que necesita el modelo mate bajo esa luz.
    ganancia=min(2.65,.99/max(valores))
    return tuple(c*ganancia for c in valores)


MATERIALS.update({k: lineal(v) for k, v in TONOS.items()})


def paño(p, puntos, material, foco=(0,-.4,0)):
    lamina(p,puntos,[list(range(len(puntos)))],material,foco,normal_up=.7)


def hoja(nombre, rx, rz, abertura, tonalidad, semilla, hundida=False):
    p = piece(nombre)
    azar = random.Random(semilla)
    fase = azar.uniform(0, TAU)
    centro_x, centro_z = -.065*rx, -.15*rz
    laminas = 36

    def superficie(t, r, relieve=0.):
        # Las orillas que convergen en el pecíolo dejan una brecha real entre ambos brazos.
        a = t*(TAU-abertura) + abertura*.5 + .15
        borde = 1 + .033*math.sin(3*a+fase) + .023*math.cos(8*a-fase) + .016*math.sin(15*a+fase)
        if hundida:
            for desgarron, prof, anchura in ((.16,.20,.028),(.39,.27,.039),(.48,.11,.023),(.8,.31,.04)):
                borde-=prof*math.exp(-((t-desgarron)/anchura)**2)
        orilla = .0015 + .0025*math.sin(4*a+fase) + .002*math.cos(9*a+fase)
        orilla += .007*math.exp(-(((t-.76)%1-.5)/.055)**2)
        base = .000 if hundida else .0038
        x = centro_x + r*rx*borde*math.cos(a)
        z = centro_z + r*rz*borde*math.sin(a)
        y = base + .0035*r + orilla*r**3 + relieve
        return (x, y, z)

    # La hoja lleva una vuelta inferior visible entre la cara plana y el agua.
    for i in range(laminas):
        ta, tb = i/laminas, (i+1)/laminas
        for ra, rb in ((.009,.33),(.33,.67),(.67,.88),(.88,1.0)):
            color = tonalidad
            if not hundida and .67 <= ra and (i+semilla)%29 in (5,6):
                color = 'NenufarMostaza'
            paño(p,[superficie(ta,ra), superficie(ta,rb), superficie(tb,rb), superficie(tb,ra)],color)
        p.card([superficie(ta,1), superficie(tb,1), superficie(tb,1,-.004), superficie(ta,1,-.004)],
               'NenufarSumergido' if hundida else 'NenufarMostaza')
    for t in (0,1):
        p.card([superficie(t,.03), superficie(t,1), superficie(t,1,-.004), superficie(t,.03,-.003)],'NenufarMalva')
    # Un par de trazos rotos por nervadura, del mismo pigmento apagado que el canto.
    for j in (2,5,9,13,18,23,27,31,34):
        t = j/laminas
        longitud = azar.uniform(.31,.72)
        for ra,rb,ancho in ((.06,.27,.009),(.30,longitud,.0035)):
            paño(p,[superficie(t,ra,.0012),superficie(t+ancho,ra+.027,.0012),
                    superficie(t+.014,rb,.0012),superficie(t+.010,rb-.012,.0012)],
                 'NenufarMostaza' if hundida else 'NenufarNervio')

    def mancha(t, r, ang, radial, color):
        contorno = [(-.93,-.17),(-.36,-.82),(.32,-.95),(.71,-.67),(1.02,-.25),
                    (.79,.23),(.22,.80),(-.43,1.),(-.84,.45)]
        paño(p,[superficie(t+ang*u,r+radial*v,.0017) for u,v in contorno],color)
    for j in range(11 if nombre=='Hoja_Moteada' else (6 if hundida else 4)):
        t = azar.uniform(.12,.88)
        r = azar.uniform(.24,.84)
        mancha(t,r,azar.uniform(.011,.027),azar.uniform(.035,.11),
               'NenufarMostaza' if j%4 else 'NenufarMalva')
    mancha(.52,.16,.168,.141,'NenufarMalva')
    mancha(.56,.18,.045,.048,'NenufarMostaza')
    if hundida:
        # Borde comido con un lavado violeta que ocupa parte de la lámina. En el grupo
        # inferior real este lado permanece entre 35 y 50 niveles más oscuro que las hojas secas.
        for t,r,dt,dr in ((.27,.5,.095,.17),(.37,.53,.04,.16),(.71,.74,.045,.11)):
            mancha(t,r,dt,dr,'NenufarMalva')
    # Dos brillos de agua y una muesca pequeña de pigmento en la punta elevada.
    for t in (.14,.39,.68,.91):
        if hundida and t>.4:
            continue
        mancha(t,.91,.009,.014,'NenufarMostaza' if hundida else 'NenufarNervio')
    # El borde alcanzado por el cielo dibuja dos luces rotas; el centro sigue mate.
    for ini, fin in ((.16,.24),(.43,.48),(.68,.72)):
        if hundida and ini>.30:
            continue
        ts=[ini+(fin-ini)*i/5 for i in range(6)]
        for j,(a,b) in enumerate(zip(ts,ts[1:])):
            r=.979-.018*math.sin(math.pi*j/5)
            paño(p,[superficie(a,r,.0018),superficie(b,r,.0018),
                    superficie(b,.991,.0018),superficie(a,.991,.0018)],
                 'NenufarMostaza' if hundida else 'NenufarNervio')


def petalo(p, direccion, alcance, alzada, ancho, base, color, capa, azar):
    """Limbo con quilla hundida, pabellón curvo y media punta clara descentrada."""
    t0 = azar.uniform(-.12,.12)
    desvio = azar.uniform(-.12,.12)
    borde = azar.uniform(.89,1.10)
    def vert(t, u, plus=0):
        a = direccion + desvio*math.sin(math.pi*t) + .09*u*t
        distancia = base + alcance*(.78*t+.22*t*t)
        lado = ancho*(.024 + math.sin(math.pi*t**.89)**.81) * u
        y = .033 + alzada*(.53*math.sin(t*1.45)+.46*t*t)
        y += alzada*.17*u*u*math.sin(math.pi*t) + plus
        return (distancia*math.cos(a)-lado*math.sin(a),
                y+(borde-1)*alzada*math.sin(math.pi*t),
                distancia*math.sin(a)+lado*math.cos(a))
    filas=(0.,.22,.46,.68,.84,1.)
    columnas=(-1.,-.42,0.,.42,1.)
    for j in range(len(filas)-1):
        for i in range(len(columnas)-1):
            a,b=filas[j:j+2];u,v=columnas[i:i+2]
            mat = color
            if capa==0 and j>=3 and i==1 and t0>.012:
                mat='LotoClaro'
            paño(p,[vert(a,u),vert(a,v),vert(b,v),vert(b,u)],mat,(0,-.31,0))
    if capa!=0 and color=='LotoClaro':
        paño(p,[vert(.24,-.34,.001),vert(.36,-.46,.001),vert(.72,-.22,.001),
                vert(.82,-.14,.001),vert(.65,-.19,.001)],'LotoPantano',(0,-.31,0))


def flor(nombre, abierta, semilla):
    p = piece(nombre)
    azar = random.Random(semilla)
    p.push(0,-(.023 if abierta else .034),0)
    tubo(p,[(.002,.000,.002),(-.002,.016,.002),(0,.033,0)],[.006,.006,.009],'NenufarPantano',2,6)
    # Sépalos oscuros protegen parte de la silueta inferior en las tres fases.
    if abierta:
        n, radio, alto = 10,.097,.058
    else:
        n, radio, alto = 8,.068,.065
    for j in range(4):
        ang=TAU*j/4+.24
        petalo(p,ang,radio*.43,alto*.30,.009,.004,'NenufarMalva',-1,azar)
    for k, total, radio_c, alto_c, ancho, color in (
        (0,n,radio,alto,.026,'LotoPantano'),
        (1,n-2,radio*.72,alto*1.23,.022,'LotoClaro'),
        (2,n-5,radio*.43,alto*(1.52 if abierta else 1.25),.014,'LotoClaro')):
        for j in range(total):
            a=TAU*(j+k*.42)/total+azar.uniform(-.072,.072)
            petalo(p,a,radio_c*azar.uniform(.84,1.09),alto_c*azar.uniform(.81,1.07),
                   ancho*azar.uniform(.84,1.12),.006,color,k,azar)
    altura=.099 if abierta else .084
    elipsoide(p,(0,altura,0),(.025,.012,.023),'LotoCentro',subdiv=2)
    for j in range(10):
        a=j*TAU/10
        x=.026*math.cos(a); z=.025*math.sin(a)
        tubo(p,[(x*.48,altura-.02,z*.48),(x,altura+.003,z)],[.0026,.002],'LotoCentro',1,5)
        elipsoide(p,(x,altura+.004,z),(.0035,.004,.0035),'LotoCentro',subdiv=1)
    p.pop()


def capullo():
    p=piece('Loto_Capullo')
    p.push(0,-.024,0)
    tubo(p,[(-.008,-.005,.003),(-.004,.006,.002),(0,.031,0)],[.0045,.005,.008],'NenufarPantano',2,6)
    azar=random.Random(482)
    # La forma elipsoidal apuntada se cierra arriba. Cada pétalo cubre parcialmente al anterior.
    for corona, n, alto, maxradio, mat in ((0,5,.024,.020,'NenufarMalva'),
                                            (1,6,.059,.028,'LotoPantano'),
                                            (2,4,.065,.017,'LotoClaro')):
        for j in range(n):
            a=TAU*(j+corona*.33)/n
            base=.021 + .003*corona
            fase=azar.uniform(-.09,.09)
            def v(t,k):
                rad=maxradio*(.16+math.sin(math.pi*(.05+.88*t)))*(.97+.04*k)
                lado=TAU/n *.64*math.sin(math.pi*t)**.56*k
                ang=a+lado+.20*t+fase
                return (rad*math.cos(ang)+.010*t,base+t*alto,rad*math.sin(ang))
            for t0,t1 in ((0,.25),(.25,.57),(.57,.81),(.81,1)):
                for k in (-1,0):
                    paño(p,[v(t0,k),v(t0,k+1),v(t1,k+1),v(t1,k)],mat,(0,-.26,0))
    p.pop()


def construir():
    hoja('Hoja_Grande',.137,.133,.14,'NenufarPantano',51)
    hoja('Hoja_Moteada',.120,.118,.16,'NenufarPantano',223)
    hoja('Hoja_Chica',.081,.081,.20,'NenufarMostaza',2012)
    hoja('Hoja_Hundida',.119,.109,.45,'NenufarSumergido',438,True)
    flor('Loto_Abierto',True,3491)
    flor('Loto_Copa',False,1953)
    capullo()
    termina('Lotera del pantano',fondo=(.095,.18,.23))


if __name__=='__main__':
    construir()
