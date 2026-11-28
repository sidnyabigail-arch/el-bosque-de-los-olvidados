"""Coronaciones y sotobosque de C11. La hiedra sale del borde de la piedra hacia −Z.
El herbazal blanco mide 0,91 × 0,47 m. Las hojas nacen de nodos del tallo.
"""
import math
import random
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit_formas import MATERIALS, Vector, piece, tubo, lamina, musgo, termina

PALETA={'HiedraSombra':(64,77,75),'HiedraVerde':(101,118,90),'HiedraLuz':(153,155,107),
        'HojaFria':(93,130,122),'TalloUmbria':(85,99,82),'MusgoFrio':(110,121,87),
        'MusgoViejo':(128,128,93),'PetaloDeCueva':(217,219,228),'NervioLila':(171,159,191),
        'PolenMemoria':(229,205,142)}
def linear(x):
    v=x/255
    return v/12.92 if v<.04045 else ((v+.055)/1.055)**2.4
MATERIALS.update({k:tuple(linear(x) for x in rgb) for k,rgb in PALETA.items()})
UP=Vector((0,1,0))

def leaf(p,stem,aim,width,color,ivy=False):
    forward=Vector(aim)
    lateral=forward.cross(Vector((.02,-.15,1)))
    if lateral.length<.001:lateral=Vector((1,0,0))
    lateral.normalize()
    c=Vector(stem)
    if ivy:
        points=[(.00,-.20),(.15,-.72),(.30,-1),(.39,-.59),(.62,-.78),
                (1,0),(.62,.74),(.38,.57),(.29,1),(.15,.75),(.00,.20)]
    else:
        points=[(0,0),(.23,-.56),(.56,-1),(.88,-.33),(1,0),(.74,.72),(.32,.82)]
    vertices=[tuple(c+forward*t+lateral*s*width*.5) for t,s in points]
    mid=len(vertices);vertices.append(tuple(c+forward*.44+Vector((0,.012,-.016))))
    lamina(p,vertices,[[j,(j+1)%mid,mid] for j in range(mid)],color,tuple(c-UP*.4))
    if ivy and width>.13:
        line=[tuple(c+forward*.08),vertices[mid],tuple(c+forward*.86+Vector((0,.005,-.009)))]
        tubo(p,line,[.004,.004,.001],'HiedraLuz',pasos=1,segmentos=3)

def joint_ivy():
    p=piece('Hiedra_De_Cornisa')
    rng=random.Random(117)
    for i in range(5):
        x=rng.uniform(-.52,.51)
        musgo(p,(x,.009,rng.uniform(-.06,.09)),(.30,.034,.13),i+12,fleco=3,largo=.11,
              mat='MusgoFrio' if i%2 else 'MusgoViejo')
    for n,length in enumerate((.63,.33,.80,.46)):
        x=-.52+n*.33
        stem=[(x+.03*math.sin(7*t+n),.045-length*t,-.06-.13*min(t*3,1)+.025*math.cos(t*9+n))
              for t in [j/6 for j in range(7)]]
        tubo(p,stem,[.013,.010,.006,.002],'TalloUmbria',pasos=2,segmentos=4)
        for j in range(1,11):
            t=j/11;u=t*(len(stem)-1);idx=int(u);a=Vector(stem[idx]).lerp(Vector(stem[idx+1]),u-idx)
            sign=-1 if (j+n)%2 else 1
            end=a+Vector((sign*(.045+.025*(1-t)),.016,-.028)); direction=Vector((sign*.115,-.045-rng.random()*.06,-.017))
            tubo(p,[a,end],[.005,.002],'TalloUmbria',pasos=1,segmentos=3)
            leaf(p,end,direction*(1.07-.41*t),.13-.055*t,rng.choice(['HiedraVerde','HiedraLuz','HiedraSombra']),True)

