"""Modelos y atlas del cilindro de la fuente. Ejecutar con Blender --background --factory-startup --python."""
import bpy
import math
import random
from pathlib import Path
from mathutils import Vector
from math import sin, cos, pi

out = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
# Las piezas se describen en ejes del juego, con el frente hacia -Z.
def coord(x,y,z): return (-x,-z,y)

colors = [
    ('Loza',(.91,.80,.61)), ('Latón',(.84,.57,.27)), ('Patina',(.25,.39,.38)),
    ('Guijarro',(.19,.51,.65)), ('Veta',(.66,.80,.78)), ('Nogal',(.41,.24,.16)),
    ('Cuero',(.43,.15,.14)), ('Papel',(.91,.82,.66))
]
W,H=256,32
rng=random.Random(219)
pixels=[]
for y in range(H):
    for x in range(W):
        idx=x//32; u=(x%32)/31; v=y/31
        grain=rng.uniform(-.035,.035)
        if idx==5: grain+=.08*sin(34*v+1.7*sin(4*u)+.4*sin(13*u))
        if idx==7: grain+=.025*sin(61*v)+.012*sin(95*u)
        if idx in (1,2): grain+=.045*sin(13*u+3*v)*cos(11*v)
        if idx==3: grain+=.05*sin(10*u-8*v)
        for channel in colors[idx][1]:
            value=max(0,min(1,channel*(1+grain)))
            pixels.append(value)
        pixels.append(1)
texture=bpy.data.images.new('PigmentosDelCilindro',width=W,height=H,alpha=True)
texture.pixels.foreach_set(pixels)
texture.filepath_raw=str(out/'PigmentosDelCilindro.png')
texture.file_format='PNG'
texture.save()
material=bpy.data.materials.new('PigmentosDelCilindro')
material.use_nodes=True
node=material.node_tree.nodes.new('ShaderNodeTexImage')
node.image=texture
material.node_tree.links.new(node.outputs['Color'],material.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])

class Piece:
    def __init__(self,name):
        self.name=name
        self.vertices=[]; self.faces=[]; self.swatches=[]
    def ring(self,points):
        start=len(self.vertices)
        self.vertices.extend(points)
        return list(range(start,len(self.vertices)))
    def face(self,indices,ink):
        self.faces.append(indices); self.swatches.append(ink)
    def strip(self,a,b,ink,closed=True):
        for i in range(len(a) if closed else len(a)-1):
            j=(i+1)%len(a)
            self.face((a[i],a[j],b[j],b[i]),ink)
    def pipe(self,points,r,ink,segments=7):
        previous=None
        for i,p in enumerate(points):
            center=Vector(p)
            tangent=(Vector(points[min(i+1,len(points)-1)])-Vector(points[max(0,i-1)])).normalized()
            axis=Vector((0,1,0)) if abs(tangent.y)<.85 else Vector((1,0,0))
            side=tangent.cross(axis).normalized()
            rise=tangent.cross(side).normalized()
            ring=self.ring([tuple(center+r*(side*cos(a*2*pi/segments)+rise*sin(a*2*pi/segments))) for a in range(segments)])
            if previous is None:self.face(ring[::-1],ink)
            else:self.strip(previous,ring,ink)
            previous=ring
        self.face(previous,ink)
    def extrude(self,contour,shift,ink,edge=None):
        a=self.ring(contour)
        b=self.ring([tuple(Vector(p)+Vector(shift)) for p in contour])
        self.face(a[::-1],ink);self.face(b,ink);self.strip(a,b,ink if edge is None else edge)
    def slab(self,w,d,y,h,cut,ink,edge=None):
        x=w/2;z=d/2;r=cut
        outline=[(-x+r,-z),(x-r,-z),(x,-z+r),(x,z-r),(x-r,z),(-x+r,z),(-x,z-r),(-x,-z+r)]
        self.extrude([(a,y,b) for a,b in outline],(0,h,0),ink,edge)
    def finish(self):
        mesh=bpy.data.meshes.new(self.name)
        mesh.from_pydata([coord(*v) for v in self.vertices],[],self.faces)
        mesh.update()
        uv=mesh.uv_layers.new(name='Pigmentos')
        for face,swatch in zip(mesh.polygons,self.swatches):
            normal=face.normal
            hide=max(range(3),key=lambda k:abs(normal[k]))
            axes=[j for j in range(3) if j!=hide]
            values=[mesh.vertices[i].co for i in face.vertices]
            for loop,vert in zip(face.loop_indices,values):
                c=[]
                for axis in axes:
                    lo=min(v[axis] for v in values);hi=max(v[axis] for v in values)
                    c.append((vert[axis]-lo)/max(.00001,hi-lo))
                uv.data[loop].uv=((swatch+.13+.74*c[0])/8,.12+.76*c[1])
        import bmesh
        bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
        mesh.materials.append(material)
        obj=bpy.data.objects.new(self.name,mesh)
        bpy.context.collection.objects.link(obj)
        return obj

# Concha en abanico. Su cubeta cóncava lleva nervaduras y una orilla ondulada.
shell=Piece('Concha')
def lip(t,a):
    scallop=1+.035*cos(8*a)
    return (.205*t*sin(a)*scallop,.010+.065*t*t+.009*t*cos(8*a),.095-.27*t*cos(a)*scallop)
rows=[]
for t in (.035,.27,.58,.82,1):
    row=shell.ring([lip(t,a*pi/22) for a in range(-9,10)])
    if rows:shell.strip(rows[-1],row,0,False)
    rows.append(row)
