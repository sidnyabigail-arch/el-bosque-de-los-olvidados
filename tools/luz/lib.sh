#!/usr/bin/env bash
# Parte común de tools/luz/*.sh (frente F0 del plan «Luz viva», docs/PLAN-LUZ-VIVA.md). No se ejecuta sola: la cargan
# album.sh, clip.sh y mide.sh con `source`.
#
# Una «toma» es un turno corto del Editor compartido, con todas las reglas de la sección 8 del plan dentro:
#   1. espera el cerrojo de tools/region/comun.sh (ElBosque/Library/region-unity.lock, el de turno_unity) y lo guarda en
#      el descriptor 9 de este proceso; los hijos no lo heredan, así que muere con él;
#   2. si el Editor está en Play y no lo arrancó esta toma, es el usuario: suelta el cerrojo y espera; con una escena
#      abierta con cambios sin guardar que no es la de la región, no la cierra;
#   3. copia las partidas (*.json) y las preferencias (prefs y la lista de claves) de ~/.config/unity3d/DefaultCompany/ElBosque;
#   4. abre la escena de la región (nunca guarda nada), fija la ventana Game a 1920×1080 sin sincronía vertical y entra en
#      Play;
#   5. pone el gancho de toma.cs (las tomas las hace el propio Editor, fotograma a fotograma) y lo sondea;
#   6. cierre, pase lo que pase: quita el gancho, sale de Play, devuelve la ventana Game como estaba, restaura las
#      partidas, borra desde el Editor las claves de PlayerPrefs nuevas y devuelve los valores cambiados, reabre las
#      escenas que había y suelta el cerrojo. Un vigilante mata la toma si el cierre se colgara.
# Cada toma dura LUZ_TOPE segundos como mucho (290 por defecto: el plan pide menos de 5 minutos).
#
# Variables: LUZ_TOPE (s por toma), LUZ_ESPERA (s de espera máxima del cerrojo, 5400), LUZ_W y LUZ_H (1920×1080),
# LUZ_ASIENTO (s tras llevar al gato, 3), LUZ_ASIENTO_FASE (s tras cambiar la fase, 1,2), LUZ_MUESTRAS (fotogramas
# medidos por toma, 150), LUZ_ALBUM (carpeta del álbum, Art/Luz/album), ELBOSQUE_TMP (carpeta de trabajo, la de comun.sh).

LUZ_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# La CLI de unity solo encuentra el Editor por la ruta con la que se abrió (-projectpath, /home/… aunque el disco sea
# /mnt/…). Se toma esa ruta si apunta a este mismo repositorio.
_luz_ruta_editor(){
  local pid
  for pid in $(pgrep -x Unity 2>/dev/null); do
    tr '\0' '\n' < "/proc/$pid/cmdline" 2>/dev/null | awk 'p { print; exit } $0 == "-projectpath" { p = 1 }'
  done | head -1
}
_luz_fisica=$(cd "$LUZ_DIR/../.." && pwd -P)
_luz_pe=$(_luz_ruta_editor)
if [ -n "$_luz_pe" ] && [ "$(cd "$_luz_pe/.." 2>/dev/null && pwd -P)" = "$_luz_fisica" ]; then
  _luz_raiz=$(cd "$_luz_pe/.." && pwd)
else
  _luz_raiz=$(cd "$LUZ_DIR/../.." && pwd)
fi
# shellcheck disable=SC1091
source "$_luz_raiz/tools/region/comun.sh"

REGIONES="valdara jardin sumergida corazon pantano subbosque cumbres"
ALBUM=${LUZ_ALBUM:-$RAIZ/Art/Luz/album}
PARTIDAS="$HOME/.config/unity3d/DefaultCompany/ElBosque"
LUZ_TMP="$TMP/luz"
mkdir -p "$LUZ_TMP"
LUZ_TOPE=${LUZ_TOPE:-290}
LUZ_ESPERA=${LUZ_ESPERA:-5400}
LUZ_W=${LUZ_W:-1920}; LUZ_H=${LUZ_H:-1080}
LUZ_ASIENTO=${LUZ_ASIENTO:-3}
LUZ_ASIENTO_FASE=${LUZ_ASIENTO_FASE:-1.2}
LUZ_MUESTRAS=${LUZ_MUESTRAS:-150}

luz_log(){ echo "$(date +%H:%M:%S) $*" >&2; }

