"""Contraste de la paleta del lector, sin navegador ni paquetes externos."""
from pathlib import Path
import re
import unittest


def luminancia(hexadecimal):
    if len(hexadecimal) == 3:
        hexadecimal = "".join(c * 2 for c in hexadecimal)
    componentes = [c / 255 for c in bytes.fromhex(hexadecimal)]
    canales = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in componentes]
    return sum(c * peso for c, peso in zip(canales, (0.2126, 0.7152, 0.0722)))


class ContrasteTema(unittest.TestCase):
    def test_paletas(self):
        css = (Path(__file__).resolve().parents[1] / "tema.css").read_text(encoding="utf-8")
        for selector in (":root", ':root[data-theme="dark"]'):
            bloque = css.split(selector + " {", 1)[1].split("}", 1)[0]
            colores = dict(re.findall(r"--([\w-]+):\s*#([0-9a-fA-F]+);", bloque))
            pares = [("on-green", "green"), ("on-green", "green-hover"),
                     ("added", "add-bg"), ("deleted", "del-bg"),
                     ("accent", "stage"), ("speaker", "stage"), ("faint", "stage"),
                     ("accent", "ref"), ("faint", "ref"), ("ink", "ref")]
            for fondo in ("paper", "soft", "surface"):
                for tinta in ("ink", "faint", "green", "speaker", "accent", "danger", "focus", "control-border"):
                    pares.append((tinta, fondo))
            for tinta, fondo in pares:
                with self.subTest(tema=selector, tinta=tinta, fondo=fondo):
                    a, b = sorted((luminancia(colores[tinta]), luminancia(colores[fondo])))
                    minimo = 3 if tinta in {"focus", "control-border"} else 4.5
                    self.assertGreaterEqual((b + 0.05) / (a + 0.05), minimo)


if __name__ == "__main__":
    unittest.main()
