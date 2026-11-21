"""Pinceladas del agua y veladuras de los pilotes. Anclas en metros de la escena.

La pintura muestra franjas cortas horizontales sobre agua casi mate. Las
veladuras oscuras y los reflejos de ámbar tienen sitio propio al pie de cada
objeto. Para que también funcionen al caminar, se proyectan en planta.
Genera con python3 Art/scripts/pantano_agua.py (ImageMagick).
"""
import json
import math
import random
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
PLAN = json.loads((ROOT / 'Art/PantanoOlvido/referencia/trazado.json').read_text())
DEST = ROOT / 'ElBosque/Assets/_Project/Art/Textures/Pantano'
WATER = -.34
RADIUS = 32
SIZE = 1536

def render_svg(output, size, background, strokes):
    with TemporaryDirectory() as scratch:
        drawing = Path(scratch) / 'capas.svg'
        drawing.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}">'
                           f'<rect width="{size}" height="{size}" fill="{background}"/>'
                           + ''.join(strokes) + '</svg>')
        subprocess.run(['magick','-background',background,str(drawing),'-alpha','off',
                        '-depth','8','-strip',f'PNG24:{output}'],check=True)

def polygon(points, color):
    coords=' '.join(f'{x:.2f},{y:.2f}' for x,y in points)
    return f'<polygon fill="{color}" points="{coords}"/>'

def tile():
    # Paleta del remanso al sur del tocón; los tonos vecinos se mezclan en grupos
    # de pinceladas, dejando agua quieta entre grupos. Un azulejo ocupa 3 x 4 m.
    size=384
    rng=random.Random(5804)
    strokes=[]
    def dab(x,y,length,height,color):
        p=[(x,y),(x+length*.13,y-height*.35),(x+length*.48,y-height*.44),
           (x+length*.72,y-height*.24),(x+length,y-height*.15),
           (x+length*.91,y+height*.22),(x+length*.43,y+height*.37),(x+length*.12,y+height*.32)]
        for ox in (-size,0,size):
            for oy in (-size,0,size):
                pts=[(a+ox,b+oy) for a,b in p]
                if max(a for a,b in pts)<0 or min(a for a,b in pts)>size or max(b for a,b in pts)<0 or min(b for a,b in pts)>size: continue
                strokes.append(polygon(pts,color))
    for group in range(102):
        u,v=rng.randrange(size),rng.randrange(size)
        palette=rng.choice((('#33535b','#345960','#3c6268'),('#40676d','#446a70','#4b7376'),
                            ('#365e67','#3b6169','#466b70')))
        for k in range(rng.randrange(5,14)):
            length=rng.uniform(4,34)
            dab(u+rng.gauss(0,15),v+rng.gauss(0,12),length,length*rng.uniform(.15,.32),rng.choice(palette))
    # La primera capa vale por la masa; en la segunda se leen trazos de pincel cuadrados.
    for g in range(75):
        cx,cy=rng.uniform(0,size),rng.uniform(0,size)
        for k in range(rng.randrange(3,8)):
            tone=rng.choice(('#517b80','#56878c','#6b9595','#729b99','#416e77'))
            dab(cx+rng.gauss(0,13),cy+rng.gauss(0,10),rng.uniform(3,13),rng.uniform(1.6,5),tone)
    for k in range(130):
        dab(rng.uniform(0,size),rng.uniform(0,size),rng.uniform(2,8),rng.uniform(1,2.8),'#638a88')
    render_svg(DEST/'PinceladasAgua.png',size,'#3b626b',strokes)

def world(x,y,h):
    cam=PLAN['camara']
    cx,cy,cz=cam['posicion']
    depth=(cy-h)*cam['focal']/(y-cam['horizonte'])
    return cx+(x-cam['centro_x'])*depth/cam['focal'],cz+depth

