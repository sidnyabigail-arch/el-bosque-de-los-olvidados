"""Arquitectura del Subbosque, medida sobre 06-subbosque.png (1536 × 1024).

Lanzar con Blender en segundo plano: --python Art/scripts/subbosque_arquitectura.py
-- Art/Subbosque/arquitectura_v1.blend Art/Subbosque/fbx/Subbosque_Arquitectura.fbx.
Con SUBBOSQUE_KIT=Testimonios genera el pendón de los puentes y la mesa de la emulsión.
Vistas aisladas: --python Art/scripts/subbosque_arquitectura.py -- --vistas archivo.blend Art/Subbosque/vistas.
Las anclas son puntos del suelo. Los piñones y esquinas usan sus ejes medidos.
"""
import math
import os
import random
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_formas import MATERIALS, bloque, elipsoide, piece, termina, tubo
from mathutils import Vector

SITIOS = {
    'Casa_Del_Mercado': (698,741,0), 'Toldo_De_Verduras': (440,751,0),
    'Puesto_De_Frutas': (504,760,0), 'Refugio_Oriental': (1040,308,1.4),
    'Mesa_De_Registros': (1153,301,1.4), 'Arcon_De_Viveres': (935,301,1.4),
    'Lector_Del_Archivo': (1345,530,2.4), 'Armilar_Del_Lector': (1345,530,2.4),
    'Pedestal_De_Lectura_A': (1278,534,2.4), 'Pedestal_De_Lectura_B': (1345,518,2.4),
    'Pedestal_De_Lectura_C': (1410,541,2.4), 'Mesa_De_Pergaminos': (1119,551,2.4),
    'Porton_De_Raices': (1379,154,3.6),
}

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
def mundo(px,py,h):
    k=(55.2-h)/(py+1950)
    return V(-3.483935+(px-768)*k,h,-142.930677+6400*k)

class Marco:
    """Local X sobre el frente; Z hacia el fondo tal como se ve en la pintura."""
    def __init__(self,nombre,izq,der,fondo):
        self.p=piece(nombre);self.nombre=nombre
        px,py,h=SITIOS[nombre]; self.h=h
        self.ancla=mundo(px,py,h)
        a,b,c=[mundo(u,v,h)-self.ancla for u,v in (izq,der,fondo)]
        self.base=a
        self.w=(b-a).length;self.d=(c-a).length
        self.ex=(b-a)/self.w;self.ez=(c-a)/self.d
    def q(self,x,y,z):
        return self.base+x*self.ex+y*UP+z*self.ez
    def img(self,px,py,dy):
        return mundo(px,py,self.h+dy)-self.ancla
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

def arch_points(cx,ybase,w,h,count=14):
    radius=w*.5; spring=ybase+h-radius
    return [(cx-radius,ybase),(cx+radius,ybase)]+[(cx+radius*math.cos(i*math.pi/count),spring+radius*math.sin(i*math.pi/count)) for i in range(count+1)]

def arch_profile(p,q,cx,base,w,h,z,thickness,mat):
    coords=arch_points(cx,base,w,h)
    prism(p,[q(x,y,z) for x,y in coords],q(0,0,z+thickness)-q(0,0,z),mat)

def arc_bar(p,q,cx,base,w,h,z,gauge,mat):
    pts=arch_points(cx,base,w,h)
    p.sweep([q(x,y,z) for x,y in pts+[pts[0]]],[gauge]* (len(pts)+1),mat,segments=5,smooth=False)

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

