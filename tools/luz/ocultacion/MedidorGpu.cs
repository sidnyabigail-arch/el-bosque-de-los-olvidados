// Banco temporal. Se compila y carga fuera de Assets con gpu.sh durante su propio Play.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using ElBosque.Cameras;
using ElBosque.Player;
using ElBosque.Rendering;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.Universal;

namespace PruebasOcultacion
{
    public static class MedidorGpu
    {
        [DllImport("RUTA_NATIVA")]
        static extern IntPtr evento();
        [DllImport("RUTA_NATIVA")]
        static extern long muestra(int muestra);
        sealed class Marca : ScriptableRenderPass
        {
            public int id;
            public IntPtr funcion;
            sealed class Datos
            {
                public IntPtr funcion;
                public int id;
            }
            public override void RecordRenderGraph(RenderGraph graph, ContextContainer frame)
            {
                using var b = graph.AddUnsafePass<Datos>("Medición GL de la ocultación", out var d);
                d.funcion = funcion;
                d.id = id;
                b.AllowPassCulling(false);
                b.AllowGlobalStateModification(true);
                b.SetRenderFunc(static (Datos m, UnsafeGraphContext c) =>
                                    CommandBufferHelpers.GetNativeCommandBuffer(c.cmd).IssuePluginEvent(m.funcion, m.id));
            }
        }
        static readonly bool[] Activo = { true, false, false, true, true, false };
        public static string Inicia(string salida)
        {
            if (SystemInfo.graphicsDeviceType != GraphicsDeviceType.OpenGLCore)
                return "Se requiere OpenGLCore";
            var native = evento();
            // El contorno, el volumen y el desenfoque permanecen iguales en los seis bloques.
            // La diferencia de medianas aísla los pases de fantasma de ese mismo intervalo.
            var start = new Marca { funcion = native,
                                    renderPassEvent = (RenderPassEvent)((int)RenderPassEvent.BeforeRenderingPostProcessing - 1) };
            var end = new Marca { funcion = native,
                                  renderPassEvent = (RenderPassEvent)((int)RenderPassEvent.BeforeRenderingPostProcessing + 1) };
            var camera = Camera.main;
            var fader = camera.GetComponent<OcclusionFader>();
            var director = camera.GetComponent<CameraDirector>();
            var cat = UnityEngine.Object.FindAnyObjectByType<CatMotor>();
            var moving = (List<IsoOccluder>)typeof(GhostFeature)
                             .GetField("Moving", BindingFlags.Static | BindingFlags.NonPublic)
                             .GetValue(null);
            var freeze = new List<IsoOccluder>();
            var tree = UnityEngine.Object.FindObjectsByType<IsoOccluder>()
                           .OrderBy(g => (g.transform.position - new Vector3(-3, 0, -5)).sqrMagnitude)
                           .First();
            cat.Teleport(new Vector3(-1.49f, .03f, -.96f), Quaternion.identity);
            director.enabled = false;
            camera.ResetProjectionMatrix();
            camera.orthographic = true;
            camera.orthographicSize = 4.75f;
            camera.transform.SetPositionAndRotation(cat.transform.position + Vector3.up * .5f -
                                                        (Quaternion.Euler(35, 45, 0) * Vector3.forward) * 40,
                                                    Quaternion.Euler(35, 45, 0));
            int frames = 0, toma = -1;
            var dom = AppDomain.CurrentDomain;
            var ruta = Path.Combine(salida, "gpu-gl.tsv");
            void Fija(bool activa)
            {
                if (activa)
                {
                    foreach (var o in freeze)
                        if (o && !moving.Contains(o))
                            moving.Add(o);
                    freeze.Clear();
                }
                else if (moving.Count > 0)
                {
                    freeze.AddRange(moving);
                    moving.Clear();
                }
            }
            void Gancho(ScriptableRenderContext c, Camera view)
            {
                if (view != camera)
                    return;
                try
                {
                    frames++;
                    fader.Tick(true);
                    if (frames < 65)
                        return;
                    if (toma < 0 && (!tree.IsHidden || tree.OpacityOfCrown > .31f))
                        throw new InvalidOperationException("copa sin asentar");
                    toma++;
                    const int porBloque = 120;
                    int bloque = toma / porBloque;
                    var renderer = view.GetUniversalAdditionalCameraData().scriptableRenderer;
                    if (bloque < Activo.Length)
                        Fija(Activo[bloque]);
                    if (toma <= Activo.Length * porBloque + 24)
                    {
                        start.id = toma * 2;
                        end.id = toma * 2 + 1;
                        renderer.EnqueuePass(start);
                        renderer.EnqueuePass(end);
                        return;
                    }
                    var buf = new System.Text.StringBuilder("bloque\tfantasmas\tfotograma\tGPU_ms\tresolucion\n");
                    for (int i = 0; i < Activo.Length * porBloque; i++)
                    {
                        if (i % porBloque < 12)
                            continue;
                        long ns = muestra(i);
                        if (ns >= 0)
                            buf.AppendLine(FormattableString.Invariant(
                                $"{i/porBloque}\t{Activo[i/porBloque]}\t{i}\t{ns*.000001:F6}\t{view.pixelWidth}x{view.pixelHeight}"));
                    }
                    File.WriteAllText(ruta, buf.ToString());
                    end.id = -1;
                    renderer.EnqueuePass(end);
                    Fija(true);
                    Composicion.Inicia(salida, view, cat, tree);
                    RenderPipelineManager.beginCameraRendering -= Gancho;
                    return;
                }
                catch (Exception ex)
                {
                    dom.SetData("luzEstado", "error " + ex.Message);
                }
                Fija(true);
                director.enabled = true;
                RenderPipelineManager.beginCameraRendering -= Gancho;
            }
            RenderPipelineManager.beginCameraRendering += Gancho;
            dom.SetData("luzEstado", "midiendo GPU");
            return "programada";
        }
    }
    // Combinación de integración en un volumen de prueba del Play, sin editar el proyecto.
    internal static class Composicion
    {
        public static void Inicia(string salida, Camera camera, CatMotor cat, IsoOccluder tree)
        {
            var go = new GameObject("Volumen de la prueba conjunta");
            var volume = go.AddComponent<Volume>();
            volume.isGlobal = true;
            volume.priority = 10000;
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            volume.sharedProfile = profile;
            var v = profile.Add<VolumetricLight>();
            v.intensity.Override(.65f);
            v.density.Override(.035f);
            var d = profile.Add<FocusBlur>();
            d.intensity.Override(.8f);
            var enemy = UnityEngine.Object.FindObjectsByType<ElBosque.Combat.Corteza>(FindObjectsInactive.Include).First();
            var body = (Transform) new UnityEditor.SerializedObject(enemy).FindProperty("body").objectReferenceValue;
            var model = UnityEngine.Object.Instantiate(body.gameObject);
            model.name = "Corteza de prueba (modelo del encuentro)";
            model.SetActive(true);
            model.transform.position = cat.transform.position - camera.transform.right * .95f;
            model.transform.rotation =
                Quaternion.LookRotation(-new Vector3(camera.transform.forward.x, 0, camera.transform.forward.z));
            var visuals = model.GetComponentsInChildren<Renderer>();
            var lowest = visuals.Min(r => r.bounds.min.y);
            model.transform.position += Vector3.up * (cat.transform.position.y - lowest);
            var rendererData =
                UnityEditor.AssetDatabase.LoadAssetAtPath<ScriptableRendererData>("Assets/Settings/PC_Renderer.asset");
            string features = string.Join(",", rendererData.rendererFeatures.Where(f => f && f.isActive).Select(f => f.name));
            var salidaPng = Path.Combine(salida, "composicion.png");
            int cuenta = 0;
            void Mira(ScriptableRenderContext context, Camera view)
            {
                if (view != camera)
                    return;
                if (++cuenta == 12)
                {
                    var stack = VolumeManager.instance.stack;
                    var focus = stack.GetComponent<FocusBlur>();
                    var volum = stack.GetComponent<VolumetricLight>();
                    var csv = "features_activas\tpostprocesado\tV_calidad\tV_intensidad\tD_calidad\tD_intensidad\topacidad_" +
                              "madera\topacidad_copa\tmodelo_enemigo\n";
                    csv += string.Join("\t", features, view.GetUniversalAdditionalCameraData().renderPostProcessing,
                                       VolumetricLightSettings.Quality, volum.intensity.value, FocusBlurSettings.Quality,
                                       focus.intensity.value, tree.OpacityOfBody, tree.OpacityOfCrown, model.name) +
                           "\n";
                    File.WriteAllText(Path.Combine(salida, "composicion.tsv"), csv);
                    ScreenCapture.CaptureScreenshot(salidaPng);
                }
                if (cuenta <= 18 || !File.Exists(salidaPng) && cuenta < 90)
                    return;
                RenderPipelineManager.endCameraRendering -= Mira;
                UnityEngine.Object.Destroy(go);
                UnityEngine.Object.Destroy(profile);
                UnityEngine.Object.Destroy(model);
                AppDomain.CurrentDomain.SetData("luzEstado", File.Exists(salidaPng) ? "fin 1" : "error captura de composición");
            }
            RenderPipelineManager.endCameraRendering += Mira;
        }
    }
}
