// Prueba de dirección de luz (Play, sin guardar nada). Plantilla: prueba.sh sustituye @@FASE@@, @@AJUSTE@@ y el punto.
using System;
using System.Reflection;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using ElBosque.Core;
using ElBosque.Rendering;

string fase = "@@FASE@@", ajuste = "@@AJUSTE@@";
var dia = UnityEngine.Object.FindAnyObjectByType<TimeOfDay>();
var gato = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
var f = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
var viejo = GameObject.Find("Direccion de luz (prueba)");
if (viejo) UnityEngine.Object.DestroyImmediate(viejo);
dia.Apply(fase == "noche" ? TimeOfDay.Phase.Night : fase == "amanecer" ? TimeOfDay.Phase.Dawn : TimeOfDay.Phase.Evening);
gato.Teleport(new Vector3(@@X@@f, 0.1f, @@Z@@f), Quaternion.Euler(0f, @@G@@f, 0f));
var luz = UnityEngine.Object.FindAnyObjectByType<ElBosque.Lighting.LuzRegional>();
if (ajuste == "actual") { luz.enabled = false; luz.enabled = true; return "actual"; }

var sol = dia.Solar;
var go = new GameObject("Direccion de luz (prueba)");
var vol = go.AddComponent<Volume>(); vol.isGlobal = true; vol.priority = 60; vol.weight = 1;
var p = ScriptableObject.CreateInstance<VolumeProfile>(); vol.profile = p;
var color = p.Add<ColorAdjustments>(); var tonos = p.Add<ShadowsMidtonesHighlights>(); var vin = p.Add<Vignette>();
var bloom = p.Add<Bloom>(); var vl = p.Add<VolumetricLight>(); var db = p.Add<FocusBlur>(); var balance = p.Add<WhiteBalance>();
bool pantalla = ajuste == "completo";
int T = Shader.PropertyToID("_ElBosqueTinteSombra"), N = Shader.PropertyToID("_ElBosqueNubes");
if (fase == "tarde")
{
    sol.color = new Color(1f, .78f, .50f); sol.intensity = 1.95f; sol.transform.rotation = Quaternion.Euler(27f, -52f, 0f);
    sol.shadowStrength = 1f;
    RenderSettings.ambientSkyColor = new Color(.30f, .42f, .56f); RenderSettings.ambientEquatorColor = new Color(.34f, .33f, .36f); RenderSettings.ambientGroundColor = new Color(.16f, .15f, .15f);
    Shader.SetGlobalVector(T, new Vector4(-.66f, -.52f, -.46f, 0));
    var n = Shader.GetGlobalVector(N); Shader.SetGlobalVector(N, new Vector4(.62f, .50f, .16f, n.w));
    color.postExposure.Override(.22f); color.contrast.Override(20f); color.saturation.Override(8f);
    tonos.shadows.Override(new Vector4(.84f, .97f, 1.10f, 0)); tonos.highlights.Override(new Vector4(1.06f, 1f, .90f, 0));
    vin.intensity.Override(.30f); bloom.threshold.Override(1.0f); bloom.intensity.Override(1.0f); bloom.scatter.Override(.68f);
    if (pantalla)
    {
        vl.intensity.Override(1f); vl.density.Override(.022f); vl.heightFalloff.Override(4.5f); vl.maxOpacity.Override(.34f);
        vl.sunStrength.Override(1.5f); vl.sunTint.Override(new Color(1f, .82f, .55f)); vl.ambientStrength.Override(.25f); vl.ambientInShadow.Override(.25f);
        db.intensity.Override(1f);
    }
}
else if (fase == "noche")
{
    sol.color = new Color(.46f, .60f, .86f); sol.intensity = .26f;
    RenderSettings.ambientSkyColor = new Color(.10f, .15f, .25f); RenderSettings.ambientEquatorColor = new Color(.07f, .10f, .17f); RenderSettings.ambientGroundColor = new Color(.03f, .04f, .06f);
    Shader.SetGlobalVector(T, new Vector4(-.45f, -.30f, -.15f, 0));
    color.postExposure.Override(.30f); color.contrast.Override(16f); color.saturation.Override(6f);
    tonos.shadows.Override(new Vector4(.82f, .98f, 1.14f, 0)); tonos.highlights.Override(new Vector4(1.10f, 1f, .84f, 0));
    vin.intensity.Override(.40f); bloom.threshold.Override(.85f); bloom.intensity.Override(1.5f); bloom.scatter.Override(.72f); bloom.tint.Override(new Color(1f, .78f, .5f));
    var campo = typeof(ElBosque.Lighting.LuzRegional).GetField("intensidades", f);
    var ints = (float[])campo.GetValue(luz);
    for (int i = 0; i < ints.Length; i++)
    {
        var l = dia.Faroles[i]; if (!l) continue;
        ints[i] = 9f; l.range = 11f; l.color = new Color(1f, .62f, .28f);
    }
    var ventanas = (Light[])typeof(ElBosque.Lighting.LuzRegional).GetField("ventanas", f).GetValue(luz);
    foreach (var l in ventanas) if (l) { l.range = Mathf.Max(l.range, 1f) * 1.5f; l.color = new Color(1f, .66f, .34f); }
    if (pantalla)
    {
        vl.intensity.Override(1f); vl.density.Override(.012f); vl.maxOpacity.Override(.3f); vl.sunStrength.Override(.4f); vl.ambientStrength.Override(.15f);
        vl.localLightStrength.Override(1.2f); vl.localLightDensity.Override(.03f);
        db.intensity.Override(1f);
    }
}
else
{
    sol.color = new Color(1f, .66f, .52f); sol.intensity = 1.6f; sol.transform.rotation = Quaternion.Euler(13f, 50f, 0f); sol.shadowStrength = 1f;
    RenderSettings.ambientSkyColor = new Color(.34f, .40f, .58f); RenderSettings.ambientEquatorColor = new Color(.38f, .34f, .42f); RenderSettings.ambientGroundColor = new Color(.15f, .14f, .17f);
    Shader.SetGlobalVector(T, new Vector4(-.62f, -.52f, -.36f, 0));
    color.postExposure.Override(.30f); color.contrast.Override(14f);
    tonos.shadows.Override(new Vector4(.88f, .94f, 1.12f, 0)); tonos.highlights.Override(new Vector4(1.08f, .99f, .93f, 0));
    vin.intensity.Override(.28f); bloom.threshold.Override(1f); bloom.intensity.Override(1f);
    if (pantalla)
    {
        vl.intensity.Override(1f); vl.density.Override(.016f); vl.maxOpacity.Override(.4f); vl.groundFogDensity.Override(.12f); vl.groundFogFalloff.Override(.4f);
        vl.sunStrength.Override(1.6f); vl.sunTint.Override(new Color(1f, .72f, .58f)); vl.ambientStrength.Override(.3f); vl.ambientInShadow.Override(.3f);
        db.intensity.Override(1f);
    }
}
return "ajuste " + ajuste + " " + fase;
