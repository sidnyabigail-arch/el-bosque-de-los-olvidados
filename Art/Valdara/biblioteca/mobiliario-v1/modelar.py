"""Construye las tres estaciones de la biblioteca. Para usar: blender -b -P modelar.py -- DESTINO."""
from pathlib import Path
from math import sin,cos,pi,tau,radians
import sys, random, shutil, os
import bpy
from mathutils import Vector, Matrix
BASE=Path(__file__).resolve().parent
OUT=Path(sys.argv[sys.argv.index('--')+1])
OUT.mkdir(exist_ok=True,parents=True)
REV=BASE/'revision'; REV.mkdir(exist_ok=True)
VERSION=int(os.environ.get('MUEBLE_VERSION','2'))
rng=random.Random(78291)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
mats={}
tex_names=['Nogal','Hondura','Salvia','HojaVerde','Piedra','Canto','Porcelana','Herbario','Florario','Notas']
def linear(c):
    t=c/255
    return t/12.92 if t<=.04045 else ((t+.055)/1.055)**2.4

def material(key,col):
    name='Biblio'+key
    m=bpy.data.materials.new(name); m.diffuse_color=(*[linear(v) for v in col],1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=m.diffuse_color; p.inputs['Roughness'].default_value=.74
    if key in tex_names:
        fn=BASE/'texturas'/(name+'.png')
        tex=m.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(fn)); tex.image.pack()
        m.node_tree.links.new(tex.outputs['Color'],p.inputs['Base Color'])

    mats[key]=m
for k,c in {'Nogal':(127,79,48),'Hondura':(82,49,41),'Salvia':(121,127,76),'HojaVerde':(99,108,64),
            'Piedra':(192,168,143),'Canto':(191,156,104),'Porcelana':(221,205,160),
            'Herbario':(226,205,158),'Florario':(221,201,164),'Notas':(229,211,170),
            'Laton':(186,142,79),'OroViejo':(210,174,105),'SombraMetal':(111,81,52),
            'Teja':(147,80,60),'Liquen':(106,120,76),'Ciruela':(112,79,101),'Indigo':(77,98,109),
            'Cuero':(126,91,61),'Violeta':(133,86,149),'Tinta':(109,86,66),'Lacre':(164,62,54),
            'Marfil':(221,204,158),'CintaClara':(170,123,170)}.items(): material(k,c)

class Fabricacion:
    def __init__(self):
        self.v=[]; self.f=[]; self.face_m=[]; self.uv=[]; self.xf=Matrix.Identity(4); self.keys=[]
    def geom(self,verts,faces,mat,uvs=None):
        j=len(self.v)
        if mat not in self.keys:self.keys.append(mat)
        mi=self.keys.index(mat)
        vecs=[Vector(v) for v in verts]
        self.v.extend(tuple(self.xf@v) for v in vecs)
        for k,f in enumerate(faces):
            self.f.append(tuple(j+i for i in f)); self.face_m.append(mi)
            if uvs: self.uv.append(uvs[k]);continue
            pts=[vecs[i] for i in f]; n=(pts[1]-pts[0]).cross(pts[2]-pts[0])
            idx=sorted(range(3),key=lambda i:abs(n[i]))[:2]
            idx.sort(key=lambda i:max(p[i] for p in pts)-min(p[i] for p in pts),reverse=True)
            self.uv.append([(p[idx[0]]*.94+.14,p[idx[1]]*2+.21) for p in pts])
    def finish(self,name):
        me=bpy.data.meshes.new(name); me.from_pydata(self.v,[],self.f); me.update()
        ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob)
        uv=me.uv_layers.new(name='UVMap')
        for key in self.keys:me.materials.append(mats[key])
        for face,mi,coords in zip(me.polygons,self.face_m,self.uv):
            face.material_index=mi
            for li,coord in zip(face.loop_indices,coords):uv.data[li].uv=coord
        return ob
