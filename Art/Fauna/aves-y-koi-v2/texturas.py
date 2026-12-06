"""Pinta los atlas UV originales. Ejecutar con Python, NumPy y Pillow, pasando la carpeta de salida."""

from pathlib import Path
import sys
import numpy as np
from PIL import Image

SALIDA = Path(sys.argv[1])
SALIDA.mkdir(parents=True, exist_ok=True)
LADO = 1024
Y, X = np.mgrid[:LADO, :LADO].astype("float32")
X = (X + 0.5) / LADO
Y = 1 - (Y + 0.5) / LADO
CARTAS = {
    "cuerpo": (0.012, 0.53, 0.478, 0.987),
    "cabeza": (0.012, 0.105, 0.478, 0.507),
    "dorso": (0.501, 0.535, 0.989, 0.989),
    "vientre": (0.501, 0.105, 0.989, 0.514),
}
TINTAS = [
    "293039",
    "dba840",
    "d7c394",
    "191b23",
    "5e5351",
    "b88c53",
    "a36d55",
    "fff3d3",
    "68564a",
    "d09a87",
    "f2d5ba",
    "3c3340",
]


def rgb(s):
    return np.array([int(s[i : i + 2], 16) / 255 for i in (0, 2, 4)], dtype="float32")


def m(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]


def sm(a, b, x):
    v = np.clip((x - a) / (b - a), 0, 1)
    return v * v * (3 - 2 * v)


def linea(p, w):
    return sm(w * 1.28, w * 0.38, abs(p))


def mancha(u, v, cu, ang, ru, rv, sem=0):
    a = v * 2 * np.pi - ang
    ruido = (
        0.12 * np.sin(a * 3.0 + 11 * u + sem)
        + 0.064 * np.sin(a * 8.0 - 33 * u + sem * 0.3)
        + 0.038 * np.cos(a * 12.0 + 59 * u)
    )
    return sm(1.06, 0.95, ((u - cu) / ru) ** 2 + 2 * (1 - np.cos(a)) / (rv * rv) + ruido)


def pincel(u, v):
    return (
        0.018 * np.sin(u * 45.0 + v * 18.0)
        + 0.012 * np.sin(u * 97 - v * 64 + np.cos(v * 13))
        + 0.007 * np.sin(u * 660 + v * 380)
        + 0.003 * np.cos(v * 451 - u * 310)
    )