# ev y la CLI sin pasar el cerrojo (descriptor 9) a los procesos hijos.
evl(){ ev "$@" 9>&-; }
ucmd(){ ( cd "$PROYECTO" && timeout "${UCMD_T:-120}" unity command "$@" 2>&1 | grep -v "claude-code-hint" ) 9>&-; }
evf(){ ( cd "$PROYECTO" && timeout "$(( ${2:-60} + 10 ))" unity command script eval --timeout "${2:-60}" --file "$1" 2>&1 \
         | grep -v "claude-code-hint" | grep -vE "^\s+at " | tail -1 ) 9>&-; }
editor_abierto(){ pgrep -x Unity >/dev/null 2>&1; }

# ---------- Regiones y puntos ----------

region_valida(){ [[ " $REGIONES " == *" $1 "* ]] || { echo "Región desconocida «$1». Regiones: $REGIONES" >&2; return 1; }; }

escena_region(){
  case "$1" in
    valdara) echo "Valdara.unity" ;;
    *) sed -n 's/^REGION_ESCENA="\(.*\)"$/\1/p' "$RAIZ/tools/region/regiones/$1.env" 2>/dev/null | head -1 ;;
  esac
}

# Solo Valdara tiene fases del día (TimeOfDay). En las demás se captura la luz que tienen: fase «unica».
fases_region(){ [ "$1" = valdara ] && echo "tarde,noche,amanecer" || echo "unica"; }

