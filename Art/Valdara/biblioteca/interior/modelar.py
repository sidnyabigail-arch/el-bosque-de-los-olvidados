"""Carpintería del tronco. Blender --background --factory-startup --python modelar.py.
Se trabaja en metros de Unity; los módulos comparten el pivote de apoyo, con el frente en -Z."""
from pathlib import Path
import math, random, sys
import bpy, bmesh
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[2]/'scripts'))
import kit_base as k
from math import sin,cos,pi,tau
rng=random.Random(293)
k.MATERIALS.update({path.stem: (.65,.46,.27) for path in (ROOT/"texturas").glob("*.png")})
bpy.context.preferences.filepaths.save_version=0
P=k.piece
wood='VetaMiel'; dark='VetaNogal'; bark='CortezaTallada'; gold='Laton'; paper='Pergamino'
spines=['LomoCuero','LomoSalvia','LomoCiruela','LomoTeja','LomoAzul']
def rect(p,x,y,z,w,h,d,m):
    p.box(x-w/2,x+w/2,y-h/2,y+h/2,z-d/2,z+d/2,m)
def trim(p,x,y,z,w,h,d,m):
    # Cuatro cantos del bastidor, un pequeño resalto y una sombra real tras el panel.
    rect(p,x,y+h/2,z,w,.045,d,m);rect(p,x,y-h/2,z,w,.047,d,m)
    for side in (-1,1): rect(p,x+side*(w/2-.021),y,z,.043,h,d,m)

def wall():
    p=P('PanoTronco')
    rect(p,0,2.05,.10,1,4.15,.27,bark)
    for i in range(9):
        x=-.53+i*.135; phase=rng.uniform(0,2*pi)
        pts=[(x+.035*sin(y*1.8+phase),y,-.06-.015*cos(y+phase)) for y in (0,.42,.9,1.4,2.05,2.6,3.15,3.75,4.15)]
        p.sweep(pts,[.045,.048,.036,.03,.045,.049,.046,.042,.044],dark,6,squash=.55)
    rect(p,0,.15,-.07,1,.21,.18,dark)
    rect(p,0,.26,-.094,1,.055,.23,wood)
    rect(p,0,3.98,-.05,1,.12,.27,dark)
def rib():
    p=P('Nervadura')
    stem=[(0,0,0),(-.055,.34,-.09),(-.02,.82,.01),(.06,1.36,.02),(.11,1.95,.06),(.10,2.52,.13),(.025,3.19,.23),(0,3.65,.34)]
    p.sweep(stem,[.32,.29,.25,.21,.18,.17,.14,.09],bark,12,squash=.7)
    for i in range(6):
        s=(i-2.5)*.073
        p.sweep([(x+s+sin(y*2+i)*.035,y,z-.11) for x,y,z in stem],[.061,.050,.046,.039,.048,.044,.035,.02],dark if i%3==0 else wood,8)
    for a in (-1,1):
        branch=[(.075,1.83,0),(.10+a*.12,2.34,.01),(a*.32,2.75,.095),(a*.59,3.03,.12),(a*.98,3.31,.20),(a*1.26,3.42,.27)]
        p.sweep(branch,[.14,.15,.14,.11,.075,.026],bark,11)
        p.sweep([(x,y+.035,z-.074) for x,y,z in branch],[.043,.038,.035,.030,.015,.005],wood,7)
def crown():
    p=P('ArcoTecho')
    pts=[(0,0,0),(.13,.39,.08),(.21,.71,.30),(.17,1.04,.66),(.04,1.31,1.04),(-.08,1.55,1.52),(-.10,1.68,2.12),(-.08,1.73,2.65)]
    p.sweep(pts,[.23,.23,.21,.18,.16,.13,.10,.05],bark,12)
    for q in (-.07,.06):
        p.sweep([(x+q,y-.12,z) for x,y,z in pts],[.064,.058,.045,.043,.04,.036,.025,.01],wood,7)
