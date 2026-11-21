"""Bajíos de C06. Un objeto por malla y escala métrica, con el agua en la cota local cero.

Recortes en Art/PantanoOlvido/referencia/det-*. Las rocas tienen repisas inclinadas,
chaflán malva, pared fría en sombra, grietas de corte, sombra húmeda en el pie,
líquen en placas, musgo que rebasa parte del canto y lajas escalonadas sumergidas.
El musgo del muelle forma colchoncitos de distinto tamaño sobre el canto de
la madera. El labio exterior se descuelga en mechones cortos de punta roma.
Entre las colonias se ven motas sueltas y madera desnuda.
La espuma forma filetes rotos, lenguas de vuelta, burbujas, un pie blanco
muy fino, bordes azulados y fragmentos desiguales siguiendo el canto.
"""
import math
import random
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_formas import MATERIALS, brizna, elipsoide, piece, termina

MATERIALS.update({
    'PenaSol': (.49,.44,.54), 'PenaLateral': (.35,.32,.42),
    'PenaGrieta': (.22,.21,.29), 'LiquenDorado': (.56,.49,.24),
    'SedaMusgo': (.35,.36,.16), 'SedaLuz': (.53,.50,.24), 'MusgoPantano': (.22,.26,.12),
    'EspumaPantano': (.73,.85,.83),'EspumaVelada': (.39,.62,.64),
})

def lam(p, pts, faces, material):
    p.mesh(pts, faces, material, double=True)

def mezcla(a,b,t):
    return tuple(v+(w-v)*t for v,w in zip(a,b))

def briznas_borde(p,x,y,z,rng):
    for k in range(4):
        t=rng.uniform(0,math.tau)
        brizna(p,(x,y-.01,z),(math.cos(t),0,math.sin(t)),rng.uniform(.045,.10),
               .012,'SedaLuz' if k==0 else 'SedaMusgo',(x,y-.11,z),arco=.4)

def mancha(p,x,y,z,rx,rz,material,rng,pendiente=0):
    pts=[(x,y+.003,z)]
    for i in range(7):
        a=(i+rng.uniform(-.15,.15))*math.tau/7
        dx=rx*math.cos(a)*rng.uniform(.70,1.12)
        dz=rz*math.sin(a)*rng.uniform(.74,1.1)
        pts.append((x+dx,y+dz*pendiente,z+dz))
    lam(p,pts,[[0,1+i,1+(i+1)%7] for i in range(7)],material)

def piedra(p,x,z,rx,rz,h,seed):
    rng=random.Random(seed)
    # Planos de pizarra quebrados de aristas redondeadas, con base medio hundida.
    ring=[]; mid=[]; top=[]
    n=8
    coords=[(-.71,-1),(.47,-1),(.96,-.55),(.94,.50),(.48,1),(-.53,.92),(-1,.53),(-.98,-.58)]
    tilt=rng.uniform(-.24,.27)
    slope_x=rng.uniform(-.28,.24)
    shoulder=rng.uniform(-.18,.20)
    for u,v in coords:
        u+=rng.uniform(-.17,.17); v+=rng.uniform(-.15,.15)
        ring.append((x+u*rx*.91,-.23,z+v*rz))
        mid.append((x+u*rx*(1+rng.uniform(-.04,.12)),h*rng.uniform(.38,.68),z+v*rz))
        xx=(u*rng.uniform(.59,.91)+shoulder)*rx
        zz=v*rz*rng.uniform(.60,.84)
        top.append((x+xx,h+zz*tilt+xx*slope_x,z+zz))
    center=(x,h,z)
    for i,a in enumerate(top):
        j=(i+1)%n; b=top[j]; ma=mid[i]; mb=mid[j]
        # Caras con dirección de luz continua para que la grieta se lea a distancia.
        lateral='PenaLateral' if i in (0,1,7) else 'PenaGrieta' if i in (2,4) else 'PenaSol'
        lam(p,[ring[i],ring[j],mb,ma],[[0,1,2,3]],lateral)
        lam(p,[ma,mb,b,a],[[0,1,2],[2,3,0]],'PenaSol' if i in (0,6,7) else lateral)
        lam(p,[a,b,center],[[0,1,2]],'PenaSol')
        # Manchas de humedad y grietas triangulares que siguen la cara; no un ruido uniforme.
        if i in (0,1,6,7):
            t=rng.uniform(.2,.7)
            p0=mezcla(a,b,t); p1=mezcla(ma,mb,t+.06)
            p2=mezcla(mezcla(ring[i],ring[j],t-.03),p1,.53)
            def relief(q):
                return (q[0]+(q[0]-x)*.012,q[1]+.002,q[2]+(q[2]-z)*.012)
            v=[relief(k) for k in (p0,mezcla(a,b,t+.045),p1,p2)]
            lam(p,v,[[0,1,2],[0,2,3]],'PenaGrieta')
        if i in (0,1,7) and rng.random()<.77:
            aa=mezcla(a,b,.18); bb=mezcla(a,b,.69)
            for j2 in range(3):
                t=j2/3
                va=mezcla(aa,bb,t); vb=mezcla(aa,bb,min(t+.38,1))
                tip=mezcla(mezcla(va,vb,.53),mezcla(ma,mb,.30+t*.45),rng.uniform(.25,.73))
                lam(p,[relief(va),relief(vb),relief(tip)],[[0,1,2]],'SedaMusgo')
    # Varias manchas por cima dejan entrever las lascas claras del esquisto.
    # Tapiz mayor de musgo en un flanco, con puntas que se acomodan a la piedra.
    for k in range(19):
        theta=rng.uniform(-1.3,1.8)
        radius=rng.uniform(.31,.68)
        dx=(math.cos(theta)*radius+shoulder)*rx
        dz=math.sin(theta)*radius*rz
        mancha(p,x+dx,h+tilt*dz+slope_x*dx+.009,z+dz,rx*rng.uniform(.10,.23),
               rz*rng.uniform(.10,.25),rng.choice(('SedaMusgo','SedaMusgo','SedaLuz')),rng,tilt)
    for j in range(17):
        dx=rng.uniform(-.63,.63)*rx; dz=rng.uniform(-.56,.56)*rz
        mancha(p,x+dx,h+tilt*dz+slope_x*dx+.005,z+dz,rx*rng.uniform(.06,.27),rz*rng.uniform(.07,.23),
               rng.choice(('SedaMusgo','SedaMusgo','SedaLuz','LiquenDorado')),rng,tilt)
    if h>.38:
        briznas_borde(p,x-.13*rx,h+.014,z,rng)

