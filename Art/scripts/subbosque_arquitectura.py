"""Arquitectura del Subbosque, medida sobre 06-subbosque.png (1536 × 1024).

Lanzar con Blender en segundo plano: --python Art/scripts/subbosque_arquitectura.py
-- Art/Subbosque/arquitectura_v11.blend Art/Subbosque/fbx/Subbosque_Arquitectura.fbx.
Con SUBBOSQUE_KIT=Testimonios genera el pendón de los puentes y la mesa de la emulsión.
Vistas aisladas: --python Art/scripts/subbosque_arquitectura.py -- --vistas archivo.blend Art/Subbosque/vistas.
Plantas métricas centradas y fachada hacia −Z. El plano y Unity contienen los giros.
"""
import math
import os
import random
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_formas import MATERIALS, U, bloque, elipsoide, piece, termina, tubo
from mathutils import Vector

# Colores sRGB del recorte. Los transformamos a valores de material para el Workbench.
PALETA = {
    'PizarraNoche':'534769', 'PizarraAzul':'655a82', 'PizarraPolvo':'786b89', 'PizarraSombra':'3c354c',
    'TroncoArchivo':'4a343b', 'MaderaTallada':'694b48', 'MaderaAvellana':'936951', 'CantoMadera':'ad805f',
    'CalRosa':'c39388', 'CalSombra':'a47977', 'PiedraCeniza':'8e8194', 'PiedraMalva':'71657f',
    'PiedraClaraArchivo':'b3a1ad', 'MorteroArchivo':'564c64', 'HierroForja':'47394b',
    'LatonArchivo':'bc8f53', 'LatonLuz':'e7bc71', 'CristalMiel':'ffdb89', 'CristalAmbar':'f0a346',
    'TelaGranate':'88465d', 'FlorEstandarte':'e6b19a', 'TejidoCrudo':'cdad86',
    'HojasDeParra':'717956', 'HojaSalvia':'919a69', 'HojaSepia':'a78a52',
    'RojoManzana':'c55354', 'ManzanaOro':'dfae56', 'PeraVerde':'a8b66a',
    'LomoOliva':'767654','LomoBorgona':'914f5e','LomoIndigo':'595572','PapelArchivo':'d1b681',
    'MarfilArchivo':'efdaad', 'RaizMalva':'a89bc1','RaizClara':'d8cde0',
    'LuzDelUmbral':'f5dfeb', 'EmulsionSepia':'58464a',
}
def lin(chan):
    x=int(chan,16)/255
    return x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4
MATERIALS.update({k:tuple(min(1,lin(v[i:i+2])/.62) for i in (0,2,4)) for k,v in PALETA.items()})
V=lambda x,y,z:Vector((x,y,z))
UP=V(0,1,0)
class Marco:
    """Carpintería local en metros. El origen es el centro de la base."""
    def __init__(self,nombre,ancho,fondo):
        self.p=piece(nombre)
        self.nombre=nombre
        self.w=ancho
        self.d=fondo
        self.ex=V(1,0,0)
        self.ez=V(0,0,1)
        self.base=V(-ancho/2,0,-fondo/2)
    def q(self,x,y,z):
        return self.base+V(x,y,z)
    def frente(self):
        return self.q
    def lado(self,x):
        return lambda u,h,sep:self.q(x+sep,h,u)

def prism(p,outline,delta,mat):
    ring=[Vector(v) for v in outline]; n=len(ring)
    verts=ring+[v+delta for v in ring]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces += [(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)]
    p.mesh(verts,faces,mat)

