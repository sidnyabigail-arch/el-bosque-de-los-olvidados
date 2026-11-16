"""Reconstruye únicamente el árbol central, conservando el santuario de v1.

Ejecutar con Blender MCP sobre el archivo original. Guarda otra versión y un
asset independiente. La integridad del resto de la escena se comprueba por hash.
"""
import bpy
import math
import random
import json
import hashlib
import struct
from array import array
from pathlib import Path
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree

OUT=Path('/home/usuario/Projects/Game/Art/CorazonBlanco/arbol-frondoso-v3')
OUT.mkdir(parents=True,exist_ok=True)
R=random.Random(15112026)
MAIN=bpy.data.scenes['CorazonBlanco_Concepto_v1']
bpy.context.window.scene=MAIN
ORIGIN=Vector((0,6.65,.88))
OLD_NAMES={'Arbol_y_raices','Copa_hojas_individuales','Copa_racimos_principales','Faroles_cristales_y_runas'}


def fingerprint(obj):
    h=hashlib.sha256()
    h.update(str((obj.name,obj.type,tuple(v for row in obj.matrix_world for v in row),obj.hide_render)).encode())
    if obj.type=='MESH':
        for items,attr,code,n in [(obj.data.vertices,'co','f',3),(obj.data.loops,'vertex_index','i',1),
                                 (obj.data.polygons,'loop_total','i',1),(obj.data.polygons,'material_index','i',1)]:
            values=array(code,[0])*(len(items)*n);items.foreach_get(attr,values);h.update(values.tobytes())
        h.update(str([m.name if m else None for m in obj.data.materials]).encode())
    elif obj.type=='CAMERA':
        h.update(str((obj.data.type,obj.data.lens,obj.data.ortho_scale,obj.data.clip_start,obj.data.clip_end)).encode())
    elif obj.type=='LIGHT':h.update(str((obj.data.type,obj.data.energy,tuple(obj.data.color))).encode())
    return h.hexdigest()


BEFORE={o.name:fingerprint(o) for o in MAIN.objects if o.name not in OLD_NAMES}
camera_before=fingerprint(MAIN.camera)
world_before=MAIN.world.name


def geometry_signature(obj,faces):
    h=hashlib.sha256()
    for p in faces:
        h.update(struct.pack('<ii?',len(p.vertices),p.material_index,p.use_smooth))
        for i in p.vertices:h.update(struct.pack('<fff',*obj.data.vertices[i].co))
    return h.hexdigest()


def retain_faces(obj,faces):
    faces=list(faces);old=obj.data
    used=sorted({i for p in faces for i in p.vertices});mapping={i:j for j,i in enumerate(used)}
    verts=[tuple(old.vertices[i].co) for i in used]
    polygons=[tuple(mapping[i] for i in p.vertices) for p in faces]
    mats=[p.material_index for p in faces];smooth=[p.use_smooth for p in faces]
    mesh=bpy.data.meshes.new(old.name+'_Solo_geometria_preservada')
    mesh.from_pydata(verts,[],polygons)
    for m in old.materials:mesh.materials.append(m)
    for p,mi,sm in zip(mesh.polygons,mats,smooth):p.material_index=mi;p.use_smooth=sm
    mesh.update();obj.data=mesh


# El portal de entrada comparte mesh con el tronco antiguo: se conserva intacto.
old_wood=MAIN.objects['Arbol_y_raices']
portal_faces=[p for p in old_wood.data.polygons if max(old_wood.data.vertices[i].co.y for i in p.vertices)<-3]
portal_hash=geometry_signature(old_wood,portal_faces)
retain_faces(old_wood,portal_faces)
assert geometry_signature(old_wood,old_wood.data.polygons)==portal_hash

# Las vetas antiguas también comparten mesh con faroles y runas del escenario.
old_glow=MAIN.objects['Faroles_cristales_y_runas'];mesh=old_glow.data
parents=list(range(len(mesh.vertices)))
def find(a):
    while parents[a]!=a:parents[a]=parents[parents[a]];a=parents[a]
    return a
for edge in mesh.edges:
    a,b=(find(i) for i in edge.vertices)
    if a!=b:parents[a]=b
groups={}
for v in mesh.vertices:groups.setdefault(find(v.index),[]).append(v.co)
removed_groups={g for g,points in groups.items() if max(p.z for p in points)>6 and min(p.y for p in points)>4.3 and max(abs(p.x) for p in points)<2.1}
keep=[p for p in mesh.polygons if find(p.vertices[0]) not in removed_groups]
glow_hash=geometry_signature(old_glow,keep)
retain_faces(old_glow,keep)
assert geometry_signature(old_glow,old_glow.data.polygons)==glow_hash
for name in ['Copa_hojas_individuales','Copa_racimos_principales']:
    bpy.data.objects.remove(MAIN.objects[name],do_unlink=True)

COL=bpy.data.collections.new('AR_Arbol_Central_Detallado_v3')
bpy.data.collections['03_Arbol_blanco_y_raices'].children.link(COL)
COL.instance_offset=ORIGIN
ROOT=bpy.data.objects.new('AR_Origen_y_control',None);COL.objects.link(ROOT);ROOT.location=ORIGIN
ROOT.empty_display_type='PLAIN_AXES';ROOT.empty_display_size=1


