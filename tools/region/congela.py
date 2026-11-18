#!/usr/bin/env python3
"""Copia una escena de Unity y los recursos de su región con identificadores nuevos.

Uso: congela.py <Assets/_Project> <escena.unity> <escena de destino.unity> <carpeta de destino> <origen>...

Cada <origen> es una carpeta, un archivo o un patrón (relativos a Assets/_Project). Lo copiado recibe un GUID
nuevo, y la escena y los materiales copiados pasan a apuntar a las copias. Así la versión guardada sigue
enseñando el mapa como estaba aunque después cambien los modelos, los materiales o las texturas. Lo que no
se copia (sombreadores, scripts, el gato, piezas de otra región) sigue siendo lo vivo del proyecto.

Lo usa tools/region/version.sh; no hace falta llamarlo a mano.
"""
import glob
import os
import re
import shutil
import sys
import uuid

GUID = re.compile(rb"guid: ([0-9a-f]{32})")
# Formatos de texto de Unity que pueden apuntar a otros recursos.
TEXTO = {".unity", ".mat", ".asset", ".prefab", ".anim", ".controller", ".meta", ".playable", ".lighting"}
NOMBRES = {"Models": "Modelos", "Materials": "Materiales", "Textures": "Texturas", "Settings": "Ambiente"}


def destino_de(origen):
    """Art/Models/Sumergida -> Modelos; Materials/Sumergida -> Materiales; Settings/x.asset -> Ambiente."""
    partes = origen.replace("\\", "/").strip("/").split("/")
    for parte in reversed(partes[:-1]):
        if parte in NOMBRES:
            return NOMBRES[parte]
    return "Otros"


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    base, escena, escena_destino, carpeta = sys.argv[1:5]
    origenes = sys.argv[5:]
    if os.path.exists(escena_destino) or os.path.exists(carpeta):
        sys.exit(f"Ya existe {escena_destino} o {carpeta}: no piso una versión guardada.")

    # 1. Qué se copia y adónde.
    copias = []  # (archivo de origen, archivo de destino)
    for patron in origenes:
        for origen in sorted(glob.glob(os.path.join(base, patron))):
            relativo = os.path.relpath(origen, base)
            grupo = destino_de(relativo)
            if os.path.isdir(origen):
                for raiz, _, archivos in os.walk(origen):
                    for nombre in sorted(archivos):
                        if nombre.endswith(".meta"):
                            continue
                        ruta = os.path.join(raiz, nombre)
                        copias.append((ruta, os.path.join(carpeta, grupo, os.path.relpath(ruta, origen))))
            elif not origen.endswith(".meta"):
                copias.append((origen, os.path.join(carpeta, grupo, os.path.basename(origen))))

    # 2. Copiar cada archivo con un .meta de GUID nuevo.
    cambio = {}
    total = 0
    sin_meta = []
    for origen, destino in copias:
        meta = origen + ".meta"
        if not os.path.exists(meta):
            sin_meta.append(origen)
            continue
        datos = open(meta, "rb").read()
        hallado = GUID.search(datos)
        if not hallado:
            sin_meta.append(origen)
            continue
        nuevo = uuid.uuid4().hex.encode()
        cambio[hallado.group(1)] = nuevo
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        shutil.copy2(origen, destino)
        total += os.path.getsize(destino)
        open(destino + ".meta", "wb").write(datos[:hallado.start(1)] + nuevo + datos[hallado.end(1):])

    os.makedirs(os.path.dirname(escena_destino), exist_ok=True)
    shutil.copy2(escena, escena_destino)
    total += os.path.getsize(escena_destino)

    # 3. La escena y los recursos copiados apuntan a las copias.
    def reapunta(ruta):
        datos = open(ruta, "rb").read()
        if not (ruta.endswith(".meta") or datos.startswith(b"%YAML")):
            return 0
        cuenta = 0

        def sustituye(m):
            nonlocal cuenta
            nuevo = cambio.get(m.group(1))
            if nuevo is None:
                return m.group(0)
            cuenta += 1
            return b"guid: " + nuevo

        salida = GUID.sub(sustituye, datos)
        if cuenta:
            open(ruta, "wb").write(salida)
        return cuenta

    en_escena = reapunta(escena_destino)
    en_recursos = 0
    for _, destino in copias:
        for ruta in (destino, destino + ".meta"):
            if os.path.exists(ruta) and os.path.splitext(ruta)[1] in TEXTO:
                en_recursos += reapunta(ruta)

    print(f"  {len(cambio)} recursos copiados ({total / 1e6:.1f} MB con la escena)")
    print(f"  {en_escena} referencias de la escena y {en_recursos} entre recursos pasan a las copias")
    for ruta in sin_meta:
        print(f"  sin .meta, no se copia: {os.path.relpath(ruta, base)}")
    if not cambio:
        print("  AVISO: no había recursos de la región que copiar; la versión es solo la escena.")


if __name__ == "__main__":
    main()
