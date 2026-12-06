"""Modelos originales del jardín. python modelos.py <directorio> crea la malla de juego y su atlas.
blender -b -noaudio -P modelos.py -- <directorio> <copia.blend> crea la escena de autoría con el atlas empaquetado.
Los puntos de las alas describen el perímetro desde el tórax. El ala anterior y la posterior tienen bisagras separadas.
"""
import json, math, random, struct, sys
from pathlib import Path

NOMBRES = ['Monarca de cobre', 'Azul de ribera', 'Macaón de azufre', 'Aurora de los prados',
           'Hoja de arce', 'Hoja de olmo', 'Pétalo de cerezo', 'Bráctea del árbol blanco',
           'Polilla luna de los faroles', 'Esfinge de la madreselva']
ANTERIORES = [
 [(0.06,.34),(.16,.57),(.44,.77),(.81,.92),(.97,.91),(.94,.73),(.83,.50),(.72,.34),(.60,.22),(.47,.17),(.32,.20),(.18,.25)],
 [(0.06,.33),(.24,.69),(.55,.88),(.88,.92),(.96,.83),(.92,.62),(.84,.46),(.75,.32),(.63,.21),(.48,.18),(.28,.21)],
 [(0.05,.34),(.20,.52),(.48,.70),(.77,.88),(.96,.96),(.92,.77),(.85,.55),(.72,.35),(.61,.25),(.43,.17),(.23,.23)],
 [(0.06,.37),(.25,.68),(.48,.81),(.72,.87),(.87,.87),(.96,.77),(.92,.62),(.83,.46),(.68,.34),(.50,.25),(.29,.26)],
]
POSTERIORES = [
 [(.07,.74),(.32,.84),(.56,.84),(.77,.73),(.82,.56),(.76,.38),(.62,.22),(.46,.16),(.28,.22),(.16,.36),(.10,.55)],
 [(.07,.76),(.32,.85),(.64,.80),(.81,.68),(.86,.50),(.75,.30),(.55,.19),(.37,.19),(.21,.29),(.13,.49)],
 [(.07,.74),(.34,.86),(.68,.82),(.85,.69),(.82,.54),(.75,.45),(.70,.16),(.66,.06),(.60,.10),(.61,.36),(.49,.24),(.38,.28),(.31,.22),(.19,.37),(.13,.56)],
 [(.06,.75),(.28,.85),(.58,.79),(.73,.69),(.80,.51),(.69,.37),(.54,.27),(.36,.25),(.22,.33),(.13,.46)]
]
HOJAS=[
 [(.46,.08),(.32,.18),(.24,.31),(.04,.37),(.20,.45),(.12,.62),(.31,.58),(.27,.77),(.44,.68),(.53,.97),(.61,.69),(.78,.78),(.73,.60),(.90,.66),(.81,.49),(.97,.42),(.77,.34),(.72,.21),(.54,.11)],
 [(.46,.08),(.34,.17),(.29,.25),(.18,.34),(.23,.36),(.15,.46),(.19,.48),(.15,.58),(.22,.59),(.25,.72),(.33,.73),(.40,.83),(.52,.95),(.62,.80),(.70,.75),(.74,.64),(.82,.59),(.78,.52),(.86,.46),(.78,.40),(.80,.35),(.70,.31),(.65,.22),(.56,.19)],
 [(.49,.09),(.34,.22),(.23,.40),(.14,.59),(.16,.75),(.23,.85),(.35,.90),(.46,.87),(.53,.78),(.59,.90),(.73,.91),(.83,.83),(.87,.68),(.81,.48),(.70,.29)],
 [(.49,.08),(.34,.21),(.19,.44),(.14,.64),(.21,.80),(.34,.89),(.49,.96),(.63,.88),(.79,.84),(.87,.68),(.84,.52),(.70,.31),(.58,.19)]
]
# Fondo, luz, sombra, nervadura, borde, lunar, segundo acento
PALETAS = [
 ['df732d','ffbd5a','a54924','402524','37241e','ffe8af','ebaa59'],
 ['429ab2','9dd7d0','304e78','283b56','27354c','eee6c4','6590ce'],
 ['e1c96c','f6e198','b78d44','44413a','3e3e3a','d7e8c4','dc7443'],
 ['e7dbba','fff0cd','b7b89b','85806b','585c52','fff4c8','ec8d45'],
]
FOLLAJE = [
 ['c46641','e99c59','924948','924342','763a41','f5b76c','ba5745'],
 ['ce9048','edbb6a','99704a','997447','715448','f3d188','c18344'],
 ['e4a298','f6cbc2','bd7784','b9667d','aa6977','f7d9bd','e3a6aa'],
 ['c6b4cb','e9d5d0','997d9e','967590','806d86','f3dfd8','d6b6ca']
]
POLILLAS = [
    ([ (.05,.33),(.21,.60),(.46,.78),(.76,.89),(.96,.83),(.92,.64),(.77,.46),(.53,.30),(.26,.27) ],
     [ (.06,.75),(.34,.83),(.64,.79),(.83,.64),(.81,.52),(.71,.40),(.70,.15),(.61,.02),(.58,.09),(.61,.34),(.41,.26),(.24,.34) ],
     ['a8b9a2','cbd7ad','768c86','706574','5f5662','ead895','864f55']),
    ([ (.04,.31),(.17,.54),(.52,.69),(.98,.86),(.87,.62),(.67,.45),(.51,.30),(.27,.24) ],
     [ (.06,.73),(.35,.81),(.66,.72),(.81,.57),(.76,.39),(.56,.28),(.34,.30),(.15,.47) ],
     ['a9918d','d6c2aa','857986','625762','514955','dec399','bd726b']),
]
def generar(out):
 from PIL import Image,ImageDraw
 out.mkdir(parents=True,exist_ok=True)
 lado=384
 tex=Image.new('RGB',(lado*8,lado*4),'#eee1bd'); registros=[]
 def pintar(col,fila,c,contorno,hoja=False):
  cuadro=Image.new('RGB',(lado,lado),'#'+c[0]);draw=ImageDraw.Draw(cuadro)
  def pts(v):return [(round(x*lado),round((1-y)*lado)) for x,y in v]
  def pol(v,i):draw.polygon(pts(v),fill='#'+c[i])
  def linea(v,i,a):draw.line(pts(v),fill='#'+c[i],width=max(1,round(a*lado)),joint='curve')
  def gota(x,y,r,s,i):
   a,b=pts([(x-r,y+s),(x+r,y-s)]);draw.ellipse([a,b],fill='#'+c[i])
  def mezcla(a,b,k):return tuple(a[j]+(b[j]-a[j])*k for j in (0,1))
  if hoja:
   raiz=(.48,.10);top=(.53,.94)
   pol([(0,0),raiz,top,(.33,1),(0,1)],2)
   for i in range(2,8):
    y=.12+i*.086; x=.48+.048*(y-.1)
    for sign in (-1,1):
     paso=(.21 if col>1 else .29)*math.sin(y*math.pi)
     linea([(x,y),(x+paso*.40*sign,y+.05),(x+paso*sign,y+(.19 if col>1 else .13))], 1 if sign==1 else 3,.012)
   linea([raiz,(.48,.30),(.51,.63),top],3,.023)
   linea([(.49,.12),(.50,.36),(.525,.62),(.53,.86)],5,.011)
   linea(contorno+[contorno[0]],4,.030)
   rng=random.Random(120+col)
   for j in range(130):
    x=rng.uniform(.20,.84);y=rng.uniform(.18,.83);gota(x,y,.0017,.0026,6)
  else:
   raiz=(.075,.38 if fila==0 else .7)
   pol(contorno,4)
   # Fajas teñidas desiguales, con un margen profundo y máculas junto al borde.
   for j in range(len(contorno)-1):
    a,b=contorno[j],contorno[j+1]
    if max(a[0],b[0])<.23:continue
    L=mezcla(raiz,a,.80 if col==2 else .84);R=mezcla(raiz,b,.81 if col==2 else .85)
    pol([mezcla(raiz,a,.09),mezcla(raiz,b,.09),R,L],0 if j%3 else 2)
    if col in (0,1,2):
     pol([mezcla(raiz,a,.22),mezcla(raiz,b,.26),mezcla(raiz,b,.58),mezcla(raiz,a,.62)],1 if j%4 != 0 else 0)
    if col==3 and fila==0 and 2<=j<=6:pol([mezcla(raiz,a,.57),mezcla(raiz,b,.54),R,L],6)
    mid=mezcla(mezcla(raiz,a,.915),mezcla(raiz,b,.915),.52)
    if col<3 and j%2==0:gota(*mid,.018 if fila==0 else .024,.015,5 if col!=2 or fila==0 else 6)
    if col==1 and fila==1 and j in (2,4,6):
     gota(*mezcla(raiz,mid,.89),.048,.046,3);gota(*mezcla(raiz,mid,.89),.026,.024,5)
    if col==2 and fila==0 and j in (1,2,3,4):
     u=mezcla(raiz,a,.58);v=mezcla(raiz,b,.57);w=mezcla(u,raiz,.34);pol([u,v,w],3)
    linea([raiz,mezcla(raiz,a,.45),mezcla(raiz,a,.87)],3,.014 if col!=3 else .008)
   if col==0:
    # Bordes dobles de perlas y una celda cerrada; dentado negro de la monarca.
    for j,(a,b) in enumerate(zip(contorno[2:8],contorno[3:9])):
     for f in (.23,.68):
      z=mezcla(raiz,mezcla(a,b,f),.951);gota(*z,.0095,.0085,5)
    linea([(raiz[0]+.08,raiz[1]),(.35,.55 if fila==0 else .62),(.51,.60 if fila==0 else .56),(.60,.54 if fila==0 else .44)],3,.015)
   elif col==1:
    # Morpho: el azul cruza las celdas con una banda turquesa ondulada y ocelos submarginales.
    zona=[(.18,.39),(.34,.57),(.49,.58),(.65,.72),(.81,.77),(.67,.66),(.52,.60),(.42,.50),(.27,.45)]
    if fila==1:zona=[(x,.49+(y-.56)*.72) for x,y in zona]
    pol(zona,1)
    for x,y in ((.51,.41),(.64,.50),(.76,.56)):
     yy=y if fila==0 else y*.70;gota(x,yy,.031,.019,3);gota(x,yy+.004,.015,.009,5)
   elif col==2:
    if fila==0:
     for xx,yy in ((.34,.55),(.51,.67),(.67,.77)):
      pol([(xx-.045,yy+.035),(xx+.06,yy+.08),(xx+.055,yy-.065),(xx-.06,yy-.22)],3)
    else:
     for x,y in ((.30,.32),(.42,.31),(.55,.35),(.70,.45),(.76,.56)):
      gota(x,y,.045,.024,3);gota(x,y+.005,.027,.012,5)
     gota(.36,.31,.051,.046,3);gota(.36,.31,.036,.030,6)
   elif col==3:
    # Aurora: puntas naranjas y motas oliva en el ala posterior.
    if fila==0:
     gota(.68,.54,.040,.033,4)
     for x,y in ((.82,.79),(.86,.75),(.88,.70)):gota(x,y,.014,.011,4)
    else:
     rng=random.Random(831)
     for k in range(43):
      x=rng.uniform(.18,.69);y=rng.uniform(.31,.74)
      pol([(x,y),(x+.027,y+.014),(x+.010,y-.014),(x-.009,y-.021)],2)
   linea(contorno+[contorno[0]],4,.030)
  tex.paste(cuadro,(col*lado,fila*lado))
 for s in range(4):
  pintar(s,0,PALETAS[s],ANTERIORES[s])
  pintar(s,1,PALETAS[s],POSTERIORES[s])
  pintar(s,2,FOLLAJE[s],HOJAS[s],True)
 # Dos familias nocturnas. La luna tiene ocelos y colas; la esfinge luce una faja oblicua y dos chevrones.
 for k,(anterior,posterior,pal) in enumerate(POLILLAS):
  for fila,contorno in enumerate((anterior,posterior)):
   art=Image.new('RGB',(lado,lado),'#'+pal[0]);d=ImageDraw.Draw(art)
   def px(x,y):return (int(x*lado),int((1-y)*lado))
   def raya(p,i,w):d.line([px(*z) for z in p],fill='#'+pal[i],width=int(w*lado),joint='curve')
   def red(x,y,rx,ry,i):d.ellipse([px(x-rx,y+ry),px(x+rx,y-ry)],fill='#'+pal[i])
   def banda(z,i):d.polygon([px(*p) for p in z],fill='#'+pal[i])
   for j,(x,y) in enumerate(contorno[1:]):
    raya([(.07,.53),(.29,.52+.16*(y-.5)),(x,y)],2,.008)
   if k==0:
    banda([(.14,.50),(.26,.50),(.76,.84),(.96,.86),(.77,.91),(.18,.62)],4)
    raya([(.26,.33),(.47,.36),(.69,.50),(.86,.71)],3,.014)
    for x,y in [(.59,.55 if fila==0 else .59)]:
     for rx,ry,i in [(.111,.079,3),(.092,.065,6),(.073,.051,5),(.049,.033,4),(.020,.020,1)]:
      red(x,y,rx,ry,i)
   else:
    banda([(.10,.34),(.15,.42),(.48,.54),(.84,.76),(.91,.77),(.63,.56),(.29,.39)],1)
    for j in range(2):
     v=j*.11
     raya([(.24+v,.48),(.42+v,.47),(.65+v,.63)],3,.033)
    if fila==1:banda([(.22,.48),(.45,.44),(.65,.46),(.79,.61),(.74,.42),(.60,.30),(.39,.32)],6)
   raya(contorno+[contorno[0]],4,.026)
   tex.paste(art,((4+k)*lado,fila*lado))
 draw=ImageDraw.Draw(tex)
 for i,co in enumerate(['483a37','ddae68','f5dfbc','2b2630']):
  draw.rectangle((i*lado,3*lado,(i+1)*lado-1,4*lado-1),fill='#'+co)
 tex.resize((2048,1024),Image.Resampling.LANCZOS).save(out/'AtlasAlas.png')
 def uv(col,row,p):return ((col+p[0])/8,1-(row+1-p[1])/4)
 for tipo in range(len(NOMBRES)):
  vertices=[];tri=[]
  def vert(p,co):
   vertices.append(tuple(p)+co);return len(vertices)-1
  def cara(a,b,c):tri.extend((a,b,c))
  def lamina(perimetro,centro,s,fil,espacio):
   ci=vert(espacio(*centro),uv(s,fil,centro));rest=[]
   for ring in (.53,1):
    rest.append([])
    for a in perimetro:
     x,y=[centro[j]+(a[j]-centro[j])*ring for j in (0,1)];rest[-1].append(vert(espacio(x,y),uv(s,fil,(x,y))))
   a,b=rest
   for i in range(len(a)):
    j=(i+1)%len(a);cara(ci,a[i],a[j]);cara(a[i],b[i],b[j]);cara(a[i],b[j],a[j])
  def elipse(c,r,col):
   niveles=[]
   for j in range(5):
    ang=-math.pi/2+math.pi*(j+.045)/4.09
    niveles.append([vert((c[0]+r[0]*math.cos(ang)*math.cos(i*math.pi/4),c[1]+r[1]*math.cos(ang)*math.sin(i*math.pi/4),c[2]+r[2]*math.sin(ang)),uv(col,3,(.5,.5))) for i in range(8)])
   for a,b in zip(niveles,niveles[1:]):
    for i in range(8):
     j=(i+1)%8;cara(a[i],a[j],b[j]);cara(a[i],b[j],b[i])
  def varilla(camino,rad,col):
   filas=[]
   for p in camino:
    filas.append([vert((p[0]+rad*math.cos(i*math.pi/2),p[1]+rad*math.sin(i*math.pi/2),p[2]),uv(col,3,(.5,.5))) for i in range(4)])
   for a,b in zip(filas,filas[1:]):
    for i in range(4):j=(i+1)%4;cara(a[i],a[j],b[j]);cara(a[i],b[j],b[i])
  if tipo<4 or tipo>=8:
   polilla=tipo>=8
   s=tipo-8 if polilla else tipo
   anterior,posterior=POLILLAS[s][:2] if polilla else (ANTERIORES[s],POSTERIORES[s])
   for ladoAlas in (-1,1):
    for fil,forma,centro in [(1,posterior,(.40,.55)),(0,anterior,(.48,.46))]:
     def espacio(x,y):return (ladoAlas*(.015+x*(1 if fil==0 else .88)),.035*x+.073*math.sin(x*math.pi)*math.sin(y*math.pi)+(.03 if fil==0 else 0), (y-.5)*(1.22 if fil==0 else .89)+(.19 if fil==0 else -.30))
     lamina(forma,centro,4+s if polilla else s,fil,espacio)
    varilla([(ladoAlas*.032,.03,.28),(ladoAlas*.105,.085,.44),(ladoAlas*.177,.095,.52)],.008,0)
    if polilla:
     for j in range(4):
      x=.072+j*.022;z=.367+j*.040
      varilla([(ladoAlas*x,.074,z),(ladoAlas*(x+.049),.089,z-.012)],.006,1)
    else:elipse((ladoAlas*.177,.097,.524),(.014,.013,.026),1)
   elipse((0,.020,-.16),(.061 if polilla else .044,.056 if polilla else .047,.31 if polilla else .26),0);elipse((0,.041,.10),(.085 if polilla else .068,.081 if polilla else .069,.15 if polilla else .13),0)
   elipse((0,.066,.258),(.062,.055,.062),0)
   for sg in (-1,1):elipse((.043*sg,.079,.282),(.021,.026,.024),3)
   for z in (-.22,-.09):elipse((0,.016,z),(.047,.049,.017),1)
  else:
   s=tipo-4
   def espacio(x,y):return ((x-.50)*(.88 if s==0 else .68),.08*abs(x-.49)*2+.06*math.sin(y*math.pi)-.14*y*y+.10*(x-.5)*y, (y-.5))
   lamina(HOJAS[s],(.49,.48),s,2,espacio)
   varilla([(0,0,-.55),(-.008,.015,-.43),(-.013,.025,-.34)],.015,1)
  registros.append((NOMBRES[tipo],vertices,tri))
 with (out/'ModelosAlas.bytes').open('wb') as f:
  f.write(struct.pack('<I',len(registros)))
  for nombre,vs,ts in registros:
   f.write(struct.pack('<II',len(vs),len(ts)))
   for v in vs:f.write(struct.pack('<5f',*v))
   f.write(struct.pack('<%sH'%len(ts),*ts))
 (out/'geometria.json').write_text(json.dumps(registros))
