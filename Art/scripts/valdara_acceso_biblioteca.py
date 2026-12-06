"""Biblioteca de Lira, exterior. Blender en segundo plano, desde la raíz del repo.

blender -b -t 3 -P Art/scripts/valdara_acceso_biblioteca.py -- /tmp/ronda [final]
El último argumento guarda el fuente montado y el FBX en Art/Valdara/biblioteca/exterior.
"""
import math
import os
import random
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from kit_base import MATERIALS, U, piece, pieces, ring, _apply_soft_normals
from kit_formas import bloque, curva, elipsoide, tubo

args = sys.argv[sys.argv.index('--') + 1:]
out = Path(args[0]).resolve()
out.mkdir(parents=True, exist_ok=True)
asset = Path(__file__).resolve().parents[1] / 'Valdara/biblioteca/exterior'
rng = random.Random(9156)
placement = {}

# Colores de albedo en sRGB; la vista de Blender emplea su conversión lineal.
palette = dict(Corteza='865235', Siena='985f38', Surco='513324', LomoCorteza='ac7746',
               Viga='5b3827', Nogal='92562f', MielMadera='bd8250', Roble='aa693c',
               Musgo='69772d', Olivo='93953a', Liquen='b6ad48', SombraHoja='4d5e29',
               Hierro='4a4439', Bronce='c38e42', OroViejo='a16f32', LuzMiel='ffd784',
               Arenisca='c5a68c', LosaMalva='a9928d', LosaCrema='dbc2a3', Junta='81716a',
               Estandarte='864634', Tejuelo='e5c690', Papel='dfcdaa', LibroCiruela='705166',
               LibroOliva='5e6848', LibroAzul='526372', Barro='b36e4c', FlorParda='765078',
               FlorVioleta='a378b5', Lila='c6a0d5', FlorBlanca='e4dca9', Hoja='778239', LechoLiquen='526435', HiedraVerdal='859245', HiedraNueva='bbc357', OroDeHoja='dccb71')
def rgb(s):
    def linear(a):
        a = int(a,16) / 255
        return ((a + .055) / 1.055)**2.4 if a>.04045 else a/12.92
    return tuple(linear(s[i:i+2]) for i in (0,2,4))
MATERIALS.update({k:rgb(v) for k,v in palette.items()})

def tile_for(mat):
    if mat in ('Corteza','Siena','Surco','LomoCorteza'): return 'Estrias de siena',.54
    if mat in ('Nogal','Viga','Roble','MielMadera'): return 'Veta de roble',.90
    if mat in ('Arenisca','LosaMalva','LosaCrema','Junta'): return 'Grano de arenisca',.68
    if mat in ('LechoLiquen','HiedraVerdal','HiedraNueva','OroDeHoja'): return 'Pinceladas de liquen',.82
    return None,0

def obj(name,pos=(0,0,0)):
    placement[name]=pos
    return piece(name)

def disc(p,center,axis,r,depth,n,mat):
    x,y,z=center
    if axis!='z': raise ValueError(axis)
    p.frustum((x,y,z-depth/2),(0,0,1),r,r,depth,n,mat)

def beam(p,a,b,r,m,n=7):
    p.sweep([a,b],[r,r],m,segments=n)

def bark(p,points,radii,seed,strands=5):
    # Dibuja las estrías sobre la piel siguiendo su tangente a lo largo de la torsión.
    paths=[Vector(q) for q in curva(points,3)]
    n=len(paths)
    rs=[]
    for j in range(n):
        u=j/(n-1)*(len(radii)-1)
        k=min(len(radii)-2,int(u))
        rs.append(radii[k]+(radii[k+1]-radii[k])*(u-k))
    p.sweep(paths,rs,'Corteza',segments=11)
    former=None
    frames=[]
    for j,pt in enumerate(paths):
        tan=(paths[min(j+1,n-1)]-paths[max(j-1,0)]).normalized()
        normal=(tan.cross(Vector((0,0,1))) if former is None else former-tan*former.dot(tan)).normalized()
        if normal.length<.01: normal=tan.orthogonal().normalized()
        former=normal
        frames.append((normal,tan.cross(normal).normalized()))
    for i in range(strands):
        st=i*math.tau/strands+seed
        # La estría nace en la corteza: una sección triangular abierta contra ella.
        # Las caras enterradas de un tubo cerrado nunca cambian su silueta ni la sombra.
        trail=[]; normals=[]
        samples=sorted(set(range(0,n,2))|{n-1})
        for j in samples:
            t=j/(n-1); pt=paths[j]; rad=rs[j]; u,v=frames[j]
            ang=st+.7*t+.18*math.sin(4.8*t+seed+i)
            radial=u*math.cos(ang)+v*math.sin(ang)
            across=-u*math.sin(ang)+v*math.cos(ang)
            width=max(.014,rad*(.069 if i%3 else .115))
            center=pt+radial*rad*.968
            trail.extend((center-across*width,center+radial*width*.83,center+across*width))
            normals.append(U(*radial))
        faces=[]
        for j in range(len(samples)-1):
            for k in range(2):
                ix=j*3+k
                order=[ix,ix+1,ix+4,ix+3]
                a,b,c=[U(*trail[l]) for l in order[:3]]
                if (b-a).cross(c-a).dot(normals[j]) < 0: order.reverse()
                faces.append(order)
        shade=('Siena','Surco','LomoCorteza','Siena','Surco')[i%5]
        p.mesh(trail,faces,shade,recalc=False)