def masonry(p,q,w,h,z,seed):
    rng=random.Random(seed);rows=max(2,round(h/.26))
    for iy in range(rows):
        height=h/rows; rowY=iy*height; x=0
        while x<w-.04:
            dx=.30+rng.random()*.25; end=min(w,x+dx)
            panel(p,q,x+.006,end-.006,rowY+.009,rowY+height-.012,z+rng.uniform(.006,.025),.105,rng.choice(['PiedraCeniza','PiedraMalva','PiedraCeniza','PiedraClaraArchivo']))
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
        bow=.15*math.sin(math.pi*max(0,min(1,(z+over)/(d+2*over))))
        rear=max(0,min(1,z/d))
        return q(x,eave+(ridge-eave-1.19*rear)*pitch-bow+dy,z)
    for xStart,xEnd in ((-over,apex),(w+over,apex)):
        isleft=(xStart<apex)
        # La cama sigue las dos curvaturas del faldón. Una sola cara de cuatro
        # vértices cortaría diagonalmente las tejas al caer la cumbrera.
        support=[]
        for j in range(9):
            for k in range(7):
                support.append(roofpoint(xStart+(xEnd-xStart)*k/6,-over+(d+over*2)*j/8,-.061))
        quads=[(j*7+k,j*7+k+1,(j+1)*7+k+1,(j+1)*7+k) for j in range(8) for k in range(6)]
        p.mesh(support,quads,'PizarraSombra',double=True)
        rows=max(3,round(math.hypot(apex-xStart,ridge-eave)/.39));cols=max(5,round((d+2*over)/.42))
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
        prism(p,g,-UP*.06,'PizarraPolvo' if i%4==1 else 'PizarraAzul')

def market():
    f=Marco('Casa_Del_Mercado',(622,753),(786,730),(497,705));p=f.p;q=f.q;w=f.w;d=f.d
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
    panel(p,lambda x,y,z:q(x,y,d+z),0,w,0,eave,0,-.10,'CalSombra')
    panel(p,lambda x,y,z:q(w+z,y,x),0,d,0,eave,0,-.10,'CalSombra')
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
    for xx in (x+.027,x+w-.027):
        for zz in (z,z+d):
            beam(p,q(xx,0,zz),q(xx,h+.028,zz),.06,.061,'CantoMadera')
        panel(p,lambda u,y,off:q(xx+off,y,z+u),0,d,.06,h,0,.04,'MaderaTallada')
    beam(p,q(x+.02,h,z),q(x+w-.02,h,z),.05,.065,'CantoMadera')

def canopy():
    f=Marco('Toldo_De_Verduras',(435,752),(572,720),(466,690));p=f.p;q=f.q;w=f.w;d=f.d
    rng=random.Random(1193)
    def h(x,z):
        return 1.82+.24*z/d-.072*math.sin(math.pi*x/w)+.035*math.cos(4*x/w+z)
    for xx in (0,w):
        for zz in (0,d):
            beam(p,q(xx,0,zz),q(xx+.04,h(xx,zz),zz),.10,.11)
            beam(p,q(xx,.73*h(xx,zz),zz),q(xx+(.3 if xx==0 else -.3),h(xx,zz),zz),.07,.07,'MaderaAvellana')
    for zz in (0,d):
        beam(p,q(-.12,h(0,zz),zz),q(w+.12,h(w,zz),zz),.09,.11,'CantoMadera')
    # Lona cedida con dobladillo roto e islas de parra sobre el paño.
    for i in range(10):
        x0=-.18+(w+.36)*i/10;x1=x0+(w+.36)/10
        for j in range(5):
            z0=-.18+(d+.36)*j/5;z1=z0+(d+.36)/5
            pts=[q(x,h(x,z),z)for x,z in ((x0,z0),(x1,z0),(x1,z1),(x0,z1))]
            prism(p,pts,-UP*.04,rng.choice(['HojaSepia','MaderaAvellana','HojasDeParra','HojaSepia']))
        drop=rng.uniform(.11,.30)
        pts=[q(x0,h(x0,-.16),-.16),q(x1,h(x1,-.16),-.16),q(x1-.06,h(x1,-.16)-drop*.5,-.19),q(x0+.07,h(x0,-.16)-drop,-.19)]
        prism(p,pts,f.ez*.027,'HojaSepia')
    for k in range(115):
        x,z=rng.uniform(-.2,w+.18),rng.uniform(-.20,d+.17)
        if math.sin(x*2.5+z*2.1)<-.42 and k%3:continue
        y=h(x,z)+.03+rng.uniform(.004,.042);r=rng.uniform(.055,.13)
        points=[q(x-r,y,z),q(x-.22*r,y+.024,z+.82*r),q(x+.44*r,y,z+1.07*r),q(x+r,y-.014,z),q(x+.14*r,y,z-.78*r)]
        p.mesh(points,[(0,1,2,3,4)],rng.choice(['HojasDeParra','HojaSalvia','HojaSepia']),double=False)
    # Ristras de ajos, cebollas y hierbas secas, con hilo y tallos separados.
    for i in range(6):
        x=w*(.27+i*.12)
        top=h(x,-.13)
        p.sweep([q(x,top,-.14),q(x+.018,top-.26,-.14)],[.013,.009],'CantoMadera',segments=5)
        for j in range(4):
            rad=.045+.019*(j%2)
            elipsoide(p,q(x+math.sin(j*2.3)*.058,top-.25-j*.048,-.13+math.cos(j*2.3)*.044),(rad,.079,rad*.84),('MarfilArchivo','ManzanaOro','HojaSepia')[i%3],semilla=i*71+j,subdiv=1)
    lantern(p,q(.15*w,1.02,-.16),.53)