def beam(p,a,b,width,depth,mat='MaderaTallada'):
    a,b=Vector(a),Vector(b);along=(b-a).normalized()
    side=along.cross(UP)
    if side.length<.05:side=V(1,0,0)
    else:side.normalize()
    front=along.cross(side).normalized()
    pts=[a+side*(u*width/2)+front*(v*depth/2) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
    prism(p,pts,b-a,mat)

def panel(p,q,x0,x1,y0,y1,z,thick,mat):
    pts=[q(x0,y0,z),q(x1,y0,z),q(x1,y1,z),q(x0,y1,z)]
    prism(p,pts,q(0,0,z+thick)-q(0,0,z),mat)

def timber(p,q,u0,v0,u1,v1,z,size,mat='TroncoArchivo'):
    beam(p,q(u0,v0,z),q(u1,v1,z),size,size*.85,mat)

def arch_points(cx,ybase,w,h,count=10):
    radius=w*.5; spring=ybase+h-radius
    return [(cx-radius,ybase),(cx+radius,ybase)]+[(cx+radius*math.cos(i*math.pi/count),spring+radius*math.sin(i*math.pi/count)) for i in range(count+1)]

def arch_profile(p,q,cx,base,w,h,z,thickness,mat):
    coords=arch_points(cx,base,w,h)
    prism(p,[q(x,y,z) for x,y in coords],q(0,0,z+thickness)-q(0,0,z),mat)

def arc_bar(p,q,cx,base,w,h,z,gauge,mat):
    pts=arch_points(cx,base,w,h)
    p.sweep([q(x,y,z) for x,y in pts+[pts[0]]],[gauge]* (len(pts)+1),mat,segments=4,smooth=False)

def arch_window(p,q,cx,y,w,h,z,seed=0):
    arch_profile(p,q,cx,y,w+.12,h+.06,z,.045,'TroncoArchivo')
    arch_profile(p,q,cx,y+.04,w,h-.06,z-.024,.025,'CristalMiel')
    z-=.057; arc_bar(p,q,cx,y,w,h,z,.03,'MaderaTallada')
    r=w/2; spring=y+h-r
    for i in (-1,0,1):
        dx=i*w*.21
        timber(p,q,cx+dx,y+.035,cx+dx,spring+math.sqrt(max(0,r*r-dx*dx))-.035,z,.035)
    for i in range(1,4):
        by=y+(h-r)*i/3
        timber(p,q,cx-r+.01,by,cx+r-.01,by,z,.025,'MaderaTallada')
    for i in (-1,1):
        timber(p,q,cx,spring-.04,cx+i*r*.69,spring+r*.69,z,.036,'MaderaTallada')
    # Biseles en aspa en los paños bajos.
    for sx in (-1,1):
        timber(p,q,cx+sx*w*.39,y+(h-r)*.66,cx+sx*w*.055,y+.05,z-.004,.029)
    timber(p,q,cx-w*.57,y-.008,cx+w*.57,y-.008,z-.023,.096,'CantoMadera')

def arch_stones(p,q,cx,y,w,h,z,size):
    r=w/2; s=y+h-r
    for side in (-1,1):
        n=max(3,round((h-r)/size))
        for i in range(n):
            yy=y+(h-r)*i/n
            panel(p,q,cx+side*r+(size if side>0 else -size),cx+side*r,yy+.006,y+(h-r)*(i+1)/n-.008,z,size*.86,['PiedraCeniza','PiedraMalva','PiedraClaraArchivo'][(i+(side+1))%3])
    for i in range(11):
        a=i*math.pi/11+.007;b=(i+1)*math.pi/11-.007
        rr=r+size*(1.17 if i==5 else 1)
        v=[q(cx+rd*math.cos(an),s+rd*math.sin(an),z)for rd,an in ((r,a),(rr,a),(rr,b),(r,b))]
        prism(p,v,q(0,0,z+size*.85)-q(0,0,z),'PiedraClaraArchivo' if i%3==0 else 'PiedraCeniza')

def arched_door(p,q,cx,y,w,h,z,stone=False,double=False):
    arch_profile(p,q,cx,y,w,h,z,.12,'TroncoArchivo')
    r=w/2; spring=y+h-r
    arch_profile(p,q,cx,y+.024,w-.06,h-.055,z-.018,.03,'MaderaTallada')
    if stone: arch_stones(p,q,cx,y,w,h,z-.065,.17*w)
    for i in range(8):
        x0=cx-r+.035+(w-.07)*i/8;x1=x0+(w-.07)/8-.012
        panel(p,q,x0,x1,y+.035,spring-.035,z-.035,.016,('MaderaTallada','TroncoArchivo','MaderaAvellana')[i%3])
    # Tragaluz radial semicircular con travesaño y cerradura.
    pts=[q(cx,spring,z-.047)]+[q(cx+(r-.035)*math.cos(i*math.pi/12),spring+(r-.035)*math.sin(i*math.pi/12),z-.047) for i in range(13)]
    prism(p,pts,q(0,0,.024)-q(0,0,0),'CristalAmbar')
    for i in range(1,6):
        a=i*math.pi/6
        timber(p,q,cx,spring,cx+(r-.02)*math.cos(a),spring+(r-.02)*math.sin(a),z-.065,.033)
    for h0 in (spring,.22*h+y,.56*h+y):
        timber(p,q,cx-r+.012,h0,cx+r-.012,h0,z-.07,.052,'LatonArchivo' if double else 'MaderaAvellana')
    if double:timber(p,q,cx,y,cx,y+h-.025,z-.075,.048,'LatonArchivo')
    for side in ((-1,1) if double else (-1,)):
        elipsoide(p,q(cx+side*(.08 if double else .26*w),y+.45*h,z-.094),(.037,.058,.034),'LatonLuz',subdiv=1)

def backed_face(p,points,normal,mat):
    """Pintura aplicada sobre un soporte macizo. La normal sale de su cara vista."""
    real=[U(*v) for v in points]
    indices=list(range(len(real)))
    if (real[1]-real[0]).cross(real[2]-real[0]).dot(U(*normal))<0:
        indices.reverse()
    p.mesh(points,[indices],mat,recalc=False)

def masonry(p,q,w,h,z,seed):
    rng=random.Random(seed);rows=max(2,round(h/.38))
    for iy in range(rows):
        height=h/rows; row_y=iy*height; x=0
        while x<w-.04:
            pitch=.51+rng.random()*.25
            if x==0 and iy%2:pitch*=.64
            end=min(w,x+pitch)
            # Sillar parcialmente embebido en un muro de mortero continuo. Los
            # cuatro biseles cierran contra el mortero y dejan ver las juntas.
            front=z+rng.uniform(-.012,.009); back=z+.044
            outline=[(x+.012,row_y+.010),(end-.012,row_y+.010),
                     (end-.012,row_y+height-.011),(x+.012,row_y+height-.011)]
            a=[q(u,v,front) for u,v in outline]
            b=[q(u,v,back) for u,v in ((x+.003,row_y+.003),(end-.003,row_y+.003),
                (end-.003,row_y+height-.003),(x+.003,row_y+height-.003))]
            outside=q(0,0,-1)-q(0,0,0)
            mat=rng.choice(['PiedraCeniza','PiedraMalva','PiedraCeniza','PiedraClaraArchivo'])
            backed_face(p,a,outside,mat)
            middle=sum(a+b,Vector())/8
            for i in range(4):
                j=(i+1)%4
                face=[a[i],a[j],b[j],b[i]]
                backed_face(p,face,sum(face,Vector())/4-middle,mat)
            x=end

def lantern(p,q,size):
    g=size
    p.frustum(q,UP,g*.32,g*.45,g*.14,6,'HierroForja')
    p.frustum(q+UP*g*.12,UP,g*.34,g*.40,g*.64,6,'CristalAmbar')
    for i in range(6):
        a=i*math.tau/6;d=V(math.sin(a),0,math.cos(a))
        beam(p,q+d*.34*g+UP*.1*g,q+d*.4*g+UP*.77*g,g*.035,g*.035,'HierroForja')
    p.frustum(q+UP*.76*g,UP,.50*g,.105*g,.31*g,6,'HierroForja')
    p.frustum(q+UP*1.07*g,UP,.11*g,0,g*.16,6,'LatonArchivo')

def banner(p,q,x,y,w,h,z):
    col=[(-.5,0),(.5,0),(.5,-.81),(.36,-.88),(0,-1),(-.36,-.88),(-.5,-.81)]
    pts=[q(x+w*u,y+h*v,z-abs(u)*.017) for u,v in col]
    prism(p,pts,q(0,0,.025)-q(0,0,0),'TelaGranate')
    timber(p,q,x-w*.64,y+.02,x+w*.64,y+.02,z,.035,'LatonArchivo')
    line=[(0,-.68),(0,-.49),(.04,-.37),(0,-.26)]
    for side in (-1,1):
        for k in range(3):
            base=(0,-.54+.075*k);twig=(side*(.12+.042*k),-.40+.06*k)
            line2=[base,twig,(twig[0]+side*.058,twig[1]+.06)]
            p.sweep([q(x+u*w,y+v*h,z-.029)for u,v in line2],[.014,.009,.005],'FlorEstandarte',segments=5)
    p.sweep([q(x+u*w,y+v*h,z-.03)for u,v in line],[.022,.016,.014,.006],'FlorEstandarte',segments=5)

def roof(p,q,w,d,eave,ridge,seed,over=.20,ridge_at=.52):
    rng=random.Random(seed); apex=w*ridge_at
    def roofpoint(x,z,dy=0):
        pitch= (x+over)/(apex+over) if x<apex else (w+over-x)/(w+over-apex)
        pitch=max(0,min(1,pitch))
        bow=.025*(1-pitch)*math.sin(math.pi*max(0,min(1,(z+over)/(d+2*over))))
        return q(x,eave+(ridge-eave)*pitch-bow+dy,z)
    for xStart,xEnd in ((-over,apex),(w+over,apex)):
        # Dos caras separadas 8 cm y testas cerradas. Desde el interior se ve el
        # entablado bajo las tejas. La leve flecha de los aleros precisa cuatro tramos.
        strips=4
        support=[roofpoint(x,-over+(d+2*over)*j/strips,dy)
                 for dy in (-.061,-.141) for j in range(strips+1) for x in (xStart,apex)]
        layer=2*(strips+1)
        surfaces=[]
        for j in range(strips):
            k=2*j
            face=(k,k+1,k+3,k+2)
            surfaces.extend((face,tuple(i+layer for i in reversed(face)),
                             (k,k+2,k+2+layer,k+layer),
                             (k+1,k+1+layer,k+3+layer,k+3)))
        for k in (0,2*strips):
            surfaces.append((k,k+layer,k+1+layer,k+1))
        p.mesh(support,surfaces,'PizarraSombra')
        rows=max(3,round(math.hypot(apex-xStart,ridge-eave)/.43))
        cols=max(5,round((d+2*over)/.46))
        for i in range(rows):
            x0=xStart+(xEnd-xStart)*(i/rows)
            x1=xStart+(xEnd-xStart)*min(1,(i+1.12)/rows)
            for j in range(-1,cols):
                s=.5*(i%2)
                t0=max(0,(j+s)/cols);t1=min(1,(j+s+1)/cols)
                if t1-t0<.006:continue
                z0=-over+t0*(d+2*over)+.004;z1=-over+t1*(d+2*over)-.004
                raised=rng.uniform(.004,.039)
                chip=rng.uniform(.012,.063);recede=(xEnd-xStart)*.018
                pts=[roofpoint(x0+recede,z0,raised),roofpoint(x0,z0+chip,raised),
                     roofpoint(x0+rng.uniform(-.018,.018),z1-chip,raised),roofpoint(x0+recede*.8,z1,raised),
                     roofpoint(x1,z1-.007,raised*.26),roofpoint(x1,z0+.005,raised*.26)]
                prism(p,pts,-UP*.034,rng.choice(['PizarraNoche','PizarraNoche','PizarraAzul','PizarraPolvo','PizarraSombra']))
        for z in (-over-.024,d+over+.015):
            beam(p,roofpoint(xStart,z,-.06),roofpoint(apex,z,-.06),.115,.123,'MaderaAvellana')
        for k in range(8):
            z0=-over+(d+2*over)*k/8;z1=z0+(d+2*over)/8
            beam(p,roofpoint(xStart,z0,-.09),roofpoint(xStart,z1,-.09),.112,.144)
    n=max(4,round((d+over*2)/.48))
    for i in range(n):
        z0=-over+(d+over*2)*i/n;z1=-over+(d+over*2)*(i+1)/n-.012
        g=[roofpoint(apex-.12,z0,.055),roofpoint(apex,z0,.116),roofpoint(apex+.12,z0,.055),
           roofpoint(apex+.12,z1,.055),roofpoint(apex,z1,.116),roofpoint(apex-.12,z1,.055)]
        # La pieza dobla sobre la cumbrera. Cada ala tiene su propia cara
        # superior e inferior para que el FBX conserve la arista del doblez.
        verts=g+[point-UP*.06 for point in g]
        faces=[]
        for v0,v1,v2,v3 in ((0,1,4,5),(1,2,3,4)):
            faces.extend(((v2,v1,v0),(v3,v2,v0),(v0+6,v1+6,v2+6),(v0+6,v2+6,v3+6)))
        for j in range(6):
            k=(j+1)%6
            faces.append((j,k,k+6,j+6))
        p.mesh(verts,faces,'PizarraPolvo' if i%4==1 else 'PizarraAzul')

def gallery_wall(p,q,w,h,opening,top,mat):
    """Pared con grosor; jambas, dintel y umbral libres de colisión transversal."""
    a,b=opening
    panel(p,q,0,a,0,h,0,.15,mat)
    panel(p,q,b,w,0,h,0,.15,mat)
    panel(p,q,a,b,top,h,0,.15,mat)
    for x in (a-.048,b+.048):
        timber(p,q,x,.01,x,top+.09,-.025,.092)
    timber(p,q,a-.10,top+.046,b+.10,top+.046,-.026,.112)

def plank_floor(p,q,w,d,level):
    # Tablas apoyadas en un lecho continuo. Juntas de 4 mm y sin saltos en la entrada.
    volume(p,q,.13,w-.13,level-.10,level-.038,.12,d-.12,'TroncoArchivo')
    count=max(5,round((w-.26)/.28))
    rng=random.Random(618)
    for i in range(count):
        l=.13+(w-.26)*i/count;r=.13+(w-.26)*(i+1)/count
        split=rng.uniform(.28,.72)*d
        for z1,z2 in ((.11,split),(split+.004,d-.11)):
            volume(p,q,l+.002,r-.002,level-.040,level,z1,z2,
                   'MaderaTallada' if i%3==0 else 'MaderaAvellana')

def plaster_bay(p,q,w,eave,side):
    for y,gauge in ((.23,.15),(1.86,.11),(eave-.08,.12)):
        timber(p,q,.035,y,w-.035,y,-.045,gauge)
    for x in (.028,.34*w,.69*w,w-.028):
        timber(p,q,x,.20,x,eave,-.056,.12)
    for i in range(3):
        left=w*i/3+.12;right=w*(i+1)/3-.12
        timber(p,q,left,.30,right,.84 if side else 1.68,-.05,.074)

def market():
    f=Marco('Casa_Del_Mercado',3.5350,3.80);p=f.p;q=f.q;w=f.w;d=f.d
    eave=2.72;ridge=5.10
    # Cal revocada y piñón alto del ala oriental.
    for edge,width in ((q,w),(f.lado(0),d)):
        panel(p,edge,0,width,0,eave,0,.12,'CalRosa')
        timber(p,edge,0,.17,width,.17,-.044,.24,'MaderaTallada')
        for yy in (.54,1.90,eave-.02):
            timber(p,edge,0,yy,width,yy,-.047,.092)
        for xx in (0,.26*width,.52*width,.77*width,width):
            timber(p,edge,xx,.14,xx,eave+.07,-.062,.116)
        for xx,k in ((.02,.23),(.27,.49),(.76,.98)):
            timber(p,edge,xx*width,.56,k*width,1.82,-.057,.077)
    rear=lambda u,y,z:q(w-u,y,d-z)
    east=lambda u,y,z:q(w-z,y,d-u)
    panel(p,rear,0,w,0,eave,0,.15,'CalRosa')
    plaster_bay(p,rear,w,eave,True)
    arch_window(p,rear,.51*w,.78,.71,.94,-.084)
    # El acceso de servicio del costado da a un almacén de escala real;
    # las jambas y el dintel se pueden ver desde dentro y desde fuera.
    opening=(.44*d,.44*d+1.00)
    gallery_wall(p,east,d,eave,opening,1.73,'CalRosa')
    for low,high in ((0,opening[0]-.04),(opening[1]+.04,d)):
        timber(p,east,low,.21,high,.21,-.053,.18)
        timber(p,east,low,.32,high,1.24,-.050,.075)
    timber(p,east,0,1.94,d,1.94,-.052,.10)
    arch_window(p,east,.21*d,.81,.59,.75,-.069)
    for u in (.04,d-.04):
        timber(p,east,u,.17,u,eave-.04,-.072,.14)
    # Hoja de almacén abierta hacia dentro, con pasadores y bisagras sobre la jamba.
    hinge=opening[0]+.038
    open_angle=math.radians(82)
    door=lambda u,y,sep:east(hinge+u*math.cos(open_angle)-sep*math.sin(open_angle),
                              y,.12+u*math.sin(open_angle)+sep*math.cos(open_angle))
    panel(p,door,0,.90,.07,1.62,0,.059,'TroncoArchivo')
    for i in range(5):
        panel(p,door,i*.18+.007,(i+1)*.18-.005,.10,1.59,-.023,.029,'MaderaAvellana')
    for yy in (.25,1.40):
        timber(p,door,.02,yy,.86,yy,-.058,.066,'HierroForja')
    plank_floor(p,q,w,d,.048)
    # Estantes interiores, zócalo y pares de cubierta vistos desde la puerta lateral.
    for z in (.30*d,.67*d):
        beam(p,q(.18,.08,z),q(.18,1.31,z),.08,.08)
    for y in (.50,1.03):
        volume(p,q,.16,.56,y-.055,y,.22*d,.78*d,'MaderaAvellana')
    for z in (.35*d,.61*d):
        dark_basket(p,q(.35,1.035,z),.155,.21,'MaderaTallada')
    for z in (.14*d,.45*d,.77*d):
        beam(p,q(.06,eave-.08,z),q(.52*w,ridge-.12,z),.10,.12)
        beam(p,q(.52*w,ridge-.12,z),q(w-.06,eave-.08,z),.10,.12)
        beam(p,q(.06,eave-.09,z),q(w-.06,eave-.09,z),.10,.12)
    rear_tri=[rear(0,eave,0),rear(w,eave,0),rear(.48*w,ridge-.08,0)]
    prism(p,rear_tri,-f.ez*.15,'CalRosa')
    for x,h in ((.02,0),(.24,.5),(.48,1),(.74,.5),(.98,0)):
        if h:timber(p,rear,x*w,eave,x*w,eave+(ridge-eave-.10)*h,-.057,.097)
    for x in (0,w):
        timber(p,rear,x,eave,.48*w,ridge-.08,-.053,.12)
    arch_window(p,rear,.48*w,eave+.21,.50,.88,-.086)
    tri=[q(0,eave,0),q(w,eave,0),q(.52*w,ridge-.08,0)]
    prism(p,tri,f.ez*.13,'CalSombra')
    for pos in (.22,.52,.79):
        yy=eave+(ridge-eave)*min(pos/.52,(1-pos)/.48)
        timber(p,q,pos*w,eave,pos*w,yy-.04,-.082,.105)
    timber(p,q,0,eave,.52*w,ridge-.075,-.088,.13)
    timber(p,q,w,eave,.52*w,ridge-.075,-.088,.13)
    timber(p,q,.19*w,eave,.50*w,ridge-.33,-.11,.064)
    timber(p,q,.82*w,eave,.54*w,ridge-.38,-.11,.064)
    timber(p,q,.115*w,eave+.12,.33*w,eave+.94,-.132,.086)
    timber(p,q,.37*w,eave+.98,.51*w,ridge-.19,-.142,.075)
    timber(p,q,.66*w,eave+.99,.82*w,eave+.28,-.14,.079)
    roof(p,q,w,d,eave,ridge,208)
    # Trabajos de carpintería en el portal, hoja de tablillas y bisagras.
    arched_door(p,q,.465*w,.03,.90,1.83,-.185,stone=True)
    arch_window(p,q,.81*w,.68,.88,1.16,-.17)
    arch_window(p,q,.63*w,eave+.13,.80,1.45,-.133)
    for xx in (.38,.68):
        arch_window(p,f.lado(0),xx*d,1.06,.50,.88,-.17)
    # Visera continua de la planta baja y banderín entre los entramados.
    pts=[q(.315*w,1.99,-.08),q(.97*w,1.99,-.08),q(.97*w,1.86,-.43),q(.315*w,1.86,-.43)]
    prism(p,pts,-UP*.07,'PizarraPolvo')
    banner(p,q,.18*w,2.53,.70,1.50,-.205)
    lantern(p,f.lado(0)(.20*d,1.40,-.27),.45)
    # Chimenea de sillares con corona hueca y ladrillos de esquina.
    cx,cz=.19*w,.53*d;head=4.37
    for i in range(6):
        for j in (0,1):
            pos=q(cx-.13+.26*j,3.31+.185*i,cz)
            bloque(p,pos,(.25,.182,.43),'PiedraClaraArchivo' if (i+j)%3==0 else 'PiedraCeniza',.025,.009,312+i*3+j)
    for sx,sz,dx,dz in ((-.22,0,.09,.53),(.22,0,.09,.53),(0,-.21,.36,.11),(0,.21,.36,.11)):
        bloque(p,q(cx+sx,head+.033,cz+sz),(dx,.14,dz),'PiedraClaraArchivo',.021)
    bloque(p,q(cx,head-.025,cz),(.36,.022,.37),'MorteroArchivo',.006)

def dark_basket(p,pos,rad,h,mat='MaderaAvellana'):
    p.frustum(pos,UP,rad*.82,rad,h,10,mat)
    for hh in (.16,.52,.88):
        p.frustum(pos+UP*h*hh,UP,rad*(.84+.16*hh),rad*(.84+.16*hh),h*.06,10,'HierroForja')
    p.frustum(pos+UP*(h+.003),UP,rad*.86,rad*.86,.012,10,'TroncoArchivo')

def crate(p,q,x,z,w,d,h):
    panel(p,q,x,x+w,.07,h,z,.055,'TroncoArchivo')
    panel(p,q,x,x+w,.07,h,z+d,-.052,'MaderaTallada')
    for i in range(3):
        yy=.075+(h-.07)*i/3
        panel(p,q,x+.019,x+w-.014,yy,yy+(h-.07)/3-.015,z-.014,.043,'MaderaAvellana' if i==2 else 'MaderaTallada')
    # Tablas exteriores trabadas también por detrás. Los clavos atraviesan
    # el extremo de cada tabla contra la esquina de carga.
    for i in range(3):
        yy=.075+(h-.07)*i/3
        panel(p,q,x+.016,x+w-.016,yy,yy+(h-.07)/3-.013,z+d+.004,.017,
              'MaderaAvellana' if i==1 else 'MaderaTallada')
        for xx in (x+.059,x+w-.059):
            p.frustum(q(xx,yy+.046,z+d+.026),V(0,0,-1),.016,.016,.013,5,'HierroForja')
    for xx in (x+.027,x+w-.027):
        for zz in (z,z+d):
            beam(p,q(xx,0,zz),q(xx,h+.028,zz),.06,.061,'CantoMadera')
        panel(p,lambda u,y,off:q(xx+off,y,z+u),0,d,.06,h,0,.04,'MaderaTallada')
        side=1 if xx>x+w/2 else -1
        cara=lambda u,y,off:q(xx+side*off,y,z+u)
        for i in range(3):
            yy=.078+(h-.07)*i/3
            panel(p,cara,.016,d-.015,yy,yy+(h-.07)/3-.012,.040,.013,
                  'MaderaAvellana' if i==0 else 'MaderaTallada')
    beam(p,q(x+.02,h,z),q(x+w-.02,h,z),.05,.065,'CantoMadera')

def canopy():
    f=Marco('Toldo_De_Verduras',3.1658,2.55);p=f.p;q=f.q;w=f.w;d=f.d
    rng=random.Random(1193)
    def h(x,z):
        return 1.88+.23*z/d
    for xx in (0,w):
        for zz in (0,d):
            top=h(xx,zz)
            joinery_block(f,xx,top*.5,zz,.113,top,.124,'MaderaTallada',.008)
            beam(p,q(xx,.74*top,zz),q(xx+(.32 if xx==0 else -.32),top-.08,zz),.074,.078,'MaderaAvellana')
            beam(p,q(xx,.78*top,zz),q(xx,top-.082,zz+(.34 if zz==0 else -.34)),.072,.068,'MaderaAvellana')
        beam(p,q(xx,h(xx,-.07)-.078,-.07),q(xx,h(xx,d+.07)-.078,d+.07),.091,.105,'MaderaTallada')
    for zz in (0,.48*d,d):
        beam(p,q(-.115,h(0,zz)-.073,zz),q(w+.115,h(w,zz)-.073,zz),.10,.13,'CantoMadera')
    # Trece tablillas reales del alero. El frente desconchado y las juntas se ven también por debajo.
    for i in range(13):
        x0=-.18+(w+.36)*i/13+.003; x1=-.18+(w+.36)*(i+1)/13-.003
        z0=-.14-rng.uniform(.008,.095);z1=d+.15+rng.uniform(.008,.07)
        grain=('MaderaAvellana','MaderaTallada','HojaSepia','MaderaAvellana','HojaSalvia')[i%5]
        edge=[(x0,z0+.034),(x0+.044,z0),(x1-.021,z0+.007),(x1,z0+.053),(x1,z1),(x0,z1)]
        prism(p,[q(x,h(x,z),z)for x,z in edge],-UP*.055,grain)
    # Dos sarmientos se apoyan sobre las tablas y se derraman por el canto delantero.
    for i,xx in enumerate((.19*w,.64*w)):
        route=[q(xx+off,h(xx,z)+dy,z) for off,z,dy in
               ((-.16,.64*d,.027),(.10,.44*d,.028),(.08,.14*d,.026),(-.06,-.14,.018),(-.075,-.23,-.11),(-.18,-.24,-.21))]
        tubo(p,route,[.032,.033,.026,.025,.015,.006],'HojasDeParra',pasos=2,segmentos=5)
    for k in range(115):
        x,z=rng.uniform(-.2,w+.18),rng.uniform(-.20,d+.17)
        if math.sin(x*2.5+z*2.1)<-.42 and k%3:continue
        y=h(x,z)+.03+rng.uniform(.004,.042);r=rng.uniform(.055,.13)
        points=[q(x-r,y,z),q(x-.22*r,y+.024,z+.82*r),q(x+.44*r,y,z+1.07*r),q(x+r,y-.014,z),q(x+.14*r,y,z-.78*r)]
        p.mesh(points,[(0,1,2,3,4)],rng.choice(['HojasDeParra','HojaSalvia','HojaSepia']),double=True)
    # Ristras de ajos, cebollas y hierbas secas, con hilo y tallos separados.
    for i in range(6):
        x=w*(.27+i*.12)
        top=h(x,-.13)
        p.sweep([q(x,top,-.14),q(x+.018,top-.26,-.14)],[.013,.009],'CantoMadera',segments=5)
        for j in range(4):
            rad=.045+.019*(j%2)
            elipsoide(p,q(x+math.sin(j*2.3)*.058,top-.25-j*.048,-.13+math.cos(j*2.3)*.044),(rad,.079,rad*.84),('MarfilArchivo','ManzanaOro','HojaSepia')[i%3],semilla=i*71+j,subdiv=1)
    hanger=q(.15*w,1.02+.53*1.21,-.16)
    p.sweep([hanger,q(.15*w,h(.15*w,-.16)-.047,-.16)],[.013,.013],'HierroForja',segments=5)
    lantern(p,q(.15*w,1.02,-.16),.53)

def fruit_stall():
    f=Marco('Puesto_De_Frutas',1.9472,.79);p=f.p;q=f.q;w,d=f.w,f.d
    rng=random.Random(7003)
    for i in range(2):
        x0=i*w/2;wd=w/2-.032
        crate(p,q,x0,0,wd,d,.61)
        # El cajón tiene una bandeja maciza que sostiene cada fruta, incluso al verlo desde abajo.
        volume(p,q,x0+.028,x0+wd-.028,.501,.544,.024,d-.024,'MaderaAvellana')
        for zz in (.035,d-.035):
            joinery_block(f,x0+.5*wd,.604,zz,wd,.052,.058,'CantoMadera')
        for zrow in range(4):
            for c in range(5):
                r=rng.uniform(.090,.102)
                x=x0+wd*(c+.56)/5+rng.uniform(-.012,.009)
                z=d*(zrow+.54)/4+rng.uniform(-.014,.014)
                ry=r*(1.08 if not i else .94);y=.538+ry
                mat=rng.choice(['ManzanaOro','PeraVerde']) if not i else 'RojoManzana'
                elipsoide(p,q(x,y,z),(r,ry,r),mat,subdiv=1,semilla=88*c+zrow)
                if (zrow+c)%2==0:beam(p,q(x,y+ry*.79,z),q(x+.009,y+ry+.015,z),.012,.012,'TroncoArchivo')
        for zrow in (1,2):
            for c in (1,2,3):
                x=x0+wd*(c+.09)/5;z=d*(zrow+.02)/4; r=.100
                y=.538+.09+.107
                mat=('PeraVerde','ManzanaOro')[(c+zrow)%2] if not i else 'RojoManzana'
                elipsoide(p,q(x,y,z),(r,.097,r),mat,subdiv=1,semilla=17*c+zrow)
    # Paño colgado sobre el primer cajón; pliegues en el faldón.
    for i in range(7):
        x0=.04*w+i*.057*w;x1=x0+.057*w
        dy=lambda x:.21+.047*math.sin(22*x/w)
        pts=[q(x0,.66,-.037),q(x1,.66,-.037),q(x1,dy(x1),-.073),q(x0,dy(x0),-.073)]
        prism(p,pts,f.ez*.023,'TejidoCrudo' if i%3 else 'PapelArchivo')

def refuge():
    f=Marco('Refugio_Oriental',3.4668,3.20);p=f.p;q=f.q;w,d=f.w,f.d
    eave=3.08; ridge=3.84
    for surface,span in ((q,w),(lambda x,y,z:q(w-z,y,x),d),(f.lado(0),d)):
        panel(p,surface,0,span,0,eave,.025,.11,'MorteroArchivo')
        masonry(p,surface,span,eave,0,184+int(span*3))
    rear=lambda u,y,z:q(w-u,y,d-z)
    panel(p,rear,0,w,0,eave,.025,.14,'MorteroArchivo')
    masonry(p,rear,w,eave,0,4931)
    for xx in (.18*w,.80*w):
        arch_window(p,rear,xx,1.45,.56,.83,-.11)
        arch_stones(p,rear,xx,1.45,.60,.87,-.085,.09)
    arch_window(p,f.lado(0),.53*d,1.41,.67,.86,-.09)
    # Una cornisa horizontal sostiene ambos faldones y completa el testero.
    reartri=[rear(0,eave,0),rear(w,eave,0),rear(.48*w,ridge,0)]
    prism(p,reartri,-f.ez*.18,'PiedraCeniza')
    for xx in (0,w):
        beam(p,rear(xx,eave,-.04),rear(.48*w,ridge,-.04),.15,.22,'PiedraClaraArchivo')
    for side in (f.lado(0),lambda u,y,z:q(w-z,y,u)):
        timber(p,side,0,eave-.055,d,eave-.055,-.046,.15,'PiedraClaraArchivo')
    timber(p,rear,0,eave-.055,w,eave-.055,-.051,.17,'PiedraClaraArchivo')
    front=[q(0,eave,0),q(w,eave,0),q(.52*w,ridge,0)];prism(p,front,f.ez*.14,'PiedraMalva')
    # Portada de basalto, con pilastras, clave y dos hojas acristaladas.
    arched_door(p,q,.54*w,.03,1.47,2.37,-.15,stone=True,double=True)
    for xx in (.10*w,.93*w):
        for i in range(9):
            yy=i*eave/9
            panel(p,q,xx-.15,xx+.15,yy+.011,yy+eave/9-.006,-.029,.12,'PiedraClaraArchivo' if i%3==2 else 'PiedraCeniza')
    # Losas de coronación del alero bajo. Cubierta contenida por el frontón.
    for start,end in ((0,.52*w),(.52*w,w)):
        ya=eave if start==0 else ridge;yb=eave if end==w else ridge
        for i in range(4):
            t0=i/4;t1=(i+1)/4-.007
            a=q(start+(end-start)*t0,ya+(yb-ya)*t0,-.13);b=q(start+(end-start)*t1,ya+(yb-ya)*t1,-.13)
            beam(p,a,b,.3,.19,'PiedraClaraArchivo')
        rise=(yb-ya)/(end-start)
        surface=lambda x,z,delta=0:q(x,ya+(x-start)*rise+delta,z)
        plane=[surface(x,z)for x,z in ((start,-.05),(end,-.05),(end,d+.14),(start,d+.14))]
        prism(p,plane,-UP*.10,'PizarraNoche')
        rows=max(3,round((end-start)/.37));cols=max(4,round((d+.20)/.42))
        for i in range(rows):
            for j in range(-1,cols):
                z0=max(-.05,-.05+(j+.5*(i%2))*(d+.19)/cols)
                z1=min(d+.14,-.05+(j+1+.5*(i%2))*(d+.19)/cols)
                if z1-z0<.06:continue
                x0=start+i*(end-start)/rows;x1=start+(i+1)*(end-start)/rows-.007
                dy=.020+.010*((i*5+j*3)%3)
                vertices=[surface(x,z,dy)for x,z in ((x0,z0+.025),(x0+.02,z0+.004),(x1,z0+.005),(x1,z1-.004),(x0,z1-.007))]
                prism(p,vertices,-UP*.034,('PizarraNoche','PizarraAzul','PizarraPolvo')[(i*3+j)%3])
    for i in range(7):
        z0=-.06+i*(d+.2)/7;z1=-.06+(i+1)*(d+.2)/7-.013
        beam(p,q(.52*w,ridge+.048,z0),q(.52*w,ridge+.048,z1),.134,.122,'PiedraMalva')
    # Rótulo de balanza con platillos suspendidos en tres cadenas y engaste de latón.
    cx=.54*w; by=2.60; tw=1.04; th=.67
    panel(p,q,cx-tw*.5,cx+tw*.5,by,by+th,-.15,.06,'TroncoArchivo')
    for x0,x1,hh in ((cx-tw/2,cx+tw/2,by),(cx-tw/2,cx+tw/2,by+th)):
        timber(p,q,x0,hh,x1,hh,-.23,.032,'LatonArchivo')
    for side in (-1,1):
        ex=cx+side*.28
        timber(p,q,cx,by+.50,ex,by+.48,-.224,.025,'LatonLuz')
        for dx in (-.11,.11):
            timber(p,q,ex,by+.49,ex+dx,by+.265,-.225,.016,'LatonLuz')
        p.sweep([q(ex+x,by+y,-.226) for x,y in ((-.115,.26),(0,.202),(.115,.26))],[.025,.028,.025],'LatonLuz',segments=5)
    timber(p,q,cx,by+.14,cx,by+.55,-.23,.039,'LatonLuz')
    timber(p,q,cx-.13,by+.14,cx+.13,by+.14,-.23,.031,'LatonLuz')
    for xx in (.22*w,.855*w):
        beam(p,q(xx,1.75,-.08),q(xx,1.72,-.32),.044,.045,'HierroForja')
        lantern(p,q(xx,1.26,-.30),.46)
    banner(p,q,-.03,2.55,.62,1.55,-.14)
    arch_window(p,lambda x,y,z:q(w-z,y,x),.47*d,1.21,1.07,1.05,-.055)

def table(p,q,w,d,h):
    for xx in (0,w):
        for zz in (0,d):
            beam(p,q(xx,.015,zz),q(xx,h-.04,zz),.11,.12,'MaderaTallada')
    for i in range(4):
        a=-.09+(d+.18)*i/4;b=-.09+(d+.18)*(i+1)/4-.012
        pts=[q(-.10,h,a),q(w+.1,h,a),q(w+.1,h,b),q(-.10,h,b)]
        prism(p,pts,-UP*.07,'MaderaAvellana' if i%3==0 else 'CantoMadera')
    for zz in (0,d):
        timber(p,lambda x,y,z:q(x,y,zz+z),0,h-.14,w,h-.14,0,.105,'TroncoArchivo')
        timber(p,lambda x,y,z:q(x,y,zz+z),0,.22,w,.22,0,.085,'MaderaAvellana')

def paper(p,q,cx,y,z,w,d,seed):
    rng=random.Random(seed)
    pts=[q(cx+w*u,y+rng.uniform(0,.015),z+d*v) for u,v in ((-.5,-.5),(.5,-.52),(.52,.49),(-.48,.5))]
    prism(p,pts,-UP*.014,'MarfilArchivo')
    for j in range(3):
        line=[q(cx+w*u,y+.019,z+d*(-.25+j*.17)) for u in (-.32,rng.uniform(.03,.31))]
        p.sweep(line,[.005,.005],'MaderaAvellana',segments=4)

def joinery_block(f,x,y,z,w,h,d,mat,bevel=0):
    """Prisma definido por el centro de sus seis caras en los ejes del mueble."""
    if bevel:
        yaw=-math.degrees(math.atan2(f.ex.z,f.ex.x))
        bloque(f.p,f.q(x,y,z),(w,h,d),mat,bevel,giro=yaw)
    else:
        volume(f.p,f.q,x-w/2,x+w/2,y-h/2,y+h/2,z-d/2,z+d/2,mat)

def writing_desk(f,h):
    """Patas cuadradas, faldones de caja y espiga y tablero biselado a la misma cota."""
    p=f.p;q=f.q;w=f.w;d=f.d
    for x in (.095,w-.095):
        for z in (.082,d-.082):
            joinery_block(f,x,.5*(h-.06),z,.128,h-.06,.128,'MaderaTallada',.009)
            joinery_block(f,x,.056,z,.152,.112,.152,'TroncoArchivo',.013)
        joinery_block(f,x,h-.112,d*.5,.071,.11,d-.16,'MaderaAvellana')
        joinery_block(f,x,.226,d*.5,.069,.078,d-.12,'MaderaTallada')
    for z in (.08,d-.08):
        joinery_block(f,.5*w,h-.118,z,w-.15,.116,.074,'MaderaTallada')
        for x in (.098,w-.098):
            p.frustum(q(x,h-.116,z-.069),f.ez,.017,.017,.023,6,'CantoMadera')
    joinery_block(f,w*.50,.23,d*.53,w-.16,.063,.062,'TroncoArchivo')
    # Encaje oscuro bajo las juntas y listones macizos con bordes enrasados.
    joinery_block(f,w*.5,h-.048,d*.5,w+.035,.041,d+.052,'MaderaTallada')
    width=(d+.098)/4
    for row in range(4):
        z=-.049+(row+.5)*width
        joinery_block(f,w*.50,h-.038,z,w+.10,.076,width-.003,
                      ('MaderaAvellana','CantoMadera','MaderaAvellana','MaderaAvellana')[row],.010)

def bound_book(f,x,y,z,w,d,h,cloth):
    joinery_block(f,x,y+.5*h,z,w-.026,h-.015,d-.022,'PapelArchivo')
    for level in (y+.006,y+h-.006):
        joinery_block(f,x,level,z,w,.012,d,cloth)
    joinery_block(f,x-w*.5+.009,y+.5*h,z,.021,h,d,cloth)
    for zz in (-.25,.25):
        joinery_block(f,x-w*.5-.002,y+h*.5,z+d*zz,.01,h*.76,.016,'LatonArchivo')

def supply_table():
    f=Marco('Mesa_De_Registros',2.230118,.79)
    p=f.p;q=f.q;w=f.w;d=f.d;h=.81
    writing_desk(f,h)
    # Bastidor de doble cara fijado al borde de la mesa con dos escuadras.
    board_z=d-.105;left=.18*w;right=.83*w;bottom=h+.12;top=h+1.07
    for x in (left,right):
        joinery_block(f,x,(h+top)/2,board_z,.081,top-h,.084,'MaderaTallada',.006)
        beam(p,q(x,h+.008,board_z-.21),q(x,h+.254,board_z),.043,.044,'HierroForja')
    for y in (bottom,top):
        joinery_block(f,(left+right)*.5,y,board_z,right-left+.093,.070,.10,'MaderaAvellana',.009)
    for i in range(5):
        span=(right-left-.052)/5
        joinery_block(f,left+.026+(i+.5)*span,(top+bottom)/2,board_z,span-.003,top-bottom-.034,.048,
                      'TroncoArchivo' if i%3 else 'MaderaTallada')
    beam(p,q(left+.028,bottom+.055,board_z+.040),q(right-.027,top-.056,board_z+.040),.037,.048,'MaderaAvellana')
    notices=[(.13,.48,.190,.315,-5),(.36,.64,.235,.315,4),(.60,.42,.210,.335,-4),(.81,.57,.183,.30,5)]
    for i,(frac,elev,page_width,page_height,tilt) in enumerate(notices):
        cx=left+(right-left)*frac;cy=bottom+(top-bottom)*elev
        angle=math.radians(tilt)
        def sheet(u,v,s):
            return q(cx+u*math.cos(angle)-v*math.sin(angle),cy+u*math.sin(angle)+v*math.cos(angle),board_z-.035-s)
        pts=[sheet(page_width*a,page_height*b,.005) for a,b in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))]
        prism(p,pts,f.ez*.008,'MarfilArchivo' if i in (0,3) else 'PapelArchivo')
        for row in range(3):
            beam(p,sheet(-page_width*.33,.01-row*.033,.012),sheet(page_width*(.31 if row!=2 else .10),.01-row*.033,.012),.008,.006,'MaderaAvellana')
        p.frustum(sheet(0,.37*page_height,.016),-f.ez,.014,.011,.012,7,'LatonArchivo')
    for side in (0,1):
        for j in range(3+(side==0)):
            x=w*(.17 if side==0 else .86)+.013*math.sin(j*3)
            z=d*(.43 if side==0 else .50)+.014*math.cos(j*3)
            bound_book(f,x,h+.062*j,z,.32+.020*(j%2),.255,.062,
                       ('LomoOliva','LomoBorgona','MaderaTallada','CantoMadera')[(j+side)%4])
    paper(p,q,w*.48,h+.014,d*.30,.42,.264,931)
    p.frustum(q(w*.65,h+.003,d*.43),UP,.047,.052,.086,8,'HierroForja')
    p.frustum(q(w*.65,h+.083,d*.43),UP,.036,.036,.023,8,'LatonArchivo')

