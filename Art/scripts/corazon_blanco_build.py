"""Santuario editable del Corazón Blanco; ejecutado en Blender por MCP.

Geometría de autoría y figuras provisionales, no un nivel de Unity optimizado.
No elimina ni modifica escenas anteriores del archivo de entrada.
"""
import bpy
import bmesh
import math
import random
import json
from pathlib import Path
from mathutils import Vector, Quaternion

OUT = Path('/home/usuario/Projects/Game/Art/CorazonBlanco/concepto-v1')
R = random.Random(2711)
SCENE = bpy.data.scenes.new('CorazonBlanco_Concepto_v1')
bpy.context.window.scene = SCENE
SCENE.unit_settings.system = 'METRIC'
SCENE.unit_settings.scale_length = 1.0
COLS = {}
for key, label in [
    ('ground', '01_Terreno_y_agua'), ('stone', '02_Arena_caminos_y_ruinas'),
    ('tree', '03_Arbol_blanco_y_raices'), ('anchors', '04_Tres_arraigos'),
    ('props', '05_Faroles_y_refugios'), ('plants', '06_Vegetacion'),
    ('forest', '07_Bosque_perimetral'), ('actors', '08_Figuras_provisionales'),
    ('render', '09_Camara_y_luces'), ('reference', '00_Referencia')]:
    c = bpy.data.collections.new(label)
    SCENE.collection.children.link(c)
    COLS[key] = c


def material(name, color, rough=0.8, metallic=0.0, emission=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metallic
    if emission:
        bs.inputs['Emission Color'].default_value = (*color, 1)
        bs.inputs['Emission Strength'].default_value = emission
    return m


STONE = [material('Piedra_caliza_%02d' % i, c) for i,c in enumerate([
    (.34,.32,.28),(.43,.39,.33),(.29,.31,.30),(.39,.37,.33),(.48,.43,.36)])]
GROUND = [material('Tierra_bosque',(.13,.19,.145)), material('Tierra_humeda',(.07,.12,.10))]
BARK = [material('Corteza_marfil',(.72,.67,.56)), material('Corteza_perla',(.88,.78,.66)), material('Corteza_sombra',(.45,.47,.44))]
LEAVES = [material('Hojas_blancas_%02d' % i,c,emission=.025) for i,c in enumerate([
    (.79,.61,.55),(.96,.86,.72),(.60,.32,.48),(.82,.52,.64),(.60,.58,.67),(.98,.91,.79)])]
FOREST = [material('Follaje_bosque_%02d' % i,c) for i,c in enumerate([
    (.035,.12,.13),(.06,.18,.17),(.10,.23,.20),(.12,.27,.23),(.055,.14,.18)])]
DARKWOOD = material('Corteza_bosque',(.12,.085,.065))
WOOD = material('Madera_envejecida',(.25,.13,.075))
WOOD_LIGHT = material('Madera_cantos',(.39,.23,.11))
GOLD = material('Laton_antiguo',(.66,.36,.075),rough=.36,metallic=.65)
GLOW = material('Luz_miel', (1,.48,.09),rough=.25,emission=3.2)
RUNE = material('Runas_ambar', (1,.64,.20),rough=.45,emission=1.0)
PURPLE = material('Eco_violeta',(.33,.15,.75),emission=1.0)
WATER = material('Agua_azul_verde',(.055,.25,.28),rough=.17,metallic=.32)
FOAM = material('Espuma_clara',(.54,.78,.76),rough=.3,emission=.08)
MOSS = [material('Musgo_%d'%i,c) for i,c in enumerate([(.12,.25,.14),(.20,.32,.15),(.10,.20,.12)])]
FLOWERS = [material('Flores_%d'%i,c) for i,c in enumerate([(.45,.25,.66),(.69,.45,.79),(.89,.85,.67),(.82,.69,.74)])]
BLACK = material('Gato_carbon',(.018,.025,.028))
SCARF = material('Bufanda_burdeos',(.30,.035,.065))
WHITE = material('Pelaje_Nara',(.70,.67,.58))
CLOAK = material('Abrigo_Nara',(.19,.08,.18))
EYE = material('Ojos_ambar',(.95,.53,.08),rough=.25,emission=.3)

bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)
ICO_V = [v.co.copy() for v in bm.verts]
bm.verts.ensure_lookup_table()
for n,v in enumerate(bm.verts): v.index=n
ICO_F = [tuple(v.index for v in f.verts) for f in bm.faces]
bm.free()
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
ROUND_V=[v.co.copy() for v in bm.verts]
bm.verts.ensure_lookup_table()
for n,v in enumerate(bm.verts):v.index=n
ROUND_F=[tuple(v.index for v in f.verts) for f in bm.faces]
bm.free()


