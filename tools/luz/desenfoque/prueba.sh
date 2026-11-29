#!/usr/bin/env bash
# Pruebas del desenfoque de maqueta (frente D) en Play, en Valdara. Una toma de Unity por llamada (< 5 min):
#   prueba.sh identidad   con intensidad 0 la imagen es la misma que sin la feature (diferencia de píxeles)
#   prueba.sh coste       ms con y sin, renderizando a 1920×1080, y GPU de los cuatro pases (Recorder)
#   prueba.sh iso         tira: cámara quieta en ISO y el gato cruzando la pantalla de abajo arriba
#   prueba.sh ins         inspección INS (fondo fundido) y tercera persona TER (cabaña de Brumo)
#   prueba.sh noche       noche con faroles al fondo, sin y con peso de brillos
#   prueba.sh fases       tarde, noche y amanecer en el mismo sitio (para la tabla de valores)
# Las capturas crudas van a $TMP/desenfoque; las tiras, a Art/Luz/desenfoque/. Con POS="x|z|giro" se elige el
# sitio. Copia y restaura partidas y preferencias; si cambió de escena, vuelve a la que había. Solo entra en Play
# si el Editor está libre (si está en Play, es el usuario: no se toca).
source "$(dirname "$0")/../../region/comun.sh"
AQUI=$(cd "$(dirname "$0")" && pwd)
ARTE="$RAIZ/Art/Luz/desenfoque"; CRUDO="$TMP/desenfoque"; mkdir -p "$ARTE" "$CRUDO" "$AQUI/salida"
TAREA=${1:?Uso: prueba.sh identidad|coste|iso|ins|noche|fases}
U=UnityEngine
CAT="$U.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>()"
DIR="$U.Object.FindAnyObjectByType<ElBosque.Cameras.CameraDirector>()"
VOL="$U.GameObject.Find(\"PruebaDesenfoque (temporal)\").GetComponent<$U.Rendering.Volume>().sharedProfile.components.Find(c => c is ElBosque.Rendering.FocusBlur) as ElBosque.Rendering.FocusBlur"
FEAT="UnityEditor.AssetDatabase.LoadAssetAtPath<$U.Rendering.Universal.UniversalRendererData>(\"Assets/Settings/PC_Renderer.asset\").rendererFeatures.Find(x => x is ElBosque.Rendering.FocusBlurFeature)"
log(){ echo "$*" | tee -a "$AQUI/salida/$TAREA.txt"; }

# Captura lo que ve la cámara del juego (posprocesado y features; sin la interfaz) en <nombre>.png, a W×H.
captura(){ local w=${2:-1280} h=${3:-720}
  ev "var cam = $U.Camera.main; var rt = new $U.RenderTexture($w, $h, 24); var old = cam.targetTexture; cam.targetTexture = rt; cam.Render(); cam.targetTexture = old; $U.RenderTexture.active = rt; var img = new $U.Texture2D($w, $h, $U.TextureFormat.RGB24, false); img.ReadPixels(new $U.Rect(0, 0, $w, $h), 0, 0); img.Apply(); $U.RenderTexture.active = null; System.IO.File.WriteAllBytes(\"$CRUDO/$1.png\", $U.ImageConversion.EncodeToPNG(img)); rt.Release(); $U.Object.Destroy(img); return \"ok\";" 60 >/dev/null; }
intensidad(){ ev "var fb = $VOL; fb.intensity.Override(${1}f); return \"ok\";" 30 >/dev/null; }
lleva(){ ev "$CAT.Teleport(new $U.Vector3(${1}f, ${4:-0.05}f, ${2}f), $U.Quaternion.Euler(0f, ${3:-0}f, 0f)); return \"tp\";" 30 >/dev/null; }
foco(){ ev "var f = ElBosque.Rendering.FocusBlurFocus.Last; return \"foco \" + f.FocusDepth.ToString(\"0.00\") + \" gato \" + f.SubjectDepth.ToString(\"0.00\") + \" nitido \" + f.NearStart.ToString(\"0.00\") + \"..\" + f.FarStart.ToString(\"0.00\") + \" pesos \" + f.Weights.ToString(\"0.00\") + \" director \" + f.FromDirector;" 30; }
# Píxeles distintos entre dos capturas (ImageMagick).
dif(){ magick compare -metric AE "$CRUDO/$1.png" "$CRUDO/$2.png" null: 2>&1; }

