"""Gato 3D basado en el concepto pixel art aprobado, para Blender MCP CLI.

Fuente nueva, con materiales pixelados, detalles modelados y rig de posado.
No reemplaza el gato ni las animaciones que usa Unity.
"""
import bpy, bmesh, math, random, json
from pathlib import Path
from mathutils import Vector, Matrix

OUT=Path('/home/usuario/Projects/Game/Art/Gato/modelo-concepto-v1')
OUT.mkdir(parents=True,exist_ok=True)
if (OUT/'verification.json').exists():
    raise FileExistsError('Versión finalizada: usar una carpeta y versión nuevas para conservar las ediciones manuales.')
TEX=OUT/'texturas';TEX.mkdir(exist_ok=True)
REF=Path('/home/usuario/Projects/Game/Art/Gato/conceptos/gato-protagonista-chibi-v3.png')
R=random.Random(151120268)
bpy.ops.wm.read_factory_settings(use_empty=True)
SCENE=bpy.context.scene;SCENE.name='Gato_Concepto_Detallado_v1'
SCENE.unit_settings.system='METRIC'

def collection(name,parent=None):
    c=bpy.data.collections.new(name)
    (parent or SCENE.collection).children.link(c)
    return c

CHAR=collection('GATO_Personaje_completo')
BODY=collection('01_Cuerpo_y_pelaje',CHAR)
FACE=collection('02_Cara_ojos_y_orejas',CHAR)
CLOTH=collection('03_Bufanda_bordado_y_campanita',CHAR)
BAG=collection('04_Bolso_correa_y_herrajes',CHAR)
STUDIO=collection('ESTUDIO_Camaras_y_luces')
REFERENCES=collection('REFERENCIA_Concepto_aprobado')
ROOT=bpy.data.objects.new('Gato_Origen',None);CHAR.objects.link(ROOT)
ROOT.empty_display_size=.08
BOUND={}