def banco(nombre,grupo,seed):
    p=piece(nombre)
    for i,(x,z,rx,rz,h) in enumerate(grupo):
        piedra(p,x,z,rx,rz,h,seed+31*i)

def cojin(p, x, y, z, ancho, fondo, alto, color, rng):
    """Casquete de musgo aplastado contra una cara horizontal, con festones en el contorno."""
    n=9 if ancho>.055 else 7 if ancho>.017 else 5
    planta=[]
    for i in range(n):
        a=(i+rng.uniform(-.15,.15))*math.tau/n
        escala=rng.uniform(.90,1.12)
        planta.append((ancho*math.cos(a)*escala,fondo*math.sin(a)*escala))
    vertices=[]
    perfil=((1.,-.12),(.86,.42),(.48,.85),(.19,1.)) if ancho>.017 else ((1.,-.12),(.57,.85),(.20,1.))
    for fraccion,cota in perfil:
        for dx,dz in planta:
            vertices.append((x+dx*fraccion+.10*ancho*cota,y+alto*cota,z+dz*fraccion))
    caras=[]
    for j in range(len(perfil)-1):
        for i in range(n):
            k=j*n+i; m=j*n+(i+1)%n
            caras.append([k,m,m+n,k+n])
    caras.extend([list(reversed(range(n))),list(range(len(vertices)-n,len(vertices)))])
    p.mesh(vertices,caras,color,smooth=True)


