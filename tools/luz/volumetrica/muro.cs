// Control del halo tras un muro opaco (frente V; acción «cs muro.cs» de un guion de prueba.sh). Repite el de la
// revisión de Codex (muro de 30 × 30 × 0,5 m, farol de alcance 5 medio metro detrás, 768 × 432, HDR) y añade:
// perspectiva y proyección mixta, un foco ancho y otro estrecho, límite de alcance, farol fuera de pantalla,
// poste fino y bordes que pasan por delante con movimiento subpíxel. Todo es temporal, en una capa aparte y a 950 m de altura.
using System;
using System.Globalization;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using ElBosque.Rendering;

if (!Application.isPlaying) return "NO PLAY";
const int layer = 2, W = 768, H = 432;
const float y = 950f;
var inv = CultureInfo.InvariantCulture;
var root = new GameObject("Control del muro (temporal)") { hideFlags = HideFlags.DontSave, layer = layer };
var perfil = ScriptableObject.CreateInstance<VolumeProfile>();
var mat = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
mat.SetColor("_BaseColor", new Color(.12f, .12f, .12f));
var rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGBHalf);
var img = new Texture2D(W, H, TextureFormat.RGBAFloat, false, true);
bool fog = RenderSettings.fog, vAntes = VolumetricLightSettings.Enabled, dAntes = FocusBlurSettings.Enabled;
var cAntes = VolumetricLightSettings.Quality;
var activa = RenderTexture.active;
var sb = new StringBuilder();
try
{
    RenderSettings.fog = false;
    FocusBlurSettings.Enabled = false;
    VolumetricLightSettings.Enabled = true;
    VolumetricLightSettings.Quality = VolumetricLightQuality.High;
    var volume = root.AddComponent<Volume>();
    volume.isGlobal = true; volume.priority = 20000; volume.sharedProfile = perfil;
    var v = perfil.Add<VolumetricLight>(true);
    v.intensity.Override(1); v.density.Override(0); v.baseHeight.Override(y); v.sunStrength.Override(0); v.ambientStrength.Override(0);
    v.localLightStrength.Override(1.5f); v.localLightDensity.Override(.06f); v.localLightCore.Override(.3f); v.groundFogDensity.Override(0);
    var goCam = new GameObject("Cámara") { layer = layer };
    goCam.transform.SetParent(root.transform);
    goCam.transform.position = new Vector3(0, y, 0);
    var cam = goCam.AddComponent<Camera>();
    cam.enabled = false; cam.orthographic = true; cam.orthographicSize = 3; cam.aspect = (float)W / H; cam.nearClipPlane = .1f; cam.farClipPlane = 70;
    cam.fieldOfView = 34f; cam.cullingMask = 1 << layer; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.black;
    cam.allowHDR = true; cam.allowMSAA = false; cam.targetTexture = rt;
    var datos = cam.GetUniversalAdditionalCameraData();
    datos.renderPostProcessing = true; datos.volumeLayerMask = 1 << layer; datos.antialiasing = AntialiasingMode.None;
    cam.SetVolumeFrameworkUpdateMode(VolumeFrameworkUpdateMode.EveryFrame);
    Func<Color[]> foto = () =>
    {
        cam.Render();
        RenderTexture.active = rt;
        img.ReadPixels(new Rect(0, 0, W, H), 0, 0);
        RenderTexture.active = activa;
        return img.GetPixels();
    };
    Func<Vector3, Vector3, GameObject> caja = (p, t) =>
    {
        var o = GameObject.CreatePrimitive(PrimitiveType.Cube);
        o.layer = layer; o.transform.SetParent(root.transform); o.transform.position = p; o.transform.localScale = t;
        o.GetComponent<Renderer>().sharedMaterial = mat; o.GetComponent<Collider>().enabled = false;
        return o;
    };
    Func<Color[], Color[], Color[], string> compara = (off, det, del) =>
    {
        int c = H / 2 * W + W / 2;
        float maxDet = 0, maxDel = 0;
        for (int i = 0; i < off.Length; i++) { maxDet = Mathf.Max(maxDet, det[i].r - off[i].r); maxDel = Mathf.Max(maxDel, del[i].r - off[i].r); }
        string porcentajeCentro = del[c].r > off[c].r
            ? (100f * (det[c].r - off[c].r) / (del[c].r - off[c].r)).ToString("0.000", inv) + " %"
            : "fuera del halo";
        string porcentajeMaximo = maxDel > 0f ? (100f * maxDet / maxDel).ToString("0.000", inv) + " %" : "fuera del halo";
        return string.Format(inv, "centro apagada {0:0.00000} detrás {1:0.00000} delante {2:0.00000} => {3} · máximo de la imagen detrás/delante {4}",
            off[c].r, det[c].r, del[c].r, porcentajeCentro, porcentajeMaximo);
    };
    var muro = caja(new Vector3(0, y, 10), new Vector3(30, 30, .5f));
    var luz = new GameObject("Lámpara").AddComponent<Light>();
    luz.gameObject.layer = layer; luz.transform.SetParent(root.transform);
    luz.type = LightType.Point; luz.color = new Color(1f, .5f, .12f); luz.intensity = 4; luz.range = 5; luz.cullingMask = 1 << layer; luz.shadows = LightShadows.Hard;
    void Proyeccion(string modo)
    {
        cam.orthographic = modo == "ISO";
        cam.ResetProjectionMatrix();
        if (modo != "MIXTA") return;
        var orto = Matrix4x4.Ortho(-3f * cam.aspect, 3f * cam.aspect, -3f, 3f, cam.nearClipPlane, cam.farClipPlane);
        var perspectiva = Matrix4x4.Perspective(cam.fieldOfView, cam.aspect, cam.nearClipPlane, cam.farClipPlane);
        var mixta = new Matrix4x4();
        for (int i = 0; i < 16; i++) mixta[i] = Mathf.Lerp(perspectiva[i], orto[i], .5f);
        cam.projectionMatrix = mixta;
    }
    foreach (string modo in new[] { "ISO", "PERSP", "MIXTA" })
    {
        Proyeccion(modo);
        foreach (float x in new[] { 0f, modo == "ISO" ? 6.2f : 7f })
        {
            luz.enabled = false; var off = foto();
            luz.enabled = true;
            luz.transform.position = new Vector3(x, y, 10.75f); var det = foto();
            luz.transform.position = new Vector3(x, y, 9f); var del = foto();
            sb.Append(" || ").Append(modo).Append(x > 0f ? " fuera de pantalla: " : ": ").Append(compara(off, det, del));
        }
    }
    // Intensidad cero frente a feature apagada.
    Proyeccion("ISO");
    luz.transform.position = new Vector3(0, y, 9f);
    VolumetricLightSettings.Enabled = false; var a = foto();
    VolumetricLightSettings.Enabled = true; v.intensity.Override(0); var b = foto(); v.intensity.Override(1);
    int distintos = 0; for (int i = 0; i < a.Length; i++) if (!a[i].Equals(b[i])) distintos++;
    sb.Append(" || intensidad 0: píxeles distintos ").Append(distintos);
    // El halo de un foco se limita al lado que ilumina, y el alcance del halo puede ser menor que el de la luz.
    luz.type = LightType.Spot;
    luz.spotAngle = 110f; luz.innerSpotAngle = 60f;
    luz.transform.rotation = Quaternion.LookRotation(Vector3.right);
    int centro = H / 2 * W + W / 2;
    var foco = foto();
    sb.AppendFormat(inv, " || foco: incremento lado iluminado {0:0.00000}, opuesto {1:0.00000}",
        foco[centro + 64].r - a[centro + 64].r, foco[centro - 64].r - a[centro - 64].r);
    luz.spotAngle = 26f;
    luz.innerSpotAngle = 16f;
    var estrecho = foto();
    int fueraDelCono = centro + 64 + 100 * W;
    sb.AppendFormat(inv, " || foco 26°: eje {0:0.00000}, fuera del cono {1:0.00000}",
        estrecho[centro + 64].r - a[centro + 64].r, estrecho[fueraDelCono].r - a[fueraDelCono].r);
    luz.type = LightType.Point;
    v.localLightRange.Override(1.2f);
    var corto = foto();
    sb.AppendFormat(inv, " || halo máximo 1,2 m: incremento centro {0:0.00000}, a 2 m {1:0.00000}",
        corto[centro].r - a[centro].r, corto[centro + 144].r - a[centro + 144].r);
    v.localLightRange.Override(0f);
    // Poste fino delante de la lámpara: el halo de alrededor casi no cambia.
    muro.SetActive(false);
    luz.transform.position = new Vector3(0, y, 10.75f);
    int lado = H / 2 * W + W / 2 + 64;   // 0,89 m a la derecha
    float libre = foto()[lado].r;
    var poste = caja(new Vector3(0, y, 9.9f), new Vector3(.12f, 12, .12f));
    sb.AppendFormat(inv, " || poste de 12 cm delante: halo a 0,89 m {0:0.0} % del libre", 100f * foto()[lado].r / libre);
    poste.SetActive(false);
    // Borde de un muro que pasa por delante (2 cm por fotograma): el mayor salto del halo en el lado libre.
    var borde = caja(Vector3.zero, new Vector3(10, 30, .5f));
    float previo = libre, salto = 0f;
    for (int k = 0; k <= 90; k++)
    {
        borde.transform.position = new Vector3(-5f - .9f + k * .02f, y, 10f);   // canto derecho de −0,9 a 0,9
        if (-.9f + k * .02f > .85f) break;
        float r = foto()[lado].r;
        salto = Mathf.Max(salto, Mathf.Abs(r - previo) / libre); previo = r;
    }
    sb.AppendFormat(inv, " || borde que pasa a 2 cm por fotograma: salto máximo {0:0.00} % del halo, final {1:0.0} %", 100f * salto, 100f * previo / libre);
    // Cámara en décimas de píxel con el borde quieto sobre la lámpara: temblor del halo en un punto fijo de la pantalla.
    foreach (string modo in new[] { "ISO", "PERSP", "MIXTA" })
    {
        Proyeccion(modo);
        borde.transform.position = new Vector3(-5f + .05f, y, 10f);
        float altoPersp = 2f * 10f * Mathf.Tan(17f * Mathf.Deg2Rad);
        float px = (modo == "ISO" ? 6f : modo == "PERSP" ? altoPersp : (6f + altoPersp) * .5f) / H;
        float antes = -1f; float temblor = 0f, medio = 0f, saltoAbsoluto = 0f;
        for (int k = 0; k < 40; k++)
        {
            goCam.transform.position = new Vector3(k * .1f * px, y, 0f);
            var f = foto();
            float m = 0f; for (int i = 20; i < 28; i++) m += f[lado + i].r / 8f;
            if (antes > 0f)
            {
                float saltoLineal = Mathf.Abs(m - antes);
                saltoAbsoluto = Mathf.Max(saltoAbsoluto, saltoLineal);
                float d = saltoLineal / Mathf.Max(m, 1e-6f);
                temblor = Mathf.Max(temblor, d);
                medio += d / 39f;
            }
            antes = m;
        }
        sb.AppendFormat(inv, " || cámara a 0,1 px por fotograma ({0}): cambio máximo {1:0.00} %, medio {2:0.00} % · salto rojo lineal {3:0.00000}", modo, 100f * temblor, 100f * medio, saltoAbsoluto);
    }
    return SystemInfo.graphicsDeviceType + sb.ToString();
}
finally
{
    RenderSettings.fog = fog;
    VolumetricLightSettings.Enabled = vAntes; VolumetricLightSettings.Quality = cAntes; FocusBlurSettings.Enabled = dAntes;
    RenderTexture.active = activa;
    UnityEngine.Object.DestroyImmediate(root);
    CoreUtils.Destroy(mat); CoreUtils.Destroy(perfil); CoreUtils.Destroy(img);
    rt.Release(); UnityEngine.Object.DestroyImmediate(rt);
}
