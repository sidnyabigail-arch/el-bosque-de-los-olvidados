"""Talla del anillo, arquería y cancela. Blender -b -t 2 -P talla_lira.py -- /tmp/talla [1|2|3]"""
from pathlib import Path
import math, random, sys
from math import sin, cos, pi, tau, radians
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parents[2] / 'scripts'))
import kit_base as k

args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
out = Path(args[0]) if args else root
version = int(args[1]) if len(args)>1 else 3
out.mkdir(parents=True, exist_ok=True)
rng = random.Random(20907)
bark, sap = 'CortezaLira', 'AlburaLira'
for path in (root/'texturas').glob('*.png'):
    k.MATERIALS[path.stem] = (.64,.39,.19)

def curve(points, divisions=3):
    result = []
    for i in range(len(points)-1):
        a,b,c,d = [Vector(points[min(len(points)-1,max(0,i+j))]) for j in (-1,0,1,2)]
        for j in range(divisions):
            t=j/divisions
            result.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    return result+[Vector(points[-1])]

def trunk(p, nodes, seed, material=bark, sides=19):
    """La sección ondulada y el UV siguen un único fuste desde el apoyo hasta la clave."""
    nodes = curve(nodes)
    points = [v.xyz for v in nodes]
    radii = [v.w for v in nodes]
    normal = Vector((0,0,-1))
    uv = p.bm.loops.layers.uv.verify()
    mesh=[]; faces=[]; distance=0; us={}
    for j,(at,radius) in enumerate(zip(points,radii)):
        if j: distance+=(at-points[j-1]).length
        t=(points[min(j+1,len(points)-1)]-points[max(0,j-1)]).normalized()
        normal=(normal-t*normal.dot(t)).normalized()
        cross=t.cross(normal)
        for h in range(sides):
            a=tau*h/sides
            wav=1+(0.10 if version==1 else .16)*cos(4*a+seed+.58*distance)+.055*cos(7*a-seed+.34*distance)
            v=at+(normal*cos(a)*.84+cross*sin(a))*max(.006,radius)*wav
            mesh.append(tuple(v))
            us[tuple(round(x,5) for x in k.U(*v))]=(h/sides,distance*.74+seed)
    for i in range(len(points)-1):
        for h in range(sides):
            j=i*sides+h; h1=i*sides+(h+1)%sides
            faces.append((j,h1,h1+sides,j+sides))
    faces.extend((tuple(range(sides)),tuple(range(len(mesh)-sides,len(mesh)))))
    made=p.mesh(mesh,faces,material,True)
    for face in made:
        values=[us[tuple(round(x,5) for x in loop.vert.co)] for loop in face.loops]
        seam=max(q[0] for q in values)-min(q[0] for q in values)>.8
        for loop,(u,v) in zip(face.loops,values):
            loop[uv].uv=(u+float(seam and u<.1),v)

def leaf(p,at,dy,side,size,mat='Hojas'):
    k.leaf(p,at,(side*.10,.1,-1),(side*.7,dy,.15),size,mat,cup=.2)

def vines(p, centers, seed):
    gen=random.Random(seed)
    for x,y,z in centers:
        h=gen.uniform(.13,.43); tilt=gen.uniform(-.48,.48)
        p.sweep([(x,y,z),(x+.04,y-h*.31,z-.025),(x+tilt*.25,y-h*.7,z-.034),(x+tilt*.35,y-h,z-.02)],[.012,.010,.006,.002],'VetaNogal',5)
        for j in range(7):
            s=1 if j%2 else -1; t=j/7
            k.leaf(p,(x+tilt*t*.34,y-h*t,z-.024),(s*gen.uniform(.10,.8),gen.uniform(.35,1),-1),(s*gen.uniform(.40,1),gen.uniform(-.67,.46),-.27),gen.uniform(.049,.09)*(1-t*.3),'Hojas',cup=.2)