from contextlib import contextmanager
@contextmanager
def frame(x=0,y=0,z=0,angle=0,roll=0):
    old=B.xf;B.xf=old@Matrix.Translation((x,y,z))@Matrix.Rotation(radians(angle),4,'Z')@Matrix.Rotation(radians(roll),4,'Y')
    try:yield
    finally:B.xf=old
def box(x,y,z,w,d,h,mat,b=.012):
    # Barras y bloques con un bisel real que recoge la luz en los encuentros de carpintería.
    pos=(x,y,z);rad=(w/2,d/2,h/2);b=min(b,min(rad)*.43)
    verts=[]; faces=[];lookup={}
    for sx in (-1,1):
        for sy in (-1,1):
            for sz in (-1,1):
                s=(sx,sy,sz)
                for axis in range(3):
                    lookup[s,axis]=len(verts);verts.append(tuple(pos[i]+s[i]*(rad[i]-(b if axis!=i else 0)) for i in range(3)))
    for axis in range(3):
        for sign in (-1,1):
            a=(axis+1)%3;c=(axis+2)%3
            face=[]
            for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                s=[0]*3;s[axis]=sign;s[a]=u;s[c]=v;face.append(lookup[tuple(s),axis])
            if sign<0:face.reverse()
            faces.append(face)
    def orient(ids):
        a,b,c=[Vector(verts[i]) for i in ids[:3]]
        if (b-a).cross(c-a).dot(sum((Vector(verts[i])-Vector(pos) for i in ids),Vector())/len(ids))<0:ids.reverse()
        return ids
    for (s,a),v in lookup.items():
        if a!=0:continue
        faces.append(orient([lookup[s,k] for k in range(3)]))
        for free in range(3):
            if s[free]>0:continue
            t=list(s);t[free]=1;t=tuple(t);p=(free+1)%3;q=(free+2)%3
            faces.append(orient([lookup[s,p],lookup[t,p],lookup[t,q],lookup[s,q]]))
    B.geom(verts,faces,mat)
def lathe(x,y,z,profile,mat,n=10):
    v=[(x+r*cos(t*tau/n),y+r*sin(t*tau/n),z+hh) for hh,r in profile for t in range(n)]
    f=[list(reversed(range(n)))]
    for j in range(len(profile)-1):
        for i in range(n):f.append([j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i])
    f.append(list(range((len(profile)-1)*n,len(profile)*n)));B.geom(v,f,mat)
def tube(points,r,mat,n=6,close=False):
    pp=[Vector(p) for p in points]
    if close:pp.append(pp[0])
    verts=[];last=None
    for i,p in enumerate(pp):
        tangent=(pp[min(i+1,len(pp)-1)]-pp[max(0,i-1)]).normalized()
        if last is None:base=tangent.orthogonal().normalized()
        else:base=(last-tangent*last.dot(tangent)).normalized()
        last=base;other=tangent.cross(base).normalized()
        for k in range(n):verts.append(tuple(p+r*(base*cos(tau*k/n)+other*sin(tau*k/n))))
    ff=[list(reversed(range(n)))]
    for j in range(len(pp)-1):
        for k in range(n):ff.append([j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k])
    ff.append(list(range((len(pp)-1)*n,len(pp)*n))); B.geom(verts,ff,mat)
def plate(poly,y,depth,mat):
    # Contorno en el plano XZ, visto desde el frente (-Y).
    area=sum(a[0]*c[1]-c[0]*a[1] for a,c in zip(poly,poly[1:]+poly[:1]))
    if area<0:poly=list(reversed(poly))
    n=len(poly);v=[(x,y+yy,z) for yy in (-depth/2,depth/2) for x,z in poly]
    f=[list(range(n)),list(reversed(range(n,2*n)))]
    for i in range(n):f.append([i,n+i,n+(i+1)%n,(i+1)%n])
    B.geom(v,f,mat)
def torus_xz(x,y,z,rx,rz,r,mat):
    pts=[(x+rx*cos(t*tau/24),y,z+rz*sin(t*tau/24)) for t in range(24)];tube(pts,r,mat,8,True)
def medallion(x,y,z,rx,rz,m):
    plate([(x+rx*cos(i*tau/20),z+rz*sin(i*tau/20)) for i in range(20)],y,.014,m)