def chest():
    f=Marco('Arcon_De_Viveres',1.252032,.72)
    p=f.p;q=f.q;w=f.w;d=f.d;bottom=.087;rim=.568
    # Cuerpo de tablas y fondo cerrado. Las cuatro zapatas apoyan en y=0.
    joinery_block(f,.5*w,.5*(bottom+rim),.5*d,w-.039,rim-bottom,d-.034,'TroncoArchivo')
    for x in (.082,w-.082):
        for z in (.070,d-.070):
            joinery_block(f,x,.062,z,.154,.124,.135,'MaderaTallada',.012)
    for side,z in enumerate((0,d)):
        for i in range(6):
            dx=(w-.086)/6
            joinery_block(f,.043+(i+.5)*dx,.5*(bottom+rim),z,dx-.007,rim-bottom,.044,
                          ('MaderaTallada','MaderaAvellana','MaderaTallada','MaderaAvellana','MaderaAvellana','MaderaTallada')[(i+side)%6])
        for y in (bottom+.029,rim-.035):
            joinery_block(f,.5*w,y,z,w+.026,.074,.063,'MaderaAvellana',.008)
    for x in (0,w):
        for i in range(4):
            dz=(d-.043)/4
            joinery_block(f,x,.5*(bottom+rim),.022+(i+.5)*dz,.053,rim-bottom,dz-.006,
                          'MaderaAvellana' if i in (1,3) else 'MaderaTallada')
        for y in (bottom+.029,rim-.035):
            joinery_block(f,x,y,.5*d,.073,.074,d+.052,'CantoMadera',.007)
        for z in (.018,d-.018):
            joinery_block(f,x,.5*(bottom+rim),z,.082,rim-bottom,.075,'MaderaTallada',.006)
    # En los testeros, dos diagonales amarran los montantes a las traviesas del fondo.
    for x,sign in ((0,-1),(w,1)):
        for z_a,z_b in ((.060,d*.42),(d-.060,d*.58)):
            beam(p,q(x+sign*.029,bottom+.083,z_a),q(x+sign*.029,rim-.088,z_b),.032,.048,'CantoMadera')
    for z,sign in ((0,-1),(d,1)):
        for xx in (.05,w-.05):
            joinery_block(f,xx,bottom+.084,z+sign*.037,.068,.085,.019,'HierroForja',.005)
            p.frustum(q(xx,bottom+.085,z+sign*.046),sign*f.ez,.013,.010,.011,6,'LatonArchivo')
    # Tapa de duelas longitudinales sobre testeros curvos de madera maciza.
    lo=-.035;hi=d+.035
    lid=lambda t:rim+.051+.123*(1-(2*t-1)**2)
    profile=[(lo,rim+.008),(hi,rim+.008)]+[(lo+(hi-lo)*i/8,lid(i/8)) for i in range(8,-1,-1)]
    prism(p,[q(-.033,y,z)for z,y in profile],f.ex*(w+.066),'MaderaTallada')
    for i in range(6):
        a=i/6+.002;b=(i+1)/6-.002
        pts=[q(x,lid(t)+.009,lo+t*(hi-lo))for x,t in ((-.048,a),(w+.048,a),(w+.048,b),(-.048,b))]
        prism(p,pts,-UP*.018,'CantoMadera' if i in (1,4) else 'MaderaAvellana')
    # Los flejes siguen toda la sección de la tapa y terminan en las bisagras de atrás.
    for x in (w*.195,w*.805):
        width=.057
        for j in range(8):
            a=j/8;b=(j+1)/8
            face=[q(xx,lid(t)+.023,lo+t*(hi-lo))for xx,t in ((x-width/2,a),(x+width/2,a),(x+width/2,b),(x-width/2,b))]
            prism(p,face,-UP*.017,'HierroForja')
        for z,sign in ((lo,-1),(hi,1)):
            top=lid(0)+.023
            joinery_block(f,x,(rim-.16+top)/2,z,.057,top-(rim-.16),.030,'HierroForja')
            for yy in (rim-.104,rim+.027):
                p.frustum(q(x,yy,z+sign*.014),sign*f.ez,.014,.011,.010,6,'LatonArchivo')
        p.frustum(q(x-.053,rim+.010,hi+.022),f.ex,.023,.023,.106,9,'HierroForja')
    # Cerradura y tiradores abatibles. Las asas tienen espacio real para la mano.
    mid=w*.5
    plate=[(-.060,.555),(-.060,.465),(-.034,.432),(.034,.432),(.060,.465),(.060,.555)]
    prism(p,[q(mid+x,y,lo-.015) for x,y in plate],-f.ez*.018,'LatonArchivo')
    joinery_block(f,mid,.575,lo-.005,.047,.132,.043,'HierroForja',.004)
    p.frustum(q(mid,.488,lo-.036),-f.ez,.022,.018,.012,8,'TroncoArchivo')
    for x,sign in ((0,-1),(w,1)):
        for z in (.5*d-.110,.5*d+.110):
            p.frustum(q(x+sign*.038,.38,z),f.ex*sign,.035,.027,.020,7,'HierroForja')
        path=[q(x+sign*off,y,.5*d+offset)for off,y,offset in
              ((.050,.38,-.110),(.085,.365,-.113),(.096,.312,-.093),(.096,.306,.093),(.085,.365,.113),(.050,.38,.110))]
        p.sweep(path,[.014]*len(path),'HierroForja',segments=6,smooth=True)

