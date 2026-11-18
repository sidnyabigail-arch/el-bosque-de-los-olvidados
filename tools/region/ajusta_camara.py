#!/usr/bin/env python3
"""Ajusta la cámara de una pintura de concepto a partir de medidas tomadas sobre ella.

    python3 tools/region/ajusta_camara.py <medidas.json>

Modelo: la cámara mira en horizontal y el encuadre está desplazado hacia abajo (verticales paralelas y fondo
comprimido, como las pinturas de las regiones). Tiene tres números: la focal `f` (px), la fila del horizonte
`h0` (px; negativa, queda por encima de la imagen) y la altura `H` (m). Para un punto del suelo a `d` metros
por delante de la cámara y `x` de lado:

    px = cx + f · x / d          py = h0 + f · H / d

De ahí salen las dos relaciones que se usan:
- un círculo del suelo se ve como una elipse con  alto / ancho = (py − h0) / f;
- un objeto de tamaño real `m` apoyado en la fila `py` mide  m · (py − h0) / H  píxeles.

Entrada (JSON; ver el ejemplo de la skill region-desde-concepto, assets/medidas-camara.json):

    imagen     [ancho, alto] de la pintura en píxeles
    circulos   círculos del suelo: {"nombre", "fila" (centro), "ancho", "alto"} en píxeles. Hacen falta al
               menos dos a distinta profundidad; con tres o más se ve si el modelo encaja.
    tamanos    objetos de tamaño conocido: {"nombre", "fila_base", "pixeles", "metros"} (el gato mide 0,85 m)
    muestras   opcional: objetos que deberían medir lo mismo, {"nombre", "fila_base", "pixeles"}; se imprime
               el tamaño real que les da la cámara, para ver si es constante
    escala     opcional: factor de escala jugable (el jardín usa 1,6). Por defecto 1
    hitos      opcional: {"nombre", "px", "py"} de puntos de apoyo en el suelo
    origen     opcional: nombre del hito que será el origen del plano
    cx         opcional: columna del eje de la cámara (por defecto, el centro de la imagen)
"""

import json
import sys


