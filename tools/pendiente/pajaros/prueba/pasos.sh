#!/usr/bin/env bash
# Pasos de una tanda de la prueba de los pájaros (los lanza corre.sh con su tope y su cierre). Cada paso deja su resultado en
# registro.txt; al primero que falla, para. No editar mientras corre una tanda: bash lo lee a trozos. Tandas:
#   inspecciona   sin Play: datos de la escena para colocar los pájaros (inspecciona.cs → datos/).
#   sendero       Play en Valdara: el gato anda el sendero del arco al puente A con el mando virtual (paseo.cs) y oido.cs apunta
#                 cada huida y cada sonido de pájaro. ETIQUETA distingue antes/después.
#   aldea         Play en Valdara: lo mismo por la aldea (desde el puente A, por la plaza, los huertos y vuelta).
#   noche         Play en Valdara: de noche, un grupo de pájaros que huye (sin reclamo) y ninguna frase de ambiente.
#   vistas        Play en Valdara: fotos desde la cámara de juego junto a cada grupo (vistas.cs).
#   aplica        sin Play: copia de Valdara.unity en ../respaldo/, ApplyValdaraBirds() y comprobación de lo guardado.
#   sonido        sin Play: instala ave_alarma (archivo, importación y banco) y ajusta aves_aleteo en el banco.
#   p04, p06, p07 autopruebas.
set -u
AQUI=/home/usuario/Projects/Game/tools/pendiente/pajaros/prueba
source "$AQUI/pajaros.sh" >/dev/null 2>&1
TANDA=$1
RAIZJ=/home/usuario/Projects/Game
A=$RAIZJ/ElBosque/Assets/_Project
ORIGINAL_MD5=09ba0d2bc20564e50d29bd79ca35dadb
apunta(){ nota "[$TANDA] $*"; }
falla(){ apunta "FALLA: $*"; exit 1; }

