"""Blender en segundo plano: blender -b -P carpinteria.py -- <carpeta de los recursos de Unity>.
Piezas originales en metros de juego, agrupadas por su función. No se exportan cuerpos físicos.
"""
import bpy
import bmesh
import numpy as np
from math import sin, cos, pi, exp, sqrt, atan2
from mathutils import Vector
from pathlib import Path
import sys
import random

dest = Path(sys.argv[sys.argv.index('--')+1]).resolve()
dest.mkdir(parents=True,exist_ok=True)
random.seed(132)
bpy.ops.wm.read_factory_settings(use_empty=True)

palette = {"Nogal":"614436","Avellana":"9b6845","Miel":"bd875c","Taracea":"dbad6e","Loza":"66887b","Lacre":"a6534a",
           "Hierro":"554e52","Lino":"e4cdb0","Costura":"bcaa91","Trigo":"c2a26a","Salvia":"72856d","Tinta":"414858",
           "Arcilla":"c28162","Vidrio":"7197a1","Nube":"bcd2bf","Bosque":"58766c","Lana":"fffbf3","Hebra":"aa805c"}
mats={}
for n,v in palette.items():
    m=bpy.data.materials.new(n)
    m.diffuse_color=tuple(int(v[i:i+2],16)/255 for i in (0,2,4))+(1,)
    mats[n]=m

def U(p):return Vector((-p[0],-p[2],p[1]))
def new_mesh(n, vs, faces, mat, smooth=False, fix=True):
    mesh=bpy.data.meshes.new(n); mesh.from_pydata([U(p) for p in vs],[],faces)
    if fix:
        bm=bmesh.new(); bm.from_mesh(mesh); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(mesh); bm.free()
    obj=bpy.data.objects.new(n,mesh);bpy.context.collection.objects.link(obj);mesh.materials.append(mats[mat])
    for f in mesh.polygons:f.use_smooth=smooth
    return obj
