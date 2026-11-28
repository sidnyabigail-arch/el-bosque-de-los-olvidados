"""Clases de tono de la copa por zonas (ronda 6, 2026-11-25), sobre imágenes a 1× de la zona 770x450+385+10: el recorte de
la pintura y la captura de Unity de esa zona reducida. Complementa a color10.py, que da la mediana de cada zona: aquí cada
zona se parte por luminancia en sombra (percentiles 5–20), medio (30–50), claro (65–85) y luz (92–100), que es como está
hecha la copa desde la ronda 6: tambor en sombra, manos de detrás, manos de delante y lo más encendido. Solo cuentan los
píxeles de copa (ni el fondo ni las ramas pardas). Uso: clases_copa.py <pintura_1x> <unity_1x>"""
import subprocess, sys
ZONAS = [  # nombre, x, y, ancho, alto (en la zona a 1×) y qué clave va en cada clase (sombra, medio, claro, luz)
    ("cima", 315, 15, 130, 55, "Sombra↓ Lila Blanca Blanca"),
    ("arriba_izq", 175, 50, 130, 70, "Sombra↓ Lila Blanca Blanca"),
    ("arriba_der", 495, 60, 120, 70, "Sombra↓ Lila Blanca Blanca"),
    ("centro", 315, 120, 160, 70, "Sombra↓ Sombra↑ Calida Dorada"),
    ("borde_izq", 15, 170, 80, 50, "Sombra↓ Sombra↑ Lila Lila"),
    ("borde_der", 655, 180, 100, 70, "Sombra↓ Sombra↑ Lila Lila"),
    ("bajo_izq", 85, 245, 120, 60, "Sombra↓ Sombra↑ Calida Dorada"),
    ("bajo_der", 515, 235, 160, 70, "Sombra↓ Sombra↑ Calida Dorada"),
]
CLASES = (("sombra", 5, 20), ("medio", 30, 50), ("claro", 65, 85), ("luz", 92, 100))


def carga(img):
    w, h = map(int, subprocess.check_output(["magick", "identify", "-format", "%w %h", img]).split())
    return w, h, subprocess.check_output(["magick", img, "-depth", "8", "rgb:-"])


def copa(c):
    r, g, b = c
    L = 0.299 * r + 0.587 * g + 0.114 * b
    if L < 95:                      # fondo
        return None
    if L < 150 and r > b + 10:      # ramas pardas
        return None
    return L


def clases(img, x, y, w, h):
    W, H, d = img
    px = []
    for j in range(y, y + h):
        for i in range(x, x + w):
            k = (j * W + i) * 3
            c = (d[k], d[k + 1], d[k + 2])
            L = copa(c)
            if L is not None:
                px.append((L, c))
    px.sort()
    out = []
    for (_n, p0, p1) in CLASES:
        tramo = px[int(len(px) * p0 / 100):max(int(len(px) * p1 / 100), int(len(px) * p0 / 100) + 1)]
        out.append(tuple(round(sum(c[k] for _l, c in tramo) / len(tramo)) for k in range(3)) if tramo else (0, 0, 0))
    return out, 100.0 * len(px) / (w * h)


pint, unity = carga(sys.argv[1]), carga(sys.argv[2])
print("zona        clase   pintura          unity            dif (u − p)     clave")
peor = 0
for (nombre, x, y, w, h, claves) in ZONAS:
    cp, fp = clases(pint, x, y, w, h)
    cu, fu = clases(unity, x, y, w, h)
    for (clase, _a, _b), p, u, clave in zip(CLASES, cp, cu, claves.split()):
        dif = tuple(u[k] - p[k] for k in range(3))
        peor = max(peor, max(abs(v) for v in dif))
        print(f"{nombre:11s} {clase:7s} ({p[0]:3d},{p[1]:3d},{p[2]:3d})   ({u[0]:3d},{u[1]:3d},{u[2]:3d})   {dif[0]:+4d} {dif[1]:+4d} {dif[2]:+4d}   {clave}")
    print(f"{nombre:11s} copa: {fp:3.0f} % de la zona en la pintura, {fu:3.0f} % en Unity")
print(f"peor diferencia por canal: {peor}")