def arches():
    p=k.piece('ArqueriaViva')
    for side in (-1,1):
        f=side
        nodes=[(1.62*f,-.035,.07,.28),(1.60*f,.22,.06,.238),(1.56*f,.72,.045,.188),(1.58*f,1.34,.06,.15),
               (1.55*f,1.88,.06,.154),(1.43*f,2.37,.09,.181),(1.12*f,2.74,.12,.174),
               (.78*f,2.97,.16,.16),(.39*f,3.11,.18,.15),(0,3.16,.19,.14)]
        # La bóveda recorre las dos mitades en una sola malla hasta la clave.
        if side==-1: span=nodes
        else: span=span+list(reversed(nodes[:-1]))
    trunk(p,span,.9)
    for side in (-1,1):
        f=side
        # Los contrafuertes se reúnen en el extradós.
        for j in range(3):
            dx=(j-1)*.20; dz=(j%2)*.09
            trunk(p,[(f*(1.60+dx*1.23),-.03,-.12-dz,.11),(f*(1.59+dx*.73),.22,-.12-dz,.13),
                    (f*(1.57+dx*.38),.76,-.07-dz,.103),(f*(1.59+dx*.18),1.26,-.005,.078),
                    (f*(1.55+dx*.25),1.78,-.005,.045),(f*1.51,2.05,.05,.014)],2.3+j, sides=11)
        trunk(p,[(f*1.57,1.45,.06,.13),(f*1.56,1.95,.11,.15),(f*1.65,2.32,.18,.138),
                (f*1.86,2.56,.17,.113),(f*2.09,2.73,.19,.078),(f*2.22,2.78,.25,.040)],
                .5+side,sides=15)
        if version>=2:
            for j in range(3):
                offset=.075*(j-1)
                trunk(p,[(f*(1.61+offset),.16,-.10,.047),(f*(1.58+offset),.72,-.075,.045),
                    (f*(1.62+offset),1.40,-.045,.05),(f*(1.53+offset),2.04,-.056,.057),
                    (f*(1.35+offset),2.46,-.047,.055),(f*(.98+offset),2.82,-.04,.051),
                    (f*(.56+offset),3.02,.035,.048),(f*.23,3.13,.12,.024)],.2+j, sides=9)
            vines(p,[(f*(.37+j*.055),3.08-j*.019,-.022-.025*sin(j)) for j in (0,1,3,8,9,10,12)],24+side)
    if version>=3:
        # La segunda rama crece desde el mismo pie, se despega a la altura del salmer
        # y alcanza la albura del anillo superior; las hojas se abrigan en esa horquilla.
        for side in (-1,1):
            f=side
            for fork,shift in enumerate((0,.17)):
                trunk(p,[(f*(1.59+shift*.4),1.24,.06,.115),(f*(1.56+shift*.5),1.83,.056,.142),
                    (f*(1.52+shift),2.37,.10,.197),(f*(1.32+shift),2.76,.18,.187),
                    (f*(1.03+shift),3.08,.19,.165),(f*(.69+shift),3.35,.21,.153),
                    (f*(.34+shift),3.48+.05*fork,.23,.14),(f*.025,3.53+.089*fork,.33,.129)],
                    fork+2.7,sides=13)
                if side==1:
                    # La clave une ambos labios y desaparece dentro de las ramas laterales.
                    trunk(p,[(-.47,3.42+.06*fork,.242,.080),(-.25,3.49+.075*fork,.27,.13),
                        (0,3.53+.089*fork,.322,.133),(.23,3.49+.075*fork,.277,.127),
                        (.46,3.43+.06*fork,.247,.08)],2.7+fork,sides=13)
            trunk(p,[(f*1.55,.21,-.025,.15),(f*1.51,.81,-.01,.138),(f*1.59,1.41,-.075,.108),
                (f*1.60,1.91,-.11,.09),(f*1.46,2.34,-.110,.134),(f*1.20,2.61,-.085,.133),
                (f*.98,2.78,-.104,.126),(f*.67,2.94,-.111,.114),(f*.34,3.08,-.087,.088),
                (f*.05,3.18,.01,.046)],.66,sides=14)
            vines(p,[(f*(.36+j*.052),3.33-j*.014,-.025-.043*sin(j*.6)) for j in (0,1,2,7,10,11,12,19,21,22)],119+f)
            # Lajas finas de la corteza superpuestas siguiendo la tangente de la fibra.
            knots=[(1.58,.40,.23),(1.57,1.30,.152),(1.55,1.99,.174),(1.40,2.41,.17),(.99,2.81,.156),(.51,3.07,.14)]
            for a,b in zip(knots,knots[1:]):
                direction=Vector((f*(b[0]-a[0]),b[1]-a[1],0)).normalized()
                perp=Vector((direction.y,-direction.x,0))
                for j in range(11):
                    t=(j+.5)/11;g=rng.uniform(-.69,.69)
                    radius=a[2]*(1-t)+b[2]*t
                    v=Vector((f*(a[0]*(1-t)+b[0]*t),a[1]*(1-t)+b[1]*t,-.173-.036*sin(t*pi)))+perp*g*radius
                    length=rng.uniform(.044,.099);wide=rng.uniform(.009,.022)
                    vs=[v-direction*length,v-direction*.42*length+perp*wide,v+direction*length*.86+perp*wide*.58,
                        v+direction*length,v+direction*length*.38-perp*wide,v-direction*length*.75-perp*wide*.67,
                        v+Vector((0,0,-.009))]
                    p.hull([tuple(q) for q in vs],sap if j%5==0 else bark)
        # Los lados exteriores bajan y se abren, mientras la rama junto al óculo asciende.
        for label,sgn in [('ArqueriaPoniente',1),('ArqueriaLevante',-1)]:
            side_piece=k.piece(label)
            side_piece.bm.free()
            side_piece.bm=p.bm.copy();side_piece.mats=list(p.mats)
            for v in side_piece.bm.verts:
                x=-v.co.x;h=v.co.z
                t=max(0,min(1,(h-1.5)/1.9));near=(1+sgn*x/2.25)*.5
                v.co.z+=t*(.44*near-.23*(1-near)+.043*sin(x*4+sgn))
                v.co.y-=.17*t*near
                v.co.x+=sgn*.08*t*sin(near*pi)
    p=k.piece('CostillaViva')
    trunk(p,[(-.05,-.04,.015,.275),(-.08,.25,-.03,.232),(-.045,.83,-.025,.18),
          (.033,1.48,-.01,.15),(.064,2.15,.014,.14),(.035,2.78,.050,.16),(-.049,3.35,.066,.165),
          (-.14,3.72,.085,.16),(-.36,3.98,.095,.13),(-.68,4.10,.097,.104)],1.8)
    trunk(p,[(.02,2.26,.04,.097),(.01,2.77,.055,.122),(.065,3.24,.065,.145),(.18,3.60,.08,.137),
          (.36,3.88,.095,.13),(.60,4.035,.102,.109),(.82,4.10,.103,.085)],3.2)
    for j in range(4):
        f=(j-1.5)/1.5
        trunk(p,[(.27*f,-.04,-.145+.05*f,.108),(.17*f,.23,-.095,.115),(.14*f,.63,-.071,.086),
                 (.073*f,.99,-.082,.061),(.045*f,1.39,-.062,.032),(.02,1.76,.034,.012)],.5+j,sides=11)
    p=k.piece('CoronaDelTronco')
    trunk(p,[(-.515,.012,.03,.173),(-.25,.048,.014,.19),(.04,.065,.019,.202),
             (.32,.042,.022,.174),(.515,.012,.03,.173)],2.1,sides=15)
    if version>=3:
        for j in range(2):
            trunk(p,[(-.515,-.06+.065*j,-.065,.058),(-.29,-.052+.054*j,-.09,.074),
                (-.07,-.008+.052*j,-.101,.07),(.24,-.024+.061*j,-.09,.067),
                (.515,-.06+.065*j,-.065,.058)],j,sides=9)

