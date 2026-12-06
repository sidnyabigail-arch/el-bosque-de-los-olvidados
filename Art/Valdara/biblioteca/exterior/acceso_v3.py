"""Blender -b -t 3 -P acceso_v3.py -- <carpeta de trabajo> [final].

Abre la fuente v2. Cada raíz crece sobre una curva con su propio marco y con escamas
orientadas a la fibra. Conserva los pivotes de los módulos originales.
"""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'scripts'))
from kit_base import MATERIALS, U, Piece, _apply_soft_normals, ring
from kit_formas import bloque, curva, elipsoide, remuestra, tubo

args = sys.argv[sys.argv.index('--') + 1:]
work = Path(args[0]).resolve()
work.mkdir(parents=True, exist_ok=True)
final = 'final' in args
bpy.ops.wm.open_mainfile(filepath=str(HERE / 'acceso_biblioteca_v2.blend'))
scene = bpy.context.scene
MATERIALS.update({m.name: tuple(m.diffuse_color[:3]) for m in bpy.data.materials})
tau = math.tau


def pigment(name, srgb, emission=0.0):
    def linear(channel):
        value = int(channel, 16) / 255.0
        return ((value + .055) / 1.055)**2.4 if value > .04045 else value / 12.92
    color = tuple(linear(srgb[i:i + 2]) for i in (0, 2, 4))
    mat = bpy.data.materials.new(name)
    MATERIALS[name] = color
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Roughness'].default_value = .74
    if emission:
        bsdf.inputs['Emission Color'].default_value = (*color, 1)
        bsdf.inputs['Emission Strength'].default_value = emission