def recta(xs, ys):
    """Recta y = a·x + b por mínimos cuadrados."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx < 1e-9:
        raise SystemExit("Los círculos están todos en la misma fila: hacen falta a distinta profundidad.")
    a = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return a, my - a * mx


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    datos = json.load(open(sys.argv[1], encoding="utf-8"))
    ancho, alto = datos["imagen"]
    cx = datos.get("cx", ancho / 2)
    circulos = datos.get("circulos", [])
    tamanos = datos.get("tamanos", [])
    if len(circulos) < 2:
        raise SystemExit("Hacen falta al menos dos círculos del suelo a distinta profundidad.")
    if not tamanos:
        raise SystemExit("Hace falta al menos un objeto de tamaño conocido (el gato mide 0,85 m).")

    filas = [c["fila"] for c in circulos]
    razones = [c["alto"] / c["ancho"] for c in circulos]
    a, b = recta(filas, razones)
    if a <= 0:
        raise SystemExit("Los círculos lejanos salen más redondos que los cercanos: revisa las medidas.")
    f, h0 = 1.0 / a, -b / a

    print("Círculos del suelo (alto / ancho medido y el que da la cámara ajustada):")
    peor = 0.0
    for c, r in zip(circulos, razones):
        ajustada = (c["fila"] - h0) / f
        peor = max(peor, abs(ajustada - r) / r)
        print(f"  {c['nombre']:<28} fila {c['fila']:>6.0f}   medido {r:.3f}   cámara {ajustada:.3f}   {100 * (ajustada - r) / r:+.1f} %")
    if len(circulos) == 2:
        print("  Aviso: con dos círculos la recta pasa por los dos siempre. Mide un tercero para comprobar el modelo.")
    elif peor > 0.08:
        print(f"  Aviso: algún círculo se desvía un {100 * peor:.0f} %. Revisa esa medida o si de verdad es un círculo en el suelo.")
    if (max(filas) - min(filas)) < 0.25 * alto:
        print("  Aviso: los círculos están en filas muy próximas. Mide uno arriba y otro abajo de la imagen.")

    print("\nObjetos de tamaño conocido (altura de cámara que da cada uno, a escala literal):")
    alturas = []
    for t in tamanos:
        por_metro = t["pixeles"] / t["metros"]
        h = (t["fila_base"] - h0) / por_metro
        alturas.append(h)
        print(f"  {t['nombre']:<28} fila {t['fila_base']:>6.0f}   {por_metro:6.1f} px/m   H = {h:.2f} m")
    H = sum(alturas) / len(alturas)
    if len(alturas) > 1 and (max(alturas) - min(alturas)) > 0.15 * H:
        print("  Aviso: las alturas no coinciden. Alguno de esos objetos no mide lo que se supone.")

    k = float(datos.get("escala", 1.0))
    Hk = H * k
    print(f"\nCámara de la pintura:  f = {f:.0f} px    h0 = {h0:.0f} px    H = {H:.2f} m (literal)" + (f"  →  {Hk:.2f} m con escala {k:g}" if k != 1 else ""))
    print(f"  d = {f * Hk:.0f} / (py {'+' if h0 < 0 else '−'} {abs(h0):.0f})        metros al norte de la cámara")
    print(f"  x = (px − {cx:g}) · d / {f:.0f}       metros a la derecha de su eje")
    print(f"  para un punto a la altura h:  d = {f:.0f} · ({Hk:.2f} − h) / (py {'+' if h0 < 0 else '−'} {abs(h0):.0f})")
    print("  Lo que abarca la pintura:")
    for nombre, fila in (("borde de arriba", 0), ("centro", alto / 2), ("borde de abajo", alto)):
        if fila - h0 <= 0:
            continue
        d = f * Hk / (fila - h0)
        print(f"    {nombre:<16} d = {d:6.1f} m   ancho = {ancho * d / f:5.1f} m   {(fila - h0) / Hk:5.1f} px/m")

    def suelo(px, py):
        d = f * Hk / (py - h0)
        return (px - cx) * d / f, d

    muestras = datos.get("muestras", [])
    if muestras:
        print("\nObjetos que deberían medir lo mismo (tamaño real que les da la cámara, a escala literal):")
        for m in muestras:
            print(f"  {m['nombre']:<28} fila {m['fila_base']:>6.0f}   {m['pixeles'] * H / (m['fila_base'] - h0):.2f} m")

    hitos = datos.get("hitos", [])
    ox, od = 0.0, 0.0
    if hitos:
        origen = datos.get("origen")
        for h in hitos:
            if h["nombre"] == origen:
                ox, od = suelo(h["px"], h["py"])
        if origen and (ox, od) == (0.0, 0.0):
            print(f"\nAviso: el origen «{origen}» no está entre los hitos; las coordenadas van desde la cámara.")
        print(f"\nHitos en el plano (x = derecha de la pantalla, z = fondo" + (f"; origen en «{origen}»" if origen else "") + "):")
        for h in hitos:
            x, d = suelo(h["px"], h["py"])
            print(f"  {h['nombre']:<28} píxel ({h['px']:>4.0f}, {h['py']:>4.0f})   x = {x - ox:+6.1f}   z = {d - od:+6.1f}")

    print("\nPara la clase de revisión de Unity (copia de JardinReview.cs):")
    print(f"  const float Focal = {f:.0f}f, Horizon = {h0:.0f}f, ConceptWidth = {ancho}f, ConceptHeight = {alto}f;")
    print(f"  posición de la cámara = new Vector3({-ox:.2f}f, {Hk:.2f}f, {-od:.2f}f)   // mira al norte en horizontal")
    print("\nPara tools/region/regiones/<región>.env (pieza_en_pintura.sh pone cada pieza en su sitio con esta cámara):")
    print(f'  REGION_CAMARA="{f:.0f} {h0:.0f} {Hk:.2f} {-ox:.2f} {-od:.2f}"')
    print("\nEs una estimación: compruébala construyendo una caja en cada hito y superponiendo la captura a la pintura.")


if __name__ == "__main__":
    main()
