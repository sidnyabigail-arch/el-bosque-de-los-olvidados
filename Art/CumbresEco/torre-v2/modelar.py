"""Kit de la torre, eje Y de Blender hacia el interior. Ejecución en Blender sin ventana."""
from pathlib import Path
import bpy
import math
from mathutils import Vector
root = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name,color,metal=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*color,1)
    shader.inputs['Metallic'].default_value=metal
    shader.inputs['Roughness'].default_value=.72
    return m
stone=[mat('Sillar '+str(i),rgb) for i,rgb in enumerate([(.449,.349,.282),(.55,.456,.354),(.53,.414,.341),(.46,.374,.33),(.60,.486,.371)])]
oak=mat('Roble',(.32,.155,.07));trim=mat('Canto encerado',(.47,.27,.11))
iron=mat('Herraje',(.12,.108,.095),.5);glaze=mat('Loza',(.68,.58,.38));brass=mat('Latón',(.59,.35,.106),.55)
glass=mat('Vidrio miel',(.93,.55,.14)); soil=mat('Tierra',(.12,.083,.045)); green=mat('Salvia',(.26,.39,.15))
parts=[]
def add(name,material):
    o=bpy.context.object;o.name=name;o.data.materials.append(material);parts.append(o);return o
def box(name,dim,pos,m,bevel=.018):
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos);o=add(name,m);o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        mod=o.modifiers.new('Canto tallado','BEVEL');mod.width=bevel;mod.segments=1
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return o
def cone(name,r1,r2,h,pos,m,n=20):
    bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=r1,radius2=r2,depth=h,location=pos);return add(name,m)
def rod(a,b,r,m):
    a,b=Vector(a),Vector(b);o=cone('Vástago',r,r,(b-a).length,(a+b)/2,m,12);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
def ring(R,r,pos,m,side=False):
    bpy.ops.mesh.primitive_torus_add(major_segments=32,minor_segments=8,location=pos,major_radius=R,minor_radius=r)
    o=add('Aro',m)
    if side:o.rotation_euler.x=math.pi/2
def mesh(name,verts,faces,m):
    d=bpy.data.meshes.new(name);d.from_pydata(verts,[],faces);d.materials.append(m);o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);parts.append(o);return o
def finish(name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:o.select_set(True)
    bpy.context.view_layer.objects.active=parts[0];bpy.ops.object.join()
    o=bpy.context.object;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);o.name=o.data.name=name;parts.clear()
def wedge(a,b,r0,r1,zc,depth,m):
    vs=[(r*math.cos(t),y,zc+r*math.sin(t)) for y in (-depth/2,depth/2) for t,r in ((a,r0),(b,r0),(b,r1),(a,r1))]
    mesh('Dovela',vs,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],m)
# Frente del arco con jambas y nueve dovelas, hueco real de 1,70 × 2,50 m.
for side in (-1,1):
    for row in range(5):
        box('Jamba',(.365,.43,.331),(side*1.04,0,.169+row*.338),stone[(row+(side+1))%5])
    box('Imposta',(.45,.48,.12),(side*1.04,0,1.69),stone[4])
for i in range(9):wedge(i*math.pi/9+.009,(i+1)*math.pi/9-.009,.85,1.225,1.72,.43,stone[(i+3)%5])
finish('ArcoDelUmbral')
# Sillares alternos con juntas visibles por las dos caras. Un módulo de dos metros.
for j in range(7):
    edges=[-1,-.34,.34,1] if j%2==0 else [-1,-.69,0,.69,1]
    for i,(a,b) in enumerate(zip(edges,edges[1:])):
        box('Sillar',(b-a-.014,.29,.409),((a+b)*.5,0,.208+j*.421),stone[(i*2+j)%5],.012)
box('Cornisa',(2.04,.35,.11),(0,0,3.00),stone[4]);finish('MuroDeCanteria')
# Ventanal cerrado por vidrio tras la tracería; borde inferior a 0, no incluye pared.
for s in (-1,1):rod((s*.48,0,0),(s*.48,0,.79),.044,oak)
rod((-.48,0,0),(.48,0,0),.036,oak)
for i in range(12):
    a=i*math.pi/12;b=(i+1)*math.pi/12
    rod((.48*math.cos(a),0,.79+.48*math.sin(a)),(.48*math.cos(b),0,.79+.48*math.sin(b)),.042,oak)
verts=[(-.48,.015,0),(.48,.015,0)]+[(.48*math.cos(i*math.pi/12),.015,.79+.48*math.sin(i*math.pi/12)) for i in range(13)]
mesh('Vidrio',verts,[tuple(range(len(verts))),tuple(reversed(range(len(verts))))],glass)
for x in [-.22,0,.22]:rod((x,-.025,.04),(x,-.025,.82),.015,brass)
rod((-.44,-.026,.42),(.44,-.026,.42),.013,brass)
for s in (-1,1):
    rod((0,-.025,.82),(s*.27,-.025,1),.019,brass);rod((s*.27,-.025,1),(0,-.025,1.23),.019,brass)
