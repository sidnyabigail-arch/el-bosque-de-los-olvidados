"""Arbolado de Cumbres medido en la v3. Todas las ramas de cada árbol forman una pieza 3D independiente."""
import math
import random

from kit_formas import MATERIALS, Vector, elipsoide, piece, tubo

# En la v3 las ramas a contraluz son verde petróleo, los brotes de delante oliva
# y los grupos de hojas del caducifolio pasan de naranja tostado a azafrán.
PIGMENTOS = {
    "CumAciculaHondon": "405462", "CumAciculaFria": "586c78", "CumAciculaPino": "747f75",
    "CumAciculaSalvia": "8c916e", "CumAciculaOliva": "b0a774", "CumBroteDeSol": "d1b87b",
    "CumTroncoFalda": "765241", "CumTroncoSiena": "906348", "CumTroncoCanela": "a98059",
    "CumBroteDePrimavera": "e2c66c", "CumAciculaDeLuz": "c3ad65",
    "CumHojaDeCobre": "ac682e", "CumHojaDeMiel": "cc8933", "CumHojaDeOtono": "eaa444",
    "CumHojaDeAmbar": "f6bd4b", "CumHojaNueva": "f8cf67",
}
UP = Vector((0, 1, 0))


def pigmentos():
    def lineal(hexadecimal):
        canal = int(hexadecimal, 16) / 255
        return canal / 12.92 if canal <= .04045 else ((canal + .055) / 1.055) ** 2.4
    for clave, rgb in PIGMENTOS.items():
        MATERIALS[clave] = tuple(lineal(rgb[i:i+2]) for i in (0, 2, 4))


def tronco(p, eje, altura, radio, semilla):
    rng = random.Random(semilla)
    costillas = 12
    nervios = [rng.uniform(.84, 1.20) for _ in range(costillas)]
    niveles = (0, .028, .084, .23, .47, .64, .79, .91, 1)
    vertices, caras, tintas = [], [], []
    for n, t in enumerate(niveles):
        base = eje(t)
        r = radio * (1.0 - .985 * t) * (1.73 if n == 0 else 1.24 if n == 1 else 1.0)
        for j in range(costillas):
            a = math.tau*j/costillas + .09*math.sin(4*t+j) + t*.30
            vertices.append(base + Vector((math.cos(a), 0, math.sin(a)))*r*nervios[j])
    for i in range(len(niveles) - 1):
        for j in range(costillas):
            a = i*costillas + j
            b = i*costillas + (j+1) % costillas
            caras.append((a, b, b+costillas, a+costillas))
            tintas.append(("CumTroncoFalda", "CumTroncoSiena", "CumTroncoSiena",
                           "CumTroncoCanela", "CumTroncoSiena", "CumTroncoFalda")[j % 6])
    caras += [tuple(reversed(range(costillas))), tuple(range(len(vertices)-costillas,len(vertices)))]
    tintas += ["CumTroncoFalda"]*2
    caras_malla = p.mesh(vertices, caras, tintas[0], smooth=True)
    for f, mat in zip(caras_malla, tintas):
        f.material_index = p.slot(mat)
    for j in range(5):
        a = math.tau*j/5 + rng.uniform(-.24,.24)
        d = Vector((math.cos(a),0,math.sin(a)))
        tubo(p, [eje(.095)+d*.24*radio,eje(.035)+d*1.03*radio,d*rng.uniform(1.8,2.45)*radio+UP*.014],
             [radio*.55,radio*.58,.009], "CumTroncoSiena" if j%3 else "CumTroncoCanela", pasos=2, segmentos=6)
    # Rastrillos de corteza: los extremos se pierden contra el fuste y quedan por debajo de la copa.
    for j in (1, 4, 8):
        a = j*math.tau/costillas
        d = Vector((math.cos(a),0,math.sin(a)))
        tubo(p, [eje(.03)+d*radio*1.12,eje(.11)+d*radio*.99,eje(.23)+d*radio*.80,eje(.34)+d*radio*.62],
             [radio*.11,radio*.067,radio*.032,.004],"CumTroncoFalda", pasos=2,segmentos=4)