def cantos():
    sections=((171.6,148),(148,122),(122,95.9))
    for sign,side in [(-1,'Izquierdo'),(1,'Derecho')]:
        for index,(a,b) in enumerate(sections,1):
            p=k.piece(f'Canto{side}{index}')
            mid=radians((a+b)*.5); px=sign*6.62*sin(mid); pz=4.48*cos(mid)
            yaw=sign*math.atan2(4.48*sin(mid),6.62*cos(mid))
            def local(rad,offset,y):
                direction=Vector((sign*sin(rad)/6.62,0,cos(rad)/4.48)).normalized()
                x=sign*6.62*sin(rad)+direction.x*offset-px; z=4.48*cos(rad)+direction.z*offset-pz
                return (cos(yaw)*x-sin(yaw)*z,y,sin(yaw)*x+cos(yaw)*z)
            def profile(rad):
                t=max(0.0, (171.6-math.degrees(rad))/(171.6-95.9))
                return .23+.43*t+3.44*t**3.8 +.10*sin(17*t+sign)*sin(pi*t)
            rows=23; cols=16; uv=p.bm.loops.layers.uv.verify()
            # Corteza cerrada y curvas de crecimiento en la cara de corte.
            mesh=[]; faceuv={}; groups={bark:[],sap:[]}
            for i in range(rows+1):
                t=i/rows;rad=radians(a+(b-a)*t)
                h=profile(rad);phase=rad*19+.4*sign
                wide=.32+.069*sin(rad*6+sign)+.054*sin(phase)+.028*sin(rad*47+sign*.6)
                loop=[(-wide*.91,-.19),(-wide*1.03,h*.42),(-wide-.016,h-.079)]
                for j in range(10):
                    s=j/9
                    loop.append((wide*(2*s-1),h+.035*sin(s*pi)+.010*sin(4*tau*s+.63*sin(phase))))
                loop.extend([(wide+.016,h-.082),(wide*1.12,h*.51),(wide*1.32,-.20)])
                assert len(loop)==cols
                for j,(off,up) in enumerate(loop):
                    v=local(rad,off,up);mesh.append(v)
                    length=(pi-rad)*5.65
                    faceuv[tuple(round(x,5) for x in k.U(*v))]=(length,off,up)
            for i in range(rows):
                for j in range(cols):
                    p0=i*cols+j;p1=i*cols+(j+1)%cols
                    group=sap if 3<=j<12 else bark
                    groups[group].append((p0,p1,p1+cols,p0+cols))
            # Piece.mesh recalcula cada island; generar primero compartiendo vértices.
            surfaces=groups[bark]+groups[sap]+[tuple(reversed(range(cols))),tuple(range(len(mesh)-cols,len(mesh)))]
            made=p.mesh(mesh,surfaces,bark)
            for ii,face in enumerate(made):
                cap=ii>=len(groups[bark])
                if cap:face.material_index=p.slot(sap)
                for link in face.loops:
                    lng,off,h=faceuv[tuple(round(x,5) for x in link.vert.co)]
                    link[uv].uv=(off*1.35+.24*sin(lng*.71),lng*.66) if cap else (lng*.72+.08*sin(h),h*.65)
            if version>=2:
                for j in range(6 if index!=2 else 5):
                    # Nervaduras del flanco que se hunden en el zócalo.
                    tt=.075+j*(.165 if index==2 else .145)+.026*sin(j*2.34+sign+index);angle=a+(b-a)*tt
                    path=[]
                    for t,off,frac,rr in [(0,.67,-.12,.164),(.12,.54,.12,.159),(.3,.45,.29,.143),(.53,.42,.53,.130),(.75,.39,.74,.084),(1,.29,.94,.028)]:
                        r=radians(angle+(1-t)*3.9*sin(j+sign)+1.5*sin(t*pi)); h=profile(r)
                        height=frac*h if frac>=0 else -.15
                        if version>=3:
                            off=.29+(off-.29)*min(1,.23+.40*h)
                            if t==0:
                                off=.30;rr=.034
                            elif t==.12:
                                off-=.034;rr*=.74
                            rr*=min(1,.50+.42*h)*(.9+.26*sin(j*2.1+sign+index))
                        path.append((*local(r,off,height),rr))
                    trunk(p,path,j+.3,sides=11)
                for j in range(32):
                    r=radians(a+(b-a)*(.06+j*.028)); h=profile(r)
                    x,y,z=local(r,.33+.050*sin(r*50+sign),h-.068-.075*cos(j*.37))
                    for s in (-1,1):
                        leaf(p,(x,y,z),-.68,s,.14+.046*sin(j+sign))
            if version>=3:
                # Fisuras finas que terminan antes del canto interior.
                for j in range(4):
                    t=.10+.23*j+.015*sin(j+sign); r=radians(a+(b-a)*t)
                    points=[]
                    for l in range(5):
                        rr=r+.0019*sin(l*.8+j); q=.244-.043*l
                        points.append(local(rr,q,profile(rr)+.020+.012*sin(l*.8)))
                    p.sweep(points,[.007,.006,.005,.003,.002],'VetaNogal',4)