def closed_book(x,y,z,w,h,d,col):
    box(x,y,z+h/2,w,d,h,'Canto',.005)
    for sx in (-1,1):box(x+sx*w*.47,y,z+h/2,.008,d+.008,h+.009,col,.002)
    box(x,y-d*.5,z+h/2,w+.008,.025,h+.009,col,.004)
    for f in (.13,.82):box(x,y-d*.5-.014,z+h*f,w*.88,.005,.009,'OroViejo',.001)
def detail_tree(cx,y,z):
    # Taracea con ramas individuales, hojas recortadas y raíces abiertas.
    for pts,r in [([(0,0),(-.015,.09),(.006,.19),(.018,.26),(-.003,.36)],.009),
                  ([(0,.12),(-.07,.17),(-.112,.23)],.006),([(.002,.16),(.09,.205),(.132,.284)],.006),
                  ([(.008,.21),(-.055,.27),(-.082,.335)],.005),([(.01,.25),(.056,.32),(.072,.36)],.005),
                  ([(0,.04),(-.044,.009),(-.091,0)],.006), ([(0,.04),(.035,.012),(.073,0)],.006)]:
        tube([(cx+x,y,z+zz) for x,zz in pts],r,'OroViejo')
    for x,zz,a in [(-.11,.23,140),(-.085,.20,161),(-.071,.22,84),(.119,.265,32),(.108,.24,15),(.075,.21,77),
                   (-.08,.33,114),(-.062,.302,165),(-.050,.29,58),(.069,.355,58),(.05,.321,18),(.008,.35,122),
                   (-.02,.314,140),(.014,.30,52),(-.016,.362,105),(-.134,.248,150),(.14,.28,40)]:
        a=radians(a);u=(cos(a)*.045,sin(a)*.045);v=(-sin(a)*.011,cos(a)*.011)
        plate([(cx+x,z+zz),(cx+x+.4*u[0]+v[0],z+zz+.4*u[1]+v[1]),(cx+x+u[0],z+zz+u[1]),(cx+x+.5*u[0]-v[0],z+zz+.5*u[1]-v[1])],y,.005,'OroViejo')
