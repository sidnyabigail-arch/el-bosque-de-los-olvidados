"""python comparar_v3.py <directorio de rondas> <última ronda> <galería aislada>"""
import json
import math
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

base=Path(__file__).resolve().parent.parent
work=Path(sys.argv[1])
render=work/sys.argv[2]
isolated=work/sys.argv[3]
dest=base/'revision/ronda2/exterior'
dest.mkdir(parents=True,exist_ok=True)
painting=Image.open(base/'conceptos/acceso-v1.png').convert('RGB')
background='#302b27';paper='#e7ddca';ink='#dbccad'
regular='/usr/share/fonts/liberation/LiberationSans-Regular.ttf'
bold='/usr/share/fonts/liberation/LiberationSans-Bold.ttf'
def font(sz,heavy=False):return ImageFont.truetype(bold if heavy else regular,sz)
def write(canvas,xy,string,size=25,heavy=False,color=paper):
    ImageDraw.Draw(canvas).text(xy,string,font=font(size,heavy),fill=color)
def load(d,n):return Image.open(d/(n+'.jpg')).convert('RGB')
def fit(img,w,h):
    img=img.copy();img.thumbnail((w,h),Image.Resampling.LANCZOS)
    return img
def center(canvas,im,x,y,w,h):
    canvas.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2))
def save(im,name):im.save(dest/(name+'.jpg'),quality=91,optimize=True,subsampling=0)
def double(im):return im.resize((im.width*2,im.height*2),Image.Resampling.LANCZOS)

def point(name,title,rows):
    w=max(r[1][2]-r[1][0] for r in rows)*2
    h=sum(2*(r[1][3]-r[1][1])+58 for r in rows)+115
    page=Image.new('RGB',(2*w+72,h),background)
    write(page,(20,12),title,32,True)
    write(page,(22,60),'Pintura de Valdara  ·  recortes al 200 %',23)
    write(page,(w+42,60),'Blender  ·  modelo v3',23)
    y=106
    for label,crop,shot,model in rows:
        art=double(painting.crop(crop))
        mh=art.height
        write(page,(21,y),label,23,True);y+=31
        center(page,art,18,y,w,mh)
        sample=load(render,shot).crop(model)
        sample=sample.resize((round(sample.width*mh/sample.height),mh),Image.Resampling.LANCZOS)
        if sample.width>w:
            sample=fit(sample,w,mh)
        center(page,sample,w+41,y,w,mh)
        y+=mh+27
    save(page,name)

point('04-raices-hiedra-y-glicinas-2x','04   Raíces, hiedra y glicinas',[
 ('Contrafuerte que abraza los libros',(67,206,644,878),'bosque',(28,38,770,906)),
 ('Escamas y musgo en una curva',(206,507,438,755),'bosque',(106,325,353,575)),
 ('Manto de glicina bajo la horquilla',(369,325,515,489),'bosque',(337,284,500,485)),
 ('Orla baja entre raíces',(93,809,369,983),'bosque',(103,744,472,900))])
point('05-ventana-y-faroles-2x','05   Vidrios de la biblioteca',[
 ('Óculo de ocho radios',(622,169,839,361),'portada',(264,95,580,407)),
 ('Farol del lado del librero',(689,425,777,555),'portada',(257,568,401,800)),
 ('Farol del lado de las malvas',(902,414,1001,553),'portada',(707,508,851,756))])
point('06-escalera-y-barandillas-2x','06   Acceso desde el camino del puente',[
 ('Seis peldaños y desembarco',(800,625,1168,885),'gradas',(260,203,949,775)),
 ('Libros y pasamanos de la izquierda',(461,590,826,769),'gradas',(155,328,474,599)),
 ('Libros al otro lado del paso',(979,557,1237,731),'gradas',(547,123,829,361))])

