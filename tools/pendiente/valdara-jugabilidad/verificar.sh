#!/usr/bin/env bash
# Desde la raíz o cualquier carpeta. Un turno de Unity por prueba.
# --esperar espera si equipo aún tiene Unity cerrado/en Play. Sin él devuelve 75 cuando no está libre.
# Se pueden pasar nombres de casos para repetir solo uno. El directorio de evidencia es nuevo en cada ejecución.
set -o pipefail
raiz_fisica=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd -P) || exit 1
todos=(P06-atajo P06-deposito P07-atajo P07-deposito S03-S07-1080 S03-S07-720 primera-visita)
esperar=0
casos=()
for argumento in "$@"; do
    case "$argumento" in
        --esperar) esperar=1 ;;
        --ayuda|-h|--help) echo "Uso: $0 [--esperar] [${todos[*]}]"; exit 0 ;;
        P06-atajo|P06-deposito|P07-atajo|P07-deposito|S03-S07-1080|S03-S07-720|primera-visita) casos+=("$argumento") ;;
        *) echo "Caso desconocido: $argumento" >&2; exit 2 ;;
    esac
done
(("${#casos[@]}")) || casos=("${todos[@]}")
source "$raiz_fisica/tools/luz/lib.sh"

# La CLI distingue /home/... y /mnt/... aunque ambos apunten al mismo proyecto. Esperar el PID antes de fijar la ruta.
espera_editor(){
    local proyecto_editor
    while :; do
        proyecto_editor=$(_luz_ruta_editor)
        if [[ -n $proyecto_editor && $(realpath -e "$proyecto_editor" 2>/dev/null) == "$raiz_fisica/ElBosque" ]]; then
            export UNITY_PROJECT_PATH="$proyecto_editor"
            PROYECTO=$proyecto_editor
            RAIZ=$(dirname "$proyecto_editor")
            return 0
        fi
        ((esperar)) || { echo "Unity está cerrado para este proyecto." >&2; return 75; }
        sleep 5
    done
}

# Leer solamente bajo el cerrojo. El PID, la ruta devuelta por la CLI y el estado deben pertenecer a la misma sesión.
espera_turno(){
    local estado ruta_cli
    while :; do
        espera_editor || return $?
        toma_turno || return 75
        ruta_cli=$(evl 'return System.IO.Directory.GetParent(UnityEngine.Application.dataPath).FullName;' 15)
        estado=$(estado_editor)
        if [[ $(realpath -e "$ruta_cli" 2>/dev/null) == "$raiz_fisica/ElBosque" && $estado == LIBRE\|*\|limpia ]]; then
            TOMA_PREVIA=$(cut -d'|' -f2 <<< "$estado")
            return 0
        fi
        suelta_turno
        echo "Unity no está disponible: $estado ($ruta_cli)." >&2
        ((esperar)) || return 75
        sleep 5
    done
}

# Literales C# de rutas con espacios, barras, comillas o caracteres no ASCII.
ruta_cs(){ printf 'System.Text.Encoding.UTF8.GetString(System.Convert.FromBase64String("%s"))' "$(printf %s "$1" | base64 -w0)"; }

comprueba_personajes(){
    evl 'foreach (string p in new [] {"Lira","Timo","Nara","Alma"}) {
        string model = ElBosque.EditorTools.NpcImport.ModelPath(p), folder = "Assets/_Project/Art/Animations/";
        var imp = UnityEditor.AssetImporter.GetAtPath(model) as UnityEditor.ModelImporter;
        var ctl = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.Animations.AnimatorController>(folder+p+".controller");
        if (imp == null || imp.animationType != UnityEditor.ModelImporterAnimationType.Generic || imp.clipAnimations.Length != 4
            || ctl == null || ctl.layers.Length == 0 || ctl.layers[0].stateMachine.states.Length != 4) return "pendiente "+p;
        foreach(var clip in imp.clipAnimations)
            if (UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.AnimationClip>(folder+p+"/"+clip.name+".anim")==null) return "pendiente "+p+"/"+clip.name;
    } return "cuatro personajes con cuatro clips y cuatro estados";' 30
}
personajes(){
    local esperado="cuatro personajes con cuatro clips y cuatro estados" resultado
    espera_turno || return $?
    resultado=$(comprueba_personajes)
    suelta_turno
    if [[ $resultado != "$esperado" ]]; then
        [[ $resultado == pendiente\ * ]] || { echo "No se pudo revisar la importación: $resultado"; return 1; }
        # El importador toma por sí mismo el mismo cerrojo.
        bash "$RAIZ/tools/pendiente/personajes/importar_tanda2.sh" || return 1
        espera_turno || return $?
        resultado=$(comprueba_personajes)
        suelta_turno
    fi
    echo "$resultado"
    [[ $resultado == "$esperado" ]]
}

