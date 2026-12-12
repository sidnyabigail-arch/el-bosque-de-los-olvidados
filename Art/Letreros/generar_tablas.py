# Genera las tablas de texto de los letreros de orientación (Molino / Biblioteca), con la flecha a los ocho rumbos (a000 = derecha, a090 = arriba, ...), y las copia a Assets para que las use el constructor (SandboxBuilder.Letreros.cs).
# Uso: python3 -I Art/Letreros/generar_tablas.py   (escribe junto a este script y en ElBosque/Assets/_Project/Art/Letreros)
#
# Diseño (revisión del orquestador 2026-12-09): la flecha ya no va pegada a la última letra. Vive en su propio extremo
# de la tabla, dentro de un medallón claro de cal con filete, y es oscura sobre claro: se lee por la forma y por el
# contraste, no por el color. El texto se ajusta solo al espacio que queda a la izquierda.
from PIL import Image, ImageDraw, ImageFont
import math, os, random, shutil
aqui = os.path.dirname(os.path.abspath(__file__))
destino = os.path.normpath(os.path.join(aqui, "../../ElBosque/Assets/_Project/Art/Letreros"))
fuente = os.path.join(aqui, "../../ElBosque/Assets/_Project/UI/Fonts/AlegreyaSC/AlegreyaSC-Medium.ttf")
W, H = 1024, 384                       # proporción 8:3 = la tabla de 1,12 × 0,42 m del constructor
TINTA, SOMBRA = (244, 232, 196), (70, 42, 22)
CAL = (240, 228, 192)
MARGEN, MEDALLON, HUECO = 44, 270, 34           # el medallón ocupa el extremo derecho; el texto, lo que queda

def flecha(d, grados, cx, cy, escala=1.38):
    # Flecha con asta y punta, girada a múltiplos de 45° en el plano de la tabla (0° = derecha, 90° = arriba). El ángulo sale
    # de la dirección real del camino vista desde la cámara isométrica (SandboxBuilder.Letreros.cs lo calcula y elige el archivo).
    c, s = math.cos(math.radians(grados)), -math.sin(math.radians(grados))   # y de imagen crece hacia abajo
    def p(x, y): return (cx + (x*c - y*s)*escala, cy + (x*s + y*c)*escala)
    pts = [p(-58, -19), p(6, -19), p(6, -52), p(64, 0), p(6, 52), p(6, 19), p(-58, 19)]
    d.polygon(pts, fill=SOMBRA)

def tabla(texto, rumbo):
    random.seed(texto)
    im = Image.new("RGB", (W, H), (150, 104, 62))              # madera clara
    d = ImageDraw.Draw(im)
    for y in range(0, H, 6):                                     # veta
        tono = random.randint(-9, 9)
        d.line([(0, y), (W, y + random.randint(-3, 3))], fill=(150+tono, 104+tono, 62+tono), width=3)
    d.rectangle([10, 10, W-11, H-11], outline=(88, 56, 32), width=10)   # filete
    # Texto: el cuerpo más grande que quepa a la izquierda del medallón.
    libre = W - 2*MARGEN - MEDALLON - HUECO        # el hueco separa el texto del aro del medallón
    tam = 200
    while tam > 90:
        f = ImageFont.truetype(fuente, tam)
        caja = d.textbbox((0, 0), texto, font=f)
        if caja[2] - caja[0] <= libre: break
        tam -= 4
    ancho = caja[2] - caja[0]
    x = MARGEN + (libre - ancho)//2 - caja[0]
    y = (H - (caja[3] - caja[1]))//2 - caja[1]
    d.text((x+4, y+5), texto, font=f, fill=SOMBRA)               # sombra grabada
    d.text((x, y), texto, font=f, fill=TINTA)                    # tinta de cal
    # Medallón de cal con la flecha oscura.
    cx, cy, r = W - MARGEN - MEDALLON//2, H//2, MEDALLON//2 - 10
    d.ellipse([cx-r-8, cy-r-8, cx+r+8, cy+r+8], fill=(88, 56, 32))      # aro de roble oscuro
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=CAL)
    flecha(d, rumbo, cx, cy)
    return im, tam

# La placa de mantenimiento del canal: latón con el texto grabado (mismo texto que TextoDelCanal del constructor).
def placa_del_canal():
    texto = ("El agua del molino|se reparte entre|los soportes|de Valdara.|Este canal lleva|al sector del este").split("|")
    ancho, alto = 1000, 720                                     # 25:18, la cara de 0,46 × 0,33 m
    random.seed("placa")
    im = Image.new("RGB", (ancho, alto), (196, 160, 96))
    d = ImageDraw.Draw(im)
    for y in range(0, alto, 4):                                  # cepillado del latón
        t = random.randint(-7, 7)
        d.line([(0, y), (ancho, y)], fill=(196+t, 160+t, 96+t), width=2)
    d.rectangle([14, 14, ancho-15, alto-15], outline=(112, 84, 44), width=10)
    for cx in (54, ancho-54):                                    # remaches
        for cy in (54, alto-54):
            d.ellipse([cx-17, cy-17, cx+17, cy+17], fill=(112, 84, 44))
            d.ellipse([cx-9, cy-11, cx+7, cy+5], fill=(222, 190, 128))
    f = ImageFont.truetype(fuente, 92)
    paso = 98
    y0 = (alto - paso*len(texto))//2 - 6
    for i, linea in enumerate(texto):
        caja = d.textbbox((0, 0), linea, font=f)
        x = (ancho - (caja[2]-caja[0]))//2 - caja[0]
        y = y0 + i*paso
        d.text((x+3, y+3), linea, font=f, fill=(232, 204, 142))  # canto iluminado del grabado
        d.text((x, y), linea, font=f, fill=(46, 30, 12))
    return im

os.makedirs(destino, exist_ok=True)
placa_del_canal().save(os.path.join(aqui, "placa-canal.png"))
shutil.copyfile(os.path.join(aqui, "placa-canal.png"), os.path.join(destino, "placa-canal.png"))
for texto in ("Molino", "Biblioteca"):
    for rumbo in range(0, 360, 45):
        nombre = f"tabla-{texto.lower()}-a{rumbo:03d}.png"
        im, tam = tabla(texto, rumbo)
        im.save(os.path.join(aqui, nombre))
        shutil.copyfile(os.path.join(aqui, nombre), os.path.join(destino, nombre))
        # Comprobación de legibilidad: la tabla ocupa ~1,12 m; en ISO unos 125 px de ancho a 1080p.
        im.resize((125, 47), Image.LANCZOS).save(os.path.join(aqui, f"prueba-iso-{texto.lower()}-a{rumbo:03d}-140px.png"))
    print(texto, "cuerpo", tam)
