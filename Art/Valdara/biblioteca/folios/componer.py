"""Entintar los folios a su resolución de lectura con las tipografías del juego."""
from pathlib import Path
from math import sin, cos, pi
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[4] / 'ElBosque/Assets/_Project'
OUT = ROOT / 'Art/Lectura'
FONTS = ROOT / 'UI/Fonts'
W, H = 656, 840
INK = '#3b302e'
RUST = '#803e36'
OLIVE = '#505c4c'
GOLD = '#a77b45'

def font(size, kind='roman'):
    file = {'roman':'Alegreya/Alegreya-Regular', 'italic':'Alegreya/Alegreya-Italic',
            'small':'AlegreyaSC/AlegreyaSC-Medium'}[kind]
    return ImageFont.truetype(str(FONTS / (file+'.ttf')), size)

def paper(seed, right):
    rng = random.Random(seed)
    noise = Image.frombytes('L',(164,210),rng.randbytes(164*210))
    cloud = noise.resize((W,H),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(7))
    grain = Image.frombytes('L',(W,H),rng.randbytes(W*H))
    # Sombra del lomo, bordes gastados y fibra de dos escalas.
    xs = [int(24*(1-(x if right else W-1-x)/W)**17 + 9*(abs(2*x/W-1))**22) for x in range(W)]
    ys = [int(9*abs(2*y/H-1)**14) for y in range(H)]
    values = bytes(max(0,min(255, 200 + (a-128)//12 + (b-128)//34-xs[i%W]-ys[i//W]))
                   for i,(a,b) in enumerate(zip(cloud.getdata(),grain.getdata())))
    base = Image.frombytes('L',(W,H),values)
    from PIL import ImageOps
    return ImageOps.colorize(base, '#58392e', '#fff6d5', mid='#e4c99a', midpoint=170)

def rule(d,y):
    d.line((65,y,290,y),fill=GOLD,width=2); d.line((366,y,591,y),fill=GOLD,width=2)
    for x in (306,328,350):
        r=5 if x==328 else 3
        d.polygon([(x-r,y),(x,y-r),(x+r,y),(x,y+r)],fill=RUST)

def sign(d,kind,x,y,r):
    if kind=='rueda':
        for f in (1,.78,.18): d.ellipse((x-r*f,y-r*f,x+r*f,y+r*f),outline=OLIVE,width=4)
        for i in range(8):
            a=i*pi/4+.15
            d.line((x+r*.18*cos(a),y+r*.18*sin(a),x+r*.78*cos(a),y+r*.78*sin(a)),fill=OLIVE,width=5)
    if kind=='gota':
        pts=[(x,y-r),(x+.63*r,y-.02*r),(x+.68*r,y+.42*r),(x+.4*r,y+.78*r),(x,y+.9*r),
             (x-.4*r,y+.78*r),(x-.68*r,y+.42*r),(x-.63*r,y-.02*r),(x,y-r)]
        d.line(pts,fill=OLIVE,width=5,joint='curve')
    if kind=='casa':
        d.line([(x-r,y),(x,y-r*.9),(x+r,y),(x+.75*r,y),(x+.75*r,y+.72*r),(x-.75*r,y+.72*r),
                (x-.75*r,y),(x-r,y)],fill=OLIVE,width=5,joint='curve')
        d.rectangle((x-.15*r,y+.14*r,x+.17*r,y+.72*r),outline=OLIVE,width=3)
    if kind=='torre':
        d.line([(x-r*.5,y+r),(x-r*.5,y-r*.4),(x,y-r),(x+r*.5,y-r*.4),(x+r*.5,y+r)],fill=OLIVE,width=4)
        d.arc((x-r*.29,y-r*.36,x+r*.29,y+r*.22),180,360,fill=RUST,width=4)
        d.line((x-r*.3,y,x+r*.3,y),fill=RUST,width=4)

def page(filename, side, series, title, caption, body=None, rows=None, drawing=None, footer=''):
    im=paper(sum(map(ord,filename)), side==1); d=ImageDraw.Draw(im)
    def center(y,s,f,c=INK): d.text((W/2,y),s,font=f,fill=c,anchor='mt')
    center(69,series,font(28,'small'),RUST); rule(d,119)
    center(156,title,font(52)); center(235,caption,font(30,'italic'),OLIVE)
    if body:
        y=310
        for paragraph in body:
            words=paragraph.split(); line=''
            for word in words:
                trial=(line+' '+word).strip()
                if d.textlength(trial,font=font(34))>510:
                    d.text((73,y),line,font=font(34),fill=INK); y+=43; line=word
                else: line=trial
            d.text((73,y),line,font=font(34),fill=INK); y+=61
    if rows:
        for i,(label,value) in enumerate(rows):
            y=319+160*i
            d.line((76,y,580,y),fill=GOLD,width=1)
            d.text((82,y+14),label,font=font(27,'small'),fill=RUST)
            d.text((82,y+57),value,font=font(38),fill=INK)
    if drawing=='cadena':
        for i,key in enumerate(('gota','rueda','casa')):
            x=156+172*i
            sign(d,key,x,552,45)
            center_x=(x,621)
            d.text(center_x,('I','II','III')[i],font=font(26,'small'),fill=RUST,anchor='mt')
            if i<2: d.line((x+61,553,x+110,553),fill=GOLD,width=2)
    elif drawing: sign(d,drawing,328,663,46)
    rule(d,750); center(772,footer,font(25,'small'),OLIVE)
    im.save(OUT/(filename+'.png'),optimize=True)

OUT.mkdir(parents=True,exist_ok=True)
page('Diario01a',0,'Cuaderno del molino','La rueda seca','Notas de la molinera',
     ['Hoy la rueda giró con el canal vacío. Seguí el ruido hasta el soporte.','El mecanismo sigue la casa que recuerda, no la que está delante.'],drawing='rueda',footer='Cuaderno de taller   ·   1')
page('Diario01b',1,'Apuntes de campo','La marca del este','Al margen del croquis',
     ['He marcado la conexión del este para no volver a perderla.','La casa lleva la misma marca que la cinta. En la hoja siguiente dejé el orden del soporte.'],drawing='casa',footer='Cuaderno de taller   ·   2')
page('Diario02a',0,'Cuaderno del molino','El circuito','Del agua a la casa',
     ['Primero entra el agua. Después gira la rueda. Solo entonces la casa recibe la corriente.'],drawing='cadena',footer='Lámina del soporte   ·   3')
page('Diario02b',1,'Notas de reparación','La placa testigo','Última anotación',
     ['Repara el soporte y encaja la placa. Gira los tres signos en el orden del dibujo.','Cuando estén alineados, acércate y haz sonar la campanilla.'],drawing='gota',footer='Cuaderno de taller   ·   4')
data=[
('Habitantes','Hoja de vecindad',[('Vivienda','Casa del farol'),('Responsable','Sin registrar')],[('Vivienda','Casa del farol'),('Responsable','Elio')],'casa'),
('Rutas','Hoja de reparto',[('Destino','Sector sin asignar'),('Carga','Aceite para faroles')],[('Destino','Sector este'),('Carga','Aceite para faroles')],'gota'),
('Campanas','Hoja de mantenimiento',[('Turno','Primer toque'),('Punto de relevo','Entrada cancelada')],[('Turno','Primer toque'),('Punto de relevo','Torre de campanas')],'torre')]
for i,(title,cap,active,old,art) in enumerate(data,1):
    for side,(series,rows) in enumerate((('Registro de la raíz',active),('Copia del armario',old))):
        page(f'Registro0{i}'+('a','b')[side],side,series,title,cap,rows=rows,drawing=art,footer=f'Archivo de Valdara   ·   folio {i}')
page('Atril01a',0,'Biblioteca de Valdara','El atril','Libro de registro',
     ['Aquí dejamos constancia de lo que alguien vio con sus propios ojos.','Cada testigo firma su hoja. Una segunda mano puede añadir una nota, sin borrar la primera.'],footer='Libro de la sala   ·   1')
page('Atril01b',1,'Biblioteca de Valdara','La campanilla','Nota de Lira',
     ['Deja sitio alrededor de la mesa. Para guardar un recuerdo compartido, todos sus testigos deben poder acercarse.'],drawing='torre',footer='Libro de la sala   ·   2')

# La cinta original y el calco de cada cierre comparten escala. La casa descarta el
# aceite y las dos puntadas distinguen el envío de víveres del de bronce.
def sello_envio(d, x, y, marca, puntadas, tela):
    if tela:
        pts=[(x-192,y-28),(x-99,y-43),(x-28,y-30),(x+110,y-35),(x+181,y-49),
             (x+158,y-1),(x+185,y+27),(x+91,y+40),(x-18,y+30),(x-104,y+41),
             (x-182,y+28),(x-160,y+2)]
        d.polygon(pts, fill='#775678',outline='#422f4c',width=4)
        for line in (-20,18):
            for a in range(-135,140,14):
                d.line((x+a,y+line,x+a+7,y+line-1), fill='#c8a2bb',width=2)
    else:
        d.line((x-142,y-6,x+145,y-6),fill='#806953',width=10)
        d.line((x-142,y-1,x+145,y-1),fill='#ba996b',width=3)
    for i in range(puntadas):
        xx=x+65+i*16
        d.line((xx,y-23,xx-10,y+19),fill='#3b302e',width=8)
        d.line((xx,y-23,xx-10,y+19),fill='#e8c58b',width=4)
    d.ellipse((x-68,y-50,x+34,y+52),fill='#bc854e',outline=RUST,width=4)
    d.ellipse((x-61,y-43,x+27,y+45),fill='#eed09a',outline='#955a3c',width=2)
    sign(d,marca,x-17,y,30)

for i,(titulo,marca,puntadas,carga,destino) in enumerate([
        ('I · Rueda','rueda',2,'Aceite para seis lámparas.','Entregado al taller del molino.'),
        ('II · Casa','casa',2,'Tres sacos de harina y uno de sal.','Recibido en el refugio de mantenimiento del este.'),
        ('III · Torre','casa',1,'Una campana de bronce.','Entregada al relevo de la torre.')],1):
    for side in (0,1):
        name=f'Envio0{i}'+('a','b')[side]
        if not side:
            page(name,0,'Pieza testigo','La cinta de Pip','Del cuaderno del gato',
                 ['En la cinta violeta hay una casa. Dos puntadas sujetan el cierre junto al sello.'],
                 footer='Cinta registrada   ·   Valdara')
        else:
            page(name,1,'Archivo de repartos',titulo,'Resguardo del envío',
                 [carga,destino],footer=f'Signatura del estante   ·   {("I","II","III")[i-1]}')
        with Image.open(OUT/(name+'.png')) as original:
            im=original.copy()
        sello_envio(ImageDraw.Draw(im),328,612,'casa' if not side else marca,2 if not side else puntadas,not side)
        im.save(OUT/(name+'.png'),optimize=True)