# Se repone el observador al entrar en Play por si el Editor tiene activada la recarga de dominio.
observa_consola(){
    local archivo
    archivo=$(ruta_cs "$carpeta/errores.txt")
    [[ $(evl "var d=System.AppDomain.CurrentDomain; var previo=d.GetData(\"valdaraPruebaErrores\") as UnityEngine.Application.LogCallback;
        if(previo!=null) UnityEngine.Application.logMessageReceivedThreaded-=previo;
        var archivo=$archivo; var monitor=new object(); UnityEngine.Application.LogCallback cb=(msg,stack,tipo)=>{
            if(tipo==UnityEngine.LogType.Exception || tipo==UnityEngine.LogType.Error || tipo==UnityEngine.LogType.Assert)
                lock(monitor) System.IO.File.AppendAllText(archivo,tipo+\" \"+msg+\"\\n\"+stack+\"\\n\"); };
        d.SetData(\"valdaraPruebaErrores\",cb); UnityEngine.Application.logMessageReceivedThreaded+=cb; return \"ok\";" 20) == ok ]]
}
deja_consola(){
    [[ $(evl 'var d=System.AppDomain.CurrentDomain; var cb=d.GetData("valdaraPruebaErrores") as UnityEngine.Application.LogCallback;
        if (cb!=null) UnityEngine.Application.logMessageReceivedThreaded-=cb; d.SetData("valdaraPruebaErrores",null); return "ok";' 20) == ok ]]
}

prueba_play(){
    local llamada estado informe titulo
    case "$caso" in
        P06-*) titulo="P06 (${caso#*-})"; llamada="P06SelfTest.Run(\"${caso#*-}\")" ;;
        P07-*) titulo="P07 Valdara (${caso#*-})"; llamada="P07SelfTest.Run(\"${caso#*-}\")" ;;
        primera-visita) titulo="Valdara primera visita"; llamada="ValdaraFirstVisitTest.Run($(ruta_cs "$carpeta/capturas"))" ;;
        *) titulo="Valdara S03–S07"; llamada="ValdaraJourneyTest.Run($(ruta_cs "$carpeta/capturas"))" ;;
    esac
    local tamano
    tamano=$(evl 'return UnityEngine.Screen.width+"x"+UnityEngine.Screen.height;' 15)
    if [[ $tamano != "${LUZ_W}x${LUZ_H}" ]]; then
        echo "La ventana cambió al entrar en Play ($tamano). Restablezco la resolución de la toma."
        evl "UnityEditor.PlayModeWindow.SetCustomRenderingResolution((uint)$LUZ_W,(uint)$LUZ_H,\"Luz viva\"); return \"ajustada\";" 20
        for intento in {1..8}; do
            sleep 1
            tamano=$(evl 'return UnityEngine.Screen.width+"x"+UnityEngine.Screen.height;' 15)
            [[ $tamano == "${LUZ_W}x${LUZ_H}" ]] && break
        done
    fi
    echo "Resolución de Play: $tamano"
    [[ $tamano == "${LUZ_W}x${LUZ_H}" ]] || return 1
    local preparar=""
    [[ $caso != S03* && $caso != primera-visita ]] || preparar="ElBosque.Core.GameSettings.SetShowObjective(true);"
    [[ $(evl "$preparar ElBosque.DevTools.$llamada; return \"en curso\";" 35) == "en curso" ]] || return 1
    informe=$(ruta_cs "$carpeta/informe.txt")
    while ((SECONDS < limite)); do
        estado=$(evl "if (!ElBosque.DevTools.SandboxSelfTest.Finished) return \"esperando\";
            System.IO.File.WriteAllText($informe, ElBosque.DevTools.SandboxSelfTest.Report);
            return \"terminada\";" 12)
        [[ $estado == terminada ]] && break
        [[ $estado == esperando && ! -s "$carpeta/errores.txt" ]] || return 1
        sleep 1
    done
    [[ -s "$carpeta/informe.txt" && $(head -1 "$carpeta/informe.txt") == "$titulo OK" ]] &&
        ! grep -q '^FALLO' "$carpeta/informe.txt"
}

# Preparación/cierre compartidos con el álbum de luz. La trampa restaura también ante errores o interrupciones.
caso_en_turno() (
    local caso=$1 carpeta=$2 escena=Valdara.unity limite resultado=0 salvado=0 observando=0
    local vigilante="" proceso=$BASHPID
    [[ $caso != P06-* ]] || escena=Sandbox.unity
    LUZ_W=1920; LUZ_H=1080
    if [[ $caso == *-720 ]]; then LUZ_W=1280; LUZ_H=720; fi
    espera_turno || return $?
    limite=$((SECONDS+240))
    cierra(){
        local codigo=$?
        trap - EXIT
        trap '' TERM INT HUP
        if [[ -n $vigilante ]]; then kill "$vigilante" 2>/dev/null; wait "$vigilante" 2>/dev/null; fi
        sal_play
        devuelve_vista
        devuelve_panel
        if ((salvado)); then restaura_partidas; fi
        devuelve_escenas
        if ((observando)); then deja_consola || codigo=1; fi
        [[ ! -s "$carpeta/errores.txt" ]] || codigo=1
        local fin
        fin=$(estado_editor)
        echo "Estado final: $fin"
        [[ $fin == "LIBRE|${TOMA_PREVIA}|limpia" ]] || codigo=1
        suelta_turno
        exit "$codigo"
    }
    trap cierra EXIT
    trap 'exit 130' TERM INT HUP
    # Igual que en el álbum compartido, el vigilante suelta el turno incluso si el arranque de Play se atasca.
    # Se destinan los últimos 50 s de la toma al cierre, y el proceso auxiliar muere con el turno.
    (
        sleep 250 & reloj=$!
        trap 'kill "$reloj" 2>/dev/null; exit 0' TERM
        wait "$reloj" && kill -TERM "$proceso" 2>/dev/null
    ) 9>&- >/dev/null 2>&1 &
    vigilante=$!
    : > "$carpeta/errores.txt"
    observa_consola || return 1
    observando=1
    abre_region "$escena" || return 1
    copia_partidas
    [[ -f "$TOMA_COPIA/.copiadas" ]] || return 1
    salvado=1
    prepara_panel
    fija_vista
    [[ $TOMA_VISTA == ok\|* ]] || return 1
    entra_play || return 1
    observa_consola || return 1
    prueba_play || resultado=1
    return "$resultado"
)

tiras(){
    local carpeta=$1 ancho=$2 alto=$3 nombre png
    local -a fotos
    for png in "$carpeta"/capturas/*.png; do
        [[ $(magick identify -ping -format '%wx%h' "$png") == "${ancho}x${alto}" ]] || return 1
    done
    for nombre in S05-despertar S06-pliegue S07-amanecer; do
        fotos=("$carpeta"/capturas/"$nombre"-*.png)
        (("${#fotos[@]}" >= 3)) || return 1
        magick montage "${fotos[@]}" -tile 4x -geometry '450x253+2+2' -background '#201c1b' "$carpeta/$nombre.jpg" || return 1
    done
}

espera_editor || exit $?
command -v unity >/dev/null && command -v magick >/dev/null || { echo "Falta unity o magick." >&2; exit 1; }
base="$raiz_fisica/Art/Valdara/jugabilidad/pruebas"
mkdir -p "$base" || exit 1
salida=$(mktemp -d "$base/recorrido-$(date +%Y%m%d-%H%M%S)-XXXX") || exit 1
echo "Evidencia: $salida"
personajes 2>&1 | tee "$salida/personajes.txt"
rc=${PIPESTATUS[0]}
((rc == 0)) || exit "$rc"
fallos=0
for caso in "${casos[@]}"; do
    carpeta="$salida/$caso"
    mkdir -p "$carpeta" || exit 1
    caso_en_turno "$caso" "$carpeta" 2>&1 | tee "$carpeta/turno.txt"
    rc=${PIPESTATUS[0]}
    if ((rc == 0)) && [[ $caso == S03* ]]; then
        if [[ $caso == *-720 ]]; then tiras "$carpeta" 1280 720 || rc=1
        else tiras "$carpeta" 1920 1080 || rc=1; fi
    fi
    case $rc in
        0) estado=OK ;;
        75) estado=PENDIENTE ;;
        *) estado=FALLO; fallos=1 ;;
    esac
    printf '%s\t%s\n' "$caso" "$estado" | tee -a "$salida/resultados.tsv"
    ((rc != 75)) || exit 75
done
exit "$fallos"
