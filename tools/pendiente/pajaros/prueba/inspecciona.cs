// Inspección SIN Play de la escena de Valdara abierta, para colocar los pájaros. No cambia nada de la escena ni de ningún
// archivo del proyecto: escribe en __DATOS__
//   pajaros_antes.txt   los FleeOnApproach que hay (ruta, posición, giro, escala, hijos, materiales, valores serializados);
//   puntos.txt          los Vector3, Vector2 y Rect estáticos del constructor (SandboxBuilder) y la espina del sendero;
//   rejilla_<zona>.txt  cada 0,5 m: suelo (el más bajo), dónde se pisa (lo más alto a menos de 1 m del suelo), si una cápsula
//                       del tamaño del gato choca con algo y con qué; en el sendero, además, distancia a lo pisable y a la tierra;
//   piezas_<zona>.txt   las mallas bajas (menos de 4 m de alto): nombre, padre, centro, alto, tamaño y si tienen colisión;
//   cenital_<zona>[_suelo].png  vistas ortográficas desde arriba, 8 px/m, norte arriba; «_suelo» corta lo que pasa de cierta
//                       altura (copas, tejados) para ver el suelo.
var datos = "__DATOS__";
System.IO.Directory.CreateDirectory(datos);
var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
if (!scene.path.EndsWith("/Valdara.unity")) return "no es Valdara: " + scene.path;
var inv = System.Globalization.CultureInfo.InvariantCulture;
System.Func<float, string> F = v => v.ToString("0.00", inv);
System.Func<UnityEngine.Transform, string> PathOf = t => { string s = t.name; for (var p = t.parent; p != null; p = p.parent) s = p.name + "/" + s; return s; };
var builder = System.Type.GetType("ElBosque.EditorTools.SandboxBuilder, ElBosque.Editor");
var flags = System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Public;
string resumen = "";

// 1. Los pájaros de ahora.
var sb = new System.Text.StringBuilder();
int birds = 0;
foreach (var f in UnityEngine.Object.FindObjectsByType<ElBosque.Mission.FleeOnApproach>(UnityEngine.FindObjectsInactive.Include))
{
    birds++;
    var t = f.transform;
    var so = new UnityEditor.SerializedObject(f);
    sb.Append(PathOf(t)).Append(" | pos ").Append(F(t.position.x)).Append(' ').Append(F(t.position.y)).Append(' ').Append(F(t.position.z))
      .Append(" | giro ").Append(F(t.eulerAngles.y)).Append(" | escala ").Append(F(t.localScale.x)).Append(" | capa ").Append(t.gameObject.layer).Append(" | activo ").Append(t.gameObject.activeSelf)
      .Append(" | radius ").Append(F(so.FindProperty("radius").floatValue)).Append(" speed ").Append(F(so.FindProperty("speed").floatValue))
      .Append(" climb ").Append(F(so.FindProperty("climb").floatValue)).Append(" seconds ").Append(F(so.FindProperty("seconds").floatValue))
      .Append(" returnAfter ").Append(F(so.FindProperty("returnAfter").floatValue));
    foreach (UnityEngine.Transform c in t)
    {
        var mf = c.GetComponent<UnityEngine.MeshFilter>(); var mr = c.GetComponent<UnityEngine.MeshRenderer>();
        sb.Append(" || ").Append(c.name).Append(c.gameObject.activeSelf ? "" : " (apagado)").Append(" capa ").Append(c.gameObject.layer)
          .Append(" escala ").Append(F(c.localScale.x)).Append(" malla ").Append(mf != null && mf.sharedMesh != null ? mf.sharedMesh.name + " " + mf.sharedMesh.bounds.size.ToString("F3") : "-");
        if (mr != null) { sb.Append(" sombras ").Append(mr.shadowCastingMode).Append(" mats"); foreach (var m in mr.sharedMaterials) sb.Append(' ').Append(m != null ? UnityEditor.AssetDatabase.GetAssetPath(m) : "null"); }
    }
    sb.Append('\n');
}
System.IO.File.WriteAllText(datos + "/pajaros_antes.txt", sb.ToString());
resumen += birds + " pájaros; ";

