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

Func<byte[]> dibuja = () =>
{
    var rt = new RenderTexture(w, h, 24);
    var antes = cam.targetTexture;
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
Action<byte[], string> guarda = (datos, ruta) =>
{
    var img = new Texture2D(w, h, TextureFormat.RGB24, false);
    img.LoadRawTextureData(datos);
    img.Apply();
    File.WriteAllBytes(ruta, ImageConversion.EncodeToPNG(img));
    UnityEngine.Object.Destroy(img);
};

if ("@@IDENTICO@@" != "1")
{
    guarda(dibuja(), archivo);
    return "foto " + archivo;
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
    return $"A=A' (sin feature, dos veces): {repetible} · A=B (feature con intensidad 0): {igual} · píxeles que cambian con intensidad {intensidad}: {cambian} de {w * h}";
}
finally
{
    feature.SetActive(activa);
    v.intensity.value = intensidad;
}