turno_unity
unity_libre || { echo "Unity está en Play o no responde: lo deja como está"; exit 1; }
previa=$(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;' 30)
REGION_ESCENA=Valdara.unity abre_escena || exit 1

COPIA=$(mktemp -d "$TMP/desenfoque_prefs.XXXX")
cp -a "$HOME/.config/unity3d/DefaultCompany/ElBosque/"*.json "$HOME/.config/unity3d/DefaultCompany/ElBosque/prefs" "$COPIA/" 2>/dev/null
restaura(){
  ( cd "$PROYECTO" && timeout 120 unity command editor.playmode stop >/dev/null 2>&1 ); sleep 3
  cp -a "$COPIA/"*.json "$HOME/.config/unity3d/DefaultCompany/ElBosque/" 2>/dev/null
  [ -f "$COPIA/prefs" ] && cp -a "$COPIA/prefs" "$HOME/.config/unity3d/DefaultCompany/ElBosque/prefs"
  if [ -n "$previa" ] && [ "$previa" != "Assets/_Project/Scenes/Valdara.unity" ]; then
    ev "UnityEditor.SceneManagement.EditorSceneManager.OpenScene(\"$previa\"); return \"ok\";" 120 >/dev/null
  fi
  echo "Play detenido, preferencias restauradas, escena: $(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;' 30)"
}
trap restaura EXIT

( cd "$PROYECTO" && timeout 60 unity command editor set_auto_tick --enabled true >/dev/null 2>&1; timeout 120 unity command editor.playmode start >/dev/null 2>&1 )
for i in $(seq 1 40); do sleep 1; ev 'return UnityEngine.Application.isPlaying && UnityEngine.Time.frameCount > 30 ? "ready" : "wait";' 30 | grep -q ready && break; done
# Volumen global temporal (desaparece al salir de Play): intensidad 0, el resto con los valores por defecto.
ev "var amb = $U.Object.FindAnyObjectByType<$U.Rendering.Volume>(); var go = new $U.GameObject(\"PruebaDesenfoque (temporal)\"); if (amb != null) go.layer = amb.gameObject.layer; var v = go.AddComponent<$U.Rendering.Volume>(); v.isGlobal = true; v.priority = 1000; var p = $U.ScriptableObject.CreateInstance<$U.Rendering.VolumeProfile>(); var fb = p.Add<ElBosque.Rendering.FocusBlur>(false); fb.intensity.Override(0f); v.sharedProfile = p; return \"volumen temporal\";" 30
log "== $TAREA $(date '+%F %T')"

IFS='|' read -r PX PZ PG <<< "${POS:-0|-6|0}"
case "$TAREA" in
identidad)
  lleva "$PX" "$PZ" "$PG"; sleep 3
  ev "$U.Time.timeScale = 0f; return \"quieto\";" 30 >/dev/null; sleep 1
  ev "var f = $FEAT; f.SetActive(false); return \"feature apagada\";" 30 >/dev/null; sleep 1
  captura id_sin_feature 1920 1080
  ev "var f = $FEAT; f.SetActive(true); return \"feature encendida\";" 30 >/dev/null; sleep 1
  captura id_intensidad0_a 1920 1080
  captura id_intensidad0_b 1920 1080
  intensidad 1; sleep 1
  captura id_intensidad1 1920 1080
  ev "$U.Time.timeScale = 1f; return \"ok\";" 30 >/dev/null
  log "sin feature vs intensidad 0: $(dif id_sin_feature id_intensidad0_a) píxeles distintos (1920×1080)"
  log "intensidad 0, dos capturas: $(dif id_intensidad0_a id_intensidad0_b)"
  log "intensidad 0 vs 1 (control): $(dif id_intensidad0_a id_intensidad1)"
  log "$(foco)"
  ;;
