"""Blender 5.2. Desde la raíz: blender -b -P Art/Fauna/aves-y-koi-v1/modelos.py -- /tmp/exportacion.

Construye las dos fuentes editables, hornea las libreas y exporta mallas FBX con claves de forma.
Las coordenadas de diseño usan X derecha, Y arriba, Z hacia el hocico.
"""
from pathlib import Path
import sys, math, bpy, numpy as np
from mathutils import Vector
from math import pi, cos, sin
base=Path(__file__).resolve().parent
salida=Path(sys.argv[sys.argv.index('--')+1]);salida.mkdir(parents=True,exist_ok=True)
W=768
cartas={'cuerpo':(.01,.01,.57,.47),'cabeza':(.01,.51,.57,.98),'primaria':(.60,.015,.99,.30),
        'cobertura':(.60,.32,.99,.61),'cola':(.60,.63,.99,.85)}
tintas=['302c3a','f4d36d','efe0bf','161c29','485971','f0a43e','a26448','ffffed']
def rgb(h):return np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
def mezclar(a,b,m):return a+(b-a)*np.asarray(m)[...,None]
def suave(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def textura(ave,var):
 ys,xs=np.mgrid[0:W,0:W]; x=(xs+.5)/W;y=(ys+.5)/W
 im=np.zeros((W,W,3))+rgb('77716f')
 for nom,(x0,y0,x1,y1) in cartas.items():
  u=np.clip((x-x0)/(x1-x0),0,1);v=np.clip((y-y0)/(y1-y0),0,1)
  lateral=np.abs(np.sin(2*pi*v));lomo=np.cos(2*pi*v)
  if ave and nom in ('cuerpo','cabeza'):
   claro=rgb('e9cca0') if nom=='cuerpo' else rgb('f4e4be')
   negro=rgb('454353') if nom=='cuerpo' else rgb('344155')
   c=mezclar(claro,negro,suave(.03,.47,lomo))
   filas=np.floor(u*13);fila=u*13-filas
   puntos=np.cos(v*2*pi*15+filas*.9)
   pluma=suave(.16,.26,fila)*suave(.79,.55,fila+.23*puntos)
   if nom=='cuerpo':
    c=mezclar(c,rgb('775b53'),pluma*suave(.18,-.1,lomo)*suave(.12,.31,u)*.86)
    c=mezclar(c,rgb('8495a5'),suave(.72,.96,lomo)*pluma*.58)
   else:
    bigote=suave(.54,.65,u)*suave(.88,.81,u+.12*lomo)*suave(-.88,-.59,lomo)
    c=mezclar(c,rgb('253344'),bigote*.95)
    c=mezclar(c,rgb('647489'),suave(.65,1,lomo)*.85)
  elif ave:
   lino=rgb('93a3aa') if nom=='cobertura' else rgb('718497')
   if nom=='cola':lino=rgb('9e9180')
   c=mezclar(lino,rgb('354051'),suave(.16,.96,u)*.87+suave(.7,1,np.abs(2*v-1))*.12)
   bandas=suave(.38,.82,np.cos((u*4.3+.22*np.abs(2*v-1))*2*pi))*suave(.12,.36,u)
   c=mezclar(c,rgb('393849'),bandas*(.66 if nom=='cola' else .42))
   borde=np.maximum(suave(.87,.97,np.abs(2*v-1)),suave(.93,.995,u))
   c=mezclar(c,rgb('d7c69d'),borde*(.70 if nom=='cobertura' else .54))
   c=mezclar(c,rgb('c7b897'),suave(.05,.008,np.abs(v-.5))*.7)
   c=mezclar(c,rgb('d5cab4'),suave(.88,.99,np.cos((u*18+.4*np.abs(v-.5))*2*pi))*.13)
  elif nom in ('cuerpo','cabeza'):
   colores=[('f9e7c7','e64b2b','2c303c'),('fff1c8','c43e28','26333a'),('f1b652','fff1ca','614b32')]
   fondo,rojo,tinta=map(rgb,colores[var])
   c=mezclar(fondo*.83,fondo,.5+.5*lomo)
   if nom=='cuerpo':
    eje=2*pi*v;ond=.022*np.sin(9*eje+u*21)+.013*np.cos(u*46-eje*3)
    parcelas=np.zeros_like(x)
    zonas=[(.18,.24,.14,1.45),(.43,-.79,.17,1.22),(.71,.79,.17,1.44),(.87,-.58,.095,1.0)]
    for j,(pos,giro,ancho,grosor) in enumerate(zonas):
     distancia=((u-pos+ond)/ancho)**2+2*(1-np.cos(eje-giro-.3*var))/(grosor*grosor)
     parcelas=np.maximum(parcelas,suave(1.08,.92,distancia))
    c=mezclar(c,rojo,parcelas*suave(1,.90,u))
    if var in (1,2):
     tinta_m=np.zeros_like(x)
     for pos,giro,ancho in [(.30,.46,.063),(.62,-.68,.076),(.76,.13,.048),(.2,-.92,.046)]:
      distancia=((u-pos+ond*.6)/ancho)**2+2*(1-np.cos(eje-giro))/.32
      tinta_m=np.maximum(tinta_m,suave(1.08,.80,distancia))
     c=mezclar(c,tinta,tinta_m*(1 if var==1 else .38))
    # Escamas imbricadas, con arco sombreado y filo de luz quebrado.
    fila=np.floor(u*27);p=(u*27)%1;q=(v*31+(fila%2)*.5)%1
    arco=.44+.56*np.sqrt(np.clip(1-(q*2-1)**2,0,1))
    c=mezclar(c,tinta,suave(.12,.02,abs(p-arco))*.19)
    c=mezclar(c,rgb('fff6da'),suave(.105,.015,abs(p-arco+.15))*.24)
   else:
    gorra=((u-(.46 if var!=2 else .39))/.42)**2+2*(1-lomo)/(1.69 if var==1 else 1.49)
    c=mezclar(c,rojo,suave(1.05,.94,gorra)*suave(0,.20,u))
    if var==1:c=mezclar(c,tinta,suave(.27,.21,abs(u-.19)+abs(np.sin(2*pi*v+.5))*.3)*.78)
    branquia=suave(.09,.015,abs(u-(.16+.18*lateral)))*lateral*.50
    c=mezclar(c,rojo*.62,branquia)
  else:
   c=mezclar(rgb('d98b59'),rgb('ffe9bb'),suave(.12,1,u))
   rayas=suave(.6,.98,np.cos((v*9+u*.33)*2*pi))
   c=mezclar(c,rgb('aa6954'),rayas*.42)
   c=mezclar(c,rgb('ffe8c0'),suave(.78,.95,np.abs(2*v-1))*.8)
  c*=1+(.009*np.sin(xs*.57+ys*.51)+.007*np.cos(ys*.24-xs*.41))[...,None]
  mask=(x>x0-.005)&(x<x1+.005)&(y>y0-.005)&(y<y1+.005);im[mask]=c[mask]
 for i,h in enumerate(tintas):
  mask=(y>.87)&(x>=.6+.05*i)&(x<.65+.05*i);im[mask]=rgb(h)
 nombre='Halcón' if ave else ['Kohaku','Sanke','Ogon'][var]
 img=bpy.data.images.new(nombre,width=W,height=W,alpha=False)
 # El búfer de imágenes generadas usa valores sRGB en imágenes de color de 8 bits.
 pix=np.ones((W,W,4),dtype=np.float32);pix[:,:,:3]=np.clip(im,0,1)
 img.pixels.foreach_set(pix.reshape(-1));img.filepath_raw=str(salida/((['Kohaku','Sanke','Ogon'][var] if not ave else 'Halcon')+'.png'))
 img.file_format='PNG';img.save();img.pack();return img

def carta(n,u,v):
 if isinstance(n,int):return (.625+.05*n,.93)
 a,b,c,d=cartas[n];return (a+(c-a)*u,b+(d-b)*v)
class Modelo:
 def __init__(self):self.v=[];self.f=[];self.uv=[];self.parte=[]
 def vert(self,p,tipo):self.v.append(tuple(p));self.parte.append(tipo);return len(self.v)-1
 def cara(self,ids,uv):self.f.append(tuple(ids));self.uv.append(uv)
 def anillos(self,secciones,n,superficie,tipo,centro=0):
  ids=[]
  for i,(z,y,ancho,alto) in enumerate(secciones):
   ids.append([self.vert((centro+ancho*sin(j*2*pi/n),y+alto*cos(j*2*pi/n),z),tipo) for j in range(n)])
  for i in range(len(ids)-1):
   for j in range(n):
    k=(j+1)%n;u=i/(len(ids)-1);u1=(i+1)/(len(ids)-1)
    self.cara([ids[i][j],ids[i+1][j],ids[i+1][k],ids[i][k]],
              [carta(superficie,u,j/n),carta(superficie,u1,j/n),carta(superficie,u1,(j+1)/n),carta(superficie,u,(j+1)/n)])
  for fila in (ids[0],ids[-1]):self.cara(fila,[carta(superficie,.5,.5)]*len(fila))
 def ojo(self,p,scale,tinte,tipo):
  x,y,z=p;rx,ry,rz=scale
  self.anillos([(z+rz*t,y,rx*max(.02,(1-t*t)**.5),ry*max(.02,(1-t*t)**.5)) for t in (-1,-.8,-.38,0,.38,.8,1)],12,tinte,tipo,x)
 def hoja(self,origen,punta,anchura,n,tipo,camber=.014,eje=(0,1,0)):
  a,b=Vector(origen),Vector(punta);l=b-a
  normal=Vector(eje);lateral=l.cross(normal).normalized()
  ids=[];coords=[]
  for t,w in [(0,.09),(.16,.69),(.44,1),(.68,.90),(.86,.53),(1,.016)]:
   c=a+t*l+normal*(camber*sin(pi*t))
   sec=[];uv=[]
   for i,(lado,arriba) in enumerate([(-1,0),(0,1),(1,0),(0,-.65)]):
    sec.append(self.vert(c+lateral*(anchura*w*lado)+normal*arriba*max(.0015,abs(camber)*.45)*w,tipo));uv.append(carta(n,t,(lado+1)/2))
   ids.append(sec);coords.append(uv)
  for i in range(len(ids)-1):
   for j in range(4):
    k=(j+1)%4;self.cara([ids[i][j],ids[i][k],ids[i+1][k],ids[i+1][j]],[coords[i][j],coords[i][k],coords[i+1][k],coords[i+1][j]])
 def membrana(self,filas,superficie,tipo,espesor,eje):
  # Pares de borde y raíz definen la vela de la aleta. Hay nervadura y grosor reales.
  ids=[];coords=[];n=Vector(eje)
  for i,(raiz,borde) in enumerate(filas):
   raiz,borde=Vector(raiz),Vector(borde)
   puntos=[raiz,(raiz+borde)*.5+n*espesor,borde,(raiz+borde)*.5-n*espesor]
   ids.append([self.vert(p,tipo) for p in puntos]);coords.append([carta(superficie,u,i/(len(filas)-1)) for u in (0,.5,1,.5)])
  for i in range(len(ids)-1):
   for j in range(4):
    k=(j+1)%4;self.cara([ids[i][j],ids[i][k],ids[i+1][k],ids[i+1][j]],[coords[i][j],coords[i][k],coords[i+1][k],coords[i+1][j]])
  for ix in (0,-1):self.cara(ids[ix],coords[ix])
 def preparar(self,nombre,imgs):
  vertices=[(x,-z,y) for x,y,z in self.v];mesh=bpy.data.meshes.new(nombre);mesh.from_pydata(vertices,[],self.f);mesh.update()
  obj=bpy.data.objects.new(nombre,mesh);bpy.context.collection.objects.link(obj);bpy.context.view_layer.objects.active=obj;obj.select_set(True)
  capa=mesh.uv_layers.new(name='Pintura');uv=capa.data
  for poly,coords in zip(mesh.polygons,self.uv):
   for idx,valor in zip(poly.loop_indices,coords):uv[idx].uv=valor
   poly.use_smooth=True
  bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
  for img in imgs:
   mat=bpy.data.materials.new(img.name+' · pintado');mat.use_nodes=True
   tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=img
   mat.node_tree.links.new(tex.outputs['Color'],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color']);mat.use_fake_user=True
   if not obj.data.materials:obj.data.materials.append(mat)
  return obj

def halcon():
 m=Modelo();t='cuerpo'
 m.anillos([(-.32,.012,.025,.032),(-.26,.011,.064,.061),(-.17,.007,.098,.085),(-.03,.006,.125,.107),(.09,.02,.128,.106),(.15,.045,.105,.078),(.20,.069,.073,.065),(.22,.077,.052,.045)],22,'cuerpo',t)
 m.anillos([(.103,.077,.051,.047),(.139,.096,.084,.064),(.179,.107,.09,.072),(.227,.107,.075,.059),(.26,.094,.056,.04),(.276,.087,.025,.027)],22,'cabeza',t)
 m.anillos([(.237,.091,.052,.036),(.269,.092,.046,.034),(.296,.083,.034,.029),(.305,.07,.022,.024)],14,1,t)
 m.anillos([(.276,.087,.040,.022),(.300,.079,.027,.021),(.317,.066,.015,.018),(.318,.049,.009,.012),(.312,.042,.004,.006)],14,3,t)
 for s in (-1,1):
  m.ojo((s*.077,.116,.217),(.017,.027,.027),1,t);m.ojo((s*.086,.117,.219),(.015,.021,.021),3,t)
  m.ojo((s*.099,.123,.226),(.0035,.005,.0045),7,t)
  m.hoja((s*.081,.147,.23),(s*.087,.126,.17),.012,4,t,.005,(s,0,0))
  m.ojo((s*.064,-.057,-.165),(.025,.024,.045),5,t)
  for j in (-1,0,1):
   m.hoja((s*.064+j*.009,-.070,-.142),(s*.065+j*.012,-.080,-.192),.005,1,t,.003)
  # Cola en abanico, con las rectrices separadas desde abajo.
  for j in range(4):
   m.hoja((s*.018,.004-j*.002,-.20),(s*(.025+j*.026),.002-j*.004,-.503+j*.015),.031,'cola','cola',.010)
  # Remiges primarias escalonadas: borde anterior tenso y extremo agudo propio del halcón.
  for j in range(7):
   a=j/6
   m.hoja((s*(.310+.038*a),.043+.012*a,.065-.12*a),(s*(.747-.224*a),-.004-.035*a,-.116-.126*a),.045-.004*a,'primaria','ala',.015)
  for j in range(7):
   a=j/6
   m.hoja((s*(.088+.275*a),.042+.013*a,.111-.033*a),(s*(.145+.317*a),.015-.022*a,-.183-.060*a),.047,'primaria','ala',.017)
  for j in range(10):
   a=j/9
   m.hoja((s*(.080+.37*a),.052+.016*a,.124-.055*a),(s*(.108+.407*a),.043-.016*a,-.098-.052*a),.039,'cobertura','ala',.016)
  # Coberteras medianas por encima del brazo: solape de teja y ejes plateados.
  for j in range(9):
   a=j/8
   origen=(s*(.11+.398*a),.096+.018*sin(pi*a)-.021*a,.092-.025*a)
   fin=(s*(.146+.439*a),.080-.030*a,-.100-.018*a)
   m.hoja(origen,fin,.030,'cobertura','ala',.008)
  for j in range(7):
   a=j/6
   m.hoja((s*(.13+.325*a),.108+.013*sin(pi*a),.102-.012*a),
          (s*(.16+.34*a),.101-.012*a,-.004-.017*a),.030,'cobertura','ala',.007)
  # Brazo/antebrazo modelados, cierran la base de las plumas incluso con alas alzadas.
  filas=[((s*a,b,c),(s*d,e,f)) for a,b,c,d,e,f in [
   (.069,.061,.106,.084,.055,-.109),(.17,.085,.139,.174,.056,-.128),
   (.29,.10,.144,.299,.058,-.127),(.405,.091,.120,.421,.048,-.120),
   (.52,.071,.064,.548,.039,-.114),(.64,.033,-.004,.647,.022,-.105),(.729,.00,-.091,.729,.001,-.103)]]
  m.membrana(filas,'cobertura','ala',.013,(0,1,0))

 return m

def koi():
 m=Modelo();t='cuerpo'
 m.anillos([(-.255,0,.018,.022),(-.214,.004,.031,.049),(-.145,.008,.061,.083),(-.055,.013,.093,.119),(.045,.012,.106,.134),(.115,.007,.103,.123),(.142,.005,.099,.115)],28,'cuerpo',t)
 m.anillos([(.142,.005,.099,.115),(.157,.003,.097,.112),(.193,-.001,.089,.101),(.235,-.01,.076,.081),(.266,-.018,.063,.061),(.292,-.027,.039,.033),(.303,-.028,.029,.022)],28,'cabeza',t)
 for s in (-1,1):
  m.ojo((s*.078,.025,.226),(.012,.016,.015),1,t);m.ojo((s*.085,.025,.228),(.010,.013,.012),3,t);m.ojo((s*.094,.029,.231),(.003,.003,.003),7,t)
  m.hoja((s*.042,-.040,.28),(s*.065,-.061,.316),.0034,6,t,.002)
  m.hoja((s*.049,-.040,.267),(s*.089,-.068,.278),.0038,6,t,.003)
  m.hoja((s*.077,-.032,.112),(s*.145,-.051,.028),.037,'primaria','aleta',.007)
  m.hoja((s*.042,-.062,-.060),(s*.087,-.101,-.124),.020,'primaria','aleta',.005)
 # Aletas caudales lobuladas y dorsal con radios.
 for s in (-1,1):
  m.membrana([((0,s*(.002+j*.004),-.232),(0,s*y,z)) for j,(y,z) in enumerate([(.001,-.292),(.031,-.332),(.060,-.353),(.091,-.372),(.123,-.382),(.109,-.343),(.072,-.294),(.037,-.257)])],'cola','caudal',.0025,(1,0,0))
  for j in range(5):
   a=j/4
   m.hoja((.002,.014*s,-.224),(-.003,s*(.019+.108*a),-.326-.056*a),.022,'cola','caudal',.004,(1,0,0))
 m.membrana([((0,h-.024,z),(0,h+extra,z-.025)) for z,h,extra in [(.105,.113,.013),(.085,.123,.063),(.045,.137,.040),(0,.130,.037),(-.056,.128,.033),(-.104,.105,.023),(-.145,.087,.003)]],'cobertura',t,.002,(1,0,0))
 for j in range(10):
  a=j/9;z=.09-.215*a;h=.128-.038*a
  m.hoja((0,h-.020,z),(0,h+.065*(1-.56*a),z-.062),.014,'cobertura',t,.003,(1,0,0))
 m.hoja((0,-.065,-.117),(0,-.112,-.190),.017,'primaria',t,.003,(1,0,0))
 m.hoja((-.034,-.030,.302),(.034,-.030,.302),.006,6,t,.004,(0,0,1))
 return m

def transformar(p,tipo,k):
 x,y,z=p
 if k in ('Batida','Remonte','Planeo'):
  if tipo!='ala':return p
  s=1 if x>0 else -1;d=abs(x);root=.071;elbow=.357
  a,b={'Batida':(-.51,-.44),'Remonte':(.82,-.23),'Planeo':(.15,.035)}[k]
  # Dos articulaciones encadenadas. La punta queda retrasada en el golpe y se recoge al remontar.
  c1=min(max(0,d-root),elbow-root);c2=max(0,d-elbow)
  x=s*(root+c1*cos(a)+c2*cos(a+b));y+=c1*sin(a)+c2*sin(a+b);z+=c2*(-.38 if k=='Remonte' else .07)
 elif k=='Timon' and tipo=='cola':
  x*=1.34;y-=max(0,-z-.19)*.21
 elif k in ('OndaI','OndaD'):
  fase=1 if k=='OndaI' else -1
  peso=max(0,(.25-z)/.62)
  x+=fase*(.105*peso*peso+.014*sin((z+.16)*11)*peso); z+=.027*peso*peso
 elif k=='Abanico' and tipo=='aleta':y+=.027*(abs(x)/.145)**2;z+=.021*(abs(x)/.145)**2
 return x,y,z

def construir(ave):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 nom='HalconEco' if ave else 'KoiLago';libreas=[textura(ave,i) for i in range(1 if ave else 3)]
 modelo=halcon() if ave else koi();obj=modelo.preparar(nom,libreas)
 obj.shape_key_add(name='Reposo')
 for k in (('Batida','Remonte','Planeo','Timon') if ave else ('OndaI','OndaD','Abanico')):
  key=obj.shape_key_add(name=k)
  for i,(p,t) in enumerate(zip(modelo.v,modelo.parte)):
   x,y,z=transformar(p,t,k);key.data[i].co=(x,-z,y)
 bpy.ops.export_scene.fbx(filepath=str(salida/(nom+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_scale_options='FBX_SCALE_ALL',apply_unit_scale=True,bake_space_transform=True,use_mesh_modifiers=False,bake_anim=False,add_leaf_bones=False,path_mode='STRIP')
 # Ciclo editable de muestra en Blender, con transición del batido al planeo.
 formas=obj.data.shape_keys.key_blocks;fins=84 if ave else 36
 for frame in range(1,fins+1,3):
  tt=(frame-1)/24;onda=sin(tt*2*pi*(1.55 if ave else 1.35))
  vals={'Batida':max(0,-onda),'Remonte':max(0,onda),'Planeo':0,'Timon':.25+.18*cos(tt*3)} if ave else {'OndaI':max(0,onda),'OndaD':max(0,-onda),'Abanico':.5+.5*cos(tt*5)}
  if ave and frame>41:
   f=min(1,(frame-41)/12);vals['Batida']*=1-f;vals['Remonte']*=1-f;vals['Planeo']=f
  for k,val in vals.items():formas[k].value=val;formas[k].keyframe_insert(data_path='value',frame=frame)
 bpy.context.scene.frame_end=fins;bpy.context.scene.frame_set(1)
 bpy.context.preferences.filepaths.save_version=0
 for area in bpy.context.screen.areas:
  if area.type=='VIEW_3D':
   area.spaces.active.region_3d.view_distance=2.3 if ave else 1.35
   area.spaces.active.shading.color_type='TEXTURE'
 bpy.ops.wm.save_as_mainfile(filepath=str(base/(nom+'-v1.blend')),compress=True)
 print(nom,'vértices',len(modelo.v),'caras',len(modelo.f))
for ave in (True,False):construir(ave)
