"""Comprueba las escenas y los pasos de la campaña Windows sin abrir Unity."""

import re
import sys
from collections import Counter
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3] / "ElBosque/Assets/_Project"
SCENES = {
    "Inicio",
    "Valdara",
    "JardinUltimo",
    "PantanoOlvido",
    "AldeaSumergida",
    "CumbresEco",
    "Subbosque",
    "CorazonBlanco",
}
SAVE_FILE = "valdara_guardado.json"
SCRIPTS = {
    "UI/GameStartView",
    "Core/SaveSystem",
    "Interaction/RegionPassage",
    "Interaction/GardenPassage",
    "Interaction/SandboxPassage",
}
# Los mapas de ida y vuelta usan estaciones distintas. El Pantano tiene dos retornos.
REGIONAL_PATHS = {
    "Valdara": [
        "PantanoOlvido",
        "AldeaSumergida",
        "CumbresEco",
        "Subbosque",
        "CorazonBlanco",
    ],
    "PantanoOlvido": ["Valdara", "Valdara"],
    "AldeaSumergida": ["Valdara", "CumbresEco"],
    "CumbresEco": ["AldeaSumergida", "Valdara"],
    "Subbosque": ["Valdara"],
    "CorazonBlanco": ["Valdara"],
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def build_scenes(source):
    source = re.sub(r"//[^\n]*|/\*.*?\*/", "", source, flags=re.DOTALL)
    story = re.search(r"\bstring\[\]\s+Story\s*=\s*\{([^}]+)\}\s*;", source)
    require(story, "No se encontró la lista Story en WindowsCampaign.cs")
    names = [item.strip().strip('"') for item in story[1].split(",") if item.strip()]
    require(
        len(names) == len(SCENES) and set(names) == SCENES and names[0] == "Inicio",
        f"Lista inesperada en WindowsCampaign.Story: {names}",
    )
    return names


def script_guids():
    result = {}
    for script in SCRIPTS:
        meta = PROJECT / "Scripts" / (script + ".cs.meta")
        guid = re.search(r"^guid: ([0-9a-f]{32})$", meta.read_text(), re.MULTILINE)
        require(guid, f"Falta el GUID de {script}")
        result[guid[1]] = Path(script).name
    return result


def file_id(reference):
    match = re.fullmatch(r"\{fileID: (-?\d+)\}", reference)
    require(match, f"Referencia local no válida: {reference!r}")
    return int(match[1])


def inspect_scene(scene, types, endpoints):
    source = (PROJECT / "Scenes" / (scene + ".unity")).read_text(encoding="utf-8")
    active, transforms, parents, components = {}, {}, {}, []
    for document in re.split(r"(?m)^--- !u!", source):
        header, _, body = document.partition("\n")
        if not re.fullmatch(r"(?:1|4|224|114) &-?\d+", header):
            continue
        kind, uid = header.split(" &")
        uid = int(uid)
        if kind == "114":
            script = re.search(r"^  m_Script: .*?guid: (\w+)", body, re.MULTILINE)
            if not script or script[1] not in types:
                continue
        fields = dict(re.findall(r"^  (\w+):[ \t]*(.*)$", body, re.MULTILINE))
        if kind == "1":
            active[uid] = fields["m_IsActive"] == "1"
        elif kind in {"4", "224"}:
            owner = file_id(fields["m_GameObject"])
            transforms[owner] = uid
            parents[uid] = owner, file_id(fields["m_Father"])
        else:
            components.append((types[script[1]], fields))

    def check_active(transform, label):
        visited = set()
        while transform:
            require(
                transform in parents and transform not in visited,
                f"{label}: jerarquía rota",
            )
            visited.add(transform)
            owner, transform = parents[transform]
            require(active.get(owner), f"{label}: objeto inactivo")

    counts = Counter(component for component, _ in components)
    require(not counts["SandboxPassage"], f"{scene}: acceso al Sandbox en campaña")
    require(
        counts["SaveSystem"] == int(scene != "Inicio"),
        f"{scene}: número de SaveSystem inesperado",
    )
    require(
        counts["GameStartView"] == int(scene == "Inicio"),
        f"{scene}: menú de Inicio inesperado",
    )
    require(
        counts["GardenPassage"] == int(scene in {"Valdara", "JardinUltimo"}),
        f"{scene}: falta o sobra un extremo del paso al Jardín",
    )
    for component, fields in components:
        label = f"{scene}/{fields.get('persistentId') or component}"
        require(fields["m_Enabled"] == "1", f"{label}: componente deshabilitado")
        check_active(transforms[file_id(fields["m_GameObject"])], label)
        if component == "SaveSystem":
            require(
                fields["fileName"] == SAVE_FILE, f"{label}: ranura de campaña distinta"
            )
        elif component == "GameStartView":
            require(
                (fields["firstScene"], fields["saveFile"]) == ("Valdara", SAVE_FILE),
                f"{label}: destino inicial o ranura incorrectos",
            )
        else:
            anchor = file_id(fields["arrival"])
            require(anchor in parents, f"{label}: llegada sin Transform")
            check_active(anchor, label)
            if component == "GardenPassage":
                require(
                    fields["returnToLibrary"]
                    == ("1" if scene == "JardinUltimo" else "0"),
                    f"{label}: sentido del paso al Jardín incorrecto",
                )
            else:
                key = scene, fields["persistentId"]
                require(
                    key[1] and key not in endpoints, f"{label}: ID vacío o duplicado"
                )
                endpoints[key] = fields["destinationScene"], fields["destinationId"]


def verify_endpoints(endpoints):
    for (scene, station), destination in endpoints.items():
        require(
            destination in endpoints,
            f"{scene}/{station}: destino ausente {destination}",
        )
    expected = Counter(
        (scene, other) for scene, others in REGIONAL_PATHS.items() for other in others
    )
    actual = Counter((scene, other) for (scene, _), (other, _) in endpoints.items())
    require(
        actual == expected,
        f"Rutas que faltan: {expected - actual}. Rutas imprevistas: {actual - expected}.",
    )


def main():
    names = build_scenes(
        (PROJECT / "Editor/WindowsCampaign.cs").read_text(encoding="utf-8")
    )
    types = script_guids()
    endpoints = {}
    for scene in names:
        inspect_scene(scene, types, endpoints)
    verify_endpoints(endpoints)
    print("Escenas incluidas:", ", ".join(names))
    for (scene, station), (other, arrival) in sorted(endpoints.items()):
        print(f"  {scene}/{station} → {other}/{arrival}")
    print(f"{len(endpoints)} pasos regionales y 2 extremos del Jardín verificados.")
    print(f"Inicio → Valdara. Siete mapas con la ranura {SAVE_FILE}.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError) as error:
        sys.exit(f"Error de campaña: {error}")