def mat(name,color,rough=.7,emission=0):
    m=bpy.data.materials.new('AR_'+name);m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=rough
    if emission:p.inputs['Emission Color'].default_value=(*color,1);p.inputs['Emission Strength'].default_value=emission
    return m


WOOD=mat('Marfil_corteza_viva',(.73,.64,.53))
RIDGE=mat('Relieves_marfil',(.78,.70,.60))
SHADOW=mat('Hendiduras_calidas',(.51,.43,.35))
GOLD=mat('Savia_dorada',(.97,.52,.12),rough=.35,emission=2.4)
GOLD_DARK=mat('Bordes_savia_ocre',(.43,.23,.065),rough=.5)
LEAF_COLORS=[(.84,.77,.66),(.94,.87,.75),(.72,.65,.69),(.82,.62,.68),
             (.60,.39,.51),(.95,.84,.78),(.70,.70,.76),(.88,.78,.81),(.94,.91,.82),(.61,.56,.64)]
LEAVES=[mat('Hojas_%02d'%i,c,rough=.78) for i,c in enumerate(LEAF_COLORS)]
FLOWER=[mat('Petalos_%d'%i,c) for i,c in enumerate([(.96,.89,.77),(.90,.76,.79),(.86,.80,.88)])]
POLLEN=mat('Polen_dorado',(.91,.61,.19),rough=.55)

# Los materiales anteriores de la escena se dejan intactos.
nodes=WOOD.node_tree.nodes;links=WOOD.node_tree.links
geo=nodes.new('ShaderNodeNewGeometry')
mapping=nodes.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.inputs[1].default_value=(2.4,2.4,.32)
links.new(geo.outputs['Position'],mapping.inputs[0])
noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=3.2;noise.inputs['Detail'].default_value=4
links.new(mapping.outputs['Vector'],noise.inputs['Vector'])
ramp=nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position=.19;ramp.color_ramp.elements[0].color=(.56,.50,.43,1)
ramp.color_ramp.elements[1].position=.81;ramp.color_ramp.elements[1].color=(.93,.85,.75,1)
links.new(noise.outputs['Fac'],ramp.inputs['Fac']);links.new(ramp.outputs['Color'],nodes.get('Principled BSDF').inputs['Base Color'])
bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.27;bump.inputs['Distance'].default_value=.07
links.new(noise.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],nodes.get('Principled BSDF').inputs['Normal'])
fine=nodes.new('ShaderNodeTexNoise');fine.inputs['Scale'].default_value=28;fine.inputs['Detail'].default_value=2
links.new(mapping.outputs['Vector'],fine.inputs['Vector'])
fine_bump=nodes.new('ShaderNodeBump');fine_bump.inputs['Strength'].default_value=.17;fine_bump.inputs['Distance'].default_value=.018
links.new(fine.outputs['Fac'],fine_bump.inputs['Height']);links.new(bump.outputs['Normal'],fine_bump.inputs['Normal'])
links.new(fine_bump.outputs['Normal'],nodes.get('Principled BSDF').inputs['Normal'])
for m in LEAVES:
    ns=m.node_tree.nodes;ls=m.node_tree.links
    p=ns.get('Principled BSDF');trans=ns.new('ShaderNodeBsdfTranslucent');trans.inputs['Color'].default_value=m.diffuse_color
    mix=ns.new('ShaderNodeMixShader');mix.inputs[0].default_value=.12
    ls.new(p.outputs['BSDF'],mix.inputs[1]);ls.new(trans.outputs[0],mix.inputs[2]);ls.new(mix.outputs[0],ns.get('Material Output').inputs['Surface'])


def spline(points,steps=12):
    p=[Vector(x) for x in points];out=[]
    for i in range(len(p)-1):
        a,b,c,d=p[max(i-1,0)],p[i],p[i+1],p[min(i+2,len(p)-1)]
        for j in range(steps):
            t=j/steps
            out.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    out.append(p[-1]);return out


