"""Exporta una página horizontal por vista principal. Uso: python imprimir.py destino.pdf"""
import argparse
from html import escape
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageOps
from weasyprint import HTML

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ALBUM = ROOT / "Art/RevisionHumana/2026-12-12"
FONTS = ROOT / "ElBosque/Assets/_Project/UI/Fonts/Alegreya"

STYLE = """
@page {
  size: A4 landscape;
  margin: 12mm 14mm 13mm;
  @bottom-left { content: 'El bosque de los olvidados · Interiores'; font: 10pt Alegreya; color: #524d47; }
  @bottom-right { content: counter(page) ' / ' counter(pages); font: 10pt Alegreya; color: #524d47; }
}
* { box-sizing: border-box; }
body { margin: 0; font: 15pt/1.26 Alegreya, serif; color: #312d28; }
section { break-after: page; }
section:last-child { break-after: auto; }
header { padding-bottom: 3mm; border-bottom: .3mm solid #a9987f; }
.region { margin: 0; color: #71542e; font-size: 13pt; font-weight: 500; }
h1 { margin: 1mm 0 0; font-size: 29pt; font-weight: 500; line-height: 1.1; }
.frames { display: flex; gap: 5mm; align-items: center; margin: 5mm 0; }
figure { flex: 1; min-width: 0; margin: 0; }
figcaption { margin: 0 0 1.5mm; font-size: 13pt; font-weight: 500; }
img { display: block; height: 84mm; width: 100%; object-fit: contain; object-position: left center; }
.single figure { flex: none; width: 213mm; margin: auto; }
.single img { height: 120mm; object-position: center; }
.note { margin: 0; max-width: 257mm; border-top: .25mm solid #c4b6a1; padding-top: 3mm; }
"""


def generate(destination):
    rows = json.loads((HERE / "lugares.json").read_text(encoding="utf-8"))
    if not rows or len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Se esperaba una lista de vistas con identificadores únicos.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".interiores-pdf-", dir=destination.parent) as directory:
        temp = Path(directory).resolve()
        sections = []
        for index, row in enumerate(rows):
            pair = bool(row.get("old"))
            views = [("Antes", row["old"]), ("Después", row["now"])] if pair else [
                ("Diseño conservado", row["now"])
            ]
            figures = []
            for number, (caption, relative) in enumerate(views):
                source = (ALBUM / relative).resolve(strict=True)
                if not source.is_relative_to(ROOT / "Art"):
                    raise ValueError(f"Imagen fuera de Art: {source}")
                image_path = temp / f"{index}-{number}.jpg"
                with Image.open(source) as source_image:
                    picture = ImageOps.exif_transpose(source_image).convert("RGB")
                    limit = (1080, 920) if pair else (1550, 1000)
                    picture.thumbnail(limit, Image.Resampling.LANCZOS)
                    picture.save(image_path, quality=84, optimize=True)
                figures.append(
                    f'<figure><figcaption>{caption}</figcaption>'
                    f'<img src="{image_path.as_uri()}" alt="{escape(row["title"])}"></figure>'
                )
            sections.append(
                f'<section><header><p class="region">{escape(row["region"])} · {escape(row["mode"])}</p>'
                f'<h1>{escape(row["title"])}</h1></header>'
                f'<div class="frames {"" if pair else "single"}">{"".join(figures)}</div>'
                f'<p class="note">{escape(row["note"])}</p></section>'
            )
        fonts = "\n".join(
            f"@font-face {{font-family: Alegreya; font-weight: {weight};"
            f"src: url('{(FONTS / name).resolve(strict=True).as_uri()}');}}"
            for weight, name in [(400, "Alegreya-Regular.ttf"), (500, "Alegreya-Medium.ttf")]
        )
        html = (
            '<!doctype html><html lang="es"><meta charset="utf-8">'
            '<title>El bosque de los olvidados · Interiores</title>'
            f'<style>{fonts}{STYLE}</style><body>{"".join(sections)}</body></html>'
        )
        document = HTML(string=html).render()
        if len(document.pages) != len(rows):
            raise ValueError(f"{len(rows)} vistas ocuparon {len(document.pages)} páginas.")
        draft = temp / "album.pdf"
        document.write_pdf(draft)
        draft.replace(destination)
    print(f"{len(rows)} vistas · {destination.stat().st_size / 1e6:.1f} MB · {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path, help="Ruta del PDF que se va a escribir.")
    generate(parser.parse_args().destino)