def blender(out,archivo):
 import bpy
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete()
 mat=bpy.data.materials.new('Pigmentos del jardín');mat.use_nodes=True;mat.diffuse_color=(1,1,1,1)
 tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(out/'AtlasAlas.png'));tex.image.pack()
 mat.node_tree.links.new(tex.outputs['Color'],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
 for i,(nombre,vs,ii) in enumerate(json.loads((out/'geometria.json').read_text())):
  mesh=bpy.data.meshes.new(nombre);mesh.from_pydata([(x,z,y) for x,y,z,u,v in vs],[],[tuple(reversed(ii[k:k+3])) for k in range(0,len(ii),3)])
  mesh.materials.append(mat);uvs=mesh.uv_layers.new(name='Atlas pintado')
  for p in mesh.polygons:
   for j in p.loop_indices:uvs.data[j].uv=vs[mesh.loops[j].vertex_index][-2:]
  obj=bpy.data.objects.new(nombre,mesh);bpy.context.collection.objects.link(obj);obj.location=((i%4)*2.2,(i//4)*2,0)
 bpy.ops.wm.save_as_mainfile(filepath=str(archivo),compress=True)
if __name__=='__main__':
 if '--' in sys.argv:
  out,file=sys.argv[sys.argv.index('--')+1:];blender(Path(out),Path(file))
 else:generar(Path(sys.argv[1]))