class Mesh:
    def __init__(self,name,materials):self.name=name;self.materials=materials;self.v=[];self.f=[];self.mi=[]
    def geometry(self,vertices,faces,material=0):
        n=len(self.v);self.v.extend(tuple(v) for v in vertices);self.f.extend(tuple(n+i for i in face) for face in faces);self.mi.extend([material]*len(faces))
    def tube(self,points,radii,material=0,sides=12,flutes=0):
        pts=[Vector(p) for p in points];verts=[];faces=[];prev=Vector((1,0,0))
        for i,p in enumerate(pts):
            tangent=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
            u=prev-tangent*prev.dot(tangent)
            if u.length<.01:u=Vector((0,1,0))-tangent*tangent.y
            u.normalize();v=tangent.cross(u).normalized();prev=u
            t=i/max(1,len(pts)-1)
            for j in range(sides):
                a=2*math.pi*j/sides
                r=radii[i]*(1+flutes*(.65*math.sin(7*a+t*.9)+.35*math.sin(11*a-t*.5)))
                verts.append(p+(math.cos(a)*u+math.sin(a)*v)*r)
        for i in range(len(pts)-1):
            for j in range(sides):faces.append((i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j))
        faces.extend([tuple(reversed(range(sides))),tuple((len(pts)-1)*sides+j for j in range(sides))])
        self.geometry(verts,faces,material)
    def branch(self,controls,r0,r1,material=0,sides=12,steps=10,flutes=.05):
        pts=spline(controls,steps)
        radii=[r1+(r0-r1)*(1-i/(len(pts)-1))**1.25 for i in range(len(pts))]
        self.tube(pts,radii,material,sides,flutes);return pts,radii
    def leaf(self,p,q,length,width,material):
        verts=[(-length/2,0,0)];faces=[]
        for t in [.18,.38,.62,.83]:
            x=(t-.5)*length;w=math.sin(math.pi*t)**.8*width*.5
            z=math.sin(math.pi*t)*length*.11
            verts.extend([(x,-w,z-width*.10),(x,0,z+width*.05),(x,w,z-width*.10)])
        verts.append((length/2,0,length*.025))
        faces.extend([(0,2,1),(0,3,2)])
        for j in range(3):
            a=1+3*j;b=a+3
            faces.extend([(a,a+1,b+1,b),(a+1,a+2,b+2,b+1)])
        faces.extend([(10,11,13),(11,12,13)])
        pos=Vector(p);self.geometry([q@Vector(v)+pos for v in verts],[tuple(reversed(f)) for f in faces],material)
    def finish(self,smooth=False):
        if not self.v:return None
        mesh=bpy.data.meshes.new(self.name+'_Mesh');mesh.from_pydata(self.v,[],self.f);mesh.update()
        for m in self.materials:mesh.materials.append(m)
        for p,mi in zip(mesh.polygons,self.mi):p.material_index=mi;p.use_smooth=smooth
        ob=bpy.data.objects.new(self.name,mesh);COL.objects.link(ob);ob.parent=ROOT
        return ob


wood=Mesh('AR_Tronco_ramas_y_raices',[WOOD])
twigs=Mesh('AR_Ramificacion_fina',[WOOD])
ridges=Mesh('AR_Relieves_longitudinales',[RIDGE,SHADOW])
gold=Mesh('AR_Fisuras_savia',[GOLD,GOLD_DARK])
PRIMARY=[];CLUSTERS=[];ROOT_PATHS=[]

# Tronco sinuoso con contrafuertes, sin los seis cilindros de la versión anterior.
trunk_controls=[(0,0,-.25),(-.38,.06,1.2),(-1.10,.24,3.1),(-.45,.35,4.8),(.60,.44,6.5),(1.0,.65,8.1)]
trunk=spline(trunk_controls,17)
trunk_r=[]
for i,p in enumerate(trunk):
    t=i/(len(trunk)-1)
    trunk_r.append(1.96*(1-t)**1.7+.43)
wood.tube(trunk,trunk_r,sides=64,flutes=.13)

# La guía principal continúa hasta la copa; no debe acabar en un muñón plano.
leader=spline([trunk[-1],(.65,1.0,9.6),(.05,1.65,11.2),(.3,2.2,12.8)],15)
leader_r=[.018+(.43-.018)*(1-i/(len(leader)-1))**1.1 for i in range(len(leader))]
wood.tube(leader,leader_r,sides=24,flutes=.10)

# Costillas gruesas de crecimiento: recorren el árbol en espiral y se funden
# con el cuerpo antes de remallar. Evitan un tronco de tubo liso.
for j in range(7):
    points=[];radii=[]
    for i in range(len(trunk)):
        t=i/(len(trunk)-1)
        a=2*math.pi*j/7+1.40*t+.15*math.sin(t*7+j*.8)
        p=trunk[i]+Vector((math.cos(a),math.sin(a),0))*trunk_r[i]*1.02
        points.append(p)
        taper=min(1,(1-t)*12)
        radii.append(max(.008,(.15+.40*(1-t)**.7)*(.72+.28*math.sin(math.pi*t))*taper))
    wood.tube(points,radii,sides=18,flutes=.11)

