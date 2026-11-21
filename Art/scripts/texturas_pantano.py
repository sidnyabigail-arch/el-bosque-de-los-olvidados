#!/usr/bin/env python3
"""Pintura repetible de C06. Regenerar: python3 Art/scripts/texturas_pantano.py --hoja.

Cada ventana de MUESTRAS mide el material *dentro* del PNG original, sin tomar sus píxeles como
textura. La imagen se construye con áreas de pigmento, astillas, surcos y pinceladas. Los cantos,
varillas, juntas de tablones y perfiles de teja ya tienen relieve en los modelos de Blender.
"""
import argparse
import math
from pathlib import Path
import random
import statistics
import subprocess

from texturas_concepto import gamma, guardar_png, lineal

RAIZ = Path(__file__).resolve().parents[2]
PINTURA = RAIZ / "Art/Regions/conceptos-v1/03-pantano-olvido.png"
SALIDA = RAIZ / "ElBosque/Assets/_Project/Art/Textures/Pantano"
VISTAS = RAIZ / "Art/PantanoOlvido/vistas/texturas"
N = 256

# x, y, ancho, alto. Se excluyen huecos grandes, caras vecinas y el brillo de los faroles.
MUESTRAS = {
    # Ventanas de 7 × 5 dentro de testas y caras concretas del puente de entrada.
    # La madera seca tiene luz de ocre; la fibra en sombra puede volverse malva.
    "tabla": [(488,817,7,5), (538,804,7,5), (560,789,7,5), (571,794,7,5),
              (592,780,7,5), (617,771,7,5), (646,771,7,5), (649,750,7,5),
              (668,739,7,5), (673,711,7,5)],
    "tabla clara": [(435,841,7,5), (454,833,7,5), (469,827,7,5), (684,729,7,5),
                    (668,739,7,5), (673,711,7,5), (633,755,7,5), (688,713,7,5), (456,838,7,5)],
    "pilote": [(532,846,7,5), (535,842,7,5), (539,842,7,5), (628,809,7,5),
               (625,820,7,5), (627,813,7,5), (645,807,7,5), (648,804,7,5),
               (678,791,7,5), (683,790,7,5), (677,800,7,5)],
    "roca": [(348, 676, 10, 15), (358, 667, 9, 17), (371, 666, 8, 18), (333, 684, 13, 12)],
    "musgo": [(340, 650, 30, 8), (334, 659, 17, 10), (365, 652, 15, 7)],
    "corteza": [(61, 176, 17, 60), (65, 211, 34, 24), (80, 168, 18, 36)],
    "tela": [(465, 439, 10, 10), (454, 449, 13, 5), (473, 435, 11, 8), (448, 455, 12, 5)],
    "pizarra": [(1212, 87, 39, 9), (1227, 99, 34, 7), (1198, 113, 25, 8)],
    "losa": [(514, 154, 24, 7), (490, 162, 25, 7), (502, 177, 21, 5)],
    "sillar": [(473, 142, 13, 7), (485, 135, 14, 9), (501, 132, 10, 9)],
    "dovela": [(1148, 203, 8, 17), (1160, 185, 8, 9), (1200, 191, 8, 9)],
    "máscara": [(597, 67, 7, 13), (584, 76, 9, 7), (607, 72, 9, 9), (586, 61, 10, 10)],
    "raíz": [(681, 101, 65, 62), (393, 115, 105, 44), (88, 282, 70, 77), (734, 497, 47, 24)],
    "enea": [(596, 927, 9, 27), (576, 948, 16, 15)],
}
# Rango de diez a noventa percentiles: los pigmentos se mezclan sobre las tres masas más
# representativas. El color local de la pintura ya incluye la luz de esa cara.
SOL = tuple(lineal(c) * 1.21 for c in (1, .966, .934))
AMBIENTE = tuple(.45 * lineal(c) for c in (.64, .67, .72))
SOMBRA = (.42, .36, .38)


def cara(incidencia):
    return tuple(a + s * (lineal(v) * (1-incidencia) + incidencia)
                 for a, s, v in zip(AMBIENTE, SOL, SOMBRA))


def media(a, b, t):
    return tuple(round(u + t*(v-u)) for u, v in zip(a, b))


