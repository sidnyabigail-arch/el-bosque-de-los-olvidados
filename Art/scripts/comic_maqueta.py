"""Maqueta de las páginas del cómic: compone cada página de Art/Comic/apertura/paginas.json con las viñetas que
haya en paneles/ (las que falten, en gris con su id). Sirve para ver el reparto antes de montarlo en Unity.
Entiende lo mismo que el reproductor: forma (polígono), capa, marco, giro, sombra, sangre y recorte.

    python3 Art/scripts/comic_maqueta.py [carpeta_de_salida]   → pagina_<n>.jpg
Necesita ImageMagick (magick).
"""
import json, os, subprocess, sys, tempfile

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Comic", "apertura")
SALIDA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "maqueta")
K = 1  # píxeles por unidad de página
datos = json.load(open(os.path.join(RAIZ, "paginas.json")))
ancho, alto = datos["pagina"]
os.makedirs(SALIDA, exist_ok=True)
tmp = tempfile.mkdtemp()


def run(*a):
    subprocess.check_call(["magick", *[str(x) for x in a]])


for n, pagina in enumerate(datos["paginas"], 1):
    lienzo = os.path.join(tmp, f"p{n}.png")
    run("-size", f"{ancho * K}x{alto * K}", f"xc:{pagina.get('fondo', '#0b0b10')}", lienzo)
    for i, v in sorted(enumerate(pagina["vinetas"]), key=lambda t: (t[1].get("capa", 1), t[0])):
        x, y, w, h = (c * K for c in v["rect"])
        origen = os.path.join(RAIZ, "paneles", v["id"] + ".png")
        pieza = os.path.join(tmp, "pieza.png")
        if v.get("recorte"):
            if not os.path.exists(origen):
                continue
            run(origen, "-resize", f"{w}x{h}", "-background", "none", "-gravity", "center", "-extent", f"{w}x{h}", pieza)
        else:
            if os.path.exists(origen):
                iw, ih = (int(c) for c in subprocess.check_output(["magick", "identify", "-format", "%w %h", origen]).split())
                escala = max(w / iw, h / ih) * v.get("zoom", 1.0)   # cubrir la caja, y el zoom encima
                cw, ch = w / escala, h / escala
                fx, fy = v.get("foco", [0.5, 0.5])
                cx = min(max(fx * iw - cw / 2, 0), iw - cw)
                cy = min(max(fy * ih - ch / 2, 0), ih - ch)
                run(origen, "-crop", f"{cw:.0f}x{ch:.0f}+{cx:.0f}+{cy:.0f}", "+repage", "-resize", f"{w}x{h}!", pieza)
            else:
                run("-size", f"{w}x{h}", "xc:#2c2c3a", "-gravity", "center", "-fill", "#9a9ab4", "-pointsize", "44",
                    "-annotate", "0", v["id"], pieza)
            puntos = v.get("forma") or [[v["rect"][0], v["rect"][1]], [v["rect"][0] + v["rect"][2], v["rect"][1]],
                                        [v["rect"][0] + v["rect"][2], v["rect"][1] + v["rect"][3]], [v["rect"][0], v["rect"][1] + v["rect"][3]]]
            poli = " ".join(f"{(px * K - x):.0f},{(py * K - y):.0f}" for px, py in puntos)
            marco = v.get("marco", 4) * K
            orden = [pieza, "-alpha", "set", "(", "-size", f"{w}x{h}", "xc:black", "-fill", "white", "-draw", f"polygon {poli}", "-alpha", "off", ")",
                     "-compose", "CopyOpacity", "-composite", "-compose", "over"]
            if marco > 0:
                orden += ["-fill", "none", "-stroke", v.get("color_marco", "#e9e2d0"), "-strokewidth", marco, "-draw", f"polygon {poli}"]
            run(*orden, pieza)
        giro = v.get("giro", 0)
        if giro:
            run(pieza, "-background", "none", "-rotate", giro, "+repage", pieza)
        pw, ph = (int(c) for c in subprocess.check_output(["magick", "identify", "-format", "%w %h", pieza]).split())
        ox, oy = x + w / 2 - pw / 2, y + h / 2 - ph / 2
        if v.get("sombra"):
            sombra = os.path.join(tmp, "sombra.png")
            run(pieza, "-alpha", "extract", "-blur", "0x14", "-level", "0,100%,1", "-negate", "-alpha", "off",
                "(", "+clone", "-negate", ")", "-compose", "CopyOpacity", "-composite", "-fill", "black", "-colorize", "100",
                "-channel", "A", "-evaluate", "multiply", "0.6", "+channel", sombra)
            run(lienzo, sombra, "-geometry", f"{ox + 10:+.0f}{oy + 16:+.0f}", "-compose", "over", "-composite", lienzo)
        run(lienzo, pieza, "-geometry", f"{ox:+.0f}{oy:+.0f}", "-compose", "over", "-composite", lienzo)
    destino = os.path.join(SALIDA, f"pagina_{n}.jpg")
    run(lienzo, "-quality", "88", destino)
    print(destino)