def floor():
    p=P('TarimaOval')
    rx,rz=6.44,4.36; w=.245
    for j in range(36):
        z0=-rz+j*w;z1=min(rz,z0+w)
        if z0>=z1: break
        z0+=.003; z1-=.003
        if z1<z0: continue
        half=lambda z: rx*math.sqrt(max(0,1-(z/rz)**2))
        length=2.25
        for i in range(-4,5):
            x=i*length+(j%3)*.69; x1=x+length-.011
            polygon=[(max(x,-half(z)),z) for z in (z0,(z0+z1)/2,z1) if min(x1,half(z))>max(x,-half(z))]
            right=[(min(x1,half(z)),z) for z in (z1,(z0+z1)/2,z0) if min(x1,half(z))>max(x,-half(z))]
            ring=polygon+right
            if len(ring)<4: continue
            h=rng.uniform(-.004,.001)
            vs=[(a,h,b) for a,b in ring]+[(a,h-.065,b) for a,b in ring]; n=len(ring)
            faces=[tuple(range(n)),tuple(range(n,n*2))]+[(j0,(j0+1)%n,(j0+1)%n+n,j0+n) for j0 in range(n)]
            p.mesh(vs,faces,wood)
            if (i+j)%4==0 and len(ring)==6:
                for u in (-.025,.025):
                    xx=min(x1,half(z0))-.035
                    if xx>max(x,-half(z0))+.05:
                        p.frustum((xx,h+.001,(z0+z1)/2+u),(0,1,0),.007,.005,.002,6,'Hierro')
def shelf():
    p=P('EstanteriaLibros')
    # A ras de la pared pero con tapas y trasera también acabadas.
    rect(p,0,.98,.18,1.52,1.91,.075,dark)
    for x in (-.75,.75):
        rect(p,x,1,0,.07,2,.47,wood);rect(p,x,.99,-.241,.082,1.99,.045,dark)
    for y in (.065,.41,.80,1.19,1.58,1.96):
        rect(p,0,y,0,1.59,.075,.49,wood);rect(p,0,y-.025,-.248,1.60,.041,.034,dark)
        rect(p,0,y+.022,-.26,1.61,.025,.031,wood)
    for x in (-.37,.37):
        rect(p,x,.23,-.162,.69,.27,.06,dark);trim(p,x,.23,-.205,.61,.21,.035,wood)
        p.blob((x+.17,.27,-.24),.018,gold,subdivisions=1)
    for row in range(4):
        x=-.698
        while x<.65:
            w=rng.uniform(.055,.102); h=rng.uniform(.23,.32); b=.46+row*.39
            if x+w>.713:break
            m=rng.choice(spines);z=rng.uniform(-.112,-.078)
            rect(p,x+w/2,b+h/2,z,w,h,.225,m)
            rect(p,x+w/2,b+h-.007,z+.01,w-.011,.016,.186,paper)
            for y in (.041,h-.049):
                rect(p,x+w/2,b+y,z-.119,w+.003,.012,.014,gold)
            if rng.random()<.35: rect(p,x+w/2,b+h*.65,z-.115,w*.62,.040,.009,paper)
            x+=w+.009
def glass():
    p=P('Oculo')
    for r,t,z,mat in [(.84,.082,0,bark),(.756,.043,-.07,wood),(.711,.015,-.086,gold)]:
        k.ring(p,(0,0,z),(0,0,1),r,t,.085,64,mat)
    p.frustum((0,0,.016),(0,0,1),.715,.715,.045,64,'Vidrio')
    for i in range(8):
        a=i*pi/4
        p.sweep([(0,0,-.079),(.702*cos(a),.702*sin(a),-.079)],[.030,.024],wood,7)
    p.frustum((0,0,-.13),(0,0,1),.066,.055,.055,16,gold)