coste)
  lleva "$PX" "$PZ" "$PG"; sleep 3
  log "$(ev 'return "gpuRecorder=" + UnityEngine.SystemInfo.supportsGpuRecorder + " vista de juego " + UnityEngine.Screen.width + "x" + UnityEngine.Screen.height + " " + UnityEngine.SystemInfo.graphicsDeviceName;' 30)"
  # Renders síncronos a 1920×1080 (cada uno termina en la GPU antes del siguiente: CPU + GPU en serie), en
  # bloques alternos sin / con para que la deriva no favorezca a ninguno. Mediana por render.
  ev "System.AppDomain.CurrentDomain.SetData(\"dsf_sin\", new System.Collections.Generic.List<double>()); System.AppDomain.CurrentDomain.SetData(\"dsf_con\", new System.Collections.Generic.List<double>()); return \"ok\";" 30 >/dev/null
  for ronda in 1 2 3 4; do
    for modo in sin con; do
      [ $modo = con ] && intensidad 1 || intensidad 0
      sleep 1
      ev "var cam = $U.Camera.main; var rt = new $U.RenderTexture(1920, 1080, 24); var px = new $U.Texture2D(1, 1, $U.TextureFormat.RGBA32, false); var old = cam.targetTexture; cam.targetTexture = rt; var l = (System.Collections.Generic.List<double>)System.AppDomain.CurrentDomain.GetData(\"dsf_$modo\"); for (int i = 0; i < 12; i++) { var sw = System.Diagnostics.Stopwatch.StartNew(); cam.Render(); $U.RenderTexture.active = rt; px.ReadPixels(new $U.Rect(0, 0, 1, 1), 0, 0); px.Apply(); $U.RenderTexture.active = null; if (i > 1) l.Add(sw.Elapsed.TotalMilliseconds); } cam.targetTexture = old; rt.Release(); $U.Object.Destroy(px); return \"ok\";" 120 >/dev/null
    done
  done
  log "$(ev 'var s = (System.Collections.Generic.List<double>)System.AppDomain.CurrentDomain.GetData("dsf_sin"); var c = (System.Collections.Generic.List<double>)System.AppDomain.CurrentDomain.GetData("dsf_con"); s.Sort(); c.Sort(); return "render 1920x1080 (CPU+GPU en serie, mediana de " + s.Count + "): sin " + s[s.Count / 2].ToString("0.00") + " ms, con " + c[c.Count / 2].ToString("0.00") + " ms; p90 sin " + s[(int)(s.Count * 0.9)].ToString("0.00") + " con " + c[(int)(c.Count * 0.9)].ToString("0.00");' 30)"
  # GPU de cada pase en la vista de juego (a su resolución), con los Recorder de los muestreadores de los pases.
  intensidad 1
  ev "foreach (var n in new[] { \"Desenfoque · reducción\", \"Desenfoque · discos\", \"Desenfoque · filtro\", \"Desenfoque · composición\" }) $U.Profiling.Recorder.Get(n).enabled = true; System.AppDomain.CurrentDomain.SetData(\"dsf_gpu\", new System.Collections.Generic.List<double>()); return \"ok\";" 30 >/dev/null
  sleep 2
  for i in $(seq 1 12); do
    ev "double t = 0; int b = 0; foreach (var n in new[] { \"Desenfoque · reducción\", \"Desenfoque · discos\", \"Desenfoque · filtro\", \"Desenfoque · composición\" }) { var r = $U.Profiling.Recorder.Get(n); t += r.gpuElapsedNanoseconds / 1e6; b += r.gpuSampleBlockCount; } if (b > 0) ((System.Collections.Generic.List<double>)System.AppDomain.CurrentDomain.GetData(\"dsf_gpu\")).Add(t); return \"ok\";" 30 >/dev/null
    sleep 0.5
  done
  log "$(ev 'var g = (System.Collections.Generic.List<double>)System.AppDomain.CurrentDomain.GetData("dsf_gpu"); if (g.Count == 0) return "Recorder GPU: sin datos"; g.Sort(); string d = ""; foreach (var n in new[] { "Desenfoque · reducción", "Desenfoque · discos", "Desenfoque · filtro", "Desenfoque · composición" }) d += " " + n.Substring(13) + "=" + (UnityEngine.Profiling.Recorder.Get(n).gpuElapsedNanoseconds / 1e6).ToString("0.000"); return "GPU de los 4 pases en la vista de juego " + UnityEngine.Screen.width + "x" + UnityEngine.Screen.height + ": mediana " + g[g.Count / 2].ToString("0.000") + " ms de " + g.Count + " lecturas; ultima:" + d;' 30)"
  ;;