def wardrobe():
    # Isla escalonada con juntas independientes; las patas de loza quedan visibles al entrar.
    box(0,0,.030,2.084,1.004,.06,'Hondura',.02)
    for j in range(3):
        cut=[-1.05,-.70,-.22,.28,.73,1.05] if j%2 else [-1.05,-.56,-.04,.49,1.05]
        for a,b in zip(cut,cut[1:]):box((a+b)/2,(j-1)*.34,.07,b-a-.007,.335,.092,'Piedra',.009)
    for x in (-.68,.68):
        for y in (-.232,.271):
            lathe(x,y,.111,[(0,.094),(.018,.126),(.041,.12),(.061,.085),(.09,.096),(.12,.103),(.145,.077),(.174,.068),(.194,.095)],'Porcelana',14)
            for zz,rr in [(0.057,.09),(.126,.099)]:lathe(x,y,.111+zz,[(0,rr),(.012,rr)],'Laton',14)
            for j in range(6):
                a=tau*j/6;px=x+.101*cos(a);py=y+.101*sin(a)
                tube([(px,py,.207),(px+.009*cos(a+.8),py+.009*sin(a+.8),.224)],.005,'Liquen',5)
    box(0,.025,.325,1.68,.66,.08,'HojaVerde',.018)
    box(0,.025,.375,1.72,.684,.055,'Salvia',.01)
    box(0,.025,.409,1.635,.639,.032,'HojaVerde',.006)
    for x in (-.77,.77):
        box(x,.043,1.12,.100,.587,1.414,'Salvia')
        for y in (-.256,.299):
            box(x,y,1.115,.112,.068,1.426,'HojaVerde')
            box(x,y-.014,1.114,.073,.075,1.409,'Salvia')
        for y in (-.115,.177):box(x*1.057,y,1.105,.017,.032,1.32,'HojaVerde',.005)
    box(0,.312,1.12,1.49,.048,1.45,'Hondura')
    for zz in [.434,.73,1.05,1.38,1.725]:
        box(0,.042,zz,1.442,.503,.036,'Nogal',.006)
        box(0,-.199,zz+.004,1.444,.037,.052,'Nogal',.005)
    for tier,(zz,nb) in enumerate([(.452,12),(.75,12),(1.07,16),(1.4,17)]):
        x=-.695
        for i in range(nb):
            w=min(rng.uniform(.063,.115),1.386/nb-.007);h=rng.uniform(.18,.255);d=rng.uniform(.188,.242)
            if tier==0 and i in (8,9,10): # Cajas protegidas con etiqueta
                box(x+w/2,-.012,zz+.104,w,.235,.208,'Cuero',.007)
                box(x+w/2,-.133,zz+.146,w*.72,.01,.027,'Marfil',.003)
            else:closed_book(x+w/2,-.01,zz,w,h,d,rng.choice(['Teja','Cuero','Liquen','Ciruela','Indigo']))
            x+=w+.009
    def door(hinge,angle,sign,front=-.246,size=1,ornament=True):
        with frame(hinge,front,.441,angle):
            B.xf=B.xf@Matrix.Diagonal(Vector((size,1,1,1)))
            center=sign*.36
            box(center,0,.638,.727,.046,1.287,'HojaVerde')
            box(center,-.03,.638,.616,.023,1.15,'Salvia')
            for x in [sign*.032,sign*.682]:
                box(x,-.04,.64,.053,.034,1.26,'Salvia',.006)
            for zz in [.059,1.224]:box(center,-.041,zz,.661,.029,.053,'Salvia',.006)
            for x in [sign*.092,sign*.627]:box(x,-.052,.642,.014,.012,1.07,'Canto',.003)
            for zz in [.112,1.175]:box(center,-.052,zz,.55,.012,.014,'Canto',.003)
            for zz in [.20,1.06]:
                box(sign*.028,-.058,zz,.069,.025,.055,'SombraMetal',.004)
                for rr in [-.017,.017]:medallion(sign*.03+rr,-.073,zz,.004,.004,'Laton')
            if VERSION>=2 and ornament:detail_tree(center,-.054,.775)
            medallion(sign*.605,-.069,.59,.025,.04,'SombraMetal')
            torus_xz(sign*.605,-.095,.558,.024,.034,.006,'Laton')
    door(-.723,0,1)
    angle=73 if VERSION>=2 else 22
    hinge_y=-.164 if VERSION>=2 else -.246
    door(.738,angle,-1,hinge_y,.48,False)
    door(.738-.721*.48*cos(radians(angle)),-angle,-1,hinge_y-.721*.48*sin(radians(angle)),.48,False)
    box(0,.022,1.776,1.63,.632,.073,'HojaVerde')
    box(0,.022,1.812,1.714,.67,.053,'Salvia')
    # Frontón recortado, con cornisa que sigue la curva y un rosetón oval de latón.
    crown=[(-.84,1.835),(-.73,1.848),(-.65,1.867),(-.55,1.914),(-.44,1.978),(-.33,2.005),(-.21,2.014),(-.10,1.991),(0,2.022),
           (.10,1.991),(.21,2.014),(.33,2.005),(.44,1.978),(.55,1.914),(.65,1.867),(.73,1.848),(.84,1.835)]
    crown=[(x,z+(.058*(1-abs(x)/.84))) for x,z in crown]
    plate([(-.84,1.815),(.84,1.815)]+list(reversed(crown)),.013,.62,'Salvia')
    plate([(-.84,1.815),(.84,1.815)]+list(reversed(crown)),-.266,.087,'Salvia')
    tube([(x,-.302,z) for x,z in crown],.024,'HojaVerde',8)
    tube([(x,-.327,z+.008) for x,z in crown],.012,'Canto',8)
    for x in [-.818,.818]:
        lathe(x,-.27,1.836,[(0,.044),(.025,.054),(.044,.04),(.065,.026),(.079,.008)],'Canto')
    medallion(0,-.334,2.068,.083,.083,'Canto')
    torus_xz(0,-.351,2.068,.065,.071,.009,'OroViejo')
    medallion(0,-.355,2.066,.039,.048,'Laton')
    for j in range(6):
        a=j*tau/6;medallion(.026*cos(a),-.366,2.064+.026*sin(a),.014,.016,'OroViejo')
