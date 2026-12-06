"""Facsímiles de C04.05. Ejecutar con Pillow; el argumento opcional indica una carpeta de salida."""
import random
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

ROOT = Path(__file__).resolve().parents[4] / "ElBosque/Assets/_Project"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/"Art/Lectura"
W, H = 656, 840
INK, RED, GOLD = "#392b32", "#7c3936", "#956d44"
SAGE, VIOLET = "#37564b", "#654462"


def font(size, name="Alegreya-Regular"):
    family = "AlegreyaSC" if name.startswith("AlegreyaSC") else "Alegreya"
    return ImageFont.truetype(str(ROOT/"UI/Fonts"/family/(name+".ttf")),size)


def sheet(seed, exterior):
    rng = random.Random(seed)
    low = Image.frombytes("L",(45,55),rng.randbytes(45*55)).resize((W,H),Image.Resampling.BICUBIC)
    grain = Image.frombytes("L",(W,H),rng.randbytes(W*H))
    shade_x = [int(22*(1-(W-1-x if exterior else x)/W)**17) for x in range(W)]
    shade_y = [int(9*abs(2*y/H-1)**17) for y in range(H)]
    values = bytes(196+(a-128)//8+(b-128)//29-shade_x[i%W]-shade_y[i//W]
                   for i,(a,b) in enumerate(zip(low.tobytes(),grain.tobytes())))
    tone="#e5cda0" if exterior else "#e3d9b2"
    paper=ImageOps.colorize(Image.frombytes("L",(W,H),values),"#775735","#fff5d7",mid=tone,midpoint=177)
    draw=ImageDraw.Draw(paper)
    if exterior:
        draw.line([(51,26),(49,817)],fill="#c6ac7b",width=1)
        for x,y in [(73,70),(84,83),(532,723),(568,703),(548,687)]:
            for _ in range(16):
                dx=rng.randint(-12,12); dy=rng.randint(-9,9); r=rng.randint(1,3)
                draw.ellipse((x+dx-r,y+dy-r,x+dx+r,y+dy+r),fill=rng.choice(("#bea178","#c7ab80","#ddc59c")))
    else:
        for y in range(67,790,101):
            draw.ellipse((22,y-4,30,y+4),fill="#866c50")
            draw.line((26,y+3,14,y+14),fill="#a98a65",width=2)
    return paper


def text(draw,xy,words,size,face="Alegreya-Regular",ink=INK,anchor="lt"):
    draw.text(xy,words,font=font(size,face),fill=ink,anchor=anchor)


def pen(draw,points,box,color,width):
    """Trazos de cálamo con curvas cúbicas en coordenadas locales de la muestra."""
    x,y,scale = box
    p=points[0]; path=[p]
    for c1,c2,end in points[1:]:
        for i in range(1,14):
            t=i/13; v=1-t
            path.append(tuple(v**3*p[k]+3*v*v*t*c1[k]+3*v*t*t*c2[k]+t**3*end[k] for k in (0,1)))
        p=end
    draw.line([(x+px*scale,y+py*scale) for px,py in path], fill=color, width=round(width*scale),joint="curve")


def handwriting(draw,x,y,plural):
    # Escritura de Nara, incluida la vuelta larga con que deja la «o» sin cerrar.
    box=(x,y,1.14)
    strokes=[
        [(5,27),((8,20),(15,8),(24,11)),((29,15),(28,18),(26,19)),((21,9),(12,26),(16,32)),((19,38),(29,32),(36,22))],
        [(48,13),((37,8),(25,39),(36,36)),((43,33),(48,21),(51,12)),((46,35),(47,39),(60,24))],
        [(60,24),((66,4),(72,9),(65,31)),((78,4),(90,5),(80,31)),((94,4),(106,4),(96,29)),((92,40),(102,37),(112,22))],
        [(112,22),((120,7),(119,12),(114,29)),((109,44),(124,37),(131,23))],
        [(130,22),((138,8),(140,8),(134,32)),((153,2),(161,8),(151,28)),((146,39),(154,38),(168,22))],
        [(181,18),((175,10),(167,20),(164,30)),((160,46),(179,37),(184,17)),((198,4),(209,4),(220,9))],
    ]
    if plural:
        strokes.append([(215,13),((209,17),(205,21),(203,28)),((201,36),(189,41),(193,32)),((198,37),(210,33),(221,24))])
    for s in strokes: pen(draw,s,box,INK,3)
    draw.ellipse((x+134,y+2,x+139,y+7),fill=INK)