iso)
  # Cámara quieta (foco fijo del rig ISO) y el gato de abajo arriba de la pantalla, a lo largo de la vista.
  ev "var rig = $U.Object.FindAnyObjectByType<ElBosque.Cameras.CameraRigISO>(); rig.OverrideFocus(new $U.Vector3(${PX}f, 0.45f, ${PZ}f)); return \"foco fijo\";" 30 >/dev/null
  lleva "$PX" "$PZ" 45; sleep 3
  n=0
  for s in -5.5 -4 -2.5 -1 0.5 2 3.5 5; do
    # Adelante en el suelo = azimut 45°: (sin 45°, cos 45°).
    x=$(python3 -c "print(round($PX + $s * 0.7071, 2))"); z=$(python3 -c "print(round($PZ + $s * 0.7071, 2))")
    lleva "$x" "$z" 45; sleep 0.6
    ev "$U.Time.timeScale = 0f; return \"q\";" 30 >/dev/null
    intensidad 1; captura iso_con_$n; intensidad 0; captura iso_sin_$n
    ev "$U.Time.timeScale = 1f; var cam = $U.Camera.main; var b = new $U.Bounds(); bool primero = true; foreach (var r in $CAT.GetComponentsInChildren<$U.Renderer>()) { if (!r.enabled) continue; if (primero) { b = r.bounds; primero = false; } else b.Encapsulate(r.bounds); } float x0 = 1, y0 = 1, x1 = 0, y1 = 0; for (int k = 0; k < 8; k++) { var p = cam.WorldToViewportPoint(new $U.Vector3((k & 1) == 0 ? b.min.x : b.max.x, (k & 2) == 0 ? b.min.y : b.max.y, (k & 4) == 0 ? b.min.z : b.max.z)); x0 = $U.Mathf.Min(x0, p.x); x1 = $U.Mathf.Max(x1, p.x); y0 = $U.Mathf.Min(y0, p.y); y1 = $U.Mathf.Max(y1, p.y); } return (int)(x0 * 1280) + \" \" + (int)((1 - y1) * 720) + \" \" + (int)((x1 - x0) * 1280 + 1) + \" \" + (int)((y1 - y0) * 720 + 1);" 30 > "$CRUDO/iso_caja_$n.txt"
    read -r bx by bw bh < "$CRUDO/iso_caja_$n.txt"
    d=$(magick compare -metric AE "$CRUDO/iso_con_$n.png[${bw}x${bh}+${bx}+${by}]" "$CRUDO/iso_sin_$n.png[${bw}x${bh}+${bx}+${by}]" null: 2>&1)
    log "fotograma $n (gato a ${s} m del foco): caja del gato ${bw}x${bh}+${bx}+${by}: $d píxeles distintos con/sin desenfoque | $(foco)"
    n=$((n+1))
  done
  ev "$U.Object.FindAnyObjectByType<ElBosque.Cameras.CameraRigISO>().OverrideFocus(null); return \"ok\";" 30 >/dev/null
  magick montage "$CRUDO"/iso_con_{0..7}.png -tile 4x2 -geometry 960x540+4+4 -background '#222' "$ARTE/iso_gato_cruza_con.jpg"
  magick montage "$CRUDO"/iso_sin_{0..7}.png -tile 4x2 -geometry 960x540+4+4 -background '#222' "$ARTE/iso_gato_cruza_sin.jpg"
  log "tiras: $ARTE/iso_gato_cruza_con.jpg y _sin.jpg"
  ;;
