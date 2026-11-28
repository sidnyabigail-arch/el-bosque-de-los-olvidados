// Con la escena construida: en cada sitio alcanzable, qué oculta el OcclusionFader (barrido de 0,35 desde el centro del gato hacia
// la cámara de juego, DetectedBy de cada IsoOccluder y lo unido a cada grupo) y qué tapa de verdad al gato (9 rayos contra las
// mallas). Cuenta los sitios donde algo visible tapa al gato y los sitios donde algo visible queda «flotando» (unido a algo oculto).
var ps = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
var sb = new System.Text.StringBuilder();
try {
var occs = UnityEngine.Object.FindObjectsByType<ElBosque.Cameras.IsoOccluder>();
var fAtt = typeof(ElBosque.Cameras.IsoOccluder).GetField("attached", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
var watch = new System.Collections.Generic.List<UnityEngine.GameObject>();
foreach (var n in new[] { "Corazon_Arbol_Tronco", "Corazon_Arbol_Copa_O", "Corazon_Arbol_Copa_C", "Corazon_Arbol_Copa_E", "Corazon_Arbol_Luz", "Corazon_Arbol_Grieta", "Corazon_Arbol_Enredadera", "Corazon_Arbol_Raices_Fondo", "Arco_Raices" })
{
    var src = UnityEngine.GameObject.Find(n);
    var go = new UnityEngine.GameObject(n);
    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(go, ps);
    go.transform.SetPositionAndRotation(src.transform.position, src.transform.rotation);
    go.transform.localScale = src.transform.lossyScale;
    go.AddComponent<UnityEngine.MeshCollider>().sharedMesh = src.GetComponent<UnityEngine.MeshFilter>().sharedMesh;
}
UnityEngine.Physics.SyncTransforms();
var plano = new UnityEngine.Texture2D(2, 2); UnityEngine.ImageConversion.LoadImage(plano, System.IO.File.ReadAllBytes("/home/usuario/Projects/Game/Art/CorazonBlanco/region/plano-comprobacion.png"));
var phys = ps.GetPhysicsScene();
var dir = UnityEngine.Quaternion.Euler(35f, 0f, 0f) * UnityEngine.Vector3.back;
var hits = new UnityEngine.RaycastHit[32]; var shits = new UnityEngine.RaycastHit[64];
int puntos = 0, tapa = 0, maxHits = 0, troncoOculto = 0;
var fallos = new System.Collections.Generic.List<string>();
System.Action<float, float> probar = (x, z) => {
    { int pu = (int)((x + 16f) * 5f), pv = plano.height - 1 - (int)((14f - z) * 5f); var col = plano.GetPixel(pu, pv); bool verde = col.g > 0.75f && col.r < 0.7f; bool blanco = col.r > 0.95f && col.g > 0.95f && col.b > 0.95f; if (!verde && !blanco) return; }
    var all = UnityEngine.Physics.RaycastAll(new UnityEngine.Vector3(x, 20f, z), UnityEngine.Vector3.down, 30f, ~0, UnityEngine.QueryTriggerInteraction.Ignore);
    float floor = float.MinValue;
    foreach (var h in all) { if (h.collider.name == "Ocultación" || h.normal.y < 0.6f) continue; if (h.point.y > floor && h.point.y < 1.2f) floor = h.point.y; }
    if (floor == float.MinValue) return;
    var p0 = new UnityEngine.Vector3(x, floor, z);
    if (UnityEngine.Physics.CheckCapsule(p0 + UnityEngine.Vector3.up * 0.3f, p0 + UnityEngine.Vector3.up * 0.7f, 0.2f, ~0, UnityEngine.QueryTriggerInteraction.Ignore)) return;
    puntos++;
    // lo que oculta el fader
    var hidden = new System.Collections.Generic.HashSet<ElBosque.Cameras.IsoOccluder>();
    int sc = UnityEngine.Physics.SphereCastNonAlloc(p0 + UnityEngine.Vector3.up * 0.45f, 0.35f, dir, shits, 60f, ~0, UnityEngine.QueryTriggerInteraction.Ignore);
    maxHits = System.Math.Max(maxHits, sc);
    for (int i = 0; i < sc; i++) { var o = shits[i].collider.GetComponentInParent<ElBosque.Cameras.IsoOccluder>(); if (o != null && o.DetectedBy(shits[i].collider)) hidden.Add(o); }
    var stack = new System.Collections.Generic.Stack<ElBosque.Cameras.IsoOccluder>(hidden);
    while (stack.Count > 0) { var o = stack.Pop(); var att = fAtt.GetValue(o) as ElBosque.Cameras.IsoOccluder[]; if (att == null) continue; foreach (var a in att) if (a != null && hidden.Add(a)) stack.Push(a); }
    var hiddenNames = new System.Collections.Generic.HashSet<string>(); foreach (var o in hidden) hiddenNames.Add(o.name);
    if (hiddenNames.Contains("Corazon_Arbol_Tronco")) troncoOculto++;
    var tapan = new System.Collections.Generic.HashSet<string>();
    foreach (float hgt in new[] { 0.1f, 0.45f, 0.8f }) foreach (float dx in new[] { -0.15f, 0f, 0.15f })
    { int c = phys.Raycast(p0 + new UnityEngine.Vector3(dx, hgt, 0f), dir, hits, 60f); for (int i = 0; i < c; i++) tapan.Add(hits[i].collider.name); }
    var visibles = new System.Collections.Generic.List<string>();
    foreach (var t in tapan) if (!hiddenNames.Contains(t)) visibles.Add(t.Replace("Corazon_Arbol_", ""));
    if (visibles.Count > 0) { tapa++; fallos.Add("(" + x + ", " + floor.ToString("0.00") + ", " + z + ") tapa sin ocultarse: " + string.Join(",", visibles) + " | ocultos: " + string.Join(",", hiddenNames).Replace("Corazon_Arbol_", "")); }
};
for (float x = -10f; x <= 10.01f; x += 0.5f) for (float z = -9.5f; z <= 10.01f; z += 0.5f) probar(x, z);
for (float x = -3f; x <= 3.01f; x += 0.5f) for (float z = -21f; z <= -12f; z += 0.5f) probar(x, z);
sb.AppendLine("sitios alcanzables probados: " + puntos + "; con algo visible que tapa al gato: " + tapa + "; con el tronco oculto: " + troncoOculto + "; choques máximos de un barrido: " + maxHits + " (el fader guarda 32)");
foreach (var f in fallos) sb.AppendLine(f);
// lo unido: cada grupo y de qué cuelga
foreach (var o in occs) { var att = fAtt.GetValue(o) as ElBosque.Cameras.IsoOccluder[]; if (att != null && att.Length > 0) sb.AppendLine("unidos a " + o.name + ": " + string.Join(", ", System.Array.ConvertAll(att, a => a == null ? "null" : a.name))); }
} finally { UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(ps); }
return sb.ToString();
