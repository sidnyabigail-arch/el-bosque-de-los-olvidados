"""Taller de las mechas y sótano de la casa comunal. Un objeto seleccionable por pieza."""
from pathlib import Path
from math import pi, sin, cos
import bpy
from mathutils import Vector

out=Path(__file__).resolve().parent
name="RedDeValdara"
if any((out/(name+ext)).exists() for ext in (".blend",".fbx")):
    raise FileExistsError("La siguiente versión se guarda en otra carpeta.")
bpy.ops.wm.read_factory_settings(use_empty=True)
colors={"Roble":(.27,.115,.055),"Nogal":(.13,.062,.038),"Hierro":(.16,.19,.21),
    "Arcilla":(.6,.28,.12),"Oreja":(.69,.37,.26),"Marfil":(.77,.67,.52),"Tinta":(.074,.052,.045),
    "Celeste":(.16,.36,.42),"Ciruela":(.37,.17,.27),"Laton":(.68,.45,.17),"Luz":(.98,.70,.22),
    "Raiz":(.80,.78,.68),"Piedra":(.38,.37,.41),"Papel":(.76,.66,.46)}
materials={}
for key,c in colors.items():
    m=bpy.data.materials.new(key);m.diffuse_color=(*c,1);materials[key]=m
bits=[]
def finish(n):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in bits: ob.select_set(True)
    bpy.context.view_layer.objects.active=bits[0]
    bpy.ops.object.join()
    ob=bpy.context.object
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    ob.name=ob.data.name=n
    bits.clear()
def add(color):
    ob=bpy.context.object;ob.data.materials.append(materials[color]);bits.append(ob);return ob
def cube(p,s,c,b=.025):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p)
    ob=add(c);ob.dimensions=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    m=ob.modifiers.new("Cantos","BEVEL");m.width=b;m.segments=1;bpy.ops.object.modifier_apply(modifier=m.name)
    return ob
def egg(p,s,c):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,location=p)
    ob=add(c);ob.scale=s;return ob
def rod(a,b,r,rr,c,n=8):
    a,b=Vector(a),Vector(b);v=b-a
    bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=r,radius2=rr,depth=v.length,location=(a+b)/2)
    ob=add(c);ob.rotation_euler=v.to_track_quat("Z","Y").to_euler();return ob
def loop(p,r,t,c):
    bpy.ops.mesh.primitive_torus_add(major_segments=24,minor_segments=5,major_radius=r,minor_radius=t,location=p)
    return add(c)
for i in range(12):
    for j in range(9):
        cube(((i-5.5)*.75,(j-4)*.86,-.09),(.746,.856,.16),"Piedra",.018)
finish("SueloDeSillar")
for i in range(9):
    cube(((i-4)*.98,0,.17),(.965,.27,.34),"Piedra")
    cube(((i-4)*.98,0,.51),(.963,.24,.32),"Piedra")
cube((0,0,.74),(8.92,.28,.14),"Roble")
for x in (-4,0,4):
    cube((x,0,1.26),(.22,.29,1.40),"Nogal");rod((x,0,.87),(x+.42,0,1.44),.065,.065,"Roble")
finish("MuroDelSotano")
for i in range(7):
    a=i*pi*2/7
    rod((cos(a)*.48,sin(a)*.39,.021),(cos(a)*.14,sin(a)*.12,.36),.065,.079,"Raiz")
    rod((cos(a)*.66,sin(a)*.52,.013),(cos(a)*.48,sin(a)*.39,.021),.015,.065,"Raiz")
rod((0,0,.22),(.03,-.02,.59),.135,.081,"Raiz")
finish("NudoDeRetorno")
for j,z in enumerate((.09,.18,.37)):
    loop((0,0,z),.22-j*.026,.038,"Laton")
rod((0,0,.045),(0,0,.43),.186,.124,"Hierro")
finish("ConduccionDeCobre")
for s in (-1,1):
    for t in (-1,1): cube((s*.55,t*.31,.31),(.13,.13,.62),"Nogal")
for i in range(4): cube((0,(i-1.5)*.19,.66),(1.38,.179,.103),"Roble")
cube((0,0,.738),(1.2,.56,.015),"Papel")
for x,y in ((-.37,.02),(.37,.22)):
    rod((0,-.22,.759),(x,y,.763),.017,.017,"Celeste")
    rod((x,y,.76),(x,y,.89),.025,.016,"Laton")
finish("TableroDeDefensa")
for x in (-.19,.19): rod((x,0,0),(x,0,.7),.044,.037,"Nogal")
cube((0,0,.50),(.46,.07,.42),"Roble")
cube((0,-.042,.51),(.34,.012,.28),"Papel")
for i in range(3):cube((-.015,-.052,.584-.055*i),(.20-i*.024,.008,.011),"Tinta",.002)
finish("ListaDeMechas")
loop((0,0,.025),.77,.036,"Luz")
for k in range(8):
    a=k*pi/4;rod((.68*cos(a),.68*sin(a),.028),(.48*cos(a),.48*sin(a),.028),.027,.008,"Luz")
finish("AvisoDelConducto")
# Hueco y hojas independientes para las voces de la maestra y la aprendiz.
cube((0,.02,.90),(1.04,.16,.86),"Nogal")
for x in (-.53,.53): cube((x,-.09,.90),(.11,.16,1.06),"Roble")
for h in (.39,1.43):cube((0,-.09,h),(1.18,.16,.12),"Roble")
cube((0,-.19,.37),(1.34,.34,.09),"Piedra")
for x in (-.32,0,.32):cube((x,-.097,.90),(.032,.026,.89),"Laton")
for x in (-.28,.28):
    for z in (.68,1.12): cube((x,-.084,z),(.48,.025,.38),"Papel")
finish("VentanaDeOficio")
for j in range(4):cube(((j+.5)*.123,-.02,.0),(.120,.095,.88),"Roble")
for z in (-.29,.29):cube((.25,-.095,z),(.49,.07,.072),"Nogal")
rod((.05,-.155,-.30),(.44,-.155,.30),.029,.029,"Hierro")
for z in (-.29,.29):loop((.035,-.08,z),.028,.009,"Laton")
finish("HojaDeLaVentana")
# El fleje del farol queda abierto en la cara del remache para que se lea su torsión en la mesa.
radius = .19
points = [(radius * cos(a * pi / 180), radius * sin(a * pi / 180), 0) for a in range(-62, 243, 14)]
for start, end in zip(points, points[1:]):
    rod(start, end, .027, .027, "Laton")
for x, y, z in (points[0], points[-1]):
    cube((x, y - .024, z), (.068, .114, .056), "Hierro")
    rod((x, y - .044, -.025), (x, y - .044, .033), .021, .021, "Laton")
finish("AbrazaderaDelFarol")
bpy.ops.wm.save_as_mainfile(filepath=str(out/(name+".blend")))
bpy.ops.export_scene.fbx(filepath=str(out/(name+".fbx")),object_types={'MESH'},mesh_smooth_type='FACE',apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',bake_space_transform=True,bake_anim=False)