def material(name,color,rough=.85,metal=0,emission=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    if emission:
        p.inputs['Emission Color'].default_value=(*color,1);p.inputs['Emission Strength'].default_value=emission
    return m

def pixel_material(name,palette,mode='fur'):
    m=material(name,palette[len(palette)//2])
    image=bpy.data.images.new(name+'_32px',width=32,height=32,alpha=True)
    image.colorspace_settings.name='Non-Color'
    noise=random.Random(name);pixels=[]
    grid=[[noise.random() for x in range(32)] for y in range(32)]
    for y in range(32):
        for x in range(32):
            v=.58*grid[y][x]+.24*grid[(y-1)%32][x]+.18*grid[(y+1)%32][x]
            if mode=='cloth':v=.58+.13*((x+y)%2)+.12*math.sin(x*1.9)*math.cos(y*1.7)+.12*(v-.5)
            elif mode=='leather':v=.46+.50*(v-.5)+(.12 if x%7==1 and y%5==2 else 0)
            index=max(0,min(len(palette)-1,int(v*len(palette))))
            pixels.extend((*palette[index],1))
    image.pixels.foreach_set(pixels);image.filepath_raw=str(TEX/(name+'.png'));image.file_format='PNG'
    image.save();image.pack()
    nodes=m.node_tree.nodes;links=m.node_tree.links
    texture=nodes.new('ShaderNodeTexImage');texture.image=image;texture.interpolation='Closest'
    texture.projection='BOX';texture.projection_blend=.0
    coord=nodes.new('ShaderNodeTexCoord');sep=nodes.new('ShaderNodeSeparateXYZ');combine=nodes.new('ShaderNodeCombineXYZ')
    links.new(coord.outputs['Generated'],sep.inputs[0]);links.new(sep.outputs['X'],combine.inputs['X']);links.new(sep.outputs['Z'],combine.inputs['Y'])
    links.new(coord.outputs['Generated'],texture.inputs['Vector'])
    p=nodes.get('Principled BSDF');links.new(texture.outputs['Color'],p.inputs['Base Color'])
    p.inputs['Specular IOR Level'].default_value=.18
    return m

FUR=pixel_material('Pelaje_carbon_violeta',[(.038,.027,.058),(.048,.033,.069),(.058,.040,.080),(.068,.047,.091),(.079,.055,.103)])
FUR_EDGE=material('Mechones_violeta',(.07,.049,.095))
CREAM=pixel_material('Pelaje_crema',[(.37,.28,.25),(.45,.35,.30),(.55,.44,.37),(.64,.53,.44),(.72,.60,.49)])
PINK=pixel_material('Interior_orejas',[(.25,.10,.115),(.38,.16,.18),(.51,.23,.24),(.59,.29,.29),(.65,.34,.32)])
RED=pixel_material('Bufanda_rojo_bordado',[(.16,.013,.018),(.23,.022,.026),(.34,.039,.038),(.43,.055,.045),(.54,.080,.058)],'cloth')
RED_LIGHT=material('Costura_bufanda',(.56,.12,.074))
RED_DARK=material('Pliegues_bufanda',(.20,.017,.024))
THREAD=material('Bordado_ocre',(.64,.36,.12))
LEATHER=pixel_material('Cuero_castaño',[(.12,.049,.018),(.18,.078,.029),(.26,.12,.044),(.34,.17,.065),(.42,.23,.095)],'leather')
EDGE=material('Canto_cuero',(.12,.054,.024))
STITCH=material('Hilo_bolso',(.68,.46,.23))
GOLD=material('Laton_dorado',(.67,.36,.075),rough=.28,metal=.76)
GOLD_DARK=material('Laton_rehundido',(.22,.095,.014),rough=.4,metal=.62)
BLACK=material('Tinta_y_pupilas',(.006,.004,.009),rough=.8)
SCLERA=material('Ojo_marfil',(.80,.67,.43),rough=.38)
IRIS=material('Iris_ambar',(.48,.145,.008),rough=.30)
IRIS_LIGHT=material('Iris_miel',(.94,.48,.035),rough=.32)
EYE_DARK=material('Iris_contorno_ocre',(.20,.073,.010),rough=.4)
SHINE=material('Reflejos_ojos',(.98,.91,.68),rough=.12,emission=.25)
NOSE=material('Nariz_rosa_cobre',(.45,.19,.15),rough=.65)
WHISKER=material('Bigotes_marfil',(.60,.47,.34),rough=.8)

def spline(points,steps=10):
    points=[Vector(p) for p in points];out=[]
    for i in range(len(points)-1):
        a,b,c,d=points[max(i-1,0)],points[i],points[i+1],points[min(i+2,len(points)-1)]
        for j in range(steps):
            t=j/steps
            out.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    return out+[points[-1]]

class Mesh:
    def __init__(self,name,mats,col,bones=None):self.name=name;self.mats=mats;self.col=col;self.bones=bones;self.v=[];self.f=[];self.mi=[]
    def add(self,verts,faces,material=0):
        n=len(self.v);self.v.extend(tuple(v) for v in verts);self.f.extend(tuple(n+j for j in face) for face in faces);self.mi.extend([material]*len(faces))
    def tube(self,points,radii,material=0,sides=10,flatten=1):
        points=[Vector(p) for p in points];verts=[];faces=[];previous=Vector((1,0,0))
        for i,p in enumerate(points):
            tangent=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
            u=previous-tangent*previous.dot(tangent)
            if u.length<.01:u=Vector((0,1,0))-tangent*tangent.y
            u.normalize();v=tangent.cross(u).normalized();previous=u
            for j in range(sides):
                a=j*2*math.pi/sides
                verts.append(p+radii[i]*(u*math.cos(a)+v*math.sin(a)*flatten))
        for i in range(len(points)-1):
            for j in range(sides):faces.append((i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j))
        faces.extend([tuple(reversed(range(sides))),tuple((len(points)-1)*sides+j for j in range(sides))])
        self.add(verts,faces,material)
    def sphere(self,center,scale,material=0,segments=32,rings=20,rotation=None):
        verts=[];faces=[];center=Vector(center)
        rot=rotation or Matrix.Identity(3)
        verts.append(center+rot@Vector((0,0,scale[2])))
        for j in range(1,rings):
            phi=math.pi*j/rings
            for i in range(segments):
                theta=2*math.pi*i/segments
                verts.append(center+rot@Vector((scale[0]*math.sin(phi)*math.cos(theta),scale[1]*math.sin(phi)*math.sin(theta),scale[2]*math.cos(phi))))
        bottom=len(verts);verts.append(center+rot@Vector((0,0,-scale[2])))
        for i in range(segments):faces.append((0,1+i,1+(i+1)%segments))
        for j in range(rings-2):
            a=1+j*segments;b=a+segments
            for i in range(segments):faces.append((a+i,b+i,b+(i+1)%segments,a+(i+1)%segments))
        last=1+(rings-2)*segments
        for i in range(segments):faces.append((last+i,bottom,last+(i+1)%segments))
        self.add(verts,faces,material)
    def finish(self,smooth=True):
        mesh=bpy.data.meshes.new(self.name+'_Mesh');mesh.from_pydata(self.v,[],self.f);mesh.update()
        for m in self.mats:mesh.materials.append(m)
        for p,mi in zip(mesh.polygons,self.mi):p.material_index=mi;p.use_smooth=smooth
        o=bpy.data.objects.new(self.name,mesh);self.col.objects.link(o);o.parent=ROOT
        if self.bones:BOUND[o.name]=self.bones
        return o

def sphere(name,center,scale,mat,col,bones=None,segments=40,rings=28,rotation=None):
    m=Mesh(name,[mat],col,bones);m.sphere(center,scale,segments=segments,rings=rings,rotation=rotation);return m.finish()

def tube(name,controls,r0,r1,mat,col,bones=None,sides=10,steps=12,flatten=1):
    pts=spline(controls,steps);r=[r1+(r0-r1)*(1-i/(len(pts)-1)) for i in range(len(pts))]
    mesh=Mesh(name,[mat],col,bones);mesh.tube(pts,r,sides=sides,flatten=flatten);return mesh.finish()

def torus(name,center,major,minor,mat,col,bones=None,rotation=None,scale=(1,1,1),segments=48,sides=10):
    verts=[];faces=[];center=Vector(center);rot=rotation or Matrix.Identity(3)
    for i in range(segments):
        u=2*math.pi*i/segments
        for j in range(sides):
            v=2*math.pi*j/sides
            p=Vector(((major+minor*math.cos(v))*math.cos(u)*scale[0],(major+minor*math.cos(v))*math.sin(u)*scale[1],minor*math.sin(v)*scale[2]))
            verts.append(center+rot@p)
    for i in range(segments):
        for j in range(sides):faces.append((i*sides+j,(i+1)%segments*sides+j,(i+1)%segments*sides+(j+1)%sides,i*sides+(j+1)%sides))
    mesh=Mesh(name,[mat],col,bones);mesh.add(verts,faces);return mesh.finish()

def box(name,center,dimensions,mat,col,bones=None,bevel=.004):
    bpy.ops.mesh.primitive_cube_add(size=1,location=center);o=bpy.context.object;o.name=name
    for c in list(o.users_collection):c.objects.unlink(o)
    col.objects.link(o);o.dimensions=dimensions
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(mat)
    if bevel:
        mod=o.modifiers.new('Cantos_redondeados','BEVEL');mod.width=bevel;mod.segments=3
        bpy.ops.object.modifier_apply(modifier=mod.name)
    # Coordenadas locales absolutas para usar el mismo esqueleto y los pesos.
    for v in o.data.vertices:v.co+=Vector(center)
    o.location=(0,0,0);o.parent=ROOT
    for p in o.data.polygons:p.use_smooth=True
    if bones:BOUND[o.name]=bones
    return o

RX,RY,RZ=.237,.185,.202
HC=Vector((0,0,.701))
def head_radius(z):return RX+.038*math.exp(-((z-.631)/.058)**2)
def head_front(x,z,offset=.002):
    return Vector((x,-RY*math.sqrt(max(.015,1-(x/head_radius(z))**2-((z-HC.z)/RZ)**2))-offset,z))

# Cuerpo y extremidades: volúmenes unidos, con una base compacta y apoyada.
body_mesh=Mesh('Gato_Cuerpo',[FUR],BODY,['Hips','Spine','Spine1'])
body_mesh.sphere((0,.007,.333),(.142,.108,.199),segments=48,rings=32)
LEG={-1:[(-.071,.004,.216),(-.083,-.007,.124),(-.093,-.017,.063)],1:[(.071,.004,.216),(.081,.015,.122),(.092,-.016,.060)]}
ARM={-1:[(-.130,.002,.483),(-.205,-.070,.356),(-.101,-.158,.388)],1:[(.130,.002,.483),(.185,.0,.345),(.207,-.035,.254)]}
for sign in [-1,1]:
    points=spline(LEG[sign],12)
    body_mesh.tube(points,[.050-.011*i/(len(points)-1) for i in range(len(points))],sides=20)
    body_mesh.sphere(LEG[sign][0],(.055,.055,.065),segments=20,rings=14)
    points=spline(ARM[sign],14)
    body_mesh.tube(points,[.036-.009*i/(len(points)-1) for i in range(len(points))],sides=20)
    body_mesh.sphere(ARM[sign][0],(.045,.043,.048),segments=20,rings=14)
body=body_mesh.finish()
bpy.context.view_layer.objects.active=body;body.select_set(True)
mod=body.modifiers.new('Union_del_cuerpo','REMESH');mod.mode='VOXEL';mod.voxel_size=.0048;mod.use_smooth_shade=True
bpy.ops.object.modifier_apply(modifier=mod.name)
mod=body.modifiers.new('Uniones_suaves','SMOOTH');mod.factor=.6;mod.iterations=3;bpy.ops.object.modifier_apply(modifier=mod.name)
sub=body.modifiers.new('Acabado_render','SUBSURF');sub.levels=1;sub.render_levels=1;sub.show_viewport=False

head=sphere('Gato_Cabeza',(0,0,.701),(RX,RY,RZ),FUR,FACE,['Head'],64,48)
for v in head.data.vertices:v.co.x*=head_radius(v.co.z)/RX
head.data.update()

# Barriga: parche conformado a la superficie, con borde de mechones.
def radial_patch(name,outline,center,project,mat,col,bones,segments=5):
    outline=[Vector(p) for p in outline];vertices=[project(*center)];faces=[];n=len(outline)
    for ring in range(1,segments+1):
        t=ring/segments
        for p in outline:
            q=Vector(center).lerp(p,t);vertices.append(project(*q))
    for i in range(n):faces.append((0,1+(i+1)%n,1+i))
    for ring in range(1,segments):
        a=1+(ring-1)*n;b=1+ring*n
        for i in range(n):faces.append((a+i,a+(i+1)%n,b+(i+1)%n,b+i))
    mesh=Mesh(name,[mat],col,bones);mesh.add(vertices,faces);return mesh.finish()

belly=[]
for j in range(64):
    a=j*2*math.pi/64
    x=.091*math.sin(a)*(1+.05*math.sin(j*2.3))
    z=.322+.155*math.cos(a)*(1+.03*math.sin(j*2.1))
    belly.append((x,z))
def body_front(x,z):
    y=.007-.108*math.sqrt(max(.025,1-(x/.142)**2-((z-.333)/.199)**2))-.0024
    return Vector((x,y,z))
radial_patch('Gato_Barriga_crema',belly,(0,.322),body_front,CREAM,BODY,['Spine','Spine1','Hips'],8)

# Pies, deditos y manos: piezas legibles con pequeñas marcas de dedos.
grooves=Mesh('Gato_Deditos_y_pliegues',[FUR_EDGE,BLACK],BODY,['Hips'])
for sign in [-1,1]:
    side='Left' if sign<0 else 'Right'
    center=Vector((sign*.092,-.047,.040))
    sphere('Gato_Pie_'+side,center,(.059,.081,.041),FUR,BODY,[side+'Foot'],40,24)
    sphere('Gato_Dedos_crema_'+side,center+Vector((0,-.036,.003)),(.052,.048,.033),CREAM,BODY,[side+'Foot'],32,20)
    for j in [-1,1]:
        x=center.x+j*.017
        tube('Dedo_pie_'+side+str(j),[(x,-.120,.022),(x,-.126,.044),(x,-.111,.066)],.0013,.00065,FUR_EDGE,BODY,[side+'Foot'],6,5)
    hand=Vector(ARM[sign][-1])+Vector((.004*sign,-.016,-.010 if sign>0 else .015))
    sphere('Gato_Mano_'+side,hand,(.037,.035,.039),FUR,BODY,[side+'Hand'],32,24)
    if sign>0:
        sphere('Gato_Manopla_clara_'+side,hand+Vector((0,-.024,-.007)),(.030,.014,.026),CREAM,BODY,[side+'Hand'],28,18)
        for j in [-1,1]:
            tube('Gato_Dedos_mano_'+side+str(j),[hand+Vector((j*.010,-.034,-.026)),hand+Vector((j*.010,-.038,-.010))],.0009,.0005,FUR_EDGE,BODY,[side+'Hand'],5,5)

# Mechones esculpidos, sin sistemas de pelo ni millones de fibras.
def tuft(name,controls,width,mat,col,bones,flat=.3):
    pts=spline(controls,10);r=[max(.0003,width*(1-i/(len(pts)-1))**.7) for i in range(len(pts))]
    verts=[];faces=[];sides=12
    for i,p in enumerate(pts):
        tangent=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        side=Vector((-tangent.z,0,tangent.x))
        if side.length<.05:side=Vector((1,0,0))
        side.normalize();normal=tangent.cross(side).normalized()
        for j in range(sides):
            a=j*2*math.pi/sides;verts.append(p+side*math.cos(a)*r[i]+normal*math.sin(a)*r[i]*flat)
    for i in range(len(pts)-1):
        for j in range(sides):faces.append((i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j))
    faces.extend([tuple(reversed(range(sides))),tuple((len(pts)-1)*sides+j for j in range(sides))])
    mesh=Mesh(name,[mat],col,bones);mesh.add(verts,faces);return mesh.finish()

for sign in [-1,1]:
    for j in range(3):
        z=.636-j*.034
        tuft('Gato_Mechon_mejilla_'+str(sign)+'_'+str(j),[(sign*.195,.022,z+.025),(sign*.248,.012,z+.006),(sign*(.302-j*.015),-.005,z+.005)],.034-j*.004,FUR,FACE,['Head'],.25)
    for j in range(2):
        tuft('Gato_Mechon_costado_'+str(sign)+str(j),[(sign*.10,.0,.30-j*.05),(sign*.145,-.008,.28-j*.05),(sign*.153,-.02,.25-j*.05)],.016,FUR,BODY,['Spine','Hips'],.50)

for j,controls in enumerate([
    [(.045,-.055,.878),(.080,-.135,.877),(.048,-.178,.820)],
    [(.005,-.040,.886),(-.046,-.103,.901),(-.086,-.129,.876)],
    [(.045,-.015,.882),(.011,-.025,.914),(-.043,-.030,.903)],
]):tuft('Gato_Flequillo_'+str(j),controls,.046 if j==0 else .034,FUR,FACE,['Head'],.24)

# Orejas triangulares con espesor, borde oscuro, membrana rosa y pliegues.
for sign in [-1,1]:
    bone='Oreja.L' if sign<0 else 'Oreja.R'
    controls=[Vector((sign*x,z)) for x,z in [(.075,.824),(.215,.816),(.246,.865),(.237,1.006),(.220,1.010),(.145,.924)]]
    points=[]
    for i in range(len(controls)):
        a,b,c,d=[controls[(i+k)%len(controls)] for k in [-1,0,1,2]]
        for j in range(7):
            t=j/7;points.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    if sign>0:points.reverse()
    vertices=[Vector((p.x,-.031,p.y)) for p in points]+[Vector((p.x,.005,p.y)) for p in points]
    center=sum(points,Vector((0,0)))/len(points);n=len(points)
    vertices.extend([Vector((center.x,-.026,center.y)),Vector((center.x,.023,center.y))])
    faces=[]
    for i in range(n):
        faces.extend([(2*n,i,(i+1)%n),(2*n+1,(i+1)%n+n,i+n),(i,i+n,(i+1)%n+n,(i+1)%n)])
    mesh=Mesh('Gato_Oreja_'+str(sign),[FUR],FACE,[bone,'Head']);mesh.add(vertices,faces);ear=mesh.finish()
    bm=bmesh.new();bm.from_mesh(ear.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ear.data);bm.free()
    inner=[(sign*.105,.846),(sign*.208,.838),(sign*.227,.870),(sign*.219,.986),(sign*.197,.950),(sign*.153,.911)]
    def ear_project(x,z):return Vector((x,-.037-.003*math.sin((z-.84)*16),z))
    radial_patch('Gato_Membrana_oreja_'+str(sign),inner,(sign*.175,.912),ear_project,PINK,FACE,[bone,'Head'],6)
    tube('Gato_Pliegue_oreja_'+str(sign),[(sign*.122,-.041,.855),(sign*.177,-.043,.868),(sign*.206,-.038,.899)],.002,.0005,PINK,FACE,[bone],7,7)
    for j in range(3):
        tuft('Gato_Pelusilla_oreja_'+str(sign)+str(j),[(sign*(.133+j*.018),-.041,.857),(sign*(.145+j*.018),-.045,.874),(sign*(.139+j*.018),-.042,.891+j*.007)],.0035,CREAM,FACE,[bone],.3)

# Hocico crema conformado, bigotes y sonrisa.
muzzle=[(-.170,.589),(-.187,.613),(-.157,.621),(-.161,.635),(-.120,.631),(-.083,.638),(-.040,.629),(0,.640),
        (.040,.629),(.083,.638),(.120,.631),(.161,.635),(.157,.621),(.187,.613),(.170,.589),(.142,.564),(.120,.552),
        (.070,.529),(0,.522),(-.070,.529),(-.120,.552),(-.142,.564)]
def muzzle_front(x,z):
    p=head_front(x,z,.004)
    p.y-=.013*math.exp(-((x/.12)**2+((z-.585)/.06)**2))
    return p
radial_patch('Gato_Hocico_crema',muzzle,(0,.584),muzzle_front,CREAM,FACE,['Head'],9)
nose_center=muzzle_front(0,.632);nose_center.y-=.007
mesh=Mesh('Gato_Nariz',[NOSE],FACE,['Head'])
vertices=[nose_center+Vector(v) for v in [(-.016,-.001,.005),(.016,-.001,.005),(0,-.006,-.010),(0,-.013,.003),(-.012,.007,.003),(.012,.007,.003),(0,.006,-.006)]]
mesh.add(vertices,[(0,1,3),(1,2,3),(2,0,3),(0,4,5,1),(0,2,6,4),(1,5,6,2),(4,6,5)]);nose=mesh.finish()
bev=nose.modifiers.new('Nariz_redondeada','BEVEL');bev.width=.002;bev.segments=3
def face_line(name,xz,r=.0012,mat=BLACK):
    controls=[muzzle_front(x,z)+Vector((0,-.002,0)) for x,z in xz]
    return tube(name,controls,r,r*.65,mat,FACE,['Head'],6,6)
face_line('Gato_Filtro_nariz',[(0,.623),(0,.614),(0,.610)],.0012)
for sign in [-1,1]:
    face_line('Gato_Sonrisa_'+str(sign),[(0,.611),(sign*.013,.602),(sign*.028,.605),(sign*.040,.618)],.0013)
    for j in range(3):
        start=muzzle_front(sign*.115,.607-j*.011)+Vector((0,-.003,0))
        end=Vector((sign*(.278+.018*(j==1)),-.164,.609+(1-j)*.023))
        tube('Gato_Bigote_'+str(sign)+str(j),[start,start.lerp(end,.55)+Vector((0,-.004,.006)),end],.00085,.00025,WHISKER,FACE,['Head'],5,7)
    for j in range(3):
        c=muzzle_front(sign*(.068+j*.011),.601-(j%2)*.01);c.y-=.002
        sphere('Gato_Punto_bigote_'+str(sign)+str(j),c,(.0015,.0008,.0014),FUR_EDGE,FACE,['Head'],10,6)

# Ojos pintados sobre superficies curvas conformadas a la cabeza.
# Así quedan integrados en la cara, sin esferas superpuestas como gafas.
for eye_material in [SCLERA,IRIS,IRIS_LIGHT,EYE_DARK]:
    eye_material.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.10
def eye_outline(cx,cz,w,h,count=64):
    return [(cx+w*math.sin(a),cz+h*math.cos(a)) for a in [i*2*math.pi/count for i in range(count)]]
def eyelid_outline(cx,cz,w,h,sign):
    return [(cx+w*math.sin(a)*(1+.08*math.cos(a)),cz+h*math.cos(a)+sign*.11*w*math.sin(a)) for a in [i*2*math.pi/64 for i in range(64)]]
def eye_projector(cx,cz,layer):
    def project(x,z):
        p=head_front(x,z,.003+layer)
        p.y-=.007*max(0,1-((x-cx)/.078)**2-((z-cz)/.088)**2)
        return p
    return project
for sign in [-1,1]:
    cx,cz=sign*.105,.713
    project=eye_projector(cx,cz,.0)
    radial_patch('Gato_Parpado_'+str(sign),eyelid_outline(cx,cz,.078,.083,sign),(cx,cz),project,BLACK,FACE,['Head'],10)
    radial_patch('Gato_Ojo_marfil_'+str(sign),eyelid_outline(cx,cz-.002,.075,.080,sign),(cx,cz),eye_projector(cx,cz,.0012),SCLERA,FACE,['Head'],10)
    ix,iz=cx+.010,cz+.001
    radial_patch('Gato_Iris_borde_'+str(sign),eye_outline(ix,iz,.044,.065),(ix,iz),eye_projector(cx,cz,.0023),EYE_DARK,FACE,['Head'],9)
    iris=radial_patch('Gato_Iris_ambar_'+str(sign),eye_outline(ix,iz,.041,.062),(ix,iz),eye_projector(cx,cz,.0031),IRIS,FACE,['Head'],12)
    iris.data.materials.append(IRIS_LIGHT)
    for poly in iris.data.polygons:
        center=sum((iris.data.vertices[i].co for i in poly.vertices),Vector())/len(poly.vertices)
        if center.z<iz-.012:poly.material_index=1
    strands=Mesh('Gato_Estrias_iris_'+str(sign),[IRIS_LIGHT,EYE_DARK],FACE,['Head'])
    surface=eye_projector(cx,cz,.0038)
    for j in range(20):
        a=j*2*math.pi/20
        p1=surface(ix+.026*math.cos(a),iz+.039*math.sin(a))
        p2=surface(ix+.037*math.cos(a),iz+.058*math.sin(a))
        strands.tube([p1,p1.lerp(p2,.55),p2],[.00025,.00045,.0002],j%2,sides=4)
    strands.finish()
    radial_patch('Gato_Pupila_'+str(sign),eye_outline(ix,iz+.006,.008,.046,48),(ix,iz+.006),eye_projector(cx,cz,.0049),BLACK,FACE,['Head'],7)
    radial_patch('Gato_Brillo_grande_'+str(sign),eye_outline(ix-.011,iz+.036,.006,.009,32),(ix-.011,iz+.036),eye_projector(cx,cz,.0060),SHINE,FACE,['Head'],5)
    radial_patch('Gato_Brillo_pequeno_'+str(sign),eye_outline(ix+.010,iz+.020,.0025,.0035,20),(ix+.010,iz+.020),eye_projector(cx,cz,.0061),SHINE,FACE,['Head'],4)
    tube('Gato_Ceja_'+str(sign),[head_front(sign*.053,.817,.006),head_front(sign*.09,.824,.006),head_front(sign*.137,.814,.005)],.006,.002,FUR_EDGE,FACE,['Head'],8,9)

# Cola curva con punta clara, asignada a cuatro tramos del rig.
tail_points=spline([(0,.080,.239),(-.09,.173,.187),(-.230,.194,.184),(-.380,.15,.205),(-.430,.09,.255),(-.395,.045,.302)],12)
tail=Mesh('Gato_Cola',[FUR,CREAM],BODY,['Tail1','Tail2','Tail3','Tail4'])
radii=[.027+.022*math.sin(math.pi*(.12+.83*i/(len(tail_points)-1))) for i in range(len(tail_points))]
radii[-1]=.017;radii[-2]=.018
tail.tube(tail_points,radii,sides=24)
tail_obj=tail.finish()
for p in tail_obj.data.polygons:
    t=min(len(tail_points)-1,p.vertices[0]//24)/(len(tail_points)-1)
    angle=(p.vertices[0]%24)*2*math.pi/24
    p.material_index=int(t>.79+.025*math.sin(angle*4))
sphere('Gato_Punta_cola_redondeada',tail_points[-1],(.017,.017,.020),CREAM,BODY,['Tail4'],28,18,
       (tail_points[-1]-tail_points[-3]).to_track_quat('Z','Y').to_matrix())

# Bufanda de doble vuelta y extremos con pliegues, bordado y flecos.
for j,(z,major) in enumerate([(.515,.119),(.548,.117)]):
    torus('Bufanda_Vuelta_'+str(j),(0,0,z),major,.026,RED,CLOTH,['Neck','Spine1'],scale=(1,.91,.78),segments=64,sides=16)
torus('Bufanda_Plano_del_pliegue',(0,0,.531),.123,.0016,RED_DARK,CLOTH,['Neck'],scale=(1,.91,1),segments=64,sides=6)
scarf_centers=spline([(-.10,.018,.536),(-.26,.035,.576),(-.43,.033,.530),(-.51,.005,.405)],18)
def scarf_surface(t,v):
    f=t*(len(scarf_centers)-1);i=min(len(scarf_centers)-2,int(f));p=scarf_centers[i].lerp(scarf_centers[i+1],f-i)
    tangent=(scarf_centers[min(i+1,len(scarf_centers)-1)]-scarf_centers[max(0,i-1)]).normalized()
    cross=Vector((-tangent.z,0,tangent.x)).normalized()
    width=.060+.026*math.sin(t*2.0)
    p+=cross*(v*width)
    p.y+=.010*math.sin(t*13+v*4)+.004*math.cos(v*6-t*5)
    return p
vertices=[];faces=[];nu,nv=54,14
for i in range(nu+1):
    for j in range(nv+1):vertices.append(scarf_surface(i/nu,2*j/nv-1))
for i in range(nu):
    for j in range(nv):
        a=i*(nv+1)+j;faces.append((a,a+1,a+nv+2,a+nv+1))
mesh=Mesh('Bufanda_Extremo_bordado',[RED],CLOTH,['Neck']);mesh.add(vertices,faces);scarf=mesh.finish()
solid=scarf.modifiers.new('Espesor_tela','SOLIDIFY');solid.thickness=.003;solid.offset=0
for v in [-.92,.92]:
    pts=[scarf_surface(i/55,v)+Vector((0,-.002,0)) for i in range(56)]
    m=Mesh('Bufanda_Dobladillo_'+str(v),[RED_LIGHT],CLOTH,['Neck']);m.tube(pts,[.0012]*len(pts),sides=5);m.finish()
embroider=Mesh('Bufanda_Bordado_geometrico',[THREAD],CLOTH,['Neck'])
def embroidery_line(points,r=.00135):
    coords=[scarf_surface(t,v)+Vector((0,-.0033,0)) for t,v in points]
    embroider.tube(coords,[r]*len(coords),sides=5)
embroidery_line([(.80,v) for v in [-.88,-.5,0,.5,.88]],.0015)
embroidery_line([(.91,v) for v in [-.90,-.5,0,.5,.90]],.0015)
embroidery_line([(.83,-.75),(.85,-.4),(.86,0),(.85,.4),(.83,.75)],.0017)
for v in [-.6,-.3,.0,.3,.6]:
    embroidery_line([(.85,v),(.81,v-.13),(.825,v),(.81,v+.13),(.85,v)],.0012)
embroider.finish()
for j in range(13):
    v=-.9+1.8*j/12;start=scarf_surface(1,v)
    tangent=(scarf_centers[-1]-scarf_centers[-3]).normalized()
    tip=start+tangent*(.020+.010*(j%3))+Vector((.003*math.sin(j*2),-.003,-.007))
    tube('Bufanda_Fleco_%02d'%j,[start,start.lerp(tip,.55)+Vector((.003,0,0)),tip],.0024,.0010,RED if j%3 else RED_LIGHT,CLOTH,['Neck'],6,6)
short_points=[(.084,-.068,.523),(.119,-.088,.469),(.131,-.091,.415)]
tube('Bufanda_Extremo_corto',short_points,.021,.027,RED,CLOTH,['Neck'],12,14,.30)

# Campanita en el cuello: anilla, esfera hueca, abertura y badajo real.
bell_center=Vector((0,-.145,.497));bell_radius=.028
bell=sphere('Campanita_Cuerpo_hueco',bell_center,(bell_radius,)*3,GOLD,CLOTH,['Neck'],48,32)
def cut_bell(obj):
    bpy.context.view_layer.objects.active=bell
    modifier=bell.modifiers.new('Abertura_real','BOOLEAN');modifier.operation='DIFFERENCE';modifier.solver='EXACT';modifier.object=obj
    bpy.ops.object.modifier_apply(modifier=modifier.name);bpy.data.objects.remove(obj,do_unlink=True)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=24,radius=.025,location=bell_center)
cut_bell(bpy.context.object)
bpy.ops.mesh.primitive_cube_add(size=1,location=bell_center+Vector((0,-.023,-.013)))
cutter=bpy.context.object;cutter.dimensions=(.0045,.06,.026);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);cut_bell(cutter)
bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=.0045,depth=.07,location=bell_center+Vector((0,-.020,.002)),rotation=(math.pi/2,0,0))
cut_bell(bpy.context.object)
torus('Campanita_Junta_ecuador',bell_center+Vector((0,0,-.002)),.028,.0011,GOLD_DARK,CLOTH,['Neck'],segments=56,sides=6)
torus('Campanita_Anilla',bell_center+Vector((0,.001,.037)),.009,.0018,GOLD,CLOTH,['Neck'],rotation=Matrix.Rotation(math.pi/2,3,'X'),segments=32,sides=8)
sphere('Campanita_Badajo',bell_center+Vector((0,0,-.017)),(.006,)*3,GOLD_DARK,CLOTH,['Neck'],20,12)

# Bolso: caja redondeada, tapa curvada, ribetes, costuras y cierre de latón.
BC=Vector((-.215,-.020,.273))
bag=box('Bolso_Cuerpo',BC,(.176,.091,.168),LEATHER,BAG,['Hips'],.012)
box('Bolso_Panel_frontal',BC+Vector((0,-.046,0)),(.156,.006,.144),LEATHER,BAG,['Hips'],.009)
flap_path=spline([(-.215,.021,.361),(-.215,-.040,.367),(-.215,-.075,.351),(-.215,-.082,.306)],12)
def flap(t,v):
    f=t*(len(flap_path)-1);i=min(int(f),len(flap_path)-2);p=flap_path[i].lerp(flap_path[i+1],f-i)
    width=.089-(.010*t**3);p.x+=v*width;p.y-=.003*(1-v*v)
    p.z-=.008*abs(v)**6*t**5
    return p
verts=[];faces=[];nu,nv=28,18
for i in range(nu+1):
    for j in range(nv+1):verts.append(flap(i/nu,2*j/nv-1))
for i in range(nu):
    for j in range(nv):
        a=i*(nv+1)+j;faces.append((a,a+1,a+nv+2,a+nv+1))
mesh=Mesh('Bolso_Tapa',[LEATHER],BAG,['Hips']);mesh.add(verts,faces);flap_obj=mesh.finish()
thick=flap_obj.modifiers.new('Espesor_tapa','SOLIDIFY');thick.thickness=.003
stitches=Mesh('Bolso_Costuras_visibles',[STITCH],BAG,['Hips'])
for v in [-.91,.91]:
    line=[flap(i/40,v)+Vector((0,-.0015,0)) for i in range(41)]
    m=Mesh('Bolso_Ribete_tapa_'+str(v),[EDGE],BAG,['Hips']);m.tube(line,[.0015]*len(line),sides=6);m.finish()
    for i in range(7,37,2):
        p=flap(i/40,v)+Vector((0,-.0025,0));q=flap((i+.9)/40,v)+Vector((0,-.0025,0))
        stitches.tube([p,q],[.00065,.00065],sides=4)
line=[flap(1,-1+2*i/32)+Vector((0,-.002,0)) for i in range(33)]
m=Mesh('Bolso_Ribete_inferior_tapa',[EDGE],BAG,['Hips']);m.tube(line,[.0015]*len(line),sides=6);m.finish()
for i in range(2,30,2):
    p=flap(.93,-1+2*i/32)+Vector((0,-.003,0));q=flap(.93,-1+2*(i+.9)/32)+Vector((0,-.003,0));stitches.tube([p,q],[.0007,.0007],sides=4)
panel_outline=[(-.288,-.071,.339),(-.290,-.071,.207),(-.279,-.071,.196),(-.151,-.071,.196),(-.140,-.071,.207),(-.140,-.071,.339)]
for i in range(len(panel_outline)-1):
    a,b=Vector(panel_outline[i]),Vector(panel_outline[i+1]);n=max(3,int((b-a).length/.006))
    for k in range(n):
        p=a.lerp(b,(k+.1)/n);q=a.lerp(b,(k+.55)/n);stitches.tube([p,q],[.00065,.00065],sides=4)
stitches.finish()
box('Bolso_Lengüeta_cierre',(-.215,-.091,.280),(.020,.006,.079),LEATHER,BAG,['Hips'],.003)
def rectangular_ring(name,center,width,height,radius,mat,col,bones):
    x,y,z=center
    points=[(x-width/2,y,z-height/2),(x+width/2,y,z-height/2),(x+width/2,y,z+height/2),(x-width/2,y,z+height/2),(x-width/2,y,z-height/2)]
    return tube(name,points,radius,radius,mat,col,bones,8,5)
rectangular_ring('Bolso_Hebilla',(-.215,-.099,.281),.025,.028,.002,GOLD,BAG,['Hips'])
tube('Bolso_Pasador_hebilla',[(-.215,-.101,.294),(-.215,-.102,.279)],.0013,.0011,GOLD,BAG,['Hips'],6,4)
for j in range(3):sphere('Bolso_Orificio_cierre_'+str(j),(-.215,-.095,.261-j*.007),(.0018,.0007,.0018),EDGE,BAG,['Hips'],10,6)
for x in [-.277,-.153]:sphere('Bolso_Remache_'+str(x),(x,-.083,.333),(.003,.0018,.003),GOLD,BAG,['Hips'],16,10)
for sign in [-1,1]:
    torus('Bolso_Anilla_'+str(sign),(-.215+sign*.080,-.024,.357),.009,.0016,GOLD_DARK,BAG,['Hips'],rotation=Matrix.Rotation(math.pi/2,3,'X'),segments=24,sides=7)

strap_controls=[(-.258,-.050,.358),(-.108,-.130,.383),(.040,-.136,.460),(.130,-.085,.521)]
strap_points=spline(strap_controls,16)
def make_strap(name,points):
    verts=[];faces=[];edges=[[],[]]
    for i,p in enumerate(points):
        tangent=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
        cross=Vector((-tangent.z,0,tangent.x)).normalized()
        verts.extend([p-cross*.011,p+cross*.011])
        for j,side in enumerate([-1,1]):edges[j].append(p+cross*(side*.0085)+Vector((0,-.001,0)))
    for i in range(len(points)-1):faces.append((2*i,2*i+1,2*i+3,2*i+2))
    mesh=Mesh(name,[LEATHER],BAG,['Spine1','Spine']);mesh.add(verts,faces);obj=mesh.finish()
    mod=obj.modifiers.new('Espesor_correa','SOLIDIFY');mod.thickness=.003
    thread=Mesh(name+'_Pespunta',[STITCH],BAG,['Spine1','Spine'])
    for edge in edges:
        for i in range(0,len(edge)-2,2):thread.tube(edge[i:i+2],[.00055]*2,sides=4)
    thread.finish()
    return obj
make_strap('Bolso_Correa_frontal',strap_points)
make_strap('Bolso_Correa_trasera',spline([(.130,-.085,.521),(.138,.058,.502),(-.065,.121,.414),(-.257,.029,.359)],16))

# Rig de posado, con huesos para cuerpo, orejas y cola. Reposo = pose del concepto.
BONES={
 'Root':((0,0,0),(0,0,.10),None),
 'Hips':((0,0,.180),(0,0,.260),'Root'),
 'Spine':((0,0,.260),(0,0,.380),'Hips'),
 'Spine1':((0,0,.380),(0,0,.490),'Spine'),
 'Neck':((0,0,.490),(0,0,.535),'Spine1'),
 'Head':((0,0,.535),(0,0,.870),'Neck'),
 'Oreja.L':((-.145,0,.845),(-.240,.012,1.020),'Head'),
 'Oreja.R':((.145,0,.845),(.240,.012,1.020),'Head'),
}
for sign in [-1,1]:
    side='Left' if sign<0 else 'Right'
    leg=LEG[sign];arm=ARM[sign]
    BONES.update({side+'UpLeg':(leg[0],leg[1],'Hips'),side+'Leg':(leg[1],leg[2],side+'UpLeg'),
      side+'Foot':(leg[2],(sign*.092,-.095,.033),side+'Leg'),
      side+'Shoulder':((sign*.035,0,.485),arm[0],'Spine1'),
      side+'Arm':(arm[0],arm[1],side+'Shoulder'),side+'ForeArm':(arm[1],arm[2],side+'Arm'),
      side+'Hand':(arm[2],tuple(Vector(arm[2])+Vector((0,-.035,.01 if sign<0 else -.035))),side+'ForeArm')})
for j in range(4):
    a=tail_points[int(j*(len(tail_points)-1)/4)];b=tail_points[int((j+1)*(len(tail_points)-1)/4)]
    BONES['Tail'+str(j+1)]=(a,b,'Hips' if j==0 else 'Tail'+str(j))
arm_data=bpy.data.armatures.new('Gato_Rig_de_posado')
rig=bpy.data.objects.new('Gato_Rig',arm_data);CHAR.objects.link(rig);rig.parent=ROOT
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for name,(a,b,parent) in BONES.items():
    bone=arm_data.edit_bones.new(name);bone.head=a;bone.tail=b
for name,(a,b,parent) in BONES.items():
    if parent:arm_data.edit_bones[name].parent=arm_data.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')
rig.display_type='WIRE';rig.hide_render=True;rig.show_in_front=False

def segment_distance(p,a,b):
    a,b=Vector(a),Vector(b);ab=b-a;t=max(0,min(1,(p-a).dot(ab)/ab.length_squared));return (p-a-ab*t).length

for name,allowed in BOUND.items():
    obj=bpy.data.objects[name]
    groups={bone:obj.vertex_groups.new(name=bone) for bone in BONES}
    if obj==body:
        for v in obj.data.vertices:
            p=v.co;sign=-1 if p.x<0 else 1;side='Left' if sign<0 else 'Right'
            if p.z<.21 and abs(p.x)>.035:choices=['Hips',side+'UpLeg',side+'Leg',side+'Foot']
            elif (abs(p.x)>.13 and p.z>.22) or (p.y<-.12 and p.x<-.04 and p.z>.32):choices=[side+'Shoulder',side+'Arm',side+'ForeArm',side+'Hand']
            else:choices=['Hips','Spine','Spine1','Neck']
            distances=sorted((segment_distance(p,*BONES[b][:2]),b) for b in choices)[:2]
            weights=[1/max(d,.002)**3 for d,b in distances];total=sum(weights)
            for w,(d,b) in zip(weights,distances):groups[b].add([v.index],w/total,'REPLACE')
    elif len(allowed)==1:groups[allowed[0]].add(list(range(len(obj.data.vertices))),1,'REPLACE')
    else:
        for v in obj.data.vertices:
            distances=sorted((segment_distance(v.co,*BONES[b][:2]),b) for b in allowed)[:2]
            weights=[1/max(d,.002)**3 for d,b in distances];total=sum(weights)
            for w,(d,b) in zip(weights,distances):groups[b].add([v.index],w/total,'REPLACE')
    mod=obj.modifiers.new('Posado','ARMATURE');mod.object=rig
    # Aplicar deformación antes del acabado de superficie.
    while list(obj.modifiers).index(mod)>0:bpy.context.view_layer.objects.active=obj;bpy.ops.object.modifier_move_up(modifier=mod.name)

# Referencia empaquetada, editable y fuera del encuadre del render.
image=bpy.data.images.load(str(REF));image.pack()
reference=bpy.data.objects.new('Referencia_pixel_art_aprobada',None);reference.empty_display_type='IMAGE';reference.data=image
REFERENCES.objects.link(reference);reference.location=(.8,.35,.54);reference.empty_display_size=.8
reference.rotation_euler=(math.pi/2,0,0);reference.hide_render=True;REFERENCES.hide_viewport=True

# Presentación en un estudio neutro. Los objetos del estudio no son parte del gato.
ground=material('Estudio_verde_azulado',(.060,.086,.083),rough=1)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.004));floor=bpy.context.object;floor.name='ESTUDIO_Suelo'
for c in list(floor.users_collection):c.objects.unlink(floor)
STUDIO.objects.link(floor);floor.data.materials.append(ground)
world=bpy.data.worlds.new('Estudio_mundo');world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.14,.18,.24,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.32;SCENE.world=world
def light(name,pos,power,color,size,target=(0,0,.5)):
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.color=color;data.shape='DISK';data.size=size
    o=bpy.data.objects.new(name,data);STUDIO.objects.link(o);o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