def open_volume(x,y,z,w,d,orientation,pigment,engraving):
    with frame(x,y,z,orientation):
        for side,texture in [(-1,engraving),(1,'Notas')]:
            with frame(side*w*.24,0,.009,0,side*-3):
                box(0,0,0,w*.517,d+.024,.015,pigment,.003)
            # Secciones combadas entre el lomo, el centro de la hoja y las esquinas.
            cols=[(0,.030),(.09,.052),(.26,.075),(.51,.077),(.75,.066),(1,.039)]
            verts=[]
            for a,hh in cols:
                for t in (0,1):verts.append((side*(w*.494*a+.003),(t-.5)*d,.010+hh))
            faces=[];uv=[]
            for i in range(len(cols)-1):
                ix=[2*i,2*i+2,2*i+3,2*i+1]
                if side==-1:ix.reverse()
                faces.append(ix);uv.append([((1-cols[j//2][0]) if side<0 else cols[j//2][0],j%2) for j in ix])
            B.geom(verts,faces,texture,uv)
            for idx in (0,1):
                for i in range(len(cols)-1):
                    a=verts[2*i+idx];b=verts[2*(i+1)+idx]
                    B.geom([a,b,(b[0],b[1],.018),(a[0],a[1],.018)],[[0,1,2,3] if ((idx==1)^(side>0)) else [3,2,1,0]],'Canto')
            a,b=verts[-2:];B.geom([a,b,(b[0],b[1],.018),(a[0],a[1],.018)],[[3,2,1,0] if side>0 else [0,1,2,3]],'Canto')
        tube([(0,-d/2-.01,.016),(0,-d*.34,.030),(0,d/2,.029)],.009,'Cuero')
        box(w*.12,-d*.50,.023,.019,.092,.006,pigment,.001)

def cotejo():
    for x in (-.735,.735):
        for y in (-.328,.328):
            lathe(x,y,.016,[(0,.048),(.022,.071),(.042,.068),(.064,.050),(.095,.046),(.125,.059),(.15,.051),
                     (.31,.044),(.4,.055),(.426,.07),(.449,.066),(.472,.054),(.485,.067),(.512,.067)],'Nogal')
            box(x,y,.576,.137,.132,.14,'Nogal')
    for x in (-.734,.734):box(x,0,.188,.051,.655,.048,'Nogal',.007)
    box(0,.10,.188,1.47,.055,.058,'Nogal',.008)
    for y in (-.34,.34):
        box(0,y,.60,1.56,.071,.136,'Hondura')
        box(0,y+(-.036 if y<0 else .036),.621,1.55,.018,.077,'Nogal',.005)
    for x in (-.736,.736):box(x,0,.601,.081,.657,.13,'Nogal')
    box(0,0,.688,1.69,.878,.062,'Hondura')
    for j in range(4):box(0,(j-1.5)*.230,.723,1.75,.229,.052,'Nogal',.006)
    # Dos copias con sus encuadernaciones y dibujos propios, y una carta delante a la derecha.
    open_volume(-.423,.038,.750,.695,.456,7,'Liquen','Herbario')
    open_volume(.273,.080,.750,.566,.43,-8,'Ciruela','Florario')
    with frame(.542,-.282,.757,-7):
        box(0,0,0,.348,.207,.010,'Marfil',.002)
        for pt in [[(-.16,.087),(.002,-.036),(.163,.087)],[(-.16,-.089),(-.042,-.009)],[(.164,-.087),(.033,-.009)]]:
            tube([(x,y,.007) for x,y in pt],.0025,'Canto',5)
        lathe(0,-.034,.007,[(0,.026),(.005,.035),(.013,.032),(.018,.024)],'Lacre',12)
        tube([(-.011,-.033,.024),(-.002,-.040,.024),(.013,-.028,.024)],.002,'OroViejo',5)
    with frame(-.029,-.425,.75,4):
        box(0,0,0,.148,.064,.008,'Cuero',.003)
        box(0,-.023,.001,.118,.012,.010,'Laton',.003)
def archivo():
    # Escritorio bajo con hueco central para sentarse y dos cuerpos de cajones.
    for side in (-1,1):
        xx=.877*side
        box(xx,.023,.066,.791,.657,.122,'Hondura',.018)
        box(xx,.023,.113,.817,.695,.058,'Nogal')
        box(xx,.023,.435,.762,.654,.598,'Hondura')
        for row in range(3):
            z=.235+.196*row
            box(xx,-.317,z,.675,.043,.162,'Nogal',.011)
            box(xx,-.344,z,.553,.020,.106,'Cuero',.006)
            for xoff in [-.133,.133]:
                medallion(xx+xoff,-.359,z,.019,.019,'Laton')
                torus_xz(xx+xoff,-.379,z-.006,.021,.015,.004,'OroViejo')
        for sx in (-1,1):
            box(xx+sx*.360,-.317,.435,.049,.085,.629,'Nogal',.007)
    box(0,.269,.54,2.49,.067,.352,'Hondura')
    box(0,.00,.757,2.589,.752,.085,'Hondura')
    box(0,.00,.807,2.65,.80,.067,'Nogal')
    for x in (-1.246,1.246):
        box(x,.194,1.48,.069,.31,1.31,'Hondura')
        box(x,.037,1.48,.088,.041,1.33,'Nogal')
        box(x,.196,2.169,.115,.4,.055,'Nogal')
    box(0,.345,1.505,2.54,.06,1.328,'Hondura')
    for row in range(3):
        z=1.029+.405*row
        # Tres módulos de carpintería, cada uno contiene dos fichas por nivel.
        for col in range(6):
            xx=(col-2.5)*.395
            box(xx,.210,z,.383,.245,.269,'Hondura',.008)
            box(xx,.085,z,.367,.037,.260,'Nogal',.010)
            box(xx,.061,z,.304,.020,.191,'Cuero',.007)
            box(xx,.045,z+.026,.226,.019,.113,'SombraMetal',.006)
            box(xx,.033,z+.026,.203,.009,.091,'Canto',.004)
            box(xx,.026,z+.026,.185,.005,.075,'Marfil',.002)
            if VERSION>=2:
                # Trazos manuscritos divididos por grupos de archivo, legibles de cerca.
                for iz in range(2):
                    start=xx-.065
                    for w in [rng.uniform(.022,.043),rng.uniform(.015,.030),rng.uniform(.019,.04)]:
                        box(start+w*.5,.022,z+.03+iz*.012,w,.003,.003,'Tinta',.0005)
                        start+=w+.008
            for s in (-1,1):medallion(xx+s*.103,.025,z+.026,.006,.006,'Laton')
            medallion(xx,.034,z-.072,.012,.012,'Laton')
            torus_xz(xx,.021,z-.079,.020,.011,.003,'SombraMetal')
        box(0,.19,z-.162,2.512,.362,.053,'Nogal',.009)
        box(0,.013,z-.168,2.493,.029,.026,'Canto',.004)
        for xx in (-.412,.412):box(xx,.201,z+.012,.042,.29,.318,'Hondura',.006)
    box(0,.199,2.103,2.61,.391,.085,'Hondura')
    box(0,.194,2.158,2.649,.408,.056,'Nogal')
    box(0,.188,2.205,2.595,.385,.047,'Hondura')
    box(0,.188,2.236,2.626,.400,.026,'Nogal',.005)
    # Cofre de testigos de tapa abovedada y lazo con dos orejas y dos colas.
    with frame(.775,-.129,.844,-5):
        box(0,0,.117,.538,.312,.218,'Nogal')
        box(0,0,.036,.553,.331,.05,'Hondura',.008)
        for x in (-.253,.253):box(x,0,.129,.024,.320,.18,'Canto',.003)
        profile=[(-.168,.219),(-.168,.248),(-.145,.291),(-.099,.317),(0,.331),(.099,.317),(.145,.291),(.168,.248),(.168,.219)]
        with frame(0,0,0,90):
            plate(profile,0,.545,'Nogal')
            for xx in (-.217,.217):plate(profile,xx,.021,'SombraMetal')
            plate([(y,h+.007) for y,h in profile],.012,.068,'Violeta')
        for side in (-1,1):
            box(0,side*.166,.139,.069,.015,.205,'Violeta',.002)
            box(0,side*.169,.230,.548,.014,.037,'Violeta',.003)
        if VERSION>=2:
            for side in (-1,1):
                tube([(0,-.171,.221),(.037*side,-.207,.258),(.079*side,-.214,.268),(.093*side,-.215,.245),(.071*side,-.206,.223),(0,-.173,.223)],.009,'Violeta',7)
                tube([(0,-.171,.221),(.027*side,-.201,.19),(.044*side,-.208,.163)],.011,'Violeta')
            medallion(0,-.189,.223,.017,.017,'CintaClara')
    with frame(-.96,-.117,.848,9):
        box(0,0,.025,.30,.212,.048,'Liquen',.006)
        box(.01,.002,.061,.257,.190,.019,'Marfil',.002)
        box(.014,.004,.080,.268,.189,.017,'Ciruela',.003)
    with frame(-.573,-.142,.848,-9):
        box(0,0,.006,.214,.165,.01,'Marfil',.002)
        tube([(-.075,-.060,.012),(-.039,.002,.012),(.053,.064,.012)],.005,'Laton')

def atlas_final(ob):
    tex=BASE/'texturas'/'BiblioMobiliario.png'
    key='Mobiliario'
    if key not in mats:
        material(key,(255,255,255))
        graph=mats[key].node_tree
        texnode=graph.nodes.new('ShaderNodeTexImage');texnode.image=bpy.data.images.load(str(tex));texnode.image.pack()
        graph.links.new(texnode.outputs['Color'],graph.nodes['Principled BSDF'].inputs['Base Color'])
        shutil.copy2(tex,OUT/tex.name)
    solids=[name for name in mats if name not in tex_names and name!=key]
    uv=ob.data.uv_layers.active
    for face in ob.data.polygons:
        slot=ob.data.materials[face.material_index].name.removeprefix('Biblio')
        if slot in tex_names:
            index=tex_names.index(slot);x,y=index%4,index//4
            coords=[tuple(uv.data[i].uv) for i in face.loop_indices]
            # Encuadra cada cara entera dentro de su tesela, sin cruzar hacia otra veta.
            us=[u for u,v in coords];vs=[v for u,v in coords]
            from math import floor
            for i,(u,v) in zip(face.loop_indices,coords):
                uu=(u-min(us))/max(.001,max(us)-min(us)) if floor(min(us))!=floor(max(us)) else u-floor(min(us))
                vv=(v-min(vs))/max(.001,max(vs)-min(vs)) if floor(min(vs))!=floor(max(vs)) else v-floor(min(vs))
                if slot in ('Herbario','Florario','Notas'):uu,vv=u,v
                uv.data[i].uv=((x+.014+.972*uu)/4,(3-y+.014+.972*vv)/4)
        else:
            index=solids.index(slot);xx=((index%8)+.5)/8;yy=1-(6+(index//8)+.5)/8
            for i in face.loop_indices:uv.data[i].uv=(xx,yy)
        face.material_index=0
    ob.data.materials.clear();ob.data.materials.append(mats[key])

def make(name,build):
    global B
    B=Fabricacion(); build();ob=B.finish(name)
    if VERSION==2:
        dimensions={'Armario':(2.10,1.02,2.15),'MesaCotejo':(1.75,.93,.85),'Archivo':(2.65,.80,2.25)}
        low=[min(v.co[i] for v in ob.data.vertices) for i in range(3)]
        high=[max(v.co[i] for v in ob.data.vertices) for i in range(3)]
        foot=Vector(((low[0]+high[0])/2,(low[1]+high[1])/2,low[2]))
        scale=[dest/(high[i]-low[i]) for i,dest in enumerate(dimensions[name])]
        ob.data.transform(Matrix.Diagonal(Vector((*scale,1)))@Matrix.Translation(-foot))
        atlas_final(ob)
    print('[biblioteca]',name, tuple(round(v,3) for v in ob.dimensions),
          'triángulos',sum(len(p.vertices)-2 for p in ob.data.polygons), flush=True)
    return ob

def aim(ob,target):
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
def light(name,at,color,energy,size):
    dat=bpy.data.lights.new(name,'AREA');dat.color=color;dat.energy=energy;dat.shape='DISK';dat.size=size
    ob=bpy.data.objects.new(name,dat);scene.collection.objects.link(ob);ob.location=at;aim(ob,(0,0,1))
def shot_setup():
    world=bpy.data.worlds.new('Taller');world.use_nodes=True
    world.node_tree.nodes['Background'].inputs[0].default_value=(.47,.43,.39,1)
    world.node_tree.nodes['Background'].inputs[1].default_value=.58;scene.world=world
    light('Luz del taller',(-3,-4,6),(1,.86,.69),390,4)
    light('Luz del papel',(4,-1.5,4),(.84,.89,1),155,4)
    light('Canto superior',(2,4,5),(1,.82,.62),230,3)
    camera=bpy.data.cameras.new('Cámara de pieza');camera.type='ORTHO'
    ob=bpy.data.objects.new('Cámara de pieza',camera);scene.collection.objects.link(ob);scene.camera=ob
    scene.render.engine='CYCLES';scene.cycles.samples=8;scene.cycles.use_denoising=True
    scene.render.threads_mode='FIXED';scene.render.threads=6
    scene.render.film_transparent=True
    scene.render.resolution_x=550;scene.render.resolution_y=550;scene.render.resolution_percentage=100
    scene.view_settings.view_transform='Standard'
    return ob
def render(ob,name,direction,dim):
    center=(0,0,ob.dimensions.z*.47)
    scene.camera.location=Vector(center)+Vector(direction)*7;aim(scene.camera,center)
    scene.camera.data.ortho_scale=dim;scene.render.filepath=str(REV/name)
    bpy.ops.render.render(write_still=True)
station=[make('Armario',wardrobe),make('MesaCotejo',cotejo),make('Archivo',archivo)]
cam=shot_setup()
for i,ob in enumerate(station):
    for other in station:other.hide_render=other!=ob
    scale=[2.74,1.99,3.18][i]
    direction=[(-.51,-1,.50),(-.48,-1,.84),(.39,-1,.48)][i]
    render(ob,ob.name+'-v'+str(VERSION)+'.png',direction,scale)
    if VERSION==2:
        for key,di in [('frente',(0,-1,.075)),('costado',(1,-.12,.27)),('cenital',(0,-.02,1)),('dorso',(-.35,1,.32))]:
            render(ob,ob.name+'-'+key+'.png',di,scale)
        # kit_base.U() usa +Y de Blender para el frente -Z de Unity.
        ob.data.transform(Matrix.Rotation(pi,4,'Z'))
        bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
        bpy.ops.export_scene.fbx(filepath=str(OUT/(ob.name+'.fbx')),use_selection=True,object_types={'MESH'},
                apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',bake_space_transform=True,
                mesh_smooth_type='FACE',bake_anim=False, path_mode='STRIP')
        ob.select_set(False)
    ob.hide_render=False
if VERSION==2:
    # Una sola escena fuente, centros de base en el origen local de las tres mallas.
    for i,ob in enumerate(station):ob.location.x=(i-1)*3.25;ob.hide_render=False
    scene.camera.location=(3.6,7.4,3.7);aim(scene.camera,(0,0,.96));scene.camera.data.ortho_scale=10
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE/'MobiliarioBiblioteca-v2.blend'),compress=True)
