"""Láminas del kit. uv run --with pillow python laminas_talla.py vistas_finales [vista_r1 vista_r3 vista_r4]"""
from pathlib import Path
import sys
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

root=Path(__file__).resolve().parent.parent
review=root/'revision/ronda2/interior'
art=Image.open(root/'conceptos/interior-v1.png').convert('RGB')
current=Path(sys.argv[1])
previous=[Path(p) for p in sys.argv[2:]]
sheets=review/'piezas-2x';sheets.mkdir(exist_ok=True,parents=True)
bg='#32291f';ink='#fae8cc'
def font(sz):
    for pat in ('/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf','/usr/share/fonts/TTF/DejaVuSans.ttf','/usr/share/fonts/noto/NotoSans-Regular.ttf'):
        if Path(pat).exists():return ImageFont.truetype(pat,sz)
    return ImageFont.load_default(size=sz)
def label(sheet,xy,value,sz=18):
    ImageDraw.Draw(sheet).text(xy,value,fill=ink,font=font(sz))
def read(f):return Image.open(f).convert('RGB')
def fit(img,w,h):
    return ImageOps.contain(img,(w,h),Image.Resampling.LANCZOS)
def slot(sheet,img,x,y,w,h):
    item=fit(img,w,h);sheet.paste(item,(x+(w-item.width)//2,y+(h-item.height)//2))
def piece(path):
    im=read(path)
    delta=ImageChops.difference(im,Image.new('RGB',im.size,im.getpixel((0,0))))
    b=delta.convert('L').point(lambda v: 255 if v>15 else 0).getbbox()
    return im.crop(b) if b else im
regions={
 'ArqueriaViva':((468,3,1074,463),'Arquería junto al óculo'),
 'ArqueriaPoniente':((58,90,550,481),'Arquería del armario'),
 'ArqueriaLevante':((976,87,1469,491),'Arquería del archivo'),
 'CostillaViva':((452,97,581,464),'Pilar y bifurcación'),
 'CoronaDelTronco':((163,49,480,181),'Albura de la corona'),
 'CantoIzquierdo1':((288,811,585,1024),'Canto bajo izquierdo'),
 'CantoIzquierdo2':((45,629,386,951),'Canto medio izquierdo'),
 'CantoIzquierdo3':((0,292,130,698),'Hombro izquierdo del corte'),
 'CantoDerecho1':((952,811,1252,1024),'Canto bajo derecho'),
 'CantoDerecho2':((1173,626,1500,957),'Canto medio derecho'),
 'CantoDerecho3':((1398,298,1536,699),'Hombro derecho del corte'),
 'BarandaDeLibros':((362,744,569,915),'Barandilla y libros del umbral'),
 'FarolDeUmbral':((568,714,636,828),'Farol del umbral'),
 'RamoDeUmbral':((550,815,655,952),'Ramo y apoyo cerámico'),
 'HerrajesTraseros':((650,743,889,949),'Anillas y herrajes de las dos hojas'),
 'SaviaEnCorteza':((1057,113,1398,493),'Tronco y venas de savia')}
for key,(box,title) in regions.items():
    reference=art.crop(box).resize(((box[2]-box[0])*2,(box[3]-box[1])*2),Image.Resampling.LANCZOS)
    rw,rh=reference.size;cw=max(260,rw);w=max(rw+cw+30,780)
    panels=[('ISO · 45° / 35°','iso'),('Frente','frente'),('Costado','lado'),('Dorso','dorso')]
    previews=[(tag,piece(p/(key+'-iso.jpg'))) for tag,p in zip(('Ronda 1','Ronda 3','Ronda 4'),previous) if (p/(key+'-iso.jpg')).is_file()]
    sheet=Image.new('RGB',(w,rh+68+240+(202 if previews else 0)),bg)
    label(sheet,(8,6),f'{title} · concepto al 200 %',18)
    sheet.paste(reference,((w-rw-cw)//2,36))
    slot(sheet,piece(current/(key+'-iso.jpg')),(w-rw-cw)//2+rw+7,34,cw,rh)
    label(sheet,((w-rw-cw)//2+rw+11,6),'Blender · ISO',17)
    y=rh+48;ww=w//4
    for i,(txt,view) in enumerate(panels):
        label(sheet,(i*ww+7,y),txt,15);slot(sheet,piece(current/(key+'-'+view+'.jpg')),i*ww+4,y+24,ww-8,186)
    if previews:
        y+=222;ww=w//(len(previews)+1)
        for i,(txt,im) in enumerate(previews+[('Ronda 6',piece(current/(key+'-iso.jpg')))]):
            label(sheet,(i*ww+7,y),txt,15);slot(sheet,im,i*ww+4,y+25,ww-8,165)
    sheet.save(sheets/(key+'-2x.jpg'),quality=90,optimize=True)

before=read(root/'revision/en-juego/07-planta-en-seccion.jpg')
now=read(review/'sala-frontal-6.jpg')
iso=read(review/'sala-iso-6.jpg')
def study(name,images,cols=2,w=780,h=512):
    rows=(len(images)+cols-1)//cols
    sh=Image.new('RGB',(w*cols,(h+37)*rows),bg)
    for i,(subtitle,im) in enumerate(images):
        x=i%cols*w;y=(i//cols)*(h+37)
        label(sh,(x+10,y+5),subtitle,20);slot(sh,im,x+4,y+35,w-8,h)
    sh.save(review/name,quality=91,optimize=True)
study('01-luz-miel.jpg',[('Pintura aprobada',art),('Unity · sección del 29 de noviembre',before),('Blender · sección frontal a 35°',now),('Blender · sudoeste a 45° / 35°',iso)])
study('02-arcos.jpg',[('Pintura · arranque y clave',art.crop((430,0,1100,465))),('Blender · arquería con el óculo',now.crop((246,30,684,327))),
                    ('Blender · primera ronda',read(review/'sala-frontal-1.jpg').crop((246,30,684,327))),('Blender · vista oblicua final',iso.crop((189,31,678,294)))],w=660,h=397)
study('03-umbral.jpg',[('Pintura · el anillo abre paso a la puerta',art.crop((100,609,1443,1024))),('Blender · umbral y hombros del corte',now.crop((15,394,911,626))),
                     ('Blender · primera ronda',read(review/'sala-frontal-1.jpg').crop((15,394,911,626))),('Blender · diagonal de juego',iso.crop((113,373,837,669)))],w=690,h=302)
