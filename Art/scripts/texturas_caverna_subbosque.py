"""Dos teselas de pigmento para ElBosque/Dibujo. Ejecutar desde cualquier directorio."""
import math
import random
import subprocess
import tempfile
from pathlib import Path

SIZE = 192
OUT = Path(__file__).resolve().parents[1] / 'Subbosque' / 'texturas'

def poligono(pts, color):
    vec = ' '.join(f'{x:.2f},{y:.2f}' for x,y in pts)
    return f'<polygon points="{vec}" fill="{color}"/>'

def tesela(fragmentos, nombre):
    # Las nueve copias conservan bordes contiguos también en el filtrado trilineal del shader.
    repeticion=''.join(f'<use href="#p" xlink:href="#p" x="{x}" y="{y}"/>' for x in (-SIZE,0,SIZE) for y in (-SIZE,0,SIZE))
    codigo=(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {SIZE} {SIZE}">'
            f'<rect width="{SIZE}" height="{SIZE}" fill="#f7f6fc"/><defs><g id="p">' + ''.join(fragmentos) + '</g></defs>'+repeticion+'</svg>')
    with tempfile.TemporaryDirectory() as work:
        source=Path(work)/'pintura.svg'; source.write_text(codigo)
        subprocess.run(['magick','-background','white','-density','168',str(source),'-filter','Lanczos','-resize',f'{SIZE}x{SIZE}!','-strip',
                        'PNG24:'+str(OUT/(nombre+'.png'))],check=True)

def veta():
    rng=random.Random(417)
    art=[]
    for _ in range(49):
        x,y=rng.randrange(SIZE),rng.randrange(SIZE)
        largo=rng.uniform(15,46);ancho=rng.uniform(.42,1.3);fase=rng.uniform(0,math.tau)
        linea=[]
        for i in range(11):
            t=i/10;linea.append((x+3.3*math.sin(t*3.1+fase)+2*t,y+largo*t))
        der=[(a+ancho*math.sin(math.pi*i/10),b) for i,(a,b) in enumerate(linea)]
        art.append(poligono(linea+list(reversed(der)), rng.choice(('#d1cddc','#dad7e3','#e2deeb','#ebe8f2'))))
    for _ in range(7):
        x,y=rng.randrange(SIZE),rng.randrange(SIZE)
        art.append(f'<path d="M{x} {y} q-4 7 -1 12 q6 -6 1 -12 z" fill="none" stroke="#dedbe7" stroke-width=".8"/>')
    return art

def esquisto():
    rng=random.Random(811)
    art=[]
    for _ in range(42):
        x,y=rng.randrange(SIZE),rng.randrange(SIZE)
        largo=rng.uniform(6,34);grosor=rng.uniform(.7,3.1);frac=rng.uniform(.35,.72)
        pts=[(x,y),(x+largo*frac,y-largo*.44-grosor*.23),(x+largo,y-largo*.71),
             (x+largo*.86,y-largo*.56+grosor*.55),(x+largo*.38,y-largo*.21+grosor)]
        art.append(poligono(pts,rng.choice(('#c9c6d8','#d6d3e0','#dfdbe7','#ece8f0'))))
    for _ in range(45):
        x,y=rng.randrange(SIZE),rng.randrange(SIZE)
        rad=rng.uniform(.4,1.3)
        art.append(poligono([(x,y),(x+rad*2,y-rad*.4),(x+rad,y+rad*.8)],rng.choice(('#dedbe5','#eceadf','#d9d6de'))))
    return art

if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    tesela(veta(),'Fibras de raíz perla')
    tesela(esquisto(),'Lascas de amatista')