def fruit_stall():
    f=Marco('Puesto_De_Frutas',(461,761),(548,743),(476,741));p=f.p;q=f.q;w,d=f.w,f.d
    rng=random.Random(7003)
    for i in range(2):
        x0=i*w/2;wd=w/2-.032
        crate(p,q,x0,0,wd,d,.61)
        for zrow in range(3):
            for c in range(4):
                x=x0+wd*(c+.5)/4+rng.uniform(-.025,.025)
                z=d*(zrow+.5)/3+rng.uniform(-.013,.022)
                y=.62+rng.uniform(.012,.081);r=rng.uniform(.07,.103)
                mat=rng.choice(['ManzanaOro','PeraVerde']) if not i else 'RojoManzana'
                elipsoide(p,q(x,y,z),(r,r*(1.12 if not i else .89),r),mat,subdiv=1)
                beam(p,q(x,y+r*.77,z),q(x+.012,y+r+.025,z),.012,.012,'TroncoArchivo')
    # Paño colgado sobre el primer cajón; pliegues en el faldón.
    for i in range(7):
        x0=.04*w+i*.057*w;x1=x0+.057*w
        dy=lambda x:.21+.047*math.sin(22*x/w)
        pts=[q(x0,.66,-.037),q(x1,.66,-.037),q(x1,dy(x1),-.073),q(x0,dy(x0),-.073)]
        prism(p,pts,f.ez*.023,'TejidoCrudo' if i%3 else 'PapelArchivo')

def refuge():
    f=Marco('Refugio_Oriental',(961,311),(1106,308),(1021,285));p=f.p;q=f.q;w,d=f.w,f.d
    eave=3.08; ridge=3.84
    for surface,span in ((q,w),(lambda x,y,z:q(w-z,y,x),d),(f.lado(0),d)):
        panel(p,surface,0,span,0,eave,.025,.11,'MorteroArchivo')
        masonry(p,surface,span,eave,0,184+int(span*3))
    panel(p,lambda x,y,z:q(x,y,d+z),0,w,0,eave,0,-.1,'PiedraMalva')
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
        plane=[q(start,ya,.02),q(end,yb,.02),q(end,yb-.30,d+.07),q(start,ya-.30,d+.07)]
        prism(p,plane,-UP*.11,'PizarraNoche')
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

def supply_table():
    f=Marco('Mesa_De_Registros',(1118,306),(1208,299),(1117,292));p=f.p;q=f.q;w,d=f.w,f.d
    h=.81; table(p,q,w,d,h)
    panel(p,q,.20*w,.92*w,h+.18,h+1.12,.9*d,.11,'MaderaAvellana')
    panel(p,q,.235*w,.89*w,h+.225,h+1.075,.9*d-.018,.035,'TroncoArchivo')
    for xx in (.22*w,.90*w):
        beam(p,q(xx,h,.9*d),q(xx,h+1.16,.9*d),.066,.068,'MaderaTallada')
    for i in range(4):
        xx=w*(.30+i*.14);yy=h+.56+(i%2)*.13
        panel(p,q,xx,xx+w*.155,yy-.14,yy+.24,.9*d-.041-i*.007,.012,'MarfilArchivo' if i!=1 else 'PapelArchivo')
        for j in (0,1,2):timber(p,q,xx+.034,yy+.09-j*.057,xx+w*.113,yy+.09-j*.057,.9*d-.069-i*.007,.01,'MaderaAvellana')
    for xx in (.16*w,.81*w):
        for i in range(5):
            paper(p,q,xx,h+.024+i*.035,.35*d,.27+.012*(i%3),.23,70+i)
    dark_basket(p,q(.06*w,h+.02,.63*d),.105,.17,'MaderaAvellana')

