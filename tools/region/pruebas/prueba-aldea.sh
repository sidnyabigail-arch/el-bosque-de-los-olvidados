#!/usr/bin/env bash
# Una escena inicial, una sesión de Play y una sola restauración de la escena original.
# Cada tramo termina cargando su guardado en FloodedJourneyTest. La tanda sigue sobre esa partida.
set -o pipefail
uso(){
    echo "Uso: $0 [--validar] [tanda] [planos | refugio archivo | reloj archivo | barquero archivo | cumbres archivo]" >&2
    exit 2
}
solo_validar=0; tanda=0
if [[ ${1:-} == --validar ]]; then solo_validar=1; shift; fi
if [[ ${1:-} == tanda ]]; then tanda=1; shift; fi
aqui=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P) || exit 2
repo=${ALDEA_REPO:-$(cd "$aqui/../../.." && pwd -P)}
base="$repo/Art/AldeaSumergida/expedicion"
orden=(planos reloj barquero cumbres)
modo=${1:-planos}
case "$modo" in
    planos) (( $# <= 1 )) || uso; inicio=0; origen="$base/revision/campana-llegada-al-muelle.json" ;;
    refugio) inicio=0; orden[0]=refugio ;;
    reloj) inicio=1 ;;
    barquero) inicio=2 ;;
    cumbres) inicio=3 ;;
    *) uso ;;