def scroll(p,at,direction,length,radius):
    direction=Vector(direction).normalized()
    p.frustum(at,direction,radius,radius*.94,length,10,'PapelArchivo')
    p.frustum(at-direction*.005,direction,radius*.72,radius*.72,.006,10,'MaderaAvellana')
    p.frustum(at-direction*.009,direction,radius*.41,radius*.41,.007,10,'PapelArchivo')
    for k in (.49,):
        p.frustum(at+direction*(length*k),direction,radius*1.014,radius*1.014,.022,10,'TelaGranate')

def scroll_table():
    f=Marco('Mesa_De_Pergaminos',2.203281,.86)
    p=f.p;q=f.q;w=f.w;d=f.d;h=.76
    writing_desk(f,h)
    # Dos paquetes de legajos descansan en un estante inferior corrido.
    joinery_block(f,w*.5,.209,d*.5,w-.15,.052,.65*d,'MaderaAvellana',.007)
    for idx in range(2):
        x0=(.16+.42*idx)*w;z0=.29*d;cw=.50;cd=.325;ch=.323
        elevated=lambda u,y,v:q(u,.235+y,v)
        crate(p,elevated,x0,z0,cw,cd,ch)
        joinery_block(f,x0+cw*.5,.235+ch-.022,z0+cd*.5,cw-.051,.037,cd-.018,'MaderaAvellana')
    # Los dos rollos inferiores tocan la mesa; el tercero apoya sobre ambos.
    for z in (.18,.327):
        scroll(p,q(.09*w,h+.076,z),f.ex,.54,.076)
    scroll(p,q(.09*w+.025,h+.076+.131,.2535),f.ex,.49,.075)
    paper(p,q,.65*w,h+.013,d*.28,.50,.32,14)
    bound_book(f,.46*w,h,d*.75,.37,.24,.057,'LomoIndigo')
    bound_book(f,.465*w,h+.057,d*.74,.34,.235,.054,'MaderaAvellana')
    # La esquina trasera derecha aloja la candela independiente del constructor.

def volume(p,q,x0,x1,y0,y1,z0,z1,mat):
    panel(p,q,x0,x1,y0,y1,z0,z1-z0,mat)

def shelf(p,q,start,width,seed):
    rng=random.Random(seed); ink=['LomoIndigo','LomoOliva','MaderaTallada','LomoBorgona','CantoMadera']
    height=2.11; depth=.44
    panel(p,q,start,start+width,.04,height,.005,.085,'TroncoArchivo')
    n=max(2,round(width/1.07))
    for bay in range(n+1):
        x=start+width*bay/n
        volume(p,q,x-.038,x+.037,.06,height,-depth,0,'MaderaAvellana')
    for row,by in enumerate((.12,.59,1.09,1.57,2.055)):
        volume(p,q,start-.036,start+width+.036,by,by+.045,-depth-.029,.006,'MaderaAvellana')
        if row==4:break
        for col in range(n):
            lo=start+width*col/n+.08
            hi=start+width*(col+1)/n-.08
            x=lo+rng.uniform(.005,.07)
            if (row+col+seed)%5==0:
                # Bultos horizontales enlazados y documentos agrupados.
                for j in range(3+(row+col)%2):
                    ww=min(.49,hi-x-.035)
                    yy=by+.05+j*.065
                    volume(p,q,x,x+ww,yy,yy+.045,-depth+.035,-.09,'PapelArchivo')
                    volume(p,q,x-.008,x+ww+.015,yy-.010,yy+.005,-depth+.017,-.073,ink[(j+col)%5])
                continue
            while x<hi-.092:
                thick=rng.uniform(.065,.14);h=rng.uniform(.225,.37);z=-depth+rng.uniform(.014,.09)
                if x+thick>hi:break
                # Una encuadernación rígida apoya sobre la balda. El lomo y las
                # tapas tienen fondo real y las páginas cierran el corte superior.
                bottom=by+.055; top=by+h; back=-.032
                cover=rng.choice(ink)
                for axis,vertices in (
                    ((0,0,-1),[(x,bottom,z),(x+thick,bottom,z),(x+thick,top,z),(x,top,z)]),
                    ((-1,0,0),[(x,bottom,z),(x,top,z),(x,top,back),(x,bottom,back)]),
                    ((1,0,0),[(x+thick,bottom,z),(x+thick,bottom,back),(x+thick,top,back),(x+thick,top,z)])):
                    backed_face(p,[q(*v)for v in vertices],q(*axis)-q(0,0,0),cover)
                pages=[q(x,top,z),q(x+thick,top,z),q(x+thick,top,back),q(x,top,back)]
                backed_face(p,pages,UP,'PapelArchivo')
                if thick>.09 and rng.random()<.48:
                    gold=[q(u,v,z-.001)for u,v in ((x+.012,top-.064),(x+thick-.01,top-.064),
                          (x+thick-.01,top-.047),(x+.012,top-.047))]
                    backed_face(p,gold,q(0,0,-1)-q(0,0,0),'LatonArchivo')
                x+=thick+rng.uniform(.006,.018)
                if rng.random()<.14:x+=rng.uniform(.035,.10)

def library_wall(p,q,w,h0,h1,seed):
    rng=random.Random(seed)
    h=lambda x:h0+(h1-h0)*x/w
    pts=[q(0,0,0),q(w,0,0),q(w,h1,0),q(0,h0,0)]
    prism(p,pts,q(0,0,.14)-q(0,0,0),'MaderaTallada')
    for xx in (0,w*.24,w*.49,w*.75,w):
        timber(p,q,xx,.015,xx,h(xx),-.045,.177)
    for by in (.13,2.22):timber(p,q,0,by,w,by,-.07,.167)
    for j in range(4):
        a=w*j/4;b=w*(j+1)/4
        timber(p,q,a,2.25,b,h(b)-.093,-.09,.113)
        if j%2==1:
            timber(p,q,a,h(a)-.12,b,2.25,-.09,.089)
    shelf(p,q,.18,w-.36,seed)

def library_gallery(p,joined,wall_end,w,rear,corner_at_end):
    """Revestimiento interior. Cada cara de relieve apoya sobre un muro con grosor."""
    # El tabique llega a z=.14 y el paramento trasero arranca en z=rear-.135.
    # Ambos revestimientos sobresalen hasta 4,6 cm. El centro conserva más de 1 m.
    partitions=(lambda x,y,d:joined(x,y,.14+d),
                lambda x,y,d:joined(x,y,rear-.135-d))
    def trim(q,x0,x1,y0,y1,z,depth,mat):
        # La contracara del relieve queda contra un muro continuo. Sólo la
        # tapa y los cuatro cantos expuestos contribuyen a la geometría.
        front=z+depth
        outline=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
        corners=[q(x,y,h) for h in (z,front) for x,y in outline]
        normal=q(0,0,1)-q(0,0,0)
        backed_face(p,corners[4:],normal,mat)
        for i in range(4):
            j=(i+1)%4
            direction=(corners[i]+corners[j]-corners[(i+2)%4]-corners[(i+3)%4])*.5
            backed_face(p,[corners[i],corners[j],corners[j+4],corners[i+4]],direction,mat)
    def inset(q,shape,s,mat):
        backed_face(p,[q(x,y,s) for x,y in shape],q(0,0,1)-q(0,0,0),mat)
    def rect(q,x0,x1,y0,y1,s,mat):
        inset(q,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)],s,mat)
    start=.20;end=w-.20;bays=4 if corner_at_end else 3
    for side,q in enumerate(partitions):
        for lo,hi,offset,mat in ((.033,.205,.034,'TroncoArchivo'),(.205,.222,.044,'CantoMadera'),
                                (.222,.53,.016,'MaderaTallada'),(.53,.567,.042,'MaderaAvellana'),
                                (1.57,1.62,.032,'MaderaAvellana')):
            trim(q,start,end,lo,hi,.001,offset-.001,mat)
        for i in range(bays+1):
            x=start+(end-start)*i/bays
            trim(q,x-.036,x+.036,.19,1.96,.014,.030,'TroncoArchivo')
            trim(q,x-.057,x+.057,1.57,1.65,.027,.019,'CantoMadera')
            if i==bays:continue
            j=i+side+int(corner_at_end)
            center=x+(end-start)/bays*.5
            # Cuarterón bajo de roble con junta rebajada y moldura clara.
            rect(q,x+.075,x+(end-start)/bays-.075,.255,.495,.018,'TroncoArchivo')
            rect(q,x+.091,x+(end-start)/bays-.091,.277,.473,.0195,'MaderaAvellana')
            if j%3==0:
                # Avisos del archivo, copiadas a mano sobre un tablón de marco biselado.
                trim(q,center-.28,center+.28,.73,1.35,.003,.024,'TroncoArchivo')
                rect(q,center-.254,center+.254,.751,1.328,.029,'LomoIndigo')
                for k in (0,1):
                    xx=center-.208+k*.207;y=.824+.095*k
                    inset(q,[(xx-.018,y),(xx+.141,y+.014),(xx+.164,y+.316),(xx+.002,y+.313)],
                          .032,'MarfilArchivo' if k else 'PapelArchivo')
                    for n in range(3):
                        rect(q,xx+.018,xx+.113-.012*(n%2),y+.208-n*.04,y+.217-n*.04,.034,'EmulsionSepia')
                    inset(q,[(xx+.083,y+.07),(xx+.100,y+.05),(xx+.119,y+.073),(xx+.101,y+.09)],
                          .034,'LomoBorgona')
            elif j%3==1:
                # Pendón de sala. La bisagra de latón queda por debajo de la carrera.
                cx=center;top=1.46;bottom=.75
                trim(q,cx-.225,cx+.225,top,top+.03,.013,.027,'LatonArchivo')
                inset(q,[(cx-.148,top),(cx+.148,top),(cx+.148,bottom+.10),(cx,bottom),(cx-.148,bottom+.10)],
                      .024,'TelaGranate' if corner_at_end else 'LomoIndigo')
                for sign in (-1,1):
                    inset(q,[(cx,bottom+.25),(cx+sign*.092,bottom+.38),
                             (cx+sign*.083,bottom+.405),(cx,bottom+.30)],.026,'FlorEstandarte')
                rect(q,cx-.012,cx+.012,bottom+.15,top-.10,.027,'LatonArchivo')
            else:
                # Armario empotrado de legajos. El marco, los cajones y los rótulos
                # quedan debajo de las molduras salientes y despejan la vuelta.
                trim(q,center-.26,center+.26,.65,1.27,.001,.023,'TroncoArchivo')
                for k in range(3):
                    yy=.679+k*.185
                    rect(q,center-.237,center+.237,yy,yy+.154,.026,'MaderaAvellana')
                    rect(q,center-.090,center+.090,yy+.071,yy+.121,.029,'LatonArchivo')
                    rect(q,center-.067,center+.067,yy+.079,yy+.112,.031,'PapelArchivo')
                    rect(q,center-.05,center+.05,yy+.038,yy+.050,.032,'HierroForja')
    for j in range(1,bays+1):
        x=start+(end-start)*(j-.5)/bays
        # Filete de latón y flor de cuatro puntas en la piedra. El motivo
        # sobresale 6 mm y comparte la misma rasante del piso transitable.
        floor=lambda a,d:joined(a,.006,d)
        for sign in (-1,1):
            depth=.685+sign*.28
            backed_face(p,[floor(x+dx,depth+dz) for dx,dz in ((-.32,0),(0,-.017),(.32,0),(0,.017))],
                        UP,'LatonArchivo')
        for dx,dz in ((.09,0),(0,.085),(-.09,0),(0,-.085)):
            backed_face(p,[floor(x,.685),floor(x+.50*dx-.25*dz,.685+.50*dz+.25*dx),
                           floor(x+dx,.685+dz),floor(x+.50*dx+.25*dz,.685+.50*dz-.25*dx)],
                        UP,'PiedraClaraArchivo')
    # Contracara del portal. Las dos jambas conservan el hueco original de 84 cm.
    for u in (.230,1.171):
        trim(wall_end,u-.044,u+.044,.015,1.239,.145,.035,'MaderaTallada')
        trim(wall_end,u-.052,u+.052,1.194,1.24,.15,.042,'LatonArchivo')
    center=.70;spring=1.23
    for i in range(11):
        a=math.pi*i/11+.004;b=math.pi*(i+1)/11-.004
        outline=[wall_end(center+r*math.cos(t),spring+r*math.sin(t),.152)
                 for t,r in ((a,.429),(a,.509),(b,.509),(b,.429))]
        prism(p,outline,wall_end(0,0,.181)-wall_end(0,0,.152),
              'CantoMadera' if i in (2,5,8) else 'MaderaTallada')