partidas_copia(){
  local m; m=$(md5sum "$PARTIDAS/valdara_guardado.json" | cut -d' ' -f1)
  [ "$m" = "$ORIGINAL_MD5" ] || { apunta "valdara_guardado.json no es el del usuario ($m)"; return 1; }
  guarda_partidas >/dev/null; touch "$COPIA/.tanda_$TANDA"
  apunta "partidas copiadas: ${m:0:8}… · claves antes: $(claves_antes)"
}
a_escena(){
  REGION_ESCENA=$1 abre_escena > "$ELBOSQUE_TMP/abre.txt" 2>&1 || { apunta "no abre $1: $(cat "$ELBOSQUE_TMP/abre.txt")"; return 1; }
  apunta "escena: $(ev 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return s.path + (s.isDirty ? " SIN GUARDAR" : "");' 30)"
}
prueba_play_inicio(){ # partidas, Valdara, Play, ventana, mando y fuera la bienvenida
  partidas_copia || falla "partidas"
  a_escena Valdara.unity || falla "Valdara"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"
  apunta "mando: $(pad_crea)"
  r=$(ev 'return UnityEngine.Time.timeScale.ToString("0.00");' 30)
  if [ "$r" = "0.00" ]; then apunta "EN PAUSA al empezar (timeScale 0): cierro el menú con Start"; pulsa Start 0.2; sleep 1; fi
  apunta "bienvenida: $(ev 'ElBosque.Core.GameState.TryConsume("bienvenida_valdara"); return "dada";' 30)"
}
# El sendero del arco al puente A (SenderoRoute de SandboxBuilder.Sendero.cs, al revés) y la aldea (del puente A por la plaza,
# el huerto de Brumo, la biblioteca, el molino y el huerto del noreste, y vuelta a la plaza).
RUTA_SENDERO="21.5,-140;21,-138;16,-133;9,-131;3,-126;2,-119;7,-114;14,-112;20,-107;21.5,-101;19.8,-96.3;18,-89.9;16.8,-84;13.8,-79;9.4,-78;3.4,-79;-0.5,-75.5;-2,-70.6;-1.8,-66.1;-3.5,-62.7;-3.5,-56.7;-1.5,-52.3;2.4,-49.8;3.9,-45.4;3.4,-39.4;0.4,-35.5"
# Aldea: del claro del arco a la plaza (por el banco del este), la casa comunal, el frutal, el huerto de Brumo (por la cancela) y
# vuelta a la plaza. Comprobada contra lo pisable con datos/ruta.py: 159 m sin tramos bloqueados.
RUTA_ALDEA=${RUTA_ALDEA:-"-3,-20;-1,-12;3,-11;7,-6;7,4;3,10;-9,13;-11,22;-10,28;-1.5,31;-10,28;-11,13;-10,3;-16,-1;-22,-1;-26,-3.5;-28.5,-4.6;-28.5,-6.6;-26,-4;-20,-6;-9,-9;-4,-16"}
# De noche: del recodo al sur del muro, junto a la bandada del muro, hasta el ramal del mojón.
RUTA_NOCHE="-2,-70.6;-1.8,-66.1;-3.5,-62.7;-3.5,-56.7;-1.5,-52.3"
# Vistas desde la cámara de juego: nombre, dónde se pone el gato y hacia dónde mira (a 5–7 m de la bandada, sin asustarla).
VISTAS="entrada,12.0,-129.5,38 orilla,16.8,-111.5,76 raices,17.6,-87.0,-102 muro,-1.6,-73.5,44 puente,2.6,-40.0,74 plaza,-1.5,-13.0,44 huerto,-24.0,-11.0,-59 frutal,-4.5,28.0,52"
recompila_pajaros(){
  ev 'UnityEditor.AssetDatabase.Refresh(); return "refresh";' 180 >/dev/null
  for i in $(seq 1 75); do sleep 2; r=$(ev 'return (UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isUpdating) ? "compila" : "listo " + (System.Type.GetType("ElBosque.EditorTools.SandboxBuilder, ElBosque.Editor").GetMethod("ApplyValdaraBirds") != null);' 60); case "$r" in listo*) echo "$r"; return 0;; esac; done
  echo "sigue compilando: $r"; return 1
}
# sumas de lo que no debe cambiar al aplicar: materiales, escenas, banco y modelos
sumas(){ ( cd "$A" && find Materials Scenes Audio/Resources Art/Models -type f \( -name '*.mat' -o -name '*.unity' -o -name '*.asset' -o -name '*.fbx' \) -print0 | sort -z | xargs -0 md5sum ) > "$1"; }
paseo_tanda(){ # paseo_tanda <nombre> <x0> <z0> <giro> <ruta> <segundos>
  local run=$1-${ETIQUETA:-x}-$(date +%H%M%S)
  prueba_play_inicio
  [ "${HORA:-tarde}" = tarde ] || { apunta "hora: $(hora "$HORA")"; sleep 3; }
  lleva "$2" "$3" "$4"; sleep 2.5
  apunta "cámara: $(modo_camara) · fase $(ev 'var s = ElBosque.Audio.AudioService.Instance; return s == null ? "sin servicio" : s.CurrentPhase + " · fondo " + s.CurrentAmbience;' 30)"
  apunta "$(oido "$run")"
  apunta "$(pasea "$5" "${CORRE:-false}")"
  apunta "paseo: $(espera_paseo "$6")"
  sleep "${QUIETO:-1}"
  apunta "$(oido_off)"
  apunta "$(paseo_off)"
  apunta "registro en $CAP/$run: $(wc -l < "$CAP/$run/huidas.txt" 2>/dev/null) líneas de huidas, $(wc -l < "$CAP/$run/sonidos.txt" 2>/dev/null) de sonidos"
  echo "$run" > "$AQUI/.ultima_$1"
  apunta "consola: $(errores | tr '\n' ' ')"
}
autoprueba(){ # autoprueba <P04|P06|P07> <escena> <segundos> [argumento]
  partidas_copia || falla "partidas"
  a_escena "$2" || falla "$2"
  entra_play || falla "no entra en Play"
  apunta "ventana Game: $(vista_juego)"
  sleep 2
  apunta "lanza: $(ev "ElBosque.DevTools.$1SelfTest.Run(${4:-}); return \"lanzada\";" 30)"
  local r
  for i in $(seq 1 $(( $3 / 4 ))); do sleep 4; r=$(ev 'return ElBosque.DevTools.SandboxSelfTest.Finished.ToString();' 20); [ "$r" = "True" ] && break; done
  ev "System.IO.File.WriteAllText(\"$AQUI/$1_informe.txt\", ElBosque.DevTools.SandboxSelfTest.Report); return \"ok\";" 30 >/dev/null
  apunta "$1 terminada: $r · $(head -c 400 "$AQUI/$1_informe.txt" | tr '\n' ' ')"
  apunta "consola: $(errores | tr '\n' ' ')"
}

case "$TANDA" in
inspecciona)
  apunta "consola al empezar: $(errores | tr '\n' ' ')"
  a_escena Valdara.unity || falla "Valdara"
  apunta "$(GUION_SEG=150 guion inspecciona.cs)"
  apunta "escena: $(ev 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return s.path + (s.isDirty ? " SIN GUARDAR" : "");' 30)"
  ;;