branch_specs=[
    ([(-.8,.15,3.5),(-2.1,-.20,4.9),(-2.8,-.8,6.2),(-4.8,-.4,6.8),(-6.8,.2,7.9),(-8.7,.8,9.0)],.74,.045),
    ([(-.9,.35,5.0),(-1.8,1,6.7),(-3.6,1.4,7.8),(-3.1,2,9.5),(-5.7,2.3,11.0)],.64,.035),
    ([(.2,.4,4.0),(1.5,-.2,4.8),(2.2,-.5,6.0),(4.4,.3,6.4),(5.5,1.1,7.6),(8.3,1.6,9.2)],.76,.045),
    ([(.1,.4,5.5),(2.4,.1,6.9),(3.0,.6,8.6),(1.5,1.5,9.5),(3.8,2.4,11.7)],.64,.035),
    ([(.6,.45,6.4),(-1,.95,8.4),(-.5,1.2,10),(1.1,1.5,11.2),(.3,2.2,12.8)],.59,.03),
    ([(.05,.65,4.0),(.4,2.5,5.6),(2.6,4.0,7.8),(4.6,4.8,9.5)],.59,.035),
    ([(-.3,-.1,3.4),(-1.8,-.8,4.4),(-2.5,-1.6,5.3),(-4,-2.1,5.7),(-5.5,-1.7,7.1)],.50,.03),
    ([(.2,.6,5.1),(-1.6,2.7,6.4),(-3.4,3.8,8.2),(-4.6,4.6,10.1)],.55,.035),
]
for index,(controls,r0,r1) in enumerate(branch_specs):
    pts,radii=wood.branch(controls,r0,r1,sides=32,steps=15,flutes=.085)
    PRIMARY.append((pts,radii))
    for j in range(8):
        u=.45+j*.069;pos=pts[min(len(pts)-1,int(u*(len(pts)-1)))].copy()
        tangent=(pts[min(len(pts)-1,int(u*(len(pts)-1))+1)]-pts[max(0,int(u*(len(pts)-1))-1)]).normalized()
        side=Vector((-tangent.y,tangent.x,R.uniform(.15,.5))).normalized()*(-1 if j%2 else 1)
        side.z=abs(side.z)+.25;side.normalize()
        extent=R.uniform(1.25,2.15)
        end=pos+side*extent+Vector((0,0,R.uniform(.3,.9)))
        mid=pos.lerp(end,.5)+Vector((0,0,.25))
        spts,sr=twigs.branch([pos,mid,end],R.uniform(.10,.19),.014,sides=10,steps=8)
        CLUSTERS.append((end.copy(),R.uniform(.65,.95),index))
        for k in range(3):
            p=spts[int((.45+k*.19)*(len(spts)-1))]
            sign=1 if k%2 else -1
            offset=Vector((side.y*sign,-side.x*sign,R.uniform(.18,.65))).normalized()*R.uniform(.65,1.25)
            tip=p+offset
            twigs.branch([p,p+offset*.55+Vector((0,0,.16)),tip],.055,.006,sides=7,steps=5,flutes=0)
            CLUSTERS.append((tip.copy(),R.uniform(.48,.75),index))

# Ramillas adicionales unen las masas altas de follaje en una copa amplia.
for x,y,z in [(-6,.3,10.6),(-4,-.2,11.4),(-2,-.4,11.8),(0,0,12.2),(2,.1,12.0),(4,.4,11.5),(6,1,10.8),
              (-4,2.7,11.5),(-2,3,12.0),(0,3.2,12.4),(2,3.2,12.2),(4,3,11.4)]:
    center=Vector((x,y,z))
    near=min((p for pts,_ in PRIMARY for p in pts[::5]),key=lambda p:(p-center).length)
    twigs.branch([near,near.lerp(center,.5)+Vector((0,0,.25)),center],.075,.008,sides=8,steps=7)
    CLUSTERS.append((center,1.15,R.randrange(8)))

# La copa se ensancha y sus masas se enlazan en tres alturas solapadas.
# Se conserva la ramificación de v2 y se añaden apoyos a cada masa nueva.
CLUSTERS=[(c,r*1.22,index) for c,r,index in CLUSTERS]
canopy_random=random.Random(532026)
for number,rx,ry,z,r0 in [(24,8.45,4.35,9.55,1.40),(24,6.65,3.75,11.40,1.55),(16,3.85,2.65,12.65,1.48)]:
    for j in range(number):
        a=2*math.pi*j/number+canopy_random.uniform(-.075,.075)
        center=Vector((rx*math.cos(a)+canopy_random.uniform(-.30,.30),
                       1.0+ry*math.sin(a)+canopy_random.uniform(-.25,.25),
                       z+.45*math.sin(a*3+.8)+canopy_random.uniform(-.25,.25)))
        near=min((p for pts,_ in PRIMARY for p in pts[::4]),key=lambda p:(p-center).length)
        twigs.branch([near,near.lerp(center,.5)+Vector((0,0,.45)),center],.115,.014,sides=10,steps=10)
        CLUSTERS.append((center,r0*canopy_random.uniform(.88,1.12),j%8))
for x,y,z in [(-3,0,10.5),(-1,0,10.9),(1,.2,11.0),(3,.4,10.6),(-2,1.7,12.4),(0,1.5,13.1),(2,1.6,12.7)]:
    center=Vector((x,y,z))
    near=min((p for pts,_ in PRIMARY for p in pts[::4]),key=lambda p:(p-center).length)
    twigs.branch([near,near.lerp(center,.6)+Vector((0,0,.3)),center],.12,.012,sides=10,steps=10)
    CLUSTERS.append((center,1.55,4))

