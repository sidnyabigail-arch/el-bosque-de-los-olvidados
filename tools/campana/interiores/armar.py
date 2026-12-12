"""Reconstruye la comparativa sin archivos auxiliares. Requiere ImageMagick con WebP."""
import argparse
import base64
import html
import json
from functools import lru_cache
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ALBUM = ROOT / "Art/RevisionHumana/2026-12-12"
FONT = ROOT / "ElBosque/Assets/_Project/UI/Fonts/Alegreya"


def data_uri(mime, raw):
    return 'data:' + mime + ';base64,' + base64.b64encode(raw).decode('ascii')


@lru_cache(None)
def encode(src, geometry, quality):
    path = (ALBUM / src).resolve(strict=True)
    if not path.is_relative_to(ROOT / 'Art'):
        raise ValueError(src)
    binary = subprocess.check_output(['magick', '-limit', 'thread', '2', str(path), '-strip',
                                      '-resize', geometry, '-quality', str(quality), 'webp:-'])
    return data_uri('image/webp', binary)


def plate(row, full_size, thumb_size, quality):
    title = html.escape(row['title'])
    info = ' '.join(f'data-{key}="{html.escape(row[key])}"' for key in ('id','region','mode'))
    view = f'<section {info}><h2>{title}</h2><p>{html.escape(row["note"])}</p>'
    view += f'<small>{html.escape(row["region"])} · {html.escape(row["mode"])}</small>'
    if row.get('old'):
        view += f'<h3>Antes</h3><img class="old" alt="{title} antes" src="{encode(row["old"], full_size, quality)}">'
        view += '<h3>Después</h3>'
    else:
        view += '<h3>Se conserva el diseño</h3>'
    view += (f'<img class="now" alt="{title}" data-thumb="{encode(row["now"], thumb_size, quality)}" '
             f'src="{encode(row["now"], full_size, quality)}">')
    for label, path in row.get('details', []):
        caption = html.escape(label)
        view += (f'<figure><figcaption>{caption}</figcaption>'
                 f'<img alt="{caption}" src="{encode(path, full_size, quality)}"></figure>')
    return view + '</section>'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ligera", action="store_true", help="Genera interiores-ligera.html con imágenes de hasta 800 px.")
    light = parser.parse_args().ligera
    full_size, thumb_size, quality = ("800x800>", "128x128>", 69) if light else ("1440x>", "204x>", 86)
    rows = json.loads((HERE/'lugares.json').read_text())
    if len({s['id'] for s in rows}) != len(rows) or not rows:
        raise ValueError("Comprueba los identificadores del álbum")
    regions = list(dict.fromkeys(s['region'] for s in rows))
    rows.sort(key=lambda s: regions.index(s['region']))
    page = (HERE/'visor.html.in').read_text()
    if light:
        page = page.replace("url('@@FUENTE@@')", "local('Alegreya Medium')")
    else:
        page = page.replace('@@FUENTE@@',data_uri('font/ttf',(FONT/'Alegreya-Medium.ttf').read_bytes()))
    page = page.replace('@@OFL@@',(FONT/'OFL.txt').read_text())
    page = page.replace('@@VISTAS@@','\n'.join(plate(row, full_size, thumb_size, quality) for row in rows))
    target = ALBUM / ('interiores-ligera.html' if light else 'interiores.html')
    temp = target.with_suffix('.tmp')
    temp.write_text(page, encoding='utf-8')
    temp.replace(target)
    print(len(rows),'vistas de',len(regions),'mapas,',sum('old' in row for row in rows),'pares.',
          round(target.stat().st_size/1e6,2),'MB en',target)


if __name__=='__main__':
    main()