def body():
    # Abre la mitad inferior del fuste hacia el umbral. Las líneas de sección ondulan juntas.
    p=obj('Biblioteca_Arbol_Tronco')
    # El sistema de día ya apunta al slot 8 del renderer de Valdara guardado.
    p.mats=['Corteza','Siena','Surco','LomoCorteza','Musgo','Olivo','Liquen','SombraHoja','LuzMiel']
    levels=[(-.18,3.35),(1.05,3.05),(2.6,2.9),(4.0,2.82),(5.1,2.75),(6.6,2.54),(8.2,2.42),(9.5,2.08),(10.5,1.58)]
    columns=82
    def skin(j,k):
        y,r=levels[k]; a=j*math.tau/columns
        wob=.08*math.sin(3*a+y*.36)+.09*math.sin(7*a+.29*y)+.063*math.sin(23*a-.18*y)
        tt=a+.035*math.sin(y*.72+a*2)
        return ((r+wob)*math.sin(tt)+.065*y, y, -(r+wob)*math.cos(tt)+.06*math.sin(y))
    for j in range(columns):
        near=min(j,columns-1-j)
        for k in range(len(levels)-1):
            if (k<2 and near<=5) or (k==2 and near<=3): continue
            vs=[skin(j,k),skin(j+1,k),skin(j+1,k+1),skin(j,k+1)]
            p.mesh(vs,[(0,1,2,3)],('Corteza','Corteza','Siena','Surco','Corteza','LomoCorteza','Siena')[j%7],smooth=True,recalc=False)
    # El óculo se reconoce como el mismo vidrio del sistema de día preexistente.
    disc(p,(-.64,4.93,-3.265),'z',.626,.08,32,'LuzMiel')
    for side in (-1,1):
        p.frustum((side*1.38,2.18,-3.77),(0,1,0),.14,.215,.46,6,'LuzMiel',phase=math.pi/6)
    # Líneas de veta largas en el dorso y los flancos. Se abren en la puerta.
    for j in range(1,43):
        a=j*math.tau/43
        if min(a,math.tau-a)<.55: continue
        i=round(j*columns/43)
        line=[skin(i,q) for q in range(len(levels))]
        tubo(p,line,[.034,.05,.036,.044,.032,.035,.043,.035,.016],
             'Surco' if j%3 else 'LomoCorteza',pasos=3,segmentos=5)
    # Ramificación superior que enlaza la copa existente y mantiene el árbol por detrás.
    for i in range(10):
        a=i*math.tau/10+.18
        dx,dz=math.cos(a),math.sin(a)
        bark(p,[(dx*.9,6.8+(.5 if i%2 else 0),dz*.9),(dx*2.12,8.2,dz*1.9),
                (dx*3.3-dz*.45,9.3,dz*3.2+dx*.45),(dx*4.7-dz*.58,10.4,dz*4.7+dx*.58),
                (dx*6.45,11.3+.6*math.sin(i),dz*6.45)],[.88,.76,.55,.38,.16],i,5)
    # Líquenes en las grietas sin cubrir la veta, también en la cara trasera.
    for j in range(65):
        q = rng.randrange(1,columns)
        if min(q,columns-q)<8: continue
        k = rng.choice([0,1,2,3,4])
        a=Vector(skin(q,k)).lerp(Vector(skin(q,k+1)),rng.uniform(.10,.86))
        a+=Vector((math.sin(q*math.tau/columns)*.022,0,-math.cos(q*math.tau/columns)*.022))
        for n in range(4):
            leaf(p,tuple(a+Vector((rng.uniform(-.1,.1),rng.uniform(-.19,.19),rng.uniform(-.06,.06)))),
                 rng.uniform(.08,.19),rng.uniform(0,math.tau),rng.uniform(-.80,.30),['Musgo','Olivo','Liquen','SombraHoja'][n])
    # Contrafuertes grandes, tallados como piezas sueltas. Las dos raíces frontales enmarcan la librería.
    for i in range(11):
        a=math.radians(46+i*26.8)
        dx,dz=math.sin(a),-math.cos(a)
        base=(3.6*dx,0,3.6*dz)
        root=obj(f'Raiz_{i+1:02}',base)
        reach=5.2+.8*math.sin(i*2.19)
        coords=[(1.45*dx,6.4+.7*math.sin(i),1.4*dz),(2.15*dx+.4*dz,4.6,2.25*dz-.4*dx),
                (3.05*dx-.42*dz,2.2,3.07*dz+.42*dx),(3.88*dx-.7*dz,.93,3.85*dz+.7*dx),
                (reach*dx-.4*dz,.18,reach*dz+.4*dx),((reach+.65)*dx,-.15,(reach+.65)*dz)]
        # En la vista desde el río varias raíces se abren y vuelven a la base.
        coords[-1]=(coords[-1][0]+dz*.46, -.14, coords[-1][2]-dx*.46)
        if i==10:
            coords=[(-1.8,6.6,-.8),(-2.3,4.7,-1.7),(-4.05,2.79,-2.28),(-4.37,1.36,-2.92),
                    (-4.55,.34,-3.48),(-4.98,-.1,-4.15)]
        bark(root,[tuple(Vector(q)-Vector(base)) for q in coords], [.39,.72,.74,.65,.31,.055],i+.4,7)
        secondary=[coords[2],tuple(Vector(coords[3])+Vector((dz*.55,-.28,-dx*.55))),
                   (dx*(reach-.6)+dz, .29,dz*(reach-.6)-dx),(dx*(reach+.35)+dz*1.4,-.08,dz*(reach+.35)-dx*1.4)]
        if i==10:
            secondary=[coords[2],(-4.18,1.05,-2.18),(-4.85,.30,-2.78),(-5.52,-.13,-3.08)]
        bark(root,[tuple(Vector(q)-Vector(base)) for q in secondary],[.32,.36,.18,.032],i,4)

