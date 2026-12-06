// Plantilla de tools/luz/volumetrica/prueba.sh (frente V): no se usa sola. En Play, dibuja la cámara de juego en una
// textura de @@W@@×@@H@@ (con posprocesado y features, sin interfaz) y la guarda en @@ARCHIVO@@ (.png).
// Con @@IDENTICO@@ = 1, además, en el mismo fotograma (sin que avance nada):
//   A = feature «Luz volumétrica» apagada en el renderer; B = feature encendida e intensidad 0;
//   C = intensidad del volumen de prueba. Compara A y B byte a byte y cuenta los píxeles que cambian de A a C.
using System;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using ElBosque.Rendering;

if (!Application.isPlaying) return "NO PLAY";
int w = @@W@@, h = @@H@@;
string archivo = "@@ARCHIVO@@";
Directory.CreateDirectory(Path.GetDirectoryName(archivo));
var cam = Camera.main;
if (cam == null) return "SIN CÁMARA";

// Los reflejos envían su malla en LateUpdate y la cola se vacía al acabar cada cámara: se vuelve a enviar antes de
// cada dibujo (y el primero, que gasta la cola del fotograma, se tira). Así las tomas del mismo fotograma son comparables.
var reflejos = UnityEngine.Object.FindObjectsByType<ReflectionSurface>();
var envia = typeof(ReflectionSurface).GetMethod("LateUpdate", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic);
Action envio = () => { foreach (var r in reflejos) if (r.isActiveAndEnabled) envia.Invoke(r, null); };
Func<byte[]> dibuja = () =>
{
    var rt = new RenderTexture(w, h, 24);
    var antes = cam.targetTexture;
    envio();
    cam.targetTexture = rt;
    cam.Render();
    cam.targetTexture = antes;
    RenderTexture.active = rt;
    var img = new Texture2D(w, h, TextureFormat.RGB24, false);
    img.ReadPixels(new Rect(0, 0, w, h), 0, 0);
    img.Apply();
    RenderTexture.active = null;
    byte[] datos = img.GetRawTextureData();
    UnityEngine.Object.Destroy(img);
    rt.Release();
    UnityEngine.Object.Destroy(rt);
    return datos;
};
// Contraste de la imagen (sRGB, 0–255): media, desviación y percentil 2 de la luminancia, y saturación media.
Func<byte[], string> contraste = d =>
{
    var hist = new int[256]; double m = 0, m2 = 0, sat = 0; int n = d.Length / 3;
    for (int i = 0; i < d.Length; i += 3)
    {
        double l = .2126 * d[i] + .7152 * d[i + 1] + .0722 * d[i + 2];
        m += l; m2 += l * l; hist[(int)l]++;
        int mx = Math.Max(d[i], Math.Max(d[i + 1], d[i + 2])), mn = Math.Min(d[i], Math.Min(d[i + 1], d[i + 2]));
        if (mx > 0) sat += (mx - mn) / (double)mx;
    }
    m /= n; int ac = 0, p2 = 0; while (p2 < 255 && (ac += hist[p2]) < n / 50) p2++;
    return $"media {m:0.0} desv {Math.Sqrt(m2 / n - m * m):0.0} p2 {p2} sat {100 * sat / n:0.0} %";
};
Action<byte[], string> guarda = (datos, ruta) =>
{
    var img = new Texture2D(w, h, TextureFormat.RGB24, false);
    img.LoadRawTextureData(datos);
    img.Apply();
    File.WriteAllBytes(ruta, ImageConversion.EncodeToPNG(img));
    UnityEngine.Object.Destroy(img);
};

var director = UnityEngine.Object.FindAnyObjectByType<ElBosque.Cameras.CameraDirector>();
string modo = " · cámara " + (director != null ? director.Target.ToString() : "?") + (cam.orthographic ? " ortográfica" : " perspectiva");
if ("@@IDENTICO@@" != "1")
{
    guarda(dibuja(), archivo);
    return "foto " + archivo + modo;
}

var renderer = UnityEditor.AssetDatabase.LoadAssetAtPath<ScriptableRendererData>("Assets/Settings/PC_Renderer.asset");
VolumetricLightFeature feature = null;
foreach (var f in renderer.rendererFeatures) if (f is VolumetricLightFeature vf) feature = vf;
if (feature == null) return "LA FEATURE NO ESTÁ EN PC_Renderer";
var go = GameObject.Find("Prueba luz volumétrica (temporal)");
VolumetricLight v = null;
if (go == null || !go.GetComponent<Volume>().sharedProfile.TryGet(out v)) return "SIN VOLUMEN DE PRUEBA";
bool activa = feature.isActive;
float intensidad = v.intensity.value;
try
{
    feature.SetActive(false);
    dibuja();
    byte[] a = dibuja();
    byte[] a2 = dibuja();
    feature.SetActive(true);
    v.intensity.value = 0f;
    byte[] b = dibuja();
    v.intensity.value = intensidad;
    byte[] c = dibuja();
    bool repetible = a.Length == a2.Length && System.Linq.Enumerable.SequenceEqual(a, a2);
    bool igual = a.Length == b.Length && System.Linq.Enumerable.SequenceEqual(a, b);
    int cambian = 0;
    for (int i = 0; i < a.Length; i += 3) if (a[i] != c[i] || a[i + 1] != c[i + 1] || a[i + 2] != c[i + 2]) cambian++;
    guarda(a, archivo.Replace(".png", "_sin.png"));
    guarda(c, archivo);
    return $"A=A' (sin feature, dos veces): {repetible} · A=B (feature con intensidad 0): {igual} · píxeles que cambian con intensidad {intensidad}: {cambian} de {w * h} · sin: {contraste(a)} · con: {contraste(c)}" + modo + (director != null && director.IsTransitioning ? " EN TRANSICIÓN" : "");
}
finally
{
    feature.SetActive(activa);
    v.intensity.value = intensidad;
}
