"""Anotaciones y testigos de C04.04 impresos sobre las hojas del lector de Valdara."""
from pathlib import Path
from math import sin, pi
import random
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[4] / "ElBosque/Assets/_Project"
OUT = ROOT / "Art/Lectura"
INK, RUST, FIBER, GREEN = "#392c30", "#873d36", "#ad8753", "#44554e"
W, H = 656, 840

def font(size, family="Alegreya-Regular"):
    directory = "AlegreyaSC" if family.startswith("AlegreyaSC") else "Alegreya"
    return ImageFont.truetype(str(ROOT / "UI/Fonts" / directory / (family + ".ttf")), size)

def paper(right):
    rand = random.Random(8 if right else 7)
    mid = Image.frombytes("L", (64,84), rand.randbytes(64*84)).resize((W,H), Image.Resampling.BILINEAR)
    mid = mid.filter(ImageFilter.GaussianBlur(7))
    grain = rand.randbytes(W*H)
    shade = [int(21*(1-(x if right else W-1-x)/W)**18 + 6*abs(2*x/W-1)**15) for x in range(W)]
    shade_y = [int(7*abs(2*y/H-1)**18) for y in range(H)]
    values = bytes(202+(a-128)//15+(b-128)//29-shade[i%W]-shade_y[i//W] for i,(a,b) in enumerate(zip(mid.tobytes(),grain)))
    return ImageOps.colorize(Image.frombytes("L",(W,H),values), "#684737","#fff7d9", mid="#e7cb9b",midpoint=170)

def rules(d,y):
    d.line((59,y,294,y),fill=FIBER,width=2)
    d.line((362,y,597,y),fill=FIBER,width=2)
    for x,r in [(307,3),(328,6),(349,3)]:
        d.polygon([(x-r,y),(x,y-r),(x+r,y),(x,y+r)],fill=RUST)

def caption(d,y,s):
    d.text((328,y),s,anchor="mt",font=font(26,"AlegreyaSC-Medium"),fill=RUST)

def heading(d,title,sub):
    d.text((328,147),title,anchor="mt",font=font(50),fill=INK)
    d.text((328,221),sub,anchor="mt",font=font(30,"Alegreya-Italic"),fill=GREEN)

def para(d,y,text,size=35):
    f=font(size)
    line=""
    for word in text.split():
        next_line=(line+" "+word).strip()
        if d.textlength(next_line,font=f)>510:
            d.text((73,y),line,font=f,fill=INK)
            y+=46
            line=word
        else: line=next_line
    d.text((73,y),line,font=f,fill=INK)
    return y+55

def pencil(d):
    d.polygon([(190,659),(414,600),(422,613),(198,674)],fill="#a35b36",outline=INK,width=2)
    d.line((196,663,416,605),fill="#e6b46d",width=3)
    d.polygon([(414,600),(446,598),(422,613)],fill="#d7af73",outline=INK,width=2)
    d.polygon([(438,600),(446,598),(439,604)],fill=INK)

def paw(d,x,y):
    d.ellipse((x-35,y-9,x+29,y+39),fill=RUST)
    for dx,dy in [(-38,-13),(-20,-33),(3,-35),(26,-18)]:
        d.ellipse((x+dx-7,y+dy-11,x+dx+7,y+dy+11),fill=RUST)

def leaf(name,title,lines,right=False):
    im=paper(right)
    d=ImageDraw.Draw(im)
    caption(d,65,"Caja de testigos" if right else "Mi cuaderno")
    rules(d,115)
    heading(d,title,"Custodia de la biblioteca" if right else "De mi propia pata")
    y=301
    for line in lines:
        y=para(d,y,line)+14
    if right:
        for idx,(x,label) in enumerate([(204,"Lira"),(444,"Brumo")]):
            d.text((x,554), label, font=font(37,"Alegreya-Italic"),fill=GREEN,anchor="mt")
            d.line((x-63,607,x+62,607),fill=FIBER,width=2)
        paw(d,328,655)
    else:
        pencil(d)
    rules(d,745)
    caption(d,768,"Conforme con la hoja depositada" if right else "Anotación del registro")
    im.save(OUT/(name+".png"),optimize=True)

if __name__ == "__main__":
    for suffix,first in [("Casa","Vi la puerta de la casa de Pip dibujarse en el aire."),
                         ("Cinta","Conté dos puntadas en la cinta de Pip.")]:
        leaf("Memoria"+suffix,"Lo que yo vi",[first,"Dejé el lápiz junto a la campanilla, en el atril."])
    leaf("MemoriaTestigos","Dos testigos",["Vimos al gato escribir esta hoja y dejar su huella en la caja.",
        "Hizo sonar la campanilla por voluntad propia. Guardamos su letra junto a la nuestra."],True)