# Puntos de la región como «nombre|x|z|giro|altura|modo», en el orden del archivo. Con una lista (a,b,c), solo esos y
# en ese orden; avisa de los que no existen.
puntos_region(){
  local f="$LUZ_DIR/puntos/$1.tsv" lista=$2 p linea
  [ -f "$f" ] || { echo "No existe $f" >&2; return 1; }
  if [ -z "$lista" ]; then
    awk -F'\t' '!/^#/ && NF >= 6 && $1 != "nombre" { print $1"|"$2"|"$3"|"$4"|"$5"|"$6 }' "$f"
    return
  fi
  for p in ${lista//,/ }; do
    linea=$(awk -F'\t' -v n="$p" '!/^#/ && $1 == n { print $1"|"$2"|"$3"|"$4"|"$5"|"$6; exit }' "$f")
    [ -n "$linea" ] && echo "$linea" || echo "Punto «$p» no está en $f" >&2
  done
}

# ---------- Turno de Unity ----------

TOMA_MIA_PLAY=0
TOMA_PREVIA=""
TOMA_VISTA=""
TOMA_COPIA=""
TOMA_VIGILANTE=""

# Espera el cerrojo (el de turno_unity) en tramos de 60 s, hasta LUZ_ESPERA. Lo deja en el descriptor 9.
toma_turno(){
  local t=0
  exec 9>"$PROYECTO/Library/region-unity.lock" || return 1
  until flock -w 60 9; do
    t=$((t + 60))
    luz_log "  cerrojo de Unity ocupado: espero ($t s)"
    [ "$t" -ge "$LUZ_ESPERA" ] && { luz_log "  sigue ocupado tras $t s: no hago nada"; exec 9>&-; return 1; }
  done
}
suelta_turno(){ flock -u 9 2>/dev/null; exec 9>&- 2>/dev/null; }

# Estado del Editor: «PLAY», «COMPILA», «LIBRE|escena activa|limpia|sucia» o lo que conteste si no responde.
estado_editor(){
  evl 'if (UnityEditor.EditorApplication.isPlaying || UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode) return "PLAY";
    if (UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isUpdating) return "COMPILA";
    bool sucia = false; for (int i = 0; i < UnityEngine.SceneManagement.SceneManager.sceneCount; i++) sucia |= UnityEngine.SceneManagement.SceneManager.GetSceneAt(i).isDirty;
    return "LIBRE|" + UnityEngine.SceneManagement.SceneManager.GetActiveScene().path + "|" + (sucia ? "sucia" : "limpia");' 30
}

# Partidas y preferencias: copia antes de Play.
copia_partidas(){
  TOMA_COPIA="$LUZ_TMP/partidas_$$"
  rm -f "$TOMA_COPIA"/*.json "$TOMA_COPIA/prefs" 2>/dev/null
  mkdir -p "$TOMA_COPIA"
  # Que el archivo prefs tenga lo que el Editor guarda en memoria antes de copiarlo.
  evl 'UnityEngine.PlayerPrefs.Save(); return "ok";' 30 >/dev/null
  cp -p "$PARTIDAS"/*.json "$TOMA_COPIA"/ 2>/dev/null
  cp -p "$PARTIDAS/prefs" "$TOMA_COPIA/prefs" 2>/dev/null
  touch "$TOMA_COPIA/.copiadas"
}

# Las claves del archivo prefs como «nombre<TAB>tipo<TAB>valor».
_prefs_tabla(){ sed -n 's/.*<pref name="\([^"]*\)" type="\([a-z]*\)">\(.*\)<\/pref>.*/\1\t\2\t\3/p' "$1" 2>/dev/null | sort; }

# Restaura después de salir de Play: partidas en disco; PlayerPrefs desde el Editor (con el Editor abierto, escribir el
# archivo no sirve: lo vuelve a escribir con lo que tiene en memoria). Las claves internas de Unity (sesiones) no se tocan.
restaura_partidas(){
  [ -f "$TOMA_COPIA/.copiadas" ] || return 0
  local f nuevas="" cambiadas="" code="" n t v
  for f in "$PARTIDAS"/*.json; do
    [ -f "$f" ] || continue
    [ -f "$TOMA_COPIA/$(basename "$f")" ] || { mkdir -p "$TOMA_COPIA/nuevas"; mv "$f" "$TOMA_COPIA/nuevas/"; nuevas="$nuevas $(basename "$f")"; }
  done
  cp -p "$TOMA_COPIA"/*.json "$PARTIDAS"/ 2>/dev/null
  # Fuerza al Editor a volcar lo que tenga en memoria antes de comparar.
  evl 'UnityEngine.PlayerPrefs.Save(); return "ok";' 30 >/dev/null
  while IFS=$'\t' read -r n t v; do
    case "$n" in unity.*|unity_connect.*) continue ;; esac
    local antes
    antes=$(_prefs_tabla "$TOMA_COPIA/prefs" | awk -F'\t' -v k="$n" '$1 == k { print $2"\t"$3; exit }')
    if [ -z "$antes" ]; then
      code="$code UnityEngine.PlayerPrefs.DeleteKey(\"$n\");"; nuevas="$nuevas $n"
    elif [ "$antes" != "$t"$'\t'"$v" ]; then
      local ta=${antes%%$'\t'*} va=${antes#*$'\t'}
      case "$ta" in
        int) code="$code UnityEngine.PlayerPrefs.SetInt(\"$n\", $va);" ;;
        float) code="$code UnityEngine.PlayerPrefs.SetFloat(\"$n\", ${va}f);" ;;
        string) code="$code UnityEngine.PlayerPrefs.SetString(\"$n\", System.Text.Encoding.UTF8.GetString(System.Convert.FromBase64String(\"$va\")));" ;;
      esac
      cambiadas="$cambiadas $n"
    fi
  done < <(_prefs_tabla "$PARTIDAS/prefs")
  # Las que había y ya no están.
  while IFS=$'\t' read -r n t v; do
    case "$n" in unity.*|unity_connect.*) continue ;; esac
    _prefs_tabla "$PARTIDAS/prefs" | awk -F'\t' -v k="$n" '$1 == k { f = 1 } END { exit !f }' && continue
    case "$t" in
      int) code="$code UnityEngine.PlayerPrefs.SetInt(\"$n\", $v);" ;;
      float) code="$code UnityEngine.PlayerPrefs.SetFloat(\"$n\", ${v}f);" ;;
      string) code="$code UnityEngine.PlayerPrefs.SetString(\"$n\", System.Text.Encoding.UTF8.GetString(System.Convert.FromBase64String(\"$v\")));" ;;
    esac
    cambiadas="$cambiadas $n"
  done < <(_prefs_tabla "$TOMA_COPIA/prefs")
  [ -n "$code" ] && evl "$code UnityEngine.PlayerPrefs.Save(); return \"ok\";" 30 >/dev/null
  luz_log "  partidas restauradas ($(ls "$TOMA_COPIA"/*.json 2>/dev/null | wc -l) json); nuevas fuera:${nuevas:- ninguna}; claves devueltas:${cambiadas:- ninguna}"
  rm -f "$TOMA_COPIA/.copiadas"
}

# Ventana Game a LUZ_W×LUZ_H y sin sincronía vertical; guarda lo que había para devolverlo. Imprime «ok|ancho×alto».
fija_vista(){
  local r
  r=$(evl "var asm = typeof(UnityEditor.EditorWindow).Assembly; var flags = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic;
    var tPmv = asm.GetType(\"UnityEditor.PlayModeView\"); var tGv = asm.GetType(\"UnityEditor.GameView\");
    UnityEditor.EditorWindow w = null; var m = tPmv == null ? null : tPmv.GetMethod(\"GetMainPlayModeView\", flags); if (m != null) w = m.Invoke(null, null) as UnityEditor.EditorWindow;
    if (w == null || w.GetType() != tGv) { var ws = UnityEngine.Resources.FindObjectsOfTypeAll(tGv); if (ws.Length > 0) w = (UnityEditor.EditorWindow)ws[0]; }
    if (w == null) return \"SIN VENTANA GAME\";
    var pIdx = tGv.GetProperty(\"selectedSizeIndex\", flags); var pV = tGv.GetProperty(\"vSyncEnabled\", flags);
    int idx = (int)pIdx.GetValue(w); bool v = pV != null && (bool)pV.GetValue(w);
    UnityEditor.PlayModeWindow.SetCustomRenderingResolution((uint)$LUZ_W, (uint)$LUZ_H, \"Luz viva\");
    if (pV != null) pV.SetValue(w, false);
    uint a, b; UnityEditor.PlayModeWindow.GetRenderingResolution(out a, out b);
    System.AppDomain.CurrentDomain.SetData(\"luzVistaPrevia\", idx + \"|\" + v);
    return \"ok|\" + idx + \"|\" + v + \"|\" + a + \"x\" + b;" 30)
  TOMA_VISTA=$r
  echo "$r"
}

devuelve_vista(){
  [[ "$TOMA_VISTA" == ok\|* ]] || return 0
  local idx v
  IFS='|' read -r _ idx v _ <<< "$TOMA_VISTA"
  v=$(echo "$v" | tr 'A-Z' 'a-z')
  evl "var asm = typeof(UnityEditor.EditorWindow).Assembly; var flags = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic;
    var tPmv = asm.GetType(\"UnityEditor.PlayModeView\"); var tGv = asm.GetType(\"UnityEditor.GameView\");
    UnityEditor.EditorWindow w = null; var m = tPmv == null ? null : tPmv.GetMethod(\"GetMainPlayModeView\", flags); if (m != null) w = m.Invoke(null, null) as UnityEditor.EditorWindow;
    if (w == null || w.GetType() != tGv) { var ws = UnityEngine.Resources.FindObjectsOfTypeAll(tGv); if (ws.Length > 0) w = (UnityEditor.EditorWindow)ws[0]; }
    if (w == null) return \"sin ventana\";
    tGv.GetProperty(\"selectedSizeIndex\", flags).SetValue(w, $idx); var pV = tGv.GetProperty(\"vSyncEnabled\", flags); if (pV != null) pV.SetValue(w, $v);
    w.Repaint(); return \"ventana Game devuelta\";" 30 >/dev/null
  TOMA_VISTA=""
}

entra_play(){
  UCMD_T=60 ucmd editor set_auto_tick --enabled true >/dev/null
  UCMD_T=120 ucmd editor.playmode start >/dev/null
  TOMA_MIA_PLAY=1
  local i r
  for i in $(seq 1 90); do
    sleep 1
    r=$(evl 'return UnityEditor.EditorApplication.isPlaying && UnityEngine.Time.frameCount > 60 && UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>() != null ? "ready" : "wait";' 30)
    [ "$r" = ready ] && return 0
  done
  luz_log "  Play no arrancó a tiempo: $r"
  return 1
}

sal_play(){
  [ "$TOMA_MIA_PLAY" = 1 ] || return 0
  local i
  if [ "$(evl 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30)" = True ]; then
    UCMD_T=120 ucmd editor.playmode stop >/dev/null
    for i in $(seq 1 30); do sleep 1; [ "$(evl 'return UnityEditor.EditorApplication.isPlaying.ToString();' 30)" = False ] && break; done
  fi
  TOMA_MIA_PLAY=0
}

quita_gancho(){
  evl 'var d = System.AppDomain.CurrentDomain; var cb = d.GetData("luzTomaCb") as UnityEngine.Events.UnityAction; if (cb != null) UnityEngine.Application.onBeforeRender -= cb;
    var c = d.GetData("luzTomaCarga") as System.AssemblyLoadEventHandler; if (c != null) d.AssemblyLoad -= c;
    d.SetData("luzTomaCb", null); d.SetData("luzTomaCarga", null); UnityEngine.Time.captureDeltaTime = 0f; return "ok";' 30 >/dev/null
}

# Abre la escena de la región si no es la activa. Guarda las escenas que había para devolverlas. No guarda nada.
abre_region(){
  local escena="Assets/_Project/Scenes/$1" r
  r=$(evl "var d = System.AppDomain.CurrentDomain; var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
    if (s.path == \"$escena\") { d.SetData(\"luzEscenas\", null); return \"ok\"; }
    for (int i = 0; i < UnityEngine.SceneManagement.SceneManager.sceneCount; i++) { var e = UnityEngine.SceneManagement.SceneManager.GetSceneAt(i); if (e.isDirty) return \"SUCIA \" + e.path; if (string.IsNullOrEmpty(e.path)) return \"SIN TITULO: hay una escena sin guardar en disco\"; }
    d.SetData(\"luzEscenas\", UnityEditor.SceneManagement.EditorSceneManager.GetSceneManagerSetup());
    UnityEditor.SceneManagement.EditorSceneManager.OpenScene(\"$escena\", UnityEditor.SceneManagement.OpenSceneMode.Single);
    return UnityEngine.SceneManagement.SceneManager.GetActiveScene().path == \"$escena\" ? \"ok\" : \"no se abrió\";" 180)
  [ "$r" = ok ] || { luz_log "  no abro $escena: $r"; return 1; }
}

# Las escenas que había. Si entrar en Play recargó el dominio, el montaje guardado en AppDomain se perdió: entonces vuelve
# a abrir la escena activa que había (TOMA_PREVIA).
devuelve_escenas(){
  local r
  r=$(evl "var d = System.AppDomain.CurrentDomain; var setup = d.GetData(\"luzEscenas\") as UnityEditor.SceneManagement.SceneSetup[];
    d.SetData(\"luzEscenas\", null);
    if (setup != null && setup.Length > 0) { UnityEditor.SceneManagement.EditorSceneManager.RestoreSceneManagerSetup(setup); return \"devueltas\"; }
    string previa = \"$TOMA_PREVIA\";
    if (previa == \"\" || UnityEngine.SceneManagement.SceneManager.GetActiveScene().path == previa) return \"igual\";
    UnityEditor.SceneManagement.EditorSceneManager.OpenScene(previa, UnityEditor.SceneManagement.OpenSceneMode.Single); return \"reabierta\";" 180)
  luz_log "  escenas: $r"
}

# Cierre de una toma. Se llama siempre (también desde las trampas de señales).
cierra_toma(){
  trap - TERM INT HUP
  luz_log "  cierre de la toma"
  quita_gancho
  sal_play
  devuelve_vista
  restaura_partidas
  devuelve_escenas
  local fin
  fin=$(evl 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return s.path + (s.isDirty ? " (CON CAMBIOS)" : "") + " · Play " + UnityEditor.EditorApplication.isPlaying;' 30)
  luz_log "  Editor al soltar: $fin (antes: ${TOMA_PREVIA:-?})"
  [ -n "$TOMA_VIGILANTE" ] && kill "$TOMA_VIGILANTE" 2>/dev/null
  TOMA_VIGILANTE=""
  suelta_turno
}

# toma <región> <archivo de tomas> <carpeta de capturas> <muestras> <captura 0|1> <clip_seg> <clip_n>
# Una toma completa. Tomas, una por línea: punto|x|z|giro|altura|modo|fase|archivo (x = «-»: sin mover al gato). Las que
# no caben en el tiempo de la toma no se hacen: <carpeta>/resultados.tsv dice cuáles se hicieron. Si el guion define la
# función luz_pasos (mide.sh), la toma la llama ya en Play en vez de poner todas las tomas de una vez.
# Devuelve 0 si se hizo algo, 1 si no se pudo, 3 si hay que repetir (Play del usuario o escena sin guardar).
toma(){
  local region=$1 lista=$2 salida=$3 muestras=$4 captura=$5 clipseg=$6 clipn=$7
  local escena
  escena=$(escena_region "$region")
  editor_abierto || { luz_log "Unity está cerrado: no lo abro (regla del plan). Vuelve a intentarlo con el Editor abierto."; return 1; }
  toma_turno || return 1
  local inicio
  inicio=$(date +%s)
  local yo=$BASHPID
  # Vigilante: si la toma se pasa, TERM (la trampa hace el cierre); si el cierre se cuelga, -9 (el cerrojo muere con él).
  ( sleep $((LUZ_TOPE + 30)); kill -TERM "$yo" 2>/dev/null; sleep 150; kill -9 "$yo" 2>/dev/null ) 9>&- >/dev/null 2>&1 &
  TOMA_VIGILANTE=$!
  local estado
  estado=$(estado_editor)
  case "$estado" in
    LIBRE*) ;;
    PLAY) luz_log "  Unity está en Play y no lo arranqué yo: es el usuario. Espero."; kill "$TOMA_VIGILANTE" 2>/dev/null; suelta_turno; return 3 ;;
    COMPILA) luz_log "  Unity está compilando: espero."; kill "$TOMA_VIGILANTE" 2>/dev/null; suelta_turno; return 3 ;;
    *) luz_log "  Unity no responde: $estado"; kill "$TOMA_VIGILANTE" 2>/dev/null; suelta_turno; return 1 ;;
  esac
  TOMA_PREVIA=$(echo "$estado" | cut -d'|' -f2)
  luz_log "  turno tomado; escena abierta: $TOMA_PREVIA ($(echo "$estado" | cut -d'|' -f3))"
  trap 'cierra_toma; exit 1' TERM INT HUP
  if ! abre_region "$escena"; then cierra_toma; return 3; fi
  copia_partidas
  local vista
  vista=$(fija_vista)
  luz_log "  ventana Game: $vista"
  if ! entra_play; then cierra_toma; return 1; fi

  local hecho=0
  if declare -F luz_pasos >/dev/null; then
    luz_pasos "$region" "$lista" "$salida" "$inicio" && hecho=1
  else
    local queda=$(( LUZ_TOPE - ($(date +%s) - inicio) - 75 ))
    [ "$queda" -lt 30 ] && queda=30
    pon_gancho "$lista" "$salida" "$muestras" "$captura" "$clipseg" "$clipn" "$queda" && espera_gancho $(( queda + 40 )) && hecho=1
  fi
  luz_log "  consola: $(UCMD_T=60 ucmd console get --tail 40 --level error | grep -oE '"consoleErrors":[0-9]*|"message":"[^"]{0,140}' | sort | uniq -c | head -4 | tr '\n' ' ')"
  cierra_toma
  trap - TERM INT HUP
  luz_log "  toma de $(( $(date +%s) - inicio )) s"
  [ "$hecho" = 1 ] && return 0 || return 1
}

# Pone el gancho de toma.cs con las tomas del archivo. Las que no caben en <límite> s quedan sin hacer (resultados.tsv dice cuáles).
pon_gancho(){
  local lista=$1 salida=$2 muestras=$3 captura=$4 clipseg=$5 clipn=$6 limite=$7
  local tomas codigo r
  tomas=$(paste -sd';' "$lista")
  mkdir -p "$salida"
  rm -f "$salida/resultados.tsv"
  codigo="$LUZ_TMP/toma_$$.cs"
  sed -e "s#@@SALIDA@@#$salida#" -e "s#@@TOMAS@@#$tomas#" -e "s#@@ASIENTO@@#$LUZ_ASIENTO#" -e "s#@@ASIENTO_FASE@@#$LUZ_ASIENTO_FASE#" \
      -e "s#@@LIMITE@@#$limite#" -e "s#@@MUESTRAS@@#$muestras#" -e "s#@@CAPTURA@@#$captura#" -e "s#@@CLIP_SEG@@#$clipseg#" \
      -e "s#@@CLIP_N@@#$clipn#" "$LUZ_DIR/toma.cs" > "$codigo"
  r=$(evf "$codigo" 90)
  luz_log "  $r"
  [[ "$r" == "toma puesta"* ]]
}

# Sondea el gancho cada 3 s hasta que acaba o pasan <segundos>. Cada sondeo marca su fotograma para que no cuente.
espera_gancho(){
  local hasta=$(( $(date +%s) + $1 )) e="" previo=""
  while [ "$(date +%s)" -lt "$hasta" ]; do
    sleep 3
    e=$(evl 'var d = System.AppDomain.CurrentDomain; d.SetData("luzSondeo", (d.GetData("luzSondeo") is int n ? n : 0) + 1); return (string)d.GetData("luzEstado") ?? "-";' 30)
    [ "$e" != "$previo" ] && luz_log "    $e"
    previo=$e
    case "$e" in fin*|corte*) return 0 ;; error*) return 1 ;; esac
  done
  luz_log "  el gancho no terminó a tiempo ($e)"
  return 1
}

# Cabecera de resultados.tsv / tiempos.
COLUMNAS="archivo	punto	fase	modo	mediana_ms	p95_ms	max_ms	validos	descartados	llamadas	triangulos	setpass	resolucion	gato	t_s	nota"