pigment('VidrioLiraBorde', 'b66b1e', .24)
pigment('VidrioLiraAmbar', 'ffb530', .85)
pigment('VidrioLiraClaro', 'ffe799', 1.6)
pigment('FlorGlicinaLuz', 'd9bdec')
pigment('FlorGlicinaAzul', '9b80b4')
pigment('CortezaEscamadaLira', 'ffffff')
mat=bpy.data.materials['CortezaEscamadaLira']
tile=mat.node_tree.nodes.new('ShaderNodeTexImage')
tile.image=bpy.data.images.load(str(HERE/'CortezaEscamadaLira.png'))
mat.node_tree.links.new(tile.outputs['Color'],mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
pigment('VidrieraExteriorLira','ffffff',1.10)
glass=bpy.data.materials['VidrieraExteriorLira']
pane=glass.node_tree.nodes.new('ShaderNodeTexImage')
pane.image=bpy.data.images.load(str(HERE/'VidrieraExteriorLira.png'))
bsdf=glass.node_tree.nodes['Principled BSDF']
for key in ('Base Color','Emission Color'):
    glass.node_tree.links.new(pane.outputs['Color'],bsdf.inputs[key])
bsdf.inputs['Roughness'].default_value=.67



def finish(p, origin):
    previous = bpy.data.objects.get(p.name)
    if previous:
        old = previous.data
        bpy.data.objects.remove(previous, do_unlink=True)
        if not old.users:
            bpy.data.meshes.remove(old)
    mesh = bpy.data.meshes.new(p.name)
    p.bm.to_mesh(mesh)
    p.bm.free()
    for key in p.mats:
        mesh.materials.append(bpy.data.materials[key])
    _apply_soft_normals(mesh)
    uv = mesh.uv_layers.get('Veta') or mesh.uv_layers.new(name='Veta')
    for face in mesh.polygons:
        key = mesh.materials[face.material_index].name
        if key in ('CortezaEscamadaLira','VidrieraExteriorLira'): continue
        scale = .54 if key in ('Corteza', 'Surco', 'LomoCorteza', 'Siena') else .68 if key in ('LosaCrema','LosaMalva','Arenisca','Junta') else .82
        normal = face.normal
        for ix in face.loop_indices:
            x,y,z = mesh.vertices[mesh.loops[ix].vertex_index].co
            if abs(normal.z) >= max(abs(normal.x), abs(normal.y)):
                uv.data[ix].uv = (-x*scale,-y*scale)
            elif abs(normal.x) >= abs(normal.y):
                uv.data[ix].uv = (-y*scale,z*scale)
            else:
                uv.data[ix].uv = (-x*scale,z*scale)
    ob = bpy.data.objects.new(p.name, mesh)
    scene.collection.objects.link(ob)
    ob.location = U(*origin)
    return ob


def unity(vec):
    return Vector((-vec.x, vec.z, -vec.y))


def bark(p, points, widths, seed, detail=1):
    """Fuste de sección lobulada con lóbulos que giran y escamas que se solapan."""
    rc = random.Random(seed)
    path = [Vector(c) for c in curva(points, 5 if detail else 3)]
    radius = remuestra(widths, len(path))
    frame = []
    normal = Vector((0,0,-1))
    for j, c in enumerate(path):
        tangent = (path[min(len(path)-1,j+1)]-path[max(0,j-1)]).normalized()
        normal = normal - tangent * normal.dot(tangent)
        if normal.length < .03:
            normal = tangent.orthogonal()
        normal.normalize()
        frame.append((tangent, normal.copy(), tangent.cross(normal).normalized()))
    phase = rc.random()*tau
    def sample(j, angle):
        j = max(0, min(len(path)-1, j))
        k = min(len(path)-2, int(j))
        t = j-k
        tan, n, b = [frame[k][i].lerp(frame[k+1][i],t).normalized() for i in range(3)]
        ratio = j/(len(path)-1)
        r = radius[k] + t*(radius[k+1]-radius[k])
        a = angle + .94*math.sin(ratio*4.1 + phase) + 1.45*ratio
        radial = n*math.cos(a) + b*math.sin(a)
        relief = 1+.080*math.cos(5*angle+phase)+.047*math.cos(3*angle-1.9*ratio)
        return path[k].lerp(path[k+1], t)+radial*r*relief, radial
    nside = 24 if detail else 16
    verts = [sample(j, tau*i/nside)[0] for j in range(len(path)) for i in range(nside)]
    faces = [(j*nside+i, j*nside+(i+1)%nside, (j+1)*nside+(i+1)%nside,(j+1)*nside+i)
             for j in range(len(path)-1) for i in range(nside)]
    faces += [tuple(reversed(range(nside))), tuple(range(len(verts)-nside,len(verts)))]
    fs = p.mesh(verts, faces, 'CortezaEscamadaLira', smooth=True)
    uv=p.bm.loops.layers.uv.get('Veta') or p.bm.loops.layers.uv.new('Veta')
    length=[0.]
    for j in range(1,len(path)):length.append(length[-1]+(path[j]-path[j-1]).length)
    turns=max(2,round(max(widths)*tau/1.55))
    # Al recalcular normales BMesh puede invertir y rotar las esquinas de la cara.
    # Las UV siguen el anillo y su altura reales, incluida la costura 1→0.
    indices={tuple(round(c,5) for c in U(*v)):idx for idx,v in enumerate(verts)}
    for ix,f in enumerate(fs[:-2]):
        for loop in f.loops:
            vertex=indices[tuple(round(c,5) for c in loop.vert.co)]
            v,u=divmod(vertex,nside)
            if ix%nside==nside-1 and u==0:u=nside
            loop[uv].uv=(u/nside*turns+phase*.33, length[v]/1.76+phase*.71)
    for f in fs[-2:]:
        for loop in f.loops:loop[uv].uv=(loop.vert.co.x*.65,loop.vert.co.y*.65)
    # Fibras largas, bifurcadas y sumergidas en la piel en sus dos extremos.
    # Las crestas sobre los pliegues de la base dejan un surco continuo entre placas.
    for r in range(8 if detail else 5):
        verts=[]; faces=[]
        angle=phase+r*tau/(8 if detail else 5)
        for j in range(len(path)):
            a=angle+.076*math.sin(j*.19+phase+r)
            w=.10 if r%3 else .145
            q,rad=sample(j,a)
            left,_=sample(j,a-w)
            right,_=sample(j,a+w)
            h=radius[j]*(.055+.025*math.sin(j*.26+phase))
            verts.extend([left-rad*.007,q+rad*h,right-rad*.007])
            if j:
                ix=j*3
                for face in [(ix-3,ix,ix+1,ix-2),(ix-2,ix+1,ix+2,ix-1)]:
                    v0,v1,v2=[U(*verts[v]) for v in face[:3]]
                    faces.append(face if (v1-v0).cross(v2-v0).dot(U(*rad))>0 else tuple(reversed(face)))
        shell=p.mesh(verts,faces,'Siena',smooth=True,recalc=False)
        for k,f in enumerate(shell):
            f.material_index=p.slot(('Corteza','LomoCorteza','Surco','Siena')[(r%2)*2+k%2])
    for col in range(12 if detail else 6):
        j = rc.uniform(.2,2.1)
        angle = tau*col/(12 if detail else 6)
        while j<len(path)-2.2:
            length = min(rc.uniform(1.15,3.1),len(path)-1-j)
            width = rc.uniform(.039,.088)
            offset = rc.uniform(-.06,.06)
            profile = [(-.48,.06),(-.91,.32),(-1,.64),(-.76,.88),(-.10,1),
                       (.52,.91),(.94,.76),(.87,.37),(.41,.12),(-.16,0)]
            strength = min(.052, radius[int(j)]*.074)
            outline = []
            for u,v in profile:
                q, rad = sample(j+v*length, angle+width*u+offset*v)
                outline.append(q+rad*strength*(.16+.64*(1-v)))
            q,rad = sample(j+length*.48,angle+offset*.42)
            center = q+rad*strength*1.48
            moss = (rad.y>.18 and math.sin(j*.30+col*.72+seed)>.34 and detail)
            mat = rc.choice(('Corteza','Siena','Siena','LomoCorteza'))
            faces = [(len(outline),i,(i+1)%len(outline)) for i in range(len(outline))]
            # La conversión de ejes invierte el orden de los vértices de la escama.
            a,b,c = [U(*v) for v in (center,outline[0],outline[1])]
            if (b-a).cross(c-a).dot(U(*rad))<0:
                faces = [tuple(reversed(f)) for f in faces]
            fs = p.mesh(outline+[center], faces, mat, smooth=True, recalc=False)
            if moss and rc.random()<.48 and .5<j<len(path)-3:
                # Los brotes de los poros inclinan el limbo hacia la luz.
                for bud in range(rc.randint(3,5)):
                    leaf_pos,leaf_n=sample(j+length*rc.uniform(.08,.82),angle+rc.uniform(-.26,.24))
                    start=leaf_pos+leaf_n*strength*1.08
                    tangent=frame[int(j)][0]
                    axis=tangent*rc.uniform(-1,1)+leaf_n.cross(tangent)*rc.uniform(-1,1)
                    axis=(axis+leaf_n*rc.uniform(.05,.4)).normalized()
                    width_axis=axis.cross(leaf_n).normalized()
                    span=rc.uniform(.038,.117)
                    silhouette=[(0,0),(-.48,.25),(-.29,.35),(-.53,.63),(-.25,.57),
                                (0,1),(.36,.54),(.50,.52),(.29,.33),(.42,.26)]
                    shape=[start+axis*v*span+width_axis*u*span+leaf_n*.012*math.sin(math.pi*v) for u,v in silhouette]
                    hub=start+axis*.43*span+leaf_n*span*.16
                    p.mesh(shape+[hub],[(10,k,(k+1)%10) for k in range(10)],rc.choice(('LechoLiquen','Musgo','HiedraVerdal','Olivo','HiedraNueva')),double=True)
            j += length*rc.uniform(.81,1.22)

    # La cama de musgo y su borde aterciopelado están pintados en las UV de la
    # corteza. Sólo los brotes que salen por encima necesitan geometría propia.
    for clump in range(6 if detail else 2):
        j=rc.uniform(1,len(path)-2)
        target=Vector((rc.uniform(-.7,.6),rc.uniform(.25,.93),-.6)).normalized()
        angle=max((tau*k/24 for k in range(24)),key=lambda a:sample(j,a)[1].dot(target))
        for l in range(rc.randint(7,16)):
            jj=j+rc.uniform(-.68,.68)
            q,n=sample(jj,angle+rc.uniform(-.20,.22))
            along=frame[int(jj)][0];across=n.cross(along).normalized()
            turn=rc.uniform(0,tau)
            axis=along*math.cos(turn)+across*math.sin(turn)
            sideways=n.cross(axis)
            h=rc.uniform(.060,.136)
            q+=n*rc.uniform(.006,.027)
            shape=[q,q+axis*h*.39+sideways*h*.43,q+axis*h*.51+sideways*h*.24,
                   q+axis*h*.67+sideways*h*.47,q+axis*h+n*.006,q+axis*h*.51-sideways*h*.49,
                   q+axis*h*.31-sideways*h*.44,q+axis*h*.41+n*h*.17]
            p.mesh(shape,[(7,k,(k+1)%7) for k in range(7)],rc.choice(('Musgo','Hoja','Olivo','HiedraVerdal')),double=True)


def root(name, origin, curves):
    p = Piece(name)
    for i,(points, widths, seed) in enumerate(curves):
        detail = i==0 and (not name[-2:].isdigit() or int(name[-2:]) in (1,2,10,11))
        bark(p,[Vector(q)-origin for q in points],widths,seed,detail=detail)
    finish(p, origin)


def flaring_roots():
    # Las raíces perimetrales se entierran después de una curva horizontal.
    for i in range(11):
        angle = math.radians(46+i*26.8)
        outward = Vector((math.sin(angle),0,-math.cos(angle)))
        cross = Vector((outward.z,0,-outward.x))
        up = Vector((0,1,0))
        def pt(rad,shift,height):
            return outward*rad + cross*shift + up*height
        center = outward*3.6
        turn = -.62 if i%2 else .86
        reach = 5.45+.44*math.sin(i*2.11)
        controls = [pt(1.95,-.32,6.75),pt(2.52,.30*turn,5.40),pt(2.92,.66*turn,4.44),
                    pt(3.18,-.22*turn,3.24),pt(3.63,-.69*turn,2.07),pt(4.14,.07*turn,1.13),
                    pt(4.74,.67*turn,.68),pt(reach,.89*turn,.40),pt(reach+.37,.28*turn,.17),
                    pt(reach+.55,.14*turn,-.26)]
        if i in (0,10):
            # Descubre los lomos del librero y el costado de entrada.
            controls = [pt(1.96,-.22,6.75),pt(2.67,.10,5.55),pt(3.03,.34,4.55),
                        pt(3.42,-.04,3.55),pt(3.84,-.42,2.18),pt(4.38,-.18,1.26),
                        pt(4.78,.14,.71),pt(5.15,.34,.48),pt(5.55,.26,.19),pt(5.75,.18,-.29)]
        if i==10:
            controls=[(-1.87,6.75,-.86),(-2.34,5.59,-1.20),(-2.98,4.53,-1.35),
                      (-3.61,3.56,-1.51),(-3.95,2.56,-1.78),(-4.23,1.60,-2.05),
                      (-4.50,.93,-2.42),(-4.92,.55,-2.59),(-5.39,.22,-2.74),(-5.64,-.34,-2.96)]
        child = [controls[5],pt(4.55,-.91*turn,.74),pt(5.16,-1.37*turn,.47),
                 pt(5.61,-1.45*turn,.48),pt(6.07,-1.19*turn,.12),pt(6.28,-1.1*turn,-.25)]
        if i==10:
            child=[controls[5],(-4.64,1.01,-1.94),(-5.05,.69,-2.05),(-5.38,.41,-2.26),(-5.77,.14,-2.38),(-6.01,-.28,-2.53)]
        calibres=[.41,.61,.79,.87,.92,.78,.61,.55,.42,.28]
        brote=[.38,.43,.39,.36,.25,.17]
        if i==8:
            # El pie corto del costado se ensancha y desciende casi vertical. La
            # sección redonda se hunde con su diámetro todavía visible entre el musgo.
            controls[-4:]=[pt(4.69,.54,.58),pt(4.92,.64,.36),pt(4.99,.61,.03),pt(4.98,.56,-.44)]
            calibres[-4:]=[.64,.55,.49,.37]
            child[-3:]=[pt(5.31,-1.45,.34),pt(5.42,-1.47,.01),pt(5.40,-1.47,-.35)]
        if i==9:
            # Una bifurcación de este pie hace un codo bajo en sentido transversal;
            # la otra desaparece antes para escalonar las siluetas vecinas.
            controls[-4:]=[pt(4.72,-.33,.58),pt(5.09,-.64,.41),pt(5.19,-1.03,.22),pt(5.21,-1.30,-.32)]
            child[-3:]=[pt(5.05,.69,.38),pt(5.12,.83,.01),pt(5.14,.85,-.39)]
            brote[-3:]=[.35,.29,.22]
        root('Raiz_%02d'%(i+1),center,[(controls,calibres,470+i),(child,brote,590+i)])
    # Los dos contrafuertes pasan por encima del librero y descubren las baldas.
    left = [(-1.85,6.37,-2.16),(-1.75,5.59,-2.81),(-2.13,4.73,-3.03),
            (-2.94,4.28,-3.22),(-3.83,3.89,-3.35),(-4.44,3.17,-3.55),
            (-4.64,2.22,-3.95),(-4.42,1.52,-4.63),(-4.16,.94,-5.29),
            (-4.34,.72,-5.92),(-4.71,.57,-6.42),(-4.70,.30,-6.93),(-4.58,-.28,-7.33)]
    left = [(x-1.13*math.sin(math.pi*k/(len(left)-1)),y,
             z+.92*math.sin(math.pi*k/(len(left)-1))) for k,(x,y,z) in enumerate(left)]
    left_fork = [left[7],(-4.97,1.02,-4.86),(-5.34,.70,-5.12),(-5.45,.46,-5.71),(-5.85,.49,-6.03),(-6.17,.20,-6.22),(-6.3,-.26,-6.36)]
    root('Raiz_Librero',Vector((-3.97,0,-3.20)),[(left,[.34,.48,.54,.63,.65,.66,.63,.60,.52,.47,.40,.31,.19],690),
         (left_fork,[.39,.44,.42,.36,.28,.24,.19],691)])
    right = [(1.11,6.6,-1.87),(1.35,5.63,-2.52),(1.80,4.85,-2.86),(2.64,4.03,-3.07),
             (3.18,3.69,-3.25),(3.60,2.97,-3.47),(3.48,2.22,-3.89),(3.65,1.55,-4.20),
             (4.23,1.03,-4.58),(4.75,.72,-5.01),(4.86,.38,-5.68),(5.25,-.25,-6.01)]
    right_fork = [right[7],(3.8,1.1,-4.86),(3.75,.74,-5.37),(3.96,.53,-5.71),(4.07,.26,-6.06),(4.10,-.19,-6.30)]
    root('Raiz_Descansillo',Vector((2.18,0,-3.21)),[(right,[.40,.56,.58,.64,.65,.73,.69,.60,.56,.48,.37,.21],715),
          (right_fork,[.29,.32,.31,.28,.25,.16],716)])


def stair():
    depth = 3.33
    dz = depth/6
    half = 1.78
    rc = random.Random(1203)
    for i in range(6):
        p=Piece('Peldano_%02d'%(i+1))
        height = .16*(i+1)
        joints = [-half] + [-half + .71*j + rc.uniform(-.28,.21) for j in range(1,5)] + [half]
        bloque(p,(0,height*.47,dz*.52),(half*2-.034,height*.94,dz),'Junta',.023)
        for j,(a,b) in enumerate(zip(joints,joints[1:])):
            mat = rc.choice(('LosaCrema','Arenisca','Arenisca','LosaMalva'))
            bloque(p,((a+b)*.5,height-.083,dz*.5),(b-a-.013,.167,dz+.011),mat,.035,.013,i*17+j)
            if (i+2*j)%3 != 1:
                # Desconchados de la arenisca que asoman en el borde de pisada.
                l=a+rc.uniform(.12,.32)*(b-a)
                span=min(.14,(b-a)*.29)
                p.mesh([(l,height-.031,-.009),(l+span*.64,height-.027,-.010),
                        (l+span,height-.061,-.008),(l+span*.38,height-.067,-.008),
                        (l+span*.42,height-.043,-.014)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],'LosaMalva',double=True)
            if i in (0,2,4) and j in (0,3):
                # El musgo crece en las juntas laterales.
                for leaf in range(6):
                    xx=b-.02+rc.uniform(-.044,.042);zz=rc.uniform(.10,dz-.06)
                    y=height+.007
                    scale=rc.uniform(.017,.049)
                    p.mesh([(xx,y,zz),(xx-scale*.39,y+.003,zz+scale*.48),
                            (xx+.006,y+.01,zz+scale),(xx+scale*.39,y+.004,zz+scale*.46)],
                           [(0,1,2,3)],rc.choice(('Musgo','Olivo')),double=True)
        finish(p,(0,0,-8.18+dz*i))
    # El mortero inclinado conserva la escala unitaria que necesita el constructor.
    for name in ('FaldaDelPuente','LajasDelPuente'):
        obj = bpy.data.objects[name]
        for vertex in obj.data.vertices:
            vertex.co.x *= 1.65/1.57
            vertex.co.y *= depth/2.39
        obj.location = U(1.70,0,-8.18)

    for side in (-1,1):
        suffix = str(side+2)
        # Los tramos de vuelta dejan un vano central de 3,56 metros.
        front = bpy.data.objects['Baranda_'+suffix+'_1']
        for v in front.data.vertices:
            v.co.x *= .49
        front.location = U(side*2.045,.96,-4.76)
        bpy.data.objects['Poste_'+suffix+'_1'].location = U(side*1.80,.89,-4.76)
        # Los nichos son independientes y bajan con los escalones de piedra.
        for bay,step in enumerate((4,5)):
            origin=(side*1.91,.16*step,-8.18+dz*(step-.35))
            p=Piece(('Baranda_Lectura_Izquierda' if side<0 else 'Baranda_Lectura_Derecha')+str(bay+1))
            # Hay lomos a la vista desde el pasillo y desde el camino del puente.
            p.push(yaw=90 if side<0 else -90)
            width=dz+.01
            for yy in (.06,.50):
                bloque(p,(0,yy,0),(width,.083,.35),'Roble',.022)
            # El papel queda entre dos lomos. Se lee desde el rellano y desde el camino.
            bloque(p,(0,.27,0),(width-.08,.35,.040),'Viga',.012)
            for end in (-1,1):
                bloque(p,(end*(width*.5-.03),.285,0),(.063,.55,.36),'Viga',.014)
                bloque(p,(end*(width*.5-.03),.56,0),(.09,.05,.39),'MielMadera',.014)
            x=-width*.5+.065
            while x<width*.5-.09:
                w=rc.uniform(.055,.086)
                h=rc.uniform(.25,.37); depth_book=rc.uniform(.15,.20); m=rc.choice(('LibroAzul','LibroOliva','Estandarte','LibroCiruela','Nogal'))
                bloque(p,(x+w*.5,.107+h*.5,-.042),(w*.88,h,depth_book),'Papel',.006)
                for s in (-1,1):
                    p.box(x+w*.5+s*w*.46-.004,x+w*.5+s*w*.46+.004,.105,.111+h,-.16,.075,m)
                bloque(p,(x+w*.5,.108+h*.5,-.159),(w,h,.032),m,.008)
                for ratio in (.21,.79):
                    p.box(x+.008,x+w-.008,.108+h*ratio,.118+h*ratio,-.181,-.173,'Bronce')
                bloque(p,(x+w*.5,.108+h*.5,.153),(w,h,.032),m,.008)
                for ratio in (.22,.79):
                    p.box(x+.008,x+w-.008,.108+h*ratio,.118+h*ratio,.171,.179,'Bronce')
                x+=w+.009
            p.pop()
            finish(p,origin)
        label='PasamanosDeLomos_'+('Izquierdo' if side<0 else 'Derecho')
        p=Piece(label)
        origin=Vector((side*1.91,0,-5.48))
        line=[(side*1.91,1.19,-6.45),(side*1.91,1.23,-6.26),(side*1.91,1.44,-5.55),
              (side*1.88,1.59,-5.04),(side*1.80,1.65,-4.76)]
        tubo(p,[Vector(q)-origin for q in line],[.052,.061,.061,.059,.047],'MielMadera',pasos=4,segmentos=10)
        for _,yy,zz in (line[0],line[2],line[3]):
            post_bottom=.64 if zz< -5.75 else .80
            bloque(p,(0,(post_bottom+yy)*.5,zz-origin.z),(.079,yy-post_bottom,.082),'Roble',.013)
        finish(p,origin)


def glazing():
    p=Piece('Oculo_Vitral')
    # El cristal abombado ocupa una sola superficie. La vidriera dibujada contiene
    # dos focos irregulares, burbujas y follaje difuso detrás del vidrio.
    radius=.609
    xy=[(0.,0.,-.109)]
    for k in range(48):
        a=tau*k/48
        xy.append((radius*math.cos(a),radius*math.sin(a),-.099))
    fs=p.mesh(xy,[(0,k+1,(k+1)%48+1) for k in range(48)],'VidrieraExteriorLira',recalc=False)
    uv=p.bm.loops.layers.uv.new('Veta')
    for f in fs:
        for loop in f.loops:
            co=unity(loop.vert.co)
            loop[uv].uv=(.5+co.x/(2*radius),.5+co.y/(2*radius))
    for sector in range(8):
        a=sector*tau/8
        tip=(.619*math.cos(a),.619*math.sin(a),-.134)
        tubo(p,[(0,0,-.134),tip],[.046,.033],'Nogal',pasos=1,segmentos=8)
    ring(p,(0,0,-.132),'z',.604,.030,.042,40,'OroViejo')
    finish(p,(-.64,4.93,-3.24))
    for side in (-1,1):
        p=Piece('CristalesFarol_'+('Izquierdo' if side<0 else 'Derecho'))
        # Los seis vidrios siguen los montantes de la jaula del farol.
        for j in range(6):
            a=math.pi/6+tau*j/6
            b=a+tau/6
            def pane(lerp,y,extra=0.):
                radius=.145+.073*y/.46 + extra
                ea=Vector((math.sin(a),0,math.cos(a)))*radius
                eb=Vector((math.sin(b),0,math.cos(b)))*radius
                return ea.lerp(eb,lerp)+Vector((0,y,0))
            outline=[pane(t,y,.009) for t,y in [(.06,.017),(.94,.017),(.94,.442),(.06,.442)]]
            p.mesh(outline,[(0,1,2,3)],'VidrioLiraBorde',double=True)
            inside=[pane(t,y,.010) for t,y in [(.15,.052),(.84,.054),(.87,.369),(.72,.425),(.19,.412)]]
            p.mesh(inside,[(0,1,2,3,4)],'VidrioLiraAmbar',double=True)
            outline=[pane(t,y,.011) for t,y in [(.21,.10),(.51,.065),(.80,.115),(.72,.33),(.53,.40),(.40,.28),(.27,.29)]]
            p.mesh(outline,[(0,1,2,3,4),(0,4,5,6)],'VidrioLiraClaro',double=True)
        finish(p,(side*1.38,2.18,-3.77))


def flowers():
    locations = [(-3.89,4.12,-3.56,1.11),(-3.42,4.21,-3.54,1.30),
                 (-2.88,4.34,-3.52,.92),(-5.58,2.16,-2.79,1.41),
                 (-5.94,1.94,-3.17,.90),(-4.69,1.72,-4.61,.86),
                 (.20,5.67,-3.42,1.08),(.67,5.35,-3.38,.90),
                 (2.24,4.50,-3.53,1.26),(2.76,4.31,-3.48,1.02),
                 (4.12,2.52,-3.39,1.13),(4.30,1.86,-4.17,.87)]
    locations.extend([(-4.70,3.65,-3.69,1.31),(-5.02,3.42,-3.73,1.18),
                      (-5.72,1.44,-4.81,.79),(3.68,3.24,-3.91,1.12)])
    for i,(x,y,z,maximum) in enumerate(locations):
        p=Piece('GlicinasColgantes_%02d'%(i+1))
        rc=random.Random(910+i)
        tube_points=[(-.40,.12,.14),(-.17,.16,.065),(.05,.08,0),(.26,.14,-.04),(.43,.11,.08)]
        tubo(p,tube_points,[.041,.034,.029,.019,.009],'Nogal',pasos=3,segmentos=6)
        for stem in range(4):
            xx=-.31+.20*stem
            length=maximum*rc.uniform(.63,1.)
            tilt=rc.uniform(-.1,.1)
            for n in range(13):
                t=n/13
                count=3 if n<7 else 2
                radius=(1-t)**.53*.071
                size=(1-t*.63)*rc.uniform(.080,.099)
                for j in range(count):
                    a=n*2.399+j*tau/count
                    radial=Vector((math.cos(a),0,math.sin(a)))
                    lateral=Vector((-math.sin(a),0,math.cos(a)))
                    c=Vector((xx+tilt*t,.117-t*length,-.072-.08*math.sin(t*2.7)))+radial*radius
                    cap = c+radial*size*.38
                    # Cada corola de la glicina lleva estandarte, dos alas y quilla.
                    outline=[cap+radial*size*.29, c+lateral*size*.84+Vector((0,size*.15,0)),
                             c+lateral*size*.72+Vector((0,-size*.56,0)),
                             c+radial*size*.50+Vector((0,-size*1.11,0)),
                             c-lateral*size*.69+Vector((0,-size*.54,0)),
                             c-lateral*size*.84+Vector((0,size*.20,0))]
                    face=p.mesh(outline,[(0,1,2),(0,2,3),(0,3,4),(0,4,5)],
                        rc.choice(('FlorGlicinaAzul','FlorVioleta','Lila','FlorGlicinaLuz')),double=True)
                    face[0].material_index=p.slot('FlorGlicinaLuz' if n%3 else 'Lila')
            for pair in range(3):
                a=rc.uniform(0,tau)
                q=Vector((xx+.14*math.cos(a),.14+rc.uniform(-.07,.07),.08*math.sin(a)))
                d=Vector((math.cos(a),-.28,math.sin(a)))*.25
                w=Vector((-math.sin(a),.12,math.cos(a)))*.087
                p.mesh([q,q+d*.45+w,q+d,q+d*.45-w,q+d*.5+Vector((0,.032,0))],
                       [(0,1,4),(1,2,4),(2,3,4),(3,0,4)],rc.choice(('HiedraVerdal','HiedraNueva','Hoja')),double=True)
        finish(p,(x,y,z))



def understory():
    # Almohadillas de follaje y taludes bajos fuera del claro de paso y de la falda.
    groups=[(-4.75,-6.09,.92,.52),(-5.42,-5.5,.81,.59),(-5.73,-4.48,.93,.67),
            (-5.68,-3.40,.85,.63),(-6.10,-2.46,1.13,.54),(-5.73,-.89,.96,.53),
            (-2.90,-6.78,.60,.46),(4.34,-5.89,.66,.51),(5.20,-4.95,.88,.61),
            (5.30,-3.59,.83,.68),(4.92,-1.68,.79,.54),(-4.68,-7.22,.81,.34)]
    for idx,(x,z,sx,sz) in enumerate(groups):
        p=Piece('SotobosqueDeRaiz_%02d'%(idx+1))
        rc=random.Random(6500+idx)
        for k in range(8):
            a=k*2.399; r=math.sqrt(k/8)
            xx=math.cos(a)*r*sx; zz=math.sin(a)*r*sz
            h=rc.uniform(.08,.19)
            size=rc.uniform(.22,.37)
            if k in (0,3,6):
                elipsoide(p,(xx,.019,zz),(size*1.48,h,size*1.16),rc.choice(('LechoLiquen','Musgo')),semilla=k+idx,relieve=.29,subdiv=2)
            for frond in range(5):
                az=frond*tau/5+rc.uniform(-.35,.35)
                d=Vector((math.cos(az),0,math.sin(az)))
                t=Vector((-d.z,0,d.x));up=Vector((0,1,0))
                start=Vector((xx,.052,zz))
                length=rc.uniform(.22,.42);rise=rc.uniform(.14,.29)
                for leaf in range(6):
                    s=(leaf+.4)/6
                    q=start+d*length*s+up*(rise*math.sin(s*1.65))
                    sign=1 if leaf%2 else -1
                    axis=(d*.51+t*sign*.89+up*rc.uniform(-.10,.64)).normalized()
                    across=Vector((-axis.z,0,axis.x)).normalized()
                    l=length*rc.uniform(.36,.57)*(1-s*.3);w=l*rc.uniform(.28,.42)
                    shape=[q,q+axis*l*.35+across*w,q+axis*l*.68+across*w*.88,
                           q+axis*l+up*.009,q+axis*l*.55-across*w,q+axis*l*.27-across*w*.70,
                           q+axis*l*.42+up*l*.15]
                    p.mesh(shape,[(6,j,(j+1)%6) for j in range(6)],rc.choice(('Musgo','Olivo','Hoja','HiedraVerdal','HiedraNueva')),double=True)
                if frond in (0,2) and k in (0,3,6):
                    cy=rise+.04
                    center=start+d*length+up*cy
                    for petal in range(5):
                        angle=tau*petal/5+az
                        axis=Vector((math.cos(angle),.19,math.sin(angle)))
                        wide=up.cross(axis).normalized()
                        size=rc.uniform(.048,.072)
                        p.mesh([center, center+axis*size*.57+wide*size*.40,
                                center+axis*size,center+axis*size*.67-wide*size*.39],
                               [(0,1,2,3)],'FlorBlanca' if idx%3 else 'Lila',double=True)
                    elipsoide(p,center+up*.008,(.016,.012,.016),'Tejuelo',subdiv=1)
        finish(p,(x,0,z))


flaring_roots()
stair()
glazing()
flowers()
understory()
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
if final:
    blend=HERE/'acceso_biblioteca_v3.blend'
else:
    blend=work/'acceso_biblioteca.blend'
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
if final:
    for m in bpy.data.materials:
        if not m.use_nodes or m.name not in MATERIALS: continue
        socket=m.node_tree.nodes.get('Principled BSDF').inputs['Base Color']
        for link in list(socket.links): m.node_tree.links.remove(link)
        socket.default_value=(*MATERIALS[m.name],1.)
    bpy.ops.export_scene.fbx(filepath=str(HERE/'AccesoBiblioteca_v3.fbx'),object_types={'MESH'},
          mesh_smooth_type='FACE',apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',
          bake_space_transform=True,bake_anim=False)