def reflected_banks():
    rng=random.Random(7152)
    shadows=[]
    glints=[]
    ripples=[]
    def project(x,z):
        return (x/RADIUS+1)*SIZE/2,(1-z/RADIUS)*SIZE/2
    def mark(layer,x,z,width,length,color,drift=0):
        pts=[(x-width*.45,z+.03),(x-width*.51,z-length*.27),(x+drift-width*.26,z-length*.78),
             (x+drift-width*.11,z-length),(x+drift+width*.13,z-length*.91),
             (x+drift+width*.42,z-length*.49),(x+width*.48,z-length*.22),(x+width*.37,z+.04)]
        layer.append(polygon([project(px,pz) for px,pz in pts],color))
    for name,width,length in [('cipreses',.62,3.4),('rocas',.75,.52),('juncos',.26,.34),('rodillas',.16,.51)]:
        points=list(PLAN[name])
        if name=='rocas':
            points.extend(p for p in PLAN['bajios'] if p['id'] in ('Banco_De_Pizarras','Risco_De_Entrada'))
        for p in points:
            x,z=world(p['x'],p['y'],p['h'])
            for k in range(3 if name=='cipreses' else 1):
                mark(shadows,x+rng.uniform(-width,width)*.45,z,width*rng.uniform(.6,1.25),
                     length*rng.uniform(.48,1.1),'#a00000',rng.uniform(-.18,.18))
    for path in PLAN['rutas']:
        if path['id']=='coro-centro':continue
        pts=[world(p['x'],p['y'],p['h']) for p in path['puntos']]
        distance=.18
        for (x,z),(u,v) in zip(pts,pts[1:]):
            dx,dz=u-x,v-z
            span=math.hypot(dx,dz)
            if not span:continue
            while distance<span:
                side=path['ancho']*.53
                for sign in (-1,1):
                    px=x+dx*distance/span-sign*dz*side/span
                    pz=z+dz*distance/span+sign*dx*side/span
                    mark(shadows,px,pz,.115,.5,'#760000')
                # Reflejo del tablón, seguido de la mancha vertical y dos roturas de agua.
                    for sideband in range(2):
                        ox=rng.uniform(-.055,.055)
                        mark(shadows,px+ox,pz-.24-sideband*.17,.077,.22,'#ad0000')
                    for j in range(2):
                        mark(ripples,px+rng.uniform(-.09,.09),pz-rng.uniform(.12,.65),
                             rng.uniform(.08,.18),.029,'#00003f')
                mark(shadows,x+dx*distance/span,z+dz*distance/span,path['ancho']*.85,.37,'#640000')
                distance+=1.05
            distance-=span
    for p in PLAN['faroles']:
        x,z=world(p['x'],p['y'],p['h'])
        for i in range(17):
            offset=rng.uniform(.18,.94)
            px=x+.21+rng.gauss(0,.045+offset*.055)
            mark(glints,px,z-offset,rng.uniform(.022,.13),rng.uniform(.01,.075),
                 rng.choice(('#005600','#008a00','#00bd00')))
    # Corriente al SE del banco diagonal de esquisto, con espumas en remanso a sotavento.
    for spot in PLAN['bajios']:
        if spot['id']!='Espuma_De_Cantil': continue
        x,z=world(spot['x'],spot['y'],WATER)
        for k in range(41):
            dx=rng.gauss(0,.41); dz=-abs(rng.gauss(.32,.50))
            mark(ripples,x+dx,z+dz,rng.uniform(.025,.19),rng.uniform(.008,.045),
                 rng.choice(('#00004b','#000078','#00009c','#0000c6')))
    for px,py,w,d,k in [(1180,315,2.1,1.25,33),(454,568,.73,.86,18),(1001,698,.62,.64,15),
                         (785,553,.64,1.03,22),(1451,508,.52,.54,14)]:
        x,z=world(px,py,WATER)
        for i in range(k):
            mark(shadows,x+rng.gauss(0,w*.45),z-rng.uniform(.06,d),rng.uniform(.08,.34),
                 rng.uniform(.18,d*.85),'#8a0000',rng.uniform(-.05,.05))
    render_svg(DEST/'VeladurasAgua.png',SIZE,'#000000',shadows+glints+ripples)

if __name__=='__main__':
    tile()
    reflected_banks()