ins)
  # INS: el punto de inspección indicado con PUNTO=<nombre> (o el primero que haya) y TER en la zona ZONA=<nombre>.
  ev "ElBosque.Interaction.InspectionPoint p = null; foreach (var q in $U.Object.FindObjectsByType<ElBosque.Interaction.InspectionPoint>($U.FindObjectsInactive.Exclude)) if (p == null || q.name == \"${PUNTO}\") p = q; $CAT.Teleport(p.ActorPosition, $U.Quaternion.LookRotation(p.ActorForward)); System.AppDomain.CurrentDomain.SetData(\"dsf_ins\", p); return \"ins \" + p.name;" 30 | tee -a "$AQUI/salida/$TAREA.txt"
  sleep 2
  log "$(ev "var d = $DIR; var p = (ElBosque.Interaction.InspectionPoint)System.AppDomain.CurrentDomain.GetData(\"dsf_ins\"); return \"pedida \" + d.RequestInspection(p);" 30)"
  sleep 3
  log "modo $(ev "return $DIR.Target + \" transicion \" + $DIR.IsTransitioning;" 30) | $(foco)"
  ev "$U.Time.timeScale = 0f; return \"q\";" 30 >/dev/null
  intensidad 1; captura ins_con 1920 1080; intensidad 0; captura ins_sin 1920 1080
  ev "$U.Time.timeScale = 1f; $DIR.CloseInspection(); return \"cerrada\";" 30 >/dev/null
  sleep 2
  ev "ElBosque.Cameras.CameraZone z = null; foreach (var q in ElBosque.Cameras.CameraZone.All) if (z == null || q.name == \"${ZONA}\") z = q; var c = z.GetComponent<$U.BoxCollider>().bounds.center; $CAT.Teleport(new $U.Vector3(c.x, z.GetComponent<$U.BoxCollider>().bounds.min.y + 0.05f, c.z), $U.Quaternion.Euler(0f, z.BaseYaw, 0f)); return \"ter \" + z.name;" 30 | tee -a "$AQUI/salida/$TAREA.txt"
  sleep 3
  log "modo $(ev "return $DIR.Target + \" transicion \" + $DIR.IsTransitioning;" 30) | $(foco)"
  ev "$U.Time.timeScale = 0f; return \"q\";" 30 >/dev/null
  intensidad 1; captura ter_con 1920 1080; intensidad 0; captura ter_sin 1920 1080
  ev "$U.Time.timeScale = 1f; return \"ok\";" 30 >/dev/null
  magick montage "$CRUDO/ins_sin.png" "$CRUDO/ins_con.png" -tile 2x1 -geometry 1280x720+4+4 -background '#222' "$ARTE/ins_sin_con.jpg"
  magick montage "$CRUDO/ter_sin.png" "$CRUDO/ter_con.png" -tile 2x1 -geometry 1280x720+4+4 -background '#222' "$ARTE/ter_sin_con.jpg"
  log "tiras: $ARTE/ins_sin_con.jpg y $ARTE/ter_sin_con.jpg (izquierda sin, derecha con)"
  ;;
noche)
  lleva "$PX" "$PZ" "$PG"; sleep 2
  ev "$U.Object.FindAnyObjectByType<ElBosque.Core.TimeOfDay>().Apply(ElBosque.Core.TimeOfDay.Phase.Night); return \"noche\";" 30 >/dev/null
  sleep 3
  ev "$U.Time.timeScale = 0f; return \"q\";" 30 >/dev/null
  intensidad 0; captura noche_sin 1920 1080
  intensidad 1; ev "var fb = $VOL; fb.highlightBoost.Override(0f); return \"ok\";" 30 >/dev/null; captura noche_con 1920 1080
  ev "var fb = $VOL; fb.highlightBoost.Override(${BRILLO:-1.5}f); return \"ok\";" 30 >/dev/null; captura noche_brillos 1920 1080
  ev "$U.Time.timeScale = 1f; return \"ok\";" 30 >/dev/null
  log "$(foco)"
  magick montage "$CRUDO/noche_sin.png" "$CRUDO/noche_con.png" "$CRUDO/noche_brillos.png" -tile 3x1 -geometry 1280x720+4+4 -background '#222' "$ARTE/noche_faroles.jpg"
  log "tira: $ARTE/noche_faroles.jpg (sin, con, con brillos ${BRILLO:-1.5})"
  ;;
fases)
  lleva "$PX" "$PZ" "$PG"; sleep 3
  for f in Evening Night Dawn; do
    ev "$U.Object.FindAnyObjectByType<ElBosque.Core.TimeOfDay>().Apply(ElBosque.Core.TimeOfDay.Phase.$f); return \"ok\";" 30 >/dev/null; sleep 1
    ev "$U.Time.timeScale = 0f; return \"q\";" 30 >/dev/null
    intensidad 1; captura fase_${f}_con; intensidad 0; captura fase_${f}_sin
    ev "$U.Time.timeScale = 1f; return \"ok\";" 30 >/dev/null
  done
  magick montage "$CRUDO"/fase_{Evening,Night,Dawn}_sin.png "$CRUDO"/fase_{Evening,Night,Dawn}_con.png -tile 3x2 -geometry 960x540+4+4 -background '#222' "$ARTE/fases_sin_con.jpg"
  log "tira: $ARTE/fases_sin_con.jpg (arriba sin: tarde, noche, amanecer; abajo con)"
  ;;
*) echo "Tarea desconocida: $TAREA" ;;
esac
log "consola: $( ( cd "$PROYECTO" && timeout 60 unity command console get --tail 30 --level error 2>&1 | grep -v claude-code-hint | grep -oE '"message":"[^"]{0,200}' | sort | uniq -c | head -6 ) | tr '\n' ' ')"