def library_wing(p,q,w,corner_at_end,other_normal,seed):
    """Ala de lectura. Un tabique con el estante separa la galería exterior y el pasillo posterior."""
    rng=random.Random(seed)
    base=q(0,0,0);forward=(q(w,0,0)-base).normalized()
    out=(q(0,0,1)-base).normalized()
    # Unión a inglete entre las dos alas. Los dos faldones tienen una misma limahoya
    # sobre la bisectriz. No hay dos tejados cruzados en la esquina del archivo.
    bisector=(out+other_normal)/(1+out.dot(other_normal))
    def joined(x,y,z):
        amount=(x/w if corner_at_end else 1-x/w)*(bisector-out).dot(forward)*z
        return q(x+amount,y,z)
    rear=2.28
    front=-.86
    outer_x=0 if corner_at_end else w
    def roof_at(x,z,th=0):
        crest=.17
        frac=(z-front)/(crest-front) if z<crest else (rear+.17-z)/(rear+.17-crest)
        return joined(x,2.77+.87*frac+th,z)
    # Cierre exterior de mampostería. Las jambas y aspilleras se adosan hacia
    # fuera. El pasillo se abre por el testero, a la altura de las losas.
    rear_face=lambda u,y,off: joined(u,y,rear-off)
    panel(p,rear_face,0,w,-.38,2.81,0,.135,'CalRosa')
    for by in (.18,1.98,2.63):
        timber(p,rear_face,0,by,w,by,-.052,.119)
    n=max(3,round(w/1.18))
    for i in range(n+1):
        xx=w*i/n
        timber(p,rear_face,xx,-.05,xx,2.73,-.071,.131)
        if i==n:continue
        span=w/n
        if i%2:
            arch_window(p,rear_face,xx+.5*span,.84,min(.64,.67*span),.88,-.085)
        else:
            timber(p,rear_face,xx+.10,.34,xx+span-.10,1.37,-.074,.084)
    # Cimientos, suelo de losas interior y retornos de espesor bajo cada cornisa.
    for a,b in ((front+.14,0),(.03,rear)):
        strip=[joined(x,-.003,z)for x,z in ((0,a),(w,a),(w,b),(0,b))]
        prism(p,strip,-UP*.125,'PiedraCeniza')
    xx=outer_x
    wall_end=lambda z,y,dep: joined(xx+(dep if corner_at_end else -dep),y,z)
    # Dos testeros con sus dinteles y un hueco real; el lector conserva la entrada
    # por el atrio. El hueco comunica las calles con el pasillo tras los estantes.
    opening=(.28,1.12)
    gallery_wall(p,wall_end,rear,2.75,opening,1.65,'CalSombra')
    library_gallery(p,joined,wall_end,w,rear,corner_at_end)
    for sz in (.08,rear-.035):
        timber(p,wall_end,sz,.05,sz,2.72,-.047,.119)
    arch_stones(p,wall_end,.70,0,.90,1.65,-.060,.091)
    # El arco se remata con dos enjutas arriba de la imposta.
    radius=.42; spring=1.65-radius
    for sign in (-1,1):
        arc=[(.70+sign*radius,spring),(.70+sign*radius,1.65),(.70,1.65)]
        arc.extend([(.70+sign*radius*math.cos(t*math.pi/14),spring+radius*math.sin(t*math.pi/14))for t in range(6,0,-1)])
        prism(p,[wall_end(u,h,0)for u,h in arc],wall_end(0,0,.14)-wall_end(0,0,0),'CalSombra')
    shape=[joined(xx,2.75,front),joined(xx,2.75,rear+.17),roof_at(xx,.17,-.03)]
    prism(p,shape,forward*(.115 if corner_at_end else -.115),'CalSombra')
    beam(p,roof_at(xx,front,-.045),roof_at(xx,.17,-.045),.112,.14,'MaderaAvellana')
    beam(p,roof_at(xx,.17,-.045),roof_at(xx,rear+.17,-.045),.112,.14,'MaderaAvellana')
    beam(p,joined(xx,2.70,front),joined(xx,2.70,rear+.17),.128,.14,'MaderaTallada')
    beam(p,joined(xx,2.70,.17),roof_at(xx,.17,-.05),.094,.10,'MaderaTallada')
    # La galería deja pasos entre pies derechos, dimensionados para el gato 0,85 m.
    for xx in (outer_x, w*.40 if corner_at_end else w*.59):
        post=joined(xx,0,front+.07)
        p.frustum(post,UP,.134,.105,.19,8,'PiedraCeniza')
        beam(p,post+UP*.16,joined(xx,2.70,front+.07),.13,.125,'MaderaTallada')
        side=1 if xx==0 else -1
        beam(p,joined(xx,2.27,front+.07),joined(xx+side*.43,2.68,front+.07),.082,.092,'MaderaAvellana')
    for za,zb in ((front,.17),(rear+.17,.17)):
        strips=max(3,round(abs(za-zb)/.39));cols=max(5,round(w/.57))
        # Cada ala tiene faldones planos apoyados en correas. Una cama de
        # tablazón continua cierra también por abajo y recibe las tejas.
        plane=[roof_at(x,z,-.026)for x,z in ((0,za),(w,za),(w,zb),(0,zb))]
        prism(p,plane,-UP*.09,'MaderaTallada')
        for j in range(n+1):
            xx=w*j/n
            beam(p,roof_at(xx,za,-.12),roof_at(xx,zb,-.12),.09,.12,'TroncoArchivo')
        for i in range(strips):
            z0=za+(zb-za)*i/strips;z1=za+(zb-za)*min(1,(i+1.11)/strips)
            for j in range(-1,cols):
                x0=max(0,(j+.5*(i%2))*w/cols)
                x1=min(w,(j+1+.5*(i%2))*w/cols)
                if x1-x0<.06:continue
                lift=rng.uniform(.012,.032)
                poly=[roof_at(x,z,lift)for x,z in ((x0,z0+.017),(x1,z0),(x1-.008,z1),(x0+.005,z1))]
                prism(p,poly,-UP*.037,rng.choice(('PizarraNoche','PizarraAzul','PizarraAzul','PizarraPolvo')))
        beam(p,roof_at(0,za,-.075),roof_at(w,za,-.075),.155,.17,'MaderaAvellana')
    for i in range(n*2):
        a=w*i/(n*2);b=w*(i+1)/(n*2)-.009
        beam(p,roof_at(a,.17,.024),roof_at(b,.17,.024),.145,.139,'PizarraPolvo' if i%4==1 else 'PizarraAzul')

def library_roof_lantern(p,joint,front,across):
    """Buhardilla del encuentro. Los dos faldones de la L conservan aleros y caballetes a nivel."""
    q=lambda x,y,z:joint+across*x+UP*y-front*z
    width=1.96;half=width*.5;base=2.99;eave=3.72;apex=4.50;rear=1.39
    def face(gable,light):
        pts=[gable(-half,base,0),gable(half,base,0),gable(half,eave,0),
             gable(0,apex,0),gable(-half,eave,0)]
        prism(p,pts,gable(0,0,.095)-gable(0,0,0),'CalSombra')
        for x in (-half+.04,half-.04):
            beam(p,gable(x,base,-.016),gable(x,eave,-.016),.10,.11,'TroncoArchivo')
            beam(p,gable(x,eave,-.018),gable(0,apex,-.018),.10,.105,'TroncoArchivo')
        beam(p,gable(-half,base+.06,-.041),gable(half,base+.06,-.041),.12,.13,'MaderaAvellana')
        if light:
            # Tres lancetas del archivo, con tracería que dibuja el frontón
            # desde la calle. El cristal apoya en un marco con fondo.
            for x,h in ((-.44,.53),(0,.81),(.44,.53)):
                bottom=3.26;wo=.31;yy=bottom+h;gw=wo*.5
                contour=[(x-gw,bottom),(x+gw,bottom),(x+gw,yy-.16),(x,yy),(x-gw,yy-.16)]
                glass=[gable(u,v,-.060)for u,v in contour]
                prism(p,glass,gable(0,0,.035)-gable(0,0,0),'CristalMiel')
                for i in range(len(contour)):
                    u,v=contour[i];u2,v2=contour[(i+1)%len(contour)]
                    beam(p,gable(u,v,-.082),gable(u2,v2,-.082),.042,.045,'MaderaTallada')
                beam(p,gable(x,bottom,-.093),gable(x,yy-.02,-.093),.026,.03,'TroncoArchivo')
            beam(p,gable(-.81,3.21,-.09),gable(.81,3.21,-.09),.097,.13,'CantoMadera')
        else:
            beam(p,gable(0,eave-.15,-.025),gable(0,apex-.06,-.025),.10,.12,'TroncoArchivo')
    face(q,True)
    face(lambda x,y,z:q(-x,y,rear-z),False)
    for sign in (-1,1):
        pts=[q(sign*half,y,z)for y,z in ((base,0),(eave,0),(eave,rear),(base,rear))]
        prism(p,pts,-across*sign*.10,'CalRosa')
        for z in (.03,rear*.51,rear-.03):
            beam(p,q(sign*(half+.023),base,z),q(sign*(half+.023),eave,z),.089,.094,'MaderaTallada')
        def point(x,z,dy=0):
            return q(sign*x,apex+(eave-apex)*x/half+dy,z)
        roof=[point(x,z)for x,z in ((0,-.12),(half+.10,-.12),(half+.10,rear+.12),(0,rear+.12))]
        prism(p,roof,-UP*.075,'PizarraNoche')
        for row in range(3):
            x1=(half+.10)*row/3;x2=(half+.10)*min(1,(row+1.06)/3)
            for col in range(-1,3):
                t0=max(0,(col+.5*(row%2))/3);t1=min(1,(col+1+.5*(row%2))/3)
                if t1<=t0:continue
                z0=-.12+(rear+.24)*t0+.006;z1=-.12+(rear+.24)*t1-.006
                tile=[point(x,z,.020+.007*((row+col)%2))for x,z in ((x1,z0),(x2,z0+.018),(x2,z1),(x1,z1))]
                prism(p,tile,-UP*.030,('PizarraAzul','PizarraNoche','PizarraPolvo')[(col+row)%3])
        beam(p,point(half+.09,-.13,-.056),point(half+.09,rear+.12,-.056),.121,.115,'MaderaAvellana')
    beam(p,q(0,apex+.016,-.14),q(0,apex+.016,rear+.13),.12,.145,'PizarraAzul')

def library():
    p=piece('Lector_Del_Archivo')
    # Dos crujías a 90°. Sus medianeras comparten el vértice y la limahoya.
    L,R,rear=7.1800,6.5153,2.28
    corner=V((L-rear)*.5,0,(R-rear)*.5)
    def l(x,y,z):return corner+V(x-L,y,z)
    def r(x,y,z):return corner+V(z,y,-x)
    # El cuerpo del muro queda por debajo de la cumbrera de las alas.
    library_wall(p,l,L,3.22,3.22,9331);library_wall(p,r,R,3.22,3.22,1642)
    nl=(l(0,0,1)-l(0,0,0)).normalized();nr=(r(0,0,1)-r(0,0,0)).normalized()
    library_wing(p,l,L,True,nr,1632)
    library_wing(p,r,R,False,nl,3328)
    toward=-(nl+nr).normalized()
    # El testero del lucernario queda justo detrás de la última línea de postes.
    axis=V(-toward.z,0,toward.x)
    library_roof_lantern(p,l(L,0,0)+toward*.83,toward,axis)
    # Ventanas altas en la galería, escalera de mano y papeles sujetos a la estantería.
    for i in range(3):
        x=L*(.20+i*.075)
        arch_window(p,l,x,2.30,.39,.66,-.09)
    at=.44*L
    for j in (-1,1):
        beam(p,l(at+j*.175,.025,-.72),l(at+j*.175,2.31,-.42),.048,.045,'CantoMadera')
    for j in range(9):
        y=.17+j*.224;z=-.72+.30*y/2.31
        beam(p,l(at-.169,y,z),l(at+.169,y,z),.032,.033,'MaderaAvellana')
    for i in range(3):
        x=L*(.70+i*.04);y=.91+.17*(i%2)
        panel(p,l,x,x+.15,y,y+.25,-.465,.008,'MarfilArchivo')
    banner(p,l,.09,2.65,.53,1.38,-.52)
    banner(p,r,R-.075,2.39,.54,1.47,-.50)
    lantern(p,l(.14*L,1.58,-.49),.37)
    lantern(p,r(.70*R,.93,-.49),.46)
    # Durmiente entre los pares sobre la ventana central: recibe la placa
    # del péndulo sin cargar los cristales del lucernario.
    poste=l(L,0,0)+toward*.83
    beam(p,poste+axis*.39+UP*4.265+toward*.061,
           poste-axis*.39+UP*4.265+toward*.061,.197,.125,'TroncoArchivo')
    # Cerchas altas que asoman bajo la cumbrera, con tornapuntas curvos.
    for q,xa,xb in ((l,L*.65,L),(r,0,R*.44)):
        beam(p,q(xa,2.70,-.14),q(xb,3.24,-.14),.11,.12,'TroncoArchivo')
        curve=[q(xa,2.25,-.15),q(xa+.056*(xb-xa),2.65,-.15),q(xa+.31*(xb-xa),3.05,-.15),q(xb,3.21,-.15)]
        tubo(p,curve,[.103,.095,.077,.063],'MaderaAvellana',pasos=3,segmentos=6)

