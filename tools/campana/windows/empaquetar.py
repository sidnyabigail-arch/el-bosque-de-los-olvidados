"""Copia los archivos de distribución de Unity y genera el autoextraíble de Windows."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PLAYER = "ElBosque"
PACKAGE = "El-bosque-de-los-olvidados-Windows-x64.exe"


def build(source, output):
    if output.exists():
        raise FileExistsError(
            f"El destino ya existe. Elige una carpeta nueva. {output}"
        )
    verifier = HERE.parent / "verificar_windows.py"
    compiler = shutil.which("makensis")
    if not compiler:
        raise FileNotFoundError("Falta makensis en el PATH")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix=".empaquetar-") as tmp:
        folder = Path(tmp)
        game = folder / PLAYER
        game.mkdir()
        # Unity deja símbolos y copias para depuración junto al jugador en algunas versiones.
        for entry in source.iterdir():
            if entry.name.endswith(
                (
                    "_BurstDebugInformation_DoNotShip",
                    "_BackUpThisFolder_ButDontShipItWithYourGame",
                )
            ):
                continue
            target = game / entry.name
            if entry.is_dir():
                shutil.copytree(entry, target)
            else:
                shutil.copy2(entry, target)
        guide = (HERE / "LEEME.txt").read_text(encoding="utf-8")
        (game / "LEEME.txt").write_bytes(
            guide.replace("\n", "\r\n").encode("utf-8-sig")
        )
        subprocess.run([sys.executable, str(verifier), str(game)], check=True)
        subprocess.run(
            [
                compiler,
                "-V2",
                f"-DJUEGO={game}",
                f"-DSALIDA={folder / PACKAGE}",
                str(HERE / "campana.nsi"),
            ],
            check=True,
        )
        if not (folder / PACKAGE).is_file():
            raise FileNotFoundError(PACKAGE)
        # Se conserva el jugador junto al archivo de envío, fuera del directorio de compilación.
        output.mkdir()
        game.rename(output / PLAYER)
        (folder / PACKAGE).rename(output / PACKAGE)
    print(output / PACKAGE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "origen",
        type=Path,
        help="Salida nueva de WindowsCampaign.Build con ElBosque.exe.",
    )
    parser.add_argument(
        "destino", type=Path, help="Carpeta nueva para el jugador y la copia de envío."
    )
    args = parser.parse_args()
    try:
        build(args.origen.resolve(strict=True), args.destino.resolve())
    except (OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"No se pudo empaquetar el juego. {error}")
