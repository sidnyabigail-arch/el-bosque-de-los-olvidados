"""Dos cartas de la misma ensenada, para el atril de C07. Coordenadas del kit en mm.

Rasgos compartidos: piel recortada, esquinas vueltas, doble filete, marcas de
sonda, rosa bicolor, escala a damero, contornos grabados, cabos y arboledas.
Antes: calle empedrada, vigas, yeso, tejas de almagre, cumbreras, chimeneas.
Hoy: agua en tres valores, ondas, tejados asomados, puente, pilotes y escala.
"""
from math import cos, sin, pi, hypot
from random import Random
from sumergida_base import MATERIALS

INK = 'VentanaOscura'
SEPIA = 'MaderaAldeaOscura'
GOLD = 'LatonAldea'
PAPER = 'EsferaReloj'
WATER = 'AguaDeCarta'
SHALLOWS = 'ClarosDeCarta'

def linear(r, g, b):
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 for v in (r, g, b))

MATERIALS.update({
    PAPER: linear(238, 218, 178), WATER: linear(55, 141, 143),
    SHALLOWS: linear(120, 193, 180), 'MaderaVerdin': linear(70, 92, 96),
    'RiscoAldeaSombra': linear(45, 80, 96), 'BronceAldea': linear(160, 112, 70),
    'SendaAldea': linear(152, 130, 100), 'HierbaAldea': linear(126, 142, 74),
    'FollajeAldeaSombra': linear(40, 66, 64),
})

def face(p, contour, y, mat):
    verts = [(x, y, z) for x, z in contour]
    # El plano (x,z) se invierte en ambos ejes al pasar a Blender.
    area = sum(x*b - a*z for (x,z),(a,b) in zip(contour, contour[1:]+contour[:1]))
    if area < 0:
        verts.reverse()
    p.mesh(verts, [tuple(range(len(verts)))], mat, recalc=False)

def band(p, left, right, y, mat):
    """Una tira de puntos enfrentados, sin solapes en los codos."""
    verts = [(x,y,z) for pair in zip(left,right) for x,z in pair]
    indices = []
    for i in range(0,len(verts)-2,2):
        a, b, c, d = verts[i:i+4]
        order = (i,i+1,i+3,i+2)
        if (b[0]-a[0])*(c[2]-a[2]) < (b[2]-a[2])*(c[0]-a[0]):
            order = order[::-1]
        indices.append(order)
    p.mesh(verts,indices,mat,recalc=False)

def pen(p, path, width, y, mat=INK):
    left, right = [], []
    for i,(x,z) in enumerate(path):
        a,b = path[max(0,i-1)], path[min(len(path)-1,i+1)]
        dx,dz = b[0]-a[0], b[1]-a[1]
        r = width*.5 / max(.001,hypot(dx,dz))
        left.append((x-r*dz,z+r*dx))
        right.append((x+r*dz,z-r*dx))
    band(p,left,right,y,mat)

def oval(x,z,a,b,n=12):
    return [(x+a*cos(i*2*pi/n),z+b*sin(i*2*pi/n)) for i in range(n)]