def chest():
    f=Marco('Arcon_De_Viveres',(905,306),(953,299),(903,289));p=f.p;q=f.q;w,d=f.w,f.d
    h=.55
    crate(p,q,0,0,w,d,h)
    for i in range(8):
        x0=i*w/8+.005;x1=(i+1)*w/8-.006
        for j in range(4):
            za=j*d/4;zb=(j+1)*d/4
            yy=lambda zz:h+.13*math.sin(math.pi*zz/d)
            prism(p,[q(x0,yy(za),za),q(x1,yy(za),za),q(x1,yy(zb),zb),q(x0,yy(zb),zb)],-UP*.037,'MaderaTallada' if i%3 else 'MaderaAvellana')
    for x in (.20*w,.81*w):
        pts=[q(x,h+.015+.13*math.sin(math.pi*j/8),d*j/8) for j in range(9)]
        for a,b in zip(pts,pts[1:]):beam(p,a,b,.055,.029,'HierroForja')
        timber(p,q,x,.07,x,h,-.042,.048,'HierroForja')
    panel(p,q,w*.45,w*.56,.29,.54,-.058,.035,'LatonArchivo')
    elipsoide(p,q(w*.51,.39,-.09),(.023,.033,.012),'TroncoArchivo',subdiv=1)

def scroll(p,at,direction,length,radius):
    direction=Vector(direction).normalized()
    p.frustum(at,direction,radius,radius*.94,length,10,'PapelArchivo')
    p.frustum(at-direction*.005,direction,radius*.72,radius*.72,.006,10,'MaderaAvellana')
    p.frustum(at-direction*.009,direction,radius*.41,radius*.41,.007,10,'PapelArchivo')
    for k in (.49,):
        p.frustum(at+direction*(length*k),direction,radius*1.014,radius*1.014,.022,10,'TelaGranate')

