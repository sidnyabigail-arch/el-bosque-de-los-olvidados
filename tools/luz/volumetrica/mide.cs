// Plantilla de tools/luz/volumetrica/prueba.sh (frente V): no se usa sola. En Play, pone un gancho en
// Application.onBeforeRender que mide @@N@@ fotogramas con la luz volumétrica y @@N@@ sin ella (interruptor
// VolumetricLightSettings.Enabled), alternando en tandas de 30 para que lo demás que cambie afecte igual a las dos.
// Por fotograma: tiempo de GPU del pase (Recorder «Luz volumétrica», que suma sus cuatro pasadas), tiempo de GPU
// del fotograma (FrameTimingManager) y Time.unscaledDeltaTime. Deja el resultado en AppDomain «volMide».
// Se descartan los fotogramas en que otro `script eval` carga un ensamblado (y el siguiente).
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Profiling;
using ElBosque.Rendering;

if (!Application.isPlaying) return "NO PLAY";
var d = AppDomain.CurrentDomain;
var viejo = d.GetData("volMideCb") as UnityEngine.Events.UnityAction;
if (viejo != null) Application.onBeforeRender -= viejo;
int n = @@N@@;
var rec = Recorder.Get("Luz volumétrica");
rec.enabled = true;
var conGpu = new List<double>(); var conFrame = new List<double>(); var conDt = new List<double>();
var sinFrame = new List<double>(); var sinDt = new List<double>();
var timings = new FrameTiming[1];
int frame = 0, sucio = -10;
long cargas = 0, cargasVistas = 0;
AssemblyLoadEventHandler alCargar = (s, e) => System.Threading.Interlocked.Increment(ref cargas);
d.AssemblyLoad += alCargar;
bool enabledAntes = VolumetricLightSettings.Enabled;
d.SetData("volMide", "midiendo");
UnityEngine.Events.UnityAction cb = null;
cb = () =>
{
    try
    {
        frame++;
        FrameTimingManager.CaptureFrameTimings();
        double gpuFrame = FrameTimingManager.GetLatestTimings(1, timings) > 0 ? timings[0].gpuFrameTime : -1;
        double dt = Time.unscaledDeltaTime * 1000.0;
        long c = System.Threading.Interlocked.Read(ref cargas);
        if (c != cargasVistas) { cargasVistas = c; sucio = frame; }
        bool valido = frame > 3 && frame - sucio > 2;
        // Tandas de 30: 0 = con, 1 = sin. Los 3 primeros de cada tanda no cuentan (el cambio se nota al siguiente).
        int tanda = (frame / 30) % 2;
        bool asentado = frame % 30 >= 3;
        if (valido && asentado)
        {
            if (tanda == 0 && conDt.Count < n)
            {
                conDt.Add(dt);
                if (gpuFrame > 0) conFrame.Add(gpuFrame);
                if (rec.isValid && rec.gpuSampleBlockCount > 0) conGpu.Add(rec.gpuElapsedNanoseconds / 1e6);
            }
            else if (tanda == 1 && sinDt.Count < n)
            {
                sinDt.Add(dt);
                if (gpuFrame > 0) sinFrame.Add(gpuFrame);
            }
        }
        VolumetricLightSettings.Enabled = tanda == 0;
        if ((conDt.Count >= n && sinDt.Count >= n) || frame > n * 8)
        {
            Application.onBeforeRender -= cb;
            d.AssemblyLoad -= alCargar;
            VolumetricLightSettings.Enabled = enabledAntes;
            Func<List<double>, string> med = l =>
            {
                if (l.Count == 0) return "-";
                var o = l.OrderBy(x => x).ToList();
                return o[o.Count / 2].ToString("0.000") + " (p95 " + o[(int)Math.Min(o.Count - 1, Math.Floor(o.Count * 0.95))].ToString("0.000") + ", n " + o.Count + ")";
            };
            d.SetData("volMide", "fin · " + Screen.width + "x" + Screen.height + " · GPU del pase: " + med(conGpu) +
                " · GPU del fotograma con: " + med(conFrame) + " · sin: " + med(sinFrame) +
                " · fotograma con: " + med(conDt) + " · sin: " + med(sinDt) +
                " · gpuRecorder " + SystemInfo.supportsGpuRecorder + " · " + SystemInfo.graphicsDeviceType);
        }
    }
    catch (Exception e)
    {
        Application.onBeforeRender -= cb;
        d.AssemblyLoad -= alCargar;
        VolumetricLightSettings.Enabled = enabledAntes;
        d.SetData("volMide", "error " + e.Message);
    }
};
Application.onBeforeRender += cb;
d.SetData("volMideCb", cb);
return "medida puesta (" + Screen.width + "x" + Screen.height + ")";
