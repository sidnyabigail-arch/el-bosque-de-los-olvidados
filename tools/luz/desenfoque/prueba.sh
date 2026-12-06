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
TAREA=${1:?Uso: prueba.sh posiciones|identidad|coste|iso|ins|noche|fases|final}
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
# Prólogo de C# para las evaluaciones por lotes (una evaluación por fotograma de Play es lenta: se agrupa todo):
# Cap(nombre, w, h) captura; Caja(w, h) da la caja del gato en píxeles (x y ancho alto, origen arriba a la izquierda);
# Foco() resume lo que decidió FocusBlurFocus; fb es el componente del volumen temporal.
PRE="var cam = $U.Camera.main; var fb = $VOL; var cat = $CAT;
void Cap(string n, int w, int h) { var rt = new $U.RenderTexture(w, h, 24); var old = cam.targetTexture; cam.targetTexture = rt; cam.Render(); cam.targetTexture = old; $U.RenderTexture.active = rt; var img = new $U.Texture2D(w, h, $U.TextureFormat.RGB24, false); img.ReadPixels(new $U.Rect(0, 0, w, h), 0, 0); img.Apply(); $U.RenderTexture.active = null; System.IO.File.WriteAllBytes(\"$CRUDO/\" + n + \".png\", $U.ImageConversion.EncodeToPNG(img)); rt.Release(); $U.Object.Destroy(img); }
string Caja(int w, int h) { var b = new $U.Bounds(); bool primero = true; foreach (var r in cat.GetComponentsInChildren<$U.Renderer>()) { if (!r.enabled) continue; if (primero) { b = r.bounds; primero = false; } else b.Encapsulate(r.bounds); } float x0 = 1, y0 = 1, x1 = 0, y1 = 0; for (int k = 0; k < 8; k++) { var q = cam.WorldToViewportPoint(new $U.Vector3((k & 1) == 0 ? b.min.x : b.max.x, (k & 2) == 0 ? b.min.y : b.max.y, (k & 4) == 0 ? b.min.z : b.max.z)); x0 = $U.Mathf.Min(x0, q.x); x1 = $U.Mathf.Max(x1, q.x); y0 = $U.Mathf.Min(y0, q.y); y1 = $U.Mathf.Max(y1, q.y); } return (int)(x0 * w) + \" \" + (int)((1 - y1) * h) + \" \" + (int)((x1 - x0) * w + 1) + \" \" + (int)((y1 - y0) * h + 1); }
string Foco() { var f = ElBosque.Rendering.FocusBlurFocus.Last; return \"foco \" + f.FocusDepth.ToString(\"0.00\") + \" gato \" + f.SubjectDepth.ToString(\"0.00\") + \" nitido \" + f.NearStart.ToString(\"0.00\") + \"..\" + f.FarStart.ToString(\"0.00\") + \" pesos \" + f.Weights.ToString(\"0.00\") + \" director \" + f.FromDirector; }
"
# Píxeles distintos entre dos capturas (ImageMagick).
dif(){ magick compare -metric AE "$CRUDO/$1.png" "$CRUDO/$2.png" null: 2>&1; }

turno_unity
unity_libre || { echo "Unity está en Play o no responde: lo deja como está"; exit 1; }
previa=$(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;' 30)
REGION_ESCENA=Valdara.unity abre_escena || exit 1

COPIA=$(mktemp -d "$TMP/desenfoque_prefs.XXXX")
cp -a "$HOME/.config/unity3d/DefaultCompany/ElBosque/"*.json "$HOME/.config/unity3d/DefaultCompany/ElBosque/prefs" "$COPIA/" 2>/dev/null
restaura(){
  # La restauración no se deja cortar: ni por el vigía ni por otra señal.
  trap '' TERM INT HUP
  pkill -P "$VIGIA" 2>/dev/null; kill "$VIGIA" 2>/dev/null
  ( cd "$PROYECTO" && timeout 120 unity command editor.playmode stop >/dev/null 2>&1 ); sleep 3
  for f in "$HOME/.config/unity3d/DefaultCompany/ElBosque/"*.json; do [ -e "$f" ] && [ ! -e "$COPIA/$(basename "$f")" ] && rm -f -- "$f" && echo "partida nueva quitada: $(basename "$f")"; done
  cp -a "$COPIA/"*.json "$HOME/.config/unity3d/DefaultCompany/ElBosque/" 2>/dev/null
  [ -f "$COPIA/prefs" ] && cp -a "$COPIA/prefs" "$HOME/.config/unity3d/DefaultCompany/ElBosque/prefs"
  if [ -n "$previa" ] && [ "$previa" != "Assets/_Project/Scenes/Valdara.unity" ]; then
    ev "UnityEditor.SceneManagement.EditorSceneManager.OpenScene(\"$previa\"); return \"ok\";" 120 >/dev/null
  fi
  echo "Play detenido, preferencias restauradas, escena: $(ev 'return UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;' 30)"
}
trap restaura EXIT
trap 'echo "toma cortada (5 min)"; exit 1' TERM INT HUP
# El vigía cierra el descriptor 9 (el cerrojo): si no, un sleep huérfano retendría Unity para los demás.
( exec 9>&-; sleep 270 && kill -TERM $$ 2>/dev/null ) & VIGIA=$!

ev 'UnityEditor.AssetDatabase.Refresh(); return "ok";' 120 >/dev/null
for i in $(seq 1 60); do [ "$(ev 'return (UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isUpdating) ? "ocupado" : "libre";' 30)" = libre ] && break; sleep 2; done
( cd "$PROYECTO" && timeout 60 unity command editor set_auto_tick --enabled true >/dev/null 2>&1; timeout 120 unity command editor.playmode start >/dev/null 2>&1 )
for i in $(seq 1 40); do sleep 1; ev 'return UnityEngine.Application.isPlaying && UnityEngine.Time.frameCount > 30 ? "ready" : "wait";' 30 | grep -q ready && break; done
# Volumen global temporal (desaparece al salir de Play): intensidad 0, el resto con los valores por defecto.
ev "var amb = $U.Object.FindAnyObjectByType<$U.Rendering.Volume>(); var go = new $U.GameObject(\"PruebaDesenfoque (temporal)\"); if (amb != null) go.layer = amb.gameObject.layer; var v = go.AddComponent<$U.Rendering.Volume>(); v.isGlobal = true; v.priority = 1000; var p = $U.ScriptableObject.CreateInstance<$U.Rendering.VolumeProfile>(); var fb = p.Add<ElBosque.Rendering.FocusBlur>(false); fb.intensity.Override(0f); v.sharedProfile = p; return \"volumen temporal\";" 30
# LIMPIO=1: sin los reflejos, la vida ni el clima de Codex (capturas deterministas para comparar píxel a píxel).
[ "${LIMPIO:-0}" = 1 ] && ev "ElBosque.Rendering.ReflectionSurface.Quality = ElBosque.Rendering.ReflectionSurface.QualityLevel.Off; ElBosque.Ambient.VidaAmbiental.Activada = false; ElBosque.Weather.ClimaRegional.Activo = false; return \"limpio\";" 30
log "== $TAREA $(date '+%F %T')"

IFS='|' read -r PX PZ PG <<< "${POS:-0|-6|0}"
case "$TAREA" in
posiciones)
  ev "var sb = new System.Text.StringBuilder(\"gato \" + $CAT.transform.position); foreach (var z in ElBosque.Cameras.CameraZone.All) sb.Append(\" | zona \" + z.name + \" \" + z.GetComponent<$U.BoxCollider>().bounds.center + \" aire=\" + z.OpenAir); foreach (var p in $U.Object.FindObjectsByType<ElBosque.Interaction.InspectionPoint>($U.FindObjectsInactive.Exclude)) sb.Append(\" | ins \" + p.name + \" \" + p.ActorPosition); return sb.ToString();" 60 | tr '|' '\n' | tee -a "$AQUI/salida/$TAREA.txt"
  ;;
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
iso)
  # Cámara quieta (foco fijo del rig ISO) y el gato de abajo arriba de la pantalla, a lo largo de la vista (azimut 45°).
  lleva "$PX" "$PZ" 45
  ev "$U.Object.FindAnyObjectByType<ElBosque.Cameras.CameraRigISO>().OverrideFocus(new $U.Vector3(${PX}f, 0.45f, ${PZ}f)); return \"foco fijo\";" 30 >/dev/null
  sleep 3
  ev "$PRE var sb = new System.Text.StringBuilder(); float[] pasos = { -5.5f, -4f, -2.5f, -1f, 0.5f, 2f, 3.5f, 5f };
    for (int n = 0; n < pasos.Length; n++) { cat.Teleport(new $U.Vector3(${PX}f + pasos[n] * 0.7071f, 0.05f, ${PZ}f + pasos[n] * 0.7071f), $U.Quaternion.Euler(0f, 45f, 0f));
      fb.intensity.Override(1f); Cap(\"iso_con_\" + n, 1280, 720); fb.intensity.Override(0f); Cap(\"iso_sin_\" + n, 1280, 720);
      sb.Append(n + \"|\" + pasos[n] + \"|\" + Caja(1280, 720) + \"|\" + Foco() + \";\"); }
    $U.Object.FindAnyObjectByType<ElBosque.Cameras.CameraRigISO>().OverrideFocus(null); return sb.ToString();" 120 | tr ';' '\n' > "$CRUDO/iso_cajas.txt"
  while IFS='|' read -r n paso caja foco; do
    [ -z "$caja" ] && continue
    read -r bx by bw bh <<< "$caja"
    d=$(magick compare -metric AE "$CRUDO/iso_con_$n.png[${bw}x${bh}+${bx}+${by}]" "$CRUDO/iso_sin_$n.png[${bw}x${bh}+${bx}+${by}]" null: 2>&1)
    log "fotograma $n (gato a $paso m del foco a lo largo del suelo): caja ${bw}x${bh}+${bx}+${by}: $d píxeles distintos con/sin | $foco"
  done < "$CRUDO/iso_cajas.txt"
  magick montage "$CRUDO"/iso_con_{0..7}.png -tile 4x2 -geometry 960x540+4+4 -background '#222' "$ARTE/iso_gato_cruza_con.jpg"
  magick montage "$CRUDO"/iso_sin_{0..7}.png -tile 4x2 -geometry 960x540+4+4 -background '#222' "$ARTE/iso_gato_cruza_sin.jpg"
  log "tiras: $ARTE/iso_gato_cruza_con.jpg y _sin.jpg"
  ;;
ins)
  # INS en el punto PUNTO=<nombre> (o el primero que haya) y TER en la zona ZONA=<nombre>.
  log "$(ev "ElBosque.Interaction.InspectionPoint p = null; foreach (var q in $U.Object.FindObjectsByType<ElBosque.Interaction.InspectionPoint>($U.FindObjectsInactive.Exclude)) if (p == null || q.name == \"${PUNTO}\") p = q; $CAT.Teleport(p.ActorPosition, $U.Quaternion.LookRotation(p.ActorForward)); System.AppDomain.CurrentDomain.SetData(\"dsf_ins\", p); return \"ins \" + p.name;" 30)"
  sleep 2
  log "$(ev "var p = (ElBosque.Interaction.InspectionPoint)System.AppDomain.CurrentDomain.GetData(\"dsf_ins\"); return \"pedida \" + $DIR.RequestInspection(p);" 30)"
  sleep 3
  log "$(ev "$PRE var d = $DIR; string m = d.Target + \" transicion \" + d.IsTransitioning; fb.intensity.Override(1f); Cap(\"ins_con\", 1920, 1080); string f = Foco(); fb.intensity.Override(0f); Cap(\"ins_sin\", 1920, 1080); d.CloseInspection(); return \"modo \" + m + \" | \" + f;" 120)"
  sleep 2
  log "$(ev "ElBosque.Cameras.CameraZone z = null; foreach (var q in ElBosque.Cameras.CameraZone.All) if (z == null || q.name == \"${ZONA}\") z = q; var b = z.GetComponent<$U.BoxCollider>().bounds; $CAT.Teleport(new $U.Vector3(b.center.x, b.min.y + 0.05f, b.center.z), $U.Quaternion.Euler(0f, z.BaseYaw, 0f)); return \"ter \" + z.name;" 30)"
  sleep 3
  log "$(ev "$PRE var d = $DIR; string m = d.Target + \" transicion \" + d.IsTransitioning; fb.intensity.Override(1f); Cap(\"ter_con\", 1920, 1080); string f = Foco(); fb.intensity.Override(0f); Cap(\"ter_sin\", 1920, 1080); return \"modo \" + m + \" | \" + f;" 120)"
  magick montage "$CRUDO/ins_sin.png" "$CRUDO/ins_con.png" -tile 2x1 -geometry 1280x720+4+4 -background '#222' "$ARTE/ins_sin_con.jpg"
  magick montage "$CRUDO/ter_sin.png" "$CRUDO/ter_con.png" -tile 2x1 -geometry 1280x720+4+4 -background '#222' "$ARTE/ter_sin_con.jpg"
  log "tiras: $ARTE/ins_sin_con.jpg y $ARTE/ter_sin_con.jpg (izquierda sin, derecha con)"
  ;;
noche)
  lleva "$PX" "$PZ" "$PG"
  ev "$U.Object.FindAnyObjectByType<ElBosque.Core.TimeOfDay>().Apply(ElBosque.Core.TimeOfDay.Phase.Night); return \"noche\";" 30 >/dev/null
  sleep 3
  log "$(ev "$PRE fb.intensity.Override(0f); Cap(\"noche_sin\", 1920, 1080); fb.intensity.Override(1f); fb.highlightBoost.Override(0f); Cap(\"noche_con\", 1920, 1080); fb.highlightBoost.Override(${BRILLO:-1.5}f); Cap(\"noche_brillos\", 1920, 1080); return Foco();" 120)"
  magick montage "$CRUDO/noche_sin.png" "$CRUDO/noche_con.png" "$CRUDO/noche_brillos.png" -tile 3x1 -geometry 1280x720+4+4 -background '#222' "$ARTE/noche_faroles.jpg"
  log "tira: $ARTE/noche_faroles.jpg (sin, con, con brillos ${BRILLO:-1.5})"
  ;;
fases)
  lleva "$PX" "$PZ" "$PG"; sleep 3
  log "$(ev "$PRE var t = $U.Object.FindAnyObjectByType<ElBosque.Core.TimeOfDay>(); foreach (var f in new[] { ElBosque.Core.TimeOfDay.Phase.Evening, ElBosque.Core.TimeOfDay.Phase.Night, ElBosque.Core.TimeOfDay.Phase.Dawn }) { t.Apply(f); fb.intensity.Override(1f); Cap(\"fase_\" + f + \"_con\", 1280, 720); fb.intensity.Override(0f); Cap(\"fase_\" + f + \"_sin\", 1280, 720); } t.Apply(ElBosque.Core.TimeOfDay.Phase.Evening); return Foco();" 120)"
  magick montage "$CRUDO"/fase_{Evening,Night,Dawn}_sin.png "$CRUDO"/fase_{Evening,Night,Dawn}_con.png -tile 3x2 -geometry 960x540+4+4 -background '#222' "$ARTE/fases_sin_con.jpg"
  log "tira: $ARTE/fases_sin_con.jpg (arriba sin: tarde, noche, amanecer; abajo con)"
  ;;
coste)
  lleva "$PX" "$PZ" "$PG"; sleep 3
  log "$(ev 'return "gpuRecorder=" + UnityEngine.SystemInfo.supportsGpuRecorder + " vista de juego " + UnityEngine.Screen.width + "x" + UnityEngine.Screen.height + " " + UnityEngine.SystemInfo.graphicsDeviceName;' 30)"
  # Renders síncronos a 1920×1080 (cada uno espera a la GPU: CPU + GPU en serie), en bloques alternos sin / con
  # dentro de una sola evaluación (misma escena, mismo fotograma de Play). Mediana por render.
  log "$(ev "$PRE var rt = new $U.RenderTexture(1920, 1080, 24); var px = new $U.Texture2D(1, 1, $U.TextureFormat.RGBA32, false); var old = cam.targetTexture; cam.targetTexture = rt; var sin = new System.Collections.Generic.List<double>(); var con = new System.Collections.Generic.List<double>();
    for (int ronda = 0; ronda < 8; ronda++) for (int modo = 0; modo < 2; modo++) { fb.intensity.Override(modo); var l = modo == 0 ? sin : con; for (int i = 0; i < 10; i++) { var sw = System.Diagnostics.Stopwatch.StartNew(); cam.Render(); $U.RenderTexture.active = rt; px.ReadPixels(new $U.Rect(0, 0, 1, 1), 0, 0); px.Apply(); $U.RenderTexture.active = null; if (i > 1) l.Add(sw.Elapsed.TotalMilliseconds); } }
    cam.targetTexture = old; rt.Release(); $U.Object.Destroy(px); sin.Sort(); con.Sort();
    return \"render 1920x1080 (CPU+GPU en serie, mediana de \" + sin.Count + \"): sin \" + sin[sin.Count / 2].ToString(\"0.00\") + \" ms, con \" + con[con.Count / 2].ToString(\"0.00\") + \" ms; p25 sin \" + sin[sin.Count / 4].ToString(\"0.00\") + \" con \" + con[con.Count / 4].ToString(\"0.00\") + \"; p90 sin \" + sin[(int)(sin.Count * 0.9)].ToString(\"0.00\") + \" con \" + con[(int)(con.Count * 0.9)].ToString(\"0.00\");" 240)"
  # GPU de cada pase en la vista de juego (a su resolución), con los Recorder de los muestreadores de los pases.
  intensidad 1
  ev "foreach (var n in new[] { \"Desenfoque · reducción\", \"Desenfoque · discos\", \"Desenfoque · filtro\", \"Desenfoque · composición\" }) $U.Profiling.Recorder.Get(n).enabled = true; return \"ok\";" 30 >/dev/null
  sleep 2
  for i in 1 2 3 4 5 6; do
    log "$(ev "string d = \"\"; double t = 0; foreach (var n in new[] { \"Desenfoque · reducción\", \"Desenfoque · discos\", \"Desenfoque · filtro\", \"Desenfoque · composición\" }) { var r = $U.Profiling.Recorder.Get(n); t += r.gpuElapsedNanoseconds / 1e6; d += \" \" + n.Substring(13) + \"=\" + (r.gpuElapsedNanoseconds / 1e6).ToString(\"0.000\") + \"(\" + r.gpuSampleBlockCount + \")\"; } return \"GPU vista de juego \" + $U.Screen.width + \"x\" + $U.Screen.height + \": total \" + t.ToString(\"0.000\") + \" ms;\" + d;" 30)"
    sleep 1
  done
  ;;
