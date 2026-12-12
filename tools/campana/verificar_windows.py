#!/usr/bin/env python3
"""Inspección estática de ElBosque Windows64 Mono, distribución UnityFS LZ4 de Unity 6000.5.5f1."""

import argparse
import hashlib
import io
import json
import re
import struct
import sys
from pathlib import Path

SCENES = [
    "Inicio",
    "Valdara",
    "JardinUltimo",
    "PantanoOlvido",
    "AldeaSumergida",
    "CumbresEco",
    "Subbosque",
    "CorazonBlanco",
]
# SHA256 de la DLL del módulo oficial win64_player_nondevelopment_mono de Unity 6000.5.5f1 (Windows Build Support).
RELEASE = {
    "6000.5.5f1": "b507f5d20f0262b7b392075ec7a9354f18e8929161367313be6c86fbfc060dbe"
}


def decode_lz4(data, size):
    """Descomprime un bloque crudo LZ4 (token, literales y referencias hacia atrás)."""
    if size > 32 * 1024 * 1024:
        raise ValueError("Bloque UnityFS de tamaño inesperado")
    pos = 0
    output = bytearray()

    def length(nibble):
        nonlocal pos
        n = nibble
        if n == 15:
            while pos < len(data):
                extra = data[pos]
                pos += 1
                n += extra
                if extra != 255:
                    return n
            raise ValueError("Longitud LZ4 truncada")
        return n

    while pos < len(data):
        token = data[pos]
        pos += 1
        count = length(token >> 4)
        if count > len(data) - pos or count > size - len(output):
            raise ValueError("Literales LZ4 fuera de rango")
        output.extend(data[pos : pos + count])
        pos += count
        if pos == len(data):
            break
        offset = struct.unpack_from("<H", data, pos)[0]
        pos += 2
        count = length(token & 15) + 4
        if not 0 < offset <= len(output) or count > size - len(output):
            raise ValueError("Referencia LZ4 fuera de rango")
        start = len(output) - offset
        # Las coincidencias que solapan su origen repiten la misma secuencia.
        pattern = output[start : start + min(offset, count)]
        repeats, tail = divmod(count, len(pattern))
        output.extend(pattern * repeats)
        output.extend(pattern[:tail])
    if len(output) != size:
        raise ValueError("Longitud descomprimida incorrecta")
    return bytes(output)


def unpack(stream, spec):
    return struct.unpack(spec, stream.read(struct.calcsize(spec)))


def cstring(stream):
    result = bytearray()
    while True:
        c = stream.read(1)
        if not c:
            raise ValueError("Fin de archivo antes del terminador")
        if c == b"\0":
            return result.decode("utf-8")
        result.extend(c)


def align(stream):
    stream.seek((-stream.tell()) % 16, 1)


class Bundle:
    """Lee el índice UnityFS y descomprime únicamente los bloques que solapan el nodo pedido."""

    def __init__(self, stream):
        self.stream = stream
        if cstring(stream) != "UnityFS" or unpack(stream, ">I")[0] != 8:
            raise ValueError("Se esperaba la cabecera UnityFS v8")
        cstring(stream)
        self.version = cstring(stream)
        total, packed, size, flags = unpack(stream, ">QIII")
        align(stream)
        offset = stream.tell()
        stream.seek(0, 2)
        if stream.tell() != total:
            raise ValueError("Longitud del paquete UnityFS incorrecta")
        stream.seek(total - packed if flags & 128 else offset)
        meta = io.BytesIO(self.decode(stream.read(packed), size, flags))
        if flags & 128:
            stream.seek(offset)
        if flags & 512:
            align(stream)
        raw = 0
        physical = stream.tell()
        self.blocks = []
        meta.seek(16)
        for _ in range(unpack(meta, ">I")[0]):
            size, packed, comp = unpack(meta, ">IIH")
            self.blocks.append((raw, physical, size, packed, comp))
            raw += size
            physical += packed
        self.nodes = {}
        for _ in range(unpack(meta, ">I")[0]):
            offset, size, _flags = unpack(meta, ">QQI")
            name = cstring(meta)
            if offset + size > raw:
                raise ValueError("Nodo fuera de rango: " + name)
            self.nodes[name] = (offset, size)

    def decode(self, data, size, flags):
        kind = flags & 63
        if kind == 0 and len(data) == size:
            return data
        if kind not in (2, 3):
            raise ValueError("Compresión inesperada: " + str(kind))
        return decode_lz4(data, size)

    def read(self, name):
        start, length = self.nodes[name]
        end = start + length
        for pos, physical, size, packed, kind in self.blocks:
            if pos >= end:
                break
            if pos + size <= start:
                continue
            self.stream.seek(physical)
            block = self.decode(self.stream.read(packed), size, kind)
            yield block[max(0, start - pos) : min(size, end - pos)]