light('ESTUDIO_Luz_principal',(-1.5,-2.6,3.2),210,(1,.80,.60),2.0)
light('ESTUDIO_Relleno',(2,-1.0,1.8),100,(.64,.75,1),2.4)
light('ESTUDIO_Contraluz',(-1,1.5,2.3),260,(1,.57,.24),1.8)
def camera(name,pos,target,scale):
    data=bpy.data.cameras.new(name);data.type='ORTHO';data.ortho_scale=scale;data.clip_end=300
    o=bpy.data.objects.new(name,data);STUDIO.objects.link(o);o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
cam=camera('CAM_Personaje_completo',(-1.6,-4.6,1.65),(-.045,-.01,.515),1.23)
camera('CAM_Cara_y_campanita',(-.7,-3.5,1.20),(0,-.04,.733),.74)
camera('CAM_Espalda_y_bolso',(1.6,4.5,1.8),(-.02,0,.51),1.22)
SCENE.camera=cam;SCENE.render.engine='CYCLES';SCENE.cycles.samples=48;SCENE.cycles.use_denoising=True
SCENE.render.threads_mode='FIXED';SCENE.render.threads=4
SCENE.render.resolution_x=1280;SCENE.render.resolution_y=1600;SCENE.render.resolution_percentage=100
SCENE.render.image_settings.file_format='PNG';SCENE.render.filepath=str(OUT/'gato-completo.png')
SCENE.view_settings.view_transform='AgX'
try:SCENE.view_settings.look='AgX - Medium High Contrast'
except TypeError:pass
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type=='VIEW_3D':
                space.shading.type='SOLID';space.shading.color_type='MATERIAL';space.overlay.show_extras=False
                space.region_3d.view_location=(-.04,0,.52);space.region_3d.view_distance=1.65
                space.region_3d.view_rotation=cam.rotation_euler.to_quaternion();space.region_3d.view_perspective='ORTHO'