def armillary():
    p=piece('Armilar_Del_Lector')
    # El origen es la placa atornillada al lucernario, no el suelo tres metros más abajo.
    voladizo=2.8546
    def q(x,y,z):return V(x,y-4.01,z-voladizo)
    orb=q(0,3.04,0)
    elipsoide(p,orb,(.166,.171,.166),'LatonLuz',relieve=.015,subdiv=2)
    # Los planos se cortan por el mismo centro. El anillo ecuatorial queda oblicuo.
    axes=[(V(.79,.39,.46),V(-.31,.27,.94),.93,.044),
          (V(.17,0,.985),UP,.81,.031),
          (V(.83,0,-.56),V(.20,.91,.33),.694,.031)]
    for n,(h,v,radius,g) in enumerate(axes):
        h=h.normalized();v=(v-h*h.dot(v)).normalized(); pts=[]
        for i in range(46):
            a=i*math.tau/45
            pts.append(orb+radius*(h*math.cos(a)+v*math.sin(a)))
        p.sweep(pts,[g]*len(pts),'LatonLuz' if n==0 else 'LatonArchivo',segments=6,smooth=True)
        for i in (0,13,27):elipsoide(p,pts[i],(.040,.049,.043),'LatonLuz',subdiv=1)
    p.frustum(orb-UP*.92,UP,.063,.030,1.88,8,'LatonArchivo')
    for yy,rad in ((2.04,.071),(2.14,.123),(3.92,.066)):
        p.frustum(q(0,yy,0),UP,rad,rad*.7,.075,8,'LatonLuz')
    p.frustum(q(0,1.88,0),UP,.01,.061,.17,6,'LatonArchivo')
    # Soporte en voladizo de dos pletinas y dos diagonales ancladas al muro.
    bloque(p,(0,.255,.012),(.49,.33,.095),'HierroForja',.021)
    for side in (-1,1):
        for height in (.14,.37):
            p.frustum(V(side*.179,height,-.073),V(0,0,1),.038,.038,.05,6,'LatonArchivo')
        beam(p,V(side*.166,.37,-.043),q(side*.057,4.31,.055),.045,.078,'HierroForja')
        beam(p,V(side*.165,.135,-.041),q(side*.094,4.33,1.14),.042,.068,'HierroForja')
    beam(p,q(-.087,4.31,.032),q(.087,4.31,.032),.06,.074,'HierroForja')
    p.frustum(q(0,3.96,0),UP,.021,.021,.36,8,'LatonArchivo')

def pedestal(name,variant):
    p=piece(name)
    q=V
    def base(by,thick,width,depth,mat):
        prism(p,[q(x,by,z)for x,z in ((-width/2,-depth/2),(width/2,-depth/2),(width/2,depth/2),(-width/2,depth/2))],UP*thick,mat)
    base(0,.12,.87,.75,'MorteroArchivo');base(.12,.068,.78,.69,'LatonArchivo')
    base(.18,.77,.65,.55,'PiedraMalva');base(.95,.081,.77,.68,'PiedraClaraArchivo')
    base(1.03,.041,.75,.66,'LatonLuz')
    # Detrás se accede al mecanismo del libro. Boca de registro, dos bisagras
    # y cierre excéntrico. Las chapas de esquina pasan de la trasera al lateral.
    back=lambda x,y,z:V(-x,y,.275-z)
    panel(p,back,-.222,.222,.30,.82,-.018,.028,'MorteroArchivo')
    panel(p,back,-.196,.196,.326,.794,-.030,.026,'PiedraCeniza')
    for x in (-.129,.129):
        p.frustum(back(x,.351,-.047),V(1,0,0),.023,.023,.064,8,'LatonArchivo')
    bloque(p,back(.114,.681,-.040),(.072,.040,.028),'LatonArchivo',.005)
    for sign in (-1,1):
        side=lambda z,y,off:V(sign*(.325-off),y,z)
        for z in (-.246,.246):
            panel(p,side,z-.022,z+.022,.213,.924,-.012,.015,'PiedraClaraArchivo')
            for y in (.277,.846):
                p.frustum(side(z,y,-.026),V(-sign,0,0),.019,.019,.020,6,'LatonArchivo')
        panel(p,side,-.201,.201,.47,.54,-.007,.014,'PiedraCeniza')
        for x in range(variant+1):
            z=-.045*variant+.090*x
            p.frustum(side(z,.505,-.022),V(-sign,0,0),.023,.023,.015,6,'LatonArchivo')
    # Ranura de recuerdo en el frente; tres escenas: éxodo, reparación y despedida.
    panel(p,q,-.245,.245,.31,.84,-.295,.025,'LatonArchivo')
    panel(p,q,-.198,.198,.363,.79,-.315,.011,'CristalAmbar')
    def twig(a,b,width):timber(p,q,a[0],a[1],b[0],b[1],-.338,width,'HierroForja')
    if variant==1:
        twig((-.105,.42),(.108,.70),.032);twig((-.095,.68),(.115,.45),.028)
        twig((.072,.68),(.13,.72),.034);twig((-.111,.71),(-.054,.661),.032)
    else:
        twig((0,.407),(0,.705),.038)
        for s in (-1,1):
            twig((0,.54),(s*.090,.65),.028);twig((s*.09,.65),(s*.115,.68),.017)
            if variant==0:twig((s*.053,.607),(s*.044,.69),.018)
    # Cuna del atril. Las cuñas de nogal cargan el canto posterior del libro;
    # ambas tapas descansan sobre el tablero inclinado desde el lomo hasta el borde.
    for x in (-.18,.18):
        prism(p,[q(x-.028,1.064,-.196),q(x-.028,1.064,.175),q(x-.028,1.137,.175)],V(.056,0,0),'MaderaTallada')
    for sign in (-1,1):
        tapa=[q(0,1.035,-.207),q(sign*.249,1.067,-.249),q(sign*.249,1.159,.202),q(0,1.133,.182)]
        prism(p,tapa,-UP*.019,'LomoBorgona')
    # Libro abierto con páginas inclinadas y dos líneas en cada cara.
    for s in (-1,1):
        verts=[q(s*.237,1.10,-.24),q(0,1.065,-.20),q(0,1.17,.18),q(s*.237,1.20,.20)]
        prism(p,verts,-UP*.042,'MarfilArchivo')
        for k in range(3):
            y=1.112+.019*k
            beam(p,q(s*.044,y,-.062+k*.066),q(s*.191,y+.021,-.062+k*.066),.009,.006,'LatonArchivo')

def gate():
    p=piece('Porton_De_Raices')
    # El umbral sigue en el plano del herraje; el pivote corresponde al centro del paso.
    q=lambda x,y,z:V(x,y,z-1.35)
    cx=0;y=.035;w=2.58;h=3.12;r=w/2;s=y+h-r
    arch_stones(p,q,cx,y,w+.15,h+.095,-.02,.29)
    arc_bar(p,q,0,y,w,h,-.09,.064,'HierroForja')
    for side in (-1,1):
        # Barras de hierro verticales, raíz central viva, follaje heráldico.
        for i in range(1,7):
            xx=side*r*i/7;hh=s+math.sqrt(r*r-xx*xx)-.04
            timber(p,q,xx,.08,xx,hh,-.072,.036,'HierroForja')
        for k in range(5):
            yy=.22+k*.29;xx=.32+k*.142
            endx=min(r-.05,.54+.29*k)
            high=min(s+math.sqrt(max(0,r*r-endx*endx))-.055,yy+.91+.10*k)
            path=[q(side*.042,yy-.035,-.126),q(side*.095,yy+.21,-.141),
                  q(side*(endx*.53),yy+.49,-.155),q(side*(endx*.81),high-.15,-.149),q(side*endx,high,-.125)]
            tubo(p,path,[.102-.008*k,.093-.009*k,.072-.006*k,.037,.016],'TroncoArchivo',pasos=2,segmentos=6)
            for j in (2,3):
                bud=path[j]
                for sidebud in (-1,1):
                    top=bud+V(side*(.182 if sidebud==1 else -.047),.23+.09*(j%2),-.002)
                    if top.y>s+math.sqrt(max(0,r*r-top.x*top.x))-.045:continue
                    tubo(p,[bud,bud+V(side*.075,.11,0),top],[.039,.029,.011],'HierroForja',pasos=1,segmentos=4)
                    towards=V(side*(.060 if sidebud==1 else -.045),.091,0)
                    leaf=[top-towards,top+V(-towards.y,0,-.018)*.40,top+towards,top+V(towards.y,0,-.018)*.40]
                    prism(p,leaf,V(0,0,.031),'TroncoArchivo')
        tubo(p,[q(side*.042,.04,-.14),q(side*.053,.84,-.155),q(side*.12,1.55,-.13),q(side*.05,2.47,-.13),q(side*.07,2.96,-.12)],
             [.084,.106,.093,.055,.027],'TroncoArchivo',pasos=2,segmentos=7)
        # Tallo ornamental de la chapa inferior y voluta en el travesaño.
        for k in range(3):
            x=side*(.34+.34*k)
            pts=[q(x+.10*math.cos(t*.54),.26+.091*math.sin(.54*t),-.117) for t in range(12)]
            p.sweep(pts,[.017]*len(pts),'LatonArchivo',segments=4)
        timber(p,q,side*.04,.115,side*(r-.055),.115,-.092,.070,'HierroForja')
        # Zarcillos claros sobre el cimiento; las dos raíces de bóveda son del kit de caverna.
        root=[q(side*1.78,.04,-.18),q(side*1.60,.42,-.18),q(side*1.54,.89,-.075),q(side*1.69,1.34,.04),q(side*1.79,1.75,.13)]
        tubo(p,root,[.125,.145,.094,.058,.021],'RaizMalva',pasos=2,segmentos=7)
        upper=[q(side*1.76,1.31,.08),q(side*1.62,1.95,.044),q(side*1.60,2.56,.055),q(side*1.32,3.05,.048),q(side*1.02,3.32,.09)]
        tubo(p,upper,[.088,.106,.09,.065,.015],'RaizClara',pasos=2,segmentos=7)
        for dx in (.13,.28):
            tubo(p,[root[1],q(side*(1.66+dx),.25,-.22),q(side*(1.84+dx),.021,-.33)],[.069,.044,.009],'RaizClara',pasos=2,segmentos=7)
    # La bóveda atraviesa el espesor del muro. Las dovelas de cada boca
    # cierran sobre los sillares centrales y ambas caras tienen su propio despiece.
    back=lambda u,v,offset:q(-u,v,.61-offset)
    arch_stones(p,q,0,y,w+.15,h+.095,.20,.31)
    arch_stones(p,back,0,y,w+.15,h+.095,-.035,.29)
    arc_bar(p,back,0,y,w,h,.092,.057,'HierroForja')
    # Las hojas de forja llevan herrajes hacia las bisagras. Desde aquí se
    # distingue el intradós iluminado por la puerta acristalada del fondo.
    hardware=lambda u,v,off:q(-u,v,.189-off)
    for sign in (-1,1):
        for i in range(1,7):
            x=sign*i*r/7
            hh=s+math.sqrt(r*r-x*x)-.055
            timber(p,hardware,x,.083,x,hh,0,.036,'HierroForja')
        for level in (.32,1.48):
            tip=.19 if level<1 else .32
            outline=[hardware(sign*dx,level+dy,-.023) for dx,dy in
                     ((tip,0),(tip+.17,.043),(r-.053,.071),(r-.014,.055),
                      (r-.014,-.055),(r-.053,-.071),(tip+.17,-.043))]
            prism(p,outline,V(0,0,.042),'HierroForja')
            for dx in (.54,.96):
                p.frustum(hardware(sign*dx,level,-.062),V(0,0,1),.034,.024,.023,6,'LatonArchivo')
            p.frustum(hardware(sign*(r-.061),level-.095,-.047),UP,.041,.041,.19,8,'LatonArchivo')
        timber(p,hardware,sign*.034,.08,sign*.034,h-.025,-.036,.067,'TroncoArchivo')
        for x1,y1,x2,y2 in ((.04,.49,.54,1.18),(.20,.69,.62,.86),
                             (.04,1.15,.89,2.10),(.48,1.62,1.11,1.81),
                             (.04,1.87,.61,2.67),(.28,2.20,.68,2.38)):
            timber(p,hardware,sign*x1,y1,sign*x2,y2,-.047,.064 if x1<.1 else .039,'TroncoArchivo')
        panel(p,hardware,sign*.06,sign*.23,1.00,1.27,-.064,.033,'HierroForja')
        p.frustum(hardware(sign*.142,1.13,-.077),V(0,0,1),.055,.038,.047,8,'LatonArchivo')
    # Relieve de la clave visto desde el zaguán.
    elipsoide(p,back(0,h+.17,-.033),(.092,.139,.058),'LatonArchivo',subdiv=1)
    elipsoide(p,q(0,h+.17,-.045),(.11,.17,.068),'LatonLuz',subdiv=2)

    # Los estribos continúan en una bóveda transitable desde atrás del sello.
    # La galería se estrecha hasta la segunda puerta, cuyo vitral ilumina
    # el vestíbulo por detrás del hierro en vez de tapar sus intersticios.
    rng=random.Random(26011)
    sillares=('PiedraMalva','PizarraSombra','PiedraCeniza','PizarraNoche')
    def zaguán(t,a,espesor):
        rad=1.34-.27*t+espesor
        alto=1.84-.34*t
        return q(rad*math.cos(a),alto+rad*math.sin(a),.52+2.82*t)
    for fila in range(7):
        t0=fila/7;t1=(fila+1)/7
        # Sillares radiales que resuelven el intradós, el extradós y sus testas.
        for j in range(14):
            a=(j+.014)*math.pi/14;b=(j+.986)*math.pi/14
            pts=[zaguán(t,u,e) for t in (t0+.001,t1-.001) for u in (a,b) for e in (0,.245)]
            p.hull(pts,rng.choice(sillares))
        for sign in (-1,1):
            inner0=1.34-.27*t0;inner1=1.34-.27*t1
            height0=1.84-.34*t0;height1=1.84-.34*t1
            for j in range(6):
                pts=[q(sign*(rad+w),hy*(j+lev)/6,.52+2.82*t) for t,rad,hy in ((t0+.001,inner0,height0),(t1-.001,inner1,height1))
                     for lev in (.009,.991) for w in (0,.34)]
                p.hull(pts,rng.choice(sillares))
        for j in range(4):
            # Piso firme que devuelve la luz de las pequeñas hornacinas.
            lo=-1.34+2.68*j/4;hi=lo+.665
            p.hull([q(x,y,.52+2.82*t) for x in (lo,hi) for y in (-.10,.013) for t in (t0+.001,t1-.001)],
                   rng.choice(('PizarraNoche','PiedraMalva','MorteroArchivo')))
    # Las aletas escalonadas nacen detrás de las jambas y se entregan a la roca.
    # Cada ala tiene coronación y retorno, con su despiece tanto al pasaje como al exterior.
    for sign in (-1,1):
        for j in range(3):
            x0=1.49+j*.532;x1=x0+.535
            z0=.23+j*.245;z1=2.99-j*.07
            rows=9-j
            # En el estribo occidental la cantera llega hasta el borde del andén.
            # Sus cinco primeras hiladas salen del propio afloramiento: el núcleo
            # pétreo y su cara exfoliada sustituyen a esos sillares y cargan los de arriba.
            roca_vista=(sign<0 and j==2)
            primera_hilada=5 if roca_vista else 0
            if roca_vista:
                altura=primera_hilada*.327
                cortes=[0.,.16,.38,.59,.81,1.]
                pendientes=[0.,.15,.20,.12,.16,0.]
                tonos=['PizarraNoche','PizarraSombra','PiedraMalva','PizarraAzul','PizarraPolvo']
                niveles=[0.,.27,.71,1.]
                def seccion(i,nivel):
                    t=cortes[i]
                    return z0+(z1-z0)*t+pendientes[i]*nivel
                for i in range(5):
                    resalte=(.009,.057,.024,.074,.038)[i]
                    for k,(abajo,arriba) in enumerate(zip(niveles,niveles[1:])):
                        v=[]
                        for h in (abajo,arriba):
                            corte_a=seccion(i,h)
                            corte_b=seccion(i+1,h)
                            # Frente y dorso cerrados, con sendos lechos horizontales
                            # para la piedra que sigue. El afloramiento se repliega hacia
                            # el pretil en vez de proyectarse hacia él.
                            for z,cara in ((corte_a,x1-.074),(corte_b,x1-.112),
                                           (corte_b,x0+.002),(corte_a,x0+.002)):
                                v.append(q(sign*cara,h*altura,z))
                            v.append(q(sign*(x1-.061+resalte*math.sin(h*2.1+.54)),
                                       h*altura,corte_a+(corte_b-corte_a)*.42))
                        caras=[(0,3,2,1,4),(5,9,6,7,8),(0,5,8,3),(1,2,7,6),
                               (2,3,8,7),(0,4,9,5),(4,1,6,9)]
                        for m,indices in enumerate(caras):
                            p.mesh([v[s] for s in indices],[tuple(range(len(indices)))],
                                   tonos[(i+(1 if m==6 else 0))%5] if m in (5,6) else tonos[i])
                # Fallas pequeñas que arrancan en una arista de la roca y se acaban
                # dentro de la misma, de modo que también tienen grosor de perfil.
                for i,h0,h1 in ((1,.07,.49),(1,.63,.91),(2,.17,.72),(3,.31,.82),(4,.10,.42)):
                    zz=seccion(i,h0)
                    pts=[q(sign*(x1-.068),h0*altura,zz+.02),
                         q(sign*(x1-.045),(h0+h1)*.5*altura,seccion(i,(h0+h1)*.5)+.083),
                         q(sign*(x1-.061),h1*altura,seccion(i,h1)+.042)]
                    tubo(p,pts,[.013,.022,.005],'PizarraPolvo',pasos=1,segmentos=5)
            for row in range(primera_hilada,rows):
                y0=row*.327; y1=y0+.322
                joint=z0+(z1-z0)*(.37 if row%2 else .65)
                for a,b in ((z0,joint-.006),(joint+.006,z1)):
                    solid=[q(sign*x,y,z) for x in (x0+.004,x1-.006) for y in (y0,y1) for z in (a,b)]
                    p.hull(solid,rng.choice(sillares))
            cap_y=rows*.327
            bloque(p,q(sign*(x0+x1)*.5,cap_y+.044,(z0+z1)*.5),(.576,.093,z1-z0+.095),'PiedraCeniza',.032)
            for k in range(3):
                xx=sign*(x0+rng.uniform(.08,.44));zz=z0+rng.uniform(.06,z1-z0-.06)
                elipsoide(p,q(xx,cap_y+.092,zz),(.10,.025,.14),'HojasDeParra',semilla=j*11+k,relieve=.15,subdiv=1)
        # Hornacinas bajas: vela, ménsula y dintel al fondo de los dos muros.
        side=lambda u,y,off:q(sign*(1.17+off),y,2.19+u)
        panel(p,side,-.21,.21,.57,1.16,-.04,.08,'MorteroArchivo')
        panel(p,side,-.235,.235,.545,.62,-.12,.18,'PiedraCeniza')
        panel(p,side,-.18,.18,1.11,1.18,-.091,.16,'PiedraMalva')
        p.frustum(side(0,.619,-.088),UP,.052,.048,.174,7,'TejidoCrudo')
        elipsoide(p,side(0,.814,-.088),(.026,.059,.026),'CristalMiel',subdiv=1)
    # Cierre posterior con puerta luminosa rehundida y marco que se lee por sus dos caras.
    return_face=lambda x,y,z:q(x,y,3.18+z)
    arch_profile(p,return_face,0,.012,2.19,2.67,0,.145,'TroncoArchivo')
    arch_profile(p,return_face,0,.064,1.89,2.49,-.012,.163,'LuzDelUmbral')
    arch_stones(p,return_face,0,.006,2.22,2.68,-.14,.24)
    reverse=lambda x,y,z:q(-x,y,3.45-z)
    arch_stones(p,reverse,0,.005,2.22,2.68,.036,.20)
    for x in (-.679,-.33,0,.33,.679):
        r=.945;top=.064+2.49-r+math.sqrt(max(0,r*r-x*x))
        for z in (-.035,.17):
            timber(p,return_face,x,.11,x,top-.027,z,.044,'HierroForja')
    for y0 in (.28,.93,1.5):
        for z in (-.034,.171):
            timber(p,return_face,-.89,y0,.89,y0,z,.037,'HierroForja')
    for k in range(3):
        for sign in (-1,1):
            z=.62+.69*k
            path=[q(sign*(1.73+.18*k),.034,z),q(sign*(1.91+.10*k),.31,z+.14),
                  q(sign*(2.18+.07*k),.45,z+.28),q(sign*(2.47+.10*k),.15,z+.39)]
            tubo(p,path,[.076,.093,.054,.011],'RaizMalva',pasos=2,segmentos=6)