// 2. Puntos del constructor.
sb.Clear();
foreach (var fi in builder.GetFields(flags))
{
    object v = null; try { v = fi.GetValue(null); } catch { }
    if (v is UnityEngine.Vector3 p) sb.Append(fi.Name).Append(" = ").Append(F(p.x)).Append(' ').Append(F(p.y)).Append(' ').Append(F(p.z)).Append('\n');
    else if (v is UnityEngine.Vector2 q) sb.Append(fi.Name).Append(" = v2 ").Append(F(q.x)).Append(' ').Append(F(q.y)).Append('\n');
    else if (v is UnityEngine.Rect r) sb.Append(fi.Name).Append(" = rect ").Append(F(r.xMin)).Append(' ').Append(F(r.yMin)).Append(' ').Append(F(r.xMax)).Append(' ').Append(F(r.yMax)).Append('\n');
    else if (v is float fl && fi.IsLiteral) sb.Append(fi.Name).Append(" = ").Append(F(fl)).Append('\n');
    else if (v is UnityEngine.Vector3[] arr) { sb.Append(fi.Name).Append(" = [").Append(arr.Length).Append("]"); foreach (var a in arr) sb.Append(' ').Append(F(a.x)).Append(',').Append(F(a.z)); sb.Append('\n'); }
}
var spine = (System.Collections.Generic.List<UnityEngine.Vector3>)builder.GetMethod("SenderoSpine", flags).Invoke(null, null);
sb.Append("espina = [").Append(spine.Count).Append("]");
foreach (var a in spine) sb.Append(' ').Append(F(a.x)).Append(',').Append(F(a.z));
sb.Append('\n');
System.IO.File.WriteAllText(datos + "/puntos.txt", sb.ToString());

// 3. Rejillas.
UnityEngine.Physics.SyncTransforms();
var clearance = builder.GetMethod("SenderoClearance", flags);
var dirt = builder.GetMethod("SenderoDirt", flags);
var buffer = new UnityEngine.Collider[16];
System.Action<string, float, float, float, float, bool> Grid = (zona, x0, z0, x1, z1, sendero) =>
{
    var g = new System.Text.StringBuilder();
    g.Append("# x z suelo pisa bloqueo colision_pisada colision_que_bloquea").Append(sendero ? " dist_pisable dist_tierra" : "").Append('\n');
    for (float x = x0; x <= x1; x += 0.5f)
        for (float z = z0; z <= z1; z += 0.5f)
        {
            var hits = UnityEngine.Physics.RaycastAll(new UnityEngine.Vector3(x, 60f, z), UnityEngine.Vector3.down, 120f, ~0, UnityEngine.QueryTriggerInteraction.Ignore);
            if (hits.Length == 0) { g.Append(F(x)).Append(' ').Append(F(z)).Append(" - - 1 - vacio\n"); continue; }
            float low = float.MaxValue; foreach (var h in hits) low = UnityEngine.Mathf.Min(low, h.point.y);
            UnityEngine.RaycastHit stand = default; bool found = false;
            foreach (var h in hits) if (h.point.y <= low + 1.0f && (!found || h.point.y > stand.point.y)) { stand = h; found = true; }
            float y = stand.point.y;
            int n = UnityEngine.Physics.OverlapCapsuleNonAlloc(new UnityEngine.Vector3(x, y + 0.45f, z), new UnityEngine.Vector3(x, y + 0.75f, z), 0.2f, buffer, ~0, UnityEngine.QueryTriggerInteraction.Ignore);
            string blocker = "-";
            for (int i = 0; i < n; i++) if (buffer[i] != stand.collider) { blocker = buffer[i].name.Replace(' ', '_'); break; }
            g.Append(F(x)).Append(' ').Append(F(z)).Append(' ').Append(F(low)).Append(' ').Append(F(y)).Append(' ').Append(blocker == "-" ? 0 : 1).Append(' ')
             .Append(stand.collider.name.Replace(' ', '_')).Append(' ').Append(blocker);
            if (sendero) g.Append(' ').Append(F((float)clearance.Invoke(null, new object[] { x, z }))).Append(' ').Append(F((float)dirt.Invoke(null, new object[] { x, z })));
            g.Append('\n');
        }
    System.IO.File.WriteAllText(datos + "/rejilla_" + zona + ".txt", g.ToString());
};
Grid("sendero", -44f, -158f, 54f, -28f, true);
Grid("aldea", -60f, -32f, 48f, 66f, false);
resumen += "rejillas; ";

