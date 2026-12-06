// Parámetros sustituidos por medir.sh en una copia efímera. No instala componentes en el proyecto.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Player;
using ElBosque.Rendering;
using Unity.Profiling;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

var inv = CultureInfo.InvariantCulture;
var campos = Encoding.UTF8.GetString(Convert.FromBase64String("@@PARAMETROS@@")).Split('\n');
string salida = campos[0], region = campos[1], punto = campos[2];
float x = float.Parse(campos[3], inv), z = float.Parse(campos[4], inv);
float giro = float.Parse(campos[5], inv), altura = float.Parse(campos[6], inv);
int objetivo = int.Parse(campos[7], inv);
var gato = UnityEngine.Object.FindAnyObjectByType<CatMotor>();
var cam = Camera.main;
var director = cam ? cam.GetComponent<CameraDirector>() : null;
if (!gato || !director) return "Falta el gato o la cámara con CameraDirector";
if (Screen.width != 1920 || Screen.height != 1080) return $"Resolución real {Screen.width}×{Screen.height}";

GameObject zona = null;
if (region == "pantano")
{
    // La pasarela usa ISO de forma natural. En Play reproducimos la cámara TER del ensayo
    // y adelantamos la lluvia hasta la meseta de mojado (0,82).
    var lluvia = UnityEngine.Object.FindAnyObjectByType<ElBosque.Weather.ClimaRegional>();
    var edad = typeof(ElBosque.Weather.ClimaRegional).GetField("edad",
        System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic);
    if (!lluvia || edad == null) return "No se pudo preparar la lluvia de la pasarela";
    edad.SetValue(lluvia, 32f);
    zona = new GameObject("Pasarela TER temporal de medición");
    zona.hideFlags = HideFlags.DontSave;
    zona.AddComponent<CameraZone>().GetComponent<BoxCollider>().size = Vector3.one * 220f;
}

var impactos = Physics.RaycastAll(new Vector3(x, altura + 1.6f, z), Vector3.down, 4f, ~0, QueryTriggerInteraction.Ignore)
    .Where(g => g.normal.y > .6f && !g.collider.transform.IsChildOf(gato.transform))
    .OrderBy(g => Mathf.Abs(g.point.y - altura)).ToArray();
float suelo = impactos.Length == 0 ? altura : impactos[0].point.y;
gato.Teleport(new Vector3(x, suelo + .03f, z), Quaternion.Euler(0, giro, 0));
var dia = UnityEngine.Object.FindAnyObjectByType<TimeOfDay>();
if (region == "valdara" && dia) dia.Apply(TimeOfDay.Phase.Evening);

int vsync = QualitySettings.vSyncCount, limite = Application.targetFrameRate;
QualitySettings.vSyncCount = 0;
Application.targetFrameRate = -1;
var bucle = ProfilerRecorder.StartNew(ProfilerCategory.Internal, "PlayerLoop");
var tiempos = new FrameTiming[1];
var filas = new StringBuilder("fotograma\tfotograma_ms\thilo_render_ms\tbucle_juego_ms\tgame\tescena\totras\n");
var ms = new List<float>(objetivo);
int juegos = 0, escenas = 0, otras = 0, conteoJuego = 0, conteoEscena = 0, conteoOtras = 0;
int ultimo = -1, calentamiento = 0;
double inicio = Time.realtimeSinceStartupAsDouble;
bool terminado = false;
bool unica = true;
float Percentil(float p)
{
    float i = (ms.Count - 1) * p;
    int menor = Mathf.FloorToInt(i);
    return Mathf.Lerp(ms[menor], ms[Math.Min(menor + 1, ms.Count - 1)], i - menor);
}