def abanico(p, inicio, direccion, largo, semiancho, caida, mat, sombra, luz, rng, dedos=4):
    """Una rama tupida. Las acículas forman lóbulos vencidos y redondos con pecho, lomo y reverso."""
    d = direccion.normalized()
    lado = Vector((-d.z,0,d.x))
    # Un abanico tiene un arranque estrecho y un borde amplio con puntas romas. La luz
    # recorre los nudillos de las acículas; debajo se conserva una sola cara de sombra.
    # Este perfil ahorra las dos retículas idénticas que antes tapaban el interior de la rama.
    sil=[(.02,-.03,.03),(.31,-.42,.06),(.63,-.87,.06),(.77,-1.,.01)]
    fase=rng.uniform(-.09,.09)
    for j in range(dedos*5+1):
        v=j/(dedos*5); ancho=2*v-1
        dedo=abs(math.sin(math.pi*dedos*v))**.67
        avance=.865+.08*(1-ancho*ancho)+.15*dedo+.026*math.sin(3*v+fase)
        panza=.055*(1-ancho*ancho)
        sil.append((avance,ancho,panza-.18*dedo))
    sil += [(.77,.99,.01),(.61,.87,.06),(.31,.42,.06),(.02,.03,.03)]
    vert=[]
    for u,v,desnivel in sil:
        vert.append(inicio + d*(largo*u) + lado*(largo*semiancho*v) + UP*(largo*(.06-caida*u**1.46+desnivel)))
    count=len(sil)
    vert += [inicio+d*(largo*.42)+UP*largo*.19,inicio+d*(largo*.68)+UP*largo*(.095-caida*.57),
             inicio+d*(largo*.49)-UP*largo*(.12+caida*.35)]
    pecho=count; hombro=count+1; inferior=count+2
    caras=[]; tintas=[]
    for j in range(count):
        sig=(j+1)%count
        borde=3<=j<count-4
        caras.append((j,sig,hombro if borde else pecho))
        # El arranque azul de cada verticilo queda a la sombra de su vecino. El extremo
        # del penacho aporta oliva y sol en manchas cortas, separadas por el verde de la rama.
        if not borde:
            tintas.append(sombra)
        else:
            dedo=(j-3)//5
            tintas.append(luz if dedo==dedos-1 or (dedo==0 and (j-3)%5 in (2,3)) else mat)
        caras.append((sig,j,inferior));tintas.append(sombra)
    caras.extend([(3,hombro,pecho),(count-4,pecho,hombro)]); tintas.extend([mat,mat])
    ff=p.mesh(vert,caras,mat,smooth=True,normal_center=inicio + d*largo*.34-UP*largo*.27,normal_up=.33)
    for f,tinta in zip(ff,tintas):
        f.material_index=p.slot(tinta)



def penacho(p,pie,dir,largo,radio,grosor,base,clara,rng):
    """Ramilla lateral con lanza central y tres acículas agrupadas, con reverso y punta roma."""
    lado=Vector((-dir.z,0,dir.x))
    # El perfil alabeado permite leer tres dedos incluso mirando la rama de canto.
    borde=((-0.02,0),(.13,-.48),(.30,-.80),(.49,-.90),(.59,-.80),(.55,-.62),
           (.68,-.64),(.83,-.55),(.90,-.40),(.87,-.30),(.81,-.29),
           (.95,-.18),(1.01,-.05),(1.02,.08),(.98,.17),(.86,.26),
           (.88,.41),(.84,.50),(.74,.57),(.64,.55),(.59,.52),
           (.60,.67),(.52,.78),(.42,.78),(.26,.63),(.10,.35))
    semilla=rng.uniform(-.07,.07)
    vertices=[]
    for u,v in borde:
        altura=largo*(-.10*u-.24*u*u+.022*math.cos(9*v)*u)
        vertices.append(pie+dir*(largo*u)+lado*(v*radio+semilla*u*largo)+UP*altura)
    n=len(borde)
    vertices += [pie+dir*largo*.46+UP*(grosor*.74-largo*.104),
                 pie+dir*largo*.46-UP*(grosor*.65+largo*.104)]
    caras=[(i,(i+1)%n,n) for i in range(n)]+[(n+1,(i+1)%n,i) for i in range(n)]
    ff=p.mesh(vertices,caras,base,smooth=True,normal_center=pie+dir*largo*.13-UP*grosor*1.7,normal_up=.26)
    # Una pincelada corta hacia la punta, visible de arriba y de lado.
    for i in range(8,15):
        ff[i].material_index=p.slot(clara)


