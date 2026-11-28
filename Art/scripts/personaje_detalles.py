"""Detalles reutilizables de los personajes chibi (El bosque de los olvidados, H8): patas con dedos y
comparación por zonas con la hoja.

Complementa a `personaje_base.py` sin cambiarlo. Lo usa `personaje_mora.py` (v2); Brumo, Pip y los que
vengan pueden importarlo igual:

    from personaje_base import *
    from personaje_detalles import mano_con_dedos, pie_con_dedos, petalo, interpolar, vistas_detalle, panel_detalles

Cada mano y cada pie es una sola `forma` con los dedos tallados: surcos finos entre gajos redondos, en una pose fija
(puño suelto con el pulgar aparte; dedos apoyados). No hay huesos de dedos: siguen a `Hand`, o a `Foot` y `ToeBase`,
y no se deforman en los clips.
"""

import math
import os

import numpy as np
from mathutils import Matrix, Vector

import personaje_base as base
from personaje_base import campana, suave  # noqa: F401


def _ortonormal(eje_z, aprox_y, aprox_x):
    """Marco (x, y, z) con z = eje_z, y ≈ aprox_y y x ≈ aprox_x (perpendicular a los dos, con el signo de
    aprox_x: puede ser un marco reflejado, como el de la mano derecha frente a la izquierda)."""
    z = Vector(eje_z).normalized()
    y = Vector(aprox_y) - z * Vector(aprox_y).dot(z)
    y.normalize()
    x = y.cross(z)
    if x.dot(Vector(aprox_x)) < 0:
        x = -x
    return x, y, z


def _matriz(x, y, z):
    """Matriz 4×4 cuyas columnas son los ejes locales (para `forma(giro=...)`)."""
    m = Matrix((x, y, z)).transposed()
    return m.to_4x4()


def interpolar(tabla, x):
    """Curva suave y sin rebotes (Hermite monótona) por los puntos [(x, y), ...] ordenados por x: perfiles medidos
    en la hoja (anchos de la cabeza por alturas, bordes de las orejas). Fuera de la tabla, el valor del extremo."""
    if x <= tabla[0][0]:
        return tabla[0][1]
    if x >= tabla[-1][0]:
        return tabla[-1][1]
    n = len(tabla)
    i = next(k for k in range(n - 1) if tabla[k + 1][0] >= x)
    d = [(tabla[k + 1][1] - tabla[k][1]) / (tabla[k + 1][0] - tabla[k][0]) for k in range(n - 1)]

    def pendiente(k):
        if k == 0:
            return d[0]
        if k == n - 1:
            return d[-1]
        if d[k - 1] * d[k] <= 0:
            return 0.0
        h0, h1 = tabla[k][0] - tabla[k - 1][0], tabla[k + 1][0] - tabla[k][0]
        w1, w2 = 2 * h1 + h0, h1 + 2 * h0
        return (w1 + w2) / (w1 / d[k - 1] + w2 / d[k])

    (x0, y0), (x1, y1) = tabla[i], tabla[i + 1]
    h = x1 - x0
    t = (x - x0) / h
    m0, m1 = pendiente(i), pendiente(i + 1)
    return (y0 * (2 * t ** 3 - 3 * t ** 2 + 1) + h * m0 * (t ** 3 - 2 * t ** 2 + t)
            + y1 * (-2 * t ** 3 + 3 * t ** 2) + h * m1 * (t ** 3 - t ** 2))


def petalo(pj, nombre, base, punta, normal, ancho, grueso, mat, huesos, comba=0.0, raiz=0.6, seg=8, pasos=2):
    """Mechón con cuerpo: hoja llena que va de `base` a `punta`, ancha en el medio y acabada en pico. `normal` es la
    dirección de su cara buena y `comba` cuánto se abomba hacia ella (fracción del largo). Pelo de las mejillas y del
    oído, hojas de un pañuelo, penachos. Para pelo pegado a una superficie, entierra la base y deja fuera la punta."""
    b, p = Vector(base), Vector(punta)
    eje = p - b
    largo = eje.length
    u = eje.normalized()
    n = Vector(normal) - u * Vector(normal).dot(u)
    n.normalize()
    ts = (0.0, 0.22, 0.45, 0.68, 0.87, 1.0)
    anchos = (raiz, 0.93, 1.0, 0.8, 0.43, 0.0)
    gruesos = (0.8, 1.0, 0.95, 0.75, 0.45, 0.0)
    pts = [b + eje * t + n * (comba * largo * math.sin(math.pi * t)) for t in ts]
    rad = [(ancho * 0.5 * w, grueso * 0.5 * g) for w, g in zip(anchos, gruesos)]
    return pj.tubo(nombre, pts, rad, mat, huesos, seg=seg, pasos=pasos, ancho=u.cross(n), tapas=("redonda", "punta"),
                   tapa_k=0.6)