def beam(a,b,r,mat,r1=None,n=8):
    p,q=Vector(a),Vector(b);axis=(q-p).normalized();u=axis.orthogonal().normalized();v=axis.cross(u);r1=r if r1 is None else r1
    vs=[center + rad*(u*cos(2*pi*i/n)+v*sin(2*pi*i/n)) for center,rad in ((p,r),(q,r1)) for i in range(n)]
    faces=[tuple(range(n)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return new_mesh("Junquillo",vs,faces,mat)
def box(c,dim,mat,bevel=.009):
    a=np.array(c);d=np.array(dim)*.5
    vs=[a+d*[i,j,k] for i in (-1,1) for j in (-1,1) for k in (-1,1)]
    f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    o=new_mesh("Tabla",vs,f,mat)
    if bevel:
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.bevel(bm,geom=list(bm.edges),offset=min(bevel,min(d)*.68),segments=2,affect='EDGES')
        bm.to_mesh(o.data);bm.free()
    return o
def turned(x,z,profile,mat,n=14):
    vs=[(x+r*cos(i*2*pi/n),y,z+r*sin(i*2*pi/n)) for y,r in profile for i in range(n)]
    fs=[tuple(range(n)),tuple(range(len(vs)-n,len(vs)))]
    fs.extend((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for i in range(n) for j in range(len(profile)-1))
    return new_mesh("Torneado",vs,fs,mat)
def ellipse(c,rad,mat):
    x,y,z=c; a,b,h=rad
    n=18;ks=10
    vs=[(x+a*cos(i*2*pi/n)*cos(t*pi/ks),y+b*sin(t*pi/ks),z+h*sin(i*2*pi/n)*cos(t*pi/ks)) for t in range(-ks//2+1,ks//2) for i in range(n)]
    fs=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for i in range(n) for j in range(ks-2)]
    vs += [(x,y-b,z),(x,y+b,z)]
    fs += [(i,(i+1)%n,len(vs)-2) for i in range(n)]+[((ks-2)*n+i,(ks-2)*n+(i+1)%n,len(vs)-1) for i in range(n)]
    return new_mesh("Óvalo",vs,fs,mat,True)
def extrude(poly,z,thick,mat):
    vs=[(x,y,z+side) for side in (0,thick) for x,y in poly]; n=len(poly)
    return new_mesh("Perfil",vs,[tuple(range(n)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],mat)
def finish(n):
    obs=[o for o in bpy.context.scene.objects if o.name not in done]
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join()
    o=bpy.context.object;o.name=n;o.data.name=n;done.add(n);return o
done=set()

# Cama de nogal: travesaños con espigas, postes torneados y una bellota de taracea en el cabecero.
for x in (-.345,.345):
    for z,ishead in ((-.555,True),(.555,False)):
        h=.69 if ishead else .385
        profile=[(.008,.045),(.028,.058),(.05,.045),(.105,.039),(.125,.049),(.145,.042),(h-.107,.042),(h-.092,.056),(h-.073,.042),(h-.06,.041),(h-.041,.057),(h-.016,.044),(h,.013)]
        turned(x,z,profile,"Avellana")
    box((x,.158,0),(.069,.102,1.10),"Nogal")
    box((x,.196,0),(.075,.020,1.085),"Miel")
    for z in (-.485,.485):
        beam((x-.037,.16,z),(x+.037,.16,z),.014,"Taracea")
for z in (-.546,.55):box((0,.163,z),(.68,.109,.054),"Avellana")
for i in range(7):box((0,.195,-.43+i*.142),(.65,.024,.072),"Miel")
head=[(-.34,.23),(-.34,.54),(-.235,.55),(-.182,.582),(-.145,.616),(-.098,.637),(0,.653),(.098,.637),(.145,.616),(.182,.582),(.235,.55),(.34,.54),(.34,.23)]
extrude(head,-.566,.05,"Avellana")
for a,b in zip(head[1:-2],head[2:-1]):
    beam((a[0],a[1],-.544),(b[0],b[1],-.544),.014,"Miel")
# Tallos y bellotas grabados; se dibujan en la cara que mira al colchón.
for side in (-1,1):
    for i in range(9):
        x=i*.028*side; u=(i+1)*.028*side
        beam((x,.465+.065*(i/9)**1.4,-.513),(u,.465+.065*((i+1)/9)**1.4,-.513),.0038,"Taracea")
    for i in (2,4,6):
        x=i*.028*side; y=.465+.065*(i/9)**1.4
        beam((x,y,-.513),(x+.022*side,y+.033,-.513),.008,"Taracea",.001)
ellipse((0,.506,-.511),(.024,.032,.005),"Taracea")
box((0,.527,-.511),(.052,.008,.010),"Miel")
# Colchón y almohada de lienzo, con cantos redondos y ribete.
box((0,.247,-.003),(.648,.13,1.042),"Lino",.057)
box((0,.235,-.003),(.653,.010,1.044),"Costura",.004)
# Contorno de lino relleno: costura estirada en las cuatro puntas y bombeo con dos pliegues de presión.
vs=[]; layers=[(.02,.374),(.45,.369),(.78,.354),(1,.327),(.97,.317),(.62,.306),(.02,.305)]
for radius,height in layers:
    for i in range(48):
        a=i*2*pi/48;c=cos(a);sn=sin(a)
        x=(1 if c>=0 else -1)*abs(c)**.55*.266*radius
        z=(1 if sn>=0 else -1)*abs(sn)**.63*.15*radius
        dimple=.011*exp(-((x-.035)/.09)**2-((z+.023)/.07)**2)
        yy=height-dimple+.007*sin(3*a+.5)*radius+.003*cos(7*a)*radius
        vs.append((x,yy,-.367+z))
fs=[tuple(range(48)),tuple(range(len(vs)-48,len(vs)))]
fs += [(j*48+i,j*48+(i+1)%48,(j+1)*48+(i+1)%48,(j+1)*48+i) for i in range(48) for j in range(len(layers)-1)]
new_mesh("Almohada mullida",vs,fs,"Lino",True)
for i in range(48):beam(vs[3*48+i],vs[3*48+(i+1)%48],.0038,"Costura",n=5)
finish("Lecho")
# Una sola piel de manta con UV que no se desplazan al tirar de ella. Los bordes caen a cada costado.
nx,nt=36,27
def cloth(v,t,worn):
    mag=abs(v);side=1 if v>=0 else -1; drape=max(0,(mag-.73)/.27)
    x=side*(.322*min(1,mag/.73)+.049*drape)
    z=.546-(.410+.416*worn)*t + .012*sin(7*v+3*t)*t+.009*cos(9*v)*(1-t)
    fold=.008*cos(13*v+4*t)+.005*sin(19*v-6*t)
    y=.347 - .168*drape**1.22 + fold + .008*sin(8*t)*(1-drape) - .108*max(0,1-t/.083)**1.25
    dome=exp(-((x+.017)/.236)**2*1.22)*(.10+.216*exp(-((z-.071)/.34)**2))
    y+=worn*dome + .009*exp(-((t-.92)/.045)**2)
    return (x,y,z)
vs=[cloth(-1+2*i/nx,j/nt,0) for j in range(nt+1) for i in range(nx+1)]
faces=[(j*(nx+1)+i,(j+1)*(nx+1)+i,(j+1)*(nx+1)+i+1,j*(nx+1)+i+1) for j in range(nt) for i in range(nx)]
o=new_mesh("Manta",vs,faces,"Lana",True,False);o.name=o.data.name="Manta";done.add(o.name)
# Las normales deben mirar arriba por la cara de la manta incluso al dormir.
if np.mean([p.normal.z for p in o.data.polygons])<0: o.data.flip_normals()
uv=o.data.uv_layers.new(name="Telar")
for loop in o.data.loops:uv.data[loop.index].uv=(loop.vertex_index%(nx+1)/nx,loop.vertex_index//(nx+1)/nt)
o.shape_key_add(name="Basis");k=o.shape_key_add(name="Arropar")
for j in range(nt+1):
    for i in range(nx+1):k.data[j*(nx+1)+i].co=U(cloth(-1+2*i/nx,j/nt,1))

# Ventana oriental. Marco, vidrios, paisaje de azogue y crucetas. El modelo se orienta con su frente hacia -Z.
box((0,0,.01),(.83,.76,.035),"Nogal")
box((0,0,-.014),(.70,.64,.022),"Vidrio")
for i in range(3):
    z=-.032-i*.003
    poly=[(-.345,-.31),(-.345,-.08-i*.045)]+[(u/10*.69-.345,-.04-i*.072+.055*sin(u*1.09+i)) for u in range(1,11)]+[(.345,-.31)]
    extrude(poly,z,.002,"Bosque" if i!=1 else "Loza")
for x in (-.392,.392):box((x,0,-.042),(.073,.79,.088),"Avellana")
for y in (-.362,.362):box((0,y,-.045),(.84,.067,.087),"Miel")
box((0,-.407,-.064),(.938,.048,.18),"Avellana")
box((0,0,-.050),(.031,.657,.032),"Nogal");box((0,0,-.050),(.734,.031,.032),"Nogal")
finish("Marco")
# Cada hoja tiene su origen sobre la bisagra. La segunda se monta reflejada.
for i in range(3):box((.06+.119*i,0,0),(.116,.659,.028),("Salvia","Loza","Salvia")[i])
for y in (-.225,.225):box((.175,y,-.021),(.35,.047,.035),"Avellana")
beam((.03,-.207,-.032),(.323,.205,-.032),.023,"Miel",n=4)
for y in (-.23,.23):box((.068,y,-.046),(.113,.022,.014),"Hierro")
box((.299,-.045,-.043),(.077,.018,.023),"Taracea")
finish("Postigo")
# Muestrario del paño. El selector queda bajo las muestras del muro norte y alejado de Dormir.
for i,mat in enumerate(("Loza","Lacre","Trigo")):
    x=(i-1)*.135
    box((x,-.055,-.035),(.109,.208,.026),mat,.013)
    box((x,-.115,-.050),(.101,.018,.006),"Lino")
beam((-.25,.085,0),(.25,.085,0),.018,"Miel")
for x in(-.21,.21):beam((x,.08,.01),(x,.19,.065),.012,"Avellana")
finish("Muestras")

# Decoración de paredes, sin objetos sólidos en el camino al umbral.
# Tabla corrida de cabecero sobre el zócalo y peinazo de esquinas.
for x in (-1.98,-1.77,-1.56,-1.35,-1.14,-.93,-.72,-.51):
    box((x,.335,-1.625),(.203,.508,.041), "Avellana" if int((x+2)*10)%3 else "Miel")
box((-1.24,.602,-1.605),(1.735,.053,.072),"Nogal")
for z in (-1.49,-1.272,-1.054,-.836,-.618,-.4,-.182,.036,.254,.472,.69,.908,1.126,1.344):
    box((-2.112,.335,z),(.041,.508,.211),"Avellana")
box((-2.086,.601,-.07),(.075,.054,3.19),"Miel")
# Repisa en el muro tras la cama, cántaros torneados y un manojo de lavanda y salvia.
box((-2.04,1.13,-.71),(.238,.052,1.22),"Miel")
for z in (-1.13,-.27):
    beam((-2.105,.916,z),(-1.94,1.11,z),.026,"Nogal",n=4)
for z,h,clr in ((-.382,.218,"Loza"),(-.65,.163,"Arcilla"),(-.937,.23,"Salvia")):
    turned(-2.008,z,[(1.155,.05),(1.162,.062),(1.18,.063),(1.155+h*.47,.087),(1.155+h*.83,.044),(1.155+h*.91,.044),(1.155+h,.055),(1.155+h+.01,.048)],clr,16)
    if clr=="Salvia":
        for i in range(9):
            end=(-2.008+random.uniform(-.053,.053),1.61+random.uniform(-.08,.09),z+random.uniform(-.095,.095))
            beam((-2.008,1.39,z),end,.004,"Salvia",.001)
            for j in range(3):ellipse((end[0]-.006,end[1]-.015*j,end[2]+.004),(.011,.018,.009),"Lacre" if i%3 else "Trigo")
# Pequeño grabado de una hoja enmarcado junto a la puerta, con clavija y cordel.
box((-1.15,1.04,-1.616),(.455,.375,.032),"Nogal")
box((-1.15,1.04,-1.591),(.405,.324,.018),"Taracea")
box((-1.15,1.04,-1.578),(.361,.281,.010),"Lino")
for a,b in [((-.155,-.103),(.08,.093)),((-.081,-.04),(-.101,.041)),((-.034,-.002),(.034,-.013)),((.027,.049),(.015,.098))]:
    beam((-1.15+a[0],1.04+a[1],-1.565),(-1.15+b[0],1.04+b[1],-1.565),.006,"Salvia",.002)
for x in (-1.34,-.96):beam((x,1.22,-1.608),(-1.15,1.34,-1.614),.005,"Hebra")
# Alfombra de yute con guardas, sobre el suelo físico, al pie de la cama.
box((-.49,.051,-.65),(.61,.012,1.03),"Trigo")
for z in (-1.115,-1.078,-.222,-.185):box((-.49,.059,z),(.59,.004,.017),"Salvia")
for i in range(27):
    x=-.78+i*.022
    for z,sg in ((-1.168,-1),(-.132,1)):
        beam((x,.052,z),(x+.005*sin(i),.048,z+sg*.033),.0035,"Lino",.002)
# Perchero de madera, delantal en el taller, dos cuencos y un libro cerrado en la mesa.
box((1.38,1.03,-1.586),(.69,.087,.065),"Avellana")
for x in (1.15,1.38,1.61):beam((x,1.01,-1.56),(x,1.07,-1.485),.016,"Miel")
extrude([(1.06,.53),(1.26,.53),(1.23,.77),(1.206,.91),(1.13,.91),(1.1,.78)],-1.56,.02,"Loza")
for x in (1.13,1.205):beam((x,.91,-1.54),(1.15,1.066,-1.487),.008,"Lino")
# Útiles de Brumo: cepillo de desbastar con hierro oblicuo, maza de haya y una sierra colgada.
box((.905,.792,1.45),(1.39,.046,.33),"Avellana")
for x in (.345,1.47):beam((x,.608,1.597),(x,.779,1.326),.026,"Nogal",n=4)
box((.57,.853,1.452),(.478,.074,.158),"Miel",.018)
box((.567,.820,1.452),(.485,.011,.164),"Hierro",.005)
extrude([(.52,.883),(.568,1.019),(.594,1.022),(.554,.883)],1.396,.106,"Hierro")
extrude([(.553,.886),(.581,.965),(.604,.973),(.578,.886)],1.412,.076,"Nogal")
turned(.39,1.45,[(.888,.025),(.901,.025),(.921,.018),(.945,.029),(.963,.033),(.973,.02)],"Nogal",12)
for a,b,r in [((.669,.89),(.684,.948),.014),((.684,.948),(.719,.979),.018),((.719,.979),(.755,.963),.018),((.755,.963),(.715,.90),.017)]:
    beam((a[0],a[1],1.452),(b[0],b[1],1.452),r,"Nogal")
beam((1.006,.839,1.355),(1.348,.88,1.478),.017,"Taracea",.022,n=10)
box((1.36,.887,1.48),(.151,.132,.198),"Avellana",.019)
box((1.36,.950,1.48),(.019,.012,.054),"Nogal")
# La hoja de la sierra y los dientes comparten sección. El hueco de la empuñadura queda libre.
teeth=[(.358,1.275),(.96,1.29),(.979,1.216)]
for i in range(24):
    x=.955-i*.025
    y=1.207+(23-i)*.0002
    teeth += [(x+.009,y-.012),(x,y+.002)]
teeth += [(.356,1.218)]
extrude(teeth,1.523,.010,"Hierro")
for a,b in [((.946,1.254),(1.023,1.33)),((1.023,1.33),(1.157,1.308)),((1.157,1.308),(1.104,1.193)),((1.104,1.193),(.95,1.233))]:
    beam((a[0],a[1],1.526),(b[0],b[1],1.526),.021,"Miel",n=9)
beam((1.078,1.33,1.58),(1.078,1.328,1.505),.009,"Hierro")
# Farol del escritorio: la llama y su luz ya forman parte de la mesa. Solo se añade el armazón.
lx,lz=1.15,.70
turned(lx,lz,[(.321,.071),(.329,.087),(.341,.082),(.352,.066)],"Hierro",8)
turned(lx,lz,[(.467,.071),(.477,.086),(.483,.082),(.507,.053),(.514,.044),(.523,.042)],"Miel",8)
for i in range(4):
    a=pi/4+i*pi/2
    beam((lx+.066*cos(a),.346,lz+.066*sin(a)),(lx+.070*cos(a),.471,lz+.070*sin(a)),.005,"Hierro",n=5)
for i in range(9):
    a=pi*i/9;b=pi*(i+1)/9
    beam((lx+.044*cos(a),.521+.049*sin(a),lz),(lx+.044*cos(b),.521+.049*sin(b),lz),.0045,"Hierro",n=6)
finish("Ajuar")
bpy.ops.export_scene.fbx(filepath=str(dest/"AjuarHuesped.fbx"),object_types={'MESH'},apply_scale_options="FBX_SCALE_ALL",
                         axis_forward="-Z",axis_up="Y",bake_space_transform=True,bake_anim=False,use_mesh_modifiers=False)
# Paño original de telar: sarga, guardas de rombos y flores de seis puntas. La trama sirve a las tres tinturas.
xx,yy=np.meshgrid((np.arange(512)+.5)/512,(np.arange(512)+.5)/512)
base=np.zeros((512,512,3))+(.64,.85,.83)
wave=.028*np.sin(2*pi*(xx*96+yy*2))+.016*np.sin(2*pi*(yy*152+xx*3))+.024*np.cos(2*pi*(xx*13-yy*14))**8
base+=wave[:,:,None]
def ink(mask,color):
    global base
    base=np.where(mask[:,:,None],color,base)
edge=np.minimum(xx,1-xx)
for k in (.034,.071,.109):ink(abs(edge-k)<.006,(.90,.88,.69))
for k in (.085,.165,.835,.915):ink(abs(yy-k)<.009,(.94,.84,.60))
for k in (.126,.875):
    dx=abs(((xx*12+.5)%1)-.5);dy=abs((yy-k)*10)
    ink(abs(dx+dy-.38)<.055,(.87,.81,.63))
for row in range(3):
    v=.295+.20*row
    for col in range(6):
        a=(xx-(.15+.14*col+(.035 if row%2 else 0)))/.017;b=(yy-v)/.025
        mask=(abs(a)+abs(b)<1.1) | ((abs(abs(a)-.76)+abs(abs(b)-.62))<.38)
        ink(mask,(.91,.87,.68))
def png(name,arr):
    im=bpy.data.images.new(name,width=512,height=512,alpha=True,is_data=True)
    im.colorspace_settings.name='Non-Color'
    px=np.ones((512,512,4),np.float32);px[:,:,:3]=np.clip(arr,0,1);im.pixels.foreach_set(px.ravel());im.filepath_raw=str(dest/(name+".png"));im.file_format='PNG';im.save()
png("Paño de telar",base)
# Vetas continuas: crecimiento, remolinos de nudos y fibras de la madera pulida.
phase=2*pi*(16*yy+1.4*np.sin(2*pi*xx)+.42*np.sin(4*pi*xx+2*pi*yy))
g=.90+.035*np.sin(phase)-.095*(np.cos(phase)**8)+.019*np.sin(5*phase+2*pi*xx)
png("Veta de avellano",np.stack([g+.029,g,g-.023],axis=-1))