def pino_alpino(nombre, altura, ancho, fondo, semilla, niveles):
    pigmentos()
    rng=random.Random(semilla)
    joven=nombre.endswith("Joven")
    viento=nombre.endswith("Abanderado")
    p=piece(nombre)

    def eje(t):
        flex = (.19*t**1.44 if viento else .024*math.sin(4.2*t))*ancho
        return Vector((flex,altura*t,fondo*(.016*math.sin(t*5)+(.028*t*t if viento else 0))))
    radio=ancho*(.062 if joven else .056)
    tronco(p,eje,altura,radio,semilla)
    # El tronco visible que muestra la v3 es continuo bajo la falda más ancha.
    # Los tres pisos de Joven, más separados, permiten ver la rama superior entera.
    bajo=.48 if joven else .405
    for n in range(niveles):
        f=n/(niveles-1)
        t=bajo+(.946-bajo)*f
        extension=ancho*.476*(1-.79*f**1.12)
        brazos=(6 if n<2 else 5 if f<.72 else 4) if not joven else (5 if n<2 else 4)
        if viento and n==0: brazos=5
        elipsoide(p,tuple(eje(t-.018)),(extension*.37,extension*.24,extension*.34),
                  "CumAciculaFria",semilla=semilla+n,relieve=.055,subdiv=2,liso=True)
        for k in range(brazos):
            a=(k+.13)*math.tau/brazos + n*2.24 + rng.uniform(-.095,.095)
            direccion=Vector((math.cos(a),0,math.sin(a)))
            rama=direccion + (Vector((.39,0,.09)) if viento else Vector((0,0,0)))
            rama.normalize()
            l=extension*rng.uniform(.91,1.055)*(1-(1-fondo/ancho)*abs(rama.z))
            if viento: l*=1.02+.26*math.cos(a)
            pie=eje(t+rng.uniform(-.013,.013))
            # El eje se distingue de perfil por debajo del follaje; el bulto foliar lo envuelve en el resto.
            tubo(p,[pie,pie+rama*l*.32+UP*l*.028,pie+rama*l*.72-UP*l*.17],
                 [max(.019,l*.045),max(.010,l*.031),.009],"CumTroncoFalda",pasos=2,segmentos=5)
            luz_rama=.82*math.cos(a+1.03)+.70*f+(.41 if joven else .035)+rng.uniform(-.25,.25)
            if luz_rama<-.30:
                tono,sombra,sol="CumAciculaFria","CumAciculaHondon","CumAciculaPino"
            elif luz_rama<.57:
                tono,sombra,sol="CumAciculaPino","CumAciculaFria","CumAciculaSalvia"
            else:
                tono,sombra,sol="CumAciculaSalvia","CumAciculaPino","CumAciculaOliva"
            if n==niveles-1 or (joven and n>=niveles-2):
                tono,sombra,sol="CumAciculaOliva","CumAciculaPino","CumBroteDeSol"
            if joven and luz_rama>.54:
                tono,sombra,sol="CumAciculaDeLuz","CumAciculaPino","CumBroteDePrimavera"
            abanico(p,pie,rama,l,rng.uniform(.48,.57),rng.uniform(.22,.30),tono,sombra,sol,rng,
                    dedos=2 if n>niveles-3 else 3)
            lateral=Vector((-rama.z,0,rama.x))
            for lado in (-1,1):
                for j in range(1 if n<niveles-2 else 0):
                    base=.29+.29*j+rng.uniform(-.022,.022)
                    vec=(rama+lado*lateral*(1.02-.28*j)).normalized()
                    arranque=pie+rama*(base*l)+lateral*(.063+.10*j)*l*lado
                    arranque.y+=l*(.075-.095*j)
                    vuelo=l*(.50-.095*j)*rng.uniform(.92,1.04)
                    pigmento=tono if (k+n+j)%4 else sol
                    penacho(p,arranque,vec,vuelo,vuelo*(.36 if j==0 else .33),l*.045,pigmento,sol,rng)
    # El líder acaba en verticilos pequeños y unidos, sin antena desnuda por encima de la copa.
    for n,t in enumerate((.859,.903,.938,.964,.984)):
        punta=eje(t)
        for k in range(3):
            a=k*math.tau/3+n*1.33
            tono="CumAciculaOliva" if n<3 else "CumBroteDeSol"
            abanico(p,punta,Vector((math.cos(a),0,math.sin(a))),altura*(.068-.012*n),.63,
                    .48,tono,"CumAciculaSalvia","CumBroteDeSol",rng,2)
    tubo(p,[eje(.966),eje(1)],[.018*altura,.004],"CumBroteDeSol",pasos=1,segmentos=6)
    return p