final)
  # TER en la cabaña (ZONA), noche en ISO con un farol en primer término y otro al fondo, y coste. Una sola toma.
  ev "ElBosque.Cameras.CameraZone z = null; foreach (var q in ElBosque.Cameras.CameraZone.All) if (z == null || q.name == \"${ZONA}\") z = q; var b = z.GetComponent<$U.BoxCollider>().bounds; $CAT.Teleport(new $U.Vector3(b.center.x, b.min.y + 0.05f, b.center.z), $U.Quaternion.Euler(0f, z.BaseYaw, 0f)); return \"ter \" + z.name;" 30 >/dev/null
  sleep 3
  log "$(ev "$PRE var d = $DIR; string m = d.Target + \" transicion \" + d.IsTransitioning; fb.intensity.Override(1f); Cap(\"ter_con\", 1920, 1080); string f = Foco(); fb.intensity.Override(0f); Cap(\"ter_sin\", 1920, 1080); return \"TER: modo \" + m + \" | \" + f;" 120)"
  magick montage "$CRUDO/ter_sin.png" "$CRUDO/ter_con.png" -tile 2x1 -geometry 1280x720+4+4 -background '#222' "$ARTE/ter_sin_con.jpg"
  lleva "$PX" "$PZ" "$PG"
  ev "$U.Object.FindAnyObjectByType<ElBosque.Core.TimeOfDay>().Apply(ElBosque.Core.TimeOfDay.Phase.Night); return \"noche\";" 30 >/dev/null
  sleep 3
  log "$(ev "$PRE fb.intensity.Override(0f); Cap(\"noche_sin\", 1920, 1080); fb.intensity.Override(1f); Cap(\"noche_con\", 1920, 1080); string a = Foco(); fb.isoFarSharp.Override(2f); fb.isoFarRadius.Override(0.7f); fb.isoNearRadius.Override(0.7f); fb.highlightThreshold.Override(1f); fb.highlightBoost.Override(1.5f); Cap(\"noche_perfil\", 1920, 1080); string c = Foco(); fb.isoFarSharp.overrideState = false; fb.isoFarRadius.overrideState = false; fb.isoNearRadius.overrideState = false; fb.highlightThreshold.overrideState = false; fb.highlightBoost.overrideState = false; return \"noche por defecto: \" + a + \" | perfil de noche: \" + c;" 120)"
  magick montage "$CRUDO/noche_sin.png" "$CRUDO/noche_con.png" "$CRUDO/noche_perfil.png" -tile 3x1 -geometry 1280x720+4+4 -background '#222' "$ARTE/noche_faroles.jpg"
  log "tiras: $ARTE/ter_sin_con.jpg y $ARTE/noche_faroles.jpg (sin, valores por defecto, perfil de noche)"
  ev "$U.Object.FindAnyObjectByType<ElBosque.Core.TimeOfDay>().Apply(ElBosque.Core.TimeOfDay.Phase.Evening); return \"tarde\";" 30 >/dev/null
  lleva 0 -3 45; sleep 2
  log "$(ev 'return "gpuRecorder=" + UnityEngine.SystemInfo.supportsGpuRecorder + " vista de juego " + UnityEngine.Screen.width + "x" + UnityEngine.Screen.height + " " + UnityEngine.SystemInfo.graphicsDeviceName;' 30)"
  log "$(ev "$PRE var rt = new $U.RenderTexture(1920, 1080, 24); var px = new $U.Texture2D(1, 1, $U.TextureFormat.RGBA32, false); var old = cam.targetTexture; cam.targetTexture = rt; var sin = new System.Collections.Generic.List<double>(); var con = new System.Collections.Generic.List<double>();
    for (int ronda = 0; ronda < 8; ronda++) for (int modo = 0; modo < 2; modo++) { fb.intensity.Override(modo); var l = modo == 0 ? sin : con; for (int i = 0; i < 10; i++) { var sw = System.Diagnostics.Stopwatch.StartNew(); cam.Render(); $U.RenderTexture.active = rt; px.ReadPixels(new $U.Rect(0, 0, 1, 1), 0, 0); px.Apply(); $U.RenderTexture.active = null; if (i > 1) l.Add(sw.Elapsed.TotalMilliseconds); } }
    cam.targetTexture = old; rt.Release(); $U.Object.Destroy(px); sin.Sort(); con.Sort();
    return \"coste: render 1920x1080 en serie (mediana de \" + sin.Count + \"): sin \" + sin[sin.Count / 2].ToString(\"0.00\") + \" ms, con \" + con[con.Count / 2].ToString(\"0.00\") + \" ms; p25 sin \" + sin[sin.Count / 4].ToString(\"0.00\") + \" con \" + con[con.Count / 4].ToString(\"0.00\") + \"; p90 sin \" + sin[(int)(sin.Count * 0.9)].ToString(\"0.00\") + \" con \" + con[(int)(con.Count * 0.9)].ToString(\"0.00\");" 240)"
  intensidad 1
  ev "foreach (var n in new[] { \"Desenfoque · reducción\", \"Desenfoque · discos\", \"Desenfoque · filtro\", \"Desenfoque · composición\" }) $U.Profiling.Recorder.Get(n).enabled = true; return \"ok\";" 30 >/dev/null
  sleep 2
  for i in 1 2 3 4; do
    log "$(ev "string d = \"\"; double t = 0; foreach (var n in new[] { \"Desenfoque · reducción\", \"Desenfoque · discos\", \"Desenfoque · filtro\", \"Desenfoque · composición\" }) { var r = $U.Profiling.Recorder.Get(n); t += r.gpuElapsedNanoseconds / 1e6; d += \" \" + n.Substring(13) + \"=\" + (r.gpuElapsedNanoseconds / 1e6).ToString(\"0.000\") + \"(\" + r.gpuSampleBlockCount + \")\"; } return \"GPU vista de juego \" + $U.Screen.width + \"x\" + $U.Screen.height + \": total \" + t.ToString(\"0.000\") + \" ms;\" + d;" 30)"
    sleep 1
  done
  ;;
*) echo "Tarea desconocida: $TAREA" ;;
esac
log "consola: $( ( cd "$PROYECTO" && timeout 60 unity command console get --tail 30 --level error 2>&1 | grep -v claude-code-hint | grep -oE '"message":"[^"]{0,200}' | sort | uniq -c | head -6 ) | tr '\n' ' ')"