def archive_sap():
    p=k.piece('SaviaEnCorteza')
    # El tronco rodea la caja por el lado derecho y echa raíces en la tarima.
    main=[(1.13,-2.31,-.105,.112),(1.05,-1.95,-.059,.087),(.997,-1.51,.052,.075),
          (1.022,-1.09,.070,.064),(1.075,-.74,.050,.059),(1.07,-.38,.025,.055),
          (.97,-.02,.042,.057),(.90,.27,.019,.052),(.77,.54,.016,.049),
          (.62,.70,.006,.038),(.42,.87,-.014,.026),(.17,.99,.009,.021),
          (-.08,1.06,.026,.014),(-.37,1.085,.052,.008),(-.66,1.14,.075,.003)]
    def lit(nodes,seed):
        trunk(p,nodes,seed,bark,sides=9)
        # Una vena estrecha recorre el frente de la corteza.
        visible=[q for q in nodes if q[1]>-.30]
        ray=[(x,y,z-r*.78-.002,max(.0016,r*.23)) for x,y,z,r in visible]
        p.sweep([q.xyz for q in curve(ray)], [max(q.w,.001) for q in curve(ray)],'Vidrio',6)
    lit(main,1.3)
    for base in (2,4):
        part=main[base:base+2]
        x,y,z,r=part[0];a,b,c,rr=part[1]
        p.sweep([(x,y+.04,z-r*.72),(x*.72+a*.28,y*.72+b*.28,z*.72+c*.28-r*.80),
                 (x*.32+a*.68,y*.32+b*.68,z*.32+c*.68-rr*.73)],[.0016,.0075,.0016],'Vidrio',6)
    for j in (-1,1):
        trunk(p,[(1.045+j*.134,-2.33,-.12,.035),(1.04+j*.071,-2.15,-.060,.055),
            (1.026+j*.020,-1.84,-.027,.053),(1.03,-1.47,-.01,.030)],2+j,sides=8)
    growth=[
        (8,[(.91,.69,.022),(.94,.94,.061),(.89,1.13,.087)]),
        (9,[(.47,.66,-.012),(.26,.67,.002),(.055,.73,.018),(-.17,.75,.030),(-.36,.79,.068)]),
        (10,[(.42,1.06,.010),(.31,1.21,.044),(.23,1.29,.092)]),
        (11,[(-.025,.927,-.015),(-.23,.893,-.005),(-.44,.904,.012),(-.65,.866,.029),(-.81,.888,.041)]),
        (12,[(-.16,1.14,.009),(-.32,1.24,.053),(-.49,1.29,.071)]),
        (8,[(.68,.49,-.008),(.50,.42,.015),(.39,.45,.035)])]
    for j,(idx,pts) in enumerate(growth):
        x,y,z,r=main[idx];r*=.72
        nodes=[(x,y,z,r)]+[(x,y,z,r*(1-(i+1)/(len(pts)+.3))) for i,(x,y,z) in enumerate(pts)]
        lit(nodes,4+j)
        if len(pts)>3:
            x,y,z=pts[1];lit([(x,y,z,.011),(x-.11,y+.052,z+.014,.007),(x-.23,y+.11,z+.035,.002)],6+j)

