"""Reconstruye el HTML portátil y prepara únicamente los archivos de la sala."""
from pathlib import Path
import argparse
import base64
import hashlib
import json
import re
import shutil

aqui = Path(__file__).resolve().parent
documento = aqui / 'DIALOGOS-PARA-REVISION.html'


def volcar(obj):
    return json.dumps(obj, ensure_ascii=False).replace('</', r'<\/')


def campos(datos):
    capitulos = set()
    for r in datos:
        prefijo = r['num'] + '.'
        for campo in ('momento', 'accion', 'despues', 'nota', 'agregar', 'estado'):
            yield prefijo + campo, 8000
        for i in range(len(r['lineas'])):
            yield prefijo + 'texto.' + str(i), 8000
            yield prefijo + 'voz.' + str(i), 120
        if r['capitulo'] not in capitulos and r['capitulo'] != 99:
            capitulos.add(r['capitulo'])
            yield prefijo + 'reparto', 40
            yield prefijo + 'resumen', 8000


def referencias(datos, web):
    """La edición compartida sigue dependiendo exclusivamente de los textos."""
    carpeta = aqui / 'visuales'
    indice = json.loads((carpeta / 'indice.json').read_text())
    fichas = {r['num']: r for r in datos}
    ayudas, miniaturas, imagenes = {}, {}, {}

    def incluir(archivo):
        return 'data:image/webp;base64,' + base64.b64encode(archivo.read_bytes()).decode('ascii')

    for num, ayuda in indice['fichas'].items():
        # Una transcripción distinta puede haber renumerado las fichas.
        if num not in fichas or fichas[num]['id'] != ayuda['id']:
            continue
        ayudas[num] = ayuda
        for vista in ayuda['vistas']:
            for i in vista.get('lineas', []):
                if not 0 <= i < len(fichas[num]['lineas']):
                    raise ValueError(f'La ficha {num} ya no contiene la línea {i + 1}')
            for clave in vista['imagenes'] + ([ayuda['persona']] if ayuda.get('persona') else []):
                if clave not in indice['fuentes'] or not re.fullmatch(r'[A-Za-z0-9-]+', clave):
                    raise ValueError(f'Falta la fuente de {clave}')
                if clave not in imagenes:
                    imagenes[clave] = incluir(carpeta / (clave + '.webp'))
        for clave in ayuda['vistas'][0]['imagenes']:
            miniaturas[clave] = incluir(carpeta / 'mini' / (clave + '.webp'))

    if web:
        destino = web / 'privado/imagenes'
        destino.mkdir(parents=True, exist_ok=True)
        for clave in imagenes:
            shutil.copyfile(carpeta / (clave + '.webp'), destino / (clave + '.webp'))
    return dict(fichas=ayudas, mini=miniaturas), imagenes


def leer_dialogos(origen):
    if origen.suffix == '.json':
        return json.loads(origen.read_text(encoding='utf-8'))
    base = origen.read_text()
    dec = json.JSONDecoder()
    titulos, _ = dec.raw_decode(base.split('const titles=', 1)[1])
    datos, _ = dec.raw_decode(base.split(', data=', 1)[1])
    return titulos, datos


def generar(origen, destino, web=None):
    titulos, datos = leer_dialogos(origen)
    resumenes = json.loads((aqui / 'resumenes.json').read_text())
    version = hashlib.sha256(volcar([titulos, datos, resumenes]).encode()).hexdigest()[:16]
    assert len(set(r['num'] for r in datos)) == len(datos)
    lector = (aqui / 'plantilla.html').read_text()
    for k in ('tema', 'revision', 'panorama', 'editar', 'canal', 'compartir', 'cursores', 'directo', 'compania', 'presencia', 'visuales', 'app'):
        for ext in ('js', 'css'):
            marca = '__' + k.upper() + '_' + ext.upper() + '__'
            if marca in lector:
                lector = lector.replace(marca, (aqui / (k + '.' + ext)).read_text())
    lector = lector.replace('__VERSION__', version).replace('__RESUMENES__', volcar(resumenes))
    lector = lector.replace('__TITLES__', volcar(titulos)).replace('__DATA__', volcar(datos))
    indice, imagenes = referencias(datos, web)
    lector = lector.replace('__INDICE_VISUAL__', volcar(indice))
    temporal = destino.with_suffix('.html.tmp')
    temporal.write_text(lector.replace('__IMAGENES_LOCALES__', volcar(imagenes)))
    temporal.replace(destino)
    if web:
        for sub in ('api', 'privado', 'public'):
            (web / sub).mkdir(exist_ok=True, parents=True)
        for archivo in ('package.json', 'package-lock.json', 'vercel.json', 'api/sala.mjs', 'public/index.html'):
            shutil.copyfile(aqui / archivo, web / archivo)
        privado = lector.replace('window.__SALA__=false;', 'window.__SALA__=true;')
        (web / 'privado/lectura.html').write_text(privado.replace('__IMAGENES_LOCALES__', '{}'))
        (web / 'privado/campos.json').write_text(volcar(dict(version=version, campos=dict(campos(datos)), imagenes=sorted(imagenes))))
    print(version, len(datos), 'fichas', destino)


if __name__ == '__main__':
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('--origen', type=Path, default=aqui / 'datos.json')
    cmd.add_argument('--destino', type=Path, default=documento)
    cmd.add_argument('--web', type=Path)
    args = cmd.parse_args()
    generar(args.origen, args.destino, args.web)