def musgo_de_las_juntas():
    """Cojines en dos juntas de pavimento, bajos y con tréboles de tres folíolos."""
    p=piece('Musgo_De_Las_Juntas')
    rng=random.Random(756)
    ramos=[
        [(-.397,-.069),(-.313,-.035),(-.213,-.046),(-.098,-.012),(.012,.001),(.116,-.025),(.248,.015),(.397,.031)],
        [(-.222,-.036),(-.177,-.086),(-.132,-.124),(-.106,-.18)],
        [(.029,.002),(.053,.050),(.095,.104),(.154,.177)],
    ]
    cojines=[]
    for rama,guia in enumerate(ramos):
        for k,(a,b) in enumerate(zip(guia,guia[1:])):
            conteo=4 if rama==0 else 2
            for i in range(conteo):
                t=(i+.5)/conteo
                x=a[0]+(b[0]-a[0])*t;z=a[1]+(b[1]-a[1])*t
                nudo=math.sin(math.pi*(k+t)/(len(guia)-1))
                w=rng.uniform(.021,.037)*(.52+.63*nudo)*(.73 if rama else 1)
                l=w*rng.uniform(1.25,1.68);h=w*rng.uniform(.44,.78)
                direccion=math.atan2(b[1]-a[1],b[0]-a[0])+rng.uniform(-.31,.31)
                co,si=math.cos(direccion),math.sin(direccion)
                def punto(u,y,v):
                    return (x+u*co-v*si,y,z+u*si+v*co)
                borde=[];hombro=[];dorso=[]
                for j in range(9):
                    ang=math.tau*(j+rng.uniform(-.11,.11))/9;radio=rng.uniform(.78,1.12)
                    u=math.cos(ang)*l*radio;v=math.sin(ang)*w*radio
                    borde.append(punto(u,.001,v));hombro.append(punto(u*.88,h*.65,v*.88))
                    dorso.append(punto(u*.47,h*rng.uniform(.85,1.1),v*.47))
                verts=borde+hombro+dorso+[punto(0,h*1.11,0)]
                caras=[tuple(range(8,-1,-1))]
                for j in range(9):
                    k2=(j+1)%9
                    caras.extend(((j,k2,k2+9,j+9),(j+9,k2+9,k2+18,j+18),(j+18,k2+18,27)))
                p.mesh(verts,caras,rng.choice(('MusgoFrio','MusgoViejo','MusgoViejo','HiedraSombra')))
                cojines.append((x,z,h))
    for i,(x,z,h) in enumerate(cojines):
        if i%3!=1:continue
        ang=rng.uniform(0,math.tau);altura=rng.uniform(.045,.076)
        base=Vector((x,h*.78,z));pico=Vector((x+.014*math.cos(ang),altura,z+.014*math.sin(ang)))
        tubo(p,[base,(base+pico)*.5+Vector((.004,0,-.004)),pico],
             [.0028,.0025,.0018],'TalloUmbria',pasos=1,segmentos=4)
        for j in range(3):
            t=ang+j*math.tau/3;longitud=rng.uniform(.015,.030)
            u=Vector((math.cos(t),0,math.sin(t)))*longitud
            v=Vector((-math.sin(t),0,math.cos(t)))*longitud*.62
            # Las dos mitades redondeadas abrazan un pequeño entrante apical.
            traza=[(0,0),(.40,-.72),(.76,-1),(.98,-.69),(1.0,-.27),(.87,0),
                   (1,.27),(.98,.69),(.76,1),(.40,.72)]
            trazados=[pico+u*a+v*b+UP*(.005*a+.004*abs(b)) for a,b in traza]
            trazados.append(pico+u*.55+UP*.001)
            lamina(p,trazados,[(j,(j+1)%10,10) for j in range(10)],
                   rng.choice(('HiedraVerde','MusgoViejo','HiedraLuz')),pico-UP*.080)


def hoja_de_ribera(p,base,destino,ancho,mat,marcas=False):
    eje=Vector(destino)-base
    lado=eje.cross(UP).normalized()
    nudo=base+eje*.48+UP*.018
    perfil=[(0,0),(.19,-.44),(.46,-1),(.70,-.79),(.90,-.36),(1,0),
            (.83,.53),(.57,.97),(.35,.86),(.14,.35)]
    puntos=[base+eje*t+lado*ancho*w+UP*(.014*abs(w)-.005*t) for t,w in perfil]
    perfil_plegado(p,puntos,nudo,.004,mat)
    if marcas:
        tubo(p,[base+eje*.06+UP*.004,nudo+UP*.004,base+eje*.84+UP*.005],
             [.003,.002,.0005],'HiedraLuz',pasos=1,segmentos=4)


def perfil_plegado(p,canto,centro,espesor,mat):
    """Haz, envés y un canto fino. Un pétalo asomado es visible por debajo."""
    n=len(canto);frente=canto+[centro]
    reverso=[v-UP*espesor for v in frente];caras=[]
    for j in range(n):
        k=(j+1)%n
        caras.extend(((j,k,n),(j+n+1,2*n+1,k+n+1),(j,j+n+1,k+n+1,k)))
    p.mesh(frente+reverso,caras,mat)