# ---------------------------------------------------------------- manos y pies
# Una pata es una sola bola deformada cuyos anillos son planos que cruzan los dedos: el eje de los polos va a lo ancho de
# la fila de dedos. Un surco es un anillo metido hacia dentro entre dos anillos muy juntos que no se mueven, así sale
# fino y limpio aunque la malla sea gruesa. Los dedos quedan como gajos entre surco y surco.


def _anillos_con_surcos(surcos, medio, finos=0.16):
    """Posiciones u (de 1 a −1) de los anillos: juntos a los lados de cada surco (± `medio`) y repartidos en el resto."""
    us = {1.0, -1.0, 0.965, -0.965, 0.87, -0.87}
    for g in surcos:
        us |= {g, g - medio, g + medio}
    for g in [-0.70, -0.52, -0.18, 0.0, 0.18, 0.52, 0.70]:
        if all(abs(g - h) > finos * 0.75 for h in surcos):
            us.add(g)
    return sorted(us, reverse=True)


def _gajo(u, surcos):
    """Posición −1…1 dentro del dedo al que toca u (0 en el centro del dedo, ±1 en los surcos)."""
    bordes = [-1.0] + sorted(surcos) + [1.0]
    for a, b in zip(bordes, bordes[1:]):
        if u <= b:
            return 2.0 * (u - a) / (b - a) - 1.0
    return 1.0


def _superelipse(a, b, n):
    return (abs(a) ** n + abs(b) ** n) ** (-1.0 / n)


def mano_con_dedos(pj, nombre, muneca, fin, fuera, delante, mat, hueso_mano, hueso_antebrazo,
                   radios=(0.046, 0.0365, 0.064), surcos=(0.34, -0.34), hondo=0.0090, medio=0.060, relieve=0.0040, doblez=0.013,
                   pulgar=(0.0200, 0.052), seg=22):
    """Pata de mano en puño suelto, como de peluche: un mitón con los dedos marcados por surcos y el pulgar aparte.

    `muneca` y `fin` son la cabeza y la cola del hueso de la mano. `fuera` apunta al dorso y `delante` hacia el lado del
    pulgar (la fila de dedos va en esa dirección). `radios` = (a lo ancho de la fila, grueso dorso-palma, a lo largo).
    `surcos` = dónde van, de −1 a 1 en el ancho (dos surcos = tres dedos); `hondo` y `medio` su fondo (m) y su medio ancho;
    `relieve` abomba cada dedo y `doblez` mete las puntas hacia la palma. `pulgar` = (radio, largo) o None.
    La pieza mezcla mano y antebrazo junto a la muñeca; el pulgar va rígido con `hueso_mano`: en los clips no se deforma."""
    muneca, fin = Vector(muneca), Vector(fin)
    x, y, z = _ortonormal(muneca - fin, fuera, delante)    # x: hacia el pulgar, y: dorso, z: hacia la muñeca
    rx, ry, rz = radios
    c = muneca - z * (rz * 0.74)
    us = _anillos_con_surcos(surcos, medio)
    N = len(us) - 1

    def miton(q, d):
        u = us[int(round(math.acos(max(-1.0, min(1.0, d.z))) / math.pi * N))]
        psi = math.atan2(d.y, d.x)                         # 0 dorso, 90 muñeca, 180 palma, 270 puntas
        a, b = math.cos(psi), math.sin(psi)
        k = _superelipse(a, b, 2.25)
        f = max(0.0, 1.0 - abs(u) ** 2.5) ** (1 / 2.5)
        abajo = suave(0.15, -0.35, b)
        py = ry * f * a * k
        pz = rz * ((0.25 + 0.75 * f) if b > 0 else f ** 0.8 * (1.0 - 0.05 * (1.0 - u))) * b * k if abs(u) < 1 else 0.0
        if a < 0:
            py *= 0.86                                     # la palma, más plana que el dorso
        ancho = rx * u
        if b > 0:                                          # hacia la muñeca se recoge, para esconderse en el antebrazo
            py *= 1.0 - 0.12 * b
            ancho *= 1.0 - 0.30 * b * b
        gajo = _gajo(u, surcos)
        r = math.hypot(py, pz) or 1.0
        sale = abajo * relieve * (1.0 - gajo * gajo) * f
        for g in surcos:
            if abs(u - g) < 1e-6:
                sale -= hondo * abajo
        py, pz = py * (1 + sale / r), pz * (1 + sale / r)
        py -= doblez * suave(0.1, -1.0, b) ** 1.4
        return (py, pz, ancho)

    partes = [pj.forma(nombre, c, (1, 1, 1), mat, [hueso_mano, hueso_antebrazo], seg=seg, anillos=N, deformar=miton,
                       giro=_matriz(y, z, x))]
    if pulgar:
        rp, lp = pulgar
        q0 = c + x * (rx * 0.62) - y * (ry * 0.12) + z * (lp * 0.40)
        q1 = c + x * (rx * 1.00) - y * (ry * 0.52) - z * (lp * 0.10)
        q2 = c + x * (rx * 1.02) - y * (ry * 0.70) - z * (lp * 0.46)
        partes.append(pj.tubo(f"{nombre}Pulgar", [q0, q1, q2], [rp * 0.80, rp * 1.02, rp], mat, [hueso_mano], seg=12, pasos=2,
                              ancho=z))
    return partes


