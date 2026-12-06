"""Texturas originales de carpintería y taracea. Ejecutar con Python y Pillow."""
from pathlib import Path
import math, random
from PIL import Image, ImageDraw, ImageEnhance

DIR = Path(__file__).resolve().parent / 'texturas'
DIR.mkdir(exist_ok=True)
N=768
random.seed(416)

def wood(name, color, bark=False):
    image=Image.new('RGB',(N,N),color)
    d=ImageDraw.Draw(image)
    def shade(v): return tuple(max(0,min(255,int(c+v))) for c in color)
    for y in range(N):
        value=6*math.cos(y*.031)+4*math.sin(y*.099)+2*math.sin(y*.23)
        d.line((0,y,N,y),fill=shade(value))
    for _ in range(2100 if bark else 1550):
        x=random.randrange(-200,N); y=random.randrange(N); length=random.randrange(8,300)
        thickness=random.choice([1,1,2,3,5])*(2 if bark else 1)
        bulge=random.uniform(-9,9) * (1.9 if bark else .6)
        path = [(x+length*t/12,y+bulge*math.sin(t*math.pi/12)+1.3*math.sin(t*math.pi/6)) for t in range(13)]
        d.line(path,fill=shade(random.uniform(-38,35)),width=thickness)
    for _ in range(16 if bark else 5):
        x=random.randrange(N); y=random.randrange(N)
        for radius in (36,25,14,6):
            d.arc((x-radius*1.8,y-radius*.42,x+radius*1.8,y+radius*.42),13,333,fill=shade(-27),width=2)
    image.save(DIR/(name+'.png'))
wood('VetaMiel',(166,107,62))
wood('VetaNogal',(116,73,46))
wood('CortezaTallada',(116,73,43),True)
wood('Pergamino',(218,185,128))
def tile(name, base, book=False):
    img=Image.new('RGB',(256,256),base); d=ImageDraw.Draw(img)
    for _ in range(2200):
        x=random.randrange(256);y=random.randrange(256);l=random.randrange(2,11);v=random.randrange(-14,14)
        d.line((x,y,x+l,y+1),fill=tuple(max(0,min(255,k+v)) for k in base))
    if book:
        for v in [15,24,203,214,237]:
            d.line((0,v,256,v),fill=(112,79,45),width=6);d.line((0,v-3,256,v-3),fill=(208,164,80),width=3)
        d.rounded_rectangle((49,52,207,133),10,outline=(194,151,83),width=4)
        for y in [76,86,109]: d.line((73,y,183,y),fill=(217,183,116),width=3)
    img.save(DIR/(name+'.png'))
for name,color in [('Teja',(139,74,51)),('Salvia',(103,110,69)),('Ciruela',(105,68,75)),('Cuero',(141,96,60)),('Azul',(68,86,90))]:
    tile('Lomo'+name,color,True)
for k,c in [('Laton',(193,143,62)),('Hierro',(77,60,49)),('Marfil',(225,205,156)),('Vidrio',(242,193,102)),('Hojas',(103,119,50)),('Lilas',(163,105,176))]:
    tile(k,c)
def radial():
    pattern=Image.open(DIR/'VetaMiel.png').resize((1024,1024)); d=ImageDraw.Draw(pattern); h=512
    def xy(r,a): return (h+r*math.cos(a),h+r*math.sin(a))
    for radius,color,width in [(504,'#5a3b29',12),(491,'#d6a26d',8),(474,'#67412d',6),(405,'#6b4534',6),(393,'#d7a970',5),(348,'#71462c',6),(316,'#d1a56c',4),(82,'#78432a',10),(45,'#cb975c',8)]:
        d.ellipse((h-radius,h-radius,h+radius,h+radius),outline=color,width=width)
    for j in range(12):
        a=2*math.pi*j/12
        d.polygon([xy(70,a-.32),xy(258,a-.30),xy(386,a),xy(249,a+.22),xy(82,a+.27)],fill='#6f5030',outline='#52352a',width=4)
        d.polygon([xy(85,a+.19),xy(386,a),xy(255,a+.18),xy(145,a+.32)],fill='#af824c')
        d.polygon([xy(80,a),xy(224,a-.09),xy(338,a),xy(213,a+.06)],fill='#496044')
    for j in range(52):
        a=2*math.pi*j/52
        d.polygon([xy(411,a),xy(424,a+.008),xy(458,a+.061),xy(433,a+.055)],fill='#705337')
        d.polygon([xy(445,a+.064),xy(457,a+.075),xy(473,a+.113),xy(451,a+.101)],fill='#9e7848')
    grain=Image.open(DIR/'VetaMiel.png').resize(pattern.size)
    Image.blend(pattern,grain,.13).save(DIR/'Taracea.png')
radial()
# Luz del óculo con sus radios; gobo para el foco interior.
g=Image.new('RGB',(512,512)); d=ImageDraw.Draw(g);d.ellipse((37,37,475,475),fill='#fff0c0')
for i in range(8):
 a=i*math.pi/4;d.line((256,256,256+222*math.cos(a),256+222*math.sin(a)),fill='#201813',width=18)
d.ellipse((232,232,280,280),fill='#34271b')
from PIL import ImageFilter
g.filter(ImageFilter.GaussianBlur(4)).save(DIR/'RosetonLuz.png')

# C04.02. Doble página del registro: grupos de tinta, rúbrica y motivos de margen.
def manuscrito_registro():
    r=random.Random(6402)
    im=Image.new('RGB',(768,512),(235,215,169))
    d=ImageDraw.Draw(im)
    for y in range(512):
        v=r.randrange(-3,4)+round(2*math.sin(y/19))
        d.line((0,y,768,y),fill=(233+v,213+v,171+v))
    for x0 in (0,384):
        for pad,c in [(16,(174,134,83)),(20,(197,164,111))]:
            d.rectangle((x0+pad,pad,x0+383-pad,511-pad),outline=c,width=1)
        for j in range(3):
            y=49+j*6
            d.line((x0+122+j*5,y,x0+258-j*6,y),fill=(155,115,71),width=1)
        for row in range(14):
            yy=95+row*25
            x=x0+44+(r.randrange(12,40) if row in (0,7,11) else 0)
            end=x0+(r.randrange(180,281) if row in (6,10,13) else r.randrange(319,350))
            while x<end-8:
                width=min(r.randrange(10,33),end-x)
                pts=[(x+n,yy+int(2*math.sin(n*.53+row))-int(3*math.sin(n*.21+row))+(n%7==0)) for n in range(0,width,2)]
                d.line(pts,fill=r.choice([(83,63,50),(108,83,64),(99,74,53)]),width=r.randrange(3,5))
                x+=width+r.randrange(4,11)
        for xx in (x0+30,x0+350):
            for yy in (29,480):
                d.polygon([(xx-6,yy),(xx,yy-5),(xx+6,yy),(xx,yy+5)],fill=(168,126,68))
        d.arc((x0+225,435,x0+294,459),155,336,fill=(124,77,64),width=2)
    im.save(DIR/'ManuscritoRegistro.png')
manuscrito_registro()
petals=Image.open(DIR/'Lilas.png')
Image.blend(petals,Image.new('RGB',petals.size,(231,173,202)),.49).save(DIR/'PetaloLuz.png')
Image.blend(petals,Image.new('RGB',petals.size,(99,65,127)),.56).save(DIR/'PetaloSombra.png')
