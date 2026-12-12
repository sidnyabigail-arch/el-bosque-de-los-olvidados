"""Placa del tope del selector (invernadero del Jardín, C05.03): chapa de latón con las tres estaciones grabadas. La flor y
el copo conservan la pátina oscura; la hoja caída está pulida y hasta ella llegan tres arañazos de la manecilla. Se lee por
las formas y el brillo, también en gris. Opaca, pintada por código (sin imágenes externas).
Uso: python3 -I Art/JardinUltimo/expedicion/generar_desgaste_tope.py  (escribe junto a este script y en Assets/_Project/Art/Models/ExpedicionJardin)."""
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from pathlib import Path
import math, random, shutil

aqui = Path(__file__).resolve().parent
destino = aqui.parents[2] / "ElBosque/Assets/_Project/Art/Models/ExpedicionJardin/DesgasteDelTope.png"
W, H, S = 768, 256, 3                       # tamaño final y supermuestreo
random.seed(20261209)
w, h = W * S, H * S

# Fondo: latón viejo con manchas de pátina y grano fino.
placa = Image.new("RGB", (w, h), (128, 90, 48))
d = ImageDraw.Draw(placa)
for _ in range(2600):
    x, y, r = random.uniform(0, w), random.uniform(0, h), random.uniform(3 * S, 16 * S)
    t = random.uniform(-1, 1)
    d.ellipse([x - r, y - r * .6, x + r, y + r * .6], fill=(int(128 + 20 * t), int(90 + 17 * t), int(48 + 9 * t)))
placa = placa.filter(ImageFilter.GaussianBlur(S * 3))
d = ImageDraw.Draw(placa)
# Bisel (luz arriba, sombra abajo), filete grabado y cuatro remaches.
for i in range(10 * S):
    d.line([(i, i), (w - i, i)], fill=(196, 150, 86))
    d.line([(i, h - 1 - i), (w - i, h - 1 - i)], fill=(66, 42, 22))
d.rounded_rectangle([20 * S, 20 * S, w - 20 * S, h - 20 * S], radius=16 * S, outline=(70, 45, 22), width=4 * S)
for cx in (40 * S, w - 40 * S):
    for cy in (40 * S, h - 40 * S):
        d.ellipse([cx - 11 * S, cy - 9 * S, cx + 11 * S, cy + 13 * S], fill=(60, 38, 20))
        d.ellipse([cx - 10 * S, cy - 10 * S, cx + 10 * S, cy + 10 * S], fill=(168, 122, 66))
        d.ellipse([cx - 6 * S, cy - 7 * S, cx + 1 * S, cy], fill=(228, 190, 124))

def grabado(dibuja, relleno):
    """Dibuja una figura hundida: primero la sombra desplazada, luego el filo claro y encima el relleno."""
    dibuja(5 * S, (58, 36, 18))
    dibuja(-2 * S, (214, 170, 100))
    dibuja(0, relleno)

def flor(o, color):
    cx, cy = 150 * S + o, 128 * S + o
    for k in range(6):
        a = math.tau * k / 6 - math.pi / 2
        px, py = cx + 40 * S * math.cos(a), cy + 40 * S * math.sin(a)
        d.ellipse([px - 24 * S, py - 24 * S, px + 24 * S, py + 24 * S], fill=color)
    d.ellipse([cx - 18 * S, cy - 18 * S, cx + 18 * S, cy + 18 * S], fill=(66, 46, 28) if color == (96, 78, 48) else color)

def copo(o, color):
    cx, cy = 618 * S + o, 128 * S + o
    for k in range(6):
        a = math.tau * k / 6
        ex, ey = cx + 66 * S * math.cos(a), cy + 66 * S * math.sin(a)
        d.line([(cx, cy), (ex, ey)], fill=color, width=11 * S)
        for f, largo in ((.55, 24), (.80, 16)):
            bx, by = cx + 66 * S * f * math.cos(a), cy + 66 * S * f * math.sin(a)
            for lado in (-1, 1):
                b = a + lado * .85
                d.line([(bx, by), (bx + largo * S * math.cos(b), by + largo * S * math.sin(b))], fill=color, width=7 * S)

def girado(x, y, o=0):
    """Coordenadas de la hoja (centro 0,0), ladeada 22 grados, en píxeles de la placa."""
    c, n = math.cos(-.38), math.sin(-.38)
    return ((384 + x * c - y * n) * S + o, (132 + x * n + y * c) * S + o)

def contorno_hoja(o):
    """Hoja caída: forma de almendra con la punta afilada y el borde dentado."""
    arriba, abajo = [], []
    for i in range(41):
        u = i / 40
        x = -84 + 176 * u
        ancho = 62 * math.sin(math.pi * u ** .82) ** .9 * (1 - .06 * (i % 6 == 3))
        arriba.append(girado(x, -ancho, o))
        abajo.append(girado(x, ancho, o))
    return arriba + abajo[::-1]

# Halo del pulido alrededor de la hoja: el latón brilla solo en esa posición.
brillo = Image.new("L", (w, h), 0)
ImageDraw.Draw(brillo).ellipse([262 * S, 22 * S, 506 * S, 234 * S], fill=255)
brillo = brillo.filter(ImageFilter.GaussianBlur(S * 22))
placa = Image.composite(Image.new("RGB", (w, h), (252, 214, 136)), placa, brillo)
d = ImageDraw.Draw(placa)

grabado(flor, (96, 78, 48))
grabado(copo, (96, 78, 48))
d.polygon(contorno_hoja(5 * S), fill=(104, 66, 28))
d.polygon(contorno_hoja(0), fill=(255, 232, 160))
d.line([girado(-112, 4), girado(-84, 0), girado(74, 0)], fill=(176, 122, 52), width=7 * S)      # tallo y nervio
for x in (-52, -20, 12, 42):
    for lado in (-1, 1):
        d.line([girado(x, 0), girado(x + 26, lado * 34)], fill=(176, 122, 52), width=4 * S)

# Tres arañazos de la manecilla: entran desde arriba a la derecha y mueren sobre la hoja.
for i, dx in enumerate((-46, 0, 46)):
    pts = []
    for k in range(31):
        u = k / 30
        pts.append(((520 + dx * .8 - 150 * u + 14 * math.sin(math.pi * u)) * S, (14 + 150 * u + i * 8 - 6 * u * u) * S))
    d.line([(x + 4 * S, y + 4 * S) for x, y in pts], fill=(72, 40, 16), width=8 * S)
    d.line(pts, fill=(255, 248, 214), width=5 * S)

final = placa.resize((W, H), Image.LANCZOS)
final.save(aqui / "DesgasteDelTope.png")
destino.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(aqui / "DesgasteDelTope.png", destino)
print("DesgasteDelTope.png", final.size)