# Contrafuertes anchos, nacidos arriba del tronco, y raíces serpenteantes.
# Secciones ovales con flautas: evita la silueta de radios finos y uniformes.
def root_loft(controls,width,seed,steps=18):
    pts=spline(controls,steps);verts=[];faces=[];widths=[];frames=[]
    sides=28
    for i,p in enumerate(pts):
        t=i/(len(pts)-1)
        tangent=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        side=Vector((0,0,1)).cross(tangent)
        if side.length<.05:side=Vector((1,0,0))
        side.normalize();normal=tangent.cross(side).normalized()
        twist=.22*math.sin(t*8+seed)
        side2=side*math.cos(twist)+normal*math.sin(twist)
        normal2=normal*math.cos(twist)-side*math.sin(twist)
        w=.055+(width-.055)*(1-t)**.72
        h=w*(.68+.10*math.sin(t*7+seed))
        widths.append(w);frames.append((side2,normal2,h))
        for j in range(sides):
            a=2*math.pi*j/sides
            flute=1+.10*math.sin(5*a+t*1.4)+.045*math.sin(9*a-t*.8)
            verts.append(p+(side2*math.cos(a)*w+normal2*math.sin(a)*h)*flute)
    for i in range(len(pts)-1):
        for j in range(sides):faces.append((i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j))
    faces.extend([tuple(reversed(range(sides))),tuple((len(pts)-1)*sides+j for j in range(sides))])
    wood.geometry(verts,faces)
    ROOT_PATHS.append((pts,widths,frames))
    return pts,widths,frames

root_specs=[
    ([(-1.4,-.25,3.7),(-2,-.7,2.8),(-2.9,-1.3,1.55),(-4,-2.5,1.05),(-5.5,-4,.55),(-5.9,-6.5,-.12)],1.20),
    ([(.7,-.20,3.1),(1.7,-.8,2.1),(3.1,-1.7,1.35),(4.3,-3,1.05),(3.7,-4.5,.45),(4.8,-6.3,-.12)],1.28),
    ([(-.9,.4,3.3),(-2.3,.6,2.1),(-4.2,.05,1.35),(-5.5,-1.0,.95),(-7.8,-.65,-.70)],1.34),
    ([(.45,.4,3.3),(2.0,.45,2.3),(3.9,.9,1.4),(5.4,.1,.85),(7.7,-1.1,-.70)],1.40),
    ([(-.7,.9,2.9),(-2.3,2.1,1.9),(-3.7,3.5,1.2),(-5.1,4.2,.50),(-6.5,5.7,-.70)],1.14),
    ([(.5,.9,2.7),(2.3,2.1,1.9),(4.2,3.1,1.1),(5.5,4.6,.45),(7.1,4.2,-.70)],1.20),
    ([(0,1.1,2.5),(-.5,3,1.3),(1.1,4.6,.75),(1.0,6.5,.05),(2.5,8,-.72)],1.05),
    ([(-.85,-.9,2.2),(-1.85,-1.9,1.35),(-2.8,-3.4,.75),(-2.6,-4.6,.35),(-3.6,-6.1,-.12)],.86),
]
root_random=random.Random(7132026)
for j,(controls,width) in enumerate(root_specs):
    pts,widths,frames=root_loft(controls,width,j)
    # Una cresta de madera recorre cada raíz y se funde con el contrafuerte.
    crest=[];sizes=[]
    for i in range(3,len(pts)-3):
        t=i/(len(pts)-1);side,normal,h=frames[i]
        crest.append(pts[i]+normal*h*.84+side*math.sin(t*8+j)*widths[i]*.25)
        sizes.append(.018+widths[i]*.24)
    wood.tube(crest,sizes,sides=12,flutes=.10)
    # Bifurcaciones con curvas propias; mantienen la jerarquía de grosores.
    pos=pts[int(len(pts)*(.53 if j%2 else .65))]
    direction=Vector((pos.x,pos.y,0)).normalized()
    sign=-1 if j%2 else 1
    sideways=Vector((-direction.y,direction.x,0))*sign
    end=pos+direction*root_random.uniform(2,3)+sideways*root_random.uniform(1.1,2)
    end.z=-.12 if math.hypot(end.x,end.y+5.65)<5.7 else -.72
    bend=pos.lerp(end,.48)+sideways*.45+Vector((0,0,.20))
    root_loft([pos,bend,end],.36 if j%2 else .46,j+20,14)

# Raíces menores entre las grandes; no forman una estrella regular.
for j,controls in enumerate([
    [(-1.3,-.2,1.0),(-3.3,-.15,.65),(-4.9,1.3,.25),(-7.1,2.4,-.7)],
    [(1.1,-.6,1.1),(2.5,-1.6,.65),(3.1,-3.6,.35),(2.8,-5.8,-.12)],
    [(-.6,1.3,1.4),(-1.2,3.5,.9),(-3,5.5,.35),(-3.3,7.7,-.72)],
    [(1.2,.8,1.2),(3.2,1.6,.85),(5.3,1.9,.25),(7.9,2.7,-.72)],
]):root_loft(controls,.58,j+40)

body=wood.finish(smooth=True)
bpy.context.view_layer.update()
for ob in bpy.context.selected_objects:ob.select_set(False)
body.select_set(True);bpy.context.view_layer.objects.active=body
remesh=body.modifiers.new('Union_organica','REMESH');remesh.mode='VOXEL';remesh.voxel_size=.065;remesh.use_smooth_shade=True
bpy.ops.object.modifier_apply(modifier=remesh.name)
smooth=body.modifiers.new('Suavizado_uniones','SMOOTH');smooth.factor=.62;smooth.iterations=3
bpy.ops.object.modifier_apply(modifier=smooth.name)