Action<ScriptableRenderContext, Camera> cuenta = (ctx, c) =>
{
    if (c.cameraType == CameraType.Game) juegos++;
    else if (c.cameraType == CameraType.SceneView) escenas++;
    else otras++;
};
UnityEngine.Events.UnityAction tick = null;
Action<PlayModeStateChange> cambio = null;
void Fin(string error)
{
    if (terminado) return;
    terminado = true;
    Application.onBeforeRender -= tick;
    RenderPipelineManager.beginCameraRendering -= cuenta;
    EditorApplication.playModeStateChanged -= cambio;
    QualitySettings.vSyncCount = vsync;
    Application.targetFrameRate = limite;
    bucle.Dispose();
    if (zona) UnityEngine.Object.Destroy(zona);
    if (error != "") { File.WriteAllText(Path.Combine(salida, "error.txt"), error); return; }
    ms.Sort();
    var stack = VolumeManager.instance.stack;
    var v = stack.GetComponent<VolumetricLight>();
    var d = stack.GetComponent<FocusBlur>();
    File.WriteAllText(Path.Combine(salida, "muestras.tsv"), filas.ToString());
    string cabecera = "region\tpunto\tmodo\tresolucion\tfotogramas\tmediana_ms\tp95_ms\trenders_game\trenders_escena\trenders_otras" +
        "\tuna_camara\tL\tV\tD\tR\tA\tC\tmojado\n";
    var valores = new[] {
        region, punto, director.Target.ToString(), $"{Screen.width}x{Screen.height}", objetivo.ToString(inv),
        Percentil(.5f).ToString("F3", inv), Percentil(.95f).ToString("F3", inv),
        conteoJuego.ToString(inv), conteoEscena.ToString(inv), conteoOtras.ToString(inv), unica.ToString(),
        ElBosque.Lighting.LuzRegional.Nivel.ToString(), v.intensity.value.ToString("F2", inv), d.intensity.value.ToString("F2", inv),
        ReflectionSurface.Quality.ToString(), ElBosque.Ambient.VidaAmbiental.Activada.ToString(),
        ElBosque.Weather.ClimaRegional.Activo.ToString(), Shader.GetGlobalFloat("_ElBosqueMojado").ToString("F2", inv)
    };
    string resumen = Path.Combine(salida, "resumen.tsv");
    File.WriteAllText(resumen + ".tmp", cabecera + string.Join("\t", valores) + "\n");
    File.Move(resumen + ".tmp", resumen);
}
cambio = e => { if (e == PlayModeStateChange.ExitingPlayMode) Fin("La toma acabó antes de recoger las muestras"); };
tick = () =>
{
    if (ultimo == Time.frameCount) return;
    ultimo = Time.frameCount;
    try
    {
        FrameTimingManager.CaptureFrameTimings();
        if (director.Target != CameraDirector.Mode.Ter || director.IsTransitioning || !director.IsCameraSafe)
        {
            calentamiento = 0;
            if (Time.realtimeSinceStartupAsDouble - inicio > 15) Fin("La cámara no se asentó en TER");
        }
        else if (++calentamiento > 60)
        {
            float dt = Time.unscaledDeltaTime * 1000f;
            double hilo = FrameTimingManager.GetLatestTimings(1, tiempos) > 0 ? tiempos[0].cpuRenderThreadFrameTime : double.NaN;
            double bucleMs = bucle.Valid ? bucle.LastValue * .000001 : double.NaN;
            filas.AppendLine(FormattableString.Invariant($"{ms.Count}\t{dt:F4}\t{hilo:F4}\t{bucleMs:F4}\t{juegos}\t{escenas}\t{otras}"));
            unica &= juegos == 1 && escenas == 0 && otras == 0;
            conteoJuego += juegos; conteoEscena += escenas; conteoOtras += otras;
            ms.Add(dt);
            if (ms.Count == objetivo) Fin("");
        }
        juegos = escenas = otras = 0;
    }
    catch (Exception ex) { Fin(ex.ToString()); }
};
EditorApplication.playModeStateChanged += cambio;
RenderPipelineManager.beginCameraRendering += cuenta;
Application.onBeforeRender += tick;
return "Medición iniciada";