def scene_lists(data):
    path = re.compile(rb"Assets/_Project/Scenes/[^\x00-\x1f]{1,140}?\.unity")
    for first in re.finditer(re.escape(b"Assets/_Project/Scenes/Inicio.unity"), data):
        if first.start() < 8:
            continue
        count = struct.unpack_from("<I", data, first.start() - 8)[0]
        if not 1 <= count <= 128:
            continue
        pos = first.start() - 4
        entries = []
        for _ in range(count):
            if pos + 4 > len(data):
                break
            size = struct.unpack_from("<I", data, pos)[0]
            text = data[pos + 4 : pos + 4 + size]
            if not path.fullmatch(text):
                break
            entries.append(Path(text.decode()).stem)
            pos = (pos + 4 + size + 3) & ~3
        if len(entries) == count:
            yield entries


def sha(path):
    with path.open("rb") as f:
        digest = hashlib.sha256()
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
        return digest.hexdigest()


def run(root):
    errors = []

    def check(ok, msg):
        print(("OK " if ok else "FALLO ") + msg)
        if not ok:
            errors.append(msg)

    if not root.is_dir():
        raise ValueError("Indica el directorio extraído que contiene el ejecutable")
    datadirs = [p for p in root.glob("*_Data") if p.is_dir()]
    check(len(datadirs) == 1, "una carpeta de datos de jugador")
    if len(datadirs) != 1:
        return False
    data = datadirs[0]
    info = (data / "app.info").read_text(encoding="utf-8-sig").splitlines()
    product = info[1].strip() if len(info) >= 2 else ""
    check(product == "ElBosque", "nombre de producto de campaña: " + repr(product))
    exe = root / (data.name[:-5] + ".exe")
    with exe.open("rb") as f:
        dos = f.read(64)
        f.seek(struct.unpack_from("<I", dos, 60)[0])
        check(
            dos[:2] == b"MZ" and f.read(6) == b"PE\0\0\x64\x86",
            "ejecutable x86-64: " + exe.name,
        )
    external = []
    for p in root.rglob("*"):
        label = p.name.lower()
        if (
            label in {"pruebasplaza", "semillas", "seeds", "partidas"}
            or label.endswith((".pdb", ".mdb"))
            or "burstdebuginfo_donotship" in label
            or "backupthisfolder" in label
        ):
            external.append(str(p.relative_to(root)))
        elif (
            p.suffix.lower() == ".json"
            and "StreamingAssets" in p.relative_to(root).parts
        ):
            try:
                obj = json.loads(p.read_text(encoding="utf-8-sig"))
            except (ValueError, UnicodeError):
                continue
            if isinstance(obj, dict) and {"scene", "flags", "position"} <= obj.keys():
                external.append(str(p.relative_to(root)))
    check(
        not external,
        "sin semillas, puestos ni símbolos de depuración distribuidos"
        + (": " + ", ".join(external[:12]) if external else ""),
    )
    cfg = (data / "boot.config").read_text()
    debug = re.findall(
        r"(?im)^(?:wait-for-(?:native-)?debugger|wait-for-managed-debugger|profiler-enable|player-connection-debug|connect-to-profiler|managed-debugger)=(?:1|true)\s*$",
        cfg,
    )
    check(not debug, "configuración sin adjunción automática de depurador/profiler")
    dll = (data / "Managed/ElBosque.Runtime.dll").read_bytes()
    symbols = [
        b"PlazaTestAccess",
        b"PlazaTestRoutes",
        b"PlazaTestStation",
        b"SandboxSelfTest",
        b"OrientacionValdaraTest",
        b"MolinoTransicionTest",
        b"ElBosque.DevTools",
    ] + [f"P0{i}SelfTest".encode() for i in range(1, 8)]
    found = [s.decode() for s in symbols if s + b"\0" in dll]
    check(
        not found,
        "ensamblado sin clases de la plaza ni ensayos de desarrollo"
        + (": " + ", ".join(found) if found else ""),
    )
    shortcuts = [
        s.decode()
        for s in (b"get_f5Key", b"get_f9Key", b"DebugSkipNight")
        if s + b"\0" in dll
    ]
    check(
        not shortcuts,
        "sin atajos F5/F9 ni salto de noche"
        + (": " + ", ".join(shortcuts) if shortcuts else ""),
    )
    loads = json.loads((data / "RuntimeInitializeOnLoads.json").read_text())["root"]
    check(
        not any(x.get("nameSpace", "").startswith("ElBosque.DevTools") for x in loads),
        "carga inicial sin instaladores de puestos TP",
    )
    with (data / "data.unity3d").open("rb") as f:
        bundle = Bundle(f)
        engine = root / "UnityPlayer.dll"
        check(
            bundle.version in RELEASE and sha(engine) == RELEASE.get(bundle.version),
            "UnityPlayer.dll coincide con Windows64 Mono no-development "
            + bundle.version,
        )
        tables = list(scene_lists(b"".join(bundle.read("globalgamemanagers"))))
        check(len(tables) == 1, "una tabla serializada de rutas en globalgamemanagers")
        if len(tables) == 1:
            names = tables[0]
            check(names == SCENES, "índices serializados: " + " > ".join(names))
        levels = sorted(
            (int(m[1]), name)
            for name in bundle.nodes
            if (m := re.fullmatch(r"level(\d+)", name))
        )
        check(
            [i for i, _ in levels] == list(range(len(SCENES))),
            "niveles serializados: " + ", ".join(name for i, name in levels),
        )
        signs = []
        for _, name in levels:
            expected_size = bundle.nodes[name][1]
            head = b""
            tail = b""
            for block in bundle.read(name):
                if len(head) < 48:
                    head = (head + block)[:48]
                text = tail + block
                if b"Poste de viaje al Sandbox" in text:
                    signs.append(name)
                    break
                tail = text[-32:]
            if (
                len(head) != 48
                or struct.unpack_from(">I", head, 8)[0] != 23
                or struct.unpack_from(">Q", head, 24)[0] != expected_size
            ):
                check(False, "cabecera de escena serializada incorrecta: " + name)
        check(
            not signs,
            "escenas sin poste de viaje al Sandbox"
            + (": " + ", ".join(signs) if signs else ""),
        )
    print(
        "La inspección es estática. La reproducción y los cambios de escena requieren una prueba de juego."
    )
    return not errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=(
            "Requisitos: Python 3.8 o posterior en Windows, macOS o Linux. "
            "Usa solo la biblioteca estándar. Para una entrega ZIP, extrae la carpeta completa. "
            "Códigos: 0 conforme, 1 incumplimiento, 2 archivo ausente, ilegible o no compatible."
        ),
    )
    parser.add_argument(
        "jugador",
        type=Path,
        help="Carpeta extraída que contiene el .exe y su directorio _Data.",
    )
    try:
        success = run(parser.parse_args().jugador.resolve())
    except (OSError, ValueError, KeyError, struct.error) as err:
        print("FALLO no se pudo verificar:", err, file=sys.stderr)
        sys.exit(2)
    sys.exit(0 if success else 1)