# Hueco basal: deja espacio a la figura del Conservador que ya existía.
bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,location=ORIGIN+Vector((0,-1.45,.85)))
cutter=bpy.context.object;cutter.name='AR_Cortador_temporal';cutter.scale=(.95,1.50,1.62)
for v in cutter.data.vertices:
    v.co.x+=.09*math.sin(v.co.z*5+.4)+.035*math.sin(v.co.y*8)
    v.co.z+=.045*math.sin(v.co.x*7+v.co.y*3)
bpy.context.view_layer.objects.active=body;body.select_set(True)
boolean=body.modifiers.new('Oquedad_basal','BOOLEAN');boolean.operation='DIFFERENCE';boolean.solver='EXACT';boolean.object=cutter
bpy.ops.object.modifier_apply(modifier=boolean.name)
bpy.data.objects.remove(cutter,do_unlink=True)
sub=body.modifiers.new('Superficie_escultorica','SUBSURF');sub.levels=1;sub.render_levels=1
bpy.context.view_layer.update()
bvh=BVHTree.FromObject(body,bpy.context.evaluated_depsgraph_get())
def on_bark(point,offset=.006):
    hit,normal,face,distance=bvh.find_nearest(Vector(point))
    return hit+normal*offset if hit is not None else Vector(point)

def bark_segments(points,radii):
    """No unir saltos de la proyección ni cruzar huecos entre bifurcaciones."""
    chunk=[];sizes=[]
    for p,r in zip(points,radii):
        if chunk:
            previous=chunk[-1]
            separated=(p-previous).length>.34
            if not separated:
                for u in [.25,.5,.75]:
                    hit,normal,face,dist=bvh.find_nearest(previous.lerp(p,u))
                    if hit is None or dist>.035:
                        separated=True;break
            if separated:
                if len(chunk)>2:yield chunk,sizes
                chunk=[];sizes=[]
        chunk.append(p);sizes.append(r)
    if len(chunk)>2:yield chunk,sizes

def bark_tube(mesh,points,radii,material=0,sides=7):
    for pts,rr in bark_segments(points,radii):mesh.tube(pts,rr,material,sides=sides)

def sap_ribbon(points,widths):
    # Savia plana, encajada en la corteza, en lugar de varillas luminosas.
    for pts,rr in bark_segments(points,widths):
        verts=[];faces=[]
        for i,(p,w) in enumerate(zip(pts,rr)):
            hit,n,face,dist=bvh.find_nearest(p)
            tangent=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
            side=n.cross(tangent).normalized()
            verts.extend([p-side*w,p+n*.004,p+side*w])
        for i in range(len(pts)-1):
            a=i*3;b=a+3
            faces.extend([(a,b,b+1,a+1),(a+1,b+1,b+2,a+2)])
        gold.geometry(verts,faces)

# Relieves siguen el crecimiento de tronco y ramas, con cambios de espesor.
for j in range(38):
    a=2*math.pi*j/38+R.uniform(-.035,.035);points=[];rr=[]
    for i in range(4,len(trunk)-4):
        t=i/(len(trunk)-1);p=trunk[i]
        angle=a+t*.38+.05*math.sin(t*9+j)
        radius=trunk_r[i]*(1+.10*math.sin(7*angle+t*.9))
        pp=p+Vector((math.cos(angle)*radius,math.sin(angle)*radius,0))
        # Mantener libre la abertura frontal del tronco.
        if pp.y<-.65 and abs(pp.x)<1.05 and pp.z<2.4:continue
        points.append(on_bark(pp));rr.append(R.uniform(.024,.044)*(1-.35*t))
    if len(points)>3:bark_tube(ridges,points,rr,j%2,sides=7)
for branch_index,(pts,radii) in enumerate(PRIMARY):
    for j in range(5):
        a=2*math.pi*j/5+.3;line=[];sizes=[]
        for i in range(4,len(pts)-4):
            tangent=(pts[i+1]-pts[i-1]).normalized();u=tangent.cross(Vector((0,1,0)))
            if u.length<.05:u=tangent.cross(Vector((1,0,0)))
            u.normalize();v=tangent.cross(u).normalized()
            line.append(on_bark(pts[i]+(u*math.cos(a)+v*math.sin(a))*radii[i]*1.01))
            sizes.append(.012+.012*(1-i/len(pts)))
        bark_tube(ridges,line,sizes,(j+branch_index)%2,sides=6)

# Savia y finas grietas luminosas sobre las caras visibles del árbol.
for root_index,(pts,widths,frames) in enumerate(ROOT_PATHS):
    for side_offset in [-.4,.1,.48]:
        line=[];sizes=[]
        for i in range(4,len(pts)-5):
            t=i/(len(pts)-1);side,normal,h=frames[i]
            point=pts[i]+normal*h+side*(side_offset+.07*math.sin(t*11+root_index))*widths[i]
            line.append(on_bark(point,.006));sizes.append(.012+widths[i]*.034)
        bark_tube(ridges,line,sizes,root_index%2,sides=7)
    if root_index in [0,2,4,6]:
        line=[on_bark(pts[i]+frames[i][1]*frames[i][2],.012) for i in range(7,len(pts)-10)]
        sap_ribbon(line,[.003+.017*math.sin(math.pi*i/(len(line)-1)) for i in range(len(line))])
