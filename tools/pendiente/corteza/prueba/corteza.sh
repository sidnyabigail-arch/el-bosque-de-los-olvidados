#!/usr/bin/env bash
# Prueba en Play de la Corteza v4 (raíces, barrido, derrota). Se carga con source. Usa sin cambiarlas las ayudas de la prueba de
# personajes (tools/pendiente/personajes/prueba/lib.sh: mando virtual «Pers2Pad», pulsa, stick, camina, entra_play, captura…) y
# cambia solo adónde van las capturas, el registro y la copia de las partidas. El «jugador» y el registrador son propios
# (jugador.cs y registrador.cs de esta carpeta): corren dentro de Unity, sin la latencia de cada llamada.
AQUI_CORTEZA=/home/usuario/Projects/Game/tools/pendiente/corteza/prueba
source /home/usuario/Projects/Game/tools/pendiente/personajes/prueba/lib.sh
export ELBOSQUE_TMP=/tmp/claude-1000/-home-usuario-Projects-Game/d1b51e80-6f27-41d9-888a-92cdafa8a0e8/scratchpad/corteza/tmp
mkdir -p "$ELBOSQUE_TMP"
# Las ráfagas, fuera del repositorio; las hojas de contacto, en capturas/ de esta carpeta.
CAP=/home/usuario/tmp-rescatado-2026-11-21/corteza-capturas
HOJAS=$AQUI_CORTEZA/capturas
COPIA=/home/usuario/tmp-rescatado-2026-11-21/corteza-partidas
LOG=$AQUI_CORTEZA/registro.txt
LOCK=$PROYECTO/Library/region-unity.lock
mkdir -p "$CAP" "$COPIA" "$HOJAS"

# ¿Se puede? Cerrojo libre y Unity fuera de Play (no toma nada).
libre(){
  flock -n "$LOCK" true && echo "cerrojo libre" || echo "cerrojo OCUPADO"
  ev 'var s = UnityEngine.SceneManagement.SceneManager.GetActiveScene(); return "play " + UnityEditor.EditorApplication.isPlaying + " · compila " + UnityEditor.EditorApplication.isCompiling + " · " + s.path + (s.isDirty ? " SIN GUARDAR" : "");' 30
}

# Recompila en Unity lo instalado y espera; dice si existe CortezaRoots.
recompila(){
  ev 'UnityEditor.AssetDatabase.Refresh(); return "refresh";' 120 >/dev/null
  for i in $(seq 1 90); do sleep 2; r=$(ev 'return (UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isUpdating) ? "compila" : "listo " + (System.Type.GetType("ElBosque.Combat.CortezaRoots, ElBosque.Runtime") != null);' 60); case "$r" in listo*) echo "$r"; return 0;; esac; done
  echo "sigue compilando: $r"; return 1
}