def pie_con_dedos(pj, nombre, centro, radios, mat, huesos, delante=(0, -1, 0), fuera=(1, 0, 0), giro=12.0, surcos=(0.40, -0.40),
                  hondo=0.0095, medio=0.045, relieve=0.0045, suela=0.0, seg=26):
    """Pata de pie de una pieza: empeine redondo, suela plana y dedos gordos delante marcados por surcos.

    `radios` = (medio ancho, largo hacia delante desde `centro`, largo hacia atrás, alto sobre `centro`). El pie mira hacia
    `delante` girado `giro` grados hacia `fuera` (de frente, los surcos se ven corridos hacia fuera). `surcos` = dónde van,
    de −1 a 1 en el ancho (dos surcos = tres dedos); `hondo` (m) y `medio` su fondo y su medio ancho; `relieve` abomba cada
    dedo. Lo que baja de `suela` se aplana. Mezcla los `huesos` (pie y dedos, que en los clips se mueven juntos)."""
    c = Vector(centro)
    d0 = Vector(delante).normalized()
    f0 = Vector(fuera) - d0 * Vector(fuera).dot(d0)
    f0.normalize()
    g_ = math.radians(giro)
    dl = d0 * math.cos(g_) + f0 * math.sin(g_)
    fu = f0 * math.cos(g_) - d0 * math.sin(g_)
    arriba = Vector((0, 0, 1))
    rx, rf, rb, ru = radios
    us = _anillos_con_surcos(surcos, medio)
    N = len(us) - 1

    def pata(q, d):
        u = us[int(round(math.acos(max(-1.0, min(1.0, d.z))) / math.pi * N))]
        psi = math.atan2(d.y, d.x)                         # 0 delante, 90 arriba, 180 talón, 270 suela
        a, b = math.cos(psi), math.sin(psi)
        k = _superelipse(a, b, 2.7 if (a > 0 and b < 0) else 2.2)
        f = max(0.0, 1.0 - abs(u) ** 2.6) ** (1 / 2.6)
        largo = (rf if a > 0 else rb) * f ** (0.75 if a > 0 else 1.0)
        px, pz = largo * a * k, (ru * f ** 0.8 if b > 0 else c.z * 1.35 * f ** 0.55) * b * k
        delante_ = suave(0.10, 0.45, a) * suave(0.93, 0.70, b)
        gajo = _gajo(u, surcos)
        r = math.hypot(px, pz) or 1.0
        sale = delante_ * relieve * (1.0 - gajo * gajo)
        for g in surcos:
            if abs(u - g) < 1e-6:
                sale -= hondo * delante_
        px, pz = px * (1 + sale / r), pz * (1 + sale / r)
        return (px, max(pz, suela - c.z), rx * u * (1.0 - 0.14 * suave(0.0, -0.9, a)))

    return [pj.forma(nombre, c, (1, 1, 1), mat, list(huesos), seg=seg, anillos=N, deformar=pata, giro=_matriz(dl, arriba, fu))]


# ---------------------------------------------------------------- comparación por zonas


def vistas_detalle(estudio, carpeta, prefijo, hoja, escala=2, elevacion=4.0):
    """Las tres vistas de la hoja (frente, tres cuartos, espalda) a `escala` veces su resolución, para los
    recortes ampliados: con el mismo encuadre que `vistas_de_hoja`, pero con más píxeles."""
    os.makedirs(carpeta, exist_ok=True)
    out = {}
    for vista, giro in base.HOJA_VISTAS:
        giro = hoja.get("giros", {}).get(vista, giro)
        ruta = os.path.join(carpeta, f"{prefijo}_{vista}_x{escala}.png")
        estudio.vista(ruta, 512 * escala, hoja["alto"] * escala, hoja["px_por_m"] * escala,
                      suelo_px=hoja["suelo"] * escala, giro=giro, elevacion=elevacion)
        out[vista] = ruta
    return out