def mason():
    for i in range(6):
        z=-7.05+.37*i
        p=obj(f'Peldano_{i+1:02}',(0,0,z))
        h=.16*(i+1)
        edges=[-1.32,-.65,.10,.76,1.32] if i%2 else [-1.32,-.91,-.16,.60,1.32]
        # Cuerpos cerrados hasta el firme, con juntas y caras laterales asentadas.
        bloque(p,(0,h*.47,.19),(2.61,h*.94,.385),'Junta',.022)
        for j,(a,b) in enumerate(zip(edges,edges[1:])):
            mat=('Arenisca','LosaMalva','LosaCrema','Arenisca','LosaCrema')[(i+j*2)%5]
            bloque(p,((a+b)/2,h-.08,.17),(b-a-.009,.16,.393),mat,.027,.006,i*17+j)
    # La senda del puente B entra en oblicuo por el lado derecho de la escalera.
    # El hombro enlosa el desnivel hasta el camino antiguo: su mortero es además la
    # superficie física continua que se exporta al MeshCollider de Unity.
    p=obj('FaldaDelPuente',(1.24,0,-7.24))
    width=1.57; depth=2.39
    def surface(x,z):
        high=-.015+.97*(z/depth)
        return .006 + (high+.014)*(1-max(0,min(1,(x-.08)/(width-.08))))
    nx,nz=4,6
    vertices=[(width*j/nx,surface(width*j/nx,depth*k/nz),depth*k/nz)
              for k in range(nz+1) for j in range(nx+1)]
    top=len(vertices)
    vertices.extend([(x,-.105,z) for x,_,z in vertices.copy()])
    faces=[]
    for k in range(nz):
        for j in range(nx):
            a=k*(nx+1)+j; b=a+1; c=b+nx+1; d=a+nx+1
            faces.extend([(a,b,c),(a,c,d),(top+a,top+d,top+c,top+b)])
    outline=list(range(nx+1))+[k*(nx+1)+nx for k in range(1,nz+1)]
    outline+=[nz*(nx+1)+j for j in range(nx-1,-1,-1)]+[k*(nx+1) for k in range(nz-1,0,-1)]
    for a,b in zip(outline,outline[1:]+outline[:1]): faces.append((b,a,a+top,b+top))
    p.mesh(vertices,faces,'Junta')
    p=obj('LajasDelPuente',(1.24,0,-7.24))
    for k in range(nz):
        cuts=[0,.32,.92,1.57] if k%2 else [0,.65,1.21,1.57]
        for j,(l,r) in enumerate(zip(cuts,cuts[1:])):
            l+=.015; r-=.015
            z0=k*depth/nz+.012; z1=(k+1)*depth/nz-.012
            border=[(l,z0+.04),(l+.04,z0),(r-.049,z0),(r,z0+.041),(r,z1-.035),
                    (r-.032,z1),(l+.046,z1),(l,z1-.038)]
            pts=[(x,surface(x,z)+h,z) for (x,z) in border for h in (-.012,.022)]
            p.hull(pts,['Arenisca','LosaMalva','LosaCrema'][(j+k//2)%3])
    p=obj('Descansillo',(0,0,-4.86))
    bloque(p,(0,.445,1.06),(4.5,.89,2.14),'Junta',.055)
    # Zócalo de piedra aparejada. Los laterales se ven desde el puente al rodear las raíces.
    stone=['Arenisca','LosaMalva','Junta','LosaMalva']
    for row in range(3):
        edges=[-2.26,-1.48,-.63,.18,1.02,1.72,2.26] if row%2 else [-2.26,-1.83,-1.16,-.27,.43,1.18,2.26]
        for j,(a,b) in enumerate(zip(edges,edges[1:])):
            bloque(p,((a+b)/2,.13+.29*row,.0),(b-a-.018,.286,.12),stone[(row+j)%4],.025,.008,9*row+j)
        for side in (-1,1):
            for k in range(3):
                bloque(p,(side*2.22,.13+.29*row,.34+.699*k),(.12,.29,.685),stone[(row+k)%4],.025,.008,row+k)
    for k in range(4):
        edges=[-2.25,-1.47,-.73,.13,.85,1.64,2.25] if k%2 else [-2.25,-1.90,-1.1,-.3,.48,1.26,2.25]
        for j,(a,b) in enumerate(zip(edges,edges[1:])):
            bloque(p,((a+b)/2,.90,(k+.5)*.53),(b-a-.009,.12,.53),
                   ('Arenisca','LosaCrema','LosaMalva')[(k+j//2)%3],.015,.003,k*7+j)

def arch(p,cx,cy,z,r,t,m):
    for j in range(19):
        a,b=math.pi*j/19,math.pi*(j+1)/19
        vs=[(cx+rr*math.cos(ang),cy+rr*math.sin(ang),zz) for zz in [z-.12,z+.12] for ang in [a,b] for rr in [r,r+t]]
        p.hull(vs,m[j%len(m)])
    for side in (-1,1):
        bloque(p,(cx+side*(r+t/2),cy*.5,z),(t,cy,.29),m[0],.035)

def portal():
    spring=1.64
    rad=1.055
    p=obj('Portada',(0,.96,-3.35))
    arch(p,0,spring,.03,rad,.22,['Nogal','Roble','Nogal','MielMadera'])
    arch(p,0,spring+.025,-.093,rad+.02,.062,['OroViejo','MielMadera'])
    for side in (-1,1):
        wing=obj('Hoja_Izquierda' if side<0 else 'Hoja_Derecha',(side*1.05,.96,-3.35))
        # Origen en la bisagra. Cada tabla termina en la curva, incluso con la puerta abierta.
        for i in range(5):
            x0=(i/5)*rad
            x1=((i+1)/5)*rad-.008
            def dh(x): return spring+math.sqrt(max(0,rad*rad-x*x))-.025
            def xx(x): return side*(x-rad)
            outline=[(xx(x0),.015),(xx(x1),.015),(xx(x1),dh(x1)),(xx((x0+x1)/2),dh((x0+x1)/2)),(xx(x0),dh(x0))]
            wing.hull([(x,y,z) for x,y in outline for z in (-.056,.062)],
                      ('Nogal','Roble','MielMadera','Roble','Nogal')[(i+(side+1)//2)%5])
            for j in range(2):
                x=xx(x0+(x1-x0)*(.25+.43*j))
                yy=.1+.12*((i+j)%3)
                upper=dh(x1)-.11
                tubo(wing,[(x,yy,-.059),(x+.013,yy+(upper-yy)*.28,-.059),
                           (x-.013,yy+(upper-yy)*.64,-.059),(x,upper,-.059)], [.006,.009,.006,.002],
                     'Nogal' if i%2 else 'Viga',pasos=2,segmentos=4)
        for yy in (.40,1.63):
            wing.hull([(side*x,yy+h,z) for x,h in [(0,-.07),(-.30,-.05),(-.42,0),(-.30,.05),(0,.07)] for z in (-.10,-.062)],'OroViejo')
            for x in (.055,.22):
                elipsoide(wing,(-side*x,yy,-.103),(.025,.025,.013),'Bronce',subdiv=1)
        x=-side*.86
        disc(wing,(x,1.11,-.095),'z',.077,.055,12,'Bronce')
        ring(wing,(x,.99,-.137),'z',.103,.026,.038,16,'Bronce')
    p=obj('Oculo',(-.64,4.93,-3.24))
    ring(p,(0,0,.045),'z',.78,.14,.30,32,'Viga')
    ring(p,(0,0,-.065),'z',.695,.085,.16,32,'MielMadera')
    ring(p,(0,0,-.107),'z',.63,.034,.063,32,'Bronce')
    for i in range(8):
        a=math.tau*i/8
        beam(p,(0,0,-.118),(.622*math.cos(a),.622*math.sin(a),-.118),.025,'Nogal')
    disc(p,(0,0,-.13),'z',.091,.06,12,'Bronce')
    # Nervios de madera viva sobre la puerta y en las dos ramas que abrazan el ojo.
    p=obj('Arquivolta_viva',(0,.96,-3.35))
    for side in (-1,1):
        bark(p,[(side*1.62,-.14,.24),(side*1.36,.82,.08),(side*1.33,1.86,.06),
                (side*1.04,2.52,.095),(side*.45,2.89,.18),(side*.10,3.30,.34)],
             [.30,.24,.23,.25,.23,.12],side*2,6)
    for side in (-1,1):
        p=obj('Farol_Izquierdo' if side<0 else 'Farol_Derecho',(side*1.38,2.18,-3.77))
        # La piel emisiva pertenece al mismo renderer que el vidrio del árbol para conservar día/noche.
        for i in range(6):
            a=i*math.tau/6+math.pi/6
            beam(p,(.143*math.sin(a),0,.143*math.cos(a)),(.217*math.sin(a),.46,.217*math.cos(a)),.017,'Hierro')
        for lo,hi,r0,r1 in [(-.07,0,.105,.17),(-.115,-.07,.053,.105),(.45,.50,.23,.255),(.50,.66,.255,.054),(.66,.70,.06,.036)]:
            p.frustum((0,lo,0),(0,1,0),r0,r1,hi-lo,6,'OroViejo' if hi<.01 or hi==.5 else 'Hierro')
        ring(p,(0,.748,0),'z',.066,.017,.025,12,'Hierro')
        tubo(p,[(0,.74,.55),(0,.91,.48),(0,.99,.27),(0,.97,.05),(0,.88,-.03),(0,.82,.006)],
             [.039,.043,.04,.032,.026,.017],'Hierro',pasos=3,segmentos=7)
        bloque(p,(0,.74,.52),(.17,.32,.095),'Hierro',.025)

leathers=['LibroOliva','Roble','LibroCiruela','Estandarte','LibroAzul','Nogal','Barro']
def books(p,left,right,y,z,seed,height=.38):
    local=random.Random(seed)
    x=left
    while x<right-.07:
        w=min(local.uniform(.077,.147),right-x)
        h=height*local.uniform(.77,1.15); depth=local.uniform(.20,.31)
        binding=local.choice(leathers)
        xx=x+w/2
        # Papel metido entre tapas de cuero y lomo con dos nervios y tejuelo.
        p.box(xx-w*.41,xx+w*.41,y+.006,y+h-.006,z-depth*.50,z+depth*.50,'Papel')
        for side in (-1,1):
            p.box(xx+side*w*.45-w*.05,xx+side*w*.45+w*.05,y,y+h,z-depth*.55,z+depth*.52,binding)
        bloque(p,(xx,y+h/2,z-depth*.48),(w,h,depth*.18),binding,.009)
        for ratio in (.18,.80):
            p.box(xx-w*.48,xx+w*.48,y+h*ratio-.006,y+h*ratio+.006,z-depth*.60,z-depth*.55,'OroViejo')
        if local.random()<.38:
            p.box(xx-w*.305,xx+w*.305,y+h*.60-.020,y+h*.60+.020,z-depth*.60,z-depth*.55,'Tejuelo')
        x+=w+.009

def shelf():
    p=obj('Estanteria',(-2.56,.12,-3.19))
    # Mueble protegido con dos costados esculpidos, cabecera en arco y fondo de tablillas.
    for i in range(11):
        x=(i-5)*.199
        h=2.93+.66*math.sqrt(max(0,1-(x/1.12)**2))
        bloque(p,(x,h/2,.27),(.197,h,.115),'Nogal' if i%3 else 'Viga',.011)
    for side in (-1,1):
        bloque(p,(side*1.086,1.52,0),(.14,3.04,.68),'Viga',.025)
        bloque(p,(side*1.084,1.45,-.318),(.097,2.9,.09),'MielMadera',.024)
    for i,y in enumerate((.12,.68,1.21,1.74,2.27,2.82)):
        bloque(p,(0,y,0),(2.28,.09,.70),'Roble',.022)
        bloque(p,(0,y-.025,-.353),(2.25,.054,.036),'MielMadera',.010)
        if i==1:
            books(p,-1,-.45,y+.048,-.08,i+332,.43)
            books(p,.17,.95,y+.048,-.07,i+14,.40)
            for k in range(3):
                bloque(p,(-.135,y+.09+k*.08,-.084),(.47-k*.028,.067,.32),leathers[k],.009,giro=k*3-2)
        elif i<5:
            books(p,-.997,(.98 if i!=3 else .46),y+.045,-.08,i+901,.44)
            if i==3:
                bloque(p,(.72,y+.17,-.05),(.43,.24,.31),'Nogal',.014)
                bloque(p,(.72,y+.17,-.213),(.14,.067,.019),'Bronce',.006)
        else:
            books(p,-.70,.18,y+.045,-.07,441,.29)
    for side in (-1,1):
        bark(p,[(side*1.10,2.78,-.18),(side*1.03,3.06,-.23),(side*.75,3.33,-.20),
                (side*.39,3.48,-.12),(0,3.49,-.09)],[.10,.14,.13,.12,.09],side,4)

def rail():
    # Dos tramos en L por lado con libros a la vista desde el sendero.
    for side in (-1,1):
        for leg in range(2):
            z=-4.76 if leg==0 else -4.04
            x=side*(1.83 if leg==0 else 2.30)
            p=obj(f'Baranda_{side+2}_{leg+1}',(x,.96,z))
            half=.50 if leg==0 else .69
            if leg: p.push(yaw=(90 if side>0 else -90))
            for y in (.065,.57):
                bloque(p,(0,y,0),(half*2+.07,.10,.31 if y<.10 else .37),'Roble',.025)
            bloque(p,(0,.18,.125),(half*2,.23,.060),'Nogal',.014)
            books(p,-half+.045,half-.035,.117,-.017,int(z*150)+side,.41)
            if leg: p.pop()
        for i,(x,z) in enumerate([(side*1.34,-4.76),(side*2.30,-4.76),(side*2.30,-3.34)]):
            p=obj(f'Poste_{side+2}_{i+1}',(x,.89,z))
            bloque(p,(0,.40,0),(.15,.82,.16),'Roble',.014)
            bloque(p,(0,.80,0),(.207,.11,.215),'Nogal',.016)
            bloque(p,(0,.864,0),(.185,.047,.19),'LosaCrema',.010)
            for yy in (.25,.60):
                disc(p,(0,yy,-.082),'z',.023,.015,8,'Bronce')

def leaf(p,pos,sz,ang,tilt,mat):
    # Dos caras plegadas a lo largo del nervio y envés visible desde abajo.
    at=Vector(pos); d=Vector((math.cos(ang),tilt,math.sin(ang))).normalized(); side=Vector((-math.sin(ang),0,math.cos(ang)))*sz*.37
    base=at-d*sz*.38; center=at+Vector((0,.19*sz,0)); end=at+d*sz*.66
    p.mesh([base,at+side,end,at-side,center],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],mat,double=True,recalc=False)

def vines():
    for i,(x,y,z,n,sign) in enumerate([(-2.92,3.69,-3.25,10,1),(-1.76,4.66,-2.91,7,-1),
                                          (.23,5.42,-3.03,8,1),(1.65,4.23,-2.83,10,1),
                                          (-3.39,3.06,-2.40,6,-1),(2.68,3.11,-2.52,6,-1)]):
        p=obj(f'Glicina_{i+1}',(x,y,z))
        rr=random.Random(950+i)
        path=[(sign*(t-.5)*1.16,.24*math.sin(t*2.9),-.02-.19*math.sin(t*2.5)) for t in [0,.28,.6,1]]
        tubo(p,path,[.070,.061,.044,.016],'Nogal',pasos=4,segmentos=7)
        for k in range(n):
            t=(k+.2)/n
            bx=sign*(t-.5)*1.17
            top=.23*math.sin(t*2.9)+rr.uniform(-.04,.025)
            bz=-.11-.21*math.sin(t*2.5)+rr.uniform(-.16,.05)
            length=rr.uniform(.30,.86)*(1+.13*math.sin(k))
            for j in range(8):
                q=j/8
                for side in (-1,1):
                    a=j*2.38+side*.85
                    radius=.046*(1-q)
                    fl=(bx+.055*math.sin(q*2)+math.cos(a)*radius,top-q*length,bz+math.sin(a)*radius)
                    sc=(.080-.042*q,.085-.04*q,.060-.032*q)
                    elipsoide(p,fl,sc,('FlorParda','FlorVioleta','Lila','FlorVioleta')[(j+k+(side+1)//2)%4],
                              semilla=k+j,subdiv=1)
            for j in range(8):
                tt=rr.uniform(0,math.tau)
                leaf(p,(bx+rr.uniform(-.15,.15),top+rr.uniform(-.04,.15),bz+rr.uniform(-.09,.13)),
                     rr.uniform(.13,.23),tt,rr.uniform(-1,.18),rr.choice(['Hoja','Liquen','Olivo','Musgo']))
    # Pliegues de raíces a los lados de la puerta, recogidos alrededor de la ventana.
    for i,(x,yy,z,side) in enumerate([(-3.92,.04,-2.57,-1),(2.05,.04,-2.49,1)]):
        p=obj(f'Raiz_Portada_{i+1}',(x,yy,z))
        path=[(side*1.7,-.22,-1.40),(side*.91,.52,-.99),(side*.36,1.36,-.59),
              (side*.19,2.53,-.41),(side*.18,3.43,-.25),(-side*.23,4.04,-.15),
              (-side*.76,4.52,.012),(-side*.99,5.16,.17),(-side*.24,6.51,.44)]
        bark(p,path,[.10,.34,.48,.44,.43,.46,.39,.29,.23],i*10+2,8)
        rc=random.Random(192+i)
        for k in range(50):
            idx=rc.randrange(2,7)
            c=Vector(path[idx])+Vector((rc.uniform(-.29,.29),rc.uniform(-.18,.18),-.35))
            leaf(p,c,rc.uniform(.14,.25),rc.uniform(0,math.tau),rc.uniform(-.6,.3),rc.choice(['Musgo','Olivo','Liquen']))

def fringes():
    # Islas bajas de suelo a los lados del peldaño; el firme y la anchura útil permanecen libres.
    for idx,(x,z,sx,sz) in enumerate([(-3.35,-4.72,1.40,.63),(3.18,-4.67,1.15,.66),(-2.00,-5.81,.64,.75),
                                      (3.08,-5.67,.32,.47),(-4.8,-2.16,.96,.60),(4.77,-1.86,1.04,.74),
                                      (-2.93,3.12,.85,.65),(1.3,4.54,.95,.71)]):
        rr=random.Random(718+idx)
        p=obj(f'Orla_{idx+1:02}',(x,0,z))
        for j in range(13):
            a=j*2.4; d=math.sqrt(j/13)
            px,pz=sx*d*math.cos(a),sz*d*math.sin(a)
            h=rr.uniform(.1,.36)
            if j%4==0:
                elipsoide(p,(px,h*.40,pz),(h*1.6,h*.70,h*1.24),
                          rr.choice(['Arenisca','LosaMalva','Junta']),semilla=j+22,relieve=.27,subdiv=2,liso=False)
            else:
                elipsoide(p,(px,.075,pz),(sx*.22,.14,sz*.40),'SombraHoja',relieve=.18,subdiv=1,liso=False)
            for n in range(8):
                aa=rr.random()*math.tau
                xx=px+math.cos(aa)*.13; zz=pz+math.sin(aa)*.13
                leaf(p,(xx,h*.50,zz),rr.uniform(.13,.25),aa,rr.uniform(.1,1.3),rr.choice(['Hoja','Olivo','Musgo','Liquen']))
            if j%3==1:
                for n in range(3):
                    xx,zz=px+rr.uniform(-.15,.15),pz+rr.uniform(-.12,.12)
                    yy=rr.uniform(.22,.40)
                    beam(p,(xx*.98,.05,zz*.98),(xx,yy,zz),.010,'Hoja',5)
                    for k in range(5):
                        aa=k*math.tau/5
                        elipsoide(p,(xx+.035*math.cos(aa),yy,zz+.035*math.sin(aa)),(.044,.024,.04),
                                  'FlorBlanca' if idx%2 else 'FlorVioleta',subdiv=1)
                    elipsoide(p,(xx,yy+.013,zz),(.021,.023,.019),'Tejuelo',subdiv=1)
    # Ramas vivas más bajas que la copa principal, reconocibles en el acercamiento.
    for idx,(bx,by,bz,sgn) in enumerate([(-1.1,5.7,-.78,-1),(1.07,5.42,-.83,1),(-1.48,6.2,.44,-1)]):
        rr=random.Random(661+idx)
        p=obj(f'Rama_Fronda_{idx+1}',(bx,by,bz))
        pts=[(0,0,0),(sgn*1.46,.15,-.36),(sgn*2.53,.37,-.75),(sgn*3.27,.96,-1.07),(sgn*4.29,1.2,-1.35)]
        bark(p,pts,[.52,.46,.34,.25,.095],idx*3,7)
        for j in range(12):
            t=rr.uniform(.40,1.06)
            at=Vector((sgn*4.1*t,.16+t,-.9*t))
            stub=at+Vector((sgn*rr.uniform(.28,.90),rr.uniform(.03,.54),rr.uniform(-.77,.55)))
            beam(p,at,stub,.033,'Siena')
            for k in range(48):
                a=rr.random()*math.tau; d=.64*math.sqrt(rr.random())
                leaf(p,stub+Vector((math.cos(a)*d,d*rr.uniform(-.25,.2),math.sin(a)*d)),
                     rr.uniform(.17,.36),a,rr.uniform(-.9,.4),rr.choice(['Olivo','Musgo','Liquen','Hoja','SombraHoja']))

def embrasures():
    # La raíz serpentea por fuera del librero, asciende por un costado y se bifurca
    # SOBRE su cornisa. El ramal bajo pasa por delante de la TIERRA a la izquierda.
    p=obj('Raiz_Librero',(-3.97,0,-3.20))
    path=[(-1.11,-.13,-1.89),(-.93,.31,-1.61),(-.39,.75,-1.16),(-.17,1.26,-.81),
          (-.38,1.93,-.49),(-.31,2.62,-.22),(-.04,3.23,-.11),(.51,3.69,.00),
          (1.37,3.99,.14),(1.91,4.41,.33),(2.42,5.12,.45)]
    bark(p,path,[.072,.29,.37,.43,.44,.43,.39,.39,.31,.23,.10],.36,9)
    branch=[(-.32,.86,-1.10),(-.68,.57,-1.24),(-1.36,.46,-1.21),(-1.89,.24,-1.48),(-2.20,-.13,-1.82)]
    bark(p,branch,[.24,.26,.21,.15,.042],2.8,6)
    p=obj('Raiz_Oculo',(-.64,4.93,-3.24))
    for side in (-1,1):
        bark(p,[(side*.20,-1.03,.39),(side*.61,-.70,.32),(side*.82,-.13,.18),
                (side*.79,.35,.18),(side*.52,.71,.18),(side*.19,.89,.27),(side*.11,1.27,.53)],
             [.24,.25,.17,.16,.19,.16,.09],side*5,6)
    p=obj('Raiz_Descansillo',(2.18,0,-3.21))
    path=[(2.17,-.1,-2.32),(1.67,.18,-2.05),(1.53,.42,-1.52),(.91,.71,-1.14),
          (.59,1.33,-.70),(.77,2.12,-.28),(.62,3.13,-.19),(.35,3.65,-.09),(-.24,4.23,.10)]
    bark(p,path,[.045,.21,.27,.35,.42,.42,.35,.31,.16],1.22,7)
    rr=random.Random(258)
    for j,(x,y,z,sgn) in enumerate([(-3.16,3.68,-3.39,1),(-2.05,4.05,-3.19,1),(-.74,5.79,-3.05,1),
                                   (.55,4.43,-3.04,1),(2.51,3.81,-3.17,-1),(-3.94,1.12,-4.05,-1)]):
        p=obj(f'Hiedra_{j+1}',(x,y,z))
        for i in range(45):
            t=i/44
            xx=sgn*(t-.5)*1.17; yy=.18*math.sin(t*4.5)-.16*t+rr.uniform(-.12,.08)
            zz=-.11*math.sin(t*4.4)+rr.uniform(-.16,.14)
            leaf(p,(xx,yy,zz),rr.uniform(.15,.30),rr.uniform(0,math.tau),rr.uniform(-.94,.27),
                 rr.choice(['Olivo','Hoja','Liquen','Musgo']))
    # Riscos de textura y manchas de líquen interrumpen los grupos de hojas sin tapar el vidrio.

def mantle():
    # Hiedra adherida a los flancos del árbol. Se distribuye por el recorrido de una raíz:
    # un lecho lobulado, brotes que se abren en abanico y un final que cae por su peso.
    dark, green, bright, gold='LechoLiquen','HiedraVerdal','HiedraNueva','OroDeHoja'
    foliage=[green,green,bright,bright,gold]
    def patch(p,center,right,up,normal,r,rc):
        # Alfombra irregular de liquen con bordes gruesos y cresta alta. La tesela dibuja
        # las rosetas más finas a pie sin tener que modelar cientos de hojas subpíxel.
        verts=[]; sides=8; widths=[rc.uniform(.81,1.19) for _ in range(sides)]
        for scale,z in [(1,-.038),(.90,.039),(.47,.077)]:
            for k in range(sides):
                a=math.tau*k/sides
                verts.append(center + (right*math.cos(a)*1.18+up*math.sin(a)*.80)*r*scale*widths[k]+normal*z)
        verts.append(center+normal*.088)
        faces=[]
        for k in range(sides):
            kk=(k+1)%sides
            faces.extend([(k,kk,sides+kk,sides+k),(sides+k,sides+kk,2*sides+kk,2*sides+k),(2*sides+k,2*sides+kk,24)])
        faces.append(tuple(range(7,-1,-1)))
        surfaces=p.mesh(verts,faces,green)
        for face in surfaces:
            level=(face.calc_center_median()-U(*center)).dot(U(*normal))
            face.material_index=p.slot(dark if level<.008 else bright if level>.057 and rc.random()<.36 else green)
    def ivy_leaf(p,stem,axis,width_axis,normal,l,mat):
        # Limbo grapado a la corteza, con hombros lobulados, nervio levantado y punta larga.
        uv=[(0,0),(-.44,.21),(-.25,.28),(-.48,.52),(-.20,.50),(0,1),
            (.24,.51),(.46,.47),(.25,.26),(.42,.20)]
        outline=[stem+axis*l*v+width_axis*l*u+normal*l*(.09*math.sin(v*math.pi)) for u,v in uv]
        ridge=stem+axis*l*.39+normal*l*.095
        faces=[(10,k,(k+1)%10) for k in range(10)]
        p.mesh(outline+[ridge],faces,mat,double=True,recalc=False)
    def garland(index,points,nominal,normal,seed,step=.36):
        rc=random.Random(seed)
        anchor=Vector(points[0]); p=obj('FollajeAdherido_'+str(index),tuple(anchor))
        line=[Vector(q)-anchor for q in curva(points,5)]
        normal=Vector(normal).normalized()
        travelled=0.; next_at=.04
        for k in range(len(line)-1):
            delta=line[k+1]-line[k]; length=delta.length
            if length<1.e-5: continue
            while next_at<=travelled+length:
                frac=(next_at-travelled)/length
                c=line[k]+delta*frac
                t=(k+frac)/(len(line)-1)
                tangent=delta.normalized()
                tangent=(tangent-normal*tangent.dot(normal)).normalized()
                if tangent.length<.1: tangent=Vector((0,1,0))
                cross=tangent.cross(normal).normalized()
                # Crece un tramo con grandes grupos; el cabo terminal es fino y algo suelto.
                envelope=(.46+.54*math.sin(math.pi*t)**.7)*(.68+.32*math.sin((t*4.3+seed*.06)*math.pi)**2)
                r=nominal*envelope*rc.uniform(.82,1.16)
                c+=cross*rc.uniform(-.30,.25)*r
                patch(p,c,cross,tangent,normal,r*.82,rc)
                for j in range(7):
                    a=rc.uniform(-2.45,2.45)
                    direction=(tangent*math.cos(a)+cross*math.sin(a)-Vector((0,.19,0))).normalized()
                    sideways=direction.cross(normal).normalized()
                    stem=c+cross*rc.uniform(-.82,.82)*r+tangent*rc.uniform(-.65,.65)*r+normal*.055
                    ivy_leaf(p,stem,direction,sideways,normal,r*rc.uniform(.48,1.09),rc.choice(foliage))
                next_at+=step*rc.uniform(.75,1.21)
            travelled+=length
    # La cinta gruesa de la izquierda sale de entre las raíces y enmarca los libros
    # antes de dividirse hacia el óculo. Las coordenadas siguen el nervio de madera.
    garland(1,[(-4.83,.28,-5.07),(-4.47,.85,-4.70),(-4.41,1.65,-4.24),(-4.46,2.28,-3.99),
               (-4.23,3.10,-3.76),(-3.55,3.68,-3.55),(-2.69,4.05,-3.30),(-2.06,4.47,-3.04),
               (-1.72,4.93,-2.85)],.38,(-.22,.28,-1),617,.30)
    garland(2,[(-5.59,.11,-4.81),(-5.05,.37,-4.59),(-4.79,.60,-4.48),(-4.32,.92,-4.08)],
            .25,(-.23,.66,-1),618,.26)
    garland(3,[(4.19,.18,-5.49),(3.70,.46,-5.04),(3.15,.78,-4.68),(2.87,1.47,-4.35),
               (3.00,2.24,-3.98),(2.75,3.39,-3.66),(2.25,3.94,-3.27),
               (1.52,4.45,-3.14),(.89,4.91,-2.88)],.39,(.26,.20,-1),633,.31)
    # El hueco permanece ancho. El último grupo desciende por fuera del farol.
    garland(4,[(-2.33,3.97,-3.35),(-1.92,3.85,-3.45),(-1.63,3.59,-3.53),(-1.45,3.14,-3.58),
               (-1.52,2.81,-3.54)],.27,(-.10,.10,-1),177,.24)
    garland(5,[(1.78,4.05,-3.31),(1.48,3.94,-3.41),(.99,3.83,-3.49),(.55,3.92,-3.52),
               (.06,4.01,-3.48),(-.32,3.98,-3.46)],.22,(.04,.32,-1),178,.24)
    garland(6,[(-1.49,4.62,-3.39),(-1.56,5.05,-3.40),(-1.28,5.56,-3.45),(-.89,5.81,-3.44),
               (-.45,5.85,-3.43),(.04,5.68,-3.39),(.31,5.31,-3.37),(.46,4.99,-3.31)],
            .235,(-.02,.16,-1),217,.25)
    garland(7,[(-1.63,5.88,-2.04),(-2.56,6.00,-1.63),(-3.37,6.12,-1.83),
               (-4.04,6.38,-2.11),(-4.9,6.91,-2.25)],.34,(-.32,.50,-1),351,.32)
    garland(8,[(2.28,5.59,-1.47),(2.93,5.75,-1.68),(3.87,6.08,-1.86),(4.59,6.48,-2.14)],
            .37,(.37,.54,-1),352,.33)
    # Dos ramales sobre la CARA externa del contrafuerte; son islotes separados,
    # con madera entre ellos, como los líquenes que se ven al rodear el árbol.
    garland(9,[(-5.26,.31,-3.50),(-4.83,.85,-3.16),(-4.65,1.37,-2.95),
               (-4.62,1.80,-2.71),(-4.48,2.38,-2.58)],.36,(-.73,.28,-.63),335,.31)
    garland(10,[(3.91,.59,-3.74),(3.61,1.01,-3.48),(3.55,1.48,-3.22),
                (3.52,1.97,-2.90)],.31,(.78,.24,-.60),336,.30)
    # Remates de racimos de glicina: sépalos en corona y flores cada vez menores.
    for k,(x,y,z) in enumerate([(-3.21,3.54,-3.58),(-2.70,3.63,-3.55),(-1.29,4.72,-3.24),
                                (.52,5.41,-3.39),(1.63,4.07,-3.22),(1.97,4.17,-3.19)]):
        p=obj('ColaDeGlicina_'+str(k+1),(x,y,z))
        rc=random.Random(540+k)
        for j in range(10):
            a=j*2.40
            radius=.058*(1-j/11)
            xx=math.cos(a)*radius; zz=math.sin(a)*radius
            cc=Vector((xx+.030*math.sin(j*.6),-.049*j,zz))
            direction=Vector((math.sin(a)*.37,-1.,math.cos(a)*.25)).normalized()
            ivy_leaf(p,cc,direction,Vector((1,.04,0)),Vector((0,.29,-.96)),.112-.0056*j,
                     ('Lila','FlorVioleta','FlorParda')[j%3])

def planting():
    for side in (-1,1):
        p=obj('Maceta_Izquierda' if side<0 else 'Maceta_Derecha',(side*1.85,.96,-3.62))
        p.lathe([(.16,0),(.22,.04),(.29,.35),(.315,.37),(.315,.42),(.247,.43),(.244,.39)],'Barro',segments=14)
        p.frustum((0,.39,0),(0,1,0),.23,.23,.015,14,'Surco')
        rr=random.Random(side+9)
        for i in range(23):
            a=i*2.399
            x,z=math.cos(a)*.25*math.sqrt(i/23),math.sin(a)*.25*math.sqrt(i/23)
            h=rr.uniform(.50,.72)
            beam(p,(x*.82,.39,z*.82),(x,h,z),.009,'Musgo',5)
            leaf(p,(x,.49,z),.19,a,-.23,'Hoja')
            for j in range(5):
                aa=j*math.tau/5
                elipsoide(p,(x+.03*math.cos(aa),h,z+.03*math.sin(aa)),(.038,.029,.039),
                          'FlorBlanca' if side<0 else 'FlorVioleta',subdiv=1)
            elipsoide(p,(x,h+.012,z),(.022,.025,.023),'Tejuelo',subdiv=1)

def assembled():
    mats={}
    for key in palette:
        m=bpy.data.materials.new(key)
        m.diffuse_color=(*MATERIALS[key],1)
        m.use_nodes=True
        node=m.node_tree.nodes.get('Principled BSDF')
        node.inputs['Base Color'].default_value=m.diffuse_color
        node.inputs['Roughness'].default_value=.85
        tex_name, scale=tile_for(key)
        if tex_name:
            texture=bpy.data.images.load(str(asset/(tex_name+'.png')),check_existing=True)
            nodes=m.node_tree.nodes; links=m.node_tree.links
            image=nodes.new('ShaderNodeTexImage'); image.image=texture
            mix=nodes.new('ShaderNodeMixRGB'); mix.blend_type='MULTIPLY'; mix.inputs[0].default_value=1
            mix.inputs[1].default_value=tuple(v/0.56 for v in MATERIALS[key])+(1,)
            links.new(image.outputs['Color'],mix.inputs[2]); links.new(mix.outputs[0],node.inputs['Base Color'])
        mats[key]=m
    for part in pieces:
        mesh=bpy.data.meshes.new(part.name)
        part.bm.to_mesh(mesh); part.bm.free()
        for m in part.mats: mesh.materials.append(mats[m])
        _apply_soft_normals(mesh)
        # La pintura de cada superficie se repite por metros en los mismos ejes que Dibujo.
        uv=mesh.uv_layers.new(name='Veta')
        for poly in mesh.polygons:
            tex_name,scale=tile_for(part.mats[poly.material_index])
            if not tex_name: continue
            normal=poly.normal
            for ix in poly.loop_indices:
                co=mesh.vertices[mesh.loops[ix].vertex_index].co
                normal_abs=[abs(normal.x),abs(normal.y),abs(normal.z)]
                if normal_abs[2]>=max(normal_abs[:2]): st=(-co.x,-co.y)
                elif normal_abs[0]>=normal_abs[1]: st=(-co.y,co.z)
                else: st=(-co.x,co.z)
                uv.data[ix].uv=(st[0]*scale,st[1]*scale)
        ob=bpy.data.objects.new(part.name,mesh)
        bpy.context.scene.collection.objects.link(ob)
        ob.location=U(*placement[part.name])
    bpy.context.view_layer.update()

def previews():
    sc=bpy.context.scene
    sc.render.engine='BLENDER_WORKBENCH'
    sc.display.shading.light='STUDIO'
    try: sc.display.shading.studio_light='paint.sl'
    except TypeError: pass
    sc.display.shading.color_type='MATERIAL'
    sc.display.shading.show_cavity=True; sc.display.shading.cavity_type='BOTH'
    sc.display.shading.cavity_ridge_factor=.5; sc.display.shading.cavity_valley_factor=.65
    sc.display.shading.show_shadows=True; sc.display.shading.shadow_intensity=.25
    sc.display.shading.show_object_outline=False
    sc.display.shading.background_type='WORLD'
    sc.world=bpy.data.worlds.new('Fondo del claro'); sc.world.color=(.12,.14,.075)
    sc.view_settings.view_transform='Standard'
    sc.display.render_aa='8'
    sc.render.engine='CYCLES'
    sc.cycles.samples=10
    sc.cycles.use_denoising=True
    sc.world.use_nodes=True
    sc.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.41,.43,.36,1)
    sc.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.74
    for position,power,color,angle in [((-5,9,-7),2.4,(1,.84,.66),.17),((5,7,4),.85,(1,.89,.70),.34)]:
        lamp=bpy.data.lights.new('Sol de estudio','SUN'); lamp.energy=power; lamp.color=color; lamp.angle=angle
        ob=bpy.data.objects.new('Sol de estudio',lamp); sc.collection.objects.link(ob)
        ob.rotation_euler=(-U(*position)).to_track_quat('-Z','Y').to_euler()
    cam_data=bpy.data.cameras.new('Examen'); cam=bpy.data.objects.new('Examen',cam_data)
    sc.collection.objects.link(cam); sc.camera=cam; cam_data.type='ORTHO'
    for key,eye,look,width,res in [
        ('acceso',(-7.1,7.4,-14),(-.42,2.52,-2.92),11.7,(1080,810)),
        ('detalle',(0,3.2,-12),(-.22,2.67,-3.2),6.85,(940,760)),
        ('este',(10,3,-3.3),(0,3,0),13,(660,600)),('dorso',(5,3,12),(0,3,0),13,(660,600))]:
        d=(U(*eye)-U(*look)).normalized()
        cam.location=U(*look)+d*25
        cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
        cam_data.ortho_scale=width
        sc.render.resolution_x,sc.render.resolution_y=res
        sc.render.resolution_percentage=100
        sc.render.filepath=str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam,do_unlink=True)

body(); mason(); portal(); shelf(); rail(); vines(); fringes(); embrasures(); mantle(); planting()
assembled()
if 'final' in args[1:]:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(asset/'acceso_biblioteca_v2.blend'),compress=True)
    for m in bpy.data.materials:
        if not m.use_nodes or m.name not in palette: continue
        socket=m.node_tree.nodes.get('Principled BSDF').inputs['Base Color']
        for link in list(socket.links): m.node_tree.links.remove(link)
        socket.default_value=(*MATERIALS[m.name],1.)
    bpy.ops.export_scene.fbx(filepath=str(asset/'AccesoBiblioteca.fbx'),object_types={'MESH'},
           mesh_smooth_type='FACE',apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',
           bake_space_transform=True,bake_anim=False)
if 'final' in args[1:]:
    bpy.ops.wm.open_mainfile(filepath=str(asset/'acceso_biblioteca_v2.blend'))
previews()