def desk():
    p=P('AtrilRegistro')
    for y,w,h,d,m in [(.037,.90,.072,.65,dark),(.09,.82,.054,.59,wood),(.29,.67,.37,.50,dark),(.48,.76,.07,.54,wood),(.54,.83,.045,.59,dark)]:
        rect(p,0,y,0,w,h,d,m)
    # Los travesaños llegan al extremo y los montantes terminan entre ambos, sin caras coincidentes.
    for y in (.16,.428):
        rect(p,0,y,-.268,.579,.027,.033,wood)
    for x in (-.274,.274):
        rect(p,x,.294,-.268,.031,.239,.033,wood)
    # El árbol está incrustado en el frente, con raíces, ramas y las hojas del registro.
    def twig(points,widths):
        p.sweep([(x,y,-.268) for x,y in points],widths,gold,6)
    twig([(-.048,.18),(-.016,.197),(.003,.238),(-.002,.289),(.014,.333),(.011,.386)],[.005,.009,.012,.010,.006,.003])
    twig([(.064,.183),(.020,.197),(.003,.226)],[.004,.007,.010])
    for side in (-1,1):
        for i,(height,length) in enumerate([(.238,.128),(.275,.108),(.315,.084)]):
            points=[(.002,height),(side*length*.42,height+.013),(side*length*.78,height+.039),(side*length,height+.057)]
            twig(points,[.007,.006,.004,.002])
            for j,(x,y) in enumerate(points[1:]):
                ex=x+side*.020;ey=y+.017
                p.hull([(x,y,-.269),(ex,ey,-.269),((x+ex)/2,(y+ey)/2+.005,-.272),((x+ex)/2,(y+ey)/2-.005,-.272),((x+ex)/2,(y+ey)/2,-.275)],gold)
    rect(p,-.070,.582,-.007,.538,.032,.369,'LomoCiruela')
    for side in (-1,1):
        # Un bloque cerrado por mitad. Solo la cara superior lleva la acuarela del manuscrito.
        n=14;verts=[]
        mat=p.slot('ManuscritoRegistro')
        for j in range(n):
            t=j/(n-1)
            x=-.07+side*(.003+.251*t)
            crown=.614+.035*sin(t*pi)**.85+.009*t
            verts.extend([(x,crown,-.178),(x,crown,.162),(x,.599,-.178),(x,.599,.162)])
        faces=[]
        for j in range(n-1):
            a,l=4*j,4*(j+1)
            faces.extend([(a,l,l+1,a+1),(a+3,l+3,l+2,a+2),(a+2,l+2,l,a),(a+1,l+1,l+3,a+3)])
        faces.extend([(0,1,3,2),(4*n-4,4*n-2,4*n-1,4*n-3)])
        p.mesh(verts,faces,'Pergamino')
        # Cara horizontal superior de ambas mitades, tras recalcular normales hacia fuera.
        for face in p.bm.faces:
            if face.material_index==p.slot('Pergamino') and face.normal.z>.82 and face.calc_center_median().z>.61:
                face.material_index=mat
    # Campanilla con botón, cuello y boca de latón moldurada.
    p.lathe([(.069,0),(.076,.005),(.078,.012),(.070,.018),(.064,.019),(.066,.025),(.052,.046),(.035,.073),(.026,.081),(.017,.087),(.012,.103),(.012,.142),(.019,.150),(.027,.154),(.029,.163),(.022,.174),(.009,.18)],gold,center=(.319,.566,-.067),segments=24)

def rosette():
    p=P('TaraceaCircular')
    p.frustum((0,.003,0),(0,1,0),1.42,1.42,.008,96,'Taracea')