for j,a in enumerate([-2.8,-2.15,-1.15,-.5,.25,1.3]):
    points=[]
    for i in range(12,len(trunk)-9):
        t=i/(len(trunk)-1);angle=a+.22*t+.045*math.sin(t*24+j)
        radius=trunk_r[i]*(1+.10*math.sin(7*angle+t*.9))+.04
        p=trunk[i]+Vector((radius*math.cos(angle),radius*math.sin(angle),0))
        if p.y<-.5 and abs(p.x)<1.0 and p.z<2.4:continue
        points.append(on_bark(p,.012))
    if len(points)>2:
        widths=[.004+.026*math.sin(math.pi*k/(len(points)-1))**.7*(.65+.35*math.sin(k*.91)**2) for k in range(len(points))]
        sap_ribbon(points,widths)
for index in [0,2,3,4]:
    pts,radii=PRIMARY[index];line=[]
    for i in range(int(len(pts)*.12),int(len(pts)*.82)):
        tangent=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        front=Vector((0,-1,0))-tangent*tangent.dot(Vector((0,-1,0)));front.normalize()
        line.append(on_bark(pts[i]+front*(radii[i]+.025),.012))
    sap_ribbon(line,[.004+.016*math.sin(math.pi*k/(len(line)-1)) for k in range(len(line))])

# Ramillas terminales y hojas reales: no hay esferas opacas formando la copa.
leaf_meshes=[Mesh('AR_Hojas_Capa_%d'%(i+1),LEAVES) for i in range(3)]
petals=Mesh('AR_Floracion_delicada',FLOWER+[POLLEN])
leaf_count=0;flower_count=0
for ci,(center,radius,branch_index) in enumerate(CLUSTERS):
    count=int(680*max(1,radius/1.15)**1.7)
    palette=R.choice([[0,1,5,8],[1,2,6,8],[2,3,5,7],[0,3,7,8]])
    batch=leaf_meshes[ci%3]
    for k in range(count):
        phi=R.uniform(0,2*math.pi);u=R.uniform(-1,1);rad=R.random()**(1/3);ring=math.sqrt(1-u*u)
        p=center+Vector((math.cos(phi)*ring*radius*rad,math.sin(phi)*ring*radius*rad*.78,u*radius*rad*.52))
        n=Vector((math.cos(phi)*.40,math.sin(phi)*.40,R.uniform(.45,1))).normalized()
        q=Vector((0,0,1)).rotation_difference(n)@Quaternion(Vector((0,0,1)),R.uniform(-math.pi,math.pi))
        length=R.uniform(.12,.23)
        batch.leaf(p,q,length,length*R.uniform(.46,.68),R.choice(palette));leaf_count+=1
    if ci%3==0:
        for k in range(12):
            phi=R.uniform(0,2*math.pi)
            p=center+Vector((radius*.85*math.cos(phi),radius*.65*math.sin(phi),R.uniform(-.15,.35)))
            for j in range(5):
                a=j*2*math.pi/5;offset=Vector((math.cos(a),math.sin(a),0))*.04
                q=Quaternion(Vector((0,0,1)),a)
                petals.leaf(p+offset,q,.075,.044,R.randrange(3))
            petals.tube([p+Vector((0,0,.004)),p+Vector((0,0,.018))],[.014,.009],3,sides=6)
            flower_count+=1

twigs.finish(smooth=True);ridges.finish(smooth=True);gold.finish(smooth=True)
for batch in leaf_meshes:batch.finish()
petals.finish()
bpy.context.view_layer.update()

# Nudos y labios de corteza se colocan sobre la superficie efectiva del tronco.
bvh=BVHTree.FromObject(body,bpy.context.evaluated_depsgraph_get())
knots=Mesh('AR_Nudos_cicatrices',[RIDGE,SHADOW])
for x,z,size in [(-1.2,3.2,.22),(.8,4.8,.18),(-.35,6.1,.14),(1.5,6.8,.17)]:
    hit,normal,face,dist=bvh.ray_cast(Vector((x,-20,z)),Vector((0,1,0)))
    if hit is None:continue
    up=Vector((0,0,1));right=normal.cross(up).normalized();up=right.cross(normal).normalized()
    oval=[]
    for k in range(49):
        a=k*2*math.pi/48;variation=1+.10*math.sin(3*a+.4)+.045*math.sin(7*a)
        oval.append(on_bark(hit+right*math.cos(a)*size*variation+up*math.sin(a)*size*1.55*variation,.008))
    knots.tube(oval,[.022]*len(oval),0,sides=8)
    inner=[on_bark(hit+right*math.cos(k*2*math.pi/48)*size*.65+up*math.sin(k*2*math.pi/48)*size*1.07,.003) for k in range(8,43)]
    knots.tube(inner,[.010]*len(inner),1,sides=6)
