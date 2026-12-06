// Plantilla de tools/luz/volumetrica/prueba.sh (frente V del plan «Luz viva»): no se usa sola.
// En Play, pone (o ajusta) un volumen global TEMPORAL con la luz volumétrica: no se guarda en la escena (el objeto
// vive solo en Play y además lleva DontSave). Opcionalmente cambia la fase del día y lleva al gato a un punto.
// Marcas: @@VALORES@@ «campo=valor;...» (campos de ElBosque.Rendering.VolumetricLight; colores «r,g,b»,
// vectores «x,y»), @@FASE@@ (Evening, Night, Dawn o vacío), @@PUNTO@@ («x|z|giro» o vacío), @@CALIDAD@@ (High,
// Medium, Low, Off o vacío).
using System;
using System.Globalization;
using UnityEngine;
using UnityEngine.Rendering;
using ElBosque.Rendering;

if (!Application.isPlaying) return "NO PLAY";
var inv = CultureInfo.InvariantCulture;
const string nombre = "Prueba luz volumétrica (temporal)";
var go = GameObject.Find(nombre);
if (go == null) { go = new GameObject(nombre); go.hideFlags = HideFlags.DontSave; }
var vol = go.GetComponent<Volume>();
if (vol == null) vol = go.AddComponent<Volume>();
vol.isGlobal = true;
vol.priority = 1000f;
vol.weight = 1f;
var perfil = vol.sharedProfile;
if (perfil == null)
{
    perfil = ScriptableObject.CreateInstance<VolumeProfile>();
    perfil.hideFlags = HideFlags.DontSave;
    perfil.name = nombre;
    vol.sharedProfile = perfil;
}
VolumetricLight v;
if (!perfil.TryGet(out v)) v = perfil.Add<VolumetricLight>(false);
v.active = true;

string valores = "@@VALORES@@";
foreach (string par in valores.Split(new[] { ';' }, StringSplitOptions.RemoveEmptyEntries))
{
    string[] kv = par.Split('=');
    if (kv.Length != 2) return "valor mal escrito: " + par;
    var campo = typeof(VolumetricLight).GetField(kv[0].Trim());
    if (campo == null) return "no existe el campo " + kv[0];
    object p = campo.GetValue(v);
    string s = kv[1].Trim();
    if (p is FloatParameter fp) { fp.value = float.Parse(s, inv); fp.overrideState = true; }
    else if (p is ColorParameter cp)
    {
        string[] c = s.Split(',');
        cp.value = new Color(float.Parse(c[0], inv), float.Parse(c[1], inv), float.Parse(c[2], inv), 1f);
        cp.overrideState = true;
    }
    else if (p is Vector2Parameter vp)
    {
        string[] c = s.Split(',');
        vp.value = new Vector2(float.Parse(c[0], inv), float.Parse(c[1], inv));
        vp.overrideState = true;
    }
    else return "tipo no admitido: " + kv[0];
}

string calidad = "@@CALIDAD@@";
if (calidad.Length > 0) VolumetricLightSettings.Quality = (VolumetricLightQuality)Enum.Parse(typeof(VolumetricLightQuality), calidad);

string fase = "@@FASE@@";
if (fase.Length > 0)
{
    var dia = UnityEngine.Object.FindAnyObjectByType<ElBosque.Core.TimeOfDay>();
    if (dia != null) dia.Apply((ElBosque.Core.TimeOfDay.Phase)Enum.Parse(typeof(ElBosque.Core.TimeOfDay.Phase), fase));
}

string punto = "@@PUNTO@@";
if (punto.Length > 0)
{
    string[] q = punto.Split('|');
    float x = float.Parse(q[0], inv), z = float.Parse(q[1], inv), giro = q.Length > 2 ? float.Parse(q[2], inv) : 0f;
    float y = q.Length > 3 ? float.Parse(q[3], inv) : 0.05f;
    // Suelo bajo el punto (salvo con altura dada: interiores bajo techo): el primer impacto que no sea un disparador, desde arriba.
    var golpes = Physics.RaycastAll(new Vector3(x, 40f, z), Vector3.down, 80f, ~0, QueryTriggerInteraction.Ignore);
    float mejor = float.MaxValue;
    if (q.Length <= 3) foreach (var g in golpes) if (g.distance < mejor && g.collider.GetComponentInParent<ElBosque.Player.CatMotor>() == null) { mejor = g.distance; y = g.point.y + 0.05f; }
    var gato = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
    if (gato == null) return "SIN GATO";
    gato.Teleport(new Vector3(x, y, z), Quaternion.Euler(0f, giro, 0f));
}
return "volumen puesto (" + VolumetricLightSettings.Quality + "): " + valores + (fase.Length > 0 ? " · fase " + fase : "") + (punto.Length > 0 ? " · punto " + punto : "");