def brick(p, x0,x1,z0,z1, bottom, top, mat):
    corners = [(x0,z0),(x1,z0),(x1,z1),(x0,z1)]
    p.mesh([(x,h,z) for h in (bottom,top) for x,z in corners],
           [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)

def parchment(p, rng):
    # Doblez de las puntas, mellas cortas y dos tintas en el canto del papel.
    outline = [(-440,-284),(-417,-312),(-357,-315),(-304,-313),(-290,-305),
               (-286,-315),(-114,-317),(-80,-313),(18,-320),(157,-316),
               (225,-312),(240,-315),(378,-312),(412,-303),(436,-280),
               (435,-198),(431,-170),(440,-85),(436,-30),(425,-20),
               (436,-17),(434,82),(439,157),(432,194),(435,272),(398,311),
               (311,316),(267,313),(240,319),(125,315),(78,320),(-88,316),
               (-205,319),(-235,313),(-320,315),(-391,311),(-431,282),
               (-435,192),(-429,144),(-437,107),(-435,30),(-428,12),
               (-436,8),(-432,-99),(-440,-184),(-434,-218)]
    rings = []
    for scale,y in [(1,0),(1,4),(.985,6.5),(.937,7)]:
        rings.append([(x*scale, y+(rng.uniform(-1,2) if 0<y<7 else 0),z*scale) for x,z in outline])
    n = len(outline)
    for i,mat in enumerate([SEPIA,'BronceAldea','LonaCrema']):
        p.mesh(rings[i]+rings[i+1],[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)],mat,recalc=False)
    p.mesh(rings[0],[tuple(reversed(range(n)))],SEPIA,recalc=False)
    p.mesh(rings[-1],[tuple(range(n))],PAPER,recalc=False)
    for w,h,width,mat,y in [(401,279,4,SEPIA,7.6),(393,271,1.8,GOLD,8)]:
        path = [(-w+18,-h),(w-16,-h),(w,-h+16),(w,h-18),(w-18,h),
                (-w+20,h),(-w,h-18),(-w,-h+18),(-w+18,-h)]
        pen(p,path,width,y,mat)
    for i in range(-15,16):
        for side in [-1,1]:
            pen(p,[(i*24,side*280),(i*24,side*(291 if i%5==0 else 286))],2,8.4,SEPIA)
    for i in range(-9,10):
        for side in [-1,1]:
            pen(p,[(side*401,i*26),(side*(412 if i%3==0 else 407),i*26)],2,8.4,SEPIA)
    # Esquina levantada con el reverso tostado.
    p.mesh([(391,8,310),(437,7,258),(406,18,277)],[(0,1,2)],'CuerdaAldea',double=True)

def compass(p):
    p.push(-328,0,207)
    for r,w,c in [(44,3,SEPIA),(38,1.8,GOLD)]:
        arc=oval(0,0,r,r,28)
        pen(p,arc+arc[:1],w,11,c)
    for i in range(8):
        p.push(yaw=45*i)
        length = 53 if i%2==0 else 30
        width = 9 if i%2==0 else 5
        face(p,[(0,0),(-width,10),(0,length)],12.2,INK)
        face(p,[(0,0),(width,10),(0,length)],12.2,'LonaRoja' if not i else GOLD)
        p.pop()
    face(p,oval(0,0,7,7),13,SEPIA)
    face(p,oval(0,0,4,4),13.5,PAPER)
    p.pop()
    for k in range(6):
        x=222+24*k
        face(p,[(x,-249),(x+24,-249),(x+24,-238),(x,-238)],10,INK if k%2==0 else GOLD)
    pen(p,[(222,-232),(366,-232)],2,10.1,SEPIA)

