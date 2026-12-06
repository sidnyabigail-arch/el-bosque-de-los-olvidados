// Plantilla de tools/luz/volumetrica/prueba.sh (frente V): no se usa sola. En Play, mide el coste de la luz
// volumétrica dibujando la cámara de juego en una textura de @@W@@×@@H@@ y esperando a la GPU después de cada
// dibujo (lectura de un píxel): el tiempo de un dibujo es CPU + GPU sin solapar, así que la diferencia con y sin
// efecto es una cota superior de su coste de GPU (la CPU del pase es de centésimas de ms).
// Se alternan en ronda «sin», «alta», «media» y «baja» (@@N@@ dibujos de cada una) para que la deriva afecte a todas
// por igual. No hace falta la ventana Game (sin ella Unity no dibuja la cámara de pantalla en Play).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using UnityEngine;
using ElBosque.Rendering;

if (!Application.isPlaying) return "NO PLAY";
int n = @@N@@, w = @@W@@, h = @@H@@;
var cam = Camera.main;
if (cam == null) return "SIN CÁMARA";
var rt = new RenderTexture(w, h, 24);
var pixel = new Texture2D(1, 1, TextureFormat.RGBA32, false);
var antes = cam.targetTexture;
bool enabledAntes = VolumetricLightSettings.Enabled;
var calidadAntes = VolumetricLightSettings.Quality;
string[] nombres = { "sin", "alta", "media", "baja" };
var tiempos = nombres.Select(_ => new List<double>()).ToArray();
var reloj = new Stopwatch();
try
{
    cam.targetTexture = rt;
    for (int i = -4; i < n * 4; i++)
    {
        int k = ((i % 4) + 4) % 4;
        VolumetricLightSettings.Enabled = k != 0;
        VolumetricLightSettings.Quality = k == 1 ? VolumetricLightQuality.High : k == 2 ? VolumetricLightQuality.Medium : VolumetricLightQuality.Low;
        reloj.Restart();
        cam.Render();
        RenderTexture.active = rt;
        pixel.ReadPixels(new Rect(0, 0, 1, 1), 0, 0);
        RenderTexture.active = null;
        reloj.Stop();
        if (i >= 0) tiempos[k].Add(reloj.Elapsed.TotalMilliseconds);
    }
}
finally
{
    cam.targetTexture = antes;
    VolumetricLightSettings.Enabled = enabledAntes;
    VolumetricLightSettings.Quality = calidadAntes;
    rt.Release();
    UnityEngine.Object.Destroy(rt);
    UnityEngine.Object.Destroy(pixel);
}
Func<List<double>, double> mediana = l => { var o = l.OrderBy(x => x).ToList(); return o[o.Count / 2]; };
double sin = mediana(tiempos[0]);
var texto = $"fin · {w}x{h} · {SystemInfo.graphicsDeviceType} · {SystemInfo.graphicsDeviceName} · dibujo sin efecto {sin:0.00} ms (mediana de {n})";
for (int k = 1; k < 4; k++) texto += $" · {nombres[k]} {mediana(tiempos[k]):0.00} ms (+{mediana(tiempos[k]) - sin:0.00})";
AppDomain.CurrentDomain.SetData("volMide", texto);
return texto;
