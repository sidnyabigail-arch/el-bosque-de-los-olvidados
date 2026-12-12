#!/usr/bin/env bash
# C08.01 desde la salida de C07. Ejecutar desde la raíz del juego o definir ALDEA_REPO.
set -o pipefail
uso(){
    echo "Uso: $0 [--validar] [mirador] archivo-de-campaña.json" >&2
    exit 2
}
solo_validar=0
if [[ ${1:-} == --validar ]]; then solo_validar=1; shift; fi
modo=ascenso
if [[ ${1:-} == mirador ]]; then modo=mirador; shift; fi
[[ $# == 1 && -f $1 ]] || uso
origen=$(realpath -e -- "$1") || exit 2
aqui=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P) || exit 2
repo=$(cd "${ALDEA_REPO:-$aqui/../../..}" && pwd -P) || exit 2
verificador="$repo/tools/region/pruebas/continuidad-aldea.py"
[[ -f $verificador ]] || { echo "Falta continuidad-aldea.py. Indica ALDEA_REPO." >&2; exit 2; }
valida_partida(){
    if [[ $modo == mirador ]]; then
        python3 - "$verificador" "$1" <<'PYMIRADOR'
import json, math, runpy, sys
from pathlib import Path
d = json.loads(Path(sys.argv[2]).read_text())
v = runpy.run_path(sys.argv[1])
hitos = set(d['flags']) | set(d['consumed'])
necesarios = set.union(*v['NIVELES']) | {"cumbres.c08.firma", "cumbres.c08.atajo", "cumbres.nara.saludo", "cumbres.nara.retrato", "cumbres.nara.despensa"}
llaves = [(i, n) for i, n in zip(d['itemIds'], d['itemCounts'], strict=True) if i == v['LLAVE']]
if (d['label'] != 'El saludo de Nara' or d['scene'] != 'CumbresEco' or necesarios - hitos or
    "cumbres.nara.dos_tazas" in hitos or llaves != [(v['LLAVE'], 1)] or
    math.dist([d['position'][k] for k in 'xyz'], (109.45, 4, 30.65)) > 2 or
    'foto_alma_nara' not in d['evidenceIds']):
    sys.exit('El recorrido al mirador requiere la partida de campaña guardada en el saludo de Nara.')
print('C08 · saludo de Nara y llave del Barquero verificados.')
PYMIRADOR
        return $?
    fi
    python3 "$verificador" cumbres "$1" --salida || return 1
    python3 - "$1" <<'PYTHON'
import json, math, sys
with open(sys.argv[1], encoding="utf8") as f:
    datos = json.load(f)
pies = [datos["position"][k] for k in "xyz"]
if math.dist(pies, (.3035, .04, -14.4098)) >= .40:
    sys.exit("La partida está fuera del punto de llegada desde la Aldea.")
for campo in ("flags", "consumed", "valueKeys"):
    if any(k.startswith("cumbres.c08.") for k in datos.get(campo, [])):
        sys.exit("La partida ya contiene progreso de la torre.")
print("C08 · primera llegada al pie de la escalera, sin progreso previo.")
PYTHON
}
base="$repo/Art/CumbresEco/expedicion"
toma=${ALDEA_TOMA:-play-$(date +%H%M%S)-$$}
[[ $toma =~ ^[a-zA-Z0-9_-]+$ ]] || uso
valida_partida "$origen" || exit 2
((solo_validar)) && exit 0
raiz="$base/revision-$(date +%F)/$toma"
[[ ! -e $raiz/$modo ]] || { echo "La carpeta del recorrido ya existe." >&2; exit 2; }
# La copia privada de partidas y preferencias nunca entra en el repositorio.
sesion=$(mktemp -d /tmp/elbosque-cumbres-XXXXXXXX) || exit 1
export ELBOSQUE_TMP="$sesion"
source "$repo/tools/luz/lib.sh" || exit 2
editor_abierto || { echo "El Editor de este proyecto está cerrado." >&2; exit 75; }
export UNITY_PROJECT_PATH="$PROYECTO"
LUZ_TMP="$sesion"
ranura="c08_${sesion##*/}_$$.json"
clave="prueba_cumbres_$$"
huellas(){ (cd "$1" && find . -maxdepth 1 -type f -name '*.json' -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum --); }
ruta_cs(){ printf 'System.Text.Encoding.UTF8.GetString(System.Convert.FromBase64String("%s"))' "$(printf %s "$1" | base64 -w0)"; }

toma_turno || exit 75
for intento in {1..30}; do
    previa=$(estado_editor)
    [[ $previa == COMPILA ]] || break
    sleep 3
done
[[ $previa == LIBRE\|*\|limpia ]] || { echo "Editor no disponible ($previa)." >&2; suelta_turno; exit 75; }
TOMA_PREVIA=$(cut -d'|' -f2 <<< "$previa")
respaldo=0
turnos=()
carpeta=""; errores=""; turno=""
constancia(){
    luz_log "$1"
    if [[ -n $turno ]]; then printf '%s\n' "$1" >> "$turno"; fi
}
para_todos(){
    local ruta
    luz_log "$1"
    for ruta in "${turnos[@]}"; do printf '%s\n' "$1" >> "$ruta" || return 1; done
}
abre_tramo(){
    local ruta="$raiz/$modo"
    mkdir -p "$raiz" && mkdir "$ruta" || return 1
    carpeta=$ruta; errores="$carpeta/errores.txt"; turno="$carpeta/turno.txt"
    : > "$errores" && : > "$turno" || return 1
    turnos+=("$turno")
    constancia "Estado inicial: $previa" &&
        constancia "Prueba de $modo de C08 desde $origen → $carpeta"
}
cierra(){
    local estado=$? fin limite
    trap - EXIT; trap '' TERM INT HUP
    if [[ $TOMA_MIA_PLAY == 1 ]]; then
        evl "var d=System.AppDomain.CurrentDomain;
            var cb=d.GetData(\"$clave\") as UnityEngine.Events.UnityAction<UnityEngine.SceneManagement.Scene,UnityEngine.SceneManagement.LoadSceneMode>;
            if(cb!=null) UnityEngine.SceneManagement.SceneManager.sceneLoaded-=cb;
            var log=d.GetData(\"${clave}_log\") as UnityEngine.Application.LogCallback;
            if(log!=null) UnityEngine.Application.logMessageReceivedThreaded-=log;
            d.SetData(\"$clave\",null); d.SetData(\"${clave}_log\",null); d.SetData(\"${clave}_carga\",null); d.SetData(\"${clave}_ruta\",null); return \"ok\";" 30 >/dev/null
    fi
    sal_play
    # En una máquina con E/S saturada, el cierre de Play y la apertura anterior pueden tardar.
    # No restaurar archivos ni cambiar de escena mientras el jugador esté aún dentro de Play.
    limite=$((SECONDS+2100))
    while :; do
        fin=$(estado_editor)
        [[ $fin == LIBRE\|* ]] && break
        if ((SECONDS>=limite)); then
            para_todos "No se pudo confirmar el fin de Play. Respaldo privado en $TOMA_COPIA"
            suelta_turno; exit 1
        fi
        sleep 5
    done
    devuelve_vista
    devuelve_panel
    if ((respaldo)); then
        if [[ -s $PARTIDAS/$ranura && -n $carpeta && ! -e $carpeta/ultima-partida.json ]]; then
            cp -p "$PARTIDAS/$ranura" "$carpeta/ultima-partida.json" || estado=1
        fi
        restaura_partidas
        if huellas "$PARTIDAS" > "$sesion/despues" && cmp -s "$sesion/antes" "$sesion/despues"; then
            para_todos "Partidas restauradas y verificadas por SHA-256." || estado=1
        else
            para_todos "Las partidas difieren. Respaldo en $TOMA_COPIA"; estado=1
        fi
    fi
    devuelve_escenas
    limite=$((SECONDS+2100))
    while :; do
        fin=$(estado_editor)
        [[ $fin == "$previa" || $fin == PLAY || $fin == *'|sucia' ]] && break
        ((SECONDS<limite)) || break
        sleep 5
    done
    para_todos "Estado final: $fin (antes $previa)" || estado=1
    [[ $fin == "$previa" ]] || estado=1
    local salida
    for salida in "${turnos[@]}"; do
        [[ ! -s "${salida%/*}/errores.txt" ]] || estado=1
    done
    suelta_turno
    para_todos "Resultado del turno: $estado" || estado=1
    exit "$estado"
}
trap cierra EXIT
trap 'exit 130' TERM INT HUP
abre_tramo || exit 1
prueba=CumbresArrivalTest; metodo=Run
if [[ $modo == mirador ]]; then prueba=NaraTowerTest; metodo=RunCampaign; fi
[[ $(evl "return typeof(ElBosque.DevTools.$prueba).GetMethod(\"$metodo\")!=null ? \"listo\" : \"pendiente\";" 25) == listo ]] ||
    { echo "El Editor aún no ha cargado CumbresArrivalTest." >&2; exit 1; }
abre_region CumbresEco.unity || exit 1
huellas "$PARTIDAS" > "$sesion/antes" || exit 1
copia_partidas
[[ -f $TOMA_COPIA/.copiadas && ! -e $PARTIDAS/$ranura ]] && huellas "$TOMA_COPIA" > "$sesion/copia" &&
    cmp -s "$sesion/antes" "$sesion/copia" || { echo "Copia incompleta o ranura ocupada. No se entró en Play." >&2; exit 1; }
respaldo=1
cp -- "$origen" "$PARTIDAS/$ranura" && cmp -s "$origen" "$PARTIDAS/$ranura" &&
    valida_partida "$PARTIDAS/$ranura" || exit 1
prepara_panel
fija_vista
[[ $TOMA_VISTA == ok\|* ]] || { echo "Sin ventana Game ($TOMA_VISTA)." >&2; exit 1; }
entra_play || exit 1

# Redirigir la campaña y la muestra antes de cargar y en cada sceneLoaded, también al recargar al pie de la torre.
r=$(evl "if(!UnityEditor.EditorApplication.isPlaying) return \"fuera\";
    var d=System.AppDomain.CurrentDomain; d.SetData(\"${clave}_ruta\",$(ruta_cs "$errores")); var mutex=new object();
    UnityEngine.Application.LogCallback log=(msg,stack,t)=>{
        if(t==UnityEngine.LogType.Exception||t==UnityEngine.LogType.Error||t==UnityEngine.LogType.Assert)
            lock(mutex) System.IO.File.AppendAllText((string)d.GetData(\"${clave}_ruta\"),t+\" \"+msg+\"\\n\"+stack+\"\\n\"); };
    d.SetData(\"${clave}_log\",log); UnityEngine.Application.logMessageReceivedThreaded+=log;
    System.Action slot=()=>{
        foreach(var v in UnityEngine.Object.FindObjectsByType<ElBosque.Core.SaveSystem>(UnityEngine.FindObjectsInactive.Include)){
            var flags=System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance;
            foreach(var field in new[]{\"fileName\",\"standaloneFile\"})
                typeof(ElBosque.Core.SaveSystem).GetField(field,flags).SetValue(v,\"$ranura\"); }};
    UnityEngine.Events.UnityAction<UnityEngine.SceneManagement.Scene,UnityEngine.SceneManagement.LoadSceneMode> cb=(a,m)=>{
        slot(); d.SetData(\"${clave}_carga\",a.name); };
    d.SetData(\"$clave\",cb); UnityEngine.SceneManagement.SceneManager.sceneLoaded+=cb; slot();
    var save=UnityEngine.Object.FindAnyObjectByType<ElBosque.Core.SaveSystem>();
    if(!save || System.IO.Path.GetFileName(save.FilePath)!=\"$ranura\") return \"ranura incorrecta\";
    return save.HasSave ? \"preparada\" : \"falta copia\";" 45)
[[ $r == preparada ]] || { echo "$r" >&2; exit 1; }

corre_tramo(){
    local limite r informe n
    [[ $(evl "ElBosque.DevTools.$prueba.$metodo($(ruta_cs "$carpeta")); return \"en curso\";" 35) == "en curso" ]] || return 1
    limite=$((SECONDS+420))
    informe="$carpeta/informe.txt"
    while ((SECONDS<limite)); do
        r=$(evl "if(!UnityEditor.EditorApplication.isPlaying) return \"fuera\";
            if(!ElBosque.DevTools.SandboxSelfTest.Finished) return \"esperando\";
            System.IO.File.WriteAllText($(ruta_cs "$informe"),ElBosque.DevTools.SandboxSelfTest.Report); return \"terminada\";" 15)
        [[ $r == terminada || $r == fuera ]] && break
        if [[ -s $errores ]]; then
            constancia "Error de Unity en $modo. Se detiene el recorrido."
            return 1
        fi
        sleep 2
    done
    [[ $r == terminada && -s $informe ]] || { echo "No terminó el recorrido ($r)." >&2; return 1; }
    head -1 "$informe"
    rg -m 12 '^FALLO' "$informe"
    if [[ $modo == mirador ]]; then
        [[ $(head -1 "$informe") == "La mesa de Nara y el corredor del pacto OK" && ! -s $errores && -s "$carpeta/03-mirador.png" ]] &&
            rg -qF "El umbral conserva Despedida y el regreso a Valdara tras cargar" "$informe"
        return $?
    fi
    [[ $(head -1 "$informe") == "De la Aldea al vestíbulo de la torre OK" && ! -s $errores ]] || return 1
    ! rg -q '^FALLO' "$informe" || return 1
    for n in 1 2 3; do
        rg -qF "El atril incorpora solo su signo · $n" "$informe" &&
            [[ -s "$carpeta/campanario-$n.png" ]] || return 1
    done
    rg -qF "Llegada al pie de la escalera con regreso disponible" "$informe" &&
        rg -qF "El pulso habilita el picaporte" "$informe" &&
        rg -qF "Entrada por el pórtico al vestíbulo TER con control" "$informe" &&
        rg -qF "La partida retoma la conversación en la mesa de Nara" "$informe" &&
        [[ -s $carpeta/llegada-aldea.png && -s $carpeta/vestibulo.png ]]
}

corre_tramo || { constancia "FALLO al completar $modo"; exit 1; }
constancia "Recorrido de C08 completado · $modo."