class Batch:
    def __init__(self,name,mats,col):
        self.name,self.mats,self.col=name,mats,col
        self.v=[];self.f=[];self.mi=[]
    def mesh(self,verts,faces,mat=0):
        offset=len(self.v)
        self.v.extend(tuple(v) for v in verts)
        self.f.extend(tuple(offset+i for i in f) for f in faces)
        self.mi.extend([mat]*len(faces))
    def cube(self,p,s,mat=0,angle=0):
        x,y,z=(v*.5 for v in s)
        points=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
        ca,sa=math.cos(angle),math.sin(angle)
        points=[(p[0]+a*ca-b*sa,p[1]+a*sa+b*ca,p[2]+c) for a,b,c in points]
        self.mesh(points,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
    def ico(self,p,s,mat=0,q=None,rounded=False):
        template=ROUND_V if rounded else ICO_V
        points=[Vector((v.x*s[0],v.y*s[1],v.z*s[2])) for v in template]
        if q: points=[q@v for v in points]
        self.mesh([v+Vector(p) for v in points],ROUND_F if rounded else ICO_F,mat)
    def tube(self,points,radii,mat=0,sides=9):
        pts=[Vector(p) for p in points]; verts=[]; faces=[]
        for i,p in enumerate(pts):
            tangent=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
            ref=Vector((0,0,1)) if abs(tangent.z)<.92 else Vector((1,0,0))
            u=tangent.cross(ref).normalized();v=tangent.cross(u).normalized()
            for j in range(sides):
                a=2*math.pi*j/sides
                rr=radii[i]*(1+.055*math.sin(j*2.7+i*.8))
                verts.append(p+(u*math.cos(a)+v*math.sin(a))*rr)
        for i in range(len(pts)-1):
            for j in range(sides):
                k=i*sides+j; k2=i*sides+(j+1)%sides
                faces.append((k,k2,k2+sides,k+sides))
        faces.extend([tuple(reversed(range(sides))),tuple((len(pts)-1)*sides+j for j in range(sides))])
        self.mesh(verts,faces,mat)
    def cylinder(self,p,r,depth,mat=0,sides=20):
        self.tube([(p[0],p[1],p[2]-depth/2),(p[0],p[1],p[2]+depth/2)],[r,r],mat,sides)
    def wedge(self,xy,ri,ro,a1,a2,z,h,mat=0):
        verts=[]
        for zz in [z,z+h]:
            for r,a in [(ri,a1),(ro,a1),(ro,a2),(ri,a2)]:
                verts.append((xy[0]+r*math.cos(a),xy[1]+r*math.sin(a),zz))
        self.mesh(verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
    def finish(self,bevel=0,smooth=False):
        if not self.v:return None
        mesh=bpy.data.meshes.new(self.name+'_Mesh')
        mesh.from_pydata(self.v,[],self.f);mesh.update()
        for m in self.mats:mesh.materials.append(m)
        for poly,index in zip(mesh.polygons,self.mi):
            poly.material_index=index;poly.use_smooth=smooth
        obj=bpy.data.objects.new(self.name,mesh);COLS[self.col].objects.link(obj)
        if bevel:
            mod=obj.modifiers.new('Cantos_desgastados','BEVEL');mod.width=bevel;mod.segments=1
        return obj


stone=Batch('Arena_y_pavimento',STONE,'stone')
ruins=Batch('Muros_y_pilares',STONE,'stone')
roots=Batch('Arbol_y_raices',BARK,'tree')
wood=Batch('Mobiliario_madera',[WOOD,WOOD_LIGHT],'props')
metal=Batch('Faroles_laton',[GOLD],'props')
glow=Batch('Faroles_cristales_y_runas',[GLOW,RUNE,PURPLE],'props')
plants=Batch('Musgo_y_hierbas',MOSS,'plants')
floral=Batch('Flores_del_santuario',FLOWERS,'plants')


def river_x(y):return -11.7+math.sin(y*.25)*.65


terrain=Batch('Terreno',GROUND,'ground')
verts=[];faces=[]
nx,ny=70,73
for j in range(ny+1):
    y=-34+j
    for i in range(nx+1):
        x=-35+i
        z=.03*math.sin(x*.8)*math.cos(y*.6)
        d=abs(x-river_x(y))
        if d<1.35:z=-.55
        elif d<2:z-=.15
        verts.append((x,y,z))
for j in range(ny):
    for i in range(nx):
        k=j*(nx+1)+i
        faces.append((k,k+1,k+nx+2,k+nx+1))
terrain.mesh(verts,faces);terrain.finish()

water=Batch('Arroyo',[WATER,FOAM],'ground')
wv=[];wf=[]
for i in range(121):
    y=-34+i*.60;x=river_x(y);z=-.21+(y+19)*.003
    wv.extend([(x-1.16,y,z),(x+1.16,y,z)])
for i in range(120):wf.append((2*i,2*i+1,2*i+3,2*i+2))
water.mesh(wv,wf)
for i in range(140):
    y=R.uniform(-18,19);x=river_x(y)+R.uniform(-.95,.95)
    water.ico((x,y,-.19+(y+19)*.003),(R.uniform(.04,.14),.035,.008),1)
water.finish()

# Arena circular hecha de dovelas independientes y caminos adoquinados.
arena=(0,1.0)
stone.cylinder((0,1,.34),5.9,.7,2,72)
for row in range(8):
    ri=.15+row*.70;ro=ri+.675
    count=max(8,round(2*math.pi*(ri+ro)/2/.67))
    shift=(row%2)*math.pi/count
    for k in range(count):
        a1=shift+2*math.pi*k/count+.007;a2=shift+2*math.pi*(k+1)/count-.007
        stone.wedge(arena,ri,ro,a1,a2,.70+R.uniform(-.012,.012),.18,R.randrange(len(STONE)))
stone.cylinder((0,1,.79),.16,.18,1,12)


def path(points,width=2.3,height=.20):
    for a,b in zip(points,points[1:]):
        a,b=Vector(a),Vector(b);d=b-a;length=d.length;steps=max(1,round(length/.66))
        direction=d.normalized();side=Vector((-direction.y,direction.x,0))
        angle=math.atan2(direction.y,direction.x)-math.pi/2
        cols=max(2,round(width/.67))
        for i in range(steps):
            t=(i+.5)/steps;p=a.lerp(b,t)
            for j in range(cols):
                pos=p+side*((j-(cols-1)/2)*width/cols)
                stone.cube((pos.x,pos.y,pos.z-height/2),(.94*width/cols,length/steps-.035,height),R.randrange(len(STONE)),angle)


path([(0,-17,.15),(0,-12,.18),(0,-8,.20),(0,-5.8,.24)],2.6)
for i in range(4):
    stone.cube((0,-5.7+i*.42,.24+i*.16),(2.7,.46,.28),i%len(STONE))
path([(-5,1,.82),(-7,2.5,.85),(-8.2,4.1,.92)],1.8)
path([(5,2,.82),(7,3.2,.85),(8,4.4,.94)],1.8)
path([(4.8,-1,.75),(6.6,-2,.50),(8.5,-2.6,.38)],1.8)
path([(-1.5,-7,.2),(-4.5,-6.4,.24),(-7,-6,.3),(-10,-7,.32),(-13.5,-7,.30)],1.8)
path([(1.5,-8,.2),(4,-6.5,.22),(6,-6,.30),(10.3,-5.5,.26),(12,-1,.30),(11.3,5,.32)],1.6)

# Muro bajo de la arena: aberturas hacia la entrada y los tres recorridos.
for course in range(3):
    count=56
    for k in range(count):
        a=(k+.5)*2*math.pi/count;deg=math.degrees(a)%360
        if 252<deg<288 or 5<deg<26 or 147<deg<167:continue
        if course==2 and R.random()<.29:continue
        ruins.wedge(arena,6.03,6.38,a-.047,a+.047,.73+course*.32,.30,R.randrange(len(STONE)))
for deg in [0,35,65,100,130,175,205,235,305,335]:
    a=math.radians(deg);x=6.22*math.cos(a);y=1+6.22*math.sin(a)
    h=R.choice([1.15,1.55,1.9])
    for k in range(round(h/.34)):
        ruins.cube((x,y,.9+k*.34),(.52,.52,.31),R.randrange(len(STONE)))
    ruins.cube((x,y,.9+round(h/.34)*.34),(.66,.65,.16),1)


def arch(x,y,z,width=2.0,height=2.8,broken=False):
    thick=.42;spring=z+height-width/2
    for sx in [-1,1]:
        for k in range(max(1,round((spring-z)/.38))):
            ruins.cube((x+sx*width/2,y,z+.2+k*.38),(.43,.55,.35),R.randrange(len(STONE)))
    segments=11
    for k in range(segments):
        if broken and k in [6,7]:continue
        a1=math.pi*k/segments+.014;a2=math.pi*(k+1)/segments-.014
        r1=width/2-.16;r2=width/2+.27
        verts=[]
        for yy in [y-.28,y+.28]:
            for r,a in [(r1,a1),(r2,a1),(r2,a2),(r1,a2)]:
                verts.append((x+r*math.cos(a),yy,spring+r*math.sin(a)))
        ruins.mesh(verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],R.randrange(len(STONE)))


def lamp(x,y,z=.2,scale=1,light=False):
    ruins.cube((x,y,z+.3*scale),(.45*scale,.45*scale,.6*scale),1)
    metal.cube((x,y,z+.82*scale),(.29*scale,.29*scale,.07*scale))
    glow.cube((x,y,z+1.02*scale),(.22*scale,.22*scale,.32*scale),0)
    for dx in [-.14,.14]:
        for dy in [-.14,.14]:metal.cube((x+dx*scale,y+dy*scale,z+1.02*scale),(.035*scale,.035*scale,.40*scale))
    metal.cube((x,y,z+1.24*scale),(.38*scale,.38*scale,.08*scale))
    metal.ico((x,y,z+1.34*scale),(.24*scale,.24*scale,.17*scale))
    if light:
        data=bpy.data.lights.new('Luz_farol','POINT');data.energy=22*scale;data.color=(1,.48,.16);data.shadow_soft_size=.35
        ob=bpy.data.objects.new('Luz_farol',data);COLS['render'].objects.link(ob);ob.location=(x,y,z+1.05*scale)


def crystal(x,y,z,h=.9,r=.25):
    verts=[(x,y,z+h)]
    for k in range(5):
        a=k*2*math.pi/5;verts.append((x+r*math.cos(a),y+r*math.sin(a),z+h*.35))
    verts.append((x,y,z-.08))
    faces=[]
    for k in range(5):faces.extend([(0,1+k,1+(k+1)%5),(6,1+(k+1)%5,1+k)])
    glow.mesh(verts,faces,1)


main_batches=(stone,ruins,roots,metal,glow)
for idx,(x,y,z) in enumerate([(-8.5,5.1,.82),(8,5.6,.87),(8.8,-2.3,.50)]):
    prefix='Arraigo_%d_'%(idx+1)
    stone=Batch(prefix+'Plataforma',STONE,'anchors')
    ruins=Batch(prefix+'Ruina',STONE,'anchors')
    roots=Batch(prefix+'Sujeciones',BARK,'anchors')
    metal=Batch(prefix+'Laton',[GOLD],'anchors')
    glow=Batch(prefix+'Cristales',[GLOW,RUNE,PURPLE],'anchors')
    for k in range(3):stone.cylinder((x,y,z-.30+k*.15),1.7-k*.17,.18,(idx+k)%len(STONE),24)
    stone.cylinder((x,y,z+.14),.65,.48,1,16)
    arch(x,y+.72,z,2.25,3.25,broken=idx==2)
    crystal(x,y-.05,z+.56,1.05,.29)
    crystal(x-.39,y-.01,z+.52,.59,.17)
    crystal(x+.36,y+.08,z+.52,.69,.19)
    for sign in [-1,1]:
        roots.tube([(x+sign*1.15,y+.5,z),(x+sign*.95,y+.1,z+.38),(x+sign*.55,y-.25,z+.58),(x+sign*.32,y-.15,z+1.1)],[.16,.13,.09,.025],2)
    lamp(x-1.47,y-.43,z,scale=.7)
    lamp(x+1.47,y-.43,z,scale=.7)
    stone.finish(.018);ruins.finish(.035);roots.finish(smooth=True);metal.finish(.012);glow.finish()
stone,ruins,roots,metal,glow=main_batches

# Plataforma del sello y símbolo del pacto.
for k in range(3):stone.cylinder((0,4.1,1.0+k*.17),1.7-k*.15,.2,1,40)
for radius in [.44,.72,1.02]:
    points=[(radius*math.cos(k*2*math.pi/64),4.1+radius*math.sin(k*2*math.pi/64),1.46) for k in range(65)]
    glow.tube(points,[.022]*len(points),1,5)
for k in range(3):
    a=2*math.pi*k/3
    x,y=.72*math.cos(a),4.1+.72*math.sin(a)
    glow.tube([(0,4.1,1.46),(x,y,1.46)],[.027,.027],1,5)

# Árbol: tronco entrelazado, brazos, raíces y hojas individuales.
tree_y=6.65
for j in range(6):
    a=2*math.pi*j/6
    pts=[];rads=[]
    for k in range(18):
        t=k/17;z=.55+t*8.0
        twist=a+t*.9;rr=1.0-.38*math.sin(t*math.pi)
        pts.append((rr*math.cos(twist),tree_y+rr*math.sin(twist),z))
        rads.append(.58*(1-t*.7))
    roots.tube(pts,rads,j%2,11)
for j in range(12):
    a=2*math.pi*j/12+R.uniform(-.15,.15);length=R.uniform(3.7,6.6)
    pts=[(.8*math.cos(a),tree_y+.8*math.sin(a),1.6),
         (1.7*math.cos(a+.1),tree_y+1.7*math.sin(a+.1),.75),
         (length*.67*math.cos(a),tree_y+length*.67*math.sin(a),.28),
         (length*math.cos(a+.06),tree_y+length*math.sin(a+.06),.08)]
    roots.tube(pts,[.57,.40,.20,.035],j%2,10)
    if j%2==0:
        end=Vector(pts[2]);small=end+Vector((math.cos(a+.7),math.sin(a+.7),-.05))*1.6
        roots.tube([pts[1],end,small],[.24,.12,.015],1,7)

crown=[]
for j in range(10):
    a=2*math.pi*j/10
    reach=R.uniform(4.5,6.2);top=R.uniform(10.4,12.4)
    pts=[(.4*math.cos(a),tree_y+.4*math.sin(a),4.6+j*.26),
         (2.1*math.cos(a),tree_y+1.6*math.sin(a),7.0),
         (reach*.73*math.cos(a),tree_y+reach*.56*math.sin(a),top-.7),
         (reach*math.cos(a),tree_y+reach*.78*math.sin(a),top)]
    spline=[];spline_r=[]
    p0,p1,p2,p3=[Vector(p) for p in pts]
    for ss in range(18):
        t=ss/17
        spline.append((1-t)**3*p0+3*(1-t)**2*t*p1+3*(1-t)*t*t*p2+t**3*p3)
        spline_r.append(.61*(1-t)**1.1+.045)
    roots.tube(spline,spline_r,j%2,10)
    for k in range(3):
        pos=Vector(pts[2]).lerp(Vector(pts[3]),k/2)
        off=Vector((math.cos(a+.9)*R.uniform(.6,1.5),math.sin(a+.9)*R.uniform(.5,1.2),R.uniform(.4,1.4)))
        end=pos+off
        roots.tube([pos,pos+off*.55,end],[.14,.085,.018],1,7)
        crown.append(tuple(end))
    crown.append(pts[3])
crown.extend([(-2,tree_y,12.5),(0,tree_y+.2,13.6),(2,tree_y,12.8),(0,tree_y+1.8,12.5)])
for k in range(55):
    a=R.uniform(0,math.pi*2);rr=4.9*math.sqrt(R.random())
    crown.append((rr*math.cos(a),tree_y+rr*.72*math.sin(a),12.0+1.3*(1-rr/5)+R.uniform(-.25,.3)))
foliage=Batch('Copa_hojas_individuales',LEAVES,'tree')
leaf_clouds=Batch('Copa_racimos_principales',LEAVES,'tree')
for center in crown:
    for k in range(12):
        a=R.uniform(0,math.pi*2);r=R.uniform(0,1.35)
        p=(center[0]+math.cos(a)*r,center[1]+math.sin(a)*r*.72,center[2]+R.uniform(-.6,.5))
        sx,sy,sz=R.uniform(.35,.65),R.uniform(.29,.53),R.uniform(.16,.30)
        leaf_clouds.ico(p,(sx,sy,sz),R.randrange(len(LEAVES)),rounded=True)
        for detail in range(12):
            phi=R.uniform(0,2*math.pi);u=R.uniform(-.2,1);rr=math.sqrt(1-u*u)
            n=Vector((math.cos(phi)*rr,math.sin(phi)*rr,u))
            pp=(p[0]+n.x*sx*1.03,p[1]+n.y*sy*1.03,p[2]+n.z*sz*1.04)
            q=Vector((0,0,1)).rotation_difference(n)
            foliage.ico(pp,(.11,.06,.018),R.randrange(len(LEAVES)),q)
    for k in range(155):
        t=R.random()*2*math.pi;u=R.uniform(-1,1);rad=R.random()**(1/3)
        ring=math.sqrt(1-u*u)
        p=(center[0]+math.cos(t)*ring*rad*1.55,center[1]+math.sin(t)*ring*rad*1.18,center[2]+u*rad*.85)
        q=Quaternion(Vector((R.random(),R.random(),R.random())).normalized(),R.uniform(-math.pi,math.pi))
        foliage.ico(p,(R.uniform(.085,.15),R.uniform(.045,.08),.025),R.randrange(len(LEAVES)),q)
foliage.finish()
leaf_clouds.finish(smooth=True)

# Raíces del portal de entrada, con ramificaciones reales.
for sign in [-1,1]:
    pts=[(sign*2.3,-9.1,.12),(sign*1.6,-9.1,1.35),(sign*1.35,-9.1,2.7),(sign*.65,-9.1,3.75),(0,-9.1,3.9)]
    roots.tube(pts,[.35,.30,.23,.14,.06],1,10)
    roots.tube([(sign*3.1,-9.0,.08),(sign*2.1,-8.8,.5),(sign*1.4,-9.0,2),(sign*.45,-9.1,3.88)],[.13,.16,.14,.025],0,7)
    roots.tube([(sign*1.7,-9.1,.15),(sign*2.8,-9.2,.07),(sign*3.5,-10,.03)],[.23,.13,.01],1,7)
for sign in [-1,1]:lamp(sign*1.9,-9.9,.18,light=True)
for x,y in [(-3.9,-3.6),(3.9,-3.6),(-5.7,3.2),(5.7,3.2),(-7,-5),(6.8,-5.2)]:lamp(x,y,.45,scale=.74)

# Vetas luminosas siguen el tronco sin sustituir su geometría.
for j in range(9):
    a=R.uniform(3.2,6.0)
    pts=[]
    for k in range(18):
        t=k/17;z=.8+t*7.8;aa=a+t*.45
        rr=1.60-.38*math.sin(t*math.pi)-.406*t
        pts.append((rr*math.cos(aa),tree_y+rr*math.sin(aa),z))
    glow.tube(pts,[.021]*len(pts),1,5)


def shelter(x,y):
    path([(x,y-.7,.30),(x,y+.8,.35)],2.2)
    arch(x,y+.65,.3,2.6,2.8)
    ruins.cube((x,y+1.0,1.05),(2.6,.32,1.6),2)
    wood.cube((x,y+.45,.62),(1.8,.55,.15),1)
    wood.cube((x,y+.75,1.02),(1.8,.12,.7),0)
    for dx in [-.7,.7]:wood.cube((x+dx,y+.45,.40),(.12,.45,.45))
    lamp(x-1.6,y-.3,.3,.8,True)
    lamp(x+1.6,y-.3,.3,.8)


shelter(-6.7,-5.6);shelter(5.9,-5.7)
cloth=Batch('Toldo_refugio',[SCARF],'props')
cloth.mesh([(-8.1,-5.2,2.85),(-6.7,-5.6,2.55),(-5.3,-5.2,2.85),(-8.1,-4.3,2.85),(-6.7,-4.3,2.75),(-5.3,-4.3,2.85)],[(0,1,4,3),(1,2,5,4)])
cloth.finish()

# Pequeño puente sobre el arroyo y piedras de la orilla.
stone.cube((-11.5,-7,.22),(3.0,1.75,.37),2)
for sx in [-1,1]:
    for k in range(5):ruins.cube((-12.8+k*.63,-7+sx*.80,.55),(.59,.30,.45),k%len(STONE))
rocks=Batch('Rocas_perimetrales',STONE,'ground')
for i in range(230):
    y=R.uniform(-17,18);x=river_x(y)+R.choice([-1,1])*R.uniform(1.25,2.0)
    rocks.ico((x,y,R.uniform(-.07,.12)),(R.uniform(.25,.65),R.uniform(.28,.6),R.uniform(.16,.48)),R.randrange(len(STONE)))
for i in range(80):
    a=R.uniform(0,2*math.pi);rad=R.uniform(12.8,16)
    x,y=rad*math.cos(a),rad*math.sin(a)+2
    rocks.ico((x,y,.08),(R.uniform(.35,.9),R.uniform(.3,.8),R.uniform(.25,.8)),R.randrange(len(STONE)))
rocks.finish()

# Personajes de escala: sin rig y sin sustituir los assets del proyecto.
def cat(name,pos,height=.95,nara=False):
    mats=[WHITE if nara else BLACK,CLOAK if nara else SCARF,WOOD,GOLD,EYE]
    b=Batch(name,mats,'actors');x,y,z=pos;s=height/1.045
    b.ico((x,y,z+.44*s),(.16*s,.12*s,.24*s),1 if nara else 0)
    b.ico((x,y,z+.79*s),(.205*s,.16*s,.19*s),0)
    for side in [-1,1]:
        b.tube([(x+side*.15*s,y,z+.88*s),(x+side*.16*s,y,z+1.04*s)],[.085*s,.005*s],0,3)
        b.tube([(x+side*.075*s,y,z+.32*s),(x+side*.095*s,y-.015*s,z+.11*s)],[.064*s,.047*s],0,7)
        b.ico((x+side*.095*s,y-.05*s,z+.075*s),(.073*s,.12*s,.055*s),0)
        b.tube([(x+side*.14*s,y,z+.57*s),(x+side*.23*s,y-.015*s,z+.32*s)],[.047*s,.037*s],0,7)
        b.ico((x+side*.075*s,y-.147*s,z+.80*s),(.034*s,.022*s,.045*s),4)
    b.tube([(x-.1*s,y+.1*s,z+.30*s),(x-.35*s,y+.17*s,z+.34*s),(x-.43*s,y+.12*s,z+.48*s)],[.045*s,.035*s,.015*s],0,7)
    b.tube([(x-.11*s,y,z+.65*s),(x,y-.14*s,z+.63*s),(x+.11*s,y,z+.65*s)],[.045*s]*3,1,8)
    b.cube((x+.05*s,y-.13*s,z+.40*s),(.20*s,.08*s,.15*s),2)
    b.ico((x+.07*s,y-.18*s,z+.62*s),(.035*s,.027*s,.035*s),3)
    obj=b.finish(smooth=True)
    obj['role']='Figura provisional de escala; sin rig'
    return obj


cat('Gato_protagonista_PROVISIONAL',(0,-12,.2),.85)
cat('Nara_PROVISIONAL',(-6.7,-5.7,.35),.82,True)
guard=Batch('Conservador_PROVISIONAL',BARK+[GOLD,EYE],'actors')
gx,gy,gz=.2,5.3,1.43
guard.tube([(gx,gy,gz+.3),(gx,gy,gz+1.1),(gx,gy,gz+1.9)],[.48,.40,.36],0,10)
guard.ico((gx,gy-.03,gz+2.35),(.25,.23,.38),1)
for sign in [-1,1]:
    guard.tube([(gx+sign*.2,gy,gz+.6),(gx+sign*.24,gy,gz+.05)],[.15,.10],2,7)
    guard.tube([(gx+sign*.34,gy,gz+1.85),(gx+sign*.70,gy-.12,gz+1.5),(gx+sign*.96,gy-.30,gz+1.65)],[.17,.13,.075],1,8)
    guard.ico((gx+sign*.99,gy-.32,gz+1.65),(.16,.10,.07),1)
    ant=[(gx+sign*.14,gy,gz+2.65),(gx+sign*.35,gy,gz+3.0),(gx+sign*.55,gy,gz+3.35)]
    guard.tube(ant,[.085,.06,.015],1,7)
    guard.tube([ant[1],(gx+sign*.16,gy-.05,gz+3.28)],[.04,.008],1,6)
    guard.ico((gx+sign*.09,gy-.22,gz+2.40),(.035,.025,.03),4)
guard.finish(smooth=True)

# Hierbas y flores: geometría agrupada, colores y densidad controlados.
def near_path(x,y):
    if abs(x)<1.7 and y<-4:return True
    if math.hypot(x,y-1)<6.65:return True
    if min(math.hypot(x-a,y-b) for a,b in [(-8.5,5.1),(8,5.6),(8.8,-2.3),(-6.7,-5.6),(5.9,-5.7)])<1.9:return True
    return False


for i in range(2700):
    x,y=R.uniform(-14,14),R.uniform(-16,13)
    if near_path(x,y) or abs(x-river_x(y))<1.5:continue
    h=R.uniform(.12,.38)
    for k in range(3):
        a=R.uniform(0,math.pi*2);w=R.uniform(.035,.08)
        plants.mesh([(x-w*math.cos(a),y-w*math.sin(a),.03),(x+w*math.cos(a),y+w*math.sin(a),.03),(x+.1*math.cos(a),y+.1*math.sin(a),h)],[(0,1,2)],R.randrange(3))
    if i%4==0:
        for k in range(3):
            floral.ico((x+R.uniform(-.15,.15),y+R.uniform(-.15,.15),h+.05+k*.06),(.075,.075,.055),i%len(FLOWERS))
for i in range(190):
    a=R.uniform(0,2*math.pi);rr=R.uniform(6.48,6.9)
    x,y=rr*math.cos(a),1+rr*math.sin(a)
    if y<-4.4 and abs(x)<1.8:continue
    plants.ico((x,y,R.uniform(.2,.95)),(.15,.18,.07),R.randrange(3))
for i in range(60):
    a=R.uniform(0,2*math.pi);rr=R.uniform(1.9,3.8)
    x,y=rr*math.cos(a),-9.1+rr*.35*math.sin(a)
    floral.ico((x,y,R.uniform(.3,2.8)),(.085,.08,.035),2)

shrubs=Batch('Arbustos_y_matas',MOSS+FOREST,'plants')
for i in range(530):
    x,y=R.uniform(-14,14),R.uniform(-16,13)
    if near_path(x,y) or abs(x-river_x(y))<1.55:continue
    for k in range(3):
        xx=x+R.uniform(-.27,.27);yy=y+R.uniform(-.22,.22)
        shrubs.ico((xx,yy,R.uniform(.13,.3)),(R.uniform(.21,.42),R.uniform(.20,.35),R.uniform(.17,.35)),R.randrange(len(MOSS+FOREST)),rounded=True)
    if i%2==0:
        for k in range(8):
            floral.ico((x+R.uniform(-.3,.3),y+R.uniform(-.3,.3),R.uniform(.4,.65)),(.065,.065,.038),i%4)
for i in range(160):
    a=R.uniform(0,2*math.pi);rad=R.uniform(6.5,7.1)
    x,y=rad*math.cos(a),1+rad*math.sin(a)
    if y<-4.4 and abs(x)<1.8:continue
    shrubs.ico((x,y,.28),(.30,.27,.22),R.randrange(3),rounded=True)
shrubs.finish(smooth=True)

# Bosque perimetral: troncos y copas enlazadas sin bloquear los recorridos.
forest_trunks=Batch('Bosque_troncos',[DARKWOOD],'forest')
forest_crowns=Batch('Bosque_copas',FOREST,'forest')
forest_positions=[]
for y in [13,17,21]:
    for x in range(-18,20,4):forest_positions.append((x+R.uniform(-.7,.7),y+R.uniform(-.6,.6)))
for x in [-21.5,-17.5,16.5,20.5]:
    for y in [-15,-10,-5,0,5,10]:forest_positions.append((x+R.uniform(-.6,.6),y))
forest_positions.extend([(-13.5,-18),(13.5,-18),(-17,-20),(17,-20)])
for x,y in forest_positions:
    h=R.uniform(5.7,8.5)
    forest_trunks.tube([(x,y,0),(x+.2,y,h*.55),(x-.15,y,h)],[.40,.28,.10],0,9)
    for j in range(7):
        a=j*2.4;rr=R.uniform(.5,1.5)
        p=(x+rr*math.cos(a),y+rr*math.sin(a),h-1.2+R.uniform(-.8,1))
        sx,sy,sz=R.uniform(1.1,2),R.uniform(1.2,2),R.uniform(.9,1.5)
        forest_crowns.ico(p,(sx,sy,sz),R.randrange(len(FOREST)),rounded=True)
        for k in range(85):
            phi=R.uniform(0,2*math.pi);u=R.uniform(-.25,1);rr=math.sqrt(1-u*u)
            n=Vector((math.cos(phi)*rr,math.sin(phi)*rr,u))
            pp=(p[0]+n.x*sx*1.02,p[1]+n.y*sy*1.02,p[2]+n.z*sz*1.03)
            q=Vector((0,0,1)).rotation_difference(n)
            forest_crowns.ico(pp,(.22,.12,.035),R.randrange(len(FOREST)),q)
forest_trunks.finish();forest_crowns.finish()

stone.finish(.018);ruins.finish(.035);roots.finish(smooth=True)
wood.finish(.025);metal.finish(.012);glow.finish();plants.finish();floral.finish()

# Luz cálida del árbol sobre un entorno frío.
world=bpy.data.worlds.new('Noche_azul_del_santuario');world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.035,.075,.11,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.40
SCENE.world=world


def light(name,kind,pos,power,color,size=5,target=(0,2,0)):
    data=bpy.data.lights.new(name,kind);data.energy=power;data.color=color
    if kind=='AREA':data.shape='DISK';data.size=size
    ob=bpy.data.objects.new(name,data);COLS['render'].objects.link(ob);ob.location=pos
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob


sun=light('Luz_lunar_suave','SUN',(-5,-8,20),1.15,(.64,.79,1));sun.data.angle=.35
light('Relleno_calido','AREA',(1,-3,17),3200,(1,.76,.50),11,(0,3,3))
light('Contraluz_bosque','AREA',(-12,9,14),1800,(.32,.56,.8),10,(0,3,3))
light('Resplandor_arbol','AREA',(0,6.8,10),1200,(1,.56,.22),6,(0,3,0))
inner=light('Luz_del_nucleo','POINT',(0,tree_y-.5,3),100,(1,.43,.12));inner.data.shadow_soft_size=1

camera_data=bpy.data.cameras.new('Camara_isometrica')
camera=bpy.data.objects.new('Camara_isometrica',camera_data);COLS['render'].objects.link(camera)
camera_data.type='ORTHO';camera_data.sensor_fit='HORIZONTAL';camera_data.lens=48
focus=Vector((0,1,4))
direction=Vector((9,-34,26)).normalized()
q=(-direction).to_track_quat('-Z','Y');camera.rotation_euler=q.to_euler()
right=q@Vector((1,0,0));up=q@Vector((0,1,0))
coords=[]
for key in ['stone','tree','anchors','props','actors']:
    for ob in COLS[key].objects:
        if ob.type=='MESH':
            for corner in ob.bound_box:
                p=ob.matrix_world@Vector(corner);coords.append((p.dot(right),p.dot(up)))
x0,x1=min(p[0] for p in coords),max(p[0] for p in coords)
y0,y1=min(p[1] for p in coords),max(p[1] for p in coords)
focus+=right*((x0+x1)/2-focus.dot(right))+up*((y0+y1)/2-focus.dot(up))
camera.location=focus+direction*75
camera_data.ortho_scale=max(x1-x0,(y1-y0)*1.5)*1.035
camera_data.clip_end=250
SCENE.camera=camera

SCENE.render.engine='CYCLES'
SCENE.cycles.device='CPU';SCENE.cycles.samples=32;SCENE.cycles.use_denoising=True
SCENE.render.threads_mode='FIXED';SCENE.render.threads=6
SCENE.render.resolution_x=1536;SCENE.render.resolution_y=1024;SCENE.render.resolution_percentage=100
SCENE.render.image_settings.file_format='PNG'
SCENE.render.filepath=str(OUT/'corazon-blanco-render.png')
SCENE.view_settings.view_transform='AgX'
SCENE.render.film_transparent=False

# Textura procedural fina y resplandor moderado; se guardan como nodos editables.
for m in STONE+BARK:
    nodes=m.node_tree.nodes;links=m.node_tree.links
    tex=nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=9 if m in STONE else 4
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.18;bump.inputs['Distance'].default_value=.055
    links.new(tex.outputs['Fac'],bump.inputs['Height'])
    links.new(bump.outputs['Normal'],nodes.get('Principled BSDF').inputs['Normal'])
comp=bpy.data.node_groups.new('Brillo_suave_santuario','CompositorNodeTree')
comp.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
rl=comp.nodes.new('CompositorNodeRLayers');rl.scene=SCENE
glare=comp.nodes.new('CompositorNodeGlare')
glare.inputs['Type'].default_value='Fog Glow'
glare.inputs['Threshold'].default_value=1.3
glare.inputs['Strength'].default_value=.25
glare.inputs['Size'].default_value=.25
output_node=comp.nodes.new('NodeGroupOutput')
comp.links.new(rl.outputs['Image'],glare.inputs['Image'])
comp.links.new(glare.outputs['Image'],output_node.inputs['Image'])
SCENE.compositing_node_group=comp
SCENE.render.use_compositing=True

reference_path=OUT/'referencia.png'
if reference_path.exists():
    image=bpy.data.images.load(str(reference_path),check_existing=True);image.pack()
    reference=bpy.data.objects.new('Referencia_aprobada',None);reference.empty_display_type='IMAGE';reference.data=image
    reference.empty_display_size=12;reference.location=(30,0,5);reference.hide_render=True
    COLS['reference'].objects.link(reference)

SCENE['Estado']='Concepto 3D editable. Figuras sin rig; sin colisiones ni optimización para Unity.'
SCENE['Referencia']='07-corazon-blanco.png / imagen elegida por equipo'
SCENE['Creado_mediante']='Blender MCP oficial, execute_blender_code_for_cli'
SCENE['Escala_gato_m']=.85
SCENE['Arraigos']=3
for area in bpy.context.screen.areas if bpy.context.screen else []:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.shading.type='MATERIAL'
bpy.context.view_layer.update()
output=OUT/'corazon-blanco-v1.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(output))
summary={'file':str(output),'scene':SCENE.name,'objects':len(SCENE.objects),'meshes':len([o for o in SCENE.objects if o.type=='MESH']),
         'polygons':sum(len(o.data.polygons) for o in SCENE.objects if o.type=='MESH'),
         'collections':[c.name for c in SCENE.collection.children], 'camera_scale':camera_data.ortho_scale,
         'render':SCENE.render.filepath,'blender':bpy.app.version_string}
(OUT/'scene-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
result=summary