# Estado de las Cortezas activas: estado, patrón, vida, cuerpo, colisión, marcas y clip.
estado_corteza(){ ev 'var sb = new System.Text.StringBuilder();
  foreach (var k in UnityEngine.Object.FindObjectsByType<ElBosque.Combat.Corteza>(UnityEngine.FindObjectsInactive.Exclude)) {
    var a = k.GetComponent<ElBosque.Combat.CortezaAnimator>(); var body = k.transform.Find("Cuerpo"); var g = k.transform.Find("Marca del golpe"); var b = k.transform.Find("Marca del barrido");
    sb.Append(k.transform.parent.name + "/" + k.name + " " + k.Current + " " + k.CurrentPattern + (k.SweepEnabled ? " (barre)" : "") + " vida " + k.Health.Current
      + " cuerpo " + (body != null && body.gameObject.activeSelf ? "visible y" + body.localPosition.y.ToString("0.00") : "apagado") + " colisión " + k.GetComponent<UnityEngine.CharacterController>().enabled
      + (k.Vanished ? " SIN RESTOS" : "") + " marcas " + (g != null && g.gameObject.activeSelf ? "golpe " : "") + (b != null && b.gameObject.activeSelf ? "barrido " : "") + "clip " + (a != null ? a.CurrentClip ?? "-" : "-") + " | "); }
  var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
  sb.Append("gato " + cat.transform.position.ToString("F2") + " vida " + cat.GetComponent<ElBosque.Combat.Health>().Current + " " + cat.GetComponent<ElBosque.Player.PlayerInputReader>().Context);
  foreach (var e in UnityEngine.Object.FindObjectsByType<ElBosque.Combat.EncounterController>(UnityEngine.FindObjectsInactive.Exclude)) sb.Append(" | " + e.name + " " + e.Current + " reintentos " + e.Retries);
  return sb.ToString();' 60; }

# registra <etiqueta>: pone el registrador (capturas en los momentos del ataque y de la derrota); registro: su estado.
registra(){ ev "$(sed -e "s#__DIR__#$CAP#" -e "s#__TAG__#$1#" "$AQUI_CORTEZA/registrador.cs")" 60; }
registro(){ ev 'return (string)System.AppDomain.CurrentDomain.GetData("cortezaReg") ?? "-";'; }
registra_off(){ ev 'var cb = System.AppDomain.CurrentDomain.GetData("cortezaRegCb") as UnityEngine.Events.UnityAction; if (cb != null) UnityEngine.Application.onBeforeRender -= cb; System.AppDomain.CurrentDomain.SetData("cortezaRegCb", null); return "registrador quitado";'; }

# juega <modo>: el «jugador» propio (esquiva | quieto | pegado). jugador_off y jugador vienen de lib.sh (mismas claves).
juega(){ ev "$(sed -e "s#__MODO__#$1#" "$AQUI_CORTEZA/jugador.cs")" 60; }

# Claves de PlayerPrefs: las que hay antes de la prueba, y borrar desde el Editor las que haya creado.
claves(){ grep -o 'pref name="[^"]*"' "$PARTIDAS/prefs" | sed 's/pref name="//;s/"$//' | sort; }
claves_antes(){ claves > "$COPIA/claves_antes.txt"; wc -l < "$COPIA/claves_antes.txt"; }
claves_borra(){ local nuevas k
  nuevas=$(comm -13 "$COPIA/claves_antes.txt" <(claves))
  # Las del juego también por HasKey: puede que el Editor no las haya escrito aún en el archivo.
  for k in opciones/volumen_general opciones/pantalla_completa opciones/volumen_efectos opciones/volumen_ambiente; do
    grep -qxF "$k" "$COPIA/claves_antes.txt" && continue
    [ "$(ev "return UnityEngine.PlayerPrefs.HasKey(\"$k\").ToString();" 30)" = "True" ] && nuevas="$nuevas $k"
  done
  nuevas=$(echo $nuevas | tr ' ' '\n' | sort -u)
  [ -z "$nuevas" ] && { echo "ninguna clave nueva"; return 0; }
  local code=""; for k in $nuevas; do code="$code UnityEngine.PlayerPrefs.DeleteKey(\"$k\");"; done
  ev "$code UnityEngine.PlayerPrefs.Save(); return \"borradas\";" 60; sleep 1; echo "nuevas: $nuevas"; echo "quedan nuevas: $(comm -13 "$COPIA/claves_antes.txt" <(claves) | tr '\n' ' ')"; }

# Deja el encuentro del claro del mojón listo para entrar: sin vuelo de bienvenida, con la marca de Mora y el gato en el
# punto de control (fuera del encuentro, mirando al claro). Desde ahí se entra andando con el mando.
al_claro(){
  ev 'ElBosque.Core.GameState.TryConsume("bienvenida_valdara"); ElBosque.Core.GameState.SetFlag("mora_entrada"); return "marcas puestas";' 30 >/dev/null
  lleva 3.6 -46.6 125
}