def door_hardware():
    p=k.piece('HerrajesTraseros')
    for side in (-1,1):
        x=side*.16
        p.frustum((x,.85,.050),(0,0,1),.048,.034,.064,14,'Laton')
        pts=[(x+.079*sin(t*tau/26),.780+.088*cos(t*tau/26),.114+.014*cos(t*tau/26)) for t in range(27)]
        p.sweep(pts,[.012]*27,'Laton',8)
        for y in (.31,1.25):
            path=[(.702*side,y,.059),(.542*side,y+.005,.059),(.417*side,y+.007,.059),(.326*side,y+.041,.059)]
            p.sweep(path,[.022,.022,.018,.008],'Laton',8)
            for x0 in (.66,.54,.40):
                p.frustum((x0*side,y+.002,.066),(0,0,1),.014,.012,.012,8,'Hierro')
        p.sweep([(side*.767,.02,.05),(side*.771,.79,.06),(side*.766,1.39,.06),
                 (side*.703,1.66,.06),(side*.535,1.88,.06),(side*.293,2.023,.06),
                 (side*.016,2.085,.06)],[.031,.032,.031,.032,.029,.028,.024],'VetaMiel',9)

def bookrail():
    p=k.piece('BarandaDeLibros')
    def cub(x,y,z,w,h,d,m): p.box(x-w/2,x+w/2,y-h/2,y+h/2,z-d/2,z+d/2,m)
    # Los lomos y los folios se ven desde ambos lados de la cancela.
    for x in (-.66,.66):
        cub(x,.329,0,.135,.66,.245,'VetaNogal');cub(x,.066,0,.174,.105,.28,'VetaMiel')
        p.frustum((x,.649,0),(0,1,0),.13,.115,.07,4,'Marfil',phase=pi/4)
        p.frustum((x,.719,0),(0,1,0),.113,.091,.021,4,'Marfil',phase=pi/4)
        p.blob((x,.57,-.13),.022,'Laton',subdivisions=1)
    for y,h,d in [(.105,.076,.276),(.175,.045,.27),(.573,.043,.25),(.609,.052,.275)]:
        cub(0,y,0,1.24,h,d,'VetaMiel' if y>.58 or y<.13 else 'VetaNogal')
    cols=['LomoSalvia','LomoCuero','LomoCiruela','LomoTeja','LomoAzul']
    x=-.569
    for j in range(13):
        w=rng.uniform(.06,.1); h=rng.uniform(.27,.339);t=rng.uniform(-.02,.03);z=rng.uniform(-.018,.035)
        if x+w>.597:break
        k0=x+w*.5; m=cols[[0,1,3,0,2,1,3,4,1,0,2,3,1][j]]
        for y0,y1,ww,depth,mat in [(0,h,w-.009,.176,'Pergamino'),(-.002,.013,w,.197,m),(h-.009,h+.006,w,.196,m)]:
            cub(k0+t*(y0+y1)/2,.198+(y0+y1)/2,z,ww,y1-y0,depth,mat)
        for side in (-1,1):
            cub(k0+t*h*.5,.198+h*.5,z+side*.091,w,h,.018,m)
            for by in (.04,h-.05):cub(k0+t*by,.198+by,z+side*.103,w,.010,.010,'Laton')
        x+=w+.006
