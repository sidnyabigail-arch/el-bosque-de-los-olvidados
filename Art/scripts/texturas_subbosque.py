"""Pinta los materiales de las terrazas C11 a partir de hileras, cinceladas y esmaltes.
Ejecutar desde cualquier carpeta con python3 e ImageMagick. La loseta se repite en la junta.
"""
from pathlib import Path
from random import Random
import math
import subprocess
from tempfile import TemporaryDirectory

OUT = Path(__file__).resolve().parents[2] / 'ElBosque/Assets/_Project/Art/Textures/Subbosque'
SIZE = 512


def tint(rgb, amount):
    return '#' + ''.join(f'{min(255, max(0, int(v + amount))):02x}' for v in rgb)


def path(points, fill, stroke='none', width=1):
    coords = ' '.join(f'{x:.2f},{y:.2f}' for x, y in points)
    return f'<polygon points="{coords}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'


def stroke(points, col, width):
    coords = ' '.join(f'{x:.2f},{y:.2f}' for x, y in points)
    return f'<polyline points="{coords}" fill="none" stroke="{col}" stroke-linecap="round" stroke-width="{width}"/>'


def courses(rows, cols, palette, joint, seed):
    rng = Random(seed)
    art = [f'<rect width="512" height="512" fill="{joint}"/>']
    heights = [i * SIZE / rows + (rng.uniform(-7, 7) if 0 < i < rows else 0) for i in range(rows + 1)]
    for row in range(rows):
        cell = SIZE / cols
        xs = [(i + (row % 2) * .46) * cell + rng.uniform(-.13, .13) * cell for i in range(cols)]
        for i, x in enumerate(xs):
            right = xs[(i+1) % cols] + (SIZE if i == cols-1 else 0)
            y, bottom = heights[row]+1.3, heights[row+1]-1.3
            color = rng.choice(palette)
            corners = [(x+7,y+1),(right-9,y),(right-2,y+6),(right-2,bottom-5),
                       (right-7,bottom),(x+6,bottom-1),(x+2,bottom-6),(x+2,y+6)]
            scratches = []
            for _ in range(13):
                ax = rng.uniform(x+8,right-14); ay = rng.uniform(y+6,bottom-5)
                span = rng.uniform(2,max(3,(right-x)*.23))
                scratches.append(path([(ax,ay),(min(ax+span,right-6),ay+rng.uniform(-2,2)),(ax+1,ay+2)],tint(color,rng.uniform(-11,11))))
            face = ''.join([path(corners,tint(color,0)),stroke(corners[:3],tint(color,22),2.4),
                            stroke(corners[3:6],tint(color,-20),2),*scratches])
            if rng.random() < .22:
                cx = x+.53*(right-x)
                face += stroke([(cx,y+1),(cx-3,y+7),(cx+1,y+9),(cx-1,y+14)],tint(color,-25),1.5)
            for delta in (-SIZE,0,SIZE):
                art.append(f'<g transform="translate({delta},0)">{face}</g>')
    return ''.join(art)


def medallion():
    art = ['<circle cx="256" cy="256" r="255" fill="#514862"/>']
    for r in (250,236,215,204):
        art.append(f'<circle cx="256" cy="256" r="{r}" fill="none" stroke="#aa90ac" stroke-width="4"/>')
    for i in range(32):
        a = math.tau*i/32
        art.append(stroke([(256+r*math.cos(a),256+r*math.sin(a)) for r in (217,235)],'#aa91a8',3))
    art.append(path([(240,373),(253,310),(248,270),(231,251),(249,260),(258,222),(268,258),(285,243),
                     (270,281),(269,324),(287,363),(310,384),(268,372),(257,381),(255,364),(218,385)],'#c8a7af'))
    rng=Random(111)
    def limb(x,y,angle,length,width,depth):
        ex=x+math.cos(angle)*length; ey=y+math.sin(angle)*length
        art.append(stroke([(x,y),((x+ex)/2+2,(y+ey)/2),(ex,ey)],'#c8a7af',width))
        if depth:
            for d in (-1,1):
                limb(ex,ey,angle+d*rng.uniform(.28,.62),length*.67,width*.65,depth-1)
        else:
            art.append(f'<ellipse cx="{ex:.1f}" cy="{ey:.1f}" rx="5" ry="3" fill="#dbbdc2"/>')
    for a in (-2.75,-2.32,-1.91,-1.52,-1.15,-.80,-.38):
        limb(260,282,a,56,8,4)
    return ''.join(art)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    materials = {
        'Losas del archivo': courses(8,6,[(144,129,155),(155,138,162),(130,119,147),(170,151,170),(144,136,161)],'#5c546f',41),
        'Sillería de las galerías': courses(7,5,[(105,102,131),(120,110,140),(133,120,145),(112,103,128)],'#4e495f',101),
        'Pizarra del pozo': courses(9,6,[(89,81,113),(98,89,123),(106,101,133),(85,86,114)],'#3f3b50',31),
        'Árbol del mosaico': medallion(),
    }
    with TemporaryDirectory() as tmp:
        for name,drawing in materials.items():
            svg=Path(tmp)/'pinceles.svg'
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">'+drawing+'</svg>')
            subprocess.run(['magick','-background','none',str(svg),'-strip','PNG32:'+str(OUT/(name+'.png'))],check=True)

if __name__ == '__main__':
    main()
