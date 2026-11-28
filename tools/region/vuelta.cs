// Plantilla de C# de vuelta.sh: no se usa sola. vuelta.sh sustituye @@ESCENA@@, @@SALIDA@@, @@PIEZAS@@, @@HUELLA@@,
// @@AGUA@@ y @@YAGUA@@ y la ejecuta en el Editor con `unity command script eval --file`.
//
// Abre la escena de la región (si no es la única abierta), da la vuelta a pie a cada pieza de FBX y vuelve a dejar
// abiertas las escenas que había. No guarda nada: la cámara y las colisiones de prueba son objetos ocultos que no
// se guardan, y las colisiones viven en una escena de previsualización aparte, con su propia física.
//
// Por pieza (una instancia de cada malla de FBX): cuatro vistas, desde el norte (+z), el este (+x), el sur (−z) y el
// oeste (−x), con la cámara a 1,1 m sobre su base (sobre el agua si la base está debajo) y mirando a la pieza. Para
// cada lado prueba varias distancias, de la preferida (según el tamaño de la pieza) hacia más cerca y más lejos, y
// descarta las que quedan tapadas: la cámara dentro de algo o algo a menos de 0,5 m entre ella y la pieza (rayos a
// nueve puntos de la pieza contra las mallas que se ven). Si ninguna queda limpia, usa la menos tapada y el archivo
// se llama <pieza>_<lado>_tapada.jpg. Además, cuatro vistas generales a 8 m de altura desde los cuatro lados.
// Escribe indice.tsv con todas las piezas de FBX de la escena (las pequeñas también: así la auditoría sabe si la
// escena tiene piezas que la vuelta no conoce).
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

if (EditorApplication.isPlaying) return "PLAY";
for (int i = 0; i < SceneManager.sceneCount; i++)
{
    var s = SceneManager.GetSceneAt(i);
    if (s.isDirty) return "SUCIA " + s.path;
    if (string.IsNullOrEmpty(s.path)) return "SIN TITULO: hay una escena sin guardar en disco";
}
string objetivo = "@@ESCENA@@", salida = "@@SALIDA@@";
string[] pedidas = "@@PIEZAS@@".Split(new[] { '|' }, System.StringSplitOptions.RemoveEmptyEntries);
float huellaMin = @@HUELLA@@f, yAgua = @@YAGUA@@f;
bool agua = @@AGUA@@;
var inv = CultureInfo.InvariantCulture;
string[] modelos = { ".fbx", ".obj", ".blend", ".dae", ".3ds", ".max", ".gltf", ".glb" };
string[] lados = { "n", "e", "s", "o" };
Vector3[] dirs = { Vector3.forward, Vector3.right, Vector3.back, Vector3.left };

var montaje = EditorSceneManager.GetSceneManagerSetup();
bool cambiar = !(SceneManager.sceneCount == 1 && SceneManager.GetActiveScene().path == objetivo);
if (cambiar) EditorSceneManager.OpenScene(objetivo, OpenSceneMode.Single);
var escena = SceneManager.GetSceneByPath(objetivo);
Directory.CreateDirectory(salida);
if (pedidas.Length == 0)
    foreach (var f in Directory.GetFiles(salida, "*.jpg")) File.Delete(f);