def lamps():
    p=k.piece('FarolDeUmbral')
    p.lathe([(.099,.048),(.112,.070),(.110,.088),(.077,.13),(.064,.17),(.05,.187),(.044,.99),(.068,1),(.071,1.043),(.048,1.056)],'Hierro',center=(0,0,-.003),segments=14)
    p.sweep([(0,.94,0),(0,1.22,.015),(0,1.46,.01),(0,1.59,-.04),(0,1.63,-.13),(0,1.59,-.202),(0,1.52,-.197)],[.031,.031,.028,.026,.024,.022,.015],'Hierro',8)
    cx,cz=0,-.18
    for h,r0,r1,l,mat in [(1.016,.031,.083,.084,'Laton'),(1.10,.083,.126,.036,'Hierro'),(1.134,.098,.135,.226,'Vidrio'),(1.356,.158,.156,.035,'Laton'),(1.39,.155,.052,.098,'Hierro'),(1.488,.054,.027,.023,'Laton'),(1.511,.028,.012,.046,'Hierro')]:
        p.frustum((cx,h,cz),(0,1,0),r0,r1,l,6,mat,phase=pi/6)
    for j in range(6):
        a=j*tau/6+pi/6
        p.sweep([(.103*cos(a),1.127,cz+.103*sin(a)),(.142*cos(a),1.349,cz+.142*sin(a)),
                 (.15*cos(a),1.369,cz+.15*sin(a))],[.011,.014,.009],'Hierro',6)
    p.sweep([(.015,1.487,cz),(.049,1.518,cz),(.046,1.56,cz),(0,1.58,cz),(-.044,1.56,cz),(-.046,1.52,cz),(-.016,1.49,cz)],
            [.009]*7,'Laton',6)
    if version>=3:
        for v in p.bm.verts:
            h=v.co.z
            if h>1.00:
                v.co.x*=1.30
                v.co.y=.18+(v.co.y-.18)*1.27
            v.co.z=h+max(0,min(1,(h-.80)/.20))*.245
    p=k.piece('RamoDeUmbral')
    p.lathe([(.102,.018),(.129,.031),(.115,.088),(.119,.115),(.163,.156),(.179,.226),(.146,.315),
             (.095,.347),(.103,.369),(.125,.379),(.124,.393),(.092,.395)],'VetaMiel',segments=20)
    for s in (-1,1):
        p.sweep([(s*.127,.30,0),(s*.192,.33,0),(s*.211,.277,0),(s*.189,.20,0),(s*.161,.179,0)],[.014,.018,.016,.013,.012],'Laton',7)
    for j in range(31 if version>1 else 21):
        a=tau*(j*.618);r=.248*(j/31)**.56
        x=r*cos(a);z=r*sin(a);h=.49+.225*(1-(r/.26)**1.4)+rng.uniform(-.030,.031)
        p.sweep([(0,.361,0),(x*.54,.424,z*.49),(x,h,z)],[.007,.006,.003],'Hojas',5)
        for side in (-1,1):leaf(p,(x*.79,h-.095,z*.77),.18,side,.081)
        for l in range(6):
            aa=l*tau/6+.45*j
            dx,dz=cos(aa),sin(aa)
            leafmat=('PetaloLuz','Lilas','PetaloSombra','Marfil')[j%4]
            pts=[(x,h,z),(x+.042*dx+.014*dz,h+.016,z+.042*dz-.014*dx),(x+.057*dx,h+.019,z+.057*dz),
                 (x+.041*dx-.014*dz,h+.017,z+.041*dz+.014*dx),(x+.029*dx,h+.021,z+.029*dz)]
            p.hull(pts,leafmat)
        p.blob((x,h+.009,z),.014,'Laton',scale=(1,.64,1),subdivisions=1)