def folio(p,centro,frente,largo,ancho,mat,normal_luz):
    """Hoja trilobulada de bordes redondos y nervio levantado, como la silueta del recorte."""
    arriba=Vector((0,1,0))
    izq=frente.cross(arriba).normalized()
    arriba=izq.cross(frente).normalized()
    giro=.22
    ascenso=(arriba*.91+frente*giro).normalized()
    contorno=((0,0),(-.34,.14),(-.59,.28),(-.64,.40),(-.53,.51),(-.28,.48),
              (-.49,.68),(-.45,.77),(-.31,.81),(-.18,.72),(-.14,.90),
              (-.06,1),(.08,1.02),(.16,.91),(.17,.73),(.33,.80),(.47,.73),(.44,.60),
              (.29,.49),(.53,.54),(.64,.46),(.59,.32),(.32,.17))
    vertices=[centro+izq*(x*ancho)+ascenso*(y*largo)+frente*((1-abs(x))*math.sin(y*2.7)*largo*.085)
              for x,y in contorno]
    n=len(vertices)
    vertices.append(centro+ascenso*largo*.53+frente*largo*.105)
    caras=[(j,(j+1)%n,n) for j in range(n)]
    # El traductor de materiales desactiva el culling de 'Hoja', también se ven desde el interior del dosel.
    p.mesh(vertices,caras,mat,smooth=True,normal_center=normal_luz,normal_up=.73)


def aliso_dorado():
    pigmentos()
    p=piece("Arbol_Dorado")
    rng=random.Random(959)
    def eje(t):
        return Vector((.11*math.sin(t*5.2)-.15*t,2.89*t,.04*math.sin(4*t)))
    tronco(p,eje,2.89,.127,810)
    # Tres horquetas primarias, ramas en Y. Mantienen huecos de luz entre la copa central y las copas laterales.
    for j in range(9):
        a=j*2.40+.32
        r=Vector((math.cos(a),0,math.sin(a)))
        s=Vector((-r.z,0,r.x))
        b=eje(.28+.063*j)
        vuelo=.76-.029*j if j<6 else .53-(j-6)*.14
        c=b+r*vuelo*.34+UP*.24
        fin=b+r*vuelo+UP*(.66 if j<6 else .43)
        tubo(p,[b,c,fin],[.063-.003*j,.046,.013],"CumTroncoSiena",pasos=3,segmentos=6)
        for k in range(2):
            dato=fin if k==0 else c+s*(.21 if j%2 else -.21)+UP*.31
            if k:
                tubo(p,[c,c.lerp(dato,.61)+r*.04,dato],[.035,.023,.009],
                     "CumTroncoFalda",pasos=2,segmentos=5)
            rad=.25+.068*rng.random()
            elipsoide(p,tuple(dato),(rad,rad*.77,rad*.88),"CumHojaDeMiel" if j>4 else "CumHojaDeCobre",
                      semilla=31*j+7*k,subdiv=2,relieve=.125,liso=True)
            for n in range(19):
                ang=n*2.399+rng.uniform(-.20,.20)
                lat=(n+.5)/19*1.84-.72
                horiz=math.sqrt(max(.06,1-lat*lat))
                normal=Vector((math.cos(ang)*horiz,lat,math.sin(ang)*horiz)).normalized()
                ancla=dato+Vector((normal.x*rad,normal.y*rad*.76,normal.z*rad*.90))*.86
                frente=(normal+Vector((.007,.04,.006))).normalized()
                luz=lat+.38*math.cos(ang)+rng.uniform(-.17,.17)
                mat="CumHojaDeOtono" if luz<.26 else "CumHojaDeAmbar" if luz<.94 else "CumHojaNueva"
                if luz<-.25: mat="CumHojaDeMiel"
                largo=rng.uniform(.20,.28)
                folio(p,ancla-UP*.044,frente,largo,rng.uniform(.70,1.03)*largo,mat,dato-UP*rad*.57)
    return p
