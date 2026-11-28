"""Los 10 puntos de color del árbol (ronda 5, 2026-11-25), en la zona 770x450+385+10, sobre imágenes a 1x (770 × 450): el recorte
de la pintura y la captura de Unity de esa zona reducida (CorazonReview.Capture(..., new Rect(385, 10, 770, 450)) a 1540 × 900). Cada punto es una zona pequeña con una
máscara (corteza, copa o todo) y un estadístico: la mediana, o el color medio de los píxeles alrededor de un percentil de
luminancia. Uso: color10.py <pintura_1x> <unity_1x> [marcada.png]"""
import subprocess, sys
X0, Y0 = 385, 10
PUNTOS = [
    # nombre,          x,   y,   w,  h, máscara, estadístico
    ("tronco_luz",    670, 290, 120, 70, "corteza", 85),
    ("tronco_media",  670, 290, 120, 70, "corteza", 50),
    ("tronco_sombra", 670, 290, 120, 70, "corteza", 15),
    ("raices_base",   620, 365, 140, 60, "corteza", 50),
    ("copa_arriba",   700, 35, 150, 45, "copa", 50),
    ("copa_centro",   700, 110, 130, 50, "copa", 50),
    ("copa_borde",    420, 190, 80, 60, "copa", 50),
    ("copa_sombra",   480, 100, 220, 100, "copa", 12),
    ("luz_interior",  760, 180, 70, 50, "todo", 90),
    ("copa_dorada",   600, 230, 80, 40, "copa", 50),
]

def carga(img):
    w, h = map(int, subprocess.check_output(["magick", "identify", "-format", "%w %h", img]).split())
    return w, h, subprocess.check_output(["magick", img, "-depth", "8", "rgb:-"])

def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

def vale(c, mascara):
    r, g, b = c
    L = lum(c)
    if mascara == "corteza":
        if b > r + 4 or g > r + 4 or L < 10:   # fondo azul o verde (lo oscuro de la corteza sí cuenta)
            return False
        if r - b > 75 and g > 135:       # oro de la grieta y faroles
            return False
        return L < 238
    if mascara == "copa":
        if L < 95:                        # fondo
            return False
        if L < 150 and r > b + 10:       # ramas pardas
            return False
        return True
    return True

def mide(datos, x, y, w, h, mascara, est):
    W, H, raw = datos
    px = []
    for yy in range(y - Y0, y - Y0 + h):
        for xx in range(x - X0, x - X0 + w):
            i = 3 * (yy * W + xx)
            c = (raw[i], raw[i + 1], raw[i + 2])
            if vale(c, mascara):
                px.append(c)
    if not px:
        return (0, 0, 0), 0
    px.sort(key=lum)
    k = int(len(px) * est / 100)
    lo, hi = max(0, k - len(px) // 25), min(len(px), k + len(px) // 25 + 1)
    sel = px[lo:hi]
    return tuple(round(sum(c[i] for c in sel) / len(sel)) for i in range(3)), len(px)

p = carga(sys.argv[1])
u = carga(sys.argv[2])
print(f"{'punto':14s} {'pintura':>15s} {'unity':>15s}   dif (u - p)")
peor = 0
for (n, x, y, w, h, m, e) in PUNTOS:
    cp, np_ = mide(p, x, y, w, h, m, e)
    cu, nu = mide(u, x, y, w, h, m, e)
    d = tuple(cu[i] - cp[i] for i in range(3))
    peor = max(peor, max(abs(v) for v in d))
    ok = "ok" if max(abs(v) for v in d) < 12 else "  "
    print(f"{n:14s} ({cp[0]:3d},{cp[1]:3d},{cp[2]:3d}) ({cu[0]:3d},{cu[1]:3d},{cu[2]:3d})   {d[0]:+4d} {d[1]:+4d} {d[2]:+4d} {ok}")
print(f"peor diferencia por canal: {peor}")
if len(sys.argv) > 3:
    cmd = ["magick", sys.argv[2], "-fill", "none", "-stroke", "cyan", "-strokewidth", "1"]
    for (n, x, y, w, h, m, e) in PUNTOS:
        cmd += ["-draw", f"rectangle {x - X0},{y - Y0} {x - X0 + w},{y - Y0 + h}"]
    cmd += ["-stroke", "none", "-fill", "yellow", "-pointsize", "11"]
    for (n, x, y, w, h, m, e) in PUNTOS:
        cmd += ["-annotate", f"+{x - X0 + 2}+{y - Y0 + 11}", n]
    subprocess.check_call(cmd + [sys.argv[3]])