def flowers():
    p=P('Glicina'); r=random.Random(771)
    # Una guía trepadora común y cuatro tallos que se arquean a alturas y profundidades distintas.
    p.sweep([(-.43,.24,.035),(-.31,.33,.019),(-.13,.37,-.006),(.06,.32,.018),(.22,.36,.028),(.38,.44,.018)],[.014,.020,.024,.020,.014,.004],'CortezaTallada',7)
    for xx,top,length,rad,torsion in [(-.28,.26,.57,.071,.9),(-.10,.335,.78,.085,1.6),(.11,.24,.55,.069,2.6),(.277,.33,.64,.078,.2)]:
        def stem(t):
            return (xx+.047*sin(t*.95*pi+torsion),top-length*t,-.065-.10*sin(t*.79*pi)+.022*cos(t*pi+torsion))
        p.sweep([stem(j/9) for j in range(10)],[.012*(1-j/11) for j in range(10)],'Hojas',6)
        for j in range(5):
            anchor=(xx+(j-2)*.043,top+.04+(j%2)*.034,-.048)
            for side in (-1,1):
                k.leaf(p,anchor,(.13,.27,-1),(side*(.64+r.random()*.6),-.45-r.random()*.45,-.12),r.uniform(.047,.09),'Hojas',outline=k.TREFOIL)
        for j in range(2,32):
            t=j/33
            x,y,z=stem(t)
            a=j*2.399+torsion
            extent=rad*(1-.70*t)*.66
            cx=x+extent*cos(a);cz=z+extent*sin(a)
            p.sweep([(x,y+.006,z),((x+cx)/2,y+.003,(z+cz)/2),(cx,y-.004,cz)],[.0035,.0028,.0022],'Hojas',5)
            # Pétalos abombados y redondeados, tres por flor, cada uno unido al pedicelo.
            for q in range(3):
                angle=a+q*tau/3
                dx,dz=cos(angle),sin(angle);sx,sz=-dz,dx
                size=(.050*(1-.43*t))*(.90+r.random()*.22);width=size*.52
                color=('PetaloSombra','Lilas','PetaloLuz')[(j+q*2)%3]
                points=[]
                for k0 in range(10):
                    ang=tau*k0/10;u=(1-cos(ang))/2
                    reach=.64*u*size; across=sin(ang)*width*(.48+.52*u)
                    points.append((cx+reach*dx+across*sx,y-size*1.02*u,cz+reach*dz+across*sz))
                points.append((cx+dx*size*.77,y-size*.47,cz+dz*size*.77))
                p.hull(points,color)

def rootlamp():
    p=P('FarolLectura')
    p.sweep([(0,.38,.12),(0,.48,-.05),(0,.46,-.16),(0,.34,-.19)],[.025,.017,.016,.014],'Hierro',7)
    for y,r,h,m in [(.29,.15,.06,gold),(.12,.111,.21,'Vidrio'),(.035,.123,.046,'Hierro')]:
        p.frustum((0,y-h/2,-.19),(0,1,0),r*(1 if m=='Vidrio' else .68),r,h,6,m)
    for i in range(6):
        a=i*pi/3
        p.sweep([(cos(a)*.085,.035,-.19+sin(a)*.085),(cos(a)*.115,.24,-.19+sin(a)*.115)],[.011,.012],'Hierro',5)
def door():
    p=P('PuertaInterior')
    for i in range(14):
        x=(i-6.5)*.105; top=1.38+.67*math.sqrt(max(0,1-(x/.75)**2))
        rect(p,x,top/2,0,.102,top,.09,dark if i%5==0 else wood)
    for s in (-1,1):
        rect(p,s*.78,.69,-.022,.12,1.40,.19,bark)
        for y in (.30,1.22):
            rect(p,s*.53,y,-.075,.35,.06,.034,gold)
        k.ring(p,(s*.125,.83,-.111),(0,0,1),.066,.013,.028,20,gold)
    arc=[(.78*cos(i*pi/22),1.38+.72*sin(i*pi/22),-.025) for i in range(23)]
    p.sweep(arc,[.083]*23,bark,10)
