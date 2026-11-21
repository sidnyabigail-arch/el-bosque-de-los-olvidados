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

def star(p,c,size,turn):
    c=Vector(c)
    for j in range(5):
        a=turn+j*math.tau/5
        outward=Vector((math.cos(a),.40,math.sin(a)))
        side=Vector((-math.sin(a),0,math.cos(a)))
        points=[c+outward*.004,c+outward*size*.48-side*size*.28,
                c+outward*size*1.03-side*size*.16,c+outward*size*1.10,
                c+outward*size*.84+side*size*.24,c+outward*size*.44+side*size*.27,
                c+outward*size*.60+UP*.005]
        lamina(p,[tuple(x) for x in points],[[k,(k+1)%6,6] for k in range(6)],
               'NervioLila' if j==4 else 'PetaloDeCueva',tuple(c-UP*.2))
    crown=[tuple(c+Vector((math.cos(j*math.tau/7)*size*.17,.01,math.sin(j*math.tau/7)*size*.17))) for j in range(7)]
    lamina(p,crown,[list(range(7))],'PolenMemoria',tuple(c-UP*.3))

def floracion():
    p=piece('Mata_De_Estrellas')
    rng=random.Random(1129)
    for i in range(13):
        a=rng.uniform(0,math.tau); d=rng.uniform(.02,.32);x=math.cos(a)*d;z=math.sin(a)*d*.58
        h=rng.uniform(.17,.39)*(1-.37*d/.32)
        base=Vector((x,0,z)); knot=base+Vector((rng.uniform(-.04,.05),h*.56,rng.uniform(-.05,.05)))
        end=knot+Vector((rng.uniform(-.08,.06),h*.44,rng.uniform(-.05,.05)))
        tubo(p,[base,knot,end],[.009,.006,.003],'TalloUmbria',pasos=2,segmentos=4)
        for j in range(3):
            angle=a+j*2.4; length=.13+rng.random()*.12
            leaf(p,base.lerp(knot,j*.21),Vector((length*math.cos(angle),length*.44,length*math.sin(angle))),
                 .054+rng.random()*.032,rng.choice(['HojaFria','HiedraLuz','HiedraVerde']))
        if i%4!=0:star(p,end,rng.uniform(.041,.065),a)
joint_ivy()
floracion()
termina(collection_name='Subbosque_Ribazos',fondo=(.09,.07,.13))
