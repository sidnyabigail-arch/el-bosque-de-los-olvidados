#!/usr/bin/env bash
# Pasos de una tanda de la prueba de la Corteza v4 (los lanza corre.sh con su tope; el cierre no es cosa de este guion).
# Cada paso deja su resultado en registro.txt; al primero que falla, para. El gato solo se lleva por código hasta el punto de
# control del claro (fuera del encuentro); entrar, esquivar y golpear van con el mando virtual.
set -u
AQUI=/home/usuario/Projects/Game/tools/pendiente/corteza/prueba
source "$AQUI/corteza.sh" >/dev/null 2>&1
TANDA=$1
RAIZJ=/home/usuario/Projects/Game
A=$RAIZJ/ElBosque/Assets/_Project
ORIGINAL_MD5=09ba0d2bc20564e50d29bd79ca35dadb
apunta(){ nota "[$TANDA] $*"; }
falla(){ apunta "FALLA: $*"; exit 1; }

# Copia las partidas del usuario antes de jugar (solo si son las suyas) y marca la tanda para que el cierre las restaure.
partidas_copia(){
  local m; m=$(md5sum "$PARTIDAS/valdara_guardado.json" | cut -d' ' -f1)
  [ "$m" = "$ORIGINAL_MD5" ] || { apunta "valdara_guardado.json no es el del usuario ($m)"; return 1; }
  guarda_partidas >/dev/null; touch "$COPIA/.tanda_$TANDA"
  apunta "partidas copiadas: ${m:0:8}… · claves antes: $(claves_antes)"
}
# espera_estado <patrón> <segundos>: hasta que estado_corteza contenga el patrón.
espera_estado(){ local e; for i in $(seq 1 $(( $2 / 2 ))); do sleep 2; e=$(estado_corteza); case "$e" in *$1*) echo "$e"; return 0;; esac; done; echo "SIN LLEGAR: $e"; return 1; }
# Abre Valdara si no es la escena activa (solo si la activa no tiene cambios sin guardar); el cierre reabre la de antes.
a_valdara(){
  REGION_ESCENA=Valdara.unity abre_escena > "$ELBOSQUE_TMP/abre.txt" 2>&1 || { apunta "no abre Valdara: $(cat "$ELBOSQUE_TMP/abre.txt")"; return 1; }
  apunta "escena: $(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;' 30)"
}
entra_al_claro(){
  apunta "entra al claro: $(camina 8.4 -50.7 0.5 15)"
}

combate_pasos(){
  partidas_copia || falla "partidas"
  a_valdara || falla "Valdara"
  entra_play || falla "no entra en Play"
  apunta "mando: $(pad_crea)"
  al_claro; sleep 1.5
  apunta "$(registra c1)"
  apunta "$(juega esquiva)"
  entra_al_claro
  e=$(espera_estado "Disarmed" 80); apunta "vencida: $e"
  apunta "jugador: $(jugador) · registro: $(registro)"
  sleep 7
  sleep 0.5; apunta "a los 7 s: $(estado_corteza)"
  apunta "$(jugador_off)"
  sleep 1; apunta "captura: $(captura c1_claro_vacio)"
  apunta "guarda: $(ev 'var s = UnityEngine.Object.FindAnyObjectByType<ElBosque.Core.SaveSystem>(); s.RequestSave("Prueba Corteza"); return "pedido; escritos " + s.SavesWritten + (s.SavePending ? " (pendiente)" : "");' 30)"
  for i in 1 2 3 4 5 6; do r=$(ev 'var s = UnityEngine.Object.FindAnyObjectByType<ElBosque.Core.SaveSystem>(); return s.SavePending ? "pendiente" : "escritos " + s.SavesWritten;' 30); case "$r" in escritos*) break;; esac; sleep 1; done
  apunta "guardado: $r"
  apunta "$(registra_off)"
  apunta "carga: $(ev 'return UnityEngine.Object.FindAnyObjectByType<ElBosque.Core.SaveSystem>().Load().ToString();' 30)"
  for i in $(seq 1 15); do sleep 1; [ "$(ev 'return (UnityEngine.Time.timeSinceLevelLoad > 2f && UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>() != null).ToString();' 20)" = "True" ] && break; done
  apunta "tras cargar: $(estado_corteza)"
  apunta "captura: $(captura c1_cargada)"
  apunta "vista: $(vista c1_cargada_grande Corteza)"
  apunta "consola: $(errores)"
}