def veins():
    p=P('RaicesArchivo')
    # El tronco nace a la derecha del escritorio, rodea el conjunto y se divide hacia la pared izquierda.
    def root(path,radii):
        source=path; source_r=radii; path=[]; radii=[]
        for j in range(len(source)-1):
            a=Vector(source[max(0,j-1)]);b=Vector(source[j]);c=Vector(source[j+1]);d=Vector(source[min(len(source)-1,j+2)])
            for f in (0,1/3,2/3):
                at=.5*(2*b+(-a+c)*f+(2*a-5*b+4*c-d)*f*f+(-a+3*b-3*c+d)*f*f*f)
                path.append(tuple(at));radii.append(source_r[j]*(1-f)+source_r[j+1]*f)
        path.append(source[-1]);radii.append(source_r[-1])
        p.sweep([(x,y,.01+z) for x,y,z in path],radii,wood,8)
        p.sweep([(x,y+.003,z-r*.65) for (x,y,z),r in zip(path,radii)],[max(.002,r*.30) for r in radii],'Vidrio',6)
    main=[(.79,-.10,.01),(.78,.18,.015),(.69,.40,0),(.66,.55,-.012),(.48,.70,-.025),(.34,.81,-.012),(.13,.88,.003),(-.06,.96,.012),(-.30,1.00,.010),(-.52,.98,.02),(-.68,1.04,.03)]
    root(main,[.043,.048,.043,.039,.031,.024,.019,.014,.009,.005,.002])
    branches=[
        (2,[(.83,.55,.014),(.86,.74,.017),(.82,.88,.02)]),
        (3,[(.50,.58,-.009),(.29,.57,0),(.07,.64,.014),(-.15,.63,.03),(-.33,.69,.031)]),
        (4,[(.40,.91,0),(.27,1.06,.018),(.24,1.14,.025)]),
        (5,[(.14,.79,-.01),(-.03,.77,.001),(-.16,.8,.01),(-.40,.78,.012),(-.57,.83,.022),(-.77,.82,.018)]),
        (6,[(.01,1.02,.009),(-.22,1.09,.014),(-.37,1.16,.02)]),
        (7,[(-.20,.91,0),(-.46,.89,.009),(-.60,.92,.02),(-.84,.90,.022)])]
    for i,(idx,pts) in enumerate(branches):
        path=[main[idx]]+pts;size=.021 if i<4 else .013
        root(path,[size*(1-j/(len(path)-.72)) for j in range(len(path))])
        if len(pts)>3:
            x,y,z=pts[1];root([(x,y,z),(x-.083,y+.072,z+.002),(x-.207,y+.099,z+.005)],[.008,.005,.002])
for f in (wall,rib,crown,floor,shelf,glass,desk,rosette,flowers,rootlamp,door,veins): f()
k.export(str(ROOT/'TroncoHueco_v2.blend'),str(ROOT/'TroncoHueco_v2.fbx'),collection_name='Sala de lectura')
# UV expresadas en el espacio local de cada pieza. Un módulo puede repetirse y girar sin desplazar el dibujo.
for ob in bpy.context.scene.objects:
    if ob.type!='MESH': continue
    mesh=ob.data
    uv=mesh.uv_layers.new(name='Pintura')
    for face in mesh.polygons:
        n=face.normal; dom=max(range(3),key=lambda i: abs(n[i])); material=ob.data.materials[face.material_index].name
        coords=[mesh.vertices[mesh.loops[idx].vertex_index].co for idx in face.loop_indices]
        us=[v[0] if dom!=0 else v[1] for v in coords]; vs=[v[2] if dom!=2 else v[1] for v in coords]
        for j,idx in enumerate(face.loop_indices):
            u,v=us[j],vs[j]
            if material=='ManuscritoRegistro':
                u=(-coords[j].x+.324)/.508;v=(-coords[j].y+.178)/.340
            elif material=='Taracea': u=.5-u/2.84;v=.5-v/2.84
            elif material.startswith('Lomo'): u=(u-min(us))/max(.001,max(us)-min(us));v=(v-min(vs))/max(.001,max(vs)-min(vs))
            elif material=='CortezaTallada': u,v=v/.98,u/.80
            else: u,v=u/1.35,v/1.12
            uv.data[idx].uv=(u,v)
for mat in bpy.data.materials:
    im=ROOT/'texturas'/(mat.name+'.png')
    if not im.exists(): continue
    mat.use_nodes=True
    tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(im),check_existing=True)
    tex.image.filepath='//texturas/'+im.name
    mat.node_tree.links.new(tex.outputs['Color'],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'TroncoHueco_v2.blend'))
bpy.ops.export_scene.fbx(filepath=str(ROOT/'TroncoHueco_v2.fbx'),object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_scale_options='FBX_SCALE_ALL',bake_space_transform=True,add_leaf_bones=False, path_mode='STRIP', bake_anim=False)