finish('VentanalDeNara')
# Mesa de dos puestos; las patas torneadas permiten reconocerla desde el lado de Nara.
for j in range(5):box('Tabla',(1.62,.162,.075),(0,(j-2)*.166,.77),trim if j%3==1 else oak)
for x in [-.63,.63]:
    for y in [-.31,.31]:
        for low,high,ra,rb in [(0,.08,.058,.069),(.08,.28,.046,.040),(.28,.36,.055,.071),(.36,.7,.037,.068),(.7,.75,.076,.076)]:
            cone('Pata',ra,rb,high-low,(x,y,(high+low)/2),oak,12)
    box('Travesaño',(.074,.66,.08),(x,0,.28),trim)
box('Tirante',(1.31,.05,.085),(0,0,.29),oak);finish('MesaDeLasDosTazas')
# Loza abierta: perfil exterior e interior y asa en C.
profile=[(.062,0),(.072,.014),(.083,.111),(.079,.122),(.068,.121),(.060,.02),(.01,.017)]
vs=[];faces=[];n=32
for r,z in profile:
    vs.extend([(r*math.cos(i*math.tau/n),r*math.sin(i*math.tau/n),z) for i in range(n)])
for j in range(len(profile)-1):
    for i in range(n):faces.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
mesh('Loza',vs,faces,glaze)
for i in range(12):
    a=-math.pi/2 + i*math.pi/12;b=a+math.pi/12
    rod((.078+.045*math.cos(a),0,.069+.045*math.sin(a)),(.078+.045*math.cos(b),0,.069+.045*math.sin(b)),.009,glaze)
ring(.078,.0024,(0,0,.108),brass);finish('TazaDelTaller')
# Las tablillas tienen tres relieves distintos legibles al acercarse.
for sign in range(3):
    box('Tablilla',(.34,.045,.41),(0,0,.205),oak,.026)
    if sign==0:
        for delta in [-.062,0,.062]:
            for k in range(7):
                x1=-.12+k*.035;x2=x1+.035
                rod((x1,-.038,.21+delta+.024*math.sin(k*.8)),(x2,-.038,.21+delta+.024*math.sin((k+1)*.8)),.013,brass)
    if sign==1:
        for k in range(20):
            a=k*.46;b=a+.46;r=.01+k*.005;t=r+.005
            rod((r*math.cos(a),-.039,.21+r*math.sin(a)),(t*math.cos(b),-.039,.21+t*math.sin(b)),.013,brass)
    if sign==2:
        for d in (-.055,.055):
            for k in range(10):
                a=k*math.pi/10;b=(k+1)*math.pi/10
                rod((d+.056*math.cos(a),-.037,.13+.14*math.sin(a)),(d+.056*math.cos(b),-.037,.13+.14*math.sin(b)),.012,brass)
    finish(('TablaOndas','TablaEspiral','TablaArcos')[sign])
# Carcasa del soporte portátil con anillas y asidero.
cone('Base',.24,.21,.095,(0,0,.05),iron)
cone('Vaso',.17,.12,.25,(0,0,.22),brass)
for r,z in ((.19,.105),(.17,.18),(.14,.3)):ring(r,.016,(0,0,z),brass)
ring(.092,.013,(0,0,.41),iron,True);finish('SoportePortatil')
# Losa y carpintería modular con huellas, travesaños y espigas diferenciables desde TER.
for j in range(4):
    cuts=[-1,-.28,.29,1] if j%2==0 else [-1,-.59,.08,.66,1]
    for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
        box("Laja",(b-a-.007,.493,.083),((a+b)/2,-.75+j*.5,-.045),stone[(j+2*i)%5],.013)
finish("LosasDelTaller")
box("Viga",(.15,.15,2),(0,0,1),oak);box("Zapata",(.22,.22,.115),(0,0,.08),iron);finish("ParDeRoble")
for x in (-.21,.21):
    for y in (-.2,.2):rod((x*1.2,y*1.2,.03),(x,y,.47 if y<0 else 1.01),.032,oak)
for j in range(4):box("Asiento",(.49,.11,.053),(0,-.18+.12*j,.47),trim)
for z in (.74,.91):box("Respaldo",(.49,.063,.105),(0,.20,z),oak)
finish("SillaDeNara")
for x in (-.22,0,.22):
    cone("Vidrio",.084,.083,.21,(x,0,.107),glass)
    cone("Tapa",.094,.092,.029,(x,0,.225),oak)
    ring(.082,.008,(x,0,.176),brass)
finish("Conservas")
for i in range(2):
    box("Listón de jamba",(.039,.068,.49),((i*2-1)*.335,0,0),trim)
    box("Listón de dintel",(.71,.075,.043),(0,0,(i*2-1)*.242),oak)
finish("MarcoDelRetrato")
bpy.ops.wm.save_as_mainfile(filepath=str(root/'estancia-de-nara-v2.blend'),compress=True)
bpy.ops.export_scene.fbx(filepath=str(root/'EstanciaDeNara.fbx'),object_types={'MESH'},use_selection=False,
                        axis_forward='-Z',axis_up='Y',apply_scale_options='FBX_SCALE_ALL',bake_space_transform=True,add_leaf_bones=False,bake_anim=False)