knots.finish(smooth=True)

# Comprobación de alcance: la geometría, cámaras y luces ajenas al árbol se conservan.
AFTER={name:fingerprint(MAIN.objects[name]) for name in BEFORE}
assert BEFORE==AFTER,'Se alteró un objeto ajeno al árbol'
assert camera_before==fingerprint(MAIN.camera) and world_before==MAIN.world.name
assert portal_hash==geometry_signature(old_wood,old_wood.data.polygons)
assert glow_hash==geometry_signature(old_glow,old_glow.data.polygons)
ROOT['Estado']='Fuente de alto detalle; solo árbol central. Sin optimización de juego.'
ROOT['Hojas_individuales']=leaf_count
ROOT['Referencia']='Tronco marfil retorcido, raíces amplias, copa irregular de hojas claras y rosadas.'

report={'source':bpy.data.filepath,'main_scene':MAIN.name,'tree_collection':COL.name,
        'tree_objects':[o.name for o in COL.objects],'leaves':leaf_count,'blossoms':flower_count,
        'old_glow_components_removed':len(removed_groups),'unchanged_non_tree_objects':len(BEFORE),
        'preserved_non_tree_hashes':BEFORE,'portal_hash':portal_hash,'external_glow_hash':glow_hash,
        'root_origin':list(ORIGIN),'version':3}
report['canopy_clusters']=len(CLUSTERS)
report['root_branches']=len(ROOT_PATHS)

# Escena independiente de inspección: la colección se instancia en el origen.
ASSET=bpy.data.scenes.new('Arbol_Central_Detalle_v3')
instance=bpy.data.objects.new('Arbol_Central_Instancia',None);instance.instance_type='COLLECTION';instance.instance_collection=COL
ASSET.collection.objects.link(instance)
world=MAIN.world.copy();world.name='AR_Estudio_azul';world.node_tree.nodes['Background'].inputs['Strength'].default_value=.40
ASSET.world=world
def asset_light(name,pos,power,color,size,target=(0,0,5)):
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.color=color;data.shape='DISK';data.size=size
    ob=bpy.data.objects.new(name,data);ASSET.collection.objects.link(ob);ob.location=pos
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
asset_light('AR_Luz_principal',(1,-10,17),2100,(1,.82,.65),10)
asset_light('AR_Luz_relleno',(-10,-2,10),1300,(.61,.76,1),9)
asset_light('AR_Luz_rama_trasera',(7,8,15),2400,(1,.73,.48),8)
def asset_camera(name,pos,target,scale):
    data=bpy.data.cameras.new(name);data.type='ORTHO';data.ortho_scale=scale;data.clip_end=200
    ob=bpy.data.objects.new(name,data);ASSET.collection.objects.link(ob);ob.location=pos
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler();return ob
full=asset_camera('AR_Camara_arbol_completo',(5,-30,17),(0,.6,6.6),24)
close=asset_camera('AR_Camara_tronco_raices',(7,-22,11),(0,-.7,2.3),18.0)
ASSET.camera=full;ASSET.render.engine='CYCLES';ASSET.cycles.device='CPU';ASSET.cycles.samples=48;ASSET.cycles.use_denoising=True
ASSET.render.threads_mode='FIXED';ASSET.render.threads=5
ASSET.render.resolution_x=1800;ASSET.render.resolution_y=1800;ASSET.render.resolution_percentage=100
ASSET.render.image_settings.file_format='PNG';ASSET.render.filepath=str(OUT/'arbol-completo.png')
ASSET.view_settings.view_transform='AgX'
ASSET.unit_settings.system='METRIC'
report['detail_scene']=ASSET.name
report['tree_mesh_faces']=sum(len(o.data.polygons) for o in COL.objects if o.type=='MESH')
bpy.context.view_layer.update()
points=[Vector(p) for o in COL.objects if o.type=='MESH' for p in o.bound_box]
report['tree_bounds']=[[min(p[k] for p in points) for k in range(3)],[max(p[k] for p in points) for k in range(3)]]
q=full.rotation_euler.to_quaternion();right=q@Vector((1,0,0));up=q@Vector((0,1,0))
xs=[p.dot(right) for p in points];ys=[p.dot(up) for p in points]
full.data.ortho_scale=max(max(xs)-min(xs),max(ys)-min(ys))*1.08
full.location+=right*((min(xs)+max(xs))/2-full.location.dot(right))+up*((min(ys)+max(ys))/2-full.location.dot(up))
path=OUT/'corazon-blanco-arbol-v3.blend'
bpy.context.window.scene=MAIN
bpy.ops.wm.save_as_mainfile(filepath=str(path))
bpy.data.libraries.write(str(OUT/'arbol-central-asset-v3.blend'),{ASSET},fake_user=True,compress=True)
report['file']=str(path);report['asset']=str(OUT/'arbol-central-asset-v3.blend')
(OUT/'tree-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
result={k:v for k,v in report.items() if k!='preserved_non_tree_hashes'}