def peregrino(zona, u, v):
    a = v * 2 * np.pi
    lado = np.abs(np.sin(a))
    alto = np.cos(a)
    if zona in ("cuerpo", "cabeza"):
        if zona == "cuerpo":
            # Manto de pizarra templada; vientre marfil con arcos que continúan por los flancos.
            c = m(rgb("e9d0a2"), rgb("b29c83"), sm(-0.93, 0.5, alto) * 0.72)
            c = m(c, rgb("475365"), sm(-0.05, 0.55, alto))
            c = m(c, rgb("73808a"), sm(0.54, 0.97, alto) * 0.48)
            fila = u * 11.6 + 0.26 * np.cos(3 * a) + 0.15 * np.sin(a * 7 + u * 9)
            curva = (fila % 1) - 0.49
            fragmento = sm(
                -0.38, 0.21, np.sin(a * 17 + np.floor(fila) * 2.03) + 0.30 * np.cos(5 * a)
            )
            bar = (
                linea(curva, 0.095)
                * fragmento
                * sm(0.26, -0.05, alto)
                * sm(0.996, 0.77, u)
                * sm(0.01, 0.17, u)
            )
            c = m(c, rgb("463d39"), bar * 0.94)
            # Puntas de cobertera pintadas casi al tono, quebradas y desplazadas.
            ronda = np.floor(u * 9)
            cost = np.cos(a * 12 + ronda * 1.9)
            onda = (u * 9 + 0.15 * cost) % 1
            c = m(
                c,
                rgb("303d4d"),
                linea(onda - 0.58, 0.102)
                * sm(0.06, 0.57, alto)
                * (0.24 + 0.20 * sm(-0.4, 0.5, cost)),
            )
        else:
            c = m(rgb("f1d8ac"), rgb("cab596"), sm(-0.8, 0.7, alto) * 0.77)
            capucha = sm(0.08, 0.32, alto + 0.16 * np.sin(u * 6) - 0.06 * np.cos(u * 9 + a * 2))
            # La patilla nace delante del ojo y baja en diagonal sobre la mejilla clara.
            patilla = (
                sm(0.19, 0.115, abs(u - (0.53 + 0.17 * alto)))
                * sm(-0.83, -0.55, alto)
                * sm(0.42, 0.12, alto)
            )
            nuca = sm(0.40, 0.075, u) * sm(-0.42, -0.05, alto)
            c = m(c, rgb("303644"), np.maximum(capucha, np.maximum(patilla, nuca)))
            c = m(c, rgb("526174"), sm(0.55, 0.99, alto) * 0.67)
            c = m(
                c,
                rgb("fff0cd"),
                sm(-0.65, -0.27, alto) * sm(0.08, -0.13, alto) * sm(0.38, 0.20, u) * 0.45,
            )
    else:
        top = zona == "dorso"
        span = u
        chord = v
        # La carta es continua de la axila a la primaria; las rémiges pintadas siguen su eje hacia atrás.
        c = m(
            rgb("929c9e") if top else rgb("f0d4a6"),
            rgb("49454c") if top else rgb("70615b"),
            sm(0.12, 0.98, span),
        )
        c = m(
            c,
            rgb("454958") if top else rgb("cfbda1"),
            sm(0.38, 0.98, chord) * (0.38 if top else 0.23),
        )
        eje = span - (0.018 + 0.14 * span) * chord - 0.085 * span**3 * chord
        # Al borde interior se curvan las secundarias. En la mano los raquis convergen longitudinalmente.
        pluma = eje * 16.5 + 0.27 * np.sin(eje * 4)
        frac = pluma % 1
        punta = sm(0.21, 0.83, chord)
        c = m(
            c,
            rgb("28343e") if top else rgb("514c4e"),
            linea(frac - 0.16, 0.048) * punta * (0.47 if top else 0.49),
        )
        c = m(c, rgb("929798") if top else rgb("ebd7b8"), linea(frac - 0.36, 0.064) * punta * 0.30)
        bandas = (
            chord * 8.3
            + span * (2.8 - 1.8 * chord)
            + 0.12 * np.sin(span * 29)
            + 0.11 * np.cos(frac * 6.28)
        ) % 1
        if top:
            # Medianas redondas y grandes coberteras lanceoladas, pintadas al tono del hombro.
            for centro, cuenta, ancho in ((0.25, 18, 0.078), (0.42, 15, 0.094), (0.57, 13, 0.1)):
                paso = (span * cuenta + 0.25 * np.sin(4 * span) + centro * 13) % 1
                arco = (
                    centro
                    + 0.042 * np.sqrt(np.clip(1 - (paso * 2 - 1) ** 2, 0, 1))
                    + 0.039 * np.sin(span * 4.1)
                    + 0.011 * np.cos(span * 29 + centro * 20)
                )
                rango = sm(0.79, 0.46, span)
                c = m(
                    c,
                    rgb("43515e"),
                    linea(chord - arco, 0.015) * rango * (0.22 + 0.30 * sm(0.1, 0.75, paso)),
                )
                c = m(
                    c,
                    rgb("b9aca0"),
                    linea(chord - arco + 0.019, 0.014)
                    * rango
                    * (0.17 + 0.32 * sm(0.10, 0.80, paso)),
                )
                c = m(
                    c,
                    rgb("96a1a1"),
                    sm(ancho, 0.0, abs(chord - arco + 0.045))
                    * sm(0.09, 0.48, paso)
                    * sm(0.99, 0.63, paso)
                    * rango
                    * 0.23,
                )
            c = m(
                c, rgb("374651"), linea(bandas - 0.42, 0.072) * (0.19 + 0.18 * sm(0.45, 1, chord))
            )
            c = m(c, rgb("a69e8d"), sm(0.96, 1, chord) * 0.29)
            c = m(c, rgb("849098"), sm(0.19, 0.01, chord) * sm(0.82, 0.43, span) * 0.26)
        else:
            c = m(c, rgb("49474a"), linea(bandas - 0.46, 0.097) * (0.64 - 0.24 * span))
            c = m(c, rgb("504e50"), sm(0.73, 0.998, span) * 0.62)
    return c * (1 + pincel(u, v))[..., None]