def overview():
    # Las tomas históricas se reúnen cuando se conserva la carpeta temporal de las rondas.
    # Las láminas de piezas y la vuelta también se reproducen sólo con el archivo final.
    if all((work/d/'fachada.jpg').exists() for d in ('v2','r1','r2','r3','r5','r6',sys.argv[2])):
        pts=[('Pintura aprobada',painting)]+[
            (label,load(work/d,'fachada')) for d,label in [
               ('v2','Punto de partida · v2'),('r1','R1 · volumen y acceso'),('r2','R2 · librero despejado y pasamanos'),
               ('r3','R3 · lechos de musgo y seis huellas a la vista'),('r5','R5 · raíces a distintas alturas'),
               ('r6','R6 · orla de hojas y corteza pintada'),(sys.argv[2],'R8 · fibra y cristal miel')]]
        w=728;h=500
        page=Image.new('RGB',(w*2,h*4+65),background)
        write(page,(17,13),'Biblioteca de Lira     |     Rondas en Blender · cámara 45° / 35°',29,True)
        for i,(label,im) in enumerate(pts):
            x=i%2*w;y=64+i//2*h
            write(page,(x+13,y),label,22)
            center(page,fit(im,w-18,h-43),x+8,y+32,w-16,h-38)
        save(page,'rondas-de-fachada')
    page=Image.new('RGB',(1500,1180),background)
    write(page,(17,10),'Acceso de Lira · vuelta al modelo',30,True)
    for i,(name,label) in enumerate([('fachada','Isométrica 45°/35°'),('oeste','Costado del librero'),
                                     ('dorso','Dorso'),('este','Costado del puente')]):
        x=i%2*750;y=53+i//2*563;write(page,(x+12,y),label,23)
        center(page,fit(load(render,name),730,515),x+9,y+34,730,515)
    save(page,'vuelta-al-modelo')

def variants():
    modes={
        'raices':('Raíces y contrafuertes',(192,358,449,573),'04'),
        'sotobosque':('Matas entre los apoyos',(51,795,273,995),'04'),
        'glicinas':('Glicinas colgantes',(376,327,528,509),'04'),
        'vidrios':('Cristales del acceso',(619,159,850,366),'05'),
        'huellas':('Escalones y encuentro lateral',(821,659,1100,866),'06'),
        'barandillas':('Barandas, postes y pasamanos',(479,593,782,766),'06')}
    for name,(heading,ref,num) in modes.items():
        pieces=json.loads((isolated/(name+'.json')).read_text())
        atlas=Image.open(isolated/(name+'.png')).convert('RGBA')
        cols=min(4,len(pieces));cw=300;ch=245
        width=1134; height=547
        tw=2*width
        sheet=Image.new('RGB',(tw,100+height*math.ceil(len(pieces)/2)),background)
        write(sheet,(15,9),heading,33,True)
        write(sheet,(16,54),'Pintura al 200 % a la izquierda de cada pareja. Malla aislada desde 45° / 35° a la derecha.',21)
        for i,key in enumerate(pieces):
            x=(i%2)*width;y=100+(i//2)*height
            write(sheet,(x+12,y),key,23,True)
            r=ref
            if 'Farol' in key:r=(690,427,789,561) if 'Izquierdo' in key else (898,411,994,555)
            elif 'Derech' in key and name=='barandillas':r=(981,558,1240,743)
            elif key in ('Raiz_Descansillo',):r=(1047,370,1320,609)
            elif 'Sotobosque' in key and i%2:r=(1176,641,1429,821)
            elif name=='glicinas' and i%2:r=(866,283,1047,494)
            elif name=='huellas' and i%2:r=(965,715,1232,942)
            art=double(painting.crop(r))
            center(sheet,fit(art,522,490),x+5,y+34,522,490)
            tx=i%cols*cw;ty=i//cols*ch
            crop=atlas.crop((tx,ty,tx+cw,ty+ch)).resize((600,490),Image.Resampling.LANCZOS)
            pad=Image.new('RGB',(600,490),'#b8aa8f');pad.paste(crop,(0,0),crop)
            sheet.paste(pad,(x+529,y+34))
        save(sheet,num+'-piezas-'+name+'-2x')
overview()
variants()
