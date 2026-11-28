// Planta del pie del tronco del árbol grande (celdas de 0,25 m, x de −6 a 6 y z de 3 a 11,5): dónde hay corteza visible y el
// gato cabe (se metería en el tronco). Tras rehacer el tronco, ninguna X ni x alcanzable: si sale alguna, falta una cápsula.
var tr = UnityEngine.GameObject.Find("Corazon_Arbol_Tronco").transform;
var mesh = tr.GetComponent<UnityEngine.MeshFilter>().sharedMesh;
float C = 0.25f, x0 = -6f, z0 = 3f; int nx = 48, nz = 34;
var bark = new bool[nx, nz]; var top = new float[nx, nz];
var vs = mesh.vertices; var tris = mesh.triangles;
// triángulos muestreados (no solo vértices): puntos dentro de cada triángulo
for (int t = 0; t < tris.Length; t += 3)
{
    var a = tr.TransformPoint(vs[tris[t]]); var b = tr.TransformPoint(vs[tris[t + 1]]); var c = tr.TransformPoint(vs[tris[t + 2]]);
    for (int i = 0; i <= 6; i++) for (int j = 0; j <= 6 - i; j++)
    {
        var p = a + (b - a) * (i / 6f) + (c - a) * (j / 6f);
        if (p.y < 0.05f || p.y > 2.5f) continue;
        int ix = UnityEngine.Mathf.FloorToInt((p.x - x0) / C), iz = UnityEngine.Mathf.FloorToInt((p.z - z0) / C);
        if (ix >= 0 && ix < nx && iz >= 0 && iz < nz) { bark[ix, iz] = true; top[ix, iz] = UnityEngine.Mathf.Max(top[ix, iz], p.y); }
    }
}
var sb = new System.Text.StringBuilder();
for (int iz = nz - 1; iz >= 0; iz--)
{
    float z = z0 + (iz + 0.5f) * C;
    sb.Append(z.ToString("0.0").PadLeft(5)).Append(' ');
    for (int ix = 0; ix < nx; ix++)
    {
        float x = x0 + (ix + 0.5f) * C;
        var p = new UnityEngine.Vector3(x, 0.02f, z);
        bool cap = false;
        foreach (var cc in tr.GetComponents<UnityEngine.CapsuleCollider>()) { var w = tr.TransformPoint(cc.center); if (new UnityEngine.Vector2(w.x - x, w.z - z).magnitude < cc.radius) cap = true; }
        bool free = !UnityEngine.Physics.CheckCapsule(p + UnityEngine.Vector3.up * 0.3f, p + UnityEngine.Vector3.up * 0.7f, 0.2f, ~0, UnityEngine.QueryTriggerInteraction.Ignore);
        sb.Append(cap ? 'o' : bark[ix, iz] ? (free ? (top[ix, iz] >= 0.9f ? 'X' : top[ix, iz] >= 0.45f ? 'x' : ',') : '#') : (free ? '.' : ' '));
    }
    sb.AppendLine();
}
sb.AppendLine("      x de -6 (izq.) a 6, celdas de 0,25 m; X = corteza de 0,9 m o más donde el gato cabe, x = de 0,45 a 0,9, «,» = más baja; o = cápsula de bloqueo; . = libre");
foreach (var cc in tr.GetComponents<UnityEngine.CapsuleCollider>()) { var w = tr.TransformPoint(cc.center); sb.AppendLine("cápsula (" + w.x.ToString("0.00") + ", " + w.z.ToString("0.00") + ") r " + cc.radius); }
return sb.ToString();
