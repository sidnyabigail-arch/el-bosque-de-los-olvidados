#!/usr/bin/env bash
# Frente D (desenfoque de maqueta): una toma de Unity, fuera de Play, para
#   1. refrescar y compilar (FocusBlur*.cs, Desenfoque.shader, el getter de CameraDirector);
#   2. compilar los cuatro pases del sombreador en el Editor real y listar sus mensajes;
#   3. dar de alta la feature con LuzRenderer.Asegura<FocusBlurFeature>("Desenfoque") y fijarle el sombreador;
#   4. anotar (sin Play) posiciones útiles de Valdara si es la escena abierta.
# Antes: tools/region/compila.sh tiene que imprimir 4. No cambia de escena ni guarda escenas.
source "$(dirname "$0")/../../region/comun.sh"
SALIDA="$(dirname "$0")/salida"; mkdir -p "$SALIDA"
turno_unity
unity_libre || { echo "Unity está en Play o no responde: no toco nada"; exit 1; }

echo "== refresco"
ev 'UnityEditor.AssetDatabase.Refresh(UnityEditor.ImportAssetOptions.ForceSynchronousImport); return "ok";' 240
for i in $(seq 1 90); do
  r=$(ev 'return (UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isUpdating) ? "ocupado" : "libre";' 30)
  [ "$r" = libre ] && break; sleep 2
done
echo "compilación fallida: $(ev 'return UnityEditor.EditorUtility.scriptCompilationFailed.ToString();' 30)"
echo "tipo cargado: $(ev 'return (System.Type.GetType("ElBosque.Rendering.FocusBlurFeature, ElBosque.Runtime") != null).ToString();' 30)"

echo "== sombreador"
ev '
var s = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Shader>("Assets/_Project/Shaders/Luz/Desenfoque.shader");
if (s == null) return "no se encuentra el sombreador";
bool asincrono = UnityEditor.ShaderUtil.allowAsyncCompilation;
UnityEditor.ShaderUtil.allowAsyncCompilation = false;
var m = new UnityEngine.Material(s);
var rt = new UnityEngine.RenderTexture(64, 64, 0, UnityEngine.RenderTextureFormat.ARGBHalf);
for (int i = 0; i < m.passCount; i++) { UnityEditor.ShaderUtil.CompilePass(m, i, true); UnityEngine.Graphics.Blit(null, rt, m, i); }
UnityEditor.ShaderUtil.allowAsyncCompilation = asincrono;
var sb = new System.Text.StringBuilder();
foreach (var msg in UnityEditor.ShaderUtil.GetShaderMessages(s)) sb.Append(" | " + msg.severity + " " + msg.platform + " l." + msg.line + ": " + msg.message);
rt.Release(); UnityEngine.Object.DestroyImmediate(m);
return "error=" + UnityEditor.ShaderUtil.ShaderHasError(s) + " soportado=" + s.isSupported + " pases=" + s.passCount + " api=" + UnityEngine.SystemInfo.graphicsDeviceType + " mensajes=" + UnityEditor.ShaderUtil.GetShaderMessageCount(s) + sb;' 180

echo "== alta de la feature"
ev '
var f = ElBosque.EditorTools.LuzRenderer.Asegura<ElBosque.Rendering.FocusBlurFeature>(ElBosque.EditorTools.LuzRenderer.Desenfoque);
var s = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Shader>("Assets/_Project/Shaders/Luz/Desenfoque.shader");
if (f.BlurShader != s) { f.BlurShader = s; ElBosque.EditorTools.LuzRenderer.Guarda(f); }
return ElBosque.EditorTools.LuzRenderer.Informe().Replace("\n", " / ") + " / sombreador=" + (f.BlurShader != null ? f.BlurShader.name : "ninguno");' 120

echo "== escena y posiciones"
ev '
var sc = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
var sb = new System.Text.StringBuilder(sc.path + (sc.isDirty ? " (con cambios)" : ""));
if (!sc.path.EndsWith("/Valdara.unity")) return sb.ToString();
var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
if (cat != null) sb.Append(" | gato " + cat.transform.position);
foreach (var z in UnityEngine.Object.FindObjectsByType<ElBosque.Cameras.CameraZone>(UnityEngine.FindObjectsInactive.Exclude))
  sb.Append(" | zona " + z.name + " " + z.GetComponent<UnityEngine.BoxCollider>().bounds.center + " aire=" + z.OpenAir);
foreach (var p in UnityEngine.Object.FindObjectsByType<ElBosque.Interaction.InspectionPoint>(UnityEngine.FindObjectsInactive.Exclude))
  sb.Append(" | ins " + p.name + " " + p.ActorPosition);
int n = 0;
foreach (var l in UnityEngine.Object.FindObjectsByType<UnityEngine.Light>(UnityEngine.FindObjectsInactive.Include))
  if (l.type == UnityEngine.LightType.Point && n++ < 40) sb.Append(" | luz " + l.name + " " + l.transform.position);
return sb.ToString();' 60 | tr '|' '\n' > "$SALIDA/posiciones.txt"
head -c 3000 "$SALIDA/posiciones.txt"; echo
echo "== consola (errores)"
( cd "$PROYECTO" && timeout 60 unity command console get --tail 40 --level error 2>&1 | grep -v claude-code-hint | grep -oE '"message":"[^"]{0,240}' | sort | uniq -c | head -12 )