var informe = new StringBuilder();
var backfaces = Physics.queriesHitBackfaces;
var pre = EditorSceneManager.NewPreviewScene();
GameObject camGo = null;
RenderTexture rt = null;
Texture2D tex = null;
int vistas = 0, tapadas = 0, piezasHechas = 0;
try
{
    // --- Lo que se ve en la escena: renderers activos con malla.
    var renders = new List<MeshRenderer>();
    foreach (var raiz in escena.GetRootGameObjects())
        foreach (var r in raiz.GetComponentsInChildren<MeshRenderer>(false))
        {
            var mf = r.GetComponent<MeshFilter>();
            if (r.enabled && mf != null && mf.sharedMesh != null) renders.Add(r);
        }

    // --- Piezas de FBX: una entrada por malla, con la instancia más grande como representante.
    var piezas = new Dictionary<string, (string nombre, string guid, long fid, string ruta, List<MeshRenderer> casos)>();
    foreach (var r in renders)
    {
        var malla = r.GetComponent<MeshFilter>().sharedMesh;
        string ruta = AssetDatabase.GetAssetPath(malla);
        if (string.IsNullOrEmpty(ruta) || !modelos.Any(e => ruta.ToLowerInvariant().EndsWith(e))) continue;
        if (!AssetDatabase.TryGetGUIDAndLocalFileIdentifier(malla, out string guid, out long fid)) continue;
        string clave = guid + ":" + fid;
        if (!piezas.TryGetValue(clave, out var p)) { p = (malla.name, guid, fid, ruta, new List<MeshRenderer>()); piezas[clave] = p; }
        p.casos.Add(r);
    }
    var nombres = new Dictionary<string, string>();
    var archivo = new Dictionary<string, string>();
    foreach (var kv in piezas.OrderBy(k => k.Value.nombre).ThenBy(k => k.Value.ruta))
    {
        string n = Regex.Replace(kv.Value.nombre, "[^A-Za-z0-9_-]", "_");
        if (n == "general" || nombres.ContainsKey(n)) n += "__" + Regex.Replace(Path.GetFileNameWithoutExtension(kv.Value.ruta), "[^A-Za-z0-9_-]", "_");
        nombres[n] = kv.Key;
        archivo[kv.Key] = n;
    }
    System.Func<MeshRenderer, float> huellaDe = r => Mathf.Max(r.bounds.size.x, r.bounds.size.z);
    System.Func<MeshRenderer, MeshRenderer, int> mayor = (a, b) => (b.bounds.size.x * b.bounds.size.y * b.bounds.size.z).CompareTo(a.bounds.size.x * a.bounds.size.y * a.bounds.size.z);
    System.Func<Transform, string> rutaDe = t => { var sb = new StringBuilder(t.name); for (var x = t.parent; x != null; x = x.parent) sb.Insert(0, x.name + "/"); return sb.ToString(); };

    // --- Física de prueba: una colisión de malla por cada cosa visible cerca de lo que se mira, en la escena
    // de previsualización. Lo transparente (agua, brumas, haces de luz) no tapa.
    var colDe = new Dictionary<MeshRenderer, Collider>();
    var fisica = pre.GetPhysicsScene();
    System.Action<Bounds> asegura = zona =>
    {
        foreach (var r in renders)
        {
            if (colDe.ContainsKey(r) || !r.bounds.Intersects(zona)) continue;
            colDe[r] = null;
            var mat = r.sharedMaterial;
            if (mat != null && mat.renderQueue >= 3000) continue;
            var go = EditorUtility.CreateGameObjectWithHideFlags("vuelta_colision", HideFlags.HideAndDontSave);
            SceneManager.MoveGameObjectToScene(go, pre);
            go.transform.SetPositionAndRotation(r.transform.position, r.transform.rotation);
            go.transform.localScale = r.transform.lossyScale;
            var mc = go.AddComponent<MeshCollider>();
            try { mc.sharedMesh = r.GetComponent<MeshFilter>().sharedMesh; colDe[r] = mc; } catch { }
        }
        Physics.SyncTransforms();
    };
    Physics.queriesHitBackfaces = true;

    // Rayos de P a cada punto: «cerca» si dan antes de 0,5 m en otra cosa o si salen por la espalda de una cara
    // (la cámara está dentro de algo); «visto» si llegan a la pieza sin tropezar.
    System.Func<Vector3, Collider, List<Vector3>, (int cerca, int visto)> prueba = (P, propio, puntos) =>
    {
        int cerca = 0, visto = 0;
        foreach (var T in puntos)
        {
            var d = T - P; float dist = d.magnitude;
            if (dist < 0.05f) { cerca++; continue; }
            d /= dist;
            if (!fisica.Raycast(P, d, out RaycastHit h, dist, ~0, QueryTriggerInteraction.Ignore)) { visto++; continue; }
            bool espalda = Vector3.Dot(h.normal, d) > 0.05f;
            if (propio != null && h.collider == propio) { if (espalda) cerca++; else visto++; }
            else if (h.distance < 0.5f || espalda) cerca++;
        }
        return (cerca, visto);
    };

    // Elige entre las distancias probadas, en su orden de preferencia: la primera limpia que ve bastante de la
    // pieza; si no, la limpia que más ve; si no hay limpia que vea algo, la menos tapada (y se marca «_tapada»).
    // «Limpia» no basta: la cámara puede estar dentro de una casa, sin nada a menos de 0,5 m, y no ver la pieza.
    System.Func<List<(Vector3 P, float g, int cerca, int visto)>, int, (Vector3 P, float g, int cerca, int visto)> elige = (cands, bastante) =>
    {
        foreach (var c in cands) if (c.cerca == 0 && c.visto >= System.Math.Max(1, bastante)) return c;
        var limpias = cands.Where(c => c.cerca == 0 && c.visto > 0).ToList();
        if (limpias.Count > 0) return limpias.OrderByDescending(c => c.visto).First();
        return cands.OrderBy(c => c.cerca).ThenByDescending(c => c.visto).First();
    };

    // --- Cámara oculta, como la principal pero en perspectiva.
    camGo = EditorUtility.CreateGameObjectWithHideFlags("vuelta_camara", HideFlags.HideAndDontSave, typeof(Camera));
    var cam = camGo.GetComponent<Camera>();
    var principal = Camera.main;
    if (principal != null) cam.CopyFrom(principal);
    cam.orthographic = false; cam.fieldOfView = 58f; cam.nearClipPlane = 0.05f; cam.farClipPlane = 600f; cam.enabled = false;
    cam.targetTexture = null;
    UnityEngine.Rendering.Universal.CameraExtensions.GetUniversalAdditionalCameraData(cam).renderPostProcessing = true;
    int W = 960, H = 540;
    rt = new RenderTexture(W, H, 24);
    tex = new Texture2D(W, H, TextureFormat.RGB24, false);
    System.Action<string, Vector3, Vector3, float> foto = (nombre, pos, mira, fov) =>
    {
        cam.fieldOfView = fov;
        camGo.transform.position = pos; camGo.transform.LookAt(mira);
        cam.targetTexture = rt; cam.Render(); cam.Render();
        RenderTexture.active = rt; tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
        RenderTexture.active = null; cam.targetTexture = null;
        File.WriteAllBytes(Path.Combine(salida, nombre + ".jpg"), tex.EncodeToJPG(88));
    };
    System.Action<string> borra = baseNombre =>
    {
        foreach (var suf in new[] { ".jpg", "_tapada.jpg" }) { var f = Path.Combine(salida, baseNombre + suf); if (File.Exists(f)) File.Delete(f); }
    };

    // --- Vuelta a cada pieza.
    var elegidas = new List<string>();
    foreach (var kv in piezas)
    {
        var rep = kv.Value.casos.OrderBy(r => r, Comparer<MeshRenderer>.Create((a, b) => mayor(a, b))).ThenBy(r => rutaDe(r.transform)).First();
        bool pedida = pedidas.Any(q => string.Equals(q, kv.Value.nombre, System.StringComparison.OrdinalIgnoreCase) || string.Equals(q, archivo[kv.Key], System.StringComparison.OrdinalIgnoreCase)
                                       || kv.Value.casos.Any(r => string.Equals(q, r.gameObject.name, System.StringComparison.OrdinalIgnoreCase)));
        if (pedidas.Length > 0 ? pedida : huellaDe(rep) >= huellaMin) elegidas.Add(kv.Key);
    }
    foreach (var q in pedidas)
        if (!piezas.Any(kv => string.Equals(q, kv.Value.nombre, System.StringComparison.OrdinalIgnoreCase) || string.Equals(q, archivo[kv.Key], System.StringComparison.OrdinalIgnoreCase)
                              || kv.Value.casos.Any(r => string.Equals(q, r.gameObject.name, System.StringComparison.OrdinalIgnoreCase))))
            informe.Append(" NO ENCONTRADA: " + q + ".");

    var camaras = new Dictionary<string, string>();
    foreach (var clave in elegidas)
    {
        var p = piezas[clave];
        var rep = p.casos.OrderBy(r => r, Comparer<MeshRenderer>.Create((a, b) => mayor(a, b))).ThenBy(r => rutaDe(r.transform)).First();
        var b = rep.bounds;
        float suelo = agua ? Mathf.Max(b.min.y, yAgua) : b.min.y;
        float alto = Mathf.Max(0.2f, b.max.y - suelo);
        float yMira = suelo + Mathf.Clamp(alto * 0.5f, 0.4f, 2.2f);
        var mira = new Vector3(b.center.x, yMira, b.center.z);
        var registro = new StringBuilder();
        for (int k = 0; k < 4; k++)
        {
            var d = dirs[k];
            var lado = new Vector3(d.z, 0f, -d.x);
            float fondo = Mathf.Abs(Vector3.Dot(b.extents, new Vector3(Mathf.Abs(d.x), 0f, Mathf.Abs(d.z))));
            float ancho = Mathf.Abs(Vector3.Dot(b.size, new Vector3(Mathf.Abs(lado.x), 0f, Mathf.Abs(lado.z))));
            float hueco = Mathf.Clamp(Mathf.Max(2.0f, 0.6f * ancho, (Mathf.Min(alto, 6f) - 1.1f) / 0.55f), 2.0f, 25f);
            var puntos = new List<Vector3>();
            foreach (float fx in new[] { -0.35f, 0f, 0.35f })
                foreach (float hy in new[] { suelo + Mathf.Min(0.5f, alto * 0.5f), yMira, Mathf.Min(b.max.y, suelo + 3f) - 0.05f })
                    puntos.Add(new Vector3(b.center.x, hy, b.center.z) + lado * (fx * ancho));
            float[] factores = { 1f, 0.8f, 1.25f, 0.6f, 1.6f, 0.45f, 2.0f, 0.3f, 2.6f };
            float maxHueco = hueco * factores.Max();
            var zona = new Bounds(b.center, b.size + new Vector3(2f, 2f, 2f) * (maxHueco + 1f));
            asegura(zona);
            colDe.TryGetValue(rep, out var propio);
            var cands = new List<(Vector3 P, float g, int cerca, int visto)>();
            foreach (float fac in factores)
            {
                float g = Mathf.Max(0.5f, hueco * fac);
                var P = new Vector3(b.center.x, suelo + 1.1f, b.center.z) + d * (fondo + g);
                var res = prueba(P, propio, puntos);
                cands.Add((P, g, res.cerca, res.visto));
                if (res.cerca == 0 && res.visto * 2 >= puntos.Count) break;
            }
            // Si la base está en un hondo (un puente sobre un canal, una cascada), a 1,1 m de ella la cámara queda
            // entre muros. Segunda pasada: a 1,1 m sobre el suelo pisable que haya debajo de cada sitio probado.
            if (!cands.Any(c => c.cerca == 0 && c.visto * 2 >= puntos.Count))
                foreach (float fac in factores)
                {
                    float g = Mathf.Max(0.5f, hueco * fac);
                    var P = new Vector3(b.center.x, 0f, b.center.z) + d * (fondo + g);
                    float techo = b.max.y + 1.5f;
                    if (!fisica.Raycast(new Vector3(P.x, techo, P.z), Vector3.down, out RaycastHit h, techo - suelo + 0.2f, ~0, QueryTriggerInteraction.Ignore)
                        || h.normal.y < 0.5f || h.point.y < suelo + 0.5f) continue;
                    P.y = h.point.y + 1.1f;
                    var res = prueba(P, propio, puntos);
                    cands.Add((P, g, res.cerca, res.visto));
                    if (res.cerca == 0 && res.visto * 2 >= puntos.Count) break;
                }
            var elegida = elige(cands, puntos.Count / 2);
            bool limpia = elegida.cerca == 0 && elegida.visto > 0;
            string baseNombre = archivo[clave] + "_" + lados[k];
            borra(baseNombre);
            foto(baseNombre + (limpia ? "" : "_tapada"), elegida.P, mira, 58f);
            vistas++; if (!limpia) tapadas++;
            registro.Append(lados[k] + ":" + elegida.g.ToString("0.0", inv) + (limpia ? "" : "*") + " ");
        }
        camaras[clave] = registro.ToString().Trim();
        piezasHechas++;
    }

    // --- Cuatro vistas generales a 8 m, desde el borde de la región (la caja de sus piezas de FBX).
    if (pedidas.Length == 0 && piezas.Count > 0)
    {
        var todas = piezas.Values.SelectMany(p => p.casos).Where(r => huellaDe(r) < 60f).ToList();
        var caja = todas[0].bounds;
        foreach (var r in todas) caja.Encapsulate(r.bounds);
        var bases = todas.Select(r => r.bounds.min.y).OrderBy(y => y).ToList();
        float suelo = bases[bases.Count / 5];
        if (agua) suelo = Mathf.Max(suelo, yAgua);
        float R = Mathf.Max(caja.extents.x, caja.extents.z);
        var centro = new Vector3(caja.center.x, suelo + 1f, caja.center.z);
        var puntos = new List<Vector3>();
        foreach (float fx in new[] { -0.3f, 0f, 0.3f }) foreach (float fz in new[] { -0.3f, 0f, 0.3f }) puntos.Add(centro + new Vector3(fx * caja.extents.x, 0.5f, fz * caja.extents.z));
        // Del borde hacia dentro: en una caverna o un valle cerrado, el borde de la caja queda detrás de la pared.
        float[] factores = { 0.95f, 0.8f, 0.65f, 0.5f, 0.35f, 1.1f, 0.2f };
        for (int k = 0; k < 4; k++)
        {
            var d = dirs[k];
            float ext = Mathf.Abs(Vector3.Dot(caja.extents, new Vector3(Mathf.Abs(d.x), 0f, Mathf.Abs(d.z))));
            var cands = new List<(Vector3 P, float g, int cerca, int visto)>();
            foreach (float f in factores)
            {
                var P = new Vector3(caja.center.x, suelo + 8f, caja.center.z) + d * (ext * f);
                asegura(new Bounds((P + centro) * 0.5f, new Vector3(Mathf.Abs(P.x - centro.x), Mathf.Abs(P.y - centro.y), Mathf.Abs(P.z - centro.z)) + Vector3.one * 2f));
                var res = prueba(P, null, puntos);
                cands.Add((P, f, res.cerca, res.visto));
                if (res.cerca == 0 && res.visto * 2 >= puntos.Count) break;
            }
            var elegida = elige(cands, puntos.Count / 3);
            bool limpia = elegida.cerca == 0 && elegida.visto > 0;
            borra("general_" + lados[k]);
            foto("general_" + lados[k] + (limpia ? "" : "_tapada"), elegida.P, centro, 64f);
            vistas++; if (!limpia) tapadas++;
        }
    }

    // --- Índice: todas las piezas de FBX de la escena, con las vistas que hay en disco.
    var tsv = new StringBuilder();
    tsv.Append("# vuelta de " + objetivo + " · " + System.DateTime.Now.ToString("yyyy-MM-dd HH:mm", inv) + " · huella mínima " + huellaMin.ToString("0.0", inv) + " m\n");
    tsv.Append("pieza\tguid\tfileid\thuella\talto\tobjeto\tvistas\tcamara\n");
    foreach (var kv in piezas.OrderBy(k => archivo[k.Key]))
    {
        var p = kv.Value;
        var rep = p.casos.OrderBy(r => r, Comparer<MeshRenderer>.Create((a, b) => mayor(a, b))).ThenBy(r => rutaDe(r.transform)).First();
        var hay = new List<string>();
        foreach (var l in lados)
        {
            string bn = Path.Combine(salida, archivo[kv.Key] + "_" + l);
            if (File.Exists(bn + ".jpg")) hay.Add(l); else if (File.Exists(bn + "_tapada.jpg")) hay.Add(l + ":tapada");
        }
        tsv.Append(archivo[kv.Key] + "\t" + p.guid + "\t" + p.fid.ToString(inv) + "\t" + huellaDe(rep).ToString("0.00", inv) + "\t" + rep.bounds.size.y.ToString("0.00", inv) + "\t"
                   + rutaDe(rep.transform) + "\t" + (hay.Count > 0 ? string.Join(",", hay) : "-") + "\t" + (camaras.TryGetValue(kv.Key, out var c) ? c : "-") + "\n");
    }
    File.WriteAllText(Path.Combine(salida, "indice.tsv"), tsv.ToString());
    informe.Insert(0, piezasHechas + " piezas de " + piezas.Count + " de FBX, " + vistas + " vistas (" + tapadas + " tapadas), colisiones de prueba " + colDe.Count(kv => kv.Value != null) + ".");
}
finally
{
    Physics.queriesHitBackfaces = backfaces;
    if (camGo != null) Object.DestroyImmediate(camGo);
    if (rt != null) { rt.Release(); Object.DestroyImmediate(rt); }
    if (tex != null) Object.DestroyImmediate(tex);
    EditorSceneManager.ClosePreviewScene(pre);
    if (cambiar) EditorSceneManager.RestoreSceneManagerSetup(montaje);
    else if (escena.isDirty) EditorSceneManager.OpenScene(objetivo, OpenSceneMode.Single);   // vuelve a lo guardado
}
var activa = SceneManager.GetActiveScene();
return informe.ToString() + " Escena activa: " + activa.path + (activa.isDirty ? " (CON CAMBIOS)" : "") + ".";