// 4. Mallas bajas.
System.Action<string, float, float, float, float> Pieces = (zona, x0, z0, x1, z1) =>
{
    var g = new System.Text.StringBuilder();
    g.Append("# nombre | padre | cx cz | min_y max_y | sx sz | colision\n");
    int k = 0;
    foreach (var r in UnityEngine.Object.FindObjectsByType<UnityEngine.MeshRenderer>(UnityEngine.FindObjectsInactive.Exclude))
    {
        var b = r.bounds;
        if (b.center.x < x0 || b.center.x > x1 || b.center.z < z0 || b.center.z > z1 || b.size.y > 4f) continue;
        k++;
        g.Append(r.name.Replace('|', '/')).Append(" | ").Append(r.transform.parent != null ? r.transform.parent.name.Replace('|', '/') : "-").Append(" | ")
         .Append(F(b.center.x)).Append(' ').Append(F(b.center.z)).Append(" | ").Append(F(b.min.y)).Append(' ').Append(F(b.max.y)).Append(" | ")
         .Append(F(b.size.x)).Append(' ').Append(F(b.size.z)).Append(" | ").Append(r.GetComponent<UnityEngine.Collider>() != null ? 1 : 0).Append('\n');
    }
    System.IO.File.WriteAllText(datos + "/piezas_" + zona + ".txt", g.ToString());
    resumen += zona + " " + k + " piezas; ";
};
Pieces("sendero", -44f, -158f, 54f, -28f);
Pieces("aldea", -60f, -32f, 48f, 66f);

// 5. Vistas desde arriba (ortográficas, norte arriba, 8 px/m).
System.Action<string, float, float, float, float, float> Top = (nombre, x0, z0, x1, z1, techo) =>
{
    const float ppm = 8f;
    int w = UnityEngine.Mathf.RoundToInt((x1 - x0) * ppm), h = UnityEngine.Mathf.RoundToInt((z1 - z0) * ppm);
    var go = new UnityEngine.GameObject("Vista de los pájaros (temporal)") { hideFlags = UnityEngine.HideFlags.HideAndDontSave };
    var cam = go.AddComponent<UnityEngine.Camera>();
    cam.orthographic = true; cam.orthographicSize = (z1 - z0) / 2f; cam.aspect = (float)w / h;
    cam.nearClipPlane = 0.05f; cam.farClipPlane = techo + 40f;
    cam.transform.SetPositionAndRotation(new UnityEngine.Vector3((x0 + x1) / 2f, techo, (z0 + z1) / 2f), UnityEngine.Quaternion.Euler(90f, 0f, 0f));
    var main = UnityEngine.Camera.main;
    cam.clearFlags = UnityEngine.CameraClearFlags.SolidColor; cam.backgroundColor = new UnityEngine.Color(0.1f, 0.1f, 0.12f);
    var rt = new UnityEngine.RenderTexture(w, h, 24) { antiAliasing = 1 };
    cam.targetTexture = rt; cam.Render(); cam.targetTexture = null;
    UnityEngine.RenderTexture.active = rt;
    var img = new UnityEngine.Texture2D(w, h, UnityEngine.TextureFormat.RGB24, false);
    img.ReadPixels(new UnityEngine.Rect(0, 0, w, h), 0, 0); img.Apply();
    UnityEngine.RenderTexture.active = null; rt.Release();
    UnityEngine.Object.DestroyImmediate(go);
    System.IO.File.WriteAllBytes(datos + "/" + nombre + ".png", UnityEngine.ImageConversion.EncodeToPNG(img));
    UnityEngine.Object.DestroyImmediate(img);
};
Top("cenital_sendero_suelo", -44f, -158f, 54f, -28f, 4.5f);
Top("cenital_sendero", -44f, -158f, 54f, -28f, 150f);
Top("cenital_aldea_suelo", -60f, -32f, 48f, 66f, 7f);
Top("cenital_aldea", -60f, -32f, 48f, 66f, 150f);
resumen += "4 vistas";
return resumen + " · escena " + scene.path + (scene.isDirty ? " SIN GUARDAR" : "");
