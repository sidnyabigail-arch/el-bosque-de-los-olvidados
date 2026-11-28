"""Base común de los kits del Corazón Blanco (El bosque de los olvidados, C12.03–C13.06).

    from corazon_base import *      # trae kit_formas y kit_base

Solo define materiales, medidas comunes y funciones (no piezas): se puede importar desde cualquier kit de la región
(anillo, sello, raíces, refugios, vegetación, árbol). Plano y catálogo: Art/CorazonBlanco/region/PLANO-CORAZON-BLANCO.md;
pintura: Art/Regions/conceptos-v1/07-corazon-blanco-v2.png.

Convenciones de la región (§1 y §5 del plano):
- Coordenadas de Unity (x este, y arriba, z norte, metros). Origen de cada pieza en el centro de su apoyo y frente
  hacia −z. La pieza se modela recta: el giro lo pone el constructor (CKit). Fondo y dorso modelados.
- Cotas: suelo de la arena 0,00; albardilla del pretil +0,35; suelo de fuera −0,40; cimiento −0,60.
- Escala: la de la pintura por 1,6. En la fila py de la pintura un metro a la altura h mide (py + 1666) / (53,03 − h)
  píxeles (31 arriba, 41 en el centro del anillo, 50 abajo).
- Sin UV: el sombreador proyecta la textura por metros. Juntas, dovelas, herrajes y lo que en la pintura es un trazo
  SE MODELAN. Nada más fino que 3 cm. Lo que brilla y el vidrio, en pieza aparte.

LA CANTERÍA ES UNA SOLA. El pretil, los nichos, el campanario, el refugio, los postes, las escaleras y las ruinas usan
estas funciones y estas medidas (`HILADA`, `SILLAR_LARGO`, `JUNTA_HONDA`, `ALB_*`): si cada kit hace la piedra a su
manera la región sale con cinco estilos de piedra. Lo que falte, se añade aquí, no en el kit.

Qué hay:
- Materiales: `MATERIALS` con las claves del §5 (colores de vista previa, lineales) y `INFO_MATERIAL` (color sRGB de
  la pintura, si brilla y si es de dos caras), para el informe y la tabla del constructor. `informe_materiales()`.
  Tonos de la piedra: `PiedraAnillo` (P) para los sillares, `SillarMedio` (PM) para uno de cada tres (poco contraste),
  `SillarClaro` (PC) para albardillas, dovelas y remates, `PiedraOscura` (PO) para núcleos, juntas y lo mojado.
- Sólidos: `casco` (convexo con normales comprobadas y caras quitadas), `sillar` (caja con chaflán, esquinas movidas
  y mellas), `sillar_redondo` (canto redondeado: albardillas, dados, remates), `prisma` (sillar de planta cualquiera),
  `dovela`, `cara_plana` (lámina de una cara orientada: vidrios) y `arco_apuntado` (contorno de un vano apuntado).
- Cantería: `pano` (paño de sillares en hiladas con juntas hundidas y testas en sierra, por una cara), `machon` (muro o
  pila exenta de sillares pasantes: ruinas, jambas, dados), `albardilla` (hilada de piezas casi cúbicas de remate con
  vuelo), `arco_dovelas` (arco de dovelas con clave, entero o cortado), `peldano` (huella de dos o tres losas),
  `losa_suelta` (losa de contorno irregular).
- Verde: `cojin_musgo` (cojín bajo con fleco), `fleco`.
- Final de un kit: `encaje(texto)` (línea [encaje] para el constructor) y `termina_corazon()` (como `termina()`, con
  fondo del sitio, vistas de grupos exactos y lo emisivo encendido en la vista previa).
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kit_formas import *  # noqa: E402,F401,F403


# ================================================================ Materiales (§5 del plano)


def lineal(c):
    """Color sRGB 0–255 de la pintura → lineal 0–1 (los de MATERIALS son lineales; la vista los vuelve a sRGB)."""
    def canal(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(round(canal(v), 4) for v in c)


# clave → (color sRGB medido en la pintura, brillo, dos caras, notas). Brillo: "" (mate), "emisivo" o "barniz".
INFO_MATERIAL = {
    "PiedraAnillo": ((162, 138, 123), "", False, "Sillares del pretil, nichos, campanario, refugio, ruinas"),
    "SillarClaro": ((190, 172, 165), "", False, "Albardillas, dovelas, sombreretes, aro del sello"),
    "SillarMedio": ((175, 153, 141), "", False, "Un sillar de cada tres en los paños: poco contraste con PiedraAnillo"),
    "PiedraOscura": ((108, 92, 98), "", False, "Base mojada de las ruinas del arroyo, fondo de los nichos, juntas hondas"),
    "AdoquinArena": ((151, 122, 121), "", False, "Suelo de la arena (textura)"),
    "LosaClara": ((205, 185, 175), "", False, "Disco del sello y de las zonas"),
    "LosaCamino": ((180, 150, 145), "", False, "Caminos de losas, peldaños"),
    "CortezaBlanca": ((200, 178, 172), "", False, "Árbol y raíces claras; (168,135,128) en sombra, (215,195,190) al sol"),
    "RaizOscura": ((70, 52, 62), "", False, "Raíces oscuras del arco y los nichos, enredadera"),
    "ConductoMorado": ((99, 75, 108), "barniz", False, "Conductos"),
    "ConductoLuz": ((170, 110, 230), "emisivo", False, "Veta de los conductos"),
    "CristalLuz": ((245, 209, 137), "emisivo", False, "Cristales de los soportes"),
    "GlifoLuz": ((251, 225, 161), "emisivo", False, "Glifos del sello y las zonas"),
    "SaviaLuz": ((240, 200, 120), "emisivo", False, "Grieta y motas del árbol"),
    "ArbolLuz": ((255, 230, 170), "emisivo", False, "Bolsas de luz de la copa"),
    "FlorBlanca": ((235, 225, 220), "", True, "Flores del árbol, del arco, de los nichos"),
    "FlorLila": ((200, 170, 205), "", True, "Puntas de la copa"),
    "FlorCalida": ((250, 225, 185), "algo emisivo", True, "Flores de dentro de la copa"),
    "Bronce": ((150, 105, 50), "", False, "Campanas, marcos de los nichos, anillas de los pilares"),
    "HierroOscuro": ((55, 45, 45), "", False, "Faroles, bastidor"),
    "VidrioFarol": ((219, 170, 106), "emisivo", False, "Vidrios de los faroles; pieza aparte"),
    "Musgo": ((95, 115, 70), "", True, "Cojines y flecos de musgo"),
    "HojaBosque": ((44, 59, 67), "", True, "Hoja oscura del bosque"),
    "HojaBosqueClara": ((120, 140, 90), "", True, "Hoja clara del bosque"),
    "CortezaParda": ((75, 55, 45), "", False, "Árboles del bosque"),
    "Lavanda": ((140, 100, 190), "", True, "Espigas"),
    "Tela": ((180, 70, 50), "", True, "Jergón, mantas, lona"),
    "Barro": ((150, 85, 55), "", False, "Tinajas"),
    "Madera": ((110, 80, 55), "", False, "Vallas, cajas"),
    "Agua": ((96, 109, 137), "", False, "Malla generada, sombreador del río"),
}

def _vista_previa(c, brillo):
    """Color de la vista previa: el de la pintura, y lo emisivo aclarado hasta casi blanco cálido (Workbench no
    tiene emisión; así el vidrio de un farol se lee encendido junto al recorte)."""
    if brillo == "emisivo":
        m = max(c)
        c = tuple(min(255, int(v * 255 / m * 0.85 + 255 * 0.15)) for v in c)
    return lineal(c)


MATERIALS.update({clave: _vista_previa(c, b) for clave, (c, b, _d, _n) in INFO_MATERIAL.items()})

# Nombres cortos para los kits.
P, PC, PO, PM = "PiedraAnillo", "SillarClaro", "PiedraOscura", "SillarMedio"
LOSA, LOSA_CLARA = "LosaCamino", "LosaClara"
MUSGO, HIERRO, BRONCE, VIDRIO = "Musgo", "HierroOscuro", "Bronce", "VidrioFarol"

# Fondo de las vistas previas: el bosque azul verdoso del anochecer (44, 59, 67), algo aclarado para ver la silueta.
FONDO_BOSQUE = lineal((58, 74, 82))
FONDO_ARENA = lineal((120, 100, 104))


def informe_materiales(claves=None):
    """Imprime [material] clave, color sRGB, brillo y caras: lo que hay que copiar a la tabla del constructor."""
    for k in (claves or INFO_MATERIAL):
        c, brillo, dos, nota = INFO_MATERIAL[k]
        print(f"[material] {k}: sRGB {c}  {brillo or 'mate'}  {'dos caras' if dos else 'una cara'}  — {nota}")


# ================================================================ Medidas comunes de la cantería
#
# El pretil manda: las hiladas de fuera del muro del anillo son las de toda la región, para que un nicho que empalma
# con él o un poste junto al camino tengan las juntas a las mismas alturas y los sillares del mismo tamaño.

SUELO_ARENA, SUELO_FUERA, CIMIENTO = 0.0, -0.40, -0.60
PRETIL_ALTO = 0.35                 # cara de arriba de la albardilla
MURO_GRUESO = 0.55                 # grueso del muro del anillo (sin el vuelo de la albardilla)
ALB_ALTO = 0.22                    # grueso de la albardilla (pintada de 0,15 a 0,27: piezas gruesas, casi cúbicas)
ALB_VUELO = 0.04                   # vuelo de la albardilla sobre cada cara
ALB_LARGO = (0.44, 0.60)           # largo de cada pieza de albardilla
HILADA = 0.235                     # alto de una hilada de sillares
HILADAS_FUERA = (-0.60, -0.34, -0.105, 0.13)   # zócalo enterrado y dos hiladas, hasta el arranque de la albardilla
HILADAS_DENTRO = (-0.12, 0.13)     # la cara de la arena: una hilada bajo la albardilla
SILLAR_LARGO = (0.42, 0.68)        # largo de los sillares de un paño (en la pintura, de 1,4 a 2,2 veces su alto)
SILLAR_FONDO = 0.14                # lo que entra un sillar en el muro (el resto es núcleo)
JUNTA = (0.008, 0.018)             # ancho de las juntas entre sillares
JUNTA_HONDA = 0.025                # lo que el núcleo queda por detrás de la cara: la junta se ve hundida
CHAFLAN = 0.025                    # chaflán de las aristas vistas de un sillar
CONTRAHUELLA = 0.12                # ningún peldaño pisable sube más


# ================================================================ Sólidos
#
# `casco`, `_aristas`, `_esquinas` y `sillar` vienen de sumergida_piedra.py (que a su vez los tomó de
# jardin_arquitectura.py); se añaden las mellas. `prisma` y `dovela`, también de allí; la dovela, con chaflán en las
# dos caras para los arcos exentos.


def _dir(p, d):
    """Dirección local de la pieza → vector de Blender (con el giro de la pila)."""
    v = Vector(U(*p.T(d))) - Vector(U(*p.T((0.0, 0.0, 0.0))))
    return v.normalized() if v.length > 1e-12 else None


def casco(p, puntos, mat, sin=(), liso=False):
    """Pieza convexa a partir de sus puntos, con las normales comprobadas. `sin` son direcciones locales: las caras
    que miran hacia ellas no se crean (apoyos y contactos enterrados)."""
    verts = [p.bm.verts.new(U(*p.T(q))) for q in puntos]
    res = bmesh.ops.convex_hull(p.bm, input=verts, use_existing_faces=False)
    sobra = list({g for g in res["geom_interior"] + res["geom_unused"] if isinstance(g, bmesh.types.BMVert)})
    if sobra:
        bmesh.ops.delete(p.bm, geom=sobra, context="VERTS")
    caras = [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace) and g.is_valid]
    if not caras:
        return []
    centro = Vector()
    for f in caras:
        centro += f.calc_center_median()
    centro /= len(caras)
    for f in caras:
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - centro) < 0.0:
            f.normal_flip()
    dirs = [d for d in (_dir(p, s) for s in sin) if d is not None]
    if dirs:
        fuera = [f for f in caras if any(f.normal.dot(d) > 0.99 for d in dirs)]
        if fuera:
            caras = [f for f in caras if f not in fuera]
            bmesh.ops.delete(p.bm, geom=fuera, context="FACES")
    indice = p.slot(mat)
    for f in caras:
        f.material_index = indice
        f.smooth = liso
    return caras


def _aristas(spec, caras):
    """Aristas con chaflán. `caras` son las letras de las seis caras, por ejes: ((−, +), (−, +), (−, +)).
    `spec`: "todo", una letra (las cuatro aristas de esa cara), dos letras (una arista) o "vertical"."""
    todas = [a + b for i in range(3) for j in range(i + 1, 3) for a in caras[i] for b in caras[j]]
    out = set()
    for s in ((spec,) if isinstance(spec, str) else spec):
        if s == "todo":
            out.update(todas)
        elif s == "vertical":
            out.update(a + b for a in caras[0] for b in caras[2])
        elif len(s) == 1:
            out.update(e for e in todas if s in e)
        elif s in todas:
            out.add(s)
        elif s[::-1] in todas:
            out.add(s[::-1])
        else:
            raise ValueError(f"Arista desconocida: {s}")
    return out


def _esquinas(f, bisel):
    """Puntos de un bloque de seis caras con chaflán en las aristas que diga `bisel(eje_i, signo_i, eje_j, signo_j)`.
    `f(s, m)` da el punto de la esquina s = (±1, ±1, ±1) metido hacia dentro en los ejes con m = 1."""
    pts = []
    for sa in (-1, 1):
        for sb in (-1, 1):
            for sc in (-1, 1):
                e01, e12, e02 = bisel(0, sa, 1, sb), bisel(1, sb, 2, sc), bisel(0, sa, 2, sc)
                n = e01 + e12 + e02
                if n == 3:
                    ms = [(0, 1, 1), (1, 0, 1), (1, 1, 0)]
                elif n == 0:
                    ms = [(0, 0, 0)]
                elif n == 1:
                    ms = [(0, 1, 0), (1, 0, 0)] if e01 else ([(0, 0, 1), (0, 1, 0)] if e12 else [(0, 0, 1), (1, 0, 0)])
                else:
                    ms = [(1, 1, 0), (0, 0, 1)] if not e01 else ([(0, 1, 1), (1, 0, 0)] if not e12 else [(1, 0, 1), (0, 1, 0)])
                pts += [f((sa, sb, sc), m) for m in ms]
    return pts


# Caras de un sillar recto: Oeste (−x), Este (+x), aBajo, Arriba, Sur (−z, la cara de fuera), Norte (+z).
_CAJA = (("O", "E"), ("B", "A"), ("S", "N"))
_DIR_CAJA = {"O": (-1, 0, 0), "E": (1, 0, 0), "B": (0, -1, 0), "A": (0, 1, 0), "S": (0, 0, -1), "N": (0, 0, 1)}


def sillar(p, x0, x1, y0, y1, z0, z1, mat, b=CHAFLAN, bisel=("A", "vertical"), sin=("B",), azar=0.0, semilla=0, mellas=0,
           mella=2.2):
    """Sillar: caja con chaflán `b` en las aristas `bisel` (letras O E B A S N; ver `_aristas`) y sin las caras `sin`.
    Con `azar` las esquinas se mueven un poco (ninguna piedra sale a escuadra). `mellas` esquinas (de las que tienen
    chaflán) se rompen: su chaflán es `mella` veces más hondo, como un golpe en la arista."""
    lim = ((min(x0, x1), max(x0, x1)), (min(y0, y1), max(y0, y1)), (min(z0, z1), max(z0, z1)))
    menor = min(lim[i][1] - lim[i][0] for i in range(3))
    b = min(b, 0.4 * menor)
    ar = _aristas(bisel, _CAJA) if bisel else set()
    rng = random.Random(semilla * 7919 + 31)
    quietas = set(sin)
    mov = {}
    for sa in (-1, 1):
        for sb in (-1, 1):
            for sc in (-1, 1):
                d = [rng.uniform(-azar, azar) for _ in range(3)]
                for i, s in enumerate((sa, sb, sc)):
                    if _CAJA[i][(s + 1) // 2] in quietas:
                        d[i] = 0.0
                mov[(sa, sb, sc)] = d

    def bis(i, si, j, sj):
        return (_CAJA[i][(si + 1) // 2] + _CAJA[j][(sj + 1) // 2]) in ar

    # Esquinas melladas: solo las que tienen alguna arista con chaflán y no tocan una cara quitada.
    golpe = {}
    if mellas:
        candidatas = []
        for s in [(a, bb, c) for a in (-1, 1) for bb in (-1, 1) for c in (-1, 1)]:
            if any(_CAJA[i][(s[i] + 1) // 2] in quietas for i in range(3)):
                continue
            if bis(0, s[0], 1, s[1]) or bis(1, s[1], 2, s[2]) or bis(0, s[0], 2, s[2]):
                candidatas.append(s)
        rng.shuffle(candidatas)
        for s in candidatas[:mellas]:
            golpe[s] = min(mella, 0.45 * menor / max(b, 1e-6))

    def f(s, m):
        k = golpe.get(s, 1.0)
        return tuple(lim[i][(s[i] + 1) // 2] - s[i] * b * k * m[i] + mov[s][i] for i in range(3))

    return casco(p, _esquinas(f, bis), mat, sin=[_DIR_CAJA[c] for c in sin])


def cara_plana(p, pts, mat, hacia, liso=False):
    """Cara plana suelta (puntos x, y, z) que mira hacia `hacia` (dirección local). Vale para contornos cóncavos:
    vidrios, placas, rebajes. Una sola cara: solo se ve desde ese lado."""
    vs = [p.bm.verts.new(U(*p.T(q))) for q in pts]
    try:
        f = p.bm.faces.new(vs)
    except ValueError:
        return None
    f.normal_update()
    d = _dir(p, hacia)
    if d is not None and f.normal.dot(d) < 0.0:
        f.normal_flip()
    f.material_index = p.slot(mat)
    f.smooth = liso
    return f


def arco_apuntado(ancho, alto, flecha, pasos=3):
    """Contorno (u, v) de un hueco rematado en arco apuntado: de (−ancho/2, 0) a (ancho/2, 0), lados rectos hasta
    alto − flecha y dos arcos que se cortan en (0, alto). En sentido antihorario visto de frente."""
    w = ancho / 2
    y_arr = alto - flecha
    # Arco de cada lado: centro en el lado opuesto, a la altura del arranque (arco «equilátero» si flecha ≈ ancho).
    R = (w * w * 4 + flecha * flecha) / (4 * w) if w > 0 else 0.0
    R = max(R, w * 1.02)
    pts = [(-w, 0.0), (w, 0.0), (w, y_arr)]
    cx = w - R
    a_fin = math.acos(max(-1.0, min(1.0, (0.0 - cx) / R)))
    for i in range(1, pasos):
        a = a_fin * i / pasos
        pts.append((cx + R * math.cos(a), y_arr + R * math.sin(a) * flecha / max(R * math.sin(a_fin), 1e-6)))
    pts.append((0.0, alto))
    for (u, v) in reversed(pts[3:-1]):
        pts.append((-u, v))
    pts.append((-w, y_arr))
    return pts


def sillar_redondo(p, x0, x1, y0, y1, z0, z1, mat, r=0.05, abajo=0.012, azar=0.0, semilla=0, sin=()):
    """Sillar de canto redondeado: las aristas de arriba y las verticales con un chaflán doble (se lee redondo), las de
    abajo con uno pequeño. Para albardillas, sombreretes, dados y losas gruesas. ≈ 60 triángulos."""
    rng = random.Random(semilla * 3301 + 7)
    xa, xb, za, zb = min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1)
    r = min(r, 0.4 * (xb - xa), 0.4 * (zb - za), 0.45 * (y1 - y0))
    abajo = min(abajo, 0.3 * (y1 - y0))

    def contorno(entra, rr):
        # Rectángulo metido `entra` con las esquinas en chaflán de `rr` (dos puntos por esquina).
        a, b, c, d = xa + entra, xb - entra, za + entra, zb - entra
        k = min(rr, 0.45 * (b - a), 0.45 * (d - c))
        pts = [(a + k, c), (b - k, c), (b, c + k), (b, d - k), (b - k, d), (a + k, d), (a, d - k), (a, c + k)]
        return [(x + rng.uniform(-azar, azar), z + rng.uniform(-azar, azar)) for (x, z) in pts]

    pts = [(x, y1, z) for (x, z) in contorno(r, r * 0.6)]
    pts += [(x, y1 - r * 0.3, z) for (x, z) in contorno(r * 0.3, r * 0.75)]
    pts += [(x, y1 - r, z) for (x, z) in contorno(0.0, r)]
    pts += [(x, y0 + abajo, z) for (x, z) in contorno(0.0, r)]
    if abajo > 1e-4:
        pts += [(x, y0, z) for (x, z) in contorno(abajo, r)]
    return casco(p, pts, mat, sin=sin)


def area2(poli):
    return sum(poli[i][0] * poli[(i + 1) % len(poli)][1] - poli[(i + 1) % len(poli)][0] * poli[i][1] for i in range(len(poli)))


def antihorario(poli):
    """El polígono en sentido antihorario (x a la derecha, z hacia el fondo)."""
    return list(poli) if area2(poli) > 0 else list(reversed(poli))


def meter(poli, d):
    """Polígono antihorario metido `d` hacia dentro, con ingletes (negativo lo saca)."""
    n, out = len(poli), []
    for i in range(n):
        p0, p1, p2 = poli[i - 1], poli[i], poli[(i + 1) % n]
        l1 = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1.0
        l2 = math.hypot(p2[0] - p1[0], p2[1] - p1[1]) or 1.0
        n1 = (-(p1[1] - p0[1]) / l1, (p1[0] - p0[0]) / l1)
        n2 = (-(p2[1] - p1[1]) / l2, (p2[0] - p1[0]) / l2)
        k = max(1.0 + n1[0] * n2[0] + n1[1] * n2[1], 0.3)
        out.append((p1[0] + d * (n1[0] + n2[0]) / k, p1[1] + d * (n1[1] + n2[1]) / k))
    return out


def prisma(p, poli, y0, y1, mat, b=CHAFLAN, sin=((0, -1, 0),), abajo=0.0, alza=None):
    """Sillar de planta cualquiera (convexa): prisma del polígono [(x, z)] entre y0 e y1 con chaflán `b` en el contorno
    de arriba (y `abajo` en el de abajo). Para losas, peldaños, piedras de esquina y cuñas. `alza(x, z)` sube cada
    punto de la cara de arriba (losas abombadas o inclinadas)."""
    poli = antihorario(poli)
    if abs(area2(poli)) < 1e-4:
        return []
    b = min(b, 0.4 * (y1 - y0))
    alto = meter(poli, b)
    if area2(alto) <= 0.08 * area2(poli):
        alto, b = poli, 0.0
    sube = alza or (lambda _x, _z: 0.0)
    pts = [(x, y1 - b + sube(x, z), z) for (x, z) in poli] + [(x, y1 + sube(x, z), z) for (x, z) in alto]
    if alza:
        # Un punto en el centro de la cara de arriba: la losa se abomba.
        cx = sum(q[0] for q in alto) / len(alto)
        cz = sum(q[1] for q in alto) / len(alto)
        pts.append((cx, y1 + sube(cx, cz), cz))
    if abajo > 0.0:
        pts += [(x, y0 + abajo, z) for (x, z) in poli] + [(x, y0, z) for (x, z) in meter(poli, abajo)]
    else:
        pts += [(x, y0, z) for (x, z) in poli]
    return casco(p, pts, mat, sin=sin)


def dovela(p, cx, cy, r0, r1, a0, a1, z0, z1, mat, b=CHAFLAN, ambas=True, sin=()):
    """Dovela de un arco de frente (plano x–y, fondo de z0 a z1): cuña entre los radios r0–r1 y los ángulos a0–a1
    (grados desde +x hacia +y), con chaflán en el contorno de la cara de z0 y, con `ambas`, también en la de z1."""
    A0, A1 = math.radians(a0), math.radians(a1)

    def pt(r, a, z):
        return (cx + r * math.cos(a), cy + r * math.sin(a), z)

    b = min(b, 0.3 * (r1 - r0), 0.3 * r0 * abs(A1 - A0), 0.3 * abs(z1 - z0))
    d0, d1 = b / max(r0, 1e-3), b / max(r1, 1e-3)
    pts = []
    for z, entra in ((z0, True), (z1, ambas)):
        if entra:
            pts += [pt(r0 + b, A0 + d0, z), pt(r1 - b, A0 + d1, z), pt(r1 - b, A1 - d1, z), pt(r0 + b, A1 - d0, z)]
    for z in ((z0 + b, z1 - b) if ambas else (z0 + b, z1)):
        pts += [pt(r0, A0, z), pt(r1, A0, z), pt(r1, A1, z), pt(r0, A1, z)]
    return casco(p, pts, mat, sin=sin)


# ================================================================ Cantería
#
# Las funciones de paño trabajan en el marco de la pieza: el largo en x, la cara vista en el plano z = zf mirando a
# −z (lado = −1) o a +z (lado = +1). El grueso del muro va por detrás: un núcleo liso que queda JUNTA_HONDA por detrás
# de la cara (se ve en las juntas, oscuro y hundido) y los sillares delante, cada uno con su largo, su saliente, su
# chaflán, su tono y alguna mella.


def _cortes(rng, x0, x1, largo):
    cortes = [x0]
    while cortes[-1] < x1 - 1e-6:
        cortes.append(cortes[-1] + rng.uniform(*largo))
    if len(cortes) > 2 and x1 - cortes[-2] < largo[0] * 0.55:
        cortes.pop(-2)
    cortes[-1] = x1
    return cortes


def pano(p, x0, x1, hiladas, zf, semilla, lado=-1, fondo=SILLAR_FONDO, largo=SILLAR_LARGO, mat=P, clara=PM, cada=3,
         sale=0.015, junta=JUNTA, b=CHAFLAN, sierra=0.0, fase=0, mellas=0.35, partir=0, hundir=0, huecos=(), azar=0.006,
         contador=None, sin_testa=False, cortes=None, sierra_lados=(True, True), tope=None):
    """Paño de sillares en hiladas con juntas hundidas, de x0 a x1, con la cara vista en z = zf.

    - `hiladas`: alturas de las juntas horizontales de abajo arriba, p. ej. HILADAS_FUERA.
    - `lado` −1: la cara mira a −z y los sillares entran hacia +z; +1 al revés.
    - Cada hilada se parte en sillares de `largo` al azar (a matajunta con la de abajo); uno de cada `cada` es del
      material `clara`; cada sillar sale de la cara hasta `sale` y lleva chaflán `b` en las aristas de la cara vista.
    - `sierra`: testas en sierra. En la hilada k el paño va de x0 − s a x1 − s, con s = ±sierra alternando: una pieza
      igual puesta a continuación encaja diente con diente, sin junta corrida.
    - `mellas`: probabilidad de que un sillar tenga una esquina rota. `partir`: sillares partidos por una grieta
      vertical. `hundir`: sillares de la hilada de abajo hundidos 3 cm. `huecos` = [(xa, xb, ya, yb)] sin piedra.
    - `contador`: lista de un entero compartida entre paños de una pieza, para repartir los claros «uno de cada tres».
    - `sierra_lados` = (izquierda, derecha): en qué puntas hay dientes (un remate solo los lleva del lado del tramo).
    - `tope(k)` = (xa, xb): límites de la hilada k (un muro roto en escalones).
    Devuelve [(xa, xb, ya, yb, z de la cara)] de los sillares puestos."""
    rng = random.Random(semilla * 9973 + 5)
    cont = contador if contador is not None else [rng.randrange(cada)]
    puestos = []
    s_cara, s_fondo = ("S", "N") if lado < 0 else ("N", "S")
    filas = list(zip(hiladas, hiladas[1:]))
    # Qué sillares se parten o se hunden: se eligen al azar entre los que se van a poner.
    total = sum(max(1, round((x1 - x0) / ((largo[0] + largo[1]) / 2))) for _ in filas)
    a_partir = set(rng.sample(range(total), min(partir, total))) if partir else set()
    abajo = max(1, round((x1 - x0) / ((largo[0] + largo[1]) / 2)))
    a_hundir = set(rng.sample(range(abajo), min(hundir, abajo))) if hundir else set()
    n = 0
    for k, (ya, yb) in enumerate(filas):
        s = sierra * (1 if (k + fase) % 2 == 0 else -1)
        xa_f, xb_f = x0 - (s if sierra_lados[0] else 0.0), x1 - (s if sierra_lados[1] else 0.0)
        if tope is not None:
            lim = tope(k)
            if lim is None:
                continue
            xa_f, xb_f = max(xa_f, lim[0]), min(xb_f, lim[1])
            if xb_f - xa_f < 0.12:
                continue
        cs = cortes[k] if cortes else _cortes(rng, xa_f, xb_f, largo)
        for i in range(len(cs) - 1):
            ja = rng.uniform(*junta) / 2 if i > 0 else 0.0
            jb = rng.uniform(*junta) / 2 if i < len(cs) - 2 else 0.0
            xa, xb = cs[i] + ja, cs[i + 1] - jb
            hy = rng.uniform(*junta) / 2
            y0, y1 = ya + (hy if k > 0 else 0.0), yb - rng.uniform(*junta) / 2
            if any(ha < xb and xa < hb and hc < y1 and y0 < hd for (ha, hb, hc, hd) in huecos):
                n += 1
                continue
            # La cara sale hacia donde mira (lado) hasta `sale`; la hundida entra 3 cm.
            cara_z = zf + lado * rng.uniform(0.0, sale)
            if k == 0 and (i in a_hundir):
                cara_z -= lado * 0.03
            mat_s = clara if (cont[0] % cada == 0) else mat
            cont[0] += 1
            z_c, z_f = (cara_z, cara_z - lado * fondo)
            caras_b = (s_cara,) if sin_testa else (s_cara, "vertical")
            golpes = 1 if rng.random() < mellas else 0
            if n in a_partir and xb - xa > 0.36:
                # Sillar partido: dos trozos con una grieta de 1,5 cm, el segundo algo hundido y caído.
                xm = xa + (xb - xa) * rng.uniform(0.4, 0.6)
                sillar(p, xa, xm - 0.008, y0, y1, min(z_c, z_f), max(z_c, z_f), mat_s, b=b, bisel=caras_b, sin=(s_fondo,),
                       azar=azar, semilla=semilla * 131 + n, mellas=1)
                z2 = cara_z - lado * 0.012
                sillar(p, xm + 0.008, xb, y0, y1 - 0.01, min(z2, z_f), max(z2, z_f), mat_s, b=b, bisel=caras_b, sin=(s_fondo,),
                       azar=azar, semilla=semilla * 131 + n + 500, mellas=1)
            else:
                sillar(p, xa, xb, y0, y1, min(z_c, z_f), max(z_c, z_f), mat_s, b=b, bisel=caras_b, sin=(s_fondo,), azar=azar,
                       semilla=semilla * 131 + n, mellas=golpes)
            puestos.append((xa, xb, y0, y1, cara_z))
            n += 1
    return puestos


def machon(p, x0, x1, hiladas, z0, z1, semilla, largo=(0.35, 0.6), mat=P, clara=PM, cada=3, junta=JUNTA, b=CHAFLAN, mellas=0.5,
           azar=0.01, tope=None, desplome=0.0, contador=None, nucleo=True, bisel=("todo",)):
    """Machón o muro exento de sillares PASANTES (cogen todo el grueso, de z0 a z1, y se ven por las dos caras, por los
    testeros y por arriba): pilas de ruinas, jambas sueltas, dados. Cada hilada se parte en sillares de `largo`
    con su chaflán en todas las aristas, algo movidos (`azar`) y con mellas. `tope(k)` = (xa, xb) o None limita la
    hilada k (contorno roto); `desplome` corre cada hilada hacia ±x al azar. Con `nucleo`, un macizo oscuro metido 3 cm
    tapa las juntas para que no se vea a través del muro. Devuelve [(xa, xb, ya, yb)]."""
    rng = random.Random(semilla * 6007 + 3)
    cont = contador if contador is not None else [rng.randrange(cada)]
    puestos = []
    for k, (ya, yb) in enumerate(zip(hiladas, hiladas[1:])):
        xa_f, xb_f = x0, x1
        if tope is not None:
            lim = tope(k)
            if lim is None:
                continue
            xa_f, xb_f = max(x0, lim[0]), min(x1, lim[1])
        if xb_f - xa_f < 0.1:
            continue
        if nucleo and xb_f - xa_f > 0.1:
            p.box(xa_f + 0.03, xb_f - 0.03, ya, yb - 0.01, min(z0, z1) + 0.03, max(z0, z1) - 0.03, PO)
        cs = _cortes(rng, xa_f, xb_f, largo)
        dx = rng.uniform(-desplome, desplome)
        for i in range(len(cs) - 1):
            ja = rng.uniform(*junta) / 2 if i > 0 else 0.0
            jb = rng.uniform(*junta) / 2 if i < len(cs) - 2 else 0.0
            m = clara if cont[0] % cada == 0 else mat
            cont[0] += 1
            dz = rng.uniform(-0.015, 0.015)
            sillar(p, cs[i] + ja + dx, cs[i + 1] - jb + dx, ya + (0.006 if k else 0.0), yb - 0.006, z0 + dz - rng.uniform(0, 0.012),
                   z1 + dz + rng.uniform(0, 0.012), m, b=b, bisel=bisel, sin=("B",) if k == 0 else (), azar=azar,
                   semilla=semilla * 101 + k * 13 + i, mellas=(1 + (rng.random() < 0.3)) if rng.random() < mellas else 0)
            puestos.append((cs[i] + ja + dx, cs[i + 1] - jb + dx, ya, yb))
    return puestos


def albardilla(p, x0, x1, y1, semilla, alto=ALB_ALTO, z0=-(MURO_GRUESO / 2 + ALB_VUELO), z1=MURO_GRUESO / 2 + ALB_VUELO, largo=ALB_LARGO,
               mat=PC, otro=None, b=0.05, junta=0.016, movida=True, girada=True, falta=(), una=False, comba=0.0, mellas=2, cortes=None):
    """Hilada de piezas de albardilla de x0 a x1 con la cara de arriba en y1: piezas gruesas, casi cúbicas, de canto
    redondeado (`sillar_redondo`, radio `b`), todas claras (en la pintura la hilada de arriba es entera de SillarClaro;
    `otro` mete alguna de otro tono si se pide). `movida`: una pieza corrida 3 cm hacia una cara;
    `girada`: otra girada 3°. `falta` = índices de piezas que no están (en el hueco suele ir un cojín de musgo).
    Con `una`, una sola pieza larga algo combada (`comba` = lo que baja en el centro).
    Devuelve [(xa, xb, z0, z1)] de las piezas (también la que falta, con None en z)."""
    rng = random.Random(semilla * 4111 + 9)
    puestos = []
    y0 = y1 - alto
    if una:
        _albardilla_combada(p, x0 + junta / 2, x1 - junta / 2, y0, y1, z0, z1, comba, mat, b)
        return [(x0, x1, z0, z1)]
    cs = cortes or _cortes(rng, x0, x1, largo)
    n = len(cs) - 1
    i_mov = rng.randrange(n) if (movida and n > 1) else -1
    i_gir = (i_mov + 1 + rng.randrange(max(1, n - 1))) % n if (girada and n > 1) else -1
    for i in range(n):
        xa = cs[i] + (junta / 2 if i > 0 else 0.004)
        xb = cs[i + 1] - (junta / 2 if i < n - 1 else 0.004)
        if i in falta:
            puestos.append((xa, xb, None, None))
            continue
        dz = (0.03 if rng.random() < 0.5 else -0.03) if i == i_mov else rng.uniform(-0.006, 0.006)
        dy = rng.uniform(-0.008, 0.004)
        m = otro if (otro and rng.random() < 0.18) else mat
        rr = b * rng.uniform(0.8, 1.2)
        if i == i_gir:
            xm = (xa + xb) / 2
            p.push(xm, 0.0, (z0 + z1) / 2, yaw=3.0 * (1 if rng.random() < 0.5 else -1))
            w = (xb - xa) / 2 - 0.01
            sillar_redondo(p, -w, w, y0, y1 + dy, z0 - (z0 + z1) / 2 + dz, z1 - (z0 + z1) / 2 + dz, m, r=rr, abajo=0.0,
                           azar=0.006, semilla=semilla * 17 + i)
            p.pop()
        else:
            sillar_redondo(p, xa, xb, y0, y1 + dy, z0 + dz, z1 + dz, m, r=rr, abajo=0.0, azar=0.006, semilla=semilla * 17 + i)
        puestos.append((xa, xb, z0 + dz, z1 + dz))
    return puestos


def _albardilla_combada(p, xa, xb, y0, y1, z0, z1, comba, mat, b, tramos=4):
    """Una pieza larga de albardilla que baja `comba` en el centro: varios cascos que comparten sección."""
    def sec(x, y_alto, entra=0.0):
        return [(x, y0, z0 + entra), (x, y0, z1 - entra), (x, y_alto - b, z0 + entra), (x, y_alto - b, z1 - entra),
                (x, y_alto - entra * 0.0, z0 + b + entra), (x, y_alto, z1 - b - entra)]

    def y_en(x):
        t = (x - xa) / max(xb - xa, 1e-6)
        return y1 - comba * 4.0 * t * (1.0 - t)

    xs = [xa + (xb - xa) * i / tramos for i in range(tramos + 1)]
    for i in range(tramos):
        u0, u1 = xs[i], xs[i + 1]
        pts = []
        if i == 0:
            pts += [(q[0], q[1] - (b if q[1] > y0 + 1e-6 else 0.0), q[2]) for q in sec(u0, y_en(u0), b)]
            pts += sec(u0 + b, y_en(u0 + b))
        else:
            pts += sec(u0, y_en(u0))
        if i == tramos - 1:
            pts += sec(u1 - b, y_en(u1 - b))
            pts += [(q[0], q[1] - (b if q[1] > y0 + 1e-6 else 0.0), q[2]) for q in sec(u1, y_en(u1), b)]
        else:
            pts += sec(u1, y_en(u1))
        casco(p, pts, mat)


def arco_dovelas(p, cx, ys, r, rosca, z0, z1, semilla, n=9, mat=PC, otro=P, clave=True, faltan=(), sale=0.03, b=CHAFLAN, ambas=True,
                 desigual=0.03, cae=None, a0=0.0, a1=180.0, sin=()):
    """Arco de `n` dovelas (centro cx, arranque ys, radio de la luz r, rosca `rosca`) en el plano x–y, de z0 a z1.
    La clave sobresale y es más alta; las demás tienen la rosca y la cara algo desiguales (`desigual`). `faltan` =
    índices de dovelas caídas; `cae` = índice de la que está a punto de caer (corrida hacia abajo y hacia fuera).
    a0–a1: el tramo del arco (0–180 es medio punto entero; 0–100, un medio arco que se corta en el aire).
    Devuelve [(ángulo medio, radio exterior)] de las dovelas puestas."""
    rng = random.Random(semilla * 577 + 11)
    paso = (a1 - a0) / n
    hechas = []
    for i in range(n):
        es_clave = clave and abs((a0 + (i + 0.5) * paso) - 90.0) < paso / 2
        ro = r + rosca + (0.06 if es_clave else rng.uniform(-desigual, desigual))
        ri = r - (0.02 if es_clave else rng.uniform(0.0, desigual * 0.4))
        zs = sale * (1.4 if es_clave else rng.uniform(0.0, 1.0))
        if i in faltan:
            continue
        tono = mat if (es_clave or rng.random() < 0.75) else otro
        aa, ab = a0 + i * paso + 0.6, a0 + (i + 1) * paso - 0.6
        if i == cae:
            p.push(0.0, -0.05, -0.04)
            dovela(p, cx, ys, ri, ro, aa + 2.0, ab + 2.0, z0 - zs, z1 + (zs if ambas else 0.0), tono, b=b, ambas=ambas, sin=sin)
            p.pop()
        else:
            dovela(p, cx, ys, ri, ro, aa, ab, z0 - zs, z1 + (zs if ambas else 0.0), tono, b=b, ambas=ambas, sin=sin)
        hechas.append(((aa + ab) / 2, ro))
    return hechas


def peldano(p, x0, x1, z0, z1, y1, semilla, grueso=CONTRAHUELLA + 0.04, losas=(2, 3), mat=LOSA, mat2=P, b=0.03, redondo=False,
            levantada=None, partida=False, junta=0.012, sesgo=0.05, hundido=0.0, alza=0.0):
    """Huella de una escalera: de x0 a x1 a lo ancho, de z0 (borde de la tabica, que mira a −z) a z1, con la cara de
    arriba en y1. Se parte en dos o tres losas con las juntas algo sesgadas y cada una a su altura (±4 mm).
    `redondo`: canto redondeado (chaflán doble). `levantada`: índice de la losa que sube 1 cm. `partida`: una losa
    cruzada por una grieta. `hundido`: lo que baja el conjunto (el peldaño de abajo, medio enterrado).
    Devuelve [(polígono, y de arriba)] de las losas."""
    rng = random.Random(semilla * 613 + 17)
    nl = rng.randint(*losas)
    fr = sorted(rng.uniform(0.25, 0.75) for _ in range(nl - 1)) if nl == 2 else \
        sorted(0.12 + 0.76 * (j + rng.uniform(0.3, 0.7)) / (nl - 1) for j in range(nl - 1))
    cortes_f = [x0] + [x0 + (x1 - x0) * f for f in fr] + [x1]
    cortes_b = [x0] + [c + rng.uniform(-sesgo, sesgo) for c in cortes_f[1:-1]] + [x1]
    hechas = []
    i_part = rng.randrange(nl) if partida else -1
    for i in range(nl):
        fa = cortes_f[i] + (junta / 2 if i else 0.0)
        fb = cortes_f[i + 1] - (junta / 2 if i < nl - 1 else 0.0)
        ba = cortes_b[i] + (junta / 2 if i else 0.0)
        bb = cortes_b[i + 1] - (junta / 2 if i < nl - 1 else 0.0)
        y = y1 - hundido + rng.uniform(-0.004, 0.004) + (0.01 if i == levantada else 0.0)
        m = mat if rng.random() < 0.75 else mat2
        poli = [(fa, z0 + rng.uniform(0.0, 0.015)), (fb, z0 + rng.uniform(0.0, 0.015)), (bb, z1), (ba, z1)]
        ab = b if redondo else 0.0
        bt = b * 1.5 if redondo else b
        if i == i_part:
            # Grieta en diagonal: dos trozos.
            t0, t1 = rng.uniform(0.3, 0.45), rng.uniform(0.55, 0.7)
            q0 = (fa + (fb - fa) * t0, poli[0][1])
            q1 = (ba + (bb - ba) * t1, z1)
            prisma(p, [poli[0], (q0[0] - 0.007, q0[1]), (q1[0] - 0.007, q1[1]), poli[3]], y - grueso, y, m, b=bt, abajo=ab)
            prisma(p, [(q0[0] + 0.007, q0[1]), poli[1], poli[2], (q1[0] + 0.007, q1[1])], y - grueso, y - 0.006, m, b=bt, abajo=ab)
        else:
            prisma(p, poli, y - grueso, y, m, b=bt, abajo=ab,
                   alza=(lambda x, z, a=alza: a) if alza else None)
        hechas.append((poli, y))
    return hechas


def losa_suelta(p, centro, rx, rz, grueso, semilla, lados=6, mat=LOSA, b=0.025, abombar=0.012, partido=None, desconchon=None,
                redonda=False, y0=0.0):
    """Losa de contorno irregular (de cinco a siete lados) con canto redondeado (chaflán arriba y abajo) y la cara de
    arriba algo abombada; la cara de abajo, plana en y0. `partido` = ángulo (grados) del borde que falta;
    `desconchon` = ángulo de la esquina desconchada. Con `redonda`, contorno casi circular."""
    rng = random.Random(semilla * 389 + 23)
    cx, cz = centro
    giro = rng.uniform(0.0, 2 * math.pi)
    pts = []
    for i in range(lados):
        a = giro + 2 * math.pi * (i + rng.uniform(-0.22, 0.22)) / lados
        k = rng.uniform(0.92, 1.04) if redonda else rng.uniform(0.82, 1.08)
        x, z = rx * k * math.cos(a), rz * k * math.sin(a)
        if partido is not None and abs(((math.degrees(a) - partido + 180) % 360) - 180) < 360 / lados * 0.6:
            x, z = x * 0.8, z * 0.8
        pts.append((cx + x, cz + z))
    if desconchon is not None:
        # Una esquina mordida: el vértice más cercano al ángulo se parte en dos, metidos hacia dentro.
        j = min(range(lados), key=lambda i: abs(((math.degrees(math.atan2(pts[i][1] - cz, pts[i][0] - cx)) - desconchon + 180) % 360) - 180))
        a, bq, c = pts[j - 1], pts[j], pts[(j + 1) % lados]
        nuevo = [(bq[0] + (a[0] - bq[0]) * 0.3, bq[1] + (a[1] - bq[1]) * 0.3), (bq[0] + (c[0] - bq[0]) * 0.3, bq[1] + (c[1] - bq[1]) * 0.3)]
        pts = pts[:j] + nuevo + pts[j + 1:]
    r = max(rx, rz)

    def alza(x, z):
        d = math.hypot((x - cx) / max(rx, 1e-3), (z - cz) / max(rz, 1e-3))
        return abombar * max(0.0, 1.0 - d * d)

    prisma(p, pts, y0, y0 + grueso, mat, b=b, abajo=min(b * 0.6, grueso * 0.3), sin=(), alza=alza)
    return pts, r


# ================================================================ Verde


def cojin_musgo(p, centro, rx, rz, alto, semilla, lados=6, mat=MUSGO, fleco_hacia=None, fleco_largo=(0.06, 0.16)):
    """Cojín bajo de musgo: casco de un anillo irregular y su cima, sin cara de abajo (≈ 16 triángulos). Con
    `fleco_hacia` = (x, z), mechones que cuelgan por el borde que mira hacia allí."""
    rng = random.Random(semilla * 53 + 7)
    cx, cy, cz = centro
    giro = rng.uniform(0.0, 6.28)
    pts = []
    for i in range(lados):
        a = giro + 2 * math.pi * (i + rng.uniform(-0.2, 0.2)) / lados
        k = rng.uniform(0.78, 1.08)
        pts.append((cx + rx * k * math.cos(a), cy, cz + rz * k * math.sin(a)))
        pts.append((cx + rx * k * 0.6 * math.cos(a + 0.35), cy + alto * rng.uniform(0.7, 1.0), cz + rz * k * 0.6 * math.sin(a + 0.35)))
    casco(p, pts, mat, sin=[(0, -1, 0)], liso=True)
    if fleco_hacia is not None:
        f = Vector((fleco_hacia[0], 0.0, fleco_hacia[1])).normalized()
        lado = Vector((-f.z, 0.0, f.x))
        borde = Vector((cx, cy + 0.005, cz)) + Vector((f.x * rx * 0.95, 0.0, f.z * rz * 0.95))
        a = borde - lado * (max(rx, rz) * 0.6)
        b = borde + lado * (max(rx, rz) * 0.6)
        fleco(p, tuple(a), tuple(b), (f.x, f.z), semilla + 3, largo=fleco_largo, ancho=0.08, mat=mat)


def fleco(p, a, b, fuera, semilla, largo=(0.08, 0.22), ancho=0.1, mat=MUSGO, cuantos=None, sale=0.02):
    """Mechones de musgo que cuelgan de la arista a → b (puntos x, y, z) por la cara que mira a `fuera` (x, z)."""
    rng = random.Random(semilla * 71 + 13)
    A, B = Vector(a), Vector(b)
    eje = B - A
    total = eje.length
    if total < 1e-6:
        return
    eje /= total
    f = Vector((fuera[0], 0.0, fuera[1])).normalized()
    n = cuantos or max(1, int(total / (ancho * 1.4)))
    luz = tuple((A + B) / 2 - f * 0.6 - ARRIBA * 0.4)
    for i in range(n):
        c = A + eje * (total * (i + rng.uniform(0.2, 0.8)) / n) + f * sale
        w = ancho * rng.uniform(0.6, 1.1) / 2
        cae = rng.uniform(*largo)
        pts = [c - eje * w + ARRIBA * 0.015, c + eje * w + ARRIBA * 0.015, c + eje * (w * 0.6) - ARRIBA * (cae * 0.55) + f * 0.012,
               c + eje * (rng.uniform(-0.3, 0.3) * w) - ARRIBA * cae + f * 0.02, c - eje * (w * 0.6) - ARRIBA * (cae * 0.5) + f * 0.012]
        lamina(p, [tuple(v) for v in pts], [[0, 1, 2, 3, 4]], mat, luz, normal_up=0.6)


# ================================================================ Final de un kit

ENCAJE = []


def encaje(texto):
    """Apunta un dato de encaje para el constructor; `termina_corazon` los imprime como «[encaje] …»."""
    ENCAJE.append(texto)


def _render_vista(coleccion, grupos, vista, ruta, fondo, resolucion=(1800, 1100)):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.view_settings.view_transform = "Standard"
    shading = scene.display.shading
    shading.light = "STUDIO"
    try:
        shading.studio_light = "paint.sl"
    except TypeError:
        pass
    shading.color_type = "MATERIAL"
    shading.show_object_outline = True
    shading.show_cavity = True
    shading.cavity_type = "WORLD"
    shading.show_shadows = True
    shading.shadow_intensity = 0.35
    if os.environ.get("CORAZON_CARAS"):
        shading.show_backface_culling = True
    scene.render.resolution_x, scene.render.resolution_y = resolucion
    cam = bpy.data.objects.get("Vista")
    if cam is None:
        cam_data = bpy.data.cameras.new("Vista")
        cam_data.type = "ORTHO"
        cam = bpy.data.objects.new("Vista", cam_data)
        scene.collection.objects.link(cam)
    scene.camera = cam
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Fondo")
    scene.world.color = fondo
    objetos = {o.name: o for o in coleccion.objects}
    vistas = []
    for g in grupos:
        vistas += [objetos[n] for n in g if n in objetos]
    for o in coleccion.objects:
        o.hide_render = o not in vistas
    azimut, elevacion = (math.radians(v) for v in VIEWS[vista])
    cam.rotation_euler = (math.radians(90) - elevacion, 0, math.radians(180) - azimut)
    bpy.context.view_layer.update()
    giro = cam.matrix_world.to_3x3()
    derecha, arriba, atras = giro @ Vector((1, 0, 0)), giro @ Vector((0, 1, 0)), giro @ Vector((0, 0, 1))
    plano = Vector((derecha.x, derecha.y, 0.0)).normalized()
    cursor = 0.0
    for g in grupos:
        miembros = [objetos[n] for n in g if n in objetos]
        if not miembros:
            continue
        radio = max((max(abs(v.co.x), abs(v.co.y)) for m in miembros for v in m.data.vertices), default=0.5)
        cursor += radio
        for m in miembros:
            m.location = plano * cursor
        cursor += radio + 0.35
    bpy.context.view_layer.update()
    esquinas = [o.matrix_world @ Vector(c) for o in vistas for c in o.bound_box]
    centro = sum(esquinas, Vector()) / max(len(esquinas), 1)
    us = [(c - centro).dot(derecha) for c in esquinas]
    vs = [(c - centro).dot(arriba) for c in esquinas]
    cam.location = centro + derecha * ((min(us) + max(us)) / 2) + arriba * ((min(vs) + max(vs)) / 2) + atras * 150
    cam.data.ortho_scale = max(max(us) - min(us), (max(vs) - min(vs)) * resolucion[0] / resolucion[1], 0.3) * 1.08
    cam.data.clip_end = 500
    scene.render.filepath = ruta
    bpy.ops.render.render(write_still=True)
    _encender_emisivos(vistas, ruta)


def _encender_emisivos(vistas, ruta):
    """Workbench no tiene emisión: lo emisivo sale sombreado como un material más (un vidrio de farol parece pardo). Se
    hace una segunda pasada con luz plana en la que solo lo emisivo tiene color y todo lo demás es negro (así lo que
    tapa al vidrio lo sigue tapando) y se pega encima de la vista normal."""
    import numpy as np
    emisivos = {k for k, (_c, b, _d, _n) in INFO_MATERIAL.items() if b == "emisivo"}
    if not any(m and m.name in emisivos for o in vistas for m in o.data.materials):
        return
    scene = bpy.context.scene
    shading = scene.display.shading
    guardado = (shading.light, shading.show_object_outline, shading.show_cavity, shading.show_shadows, scene.world.color[:])
    colores = {}
    for m in bpy.data.materials:
        colores[m.name] = tuple(m.diffuse_color)
        if m.name not in emisivos:
            m.diffuse_color = (0.0, 0.0, 0.0, 1.0)
    shading.light = "FLAT"
    shading.show_object_outline = False
    shading.show_cavity = False
    shading.show_shadows = False
    scene.world.color = (0.0, 0.0, 0.0)
    base, ext = os.path.splitext(ruta)
    mascara = base + "_emision" + (ext or ".png")
    scene.render.filepath = mascara
    bpy.ops.render.render(write_still=True)
    for m in bpy.data.materials:
        m.diffuse_color = colores[m.name]
    shading.light, shading.show_object_outline, shading.show_cavity, shading.show_shadows = guardado[:4]
    scene.world.color = guardado[4]
    scene.render.filepath = ruta
    a = bpy.data.images.load(ruta)
    b = bpy.data.images.load(mascara)
    pa = np.empty(len(a.pixels), dtype=np.float32)
    pb = np.empty(len(b.pixels), dtype=np.float32)
    a.pixels.foreach_get(pa)
    b.pixels.foreach_get(pb)
    pa, pb = pa.reshape(-1, 4), pb.reshape(-1, 4)
    luz = pb[:, :3].max(axis=1) > 0.04
    pa[luz, :3] = pb[luz, :3]
    a.pixels.foreach_set(pa.ravel())
    a.filepath_raw = ruta
    a.save()
    bpy.data.images.remove(a)
    bpy.data.images.remove(b)
    try:
        os.remove(mascara)
    except OSError:
        pass


def termina_corazon(collection_name="Corazon", view="sur", fondo=FONDO_BOSQUE):
    """Final de un kit de la región: imprime las medidas, los datos de encaje y los materiales usados, guarda el .blend,
    exporta el FBX (todas las piezas) y saca las vistas previas pedidas.

        blender --background --factory-startup --python <kit>.py -- <salida.blend> <salida.fbx> [vista.png [grupos [vistas]]]

    - `grupos`: separados por comas; cada grupo son nombres EXACTOS unidos por «+» que se montan en el mismo sitio
      (`Farol+Farol_Vidrio`); un nombre acabado en «=» vale por todas las piezas que empiezan así.
    - `vistas`: una o varias separadas por comas (sur, iso, bajo, este, cenital, norte). Con varias, el nombre de la
      imagen lleva la vista: «{vista}» en la ruta se sustituye por ella (si no lo tiene, se añade _<vista>)."""
    if len(argv) < 2:
        raise SystemExit("Uso: ... -- <salida.blend> <salida.fbx> [vista.png [grupos [vistas]]]")
    medidas()
    usados = []
    for p in pieces:
        for m in p.mats:
            if m not in usados:
                usados.append(m)
    for linea in ENCAJE:
        print("[encaje] " + linea)
    informe_materiales([m for m in usados if m in INFO_MATERIAL])
    otros = [m for m in usados if m not in INFO_MATERIAL]
    if otros:
        print("[material] AVISO: claves que no son de la región: " + ", ".join(otros))
    nombres = [p.name for p in pieces]
    preview = argv[2] if len(argv) > 2 and argv[2] not in ("", "-") else None
    grupos_arg = argv[3] if len(argv) > 3 and argv[3] not in ("", "-") else None
    vistas = (argv[4] if len(argv) > 4 else view).split(",")
    export(argv[0], argv[1], None, collection_name=collection_name)
    if not preview:
        return
    if grupos_arg:
        grupos = []
        for g in grupos_arg.split(","):
            nombres_g = []
            for n in g.split("+"):
                if n.endswith("="):
                    nombres_g += [m for m in nombres if m.startswith(n[:-1])]
                elif n:
                    nombres_g.append(n)
            grupos.append(nombres_g)
    else:
        grupos = [[n] for n in nombres]
    coleccion = bpy.data.collections[collection_name]
    # Con «{pieza}» en la ruta, cada grupo sale en su propia imagen (con el nombre de su primera pieza).
    tandas = [(g[0], [g]) for g in grupos if g] if "{pieza}" in preview else [(None, grupos)]
    for nombre, gs in tandas:
        for v in vistas:
            ruta = preview.replace("{pieza}", nombre or "")
            if len(vistas) == 1 and "{vista}" not in ruta:
                pass
            elif "{vista}" in ruta:
                ruta = ruta.replace("{vista}", v)
            else:
                base, ext = os.path.splitext(ruta)
                ruta = f"{base}_{v}{ext or '.png'}"
            _render_vista(coleccion, gs, v, ruta, fondo)
            print(f"[vista] {ruta}")