def scroll_table():
    f=Marco('Mesa_De_Pergaminos',(1070,552),(1174,559),(1076,532));p=f.p;q=f.q;w,d=f.w,f.d
    h=.76;table(p,q,w,d,h)
    for i in range(4):
        x=.13*w+(i%2)*.24;z=.14*d+(i//2)*.13
        scroll(p,q(x,h+.095+(i%3)*.035,z),f.ex*.9+f.ez*.16,.55-.047*(i%3),.077)
    for i in range(3):
        paper(p,q,.72*w,h+.025+i*.012,.46*d,.50,.34,14+i)
    crate(p,q,.19*w,.22*d,w*.30,d*.50,.41)

def wall(f,a,b):
    a=f.img(*a,0);b=f.img(*b,0)
    ex=(b-a).normalized(); ez=V(-ex.z,0,ex.x)
    if ez.z<0:ez=-ez
    return lambda x,y,z:a+x*ex+y*UP+z*ez,(b-a).length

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
                volume(p,q,x,x+thick,by+.055,by+h,z,-.032,rng.choice(ink))
                # Lomo y dos marcas de pan de oro; las páginas claras asoman arriba.
                pages=[q(x+.011,by+h+.004,z+.026),q(x+thick-.009,by+h+.004,z+.026),
                       q(x+thick-.009,by+h+.004,-.046),q(x+.011,by+h+.004,-.046)]
                p.mesh(pages,[(3,2,1,0)],'PapelArchivo')
                if thick>.09 and rng.random()<.48:
                    panel(p,q,x+.012,x+thick-.01,by+h-.064,by+h-.047,z-.008,.008,'LatonArchivo')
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
    # Banda de tejado que cubre el muro; queda abierta la sala del lector.
    depth=1.13
    def r(x,z):
        return q(x,h(x)+.10 +.28*z/depth-.065*math.sin(math.pi*x/w),z)
    for row in range(3):
        zz=-.29+row*.44
        for i in range(-1,math.ceil(w/.38)+1):
            xx=max(-.14,(i+(row%2)*.5)*.38)
            end=min(w+.14,(i+(row%2)*.5+1)*.38)
            if end-xx<.05:continue
            front=zz+rng.uniform(-.018,.018)
            pts=[r(xx,front+.045),r(xx+.04,front),r(end-.03,front),r(end,front+.045),r(end,zz+.48),r(xx,zz+.48)]
            prism(p,pts,-UP*.055,rng.choice(['PizarraNoche','PizarraPolvo','PizarraAzul','PizarraSombra']))
    beam(p,r(-.16,-.28)-UP*.077,r(w+.16,-.28)-UP*.077,.14,.18,'MaderaAvellana')

def library():
    f=Marco('Lector_Del_Archivo',(1060,548),(1515,580),(1125,507));p=f.p
    l,L=wall(f,(1055,538),(1316,465))
    r,R=wall(f,(1316,465),(1504,564))
    library_wall(p,l,L,2.90,4.29,9331);library_wall(p,r,R,4.29,2.64,1642)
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
    # Cerchas altas que asoman bajo la cumbrera, con tornapuntas curvos.
    joint=f.img(1316,465,0)
    for q,xa,xb in ((l,L*.65,L),(r,0,R*.44)):
        beam(p,q(xa,2.70,-.14),q(xb,3.90,-.14),.11,.12,'TroncoArchivo')
        curve=[q(xa,2.25,-.15),q(xa+.056*(xb-xa),2.65,-.15),q(xa+.31*(xb-xa),3.05,-.15),q(xb,3.40,-.15)]
        tubo(p,curve,[.103,.095,.077,.063],'MaderaAvellana',pasos=3,segmentos=6)

def armillary():
    f=Marco('Armilar_Del_Lector',(1316,530),(1374,530),(1316,506));p=f.p
    orb=V(0,3.04,0)
    elipsoide(p,orb,(.166,.171,.166),'LatonLuz',relieve=.015,subdiv=2)
    # Los planos se cortan por el mismo centro. El anillo ecuatorial queda oblicuo.
    axes=[(V(1,.22,.20),V(-.12,.76,-.58),1.00,.70,.047),
          (V(.36,.25,.86),V(-.26,.97,0),.80,.88,.034),
          (V(.85,.40,-.36),V(-.30,.16,-.89),.92,.62,.032)]
    for n,(h,v,rx,ry,g) in enumerate(axes):
        h=h.normalized();v=(v-h*h.dot(v)).normalized(); pts=[]
        for i in range(46):
            a=i*math.tau/45
            pts.append(orb+h*(rx*math.cos(a))+v*(ry*math.sin(a)))
        p.sweep(pts,[g]*len(pts),'LatonLuz' if n==0 else 'LatonArchivo',segments=6,smooth=True)
        for i in (0,13,27):elipsoide(p,pts[i],(.040,.049,.043),'LatonLuz',subdiv=1)
    p.frustum(orb-UP*.92,UP,.063,.030,1.88,8,'LatonArchivo')
    for yy,rad in ((2.04,.071),(2.14,.123),(3.92,.066)):
        p.frustum(V(0,yy,0),UP,rad,rad*.7,.075,8,'LatonLuz')
    p.frustum(V(0,1.88,0),UP,.01,.061,.17,6,'LatonArchivo')

def pedestal(name,variant):
    f=Marco(name,(0,0),(1,0),(0,1));p=f.p
    ang=math.radians([-16,-3,19][variant]);q=lambda x,y,z:V(x*math.cos(ang)+z*math.sin(ang),y,-x*math.sin(ang)+z*math.cos(ang))
    def base(by,thick,width,depth,mat):
        prism(p,[q(x,by,z)for x,z in ((-width/2,-depth/2),(width/2,-depth/2),(width/2,depth/2),(-width/2,depth/2))],UP*thick,mat)
    base(0,.12,.87,.75,'MorteroArchivo');base(.12,.068,.78,.69,'LatonArchivo')
    base(.18,.77,.65,.55,'PiedraMalva');base(.95,.081,.77,.68,'PiedraClaraArchivo')
    base(1.03,.041,.75,.66,'LatonLuz')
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
    # Libro abierto con páginas inclinadas y dos líneas en cada cara.
    for s in (-1,1):
        verts=[q(s*.237,1.10,-.24),q(0,1.065,-.20),q(0,1.17,.18),q(s*.237,1.20,.20)]
        prism(p,verts,-UP*.042,'MarfilArchivo')
        for k in range(3):
            y=1.112+.019*k
            beam(p,q(s*.044,y,-.062+k*.066),q(s*.191,y+.021,-.062+k*.066),.009,.006,'LatonArchivo')

def gate():
    f=Marco('Porton_De_Raices',(1294,154),(1460,157),(1299,140));p=f.p
    # Centro exactamente en la junta de las dos hojas; barre una luz de 2,7 m.
    q=lambda x,y,z:V(x,y,z)
    cx=0;y=.035;w=2.58;h=3.12;r=w/2;s=y+h-r
    arch_profile(p,q,cx,y,w,h,.12,.05,'LuzDelUmbral')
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
                    tubo(p,[bud,bud+V(side*.075,.11,0),top],[.039,.029,.011],'HierroForja',pasos=2,segmentos=4)
                    towards=V(side*(.060 if sidebud==1 else -.045),.091,0)
                    leaf=[top-towards,top+V(-towards.y,0,-.018)*.40,top+towards,top+V(towards.y,0,-.018)*.40]
                    prism(p,leaf,V(0,0,.031),'TroncoArchivo')
        tubo(p,[q(side*.042,.04,-.14),q(side*.053,.84,-.155),q(side*.12,1.55,-.13),q(side*.05,2.47,-.13),q(side*.07,2.96,-.12)],
             [.084,.106,.093,.055,.027],'TroncoArchivo',pasos=3,segmentos=7)
        # Tallo ornamental de la chapa inferior y voluta en el travesaño.
        for k in range(3):
            x=side*(.34+.34*k)
            pts=[q(x+.10*math.cos(t*.41),.26+.091*math.sin(.41*t),-.117) for t in range(15)]
            p.sweep(pts,[.017]*len(pts),'LatonArchivo',segments=5)
        timber(p,q,side*.04,.115,side*(r-.055),.115,-.092,.070,'HierroForja')
        # Zarcillos claros sobre el cimiento; las dos raíces de bóveda son del kit de caverna.
        root=[q(side*1.78,.04,-.18),q(side*1.60,.42,-.18),q(side*1.54,.89,-.075),q(side*1.69,1.34,.04),q(side*1.79,1.75,.13)]
        tubo(p,root,[.125,.145,.094,.058,.021],'RaizMalva',pasos=3,segmentos=7)
        upper=[q(side*1.76,1.31,.08),q(side*1.62,1.95,.044),q(side*1.60,2.56,.055),q(side*1.32,3.05,.048),q(side*1.02,3.32,.09)]
        tubo(p,upper,[.088,.106,.09,.065,.015],'RaizClara',pasos=3,segmentos=7)
        for dx in (.13,.28):
            tubo(p,[root[1],q(side*(1.66+dx),.25,-.22),q(side*(1.84+dx),.021,-.33)],[.069,.044,.009],'RaizClara',pasos=3,segmentos=7)
    elipsoide(p,q(0,h+.17,-.045),(.11,.17,.068),'LatonLuz',subdiv=2)

# C11.03. El pendón tiene su ancla en el pretil; la mesa, en el suelo de la calle.
TESTIMONIOS = {'Estandarte_Del_Arbol': (703,363,2.55), 'Mesa_De_La_Emulsion': (322,372,1.4)}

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

def photo_table():
    f=Marco('Mesa_De_La_Emulsion',(302,375),(342,368),(312,355))
    p=f.p;q=f.q;w=f.w;d=f.d;h=.74
    table(p,q,w,d,h)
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
PLACAS = {
    'Relieve_Evacuacion': (573,231,2.7), 'Relieve_Reparacion': (624,227,2.7),
    'Relieve_Despedida': (673,218,2.7), 'Mordaza_De_Nara': (726,163,3.6),
}

def stone_plate(nombre,motivo):
    p=piece(nombre)
    yaw=math.radians((-9,1,13)[motivo])
    def q(x,y,z):
        z+=.135*y
        return V(x*math.cos(yaw)+z*math.sin(yaw),y,-x*math.sin(yaw)+z*math.cos(yaw))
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
    f=Marco('Mordaza_De_Nara',(712,166),(741,161),(711,156));p=f.p;q=f.q
    w=f.w;d=f.d;h=.65
    table(p,q,w,d,h)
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

SITIOS.update(TESTIMONIOS)
SITIOS.update(PLACAS)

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
    termina(collection_name='SubbosqueArquitectura',view='sur',fondo=(.14,.11,.19))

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
    for nombre in SITIOS:
        if nombre not in pieces:continue
        obj=pieces[nombre];obj.hide_render=False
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