def leer_concepto():
    result = subprocess.run(["magick", str(PINTURA), "-alpha", "off", "-depth", "8", "rgb:-"],
                            capture_output=True, check=True).stdout
    if len(result) != 1536*1024*3:
        raise ValueError("Se esperaba el concepto original de 1536 × 1024")
    return result


def medir(imagen, regiones, muestra=None):
    pixels = []
    for x,y,w,h in regiones:
        for iy in range(y,y+h):
            for ix in range(x,x+w):
                at = (1536*iy+ix)*3
                rgb = tuple(imagen[at:at+3])
                # Separar la talla clara de la piedra y las ramas dentro de este recorte.
                if muestra == "raíz" and not (rgb[0]>150 and rgb[0]-rgb[1] in range(4,40)
                                               and abs(rgb[2]-rgb[0]) < 28):
                    continue
                pixels.append(rgb)
    pixels.sort(key=lambda c: sum(v*k for v,k in zip(c,(.213,.715,.072))))
    def banda(q):
        i = int(len(pixels)*q)
        ancho = max(3,len(pixels)//16)
        grupo = pixels[max(0,i-ancho): i+ancho]
        return tuple(round(statistics.median(c)) for c in zip(*grupo))
    return banda(.1),banda(.5),banda(.89)


class Pintura:
    """Un lienzo toroidal. Un trazo que sale por un borde continúa por el otro."""

    def __init__(self, pigmentos, seed):
        self.n = N
        self.random = random.Random(seed)
        self.tinta,self.base,self.luz = pigmentos
        self.pixels = bytearray(self.base) * (N*N)

    def tono(self, valor):
        # 0 = base. Los extremos medidos se reservan para algún corte o reflejo.
        return media(self.base,self.tinta if valor < 0 else self.luz,min(1,abs(valor)))

    def poligono(self, vertices, color):
        # Relleno a centros de texel. El shader trilineal se encarga del antialias a distancia.
        y0 = math.floor(min(y for _,y in vertices))
        y1 = math.ceil(max(y for _,y in vertices))
        aristas = list(zip(vertices,vertices[1:]+vertices[:1]))
        c = bytes(color)
        for iy in range(y0,y1):
            y = iy + .5
            cortes = []
            for (xa,ya),(xb,yb) in aristas:
                if min(ya,yb) <= y < max(ya,yb):
                    cortes.append(xa+(xb-xa)*(y-ya)/(yb-ya))
            cortes.sort()
            for xa,xb in zip(cortes[::2],cortes[1::2]):
                start,end = math.ceil(xa-.5), math.ceil(xb-.5)
                row = (iy%N)*N
                while start<end:
                    x = start % N
                    length = min(end-start,N-x)
                    at = 3*(row+x)
                    self.pixels[at:at+3*length] = c*length
                    start += length

    def gesto(self, eje, anchos, color):
        """Pincel de canto o de plano. El ancho cambia con la presión en cada vértice."""
        izq,der=[],[]
        for i,((x,y),w) in enumerate(zip(eje,anchos)):
            a,b=eje[max(0,i-1)],eje[min(len(eje)-1,i+1)]
            dx,dy=b[0]-a[0],b[1]-a[1]
            l=math.hypot(dx,dy) or 1
            nx,ny=-dy*w/l,dx*w/l
            izq.append((x+nx,y+ny))
            der.append((x-nx,y-ny))
        self.poligono(izq+der[::-1],color)

    def arrastre(self, x, y, dx, dy, ancho, c, quiebro=0):
        largo=math.hypot(dx,dy) or 1
        nx,ny=-dy/largo,dx/largo
        eje=[(x,y),(x+dx*.23+nx*quiebro,y+dy*.23+ny*quiebro),
             (x+dx*.68+nx*quiebro*.65,y+dy*.68+ny*quiebro*.65),(x+dx,y+dy)]
        self.gesto(eje,[0,ancho,ancho*.60,0],c)

    def fondo(self, cantidad, ancho, alto, fuerza, inclinacion=0):
        r=self.random
        for _ in range(cantidad):
            x,y=r.randrange(N),r.randrange(N)
            dx=r.uniform(ancho*.45,ancho*1.2)
            dy=dx*inclinacion+r.uniform(-alto,alto)*.35
            self.arrastre(x,y,dx,dy,alto*r.uniform(.45,1.2),self.tono(r.uniform(-fuerza,fuerza)),
                          r.uniform(-alto,alto)*.5)


def madera(p):
    """Bloques de color a favor de veta, con el grosor de pincel visible al jugar."""
    r = p.random
    # La cara de cada tabla toma una franja de unos 38 texeles alrededor de V=0.
    # La mezcla entre bandas sigue por la costura V=0/1. Ningún nudo o clavo debe
    # formar una fila a lo largo del puente al repetirse los mismos tres modelos.
    for y, tono, alto in ((-16,.52,7), (-7,-.26,4), (3,.25,5), (12,-.49,5)):
        p.poligono([(-1,y), (N+1,y), (N+1,y+alto), (-1,y+alto)], p.tono(tono))

    # Cada mancha tiene un lado ancho de gubia y se pierde por el otro. Dos o tres
    # planos en una tabla bastan incluso con el filtrado de la cámara de juego.
    for _ in range(100):
        x, y = r.randrange(N), r.randrange(N)
        largo, alto = r.uniform(26, 75), r.uniform(2.6, 6.3)
        valor = r.choice((-.57, -.32, .41, .69))
        p.gesto([(x,y), (x+largo*.19,y-.5), (x+largo*.68,y+.8), (x+largo,y-.5)],
                [0,alto,alto*.58,0], p.tono(valor))

    # Fibra a pincel seco. Interrumpida y corta, sin estrías sobre toda la pieza.
    for _ in range(116):
        x, y = r.randrange(N), r.randrange(N)
        largo, giro = r.uniform(8, 28), r.uniform(-1.5, 1.5)
        p.arrastre(x, y, largo, giro, r.uniform(.75, 2.1),
                   p.tono(r.choice((-.68, -.51, .62, .83))), giro*.48)

    # En las vigas más altas también se ven los laterales de la baldosa. Reservar
    # allí algunos islotes de fibra rota mantiene las caras del puente tranquilas.
    for y in (62, 130, 192):
        x = r.randrange(N)
        p.gesto([(x-15,y+1), (x-7,y+2), (x-1,y-1), (x+4,y-2), (x+15,y)],
                [0,.75,1.5,.9,0], p.tono(-.72))
        p.arrastre(x-6, y+2, 13, -.15, .9, p.tono(.58))


def piedra(p, acabado):
    """Planos de esquisto. No hay aparejo dibujado: cada losa, dovela y teja tiene su malla."""
    r=p.random
    suave = acabado in ("máscara","dovela")
    peso=.45 if suave else .65
    p.fondo(95,44,9,.26 if suave else .38,-.22)
    for _ in range(69):
        x,y=r.randrange(N),r.randrange(N)
        l=r.uniform(6,36)
        p.poligono([(x,y),(x+l*.24,y-2),(x+l,y-r.uniform(3,8)),(x+l*.65,y+1),(x+2,y+4)],
                   p.tono(r.uniform(-peso,peso)))
    for _ in range(7 if suave else 13):
        x,y=r.randrange(N),r.randrange(N)
        etapa=r.uniform(8,26)
        a=(x+etapa,y-etapa*.21)
        b=(a[0]+3,a[1]+3)
        c=(b[0]+r.uniform(5,18),b[1]-3)
        p.gesto([(x,y),a,b,c],[0,.74,1.2,0],p.tono(-.55))
        p.arrastre(a[0]+4,a[1]+4,c[0]-a[0]-2,-2,.95,p.tono(.64))
    if acabado=="pizarra con liquen":
        for _ in range(7):
            x,y=r.randrange(N),r.randrange(N)
            for _ in range(r.randrange(3,7)):
                xx,yy=x+r.randrange(-12,12),y+r.randrange(-5,5)
                p.arrastre(xx,yy,r.uniform(4,12),-2,r.uniform(1,3),media(p.base,(131,125,61),.55))


def corteza(p):
    """Gajos anchos que suben y se juntan. Bajo las ramas se leen cintas y horquillas."""
    r=p.random
    for i in range(13):
        x=i*N/13+r.uniform(-6,6)
        y=r.uniform(-60,50)
        signo=r.choice((-1,1))
        for j in range(3):
            yy=y+j*91
            xx=x+signo*10*math.sin(j*2)
            puntos=[(xx,yy),(xx-8*signo,yy+21),(xx-10*signo,yy+48),(xx+2*signo,yy+77),(xx+4*signo,yy+103)]
            p.gesto(puntos,[0,7,6.5,3,0],p.tono(r.uniform(-.6,.55)))
            if j==1 or i%3==0:
                p.gesto([(u-3,v-2) for u,v in puntos],[0,1.6,2.4,1,0],p.tono(-.83))
                p.gesto([(puntos[2][0]-14,yy+28),puntos[2],puntos[3]],[0,1.3,0],p.tono(-.68))
    # Luz del cielo malva y reflejos ocres irregulares sobre crestas de corteza.
    for _ in range(14):
        x, y = r.randrange(N), r.randrange(N)
        color = media(p.base, r.choice(((114, 83, 57), (91, 75, 98))), .55)
        p.arrastre(x, y, r.uniform(-7, 6), r.uniform(17, 56), r.uniform(1.4, 3), color, 2.6)
    for _ in range(66):
        x,y=r.randrange(N),r.randrange(N)
        p.arrastre(x,y,r.uniform(-4,7),r.uniform(8,38),r.uniform(.8,2),p.tono(r.uniform(-.55,.65)),2)


def musgo(p):
    """Manchas cerradas de cojín, cada una con borde de pequeños lóbulos irregulares."""
    r=p.random
    p.fondo(110,36,12,.63)
    for _ in range(58):
        x,y=r.randrange(N),r.randrange(N)
        s=r.uniform(2.3,5.8)
        color=p.tono(r.choice((-.45,-.28,.32,.4,.54)))
        for j in range(r.randrange(4,10)):
            xx=x+r.uniform(-7,8)
            yy=y+r.uniform(-6,5)
            p.poligono([(xx-s,yy),(xx-s*.48,yy-s*.76),(xx+s*.44,yy-s),
                        (xx+s,yy-s*.25),(xx+s*.70,yy+s*.42),(xx-s*.68,yy+s*.6)],color)
        p.arrastre(x-5,y-5,7,-1.6,1.7,p.tono(.68))


def tela(p):
    """Tela mate en piezas de lona. Un pliegue ancho termina en dos pinceladas secas."""
    r=p.random
    p.fondo(70,52,10,.30,-.36)
    for i in range(7):
        x=i*36+r.uniform(-9,7)
        y=r.randrange(N)
        puntos=[(x,y),(x-10,y+28),(x-6,y+62),(x-18,y+101),(x-24,y+134)]
        p.gesto(puntos,[0,5.6,8,4.5,0],p.tono(-.58))
        p.gesto([(u+8,v-3) for u,v in puntos],[0,1.2,3.2,1.8,0],p.tono(.47))
    for _ in range(30):
        p.arrastre(r.randrange(N),r.randrange(N),r.uniform(3,9),r.uniform(-2,.5),.8,p.tono(.52))


def nervios(p, raiz):
    r=p.random
    for _ in range(50 if raiz else 62):
        x,y=r.randrange(N),r.randrange(N)
        length=r.uniform(30,100)
        p.arrastre(x,y,r.uniform(-19,8),length,r.uniform(1,3.4),p.tono(r.uniform(-.56,.6)),
                   r.uniform(2,7))


def limo(p):
    r=p.random
    p.fondo(130,45,13,.56,-.15)
    for _ in range(46):
        x,y=r.randrange(N),r.randrange(N)
        p.arrastre(x,y,r.uniform(4,24),r.uniform(-2,5),r.uniform(1,2.4),p.tono(.45))


# Archivo → tipo de pincel, muestra, incidencia en el shader y metros de repetición.
# Pizarra: separados por materia y no por múltiplos RGB, el liquen varía además el tono del reflejo.
FICHAS = {
    "Madera": ("madera","tabla",1.,1.6), "MaderaClara": ("madera","tabla clara",1.,1.6),
    "MaderaOscura": ("madera","pilote",.53,1.6), "Piedra": ("roca","roca",.58,1.6),
    "LosaCoro": ("losa","losa",1.,1.6), "SillarCoro": ("sillar","sillar",.66,1.6),
    "PiedraCalida": ("dovela","dovela",.66,1.6),
    "PizarraUmbria": ("pizarra","pizarra",.82,1.25), "PizarraMalva": ("pizarra clara","pizarra",.82,1.25),
    "PizarraLiquen": ("pizarra con liquen","pizarra",.82,1.25),
    "Musgo": ("musgo","musgo",.90,1.2), "Corteza": ("corteza","corteza",.45,2.),
    "TelaCiruela": ("tela","tela",.69,1.6), "TelaBrezo": ("tela clara","tela",.69,1.6),
    "Mascara": ("máscara","máscara",.65,1.6), "Raiz": ("raíz","raíz",.69,1.6),
    "Juncos": ("enea","enea",.81,1.6),
    "TierraIsla": ("limo","musgo",.95,3.2), "Fango": ("limo","roca",.54,3.2)
}


def pigmentos(nombre, referencia, medidos):
    oscuro,centro,luz=medidos[referencia]
    def mezclar(hacia, factor):
        return tuple(media(c,hacia,factor) for c in (oscuro,centro,luz))
    if nombre in ("Madera", "MaderaClara"):
        # En el par pintura/captura de la entrada una cara con objetivo (163,118,119)
        # daba (166,124,133) después de la luz ambiente y el acabado de imagen.
        # Deshacer esa dominante aquí permite conservar ocre y cobre en el juego.
        return tuple(tuple(round(v*k) for v,k in zip(c,(.982,.952,.895)))
                     for c in (oscuro,centro,luz))
    if nombre=="PizarraUmbria":
        return mezclar((56,49,72),.34)
    if nombre=="PizarraMalva":
        return mezclar((122,101,135),.28)
    if nombre=="PizarraLiquen":
        return mezclar((121,116,54),.61)
    if nombre=="TelaBrezo":
        return mezclar((159,103,126),.50)
    if nombre=="Fango":
        return mezclar((38,63,67),.78)
    if nombre=="TierraIsla":
        return mezclar((80,75,60),.47)
    return oscuro,centro,luz


def compensar_luz(pixels, iluminacion, inversa=True):
    tablas=[]
    for f in iluminacion:
        tablas.append(bytes(round(255*gamma(lineal(i/255)/(f if inversa else 1/f))) for i in range(256)))
    out=bytearray(pixels)
    for k,tabla in enumerate(tablas):
        out[k::3]=out[k::3].translate(tabla)
    return out


def crear(nombre, medidos):
    tecnica,ref,incidencia,_ = FICHAS[nombre]
    p=Pintura(pigmentos(nombre,ref,medidos),sum((i+19)*ord(c) for i,c in enumerate(nombre)))
    if tecnica=="madera": madera(p)
    elif tecnica.startswith("tela"): tela(p)
    elif tecnica=="corteza": corteza(p)
    elif tecnica=="musgo": musgo(p)
    elif tecnica=="limo": limo(p)
    elif tecnica in ("raíz","enea"): nervios(p,tecnica=="raíz")
    else: piedra(p,tecnica)
    return compensar_luz(p.pixels,cara(incidencia))


def filas(pixels):
    return [pixels[i:i+N*3] for i in range(0,len(pixels),N*3)]


def ejecutar(argv):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nombres",nargs="?",help="Nombres de texturas separados por coma.")
    parser.add_argument("--hoja",action="store_true",help="Dibujar el control de escala y color")
    parser.add_argument("--salida",type=Path,default=SALIDA)
    args=parser.parse_args(argv)
    original=leer_concepto()
    medidos={ref:medir(original,r,ref) for ref,r in MUESTRAS.items()}
    nombres=args.nombres.split(",") if args.nombres else FICHAS
    args.salida.mkdir(parents=True,exist_ok=True)
    for nombre in nombres:
        datos=crear(nombre,medidos)
        guardar_png(args.salida/f"{nombre}.png",N,filas(datos))
        print(f"{nombre:15} muestra {medidos[FICHAS[nombre][1]][1]}, base {pigmentos(nombre,FICHAS[nombre][1],medidos)[1]}")
    if args.hoja:
        from texturas_pantano_muestras import hoja
        hoja(args.salida)


if __name__=="__main__":
    import sys
    ejecutar(sys.argv[1:])
