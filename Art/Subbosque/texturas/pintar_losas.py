"""Pinta dos losetas repetibles de Subbosque. Ejecutar con Python e ImageMagick."""
from pathlib import Path
from random import Random
import math
import subprocess
from tempfile import TemporaryDirectory

SIDE = 512


def color(rgb, change=0):
    return '#' + ''.join(f'{max(0,min(255,round(v+change))):02x}' for v in rgb)


def polygon(vertices, fill):
    coords = ' '.join(f'{x:.2f},{y:.2f}' for x,y in vertices)
    return f'<polygon points="{coords}" fill="{fill}"/>'


def line(vertices, shade, width):
    coords = ' '.join(f'{x:.2f},{y:.2f}' for x,y in vertices)
    return f'<polyline points="{coords}" fill="none" stroke="{shade}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"/>'


def tile(name, rows, cols, palette, mortar, seed, street, output):
    rng = Random(seed)
    # Los vértices opuestos comparten cota y desplazamiento. El escalonado de la
    # hilada anterior reaparece en el borde contiguo de la repetición.
    levels = [0] + [j*SIDE/rows+rng.uniform(-5,5) for j in range(1,rows)] + [SIDE]
    phase = [rng.uniform(0,math.tau) for _ in range(rows)]
    def ripple(px,row):
        angle=math.tau*px/SIDE
        return (3.6 if street else 1.9)*math.sin(2*angle+phase[row%rows])+1.6*math.sin(5*angle+phase[(row+1)%rows])
    art = [f'<rect width="512" height="512" fill="{mortar}"/>']
    for r in range(rows):
        starts = [round(i*SIDE/cols+(r%2)*SIDE/(2*cols)+rng.uniform(-.15,.15)*SIDE/cols) for i in range(cols)]
        for c,x in enumerate(starts):
            right = starts[(c+1)%cols]+(SIDE if c==cols-1 else 0)
            y,end = levels[r],levels[r+1]
            tilt=rng.uniform(-4,4)
            chip=rng.uniform(3,9)
            face=[(x+6,y+2),(right-8,y+2),(right-2,y+chip),(right+tilt-2,end-6),
                  (right+tilt-8,end-2),(x+tilt+7,end-2),(x+tilt+2,end-8),(x+2,y+7)]
            face=[(px,py + ripple(px,r if i in (0,1,2,7) else r+1)) for i,(px,py) in enumerate(face)]
            col = rng.choice(palette)
            group=[polygon(face,color(col))]
            # Pinceladas de un mismo mineral, en el tono de la cara. Los surcos
            # oscuros están concentrados en las juntas y aristas fracturadas.
            for _ in range(9 if street else 5):
                sx=rng.uniform(x+10,right-19); sy=rng.uniform(y+9,end-10)
                dx=min(right-6-sx,rng.uniform(4,17));dy=rng.uniform(.9,2.5)
                group.append(polygon([(sx,sy),(sx+dx*.65,sy-1.2),(sx+dx,sy+.4),(sx+dx*.16,sy+dy)],color(col,rng.uniform(-7,7))))
            if rng.random() < .51:
                x0,y0=face[0]; x1,y1=face[1]; size=rng.uniform(.14,.56)
                group.append(polygon([(x0,y0),(x1,y1),(x0+(x1-x0)*size,y0+3.5),(x0+4,y0+4.8)],color(col,8)))
            if rng.random() < .31:
                x0,y0=face[3]; x1,y1=face[4]; group.append(polygon([(x0,y0-5),(x1+1,y1),(x1-9,y1+1),(x0-5,y0-3)],color(col,-9)))
            group.append(line(face[:3],color(col,12),1.8))
            group.append(line(face[3:7],color(col,-15),1.6))
            if rng.random()<.23:
                fx=x+(right-x)*rng.uniform(.25,.73)
                fy=end-2+ripple(fx,r+1)
                group.append(line([(fx,fy),(fx+1,fy-4),(fx-3,fy-6),(fx-1,fy-10)],color(col,-21),1.25))
            if street and rng.random()<.21:
                sx,sy=x+6,end-5+ripple(x+6,r+1)
                group.append(polygon([(sx-4,sy),(sx+6,sy-2),(sx+10,sy),(sx+4,sy+1),(sx+1,sy+4)],'#797760'))
                for px,py in [(sx,sy),(sx+4,sy-2),(sx+7,sy)]:
                    group.append(polygon([(px-2,py),(px+1,py-1),(px+2,py),(px,py+1)],'#95916a'))
            for dx in (-SIDE,0,SIDE):
                art.append(f'<g transform="translate({dx},0)">{"".join(group)}</g>')
    svg='<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512">'+''.join(art)+'</svg>'
    output.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as tmp:
        source=Path(tmp)/'placa.svg'
        source.write_text(svg)
        subprocess.run(['magick','-background','none',str(source),'-alpha','off','-strip','PNG24:'+str(output/(name+'.png'))],check=True)


if __name__=='__main__':
    output=Path(__file__).resolve().parent
    tile('Calzada de juntas vivas',7,5,[(153,135,157),(148,134,153),(160,142,156),(145,131,154),(155,139,165),(166,145,153)],'#706371',118,True,output)
    tile('Aparejo de las galerías',8,4,[(111,105,131),(119,110,138),(129,118,145),(118,111,133),(108,101,127)],'#514a60',306,False,output)