def flor_blanca(p,c,radio,angulo,n,semilla):
    rng=random.Random(semilla)
    direc=Vector((math.cos(angulo)*.46,1,math.sin(angulo)*.46)).normalized()
    u=Vector((-math.sin(angulo),0,math.cos(angulo)));v=direc.cross(u).normalized()
    for j in range(n):
        a=angulo+j*math.tau/n+rng.uniform(-.07,.07)
        eje=u*math.cos(a)+v*math.sin(a);lado=u*(-math.sin(a))+v*math.cos(a)
        largo=radio*rng.uniform(.87,1.05);ancho=largo*rng.uniform(.31,.43)
        traza=[(.055,0),(.22,-.67),(.49,-1),(.73,-.91),(.93,-.57),(1,-.16),
               (.94,.16),(.98,.42),(.80,.80),(.50,.95),(.28,.69)]
        caras=[c+eje*largo*q+lado*ancho*w+direc*(.015*q*q+.004*abs(w))
               for q,w in traza]
        perfil_plegado(p,caras,c+eje*largo*.47+direc*.003,.0045,'PetaloDeCueva')
        if j%2==0:
            tubo(p,[c+eje*largo*.16+direc*.004,c+eje*largo*.45+direc*.008],
                  [.0028,.0009],'NervioLila',pasos=1,segmentos=4)
    for j in range(n+2):
        a=j*math.tau/(n+2);r=radio*.12
        eje=math.cos(a)*u+math.sin(a)*v
        tubo(p,[c+eje*r*.70,c+eje*r+direc*.012],
             [.0037,.0049],'PolenMemoria',pasos=1,segmentos=5)


def floracion():
    p=piece('Mata_De_Estrellas');rng=random.Random(1129)
    bases=[]
    for cx,cz,an in ((-.085,-.038,.28),(.102,.065,2.0),(.057,-.121,4.1)):
        base=Vector((cx,.004,cz));bases.append(base)
        for j in range(6):
            a=an+j*math.tau/6+rng.uniform(-.16,.18)
            largo=rng.uniform(.13,.245);alza=rng.uniform(.068,.14)
            hoja_de_ribera(p,base,base+Vector((largo*math.cos(a),alza,largo*math.sin(a))),
                          rng.uniform(.029,.042),rng.choice(('MusgoViejo','HiedraVerde','HojaFria')),j%2==0)
    # Helechos pinnados en dos planos. Los folíolos de cada par nacen de la
    # misma fronda, siguen su caída y reducen el ancho hasta la yema.
    for k,(an,base) in enumerate(((2.68,bases[0]),(.28,bases[1]),(-.76,bases[2]))):
        eje=Vector((math.cos(an),0,math.sin(an)));lado=Vector((-eje.z,0,eje.x))
        puntas=[base+eje*.218*t+UP*(.17*math.sin(t*math.pi*.73)+.056*t) for t in [j/7 for j in range(8)]]
        tubo(p,puntas,[.006,.002],'TalloUmbria',pasos=1,segmentos=4)
        for j,nudo in enumerate(puntas[1:7]):
            largo=.077*(1-j*.115)
            for sign in (-1,1):
                punta=nudo+lado*sign*largo+eje*(largo*.50)+UP*(.025-j*.0019)
                hoja_de_ribera(p,nudo,punta,largo*.265,'HiedraVerde' if (j+k)%2 else 'MusgoViejo')
        hoja_de_ribera(p,puntas[-2],puntas[-1]+eje*.019,.014,'MusgoViejo')
    # Distintas alturas y orientaciones dejan varias estrellas claras entre
    # los ramos. La mayor mide 15 cm de diámetro en vez de una mota uniforme.
    brotes=[(0,-.274,-.025,.271,.077,1.8,5),(0,-.153,.158,.374,.082,2.15,5),
            (0,-.055,-.152,.314,.072,-1.6,4),(1,.051,.109,.406,.078,.83,5),
            (1,.248,.052,.300,.065,-.25,4),(1,.139,.174,.239,.056,.31,5),
            (2,.194,-.145,.332,.080,-1.0,5),(2,.079,-.219,.205,.055,-1.4,4)]
    for j,(raiz,x,z,h,radio,direccion,n) in enumerate(brotes):
        base=bases[raiz];c=Vector((x,h,z));nudo=base.lerp(c,.51)+Vector((.017,.026,-.014))
        tubo(p,[base,nudo,c],[.010,.007,.005],'TalloUmbria',pasos=2,segmentos=5)
        for t,sign in ((.34,-1),(.66,1)):
            salida=base.lerp(c,t)
            v=Vector((sign*.066*math.cos(direccion),.044,sign*.066*math.sin(direccion)))
            hoja_de_ribera(p,salida,salida+v,.021,'HiedraVerde')
        flor_blanca(p,c,radio,direccion,n,j+110)

joint_ivy()
floracion()
musgo_de_las_juntas()
termina(collection_name='Subbosque_Ribazos',fondo=(.09,.07,.13))