# C11.03. El pendón tiene su ancla en el pretil; la mesa, en el suelo de la calle.
def ribbon(p,points,widths,mat):
    pts=[Vector(v)for v in points]; ring=[]
    for i,v in enumerate(pts):
        d=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        across=V(-d.y,d.x,0).normalized()*widths[i]*.5
        ring.extend((v-across,v+across))
    p.mesh(ring,[(2*i,2*i+1,2*i+3,2*i+2)for i in range(len(pts)-1)],mat,double=True)

def bridge_banner():
    p=piece('Estandarte_Del_Arbol')
    # Dos ondas de tela; el extremo bajo se parte en tres puntas con el centro más largo.
    half=.328;top=.22;long=1.37
    def cloth(u,t):
        x=half*u+.035*(t-.2)
        depth=-.047*math.cos(math.pi*u)+.026*math.sin(2*math.pi*(u-.31*t))+.046*t
        hem=long*(.73+.27*(1-abs(u))-.16*math.sin(math.pi*abs(u)))
        return V(x,top-t*hem,depth)
    uu=[-1,-.72,-.46,-.19,0,.21,.50,.74,1]
    tt=[0,.36,.73,1]
    clothpts=[cloth(u,t)for t in tt for u in uu]
    faces=[(i+j*9,i+1+j*9,i+10+j*9,i+9+j*9)for i in range(8)for j in range(3)]
    p.mesh(clothpts,faces,'TelaGranate',double=True)
    # Hilo de guarda fino en los orillos y costura con luz de lado.
    for u in (-1,1):
        edge=[cloth(u,t)-V(0,0,.007) for t in tt]
        ribbon(p,edge,[.012]*4,'MaderaAvellana')
    p.frustum(V(-.447,top+.036,-.014),V(1,0,0),.026,.026,.894,6,'HierroForja')
    for s in (-1,1):
        p.frustum(V(s*.448,top+.036,-.014),V(s,0,0),.045,.012,.055,5,'LatonArchivo')
        panel(p,lambda x,y,z:V(x,y,z),s*.277-.020,s*.277+.020,top-.052,top+.052,-.030,.024,'MaderaTallada')
    # Árbol de raíces dobles, tronco recogido, corona bordada y hojas como puntadas.
    def stitches(coords,widths):
        pts=[cloth(x,t)-V(0,0,.016) for x,t in coords]
        ribbon(p,pts,widths,'FlorEstandarte')
    stitches([(-.19,.67),(-.06,.64),(0,.54),(.02,.42),(-.01,.29)],
             [.009,.041,.049,.040,.011])
    stitches([(.19,.67),(.06,.64),(0,.57)], [.009,.041,.044])
    for s in (-1,1):
        stitches([(0,.46),(s*.20,.454),(s*.39,.474),(s*.52,.438),(s*.56,.387)],[.025,.023,.021,.016,.006])
        stitches([(s*.26,.455),(s*.29,.399),(s*.42,.350),(s*.43,.304)],[.020,.017,.012,.005])
        for k in range(3):
            x=.20+.12*k;t=.51-.046*k
            stitches([(0,t+.038),(s*x*.45,t+.008),(s*x,t-.035),(s*(x+.073),t-.091)],[.040,.028,.017,.005])
            stitches([(s*x*.64,t-.02),(s*x*.66,t-.093),(s*x*.71,t-.113)],[.020,.014,.005])
            for u,tt0 in ((s*(x+.073),t-.093),(s*x*.71,t-.111)):
                tip=cloth(u,tt0)-V(0,0,.019)
                points=[tip+V(0,-.023,0),tip+V(.018,.001,0),tip+V(.007,.034,0),tip-V(.014,.001,0)]
                p.mesh(points,[(0,1,2,3)],'FlorEstandarte',double=True)

def banco_de_testimonio(nombre,ancho,fondo,h):
    """Banco con largueros y patas a escuadra alrededor de su apoyo."""
    f=Marco(nombre,ancho,fondo)
    p=f.p;q=f.q;w=f.w;d=f.d
    for x in (0,w):
        for z in (0,d):
            volume(p,q,x-.055,x+.055,.015,h-.042,z-.062,z+.062,'MaderaTallada')
        volume(p,q,x-.040,x+.040,h-.193,h-.071,.046,d-.046,'MaderaTallada')
    for z in (0,d):
        volume(p,q,.049,w-.049,h-.195,h-.068,z-.042,z+.042,'TroncoArchivo')
        volume(p,q,.045,w-.045,.179,.261,z-.035,z+.035,'MaderaAvellana')
    for j in range(4):
        z=-.09+(d+.18)*j/4
        volume(p,q,-.10,w+.10,h-.07,h,z,z+(d+.18)/4-.010,
               'MaderaAvellana' if j%3==0 else 'CantoMadera')
    return f

def photo_table():
    f=banco_de_testimonio('Mesa_De_La_Emulsion',1.0013,.76,.74)
    p=f.p;q=f.q;w=f.w;d=f.d;h=.74
    volume(p,q,.09*w,.90*w,.47,.66,.013,.32*d,'MaderaTallada')
    beam(p,q(.42*w,.55,-.025),q(.62*w,.55,-.025),.036,.035,'LatonArchivo')
    for xx in (.11*w,.91*w):
        beam(p,q(xx,.15,.14*d),q(xx,.12,.86*d),.06,.06)
    # Bandeja de revelado, cuatro resaltos y baño de emulsión oscuro.
    xa=.07*w;xb=.66*w;za=.132*d;zb=.71*d
    block=[q(xa,h+.046,za),q(xb,h+.046,za),q(xb,h+.046,zb),q(xa,h+.046,zb)]
    prism(p,block,-UP*.024,'EmulsionSepia')
    for (a,b) in ((0,1),(1,2),(2,3),(3,0)):
        beam(p,block[a]+UP*.017,block[b]+UP*.017,.035,.035,'HierroForja')
    # Placa con borde de papel, figura del gato y cola dentro de la emulsión.
    def print_plate(u,v,dh=0):
        return q(xa+(xb-xa)*u,h+.059+dh,za+(zb-za)*v)
    def region(u0,u1,v0,v1,dh,mat):
        pts=[print_plate(x,v,dh) for x,v in ((u0,v0),(u1,v0),(u1,v1),(u0,v1))]
        p.mesh(pts,[(0,3,2,1)],mat,double=True)
    region(.12,.86,.10,.87,.001,'MarfilArchivo');region(.17,.81,.19,.81,.005,'EmulsionSepia')
    cat=[(.31,.27),(.55,.27),(.53,.44),(.61,.52),(.58,.64),(.61,.75),(.49,.69),(.40,.72),(.31,.77),(.33,.63),(.28,.56),(.34,.46)]
    p.mesh([print_plate(x,z,.009)for x,z in cat],[tuple(reversed(range(len(cat))))],'PapelArchivo',double=True)
    pts=[print_plate(x,z,.012)for x,z in ((.51,.32),(.62,.29),(.72,.35),(.69,.42))]
    p.sweep(pts,[.011,.014,.009,.004],'PapelArchivo',segments=5)
    # La raíz llega desde el suelo hasta el resorte de la placa. Una derivación
    # corta a la derecha queda al alcance del personaje para comparar los dos papeles.
    root=[q(.04*w,.014,-.22),q(-.081,.10,-.11),q(-.049,.23,.15*d),
          q(.031,.43,.20*d),q(.010,.64,.24*d),q(.061*w,.77,.29*d),q(.20*w,.79,.45*d)]
    tubo(p,root,[.051,.058,.04,.05,.035,.028,.009],'RaizMalva',pasos=3,segmentos=7)
    tubo(p,[root[1],q(.06,.034,-.18),q(.22,.012,-.20)],[.037,.026,.007],'RaizClara',pasos=2,segmentos=6)
    # Prensa de latón, timbre de contraste y frasco ámbar de cuello estrecho.
    loc=q(.79*w,h+.018,.74*d)
    p.frustum(loc,UP,.092,.075,.051,10,'TroncoArchivo')
    p.frustum(loc+UP*.04,UP,.077,.077,.16,9,'CristalAmbar')
    p.frustum(loc+UP*.20,UP,.069,.031,.043,9,'CristalMiel')
    p.frustum(loc+UP*.242,UP,.032,.035,.048,8,'MaderaTallada')
    clapper=q(.78*w,h+.008,.30*d)
    p.frustum(clapper,UP,.079,.071,.021,10,'LatonArchivo')
    p.lathe([(.070,.024),(.068,.041),(.052,.077),(.019,.091),(.008,.097)],'LatonLuz',center=tuple(clapper),segments=10)
    elipsoide(p,clapper+UP*.105,(.017,.019,.017),'HierroForja',subdiv=1)
    # Marco vertical con copia exterior sin alimentar al fondo.
    for xx in (.105*w,.45*w):beam(p,q(xx,h,.85*d),q(xx,h+.28,.94*d),.035,.039,'MaderaAvellana')
    panel(p,q,.068*w,.52*w,h+.15,h+.46,.93*d,.035,'MaderaTallada')
    panel(p,q,.10*w,.49*w,h+.17,h+.43,.93*d-.012,.015,'PapelArchivo')
    for i in range(2):
        x=w*(.28+.085*i)
        elipsoide(p,q(x,h+.342,.93*d-.022),(.023,.028,.012),'EmulsionSepia',subdiv=1)
        panel(p,q,x-.021,x+.023,h+.227,h+.314,.93*d-.020,.015,'EmulsionSepia')