def bell(draw,x,y):
    # Rúbrica profesional. El badajo se prolonga en un lazo con dos cortes distinguibles.
    box=(x,y,.91)
    for s in [
        [(4,73),((20,67),(20,51),(30,30)),((36,15),(57,14),(57,33)),((58,45),(54,63),(69,67)),((48,67),(17,81),(4,73))],
        [(30,30),((23,14),(38,4),(44,17)),((47,20),(43,19),(40,21))],
        [(36,72),((39,84),(53,84),(54,73)),((54,65),(45,67),(46,77)),((60,98),(80,66),(112,62))],
        [(84,64),((83,68),(81,73),(80,79))],
        [(92,62),((90,69),(88,72),(87,78))],
    ]: pen(draw,s,box,VIOLET,4)


def page(number, exterior):
    img=sheet(number*7+int(exterior),exterior); d=ImageDraw.Draw(img)
    side="a" if exterior else "b"
    text(d,(W/2,57),"Traída de casa" if exterior else "Armario aislado de Valdara",27,"AlegreyaSC-Medium",RED,"mt")
    d.line((62,108,591,108),fill=GOLD,width=2)
    text(d,(W/2,130),"La carta para Alma" if exterior else "La nota entre los turnos",47,"Alegreya-Regular",INK,"mt")
    text(d,(W/2,200),("Carta enviada por su madre" if exterior else "Manuscrito guardado entre copias"),26,"Alegreya-Italic",SAGE,"mt")
    if number==1:
        above = ["«Alma: los caminos están perdiendo", "sus nombres. Pronto no podré sostenerlos.»"] if exterior else ["«Tomé el camino del Jardín.", "Allí queda un testimonio de Cambio.»"]
        below = "Dos fragmentos de la misma hoja"
        for i,line in enumerate(above): text(d,(W/2,243+i*32),line,27,"Alegreya-Italic",INK,"mt")
        text(d,(78,329),"Encabezamiento",24,"AlegreyaSC-Medium",RED)
        text(d,(98,373),"Alma",46,"Alegreya-Italic") if exterior else text(d,(100,380),"TURNO DE LA FUENTE",33,"AlegreyaSC-Medium",SAGE)
        text(d,(78,489),"Palabra del primer renglón",24,"AlegreyaSC-Medium",RED)
        handwriting(d,134,531,exterior)
        text(d,(78,665),"«Conserva su sonido y busca la torre.»" if exterior else "«El Pantano conserva el de Memoria.»",27,"Alegreya-Italic")
    else:
        above = ["«No quiero olvidarte antes de que", "sepas por qué me quedé. Mamá.»"] if exterior else ["Al pie de la nota se conservan la tinta", "de quien escribió y el sello del archivo."]
        for i,line in enumerate(above): text(d,(W/2,243+i*32),line,27,"Alegreya-Italic",INK,"mt")
        text(d,(78,327),"Bajo la despedida" if exterior else "Al pie de la nota",24,"AlegreyaSC-Medium",RED)
        bell(d,265,355)
        text(d,(78,489),"Huella en el sobre" if exterior else "Sello de custodia",24,"AlegreyaSC-Medium",RED)
        if exterior:
            for x,y,r in [(294,558,14),(310,550,8),(322,561,11),(328,545,5),(346,552,4),(301,572,7),(336,565,5)]:
                d.ellipse((x-r,y-r//2,x+r,y+r//2),fill="#9d7a50")
        else:
            d.rounded_rectangle((259,533,378,588),radius=9,outline=SAGE,width=3)
            text(d,(319,545),"COPIA",28,"AlegreyaSC-Medium",SAGE,"mt")
        below = "Detalle de las marcas del papel"
        text(d,(W/2,664),"El sobre tenía tierra en el pliegue." if exterior else "El sello entró después que la tinta.",26,"Alegreya-Italic",INK,"mt")
    for y in (319,479): d.line((72,y,584,y),fill="#b39c73",width=1)
    d.line((61,739,593,739),fill=GOLD,width=2)
    text(d,(W/2,759),below,25,"AlegreyaSC-Medium",RED,"mt")
    img.save(OUT/f"Nara{number:02}{side}.png",optimize=True)


if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    for num in [1,2]:
        for left in [True,False]: page(num,left)