for obj in bpy.context.selected_objects:obj.select_set(False)
ROOT.select_set(True);bpy.context.view_layer.objects.active=ROOT
ROOT['Referencia']='gato-protagonista-chibi-v3.png'
ROOT['Campanita']='En el cuello, sujeta a la bufanda.'
ROOT['Estado']='Fuente detallada y rig de posado; integración/retarget de Unity no validados.'
bpy.context.view_layer.update()
points=[o.matrix_world@Vector(v) for o in CHAR.all_objects if o.type=='MESH' for v in o.bound_box]
def fit_camera(camera,aspect=.8):
    q=camera.rotation_euler.to_quaternion();right=q@Vector((1,0,0));up=q@Vector((0,1,0))
    xs=[p.dot(right) for p in points];ys=[p.dot(up) for p in points]
    camera.data.ortho_scale=max((max(xs)-min(xs))/aspect,max(ys)-min(ys))*1.10
    camera.location+=right*((min(xs)+max(xs))/2-camera.location.dot(right))+up*((min(ys)+max(ys))/2-camera.location.dot(up))
fit_camera(cam);fit_camera(bpy.data.objects['CAM_Espalda_y_bolso'])
report={'file':str(OUT/'gato-concepto-detallado-v1-final.blend'),'reference':str(REF),
 'character_objects':len(CHAR.all_objects),'meshes':len([o for o in CHAR.all_objects if o.type=='MESH']),
 'source_faces':sum(len(o.data.polygons) for o in CHAR.all_objects if o.type=='MESH'),
 'source_vertices':sum(len(o.data.vertices) for o in CHAR.all_objects if o.type=='MESH'),
 'bones':len(BONES),'rigged_meshes':len(BOUND),'textures':[image.name for image in bpy.data.images if image.size[0]==32],
 'bell_center':list(bell_center),'neck_height':.535,'collection':CHAR.name,
 'camera':cam.name,'scene':SCENE.name}
bpy.ops.wm.save_as_mainfile(filepath=report['file'],compress=False)
(OUT/'model-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
result=report
