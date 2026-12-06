"""Comparación de cada mueble con su recorte a doble resolución y sus cuatro vistas ortogonales."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
B=Path(__file__).resolve().parent
R=B/'revision'
ref=Image.open(B.parent/'conceptos/interior-v1.png').convert('RGB')
try:font=ImageFont.truetype('/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf',19)
except OSError:font=ImageFont.load_default(size=19)
crops={'Armario':(183,159,525,522),'MesaCotejo':(143,499,462,710),'Archivo':(1019,195,1360,519)}
def piece(pic):
    im=Image.open(pic).convert('RGBA')
    return im.crop(im.getbbox())
for key,bounds in crops.items():
    orig=ref.crop(bounds)
    orig=orig.resize((orig.width*2,orig.height*2),Image.Resampling.LANCZOS)
    # Recorte y modelo ocupan cajas iguales con márgenes; la ampliación del concepto es exactamente 2×.
    sheet=Image.new('RGB',(orig.width*2+30,orig.height+54),(79,66,53))
    sheet.paste(orig,(8,42))
    art=ImageOps.contain(piece(R/(key+'-v2.png')), (orig.width,orig.height),Image.Resampling.LANCZOS)
    left=orig.width+21+(orig.width-art.width)//2
    sheet.paste(art,(left,42+(orig.height-art.height)//2),art)
    d=ImageDraw.Draw(sheet);d.text((10,9),'Concepto · detalle al 200 %',font=font,fill=(248,231,199))
    d.text((orig.width+22,9),key.replace('MesaCotejo','Mesa de cotejo')+' · modelo final',font=font,fill=(248,231,199))
    sheet.save(R/(key+'-comparacion-2x.jpg'),quality=92)
    labels=['frente','costado','cenital','dorso']
    strip=Image.new('RGB',(4*306,333),(79,66,53));d=ImageDraw.Draw(strip)
    for i,name in enumerate(labels):
        shot=piece(R/(key+'-'+name+'.png'));shot.thumbnail((290,280),Image.Resampling.LANCZOS)
        strip.paste(shot,(i*306+(306-shot.width)//2,21+(279-shot.height)//2),shot)
        d.text((i*306+14,303),name.capitalize(),font=font,fill=(248,231,199))
    strip.save(R/(key+'-cuatro-vistas.jpg'),quality=88)