sendero) paseo_tanda sendero 21.6 -141.4 0 "$RUTA_SENDERO" 150 ;;
aldea) paseo_tanda aldea -3 -21 0 "$RUTA_ALDEA" 150 ;;
noche) HORA=noche QUIETO=${QUIETO:-35} paseo_tanda noche -0.5 -75.5 -20 "$RUTA_NOCHE" 60 ;;
instala)
  # Código (instalar.sh instalar), recompilación y sonidos en el banco (sonido.cs). Sin Play.
  apunta "consola al empezar: $(errores | tr '\n' ' ')"
  sumas "$DATOS/sumas_antes_instala.txt"
  if [ -f "$A/Editor/SandboxBuilder.Pajaros.cs" ]; then apunta "ya instalado: no copio código"
  else out=$(ELBOSQUE_TMP="$ELBOSQUE_TMP" "$RAIZJ/tools/pendiente/pajaros/instalar.sh" instalar 2>&1 | grep -vE "warning CS0618" | tail -6 | tr '\n' ' '); apunta "instalar: $out"; fi
  [ -f "$A/Editor/SandboxBuilder.Pajaros.cs" ] || falla "no se instaló"
  apunta "recompila: $(recompila_pajaros)"
  e=$(errores); apunta "consola: $(echo "$e" | tr '\n' ' ')"; echo "$e" | grep -q '"consoleErrors":0' || falla "errores en la consola"
  apunta "sonido: $(guion sonido.cs)"
  sumas "$DATOS/sumas_despues_instala.txt"
  apunta "cambiados (materiales, escenas, banco, modelos): $(diff "$DATOS/sumas_antes_instala.txt" "$DATOS/sumas_despues_instala.txt" | grep '^>' | awk '{print $3}' | tr '\n' ' ')"
  apunta "consola: $(errores | tr '\n' ' ')"
  ;;
reaplica)
  # Código cambiado en fuente/ o nuevos/ (instalar.sh actualiza), recompilación y después lo mismo que «aplica».
  out=$(ELBOSQUE_TMP="$ELBOSQUE_TMP" "$RAIZJ/tools/pendiente/pajaros/instalar.sh" actualiza 2>&1 | grep -vE "warning CS0618" | tail -5 | tr '\n' ' '); apunta "actualiza: $out"
  apunta "recompila: $(recompila_pajaros)"
  e=$(errores); apunta "consola: $(echo "$e" | tr '\n' ' ')"; echo "$e" | grep -q '"consoleErrors":0' || falla "errores en la consola"
  exec bash "$AQUI/pasos.sh" aplica
  ;;
aplica)
  # Copia de la escena y ApplyValdaraBirds() (guarda solo Valdara.unity). Después, vistas cenitales con los pájaros nuevos.
  E=$A/Scenes/Valdara.unity; R=$RAIZJ/tools/pendiente/pajaros/respaldo/Scenes
  mkdir -p "$R"; [ -f "$R/Valdara.unity" ] || cp -p "$E" "$E.meta" "$R/"
  apunta "copia: $(md5sum < "$R/Valdara.unity" | cut -c1-8)… (escena ahora $(md5sum < "$E" | cut -c1-8)…)"
  a_escena Valdara.unity || falla "Valdara"
  [ "$(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().isDirty.ToString();' 30)" = False ] || falla "Valdara tiene cambios sin guardar"
  sumas "$DATOS/sumas_antes_aplica.txt"
  apunta "$(ev "System.IO.File.WriteAllText(\"$DATOS/aplica.txt\", ElBosque.EditorTools.SandboxBuilder.ApplyValdaraBirds()); return \"hecho\";" 200)"
  while IFS= read -r l; do apunta "  $l"; done < "$DATOS/aplica.txt"
  apunta "escena: $(ev 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return s.path + (s.isDirty ? " SIN GUARDAR" : " guardada");' 30) · $(md5sum < "$E" | cut -c1-8)…"
  sumas "$DATOS/sumas_despues_aplica.txt"
  apunta "cambiados (materiales, escenas, banco, modelos): $(diff "$DATOS/sumas_antes_aplica.txt" "$DATOS/sumas_despues_aplica.txt" | grep '^>' | awk '{print $3}' | tr '\n' ' ')"
  apunta "cenitales: $(GUION_SEG=150 guion inspecciona.cs -e 's#pajaros_antes#pajaros_despues#' -e 's#"/cenital_" + #"/despues_cenital_" + #' -e 's#Top("cenital_#Top("despues_cenital_#g' -e 's#"/rejilla_"#"/despues_rejilla_"#' -e 's#"/piezas_"#"/despues_piezas_"#')"
  apunta "consola: $(errores | tr '\n' ' ')"
  ;;
vistas)
  prueba_play_inicio
  : > "$HOJAS/vistas_marcas.txt"
  for v in ${SOLO_VISTAS:-$VISTAS}; do IFS=, read -r n x z y <<< "$v"
    lleva "$x" "$z" "$y"; sleep 3.5
    r=$(GUION_SEG=60 guion vista.cs -e "s#__OUT__#$HOJAS/vista_$n#")
    apunta "$n: $r"; echo "$n $r" >> "$HOJAS/vistas_marcas.txt"
  done
  apunta "consola: $(errores | tr '\n' ' ')"
  ;;
p04) autoprueba P04 Sandbox.unity 170 ;;
p06) autoprueba P06 Sandbox.unity 170 ;;
p07) autoprueba P07 Valdara.unity 190 '"atajo"' ;;
*) falla "tanda desconocida" ;;
esac