# Incorporaciones C11.04/05. La pintura sólo muestra el sillar, el bronce de los
# rótulos, el patio del archivo y el umbral del taller. Las cuatro figuras son del guion.
def stone_plate(nombre,motivo):
    p=piece(nombre)
    def q(x,y,z):
        return V(x,y,z+.135*y-.045)
    # Pies cortos, losa inclinada de cantos recortados y marco encastrado.
    for x in (-.39,.39):
        prism(p,[q(x+u,.015,v) for u,v in ((-.12,-.14),(.12,-.14),(.14,.23),(-.14,.23))],UP*.085,'PiedraMalva')
        beam(p,q(x,.09,.05),q(x,.45,.07),.15,.14,'PiedraCeniza')
        beam(p,q(x,.08,.21),q(x,.65,.09),.076,.077,'PiedraMalva')
    def shape(coords,z,depth,mat):
        prism(p,[q(x,y,z)for x,y in coords],q(0,0,depth)-q(0,0,0),mat)
    def framed(x,y,rx,ry,z,mat,clip=.048,th=.033):
        coords=[(x-rx+clip,y-ry),(x+rx-clip,y-ry),(x+rx,y-ry+clip),(x+rx,y+ry-clip),
                (x+rx-clip,y+ry),(x-rx+clip,y+ry),(x-rx,y+ry-clip),(x-rx,y-ry+clip)]
        shape(coords,z,th,mat)
    framed(0,.65,.558,.411,0,'PiedraCeniza',.068,.139)
    # Las escuadras de restauración enlazan la losa con ambas patas. Los
    # pasadores atraviesan los cantos y se ve la tuerca desde los costados.
    for sign in (-1,1):
        x=.365*sign
        framed(x,.671,.043,.337,.134,'HierroForja',.016,.024)
        for y in (.392,.885):
            p.frustum(q(x,y,.176),V(0,0,-1),.028,.028,.022,6,'LatonArchivo')
        strap=[q(.524*sign,.437,.145),q(.549*sign,.437,.133),
               q(.549*sign,.437,.035),q(.531*sign,.437,.017)]
        for a,b in zip(strap,strap[1:]):beam(p,a,b,.036,.032,'HierroForja')
        p.frustum(q(.562*sign,.437,.080),V(-sign,0,0),.025,.024,.023,6,'LatonArchivo')
    framed(0,.715,.176,.072,.138,'PiedraMalva',.015,.014)
    for x in range(motivo+1):
        delta=(x-.5*motivo)*.061
        beam(p,q(delta-.019,.690,.159),q(delta+.019,.737,.159),.012,.012,'LatonArchivo')
    framed(0,.664,.503,.354,-.026,'LatonArchivo',.049,.028)
    framed(0,.665,.479,.333,-.035,'PiedraMalva',.043,.018)
    for x in (-.443,.443):
        for y in (.373,.962):
            elipsoide(p,q(x,y,-.047),(.011,.011,.007),'LatonLuz',subdiv=1)
    def relief(points,grosor=.017,mat='PiedraClaraArchivo',z=-.062):
        points=[q(x,y,z)for x,y in points]
        for a,b in zip(points,points[1:]):beam(p,a,b,grosor,grosor*.65,mat)
    def circle(x,y,rx,ry,z,mat):
        coords=[(x+rx*math.cos(i*math.tau/12),y+ry*math.sin(i*math.tau/12))for i in range(12)]
        shape(coords,z,.013,mat)
    def persona(x,y,scale,direction,pose):
        def at(u,v):return (x+direction*u*scale,y+v*scale)
        def path(pts,g,mat='PiedraClaraArchivo'):
            relief([at(*t) for t in pts],g*scale,mat,-.09)
        h=.31
        # Túnica con bajo sesgado y cabeza de perfil, separada del fondo por relieve.
        robe=[(-.045,.235),(.044,.228),(.061,.071),(.023,.063),(-.068,.088)]
        shape([at(*t)for t in robe],-.082,.021,'PiedraClaraArchivo')
        hx,hy=at(.002,h-.025)
        circle(hx,hy,.041*scale,.048*scale,-.085,'PiedraClaraArchivo')
        shape([at(.024,.307),at(.064,.284),at(.033,.272)],-.092,.014,'PiedraClaraArchivo')
        path([(-.040,.234),(.02,.207),(.047,.184)],.015,'LatonArchivo')
        foot=[(-.038,.08),(-.07,.012),(-.110,.008)] if pose in ('marchar','tomar') else [(-.034,.08),(-.03,.012),(-.061,.008)]
        path(foot,.029);path([(.027,.079),(.044,.029),(.095,.014)],.028)
        arms={
            'marchar': [[(.023,.207),(.085,.179),(.142,.228)],[(-.032,.209),(-.067,.152),(-.105,.155)]],
            'tomar': [[(.032,.201),(.081,.256),(.098,.295)],[(-.033,.204),(-.094,.179),(-.133,.215)]],
            'alzar': [[(.014,.205),(.080,.266),(.057,.324)],[(-.032,.202),(-.068,.157),(-.048,.142)]],
            'saludar': [[(.02,.206),(.078,.264),(.080,.331)],[(-.027,.213),(-.073,.145),(-.068,.121)]],
        }
        for arm in arms[pose]:path(arm,.029)
    relief([(-.416,.422),(.416,.422)],.020,'LatonArchivo')
    # Escudos diferenciados en el vértice (ruta, perno, hoja abierta).
    if motivo==0:
        # Un adulto lleva el farol mientras una figura más pequeña sube al puente.
        persona(-.15,.449,1.32,1,'marchar');persona(.112,.475,.88,-1,'tomar')
        relief([(-.394,.529),(-.286,.533),(-.234,.584),(-.16,.584)],.024)
        relief([(.175,.438),(.388,.531)],.035)
        for step in range(4):
            x=.19+.048*step;relief([(x,.444+.021*step),(x,.466+.021*step)],.015,'LatonArchivo')
        relief([(-.12,.908),(-.031,.908),(.012,.945)],.013,'LatonArchivo')
        circle(.058,.799,.032,.038,-.10,'LatonLuz')
        relief([(.033,.824),(.057,.854),(.079,.826)],.010,'LatonLuz')
    elif motivo==1:
        # Travesaño fracturado, martillo levantado y mano afirmando el soporte.
        persona(-.18,.435,1.21,1,'alzar');persona(.194,.439,1.02,-1,'tomar')
        relief([(-.344,.578),(-.073,.578),(-.038,.61)],.034,'LatonArchivo')
        relief([(-.019,.562),(.027,.597),(.337,.597)],.034,'LatonArchivo')
        for xx in (-.298,.297):relief([(xx,.439),(xx,.578)],.029)
        relief([(-.117,.822),(-.034,.927)],.024)
        relief([(-.074,.935),(-.010,.886)],.041,'LatonLuz')
        for x in (-.038,.035,.101):
            relief([(x,.708),(x+.027,.746)],.011,'LatonLuz')
    else:
        # Puerta entreabierta y dos manos levantadas a cada lado del umbral.
        relief([(-.103,.436),(-.103,.89),(.103,.89),(.103,.436)],.028,'LatonArchivo')
        shape([(-.096,.45),(-.183,.483),(-.183,.856),(-.095,.89)],-.065,.019,'PiedraCeniza')
        relief([(-.168,.495),(-.109,.463),(-.109,.859)],.015,'LatonLuz')
        circle(-.124,.64,.011,.013,-.094,'LatonLuz')
        persona(-.282,.428,.94,1,'saludar');persona(.238,.432,1.05,-1,'saludar')
        relief([(.010,.899),(.054,.930),(.111,.942)],.013,'LatonLuz')
    # Borde inferior golpeado y dos líneas de inscripción gastada.
    for row in range(2):
        for i in range(6):
            xx=-.25+i*.093
            relief([(xx,.288+row*.021),(xx+.045+(i%3)*.009,.289+row*.021)],.007,'MorteroArchivo',-.041)

def nara_tool():
    f=banco_de_testimonio('Mordaza_De_Nara',.7966,.64,.65);p=f.p;q=f.q
    w=f.w;d=f.d;h=.65
    # La mordaza lleva un canal calibrado. La mandíbula derecha conserva el corte,
    # con su fragmento desplazado y un espacio visible entre piezas.
    jaw=lambda u,v,z:q(w*(.07+.84*u),h+.080+v,d*(.35+.52*z))
    def plate(coords,depth,mat):
        pts=[jaw(x,y,z) for x,y,z in coords]
        prism(p,pts,UP*depth,mat)
    plate([(0,0,0),(.83,0,0),(.96,0,.24),(.91,0,.72),(.78,0,.90),(.05,0,.90)],.031,'HierroForja')
    plate([(.05,.03,.18),(.65,.03,.18),(.71,.03,.31),(.07,.03,.31)],.026,'LatonArchivo')
    for i in range(10):
        x=.13+.053*i
        beam(p,jaw(x,.061,.14),jaw(x,.061,.25 if i%2 else .31),.008,.007,'MaderaTallada')
    left=[(.12,.034,.18),(.30,.034,.18),(.33,.034,.36),(.30,.034,.79),(.21,.034,.83),(.20,.034,.40),(.13,.034,.34)]
    plate(left,.123,'LatonArchivo')
    right=[(.70,.032,.14),(.85,.032,.20),(.85,.032,.40),(.804,.032,.49),(.764,.032,.43),(.706,.032,.51)]
    plate(right,.102,'HierroForja')
    chip=[(.705,.040,.64),(.766,.040,.57),(.810,.040,.625),(.852,.040,.54),(.893,.040,.75),(.800,.040,.88),(.712,.040,.86)]
    plate(chip,.093,'LatonArchivo')
    for i in range(3):
        x=.744+.038*i
        beam(p,jaw(x,.12,.45),jaw(x+.035,.134,.51),.015,.010,'PiedraClaraArchivo')
    # Tornillo, palometa de ajuste y mango de madera con casquillos.
    shaft=jaw(.35,.088,.53);end=jaw(.75,.088,.53)
    direction=(end-shaft).normalized()
    p.frustum(shaft,direction,.022,.022,(end-shaft).length,9,'HierroForja')
    for i in range(7):
        p.frustum(shaft.lerp(end,(i+.5)/7),direction,.027,.025,.017,7,'LatonLuz')
    grip=jaw(.58,.08,.0);tail=q(.46*w,h+.10,-d*.40);vec=grip-tail
    p.frustum(tail,vec.normalized(),.053,.042,vec.length,9,'MaderaAvellana')
    for k in (.08,.90):
        p.frustum(tail.lerp(grip,k),vec.normalized(),.056,.053,.043,9,'LatonArchivo')
    # Cartucho protegido con sello, cinta enrollada y trenza de raíz aislada.
    can=q(.15*w,h+.053,.90*d)
    p.frustum(can,f.ex,.057,.057,.21,10,'EmulsionSepia')
    for gain in (.02,.18):
        p.frustum(can+f.ex*gain,f.ex,.061,.059,.022,8,'LatonLuz')
    tubo(p,[can,q(.13*w,h+.05,.60*d),q(.18*w,h+.05,.44*d),jaw(.17,.072,.43)],[.014,.017,.012,.009],'RaizClara',pasos=3,segmentos=5)


def vista_de_carpinteria(_):
    """Al abrir la fuente aparecen el arcón y el tablón desde tres cuartos."""
    import bpy
    chest=bpy.data.objects.get('Arcon_De_Viveres')
    desk=bpy.data.objects.get('Mesa_De_Registros')
    if not chest or not desk:return
    bpy.context.view_layer.update()
    pts=[ob.matrix_world@Vector(v)for ob in (desk,chest) for v in ob.bound_box]
    center=Vector([(max(v[i]for v in pts)+min(v[i]for v in pts))*.5 for i in range(3)])
    for ob in bpy.context.selected_objects:ob.select_set(False)
    chest.select_set(True)
    bpy.context.view_layer.objects.active=chest
    screen=bpy.context.screen
    if screen:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            space=area.spaces.active
            space.shading.type='SOLID';space.shading.color_type='MATERIAL'
            space.shading.light='STUDIO';space.shading.show_cavity=True
            orbit=space.region_3d
            orbit.view_perspective='ORTHO';orbit.view_location=center;orbit.view_distance=6.35
            orbit.view_rotation=Vector((-.43,-1,-.67)).to_track_quat('-Z','Y')


def build():
    if os.environ.get('SUBBOSQUE_KIT')=='Testimonios':
        bridge_banner();photo_table()
        for i,n in enumerate(('Relieve_Evacuacion','Relieve_Reparacion','Relieve_Despedida')):stone_plate(n,i)
        nara_tool()
        termina(collection_name='SubbosqueTestimonios',view='sur',fondo=(.14,.11,.19))
        return
    market();canopy();fruit_stall();refuge();supply_table();chest()
    library();armillary();scroll_table()
    for v,suffix in enumerate('ABC'):pedestal('Pedestal_De_Lectura_'+suffix,v)
    gate()
    import bpy
    bpy.app.handlers.save_pre.append(vista_de_carpinteria)
    try:
        termina(collection_name='SubbosqueArquitectura',view='iso',fondo=(.14,.11,.19))
    finally:
        bpy.app.handlers.save_pre.remove(vista_de_carpinteria)

def vistas_aisladas(blend, destino):
    """Guarda frente y tres cuartos de cada malla desde el blend ya exportado."""
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(Path(blend).resolve()))
    path=Path(destino).resolve();path.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene
    scene.render.engine='BLENDER_WORKBENCH'
    scene.view_settings.view_transform='Standard'
    shade=scene.display.shading;shade.color_type='MATERIAL';shade.light='STUDIO'
    shade.show_shadows=True;shade.show_cavity=True;shade.cavity_type='WORLD'
    scene.render.film_transparent=True
    scene.render.resolution_x=440;scene.render.resolution_y=440
    scene.render.resolution_percentage=100
    camera=bpy.data.objects.new('Cámara de pieza',bpy.data.cameras.new('Cámara de pieza'))
    scene.collection.objects.link(camera);scene.camera=camera;camera.data.type='ORTHO'
    pieces={o.name:o for o in scene.objects if o.type=='MESH'}
    for obj in pieces.values():obj.hide_render=True
    for nombre,obj in pieces.items():
        obj.hide_render=False
        corners=[obj.matrix_world@Vector(v) for v in obj.bound_box]
        center=sum(corners,Vector())/8
        for label, offset in [('sur',(0,1,.40)),('iso',(.65,1,.58))]:
            direction=Vector(offset).normalized()
            camera.location=center+direction*18
            camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
            rot=camera.rotation_euler.to_matrix().transposed()
            local=[rot@(corner-center) for corner in corners]
            camera.data.ortho_scale=max(max(pt[k]for pt in local)-min(pt[k]for pt in local)for k in (0,1))*1.055
            scene.render.filepath=str(path/(nombre+'_'+label+'.png'))
            bpy.ops.render.render(write_still=True)
        obj.hide_render=True

if __name__=='__main__':
    if '--vistas' in sys.argv:
        i=sys.argv.index('--vistas')
        vistas_aisladas(sys.argv[i+1],sys.argv[i+2])
    else:
        build()