def fleco_romo(p,x,z,largo,ancho,color,rng):
    """Lóbulo corto de sección lenticular, doblado sobre el canto y redondeado por abajo."""
    curva=rng.uniform(-.48,.48)*ancho
    inclinacion=rng.uniform(-.18,.18)
    n=5;vertices=[]
    perfil=((.0,.89),(.21,1.),(.61,.75),(.88,.62),(1.,.19))
    for t,r in perfil:
        # La primera fila arranca bajo el cojín. El exterior abraza el lateral de la viga.
        eje_z=z+.018*math.exp(-9*t)-.009*math.sin(math.pi*t)
        eje_x=x+curva*math.sin(2.2*t)+t*largo*inclinacion
        for i in range(n):
            a=i*math.tau/n
            vertices.append((eje_x+ancho*r*math.cos(a),.012-largo*t,eje_z+.40*ancho*r*math.sin(a)))
    caras=[]
    for j in range(len(perfil)-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n
            caras.append((a,a+n,b+n,b))
    caras.extend((tuple(range(n)),tuple(reversed(range(len(vertices)-n,len(vertices))))))
    p.mesh(vertices,caras,color,smooth=True)


def tapiz_de_canto(p, cx, radio, z, rng):
    """La alfombrilla dobla sobre la testa de madera. Las ondas del borde unen los distintos flecos."""
    n=10
    vertices=[]
    fase=rng.random()*math.tau
    for j in range(n+1):
        t=j/n
        sobre=math.sin(math.pi*t)**.52
        x=cx+(2*t-1)*radio
        d=sobre*(.022+.008*math.cos(t*13+fase)+rng.uniform(-.003,.004))
        base=z+rng.uniform(-.002,.002)
        vertices.extend([(x,.006,base+.030),(x,.012+.005*sobre,base+.011),
                         (x,-d*.66,base-.003),(x,-d,base+.001),
                         (x,-d+.002,base+.008)])
    caras=[]
    for j in range(n):
        for i in range(4):
            a=5*j+i
            caras.append((a,a+1,a+6,a+5))
    p.mesh(vertices,caras,'SedaMusgo',double=True,smooth=True)


def verdin(nombre,seed,colonias):
    p=piece(nombre);rng=random.Random(seed)
    # Origen en el travesaño, cara exterior hacia -z. Unas bocas se juntan por el
    # dorso; otras dejan ver el canto de la tabla entre cojín y cojín.
    for i,(cx,w) in enumerate(colonias):
        fondo=rng.uniform(.039,.051)
        x0=cx-.15*w
        cojin(p,x0,.002,.015,w*.84,fondo,.011,'MusgoPantano',rng)
        tapiz_de_canto(p,cx+.023*w,w*.93,-.021,rng)
        for j in range(4 if w>.09 else 3):
            xx=cx+w*(-.73+j*.43)+rng.uniform(-.06,.06)*w
            zz=.010+rng.uniform(-.014,.017)
            cojin(p,xx,.006,zz,w*rng.uniform(.28,.43),fondo*rng.uniform(.60,.79),
                  rng.uniform(.009,.018),'SedaMusgo' if j!=1 else 'SedaLuz',rng)
        cantidad=max(3,round(w*53))
        for j in range(cantidad):
            u=(j+rng.uniform(.12,.88))/cantidad
            xx=cx+(2*u-1)*w*.93
            ancho=rng.uniform(.007,.014)
            largo=rng.uniform(.026,.057)
            if w>.060 and (i+j)%5==0: largo=rng.uniform(.066,.079)
            z=-.018+rng.uniform(-.005,.005)
            tono='SedaLuz' if (j+2*i)%5==1 else 'SedaMusgo' if j%3 else 'MusgoPantano'
            fleco_romo(p,xx,z,largo,ancho,tono,rng)
            if j%2==0:
                cojin(p,xx,.009,z+.012,ancho*1.75,ancho*1.30,rng.uniform(.004,.008),tono,rng)
        # Puntos de liquen pequeños, agrupados en un extremo en lugar de cubrir la mata entera.
        for j in range(4):
            x=cx+w*(.12+.48*j/4+rng.uniform(-.09,.07))
            cojin(p,x,.012,.014+rng.uniform(-.010,.011),rng.uniform(.003,.007),
                  rng.uniform(.004,.008),.0025,'LiquenDorado',rng)
    for (x1,w1),(x2,w2) in zip(colonias,colonias[1:]):
        a=x1+w1;b=x2-w2
        if b-a<.007:continue
        for k in range(2):
            x=a+(b-a)*(.13+.53*k)
            cojin(p,x,.001,rng.uniform(.010,.024),rng.uniform(.004,.011),.007,
                  rng.uniform(.005,.010),'MusgoPantano' if k==0 else 'SedaMusgo',rng)

def espuma():
    p=piece('Espuma_De_Cantil'); rng=random.Random(1306)
    # Tres orlas discontinuas: se apoyan fuera de la cara del peñasco, 6 mm sobre el agua.
    for row,(radius,span) in enumerate(((.40,2.3),(.48,1.5),(.57,.98))):
        n=(22,14,11)[row]
        for k in range(n):
            if rng.random()<.2+row*.13: continue
            a=-math.pi/2+(k/n-.5)*span
            step=span/n*rng.uniform(.52,1.09)
            width=rng.uniform(.005,.023)/(row+1)**.35
            def pos(angle,r,y):
                return (math.cos(angle)*r*1.39,y,math.sin(angle)*r*.81)
            y=.006+.0015*row
            lam(p,[pos(a,radius,y),pos(a+step*.46,radius+width,y),pos(a+step,radius,y),
                   pos(a+step*.5,radius-width*.58,y)],[[0,1,2,3]],'EspumaPantano' if row==0 else 'EspumaVelada')
    for j in range(13):
        x=rng.uniform(-.44,.44); z=-rng.uniform(.28,.43)
        mancha(p,x,.008,z,rng.uniform(.012,.033),.009,'EspumaPantano',rng)

banco('Risco_De_Entrada',[(0,.24,.64,.43,.76),(-.47,.12,.42,.47,.45),(.58,.29,.39,.35,.52),
                          (.11,-.16,.40,.26,.45),(-.53,-.25,.29,.22,.27),(.55,-.13,.29,.24,.31)],120)
banco('Banco_De_Pizarras',[(-.41,.14,.38,.26,.38),(.06,.18,.40,.29,.54),(.42,.19,.26,.24,.39),
                           (-.31,-.12,.28,.19,.26),(.31,-.14,.25,.18,.24),(-.58,-.16,.19,.16,.17)],351)
banco('Laja_Sumergida',[(0,0,.19,.14,.082),(.15,.018,.092,.064,.041),(-.13,-.05,.07,.06,.029)],421)
verdin('Verdin_De_Travesano',392,[(-.19,.095),(.06,.14),(.28,.047)])
verdin('Musgo_De_Amarre',197,[(-.08,.081),(.04,.045)])
espuma()
termina('PantanoBajios',fondo=(.16,.22,.24))