LIBREAS = ("Kohaku", "Sanke", "Ogon", "Shusui", "Utsuri", "Asagi", "Tancho")


def koi(zona, u, v, nom):
    a = v * 2 * np.pi
    h = np.cos(a)
    lado = np.abs(np.sin(a))
    dorsal = sm(-0.3, 0.75, h)
    ruido = 0.008 * np.sin(u * 32 + a * 5) + 0.004 * np.sin(u * 71 - a * 11)
    k = LIBREAS.index(nom)
    pap = rgb("f4e7d1")
    rojo = rgb("d94726")
    neg = rgb("28313b")
    c = m(rgb("d5bbac"), pap, 0.75 + 0.25 * h)
    if zona in ("dorso", "vientre"):
        base = {"Ogon": "e1a52e", "Utsuri": "43434c", "Asagi": "d7774d", "Shusui": "c85e3c"}.get(
            nom, "dcad89"
        )
        c = m(rgb(base), rgb("f4e6cd"), sm(0.12, 0.86, u) * 0.88)
        rays = (
            (
                u * (15 if zona == "dorso" else 20)
                + 0.67 * v * np.sin(u * 5.0)
                + 0.11 * np.sin(v * 8 + u * 9)
            )
            % 1
        ) - 0.45
        c = m(c, rgb("916554"), linea(rays, 0.092) * (0.52 + 0.34 * sm(0.94, 0.16, v)))
        c = m(c, rgb("fff0cf"), linea(rays - 0.14, 0.061) * 0.57)
        c = m(c, rgb("fff7dd"), sm(0.84, 0.99, v) * 0.42)
        return c * (1 + pincel(u, v) * 0.65)[..., None]
    if nom in ("Kohaku", "Sanke"):
        if zona == "cuerpo":
            sets = [
                [
                    (0.14, -0.79, 0.16, 1.37),
                    (0.47, 0.38, 0.19, 1.23),
                    (0.71, -0.59, 0.151, 1.49),
                    (0.93, 0.5, 0.11, 1.03),
                ],
                [
                    (0.18, 0.62, 0.18, 1.08),
                    (0.46, -0.55, 0.20, 1.40),
                    (0.61, -1.05, 0.14, 0.83),
                    (0.81, 0.82, 0.15, 1.27),
                ],
            ]
            spots = np.zeros_like(u)
            for i, coords in enumerate(sets[k]):
                spots = np.maximum(spots, mancha(u, v, *coords, k * 2 + i))
            c = m(c, rojo, spots)
            if nom == "Sanke":
                for i, coords in enumerate(
                    [
                        (0.26, -0.41, 0.077, 0.78),
                        (0.47, 0.66, 0.10, 0.57),
                        (0.68, -0.12, 0.068, 0.63),
                        (0.79, 0.23, 0.094, 0.57),
                    ]
                ):
                    c = m(c, neg, mancha(u, v, *coords, i))
        else:
            c = m(
                c,
                rojo,
                mancha(
                    u,
                    v,
                    0.26 if k == 0 else 0.50,
                    0.27 if k == 0 else -0.47,
                    0.57 if k == 0 else 0.53,
                    1.24,
                    2,
                ),
            )
    elif nom == "Ogon":
        c = m(rgb("efe1b9"), rgb("eeb332"), sm(-0.81, 0.81, h))
        c = m(c, rgb("ffe59f"), sm(0.71, 0.98, h) * 0.63)
    elif nom == "Utsuri":
        c = m(rgb("424047"), rgb("252d39"), dorsal)
        if zona == "cuerpo":
            mask = np.maximum(
                mancha(u, v, 0.25, 0.77, 0.165, 1.98, 1), mancha(u, v, 0.61, -0.66, 0.19, 2.10, 3)
            )
            mask = np.maximum(mask, mancha(u, v, 0.87, 0.79, 0.094, 1.11, 5))
            c = m(c, rgb("f1cf83"), mask)
        else:
            c = m(c, rgb("eacc8c"), mancha(u, v, 0.4, 0.65, 0.54, 1.65, 7))
    elif nom in ("Asagi", "Shusui"):
        c = m(rgb("f0c6a1"), rgb("cb5436"), sm(-0.8, -0.2, h))
        c = m(
            c,
            rgb("a7c1c3") if nom == "Asagi" else rgb("c4d2d0"),
            sm(-0.07, 0.12, h + ruido * 7 + 0.08 * np.sin(u * 14)),
        )
        if zona == "cuerpo" and nom == "Shusui":
            lineaD = np.abs(np.arctan2(np.sin(a), np.cos(a))) - (0.24 + 0.08 * np.sin(u * 7))
            esc = sm(0.24, 0.13, abs(lineaD)) * sm(0.982, 0.80, (u * 14 + 0.2 * np.cos(a * 6)) % 1)
            c = m(c, rgb("374859"), esc)
        elif zona == "cabeza":
            c = m(c, rgb("d7d9c9"), dorsal * 0.66)
    else:
        if zona == "cabeza":
            c = m(c, rgb("ce332b"), mancha(u, v, 0.42, 0.03, 0.36, 0.73))
    if zona == "cuerpo":
        fila = np.floor(u * 29.0 + 0.14 * np.sin(4 * a))
        p = (u * 29 + 0.14 * np.sin(a * 4)) % 1
        q = (v * 36 + (fila % 2) * 0.5) % 1
        arco = 0.22 + 0.64 * np.sqrt(np.maximum(0, 1 - (q * 2 - 1) ** 2))
        sombra = linea(p - arco, 0.081) * (0.51 if nom == "Asagi" else 0.17)
        c = m(c, neg, sombra * (0.31 + 0.69 * dorsal))
        c = m(c, rgb("fff1cf"), linea(p - arco - 0.105, 0.057) * (0.34 if nom == "Ogon" else 0.13))
        if nom == "Asagi":
            c = m(
                c, rgb("405774"), sm(0.20, 0.58, p) * sm(0.97, 0.72, p) * sm(0.06, 0.49, h) * 0.49
            )
    else:
        branquia = linea(u - (0.072 + 0.22 * lado**2), 0.018) * lado * sm(0.98, 0.66, h)
        c = m(c, rgb("95796c"), branquia * 0.57)
    return c * (1 + pincel(u, v) * 0.55)[..., None]


for especie in ("Halcon", *LIBREAS):
    imagen = np.zeros((LADO, LADO, 3), dtype="float32") + rgb("6b6969")
    for zona, (a, b, c, d) in CARTAS.items():
        ex = (X > a - 0.009) & (X < c + 0.009) & (Y > b - 0.008) & (Y < d + 0.008)
        u = np.clip((X[ex] - a) / (c - a), 0, 1)
        v = np.clip((Y[ex] - b) / (d - b), 0, 1)
        vals = peregrino(zona, u, v) if especie == "Halcon" else koi(zona, u, v, especie)
        imagen[ex] = vals
    for j, col in enumerate(TINTAS):
        imagen[(Y < 0.087) & (X >= j / len(TINTAS)) & (X < (j + 1) / len(TINTAS))] = rgb(col)
    Image.fromarray((np.clip(imagen, 0, 1) * 255 + 0.5).astype("uint8")).save(
        SALIDA / (especie + ".png"), optimize=True
    )