arches();cantos();bookrail();lamps();door_hardware();archive_sap()
if version>=3:
    rail=next(p for p in k.pieces if p.name=='BarandaDeLibros')
    for v in rail.bm.verts:
        v.co.x*=1.10;v.co.z*=1.26
    vase=next(p for p in k.pieces if p.name=='RamoDeUmbral')
    for v in vase.bm.verts:
        v.co.x*=1.16;v.co.y*=1.16;v.co.z=v.co.z*1.10+.185
    vase.frustum((0,.004,0),(0,1,0),.195,.185,.151,8,'Marfil',phase=pi/8)
    vase.frustum((0,.155,0),(0,1,0),.192,.190,.046,8,'Marfil',phase=pi/8)
for p in k.pieces:
    uv=p.bm.loops.layers.uv.verify()
    for face in p.bm.faces:
        if any(link[uv].uv.length>.00001 for link in face.loops):continue
        axis=max(range(3),key=lambda i:abs(face.normal[i])); other=[i for i in range(3) if i!=axis]
        for link in face.loops:
            link[uv].uv=tuple(link.vert.co[i]*1.6 for i in other)
bpy.context.preferences.filepaths.save_version=0
blend = out / 'TallaLira_v2.blend'
fbx = out / 'TallaLira.fbx'
k.export(str(blend),str(fbx),collection_name='Talla y cancela del tronco')
for mat in bpy.data.materials:
    f=root/'texturas'/(mat.name+'.png')
    if not f.is_file():continue
    bsdf=mat.node_tree.nodes.get('Principled BSDF')
    tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(f),check_existing=True)
    tex.image.pack()
    mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
bpy.ops.export_scene.fbx(filepath=str(fbx),object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_scale_options='FBX_SCALE_ALL',bake_space_transform=True,add_leaf_bones=False,path_mode='STRIP',bake_anim=False)
