"""Muestras del concepto junto al material aplicado a un plano con la cámara C06.

Se compara a igual tamaño de pincelada en pantalla; la vista del material no incluye la
geometría, los faroles ni la oclusión de la escena. La última comparación se hace en Unity.
"""
import math
from pathlib import Path
import subprocess
import tempfile

from texturas_pantano import FICHAS, N, PINTURA, VISTAS, cara, compensar_luz

# Material, nombre legible, recorte crítico 96×60, cota de su pie, normal del plano, giro del objeto.
# Normal en espacio Unity. Para las piezas verticales, los ejes de textura son x e y.
PANELES = [
    ("Madera","Tablón de pasarela", (527,785),0,(0,1,0),37),
    ("Piedra","Peña de esquisto", (316,644),-.28,(.15,.28,-.95),0),
    ("PizarraMalva","Pizarra del laboratorio",(1210,69),2.6,(.1,.72,-.70),32),
    ("Musgo","Musgo de la orilla",(296,634),0,(0,1,0),-11),
    ("Corteza","Tronco del ciprés",(24,175),.85,(.05,.12,-1),0),
    ("TelaCiruela","Toldo de la caseta",(416,414),1.0,(.05,.65,-.76),-15),
    ("LosaCoro","Losa del mosaico",(434,140),.48,(0,1,0),0),
    ("Raiz","Raíz del Coro",(392,110),.6,(0,.25,-.95),14),
    ("SillarCoro","Sillar de la ruina",(450,112),.95,(.32,.16,-.93),-13),
]


def ppm(ruta,w,h,datos):
    ruta.write_bytes(f"P6\n{w} {h}\n255\n".encode()+bytes(datos))


def swatch(texture, corner, height, normal, angle, metros, size):
    w,h=size
    cx,cy=corner[0]+w/2,corner[1]+h/2
    camera=(-.32,13.81,-44.12)
    d=((cy+877)/4461)
    # A esa fila la cámara corta la horizontal de la cota indicada a este z.
    centro_z=(camera[1]-height)/d
    center=((cx-768)*centro_z/4461,height-camera[1],centro_z)
    numerator=sum(a*b for a,b in zip(normal,center))
    c=math.cos(math.radians(angle))
    s=math.sin(math.radians(angle))
    surface=bytearray()
    for iy in range(h):
        for ix in range(w):
            ray=((corner[0]+ix+.5-768)/4461,-(corner[1]+iy+.5+877)/4461,1)
            depth=numerator/sum(a*b for a,b in zip(normal,ray))
            x,y,z=tuple(a*depth-b for a,b in zip(ray,center))
            u=(c*x-s*z)/metros + .41
            v=(s*x+c*z if normal[1]>=abs(normal[2]) else y)/metros + .63
            # Los PNG tienen el origen arriba, mientras que el UV del shader lo tiene abajo.
            tx,ty=u*N, -v*N
            x0,y0=math.floor(tx),math.floor(ty)
            alpha,beta=tx-x0,ty-y0
            q=[(N*((y0+j)%N)+(x0+i)%N)*3 for i,j in ((0,0),(1,0),(0,1),(1,1))]
            for k in range(3):
                surface.append(round((1-beta)*((1-alpha)*texture[q[0]+k]+alpha*texture[q[1]+k])
                       + beta*((1-alpha)*texture[q[2]+k]+alpha*texture[q[3]+k])))
    return surface


def hoja(directorio):
    VISTAS.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(prefix="pantano-pigmentos-") as t:
        tmp=Path(t)
        tipo = subprocess.check_output(["fc-match","sans","-f","%{file}"],text=True)
        panels=[]
        for nombre,titulo,corner,height,normal,angle in PANELES:
            file=directorio/(nombre+".png")
            datos=subprocess.run(["magick", str(file),"-depth","8","rgb:-"],capture_output=True,check=True).stdout
            datos=compensar_luz(datos,cara(FICHAS[nombre][2]),inversa=False)
            w,h=96,60
            sample=tmp/(nombre+".ppm")
            ppm(sample,w,h,swatch(datos,corner,height,normal,angle,FICHAS[nombre][3],(w,h)))
            p=tmp/(nombre+".png")
            x,y=corner
            plate=["magick","-size","398x165","xc:#262833","-font",tipo,"-pointsize","14",
                    "-gravity","NorthWest","-fill","#e8dfce","-annotate","+4+4",titulo,
                    "(",str(PINTURA),"-crop",f"{w}x{h}+{x}+{y}","+repage","-filter","point","-resize","200%",")",
                    "-geometry","+3+27","-composite","(",str(sample),"-filter","point","-resize","200%",")",
                    "-geometry","+203+27","-composite","-gravity","NorthWest","-fill","#a9a9b4","-pointsize","10",
                    "-annotate","+4+149","RECORTE DE LA PINTURA","-annotate","+203+149","MATERIAL SOBRE UN PLANO",str(p)]
            subprocess.run(plate,check=True)
            panels.append(str(p))
        subprocess.run(["magick","montage",*panels,"-tile","3x3","-geometry","+4+4","-background","#171b24",
                        "-quality","93",str(VISTAS/"pigmentos-y-pintura.jpg")],check=True)