def shore(p, actual):
    # La misma línea de ribera queda grabada en ambas cartas.
    xs=[-381,-355,-322,-285,-250,-220,-170,-112,-68,-16,35,82,123,158,204,237,276,314,353,382]
    north=[64,82,83,100,134,127,155,189,202,188,211,235,223,210,217,231,206,190,192,163]
    south=[-188,-177,-198,-224,-215,-228,-210,-216,-191,-178,-175,-147,-162,-139,-118,-102,-84,-100,-72,-83]
    top=list(zip(xs,north))
    bottom=list(zip(xs,south))
    band(p, bottom,top,8.7, SHALLOWS if actual else 'LonaCrema')
    for side,path in [(1,top),(-1,bottom)]:
        pen(p,path,4.5,9.4,INK if actual else SEPIA)
        for i in range(2):
            offset=[(x,z+side*((i+1)*10+3*sin(j*1.24+i))) for j,(x,z) in enumerate(path[1:-1])]
            pen(p,offset,2.4 if not i else 1.5,9.6,'BronceAldea')
        for j in [2,3,7,8,9,13,16]:
            x,z=path[j]
            for k in range(3):
                pen(p,[(x+6*k,z+side*4),(x+6*k-5,z+side*11)],1.7,10,SEPIA)
    if actual:
        inner_top=[(x,z-19-10*cos(i*1.8)) for i,(x,z) in enumerate(top)]
        inner_bottom=[(x,z+19+8*sin(i*1.6)) for i,(x,z) in enumerate(bottom)]
        band(p,inner_bottom,inner_top,9.2,WATER)
        for i,(x,z) in enumerate([(-317,22),(-231,83),(-135,-129),(-42,97),(35,-118),(98,156),(202,-51),(317,41),(315,134),(-62,-75),(134,-92),(-211,-172)]):
            for j in range(2 if i%3 else 3):
                a=x+9*j
                b=z-j*12
                pen(p,[(a-23,b),(a-10,b+3),(a,b),(a+10,b+4),(a+19,b+2)],3.7,10.6,SHALLOWS if j!=1 else 'MaderaVerdin')
    else:
        # Camino con doble borde y adoquines sobre la calzada.
        path=[(-381,-119),(-291,-92),(-169,-63),(-85,-33),(-8,-7),(116,27),(242,62),(323,91),(380,100)]
        for width,y,c in [(76,9.4,SEPIA),(68,10,'CuerdaAldea'),(54,10.4,PAPER)]:
            pen(p,path,width,y,c)
        rng=Random(33)
        for x0,z0 in [(-335,-104),(-216,-73),(-79,-31),(50,10),(199,53),(325,89)]:
            p.push(x0,0,z0,yaw=-16)
            for j in range(6):
                x=(j%3-1)*22 + (j//3)*7
                z=(j//3-.5)*15+rng.uniform(-1.8,1.8)
                w=rng.uniform(6,10)
                face(p,[(x-w,z-3),(x-w+3,z-6),(x+w,z-5),(x+w-1,z+4),(x-w+1,z+4)],
                     11,'LonaCrema' if j%3 else 'CuerdaAldea')
                if j%2==0:
                    pen(p,[(x-w,z),(x-w+2,z-5),(x+w-2,z-5)],1.8,11.4,'BronceAldea')
            p.pop()

def house(p, x,z,angle,scale,seed,wet):
    p.push(x,0,z,yaw=angle,scale=scale)
    # Corresponden las mismas cumbreras tras la inundación.
    base = 12/scale
    eave = base+(3 if wet else 21)
    peak = eave+(14 if wet else 24)
    face(p,[(-61,-50),(52,-50),(66,-37),(66,36),(-57,40)],base-.25,INK)
    if not wet:
        brick(p,-52,52,-33,33,base,eave,'LonaCrema')
        for a in [-48,-5,46]:
            brick(p,a-3,a+3,-36,-32,base,eave,SEPIA)
        for a in [-29,22]:
            brick(p,a-8,a+8,-37,-34,base+3,eave-3,INK)
            brick(p,a-5,a+5,-38,-37,base+5,eave-5,GOLD)
    for s in [-1,1]:
        roof=[(-60,eave,s*43),(60,eave,s*43),(60,peak,0),(-60,peak,0)]
        p.mesh(roof,[(0,1,2,3)],'TejadoSombra',double=True)
        for j in range(3):
            za=42-j*14
            zb=za-12.5
            def tile(u,v):
                return (u,peak+1-(peak-eave)*v/43,s*v)
            rng=Random(37*seed+13*j+s)
            splits=[-58]+[v+(8 if j%2 else 0)+rng.uniform(-3,3) for v in (-32,-10,13,35)]+[58]
            for k,(a,b) in enumerate(zip(splits,splits[1:])):
                b-=1.6
                palette=['TejaRoja']*7+['TejaClara']*3+['TejaOscura']*2+['TejaMusgo']
                mat=rng.choice(palette)
                if wet and j==0:
                    mat='MaderaVerdin' if k%2 else 'TejaOscura'
                p.mesh([tile(a,za-1),tile(a+3,za+1),tile(b-2,za+.5),tile(b,zb),tile(a,zb)],
                       [(0,1,2,3,4) if s<0 else (4,3,2,1,0)],mat,recalc=False)
    for k in range(5):
        brick(p,-60+24*k,-37+24*k,-3.5,3.5,peak-.5,peak+3,'TejaClara' if k%3 else 'TejaRoja')
    if seed%2:
        brick(p,24,39,6,21,peak-12,peak+10,SEPIA)
        brick(p,22,41,4,23,peak+9,peak+14,'BronceAldea')
        face(p,[(26,8),(37,8),(37,19),(26,19)],peak+14.3,INK)
    p.pop()

def coppice(p):
    # Bosquecillos en grafía de carta antigua. Troncos oscuros, tres cornisas
    # desiguales de follaje y una cara que recibe la luz.
    rng=Random(214)
    groves=[(-223,198,4),(-134,219,3),(94,-226,5),(257,-190,4),
            (334,-150,3),(-347,-246,2),(343,226,3)]
    for cx,cz,count in groves:
        pen(p,[(cx-15*count,cz-4),(cx-4,cz-7),(cx+14*count,cz-3)],2,10.3,'BronceAldea')
        for j in range(count):
            size=rng.uniform(.67,1.08)
            x=cx+(j-(count-1)/2)*26
            z=cz+rng.uniform(-4,5)
            p.push(x,0,z,scale=size)
            y=(11.5+.45*j)/size
            pen(p,[(0,-5),(0,20)],4,y,SEPIA)
            silhouette=[(-17,4),(-8,17),(-13,15),(-5,27),(-9,25),(0,42),
                        (8,25),(4,27),(13,14),(8,16),(16,4),(0,8)]
            face(p,silhouette,y+.2,'FollajeAldeaSombra')
            face(p,[(-12,7),(-5,19),(-8,18),(0,36),(1,10)],y+.55,
                 'MusgoAldea' if j%2 else 'HierbaAldea')
            p.pop()

def bridge(p):
    p.push(0,0,0,yaw=-20)
    # Dos largueros, piso de tablas recortadas y diagonales de arriostramiento.
    for sign in [-1,1]:
        z=sign*34
        brick(p,-346,346,z-6,z+6,31,43,SEPIA)
        for k in range(5):
            x=-320+k*128
            for start,end in [(x,x+51),(x+128,x+77)]:
                p.mesh([(start-5,11,sign*45),(start+5,11,sign*45),
                          (end+5,38,sign*40),(end-5,38,sign*40)],
                       [(0,1,2,3)],'BronceAldea',double=True)
    rng=Random(18)
    for i in range(31):
        x=-341+i*22
        a,b=-39+rng.uniform(-3,3),39+rng.uniform(-3,3)
        mat=['MaderaAldeaClara','CuerdaAldea','MaderaAldea','MaderaAldeaClara'][i%4]
        brick(p,x,x+20,a,b,42,49,mat)
        if i%3==1:
            pen(p,[(x+9,a+6),(x+7,2),(x+11,b-9)],1.8,49.5,'BronceAldea')
    for k in range(6):
        x=-320+128*k
        for z in [-40,40]:
            for r,h,mat in [(11,65,SEPIA),(8,66,'CuerdaAldea'),(4,67,SEPIA)]:
                p.frustum((x,10 if r==11 else h-1,z),(0,1,0),r,r,h-10 if r==11 else 1,8,mat)
            if k<5:
                p.sweep([(x,60,z),(x+64,53,z),(x+128,60,z)],[2.6]*3,'BronceAldea',segments=5)
    # Escala atada al lateral sur, por el hueco entre dos pilotes.
    for x in [-49,-10]:
        p.sweep([(x,56,-33),(x,14,-127)],[4.8,4.4],SEPIA,segments=6)
    for k in range(5):
        p.sweep([(-51,51-k*8,-47-k*18),(-8,51-k*8,-47-k*18)],[3.5]*2,'CuerdaAldea',segments=5)
    p.pop()

def mapa(p, actual):
    """Llena una pieza de kit_base. La planta común mide 0,88 por 0,64 m."""
    p.push(scale=.001)
    parchment(p,Random(72))
    shore(p,actual)
    compass(p)
    coppice(p)
    homes=[(-284,12,-14,.91),(-136,63,-21,1.06),(21,112,-13,.91),(179,145,-11,.82),
           (-198,-138,-11,.87),(-60,-110,-19,.89),(87,-67,-19,.99),(236,-18,-15,.94)]
    for i,(x,z,angle,size) in enumerate(homes):
        if actual and i not in (0,2,4,7):
            continue
        house(p,x,z,angle,size,i,actual)
    if actual:
        bridge(p)
    p.pop()