esac
if [[ $modo != planos ]]; then
    [[ $# == 2 && -n $2 && -f $2 ]] || uso
    origen=$(realpath -e -- "$2") || exit 2
fi
valida_partida(){ python3 "$aqui/continuidad-aldea.py" "$@"; }
valida_partida "$modo" "$origen" || exit 2
((solo_validar)) && exit 0
tramos=("$modo")
if ((tanda)); then tramos=("${orden[@]:inicio}"); fi
toma=${ALDEA_TOMA:-play-$(date +%H%M%S)-$$}
[[ $toma =~ ^[a-zA-Z0-9_-]+$ ]] || uso
raiz="$base/revision-$(date +%F)/$toma"
for caso in "${tramos[@]}"; do
    [[ ! -e $raiz/$caso ]] || { echo "Ya existe $raiz/$caso. Elige otra ALDEA_TOMA." >&2; exit 2; }
done
# La copia privada de partidas y preferencias nunca entra en el repositorio.
sesion=$(mktemp -d /tmp/elbosque-aldea-XXXXXXXX) || exit 1
export ELBOSQUE_TMP="$sesion"
source "$repo/tools/luz/lib.sh" || exit 2
editor_abierto || { echo "El Editor de este proyecto está cerrado." >&2; exit 75; }
export UNITY_PROJECT_PATH="$PROYECTO"
LUZ_TMP="$sesion"
ranura="c07_${sesion##*/}_$$.json"
clave="prueba_aldea_$$"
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
        constancia "Prueba de $modo de C07 desde $origen → $carpeta"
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
    # Nunca se utiliza el guardado de un tramo posterior para certificar uno anterior.
    local i etapa siguiente detalle
    for i in "${!turnos[@]}"; do
        turno=${turnos[i]}; etapa=${tramos[i]}; siguiente=${orden[inicio+i+1]:-}
        if [[ -n $siguiente ]]; then
            if detalle=$(valida_partida "$siguiente" "${turno%/*}/ultima-partida.json" 2>&1); then
                constancia "Continuidad $etapa → $siguiente OK. $detalle" || estado=1
            else
                constancia "FALLO de continuidad $etapa → $siguiente. $detalle"; estado=1
            fi
        fi
    done
    para_todos "Resultado del turno: $estado" || estado=1
    exit "$estado"
}
trap cierra EXIT
trap 'exit 130' TERM INT HUP
abre_tramo || exit 1
[[ $(evl 'var t=typeof(ElBosque.Mission.FloodedVillage);
    var f=System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance;
    var test=typeof(ElBosque.DevTools.FloodedJourneyTest);
    return t.GetMethod("BindBasinStep",f)!=null && t.GetMethod("BindRefugePages",f)!=null &&
        t.GetMethod("SaveReading",f)!=null && test.GetMethod("ReloadCheckpoint",f)!=null ? "listo" : "pendiente";' 25) == listo ]] ||
    { echo "El Editor aún no ha cargado las interacciones y los autoguardados de C07." >&2; exit 1; }
abre_region AldeaSumergida.unity || exit 1
huellas "$PARTIDAS" > "$sesion/antes" || exit 1
copia_partidas
[[ -f $TOMA_COPIA/.copiadas && ! -e $PARTIDAS/$ranura ]] && huellas "$TOMA_COPIA" > "$sesion/copia" &&
    cmp -s "$sesion/antes" "$sesion/copia" || { echo "Copia incompleta o ranura ocupada. No se entró en Play." >&2; exit 1; }
respaldo=1
cp -- "$origen" "$PARTIDAS/$ranura" && cmp -s "$origen" "$PARTIDAS/$ranura" &&
    valida_partida "$modo" "$PARTIDAS/$ranura" || exit 1
prepara_panel
fija_vista
[[ $TOMA_VISTA == ok\|* ]] || { echo "Sin ventana Game ($TOMA_VISTA)." >&2; exit 1; }
entra_play || exit 1

# Redirigir la campaña y la muestra antes de cargar y en cada sceneLoaded, también al recargar al pie de la escala.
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
    return save.Load() ? \"cargando\" : \"copia no cargada\";" 45)
[[ $r == cargando ]] || { echo "$r" >&2; exit 1; }

espera_llegada(){
    local previo r
    case "$modo" in
        refugio) previo='h("sumergida_bomba_reparada") && h("sumergida_refugio_anclado") && !h("sumergida.registro_evacuacion")' ;;
        planos) previo='!h("sumergida.plano_archivo") && !h("sumergida.plano_actual")' ;;
        reloj) previo='h("sumergida_pieza_de_ancla") && h("sumergida_bomba_reparada") && h("sumergida_refugio_anclado") && h("sumergida.registro_evacuacion") && !h("sumergida_retencion")' ;;
        barquero) previo='h("sumergida_retencion") && !h("sumergida_barquero_encontrado")' ;;
        cumbres) previo='h("sumergida_barquero_libre") && h("sumergida_llave_del_camino") && h("sumergida_ruta_cotejada")' ;;
    esac
    for intento in {1..30}; do
        r=$(evl "if(!UnityEditor.EditorApplication.isPlaying) return \"fuera\";
            if((string)System.AppDomain.CurrentDomain.GetData(\"${clave}_carga\")!=\"AldeaSumergida\") return \"esperando\";
            var save=UnityEngine.Object.FindAnyObjectByType<ElBosque.Core.SaveSystem>();
            var cat=UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
            var view=UnityEngine.Object.FindAnyObjectByType<ElBosque.Cameras.CameraDirector>();
            if(!save||!cat||cat.IsLocked||!view||!view.IsCameraSafe||!cat.GetComponent<ElBosque.Player.PlayerInputReader>().IsGameplay) return \"esperando\";
            if(System.IO.Path.GetFileName(save.FilePath)!=\"$ranura\") return \"ranura incorrecta\";
            if(save.SavePending||UnityEngine.Object.FindAnyObjectByType<ElBosque.DevTools.FloodedJourneyTest>()) return \"esperando\";
            System.AppDomain.CurrentDomain.SetData(\"${clave}_ruta\",$(ruta_cs "$errores"));
            var q=UnityEngine.Object.FindAnyObjectByType<ElBosque.Mission.FloodedVillage>();
            System.Func<string,bool> h=ElBosque.Mission.FloodedVillage.H;
            if(!q||!q.InCampaign||!($previo)) return \"partida incorrecta\";
            return \"disponible\";" 20)
        [[ $r == esperando ]] || break
        sleep 1
    done
    [[ $r == disponible ]] || { echo "No se pudo validar el inicio de $modo ($r)." >&2; return 1; }
}
corre_tramo(){
    local limite r informe n
    [[ $(evl "ElBosque.DevTools.FloodedJourneyTest.Run($(ruta_cs "$carpeta"),\"$modo\"); return \"en curso\";" 35) == "en curso" ]] || return 1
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
    [[ $(head -1 "$informe") == "Aldea Sumergida · $modo OK" && ! -s $errores ]] || return 1
    ! rg -q '^FALLO' "$informe" || return 1
    case "$modo" in
        planos|refugio)
            rg -qxF 'OK    Autoguardado y carga · Registro de evacuación del manantial' "$informe" &&
                rg -qxF 'OK    Control recuperado al cargar · Registro de evacuación del manantial' "$informe" &&
                rg -qF 'Bomba, ancla y documento sobreviven al guardado' "$informe" &&
                [[ -s $carpeta/sumergida.registro_evacuacion.png ]] || return 1
            [[ $modo == refugio ]] && return 0
            # Cada carta se cierra una vez antes del error y otra después, antes de acertar.
            awk '
                $0 == "OK    Registro archivado · sumergida.plano_archivo" { archivo++ }
                $0 == "OK    Registro archivado · sumergida.plano_actual" { actual++ }
                $0 == "OK    Equivocarse de plano permite otra lectura" {
                    if (++errores != 1 || archivo != 1 || actual != 1) fallo = 1
                }
                $0 == "OK    Acción visible · Marcar la pasarela con puntales" {
                    if (++sellos != 1 || errores != 1 || archivo != 2 || actual != 2) fallo = 1
                }
                $0 == "OK    Las marcas del recinto permiten reconocer la pasarela del presente" {
                    if (++aciertos != 1 || sellos != 1) fallo = 1
                }
                END { exit (fallo || archivo != 2 || actual != 2 || aciertos != 1) }
            ' "$informe" || { echo "Falta acreditar las relecturas y el acierto único del atril." >&2; return 1; }
            rg -qF 'La carga al pie de la escala conserva el acceso a la pieza' "$informe" &&
                [[ -s $carpeta/cajon-estanco.png ]] || return 1 ;;
        reloj)
            rg -qF 'La entrada frontal conduce al taller TER' "$informe" &&
                rg -qF 'El costado desemboca en la pasarela exterior' "$informe" &&
                rg -qF 'Ambos accesos quedan abiertos desde sus propias plataformas' "$informe" &&
                rg -qF 'Tras cargar, el selector conserva la fecha sin marcarla como leída' "$informe" &&
                rg -qxF 'OK    Autoguardado y carga · Las tres fechas del relojero' "$informe" &&
                rg -qxF 'OK    Control recuperado al cargar · Las tres fechas del relojero' "$informe" &&
                rg -qF 'Prueba única de retención al cargar' "$informe" || return 1
            for n in 1 2 3; do [[ -s "$carpeta/escritorio-TER-$n.png" ]] || return 1; done ;;
        barquero)
            rg -qF 'Desde el taller se vuelve a la terraza del relojero' "$informe" &&
                [[ $(rg -cF 'El pulso libera un único nudo desde lo alto' "$informe") == 3 ]] &&
                rg -qF 'Se puede volver al refugio sin aceptar la llave' "$informe" &&
                rg -qF 'La llave persiste y el guardián no repite la entrega' "$informe" &&
                rg -qF 'El agarre inferior deja libre la placa en el rellano' "$informe" &&
                rg -qF 'La carga conserva el ascenso y la placa sobre el embarcadero' "$informe" &&
                rg -qF 'La carta y la placa permiten cotejar tras volver al refugio' "$informe" &&
                rg -qF 'Autoguardado y carga · Rumbo a las Cumbres del Eco' "$informe" &&
                rg -qF 'El camino de las Cumbres se prepara con una sola prueba' "$informe" &&
                [[ -s $carpeta/placa-del-camino.png && -s $carpeta/sumergida.carta_de_nara.png ]] || return 1 ;;
        cumbres)
            rg -qF 'La llegada de campaña desembarca al pie de la Torre' "$informe" &&
                rg -qF 'Guardar y cargar · Primera llegada a las Cumbres del Eco' "$informe" &&
                rg -qF 'La carga en Cumbres conserva la llave y la ruta cotejada' "$informe" &&
                [[ -s $carpeta/salida-durante-la-partida.png ]] || return 1 ;;
    esac
}

for i in "${!tramos[@]}"; do
    modo=${tramos[i]}
    if ((i)); then
        origen="$carpeta/ultima-partida.json"
        valida_partida "$modo" "$origen" && cmp -s "$origen" "$PARTIDAS/$ranura" || exit 1
        abre_tramo || exit 1
    fi
    # El tramo anterior terminó en Reload. Confirmar la ranura y el estado vivo,
    # sin una segunda carga, sin modificar hitos y sin salir de Play entre tramos.
    espera_llegada && corre_tramo || { constancia "FALLO al completar $modo"; exit 1; }
    cp -p "$PARTIDAS/$ranura" "$carpeta/ultima-partida.json" || exit 1
    if ! detalle=$(valida_partida "$modo" "$carpeta/ultima-partida.json" --salida 2>&1); then
        constancia "FALLO en la partida de salida de $modo. $detalle"
        exit 1
    fi
    constancia "Resultado de $modo: 0. $detalle" || exit 1
done
exit 0
