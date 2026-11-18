#!/usr/bin/env bash
# Uso: region.sh <región> [recompila] [construye] [captura] [comprueba]
# Pasos sobre la escena de una región en el Editor de Unity abierto, en el orden dado. No hace nada si el
# Editor está en Play (es el usuario jugando) o si hay otra escena abierta con cambios sin guardar.
#   recompila  pide a Unity que recompile los scripts y espera; imprime los errores de compilación si los hay.
#   construye  regenera la escena entera con el constructor y resume lo que dijo la consola.
#   captura    guarda las vistas de revisión (misma cámara que la pintura, y vista ISO).
#   comprueba  ejecuta la comprobación del plano de la región (REGION_COMPROBAR) e imprime su informe.
# Siempre «recompila» antes de «construye» después de tocar código: si no, Unity construye con el ensamblado viejo.
source "$(dirname "$0")/comun.sh"
carga_region "${1:?Uso: region.sh <región> [recompila] [construye] [captura]}"; shift
turno_unity
unity_libre || { echo "Unity no está libre (cerrado o en Play): no hago nada"; exit 1; }
cd "$PROYECTO"
for paso in "$@"; do
  case $paso in
    recompila)
      timeout 300 unity command script recompile >/dev/null 2>&1; sleep 12
      for i in $(seq 1 40); do [ "$(ev 'return (!UnityEditor.EditorApplication.isCompiling).ToString();' 30)" = "True" ] && break; sleep 3; done
      timeout 60 unity command console get --tail 30 --level error 2>&1 | grep -v claude-code-hint | grep -oE '"compilationFailed":[a-z]*|error CS[^"]{0,200}' | sort | uniq | head -8 ;;
    construye)
      timeout 60 unity command console clear >/dev/null 2>&1
      ev "if (UnityEditor.EditorApplication.isPlaying) return \"PLAY\"; var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); if (s.isDirty && !s.path.EndsWith(\"$REGION_ESCENA\")) return \"ESCENA SIN GUARDAR: \" + s.path; $REGION_CONSTRUIR return \"construido\";" 900
      timeout 60 unity command console get --tail 60 2>&1 | grep -v claude-code-hint | grep -oE '"message":"[^"]{0,600}' | cut -c12-560 | sort | uniq -c | sort -rn | head -14 ;;
    captura)
      abre_escena || exit 1
      ev "if (UnityEditor.EditorApplication.isPlaying) return \"PLAY\"; $REGION_CAPTURAR return \"capturado\";" 300 ;;
    comprobar)
      abre_escena || exit 1
      timeout 60 unity command console clear >/dev/null 2>&1
      ev "if (UnityEditor.EditorApplication.isPlaying) return \"PLAY\"; UnityEngine.Debug.Log($REGION_CHECK); return \"comprobado\";" 300 >/dev/null
      timeout 60 unity command console get --tail 12 2>&1 | grep -v claude-code-hint | grep -oE 'Plano del Pantano[^\"]*|  [^\"]+: (NO se alcanza|sin suelo libre|[0-9.]+ m)|Suelo alcanzable[^\"]*|Límites de agua[^\"]*' | tail -30 ;;
    camara)
      abre_escena || exit 1
      ev "if (UnityEditor.EditorApplication.isPlaying) return \"PLAY\"; return $REGION_CAMERA;" 300 ;;
    comprueba)
      abre_escena || exit 1
      [ -n "$REGION_COMPROBAR" ] || { echo "La región no define REGION_COMPROBAR"; exit 2; }
      ( cd "$PROYECTO" && timeout 300 unity command script eval --code "if (UnityEditor.EditorApplication.isPlaying) return \"PLAY\"; $REGION_COMPROBAR" 2>&1 | grep -v "claude-code-hint" | grep -vE "^\s+at " ) ;;
    *) echo "Paso desconocido: $paso" ;;
  esac
done
