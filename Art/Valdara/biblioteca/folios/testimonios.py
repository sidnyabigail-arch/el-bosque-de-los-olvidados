"""Originales de la carta de Mora y el libro de remesas de Lira. Acepta una carpeta de salida."""
from pathlib import Path
import sys, random, math
from PIL import Image, ImageDraw, ImageFont, ImageOps
base = Path(__file__).resolve().parents[4] / 'ElBosque/Assets/_Project'
out = Path(sys.argv[1]) if len(sys.argv) > 1 else base/'Art/Lectura'
out.mkdir(parents=True, exist_ok=True)
W,H=1100,680
brown='#553b30'; red='#873d39'; green='#4a6951'; purple='#6c526f'; gold='#aa794a'
def font(size,small=False):
    family='AlegreyaSC/AlegreyaSC-Medium' if small else 'Alegreya/Alegreya-Regular'
    return ImageFont.truetype(str(base/'UI/Fonts'/(family+'.ttf')),size)
def sheet(seed):
    rnd=random.Random(seed)
    noise=Image.frombytes('L',(W,H),rnd.randbytes(W*H))
    image=ImageOps.colorize(noise,'#dec296','#fbeed1')
    d=ImageDraw.Draw(image)
    d.rounded_rectangle((18,16,W-19,H-17),14,outline=gold,width=4)
    d.rectangle((31,29,W-32,H-30),outline='#c5a779',width=2)
    return image,d
def text(d,x,y,t,size,color=brown,small=False):
    d.text((x,y),t,font=font(size,small),fill=color,anchor='mm')
def symbol(d,x,y,kind):
    d.ellipse((x-48,y-48,x+48,y+48),fill='#f7e6bc',outline=gold,width=5)
    if kind=='rueda':
        d.ellipse((x-30,y-30,x+30,y+30),outline=green,width=6)
        for i in range(8):
            a=math.pi*i/4;d.line((x,y,x+29*math.cos(a),y+29*math.sin(a)),fill=green,width=4)
    elif kind=='farol':
        d.polygon([(x-27,y-17),(x,y-35),(x+27,y-17)],fill=green)
        d.rounded_rectangle((x-19,y-15,x+19,y+18),3,outline=green,width=5)
        d.line((x,y-12,x,y+17),fill=gold,width=4)
        d.line((x,y+19,x,y+32),fill=green,width=5)
    elif kind=='torre':
        d.polygon([(x-23,y-9),(x,y-35),(x+23,y-9)],fill=red)
        d.rectangle((x-18,y-9,x+18,y+29),outline=red,width=5)
        d.arc((x-7,y-1,x+7,y+14),180,360,fill=red,width=4)
    elif kind=='casa':
        d.line([(x-31,y),(x,y-28),(x+31,y),(x+23,y),(x+23,y+26),(x-23,y+26),(x-23,y),(x-31,y)],fill=green,width=5)
        d.rectangle((x-5,y+7,x+5,y+25),outline=green,width=3)
im,d=sheet(83)
text(d,550,72,'Los caminos del reparto',63);text(d,550,132,'CROQUIS DE MORA   ·   VALDARA',30,red,True)
for i in range(4):
    pts=[(x,270+int(44*math.sin(x/142.+.3))+i*6) for x in range(50,1052,5)]
    d.line(pts,fill=['#92a7a0','#afc0b2','#96b0ad','#789694'][i],width=4)
nodes=[(220,329),(550,365),(885,305)]
d.line([(220,329),(318,347),(410,327),(497,339),(550,365),(648,351),(693,320),(785,336),(885,305)],fill='#aa8653',width=11)
for i,(x,y) in enumerate(nodes):
    symbol(d,x,y,('rueda','farol','torre')[i])
    text(d,x,470,('Molino','Paso del farol','Torre')[i],46)
    text(d,x,543,('rueda de agua','farol del este','dos campanadas')[i],29,green)
for x in (80,960,355,743):
    for k in range(3):
        a=x+k*16; y=195+(x%53)+k*9
        d.polygon([(a,y-17),(a-9,y+7),(a+9,y+7)],outline=green,width=2)
im.save(out/'PliegoTestigoMapa.png')
im,d=sheet(76)
text(d,550,70,'Entradas de almacén',60);text(d,550,130,'REGISTRO AISLADO   ·   COPIA DE LIRA',29,red,True)
for i,(x,title,kind,stitches,body) in enumerate([(220,'A · Aceite','rueda',2,'Seis lámparas'),(550,'B · Víveres','casa',2,'Harina y sal'),(880,'C · Bronce','casa',1,'Un repuesto')]):
    d.rounded_rectangle((x-144,196,x+144,535),8,fill='#f1dbaf',outline='#b58c5c',width=3)
    text(d,x,244,title,43)
    d.line((x-90,352,x+98,352),fill=purple,width=19)
    for q in range(stitches): d.line((x+65+q*14,335,x+55+q*14,369),fill='#533528',width=5)
    symbol(d,x-12,351,kind)
    text(d,x,460,body,35,green)
text(d,550,599,'Del recibo   ·   harina y sal   ·   sello de casa, dos puntadas',32,purple)
im.save(out/'PliegoTestigoPaquete.png')
