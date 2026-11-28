#!/usr/bin/env python3
"""Crea el .meta de cada .cs nuevo con un GUID fijo (uuid5 de su ruta): repetirlo no los cambia."""
import pathlib, uuid
raiz = pathlib.Path(__file__).parent / "nuevos"
for cs in sorted(raiz.rglob("*.cs")):
    ruta = cs.relative_to(raiz).as_posix()
    guid = uuid.uuid5(uuid.NAMESPACE_URL, "elbosque-molino/" + ruta).hex
    cs.with_name(cs.name + ".meta").write_text(
        "fileFormatVersion: 2\nguid: %s\n" % guid, encoding="utf-8")
    print(guid, ruta)