def _ampliar(a, k):
    """Ampliación bilineal por un factor entero (la hoja, para ponerla junto a un render más fino)."""
    if k == 1:
        return a
    h, w = a.shape[:2]
    ys = (np.arange(h * k) + 0.5) / k - 0.5
    xs = (np.arange(w * k) + 0.5) / k - 0.5
    y0 = np.clip(np.floor(ys).astype(int), 0, h - 1)
    x0 = np.clip(np.floor(xs).astype(int), 0, w - 1)
    y1 = np.clip(y0 + 1, 0, h - 1)
    x1 = np.clip(x0 + 1, 0, w - 1)
    fy = np.clip(ys - np.floor(ys), 0, 1)[:, None, None]
    fx = np.clip(xs - np.floor(xs), 0, 1)[None, :, None]
    arriba = a[y0][:, x0] * (1 - fx) + a[y0][:, x1] * fx
    abajo = a[y1][:, x0] * (1 - fx) + a[y1][:, x1] * fx
    return arriba * (1 - fy) + abajo * fy


def panel_detalles(hoja_png, vistas_x, hoja, recortes, salida, escala=2, columnas=2, carpeta_pares=None):
    """Un solo panel con recortes ampliados: hoja | render, zona por zona (cara, orejas, manos, pies, cola…).

    `vistas_x` son las vistas de `vistas_detalle` (a `escala`). `recortes` = [(nombre, x, y, w, h)] en
    píxeles de la hoja. La hoja se amplía (bilineal) y el render se recorta de su vista fina, así los dos
    trozos miden lo mismo. `columnas` = pares por fila (un número, o una lista con los de cada fila). Con
    `carpeta_pares`, guarda además cada par por separado (`<nombre>.jpg`)."""
    k = escala
    sheet = base._leer(hoja_png)[:, :, :3]
    H = sheet.shape[0]
    ancho = hoja.get("ancho", 1180)
    fondo = np.array(hoja.get("fondo", (213, 202, 196)), dtype=np.float32) / 255.0
    lienzo = np.ones((H * k, ancho * k, 3), dtype=np.float32) * fondo
    for vista, ruta in vistas_x.items():
        r = base._leer(ruta)
        cx = int(hoja["centros"][vista]) * k
        x0 = cx - r.shape[1] // 2
        xa, xb = max(0, x0), min(ancho * k, x0 + r.shape[1])
        sub = r[:H * k, xa - x0:xb - x0]
        a = sub[:, :, 3:4]
        lienzo[:sub.shape[0], xa:xb] = sub[:, :, :3] * a + lienzo[:sub.shape[0], xa:xb] * (1 - a)
    pares = []
    for nombre, x, y, w, h in recortes:
        a = _ampliar(sheet[y:y + h, x:x + w], k)
        b = lienzo[y * k:(y + h) * k, x * k:(x + w) * k]
        par = np.concatenate([a, np.ones((h * k, 6, 3), dtype=np.float32) * 0.15, b], axis=1)
        pares.append(par)
        if carpeta_pares:
            os.makedirs(carpeta_pares, exist_ok=True)
            base._guardar(par, os.path.join(carpeta_pares, f"{nombre}.jpg"))
    if isinstance(columnas, int):
        filas = [pares[i:i + columnas] for i in range(0, len(pares), columnas)]
    else:
        filas, i = [], 0
        for n in list(columnas) + [2] * len(pares):
            if i >= len(pares):
                break
            filas.append(pares[i:i + n])
            i += n
    anchura = max(sum(p.shape[1] for p in f) + 12 * (len(f) - 1) for f in filas)
    bloques = []
    for f in filas:
        alto = max(p.shape[0] for p in f)
        trozos = []
        for j, p in enumerate(f):
            if p.shape[0] < alto:
                p = np.concatenate([p, np.ones((alto - p.shape[0], p.shape[1], 3), dtype=np.float32) * fondo], axis=0)
            trozos.append(p)
            if j < len(f) - 1:
                trozos.append(np.ones((alto, 12, 3), dtype=np.float32) * 0.3)
        fila = np.concatenate(trozos, axis=1)
        if fila.shape[1] < anchura:
            fila = np.concatenate([fila, np.ones((alto, anchura - fila.shape[1], 3), dtype=np.float32) * fondo], axis=1)
        bloques.append(fila)
        bloques.append(np.ones((12, anchura, 3), dtype=np.float32) * 0.3)
    base._guardar(np.concatenate(bloques[:-1], axis=0), salida)
    return salida