perimeter=[row[0] for row in rows]+rows[-1][1:]+[row[-1] for row in reversed(rows[:-1])]+list(reversed(rows[0][1:-1]))
outer=shell.ring([(shell.vertices[i][0],shell.vertices[i][1]-.022,shell.vertices[i][2]) for i in perimeter])
shell.strip(perimeter,outer,1)
center=shell.ring([(0,-.007,.008)])[0]
for i,j in zip(outer,outer[1:]+outer[:1]):shell.face((center,j,i),0)
for a in (-1.04,-.72,-.36,0,.36,.72,1.04):
    shell.pipe([tuple(Vector(lip(t,a))+Vector((0,.004,0))) for t in (.20,.38,.57,.78,.97)],.006,1)
shell.finish()

stone=Piece('Guijarro')
rings=[]
for layer,(y,r,dx) in enumerate(((-.062,.41,.007),(-.031,.86,-.004),(.013,1,0),(.055,.65,.009),(.069,.18,.012))):
    ring=stone.ring([(dx+.100*r*cos(2*pi*i/11+.10*layer)*(1+.06*sin(2*i)),y+.003*r*sin(3*i),.067*r*sin(2*pi*i/11+.10*layer)) for i in range(11)])
    if rings:stone.strip(rings[-1],ring,3)
    rings.append(ring)
stone.face(rings[0][::-1],3);stone.face(rings[-1],3)
stone.pipe([(-.077,.033,-.024),(-.05,.048,-.034),(-.017,.06,-.031),(.009,.064,-.025),(.045,.055,-.021),(.069,.041,-.019)],.004,4)
stone.finish()

cylinder=Piece('Cilindro')
def drum(xyz,x1,x2,profile,ink):
    x,y,z=xyz;previous=None
    for f,r in profile:
        ring=cylinder.ring([(x+x1+(x2-x1)*f,y+r*cos(2*pi*i/24),z+r*sin(2*pi*i/24)) for i in range(24)])
        if previous is None:cylinder.face(ring[::-1],ink)
        else:cylinder.strip(previous,ring,ink)
        previous=ring
    cylinder.face(previous,ink)
drum((0,0,0),-.25,.25,[(0,.088),(.05,.117),(.13,.128),(.87,.128),(.95,.117),(1,.088)],2)
for x in (-.214,-.17,.17,.214):
    drum((0,0,0),x-.012,x+.012,[(0,.125),(.22,.135),(.78,.135),(1,.125)],1)
# Grabado en relieve en una placa sobredorada con tres gotas, la central más alta.
plaque=[(-.161,-.045,-.129),(-.145,-.063,-.129),(.145,-.063,-.129),(.161,-.045,-.129),(.161,.046,-.129),(.143,.064,-.129),(-.143,.064,-.129),(-.161,.046,-.129)]
cylinder.extrude(plaque,(0,0,-.009),1)
drop=[(0,.035),(.010,.013),(.018,-.003),(.015,-.017),(0,-.024),(-.015,-.017),(-.018,-.003),(-.01,.013)]
for x,y in ((-.072,-.007),(0,.013),(.072,-.007)):
    cylinder.extrude([(x+a,y+b,-.139) for a,b in drop],(0,0,-.007),2)
drum((0,0,0),.24,.30,[(0,.038),(1,.033)],1)
cylinder.pipe([(.295,0,0),(.302,.034,-.048),(.30,.102,-.069)],.017,1)
drum((0,.102,-.069),.292,.394,[(0,.02),(.12,.032),(.80,.04),(1,.024)],5)
for x in (-.178,.178):
    cylinder.extrude([(x,-.183,-.088),(x,-.183,.085),(x,.027,.060),(x,.027,-.051)],(.022,0,0),1)
cylinder.finish()

tray=Piece('Bandeja')
tray.slab(.58,.37,-.011,.044,.035,5)
for x in (-.27,.27):
    tray.extrude([(x,.032,-.15),(x,.032,.145),(x,.073,.145),(x,.073,-.15)],(.017,0,0),5)
tray.pipe([(-.086,.036,-.175),(-.086,.046,-.208),(-.074,.055,-.226),(.074,.055,-.226),(.086,.046,-.208),(.086,.036,-.175)],.014,1)
tray.finish()

book=Piece('Legajo')
book.slab(.385,.238,-.013,.019,.018,6)
book.slab(.370,.224,.007,.031,.014,7)
book.slab(.389,.242,.038,.015,.018,6)
# Esquinas de latón, etiqueta de papel y costura de las hojas visibles por el canto.
book.extrude([(-.13,.054,-.051),(.101,.054,-.051),(.13,.054,-.031),(.13,.054,.036),(.104,.054,.052),(-.13,.054,.052)],(0,.003,0),7)
for i in range(3):
    book.pipe([(-.089,.058,-.024+i*.023),(.077-i*.016,.058,-.024+i*.023)],.0025,5,4)
for x in (-.172,.172):
    book.extrude([(x-.013,.054,-.09),(x+.013,.054,-.09),(x+.013,.054,.09),(x-.013,.054,.09)],(0,.003,0),1)
book.finish()

# Orígenes locales compartidos con Unity. Se separan en la lámina fuente para edición.
for name,pos in {'Concha':(-.68,0,0),'Guijarro':(-.28,0,0),'Cilindro':(.14,0,.183),'Bandeja':(.84,0,0),'Legajo':(.84,0,.09)}.items():
    bpy.data.objects[name].location=pos
texture.filepath='//PigmentosDelCilindro.png'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'EcoDeLaFuente.blend'))
bpy.ops.export_scene.fbx(filepath=str(out/'EcoDeLaFuente.fbx'),object_types={'MESH'},mesh_smooth_type='FACE',
                         apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',bake_space_transform=True,
                         use_mesh_modifiers=False,bake_anim=False,path_mode='RELATIVE')