case "$TANDA" in
prepara)
  apunta "consola al empezar: $(errores)"
  if [ ! -f "$A/Scripts/Combat/CortezaRoots.cs" ]; then
    out=$(ELBOSQUE_TMP="$ELBOSQUE_TMP" "$RAIZJ/tools/pendiente/corteza/instalar.sh" instalar 2>&1 | grep -v "Sendero.cs" | tail -4 | tr '\n' ' ')
    apunta "instalar: $out"
    [ -f "$A/Scripts/Combat/CortezaRoots.cs" ] || falla "no se instaló"
  fi
  apunta "recompila: $(recompila)"
  e=$(errores); apunta "consola: $e"; echo "$e" | grep -q '"consoleErrors":0' || falla "errores en la consola"
  apunta "clips: $(ev 'ElBosque.EditorTools.NpcImport.Configure("Corteza"); ElBosque.EditorTools.NpcImport.EnsureImported("Corteza"); return ElBosque.EditorTools.NpcImport.Check();' 200)"
  apunta "estados del controlador: $(ev 'var c = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.Animations.AnimatorController>("Assets/_Project/Art/Animations/Corteza.controller"); var sb = new System.Text.StringBuilder(); foreach (var s in c.layers[0].stateMachine.states) sb.Append(s.state.name + " " + (s.state.motion != null ? ((UnityEngine.AnimationClip)s.state.motion).length.ToString("0.00") : "-") + "; "); return sb.ToString();' 60)"
  copia=/home/usuario/tmp-rescatado-2026-11-21/corteza-escena
  [ -f "$copia/Valdara.unity" ] || { mkdir -p "$copia"; cp -p "$A/Scenes/Valdara.unity" "$copia/"; apunta "copia de Valdara.unity en $copia"; }
  REGION_ESCENA=Valdara.unity abre_escena > "$ELBOSQUE_TMP/abre.txt" 2>&1 || falla "no abre Valdara: $(cat "$ELBOSQUE_TMP/abre.txt")"
  apunta "$(ev 'return ElBosque.EditorTools.SandboxBuilder.ApplyCortezaAttacks();' 200)"
  apunta "material de las grietas: $(ev 'var m = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Material>("Assets/_Project/Materials/Personajes/Corteza Grieta.mat"); return m == null ? "no está" : "emisión " + m.GetColor("_EmissionColor");' 30)"
  apunta "consola: $(errores)"
  ;;
combate)
  combate_pasos
  ;;
actualiza)
  # Copia al proyecto la versión de nuevos/ de CortezaRoots.cs (si cambió), comprueba que todo compila fuera de Unity (si no,
  # deja la de antes), recompila en Unity y repite el combate con capturas.
  src=$RAIZJ/tools/pendiente/corteza/nuevos/Assets/_Project/Scripts/Combat/CortezaRoots.cs
  dst=$A/Scripts/Combat/CortezaRoots.cs
  if ! cmp -s "$src" "$dst"; then
    cp -p "$dst" "$COPIA/CortezaRoots.cs.antes"
    cp "$src" "$dst"
    n=$(ELBOSQUE_TMP="$ELBOSQUE_TMP" "$RAIZJ/tools/region/compila.sh" corteza 2>&1 | tail -1)
    if [ "$n" != 4 ]; then cp -p "$COPIA/CortezaRoots.cs.antes" "$dst"; falla "CortezaRoots.cs nuevo no compila ($n): vuelve el de antes"; fi
    apunta "CortezaRoots.cs actualizado; compila.sh: $n"
  fi
  apunta "recompila: $(recompila)"
  e=$(errores); apunta "consola: $e"; echo "$e" | grep -q '"consoleErrors":0' || falla "errores en la consola"
  combate_pasos
  ;;
pierde)
  partidas_copia || falla "partidas"
  a_valdara || falla "Valdara"
  entra_play || falla "no entra en Play"
  apunta "mando: $(pad_crea)"
  al_claro; sleep 1.5
  apunta "$(registra p1)"
  apunta "$(juega quieto)"
  entra_al_claro
  e=$(espera_estado "reintentos 1" 40); apunta "tras perder: $e"
  apunta "registro: $(registro)"
  apunta "$(jugador_off)"
  sleep 1.5; apunta "captura: $(captura p1_tras_reintento)"
  apunta "en el punto de control: $(estado_corteza)"
  apunta "$(juega esquiva)"
  entra_al_claro
  e=$(espera_estado "Disarmed" 70); apunta "reintento: $e"
  apunta "jugador: $(jugador) · registro: $(registro)"
  apunta "consola: $(errores)"
  ;;
barrido)
  partidas_copia || falla "partidas"
  a_valdara || falla "Valdara"
  entra_play || falla "no entra en Play"
  apunta "mando: $(pad_crea)"
  al_claro; sleep 1
  # El barrido es de las Cortezas de la noche; aquí se le enciende a la del claro para verlo sin preparar la noche.
  apunta "barrido encendido: $(ev 'int n = 0; foreach (var k in UnityEngine.Object.FindObjectsByType<ElBosque.Combat.Corteza>(UnityEngine.FindObjectsInactive.Exclude)) { typeof(ElBosque.Combat.Corteza).GetField("sweepEnabled", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).SetValue(k, true); n++; } return n + " Cortezas";' 30)"
  apunta "$(registra b1)"
  apunta "$(juega pegado)"
  entra_al_claro
  for i in $(seq 1 30); do sleep 2; r=$(registro); case "$r" in *"(2 barridos)"*|*"(3 barridos)"*) break;; esac; done
  sleep 3
  apunta "esquivando: $(registro) · $(jugador)"
  # Ahora sin esquivar, pegado a ella: el barrido tiene que alcanzarle.
  apunta "$(juega arrimado)"
  for i in $(seq 1 10); do sleep 2; r=$(registro); case "$r" in *" 1 golpes al gato"*|*" 2 golpes al gato"*) break;; esac; done
  apunta "sin esquivar: $(registro) · $(estado_corteza)"
  apunta "consola: $(errores)"
  ;;
*) falla "tanda desconocida" ;;
esac
