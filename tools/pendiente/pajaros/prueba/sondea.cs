// Sondeo SIN Play (no cambia nada): para cada pieza «__PIEZAS__» (nombres separados por «;») cuya caja contenga el punto dado
// («nombre@x,z»), lanza rayos desde arriba cada 0,1 m sobre su caja contra su malla (HandleUtility.IntersectRayMesh) y contra
// su colisión (Collider.Raycast), y escribe en __DATOS__/sondeo.txt los puntos donde se posaría un pájaro: x z altura_malla
// normal_y altura_colisión. Dice también qué es la malla (vértices, legible) y si el rayo por el punto dado acierta.
var inv = System.Globalization.CultureInfo.InvariantCulture;
var ix = typeof(UnityEditor.HandleUtility).GetMethod("IntersectRayMesh", System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.NonPublic);
var sb = new System.Text.StringBuilder();
string resumen = "IntersectRayMesh " + (ix != null) + "; ";
foreach (var pedido in "__PIEZAS__".Split(';'))
{
    var partes = pedido.Split('@'); var xz = partes[1].Split(',');
    float px = float.Parse(xz[0], inv), pz = float.Parse(xz[1], inv);
    foreach (var r in UnityEngine.Object.FindObjectsByType<UnityEngine.MeshRenderer>(UnityEngine.FindObjectsInactive.Exclude))
    {
        if (r.name != partes[0]) continue;
        var b = r.bounds;
        if (px < b.min.x - 0.5f || px > b.max.x + 0.5f || pz < b.min.z - 0.5f || pz > b.max.z + 0.5f) continue;
        var mf = r.GetComponent<UnityEngine.MeshFilter>(); var col = r.GetComponent<UnityEngine.Collider>();
        if (col == null) col = r.GetComponentInParent<UnityEngine.Collider>();
        sb.Append("# ").Append(pedido).Append(" · ").Append(r.transform.parent.name).Append(" · caja ").Append(b.min.ToString("F2")).Append(' ').Append(b.max.ToString("F2"))
          .Append(" · malla ").Append(mf.sharedMesh.name).Append(' ').Append(mf.sharedMesh.vertexCount).Append(" v legible ").Append(mf.sharedMesh.isReadable)
          .Append(" · colisión ").Append(col != null ? col.GetType().Name + " " + col.name + " " + col.bounds.min.ToString("F2") + " " + col.bounds.max.ToString("F2") : "ninguna").Append('\n');
        int hits = 0;
        for (float x = b.min.x; x <= b.max.x; x += 0.1f)
            for (float z = b.min.z; z <= b.max.z; z += 0.1f)
            {
                var ray = new UnityEngine.Ray(new UnityEngine.Vector3(x, b.max.y + 1f, z), UnityEngine.Vector3.down);
                object[] args = { ray, mf.sharedMesh, r.transform.localToWorldMatrix, null };
                bool ok = ix != null && (bool)ix.Invoke(null, args);
                UnityEngine.RaycastHit ch;
                bool cok = col != null && col.Raycast(ray, out ch, 20f);
                if (!cok) ch = default;
                if (!ok && !cok) continue;
                hits++;
                var h = ok ? (UnityEngine.RaycastHit)args[3] : default;
                sb.Append(x.ToString("0.00", inv)).Append(' ').Append(z.ToString("0.00", inv)).Append(' ')
                  .Append(ok ? h.point.y.ToString("0.00", inv) : "-").Append(' ').Append(ok ? h.normal.y.ToString("0.00", inv) : "-").Append(' ')
                  .Append(cok ? ch.point.y.ToString("0.00", inv) : "-").Append('\n');
            }
        resumen += pedido + " " + r.transform.parent.name + ": " + hits + " aciertos; ";
    }
}
System.IO.File.WriteAllText("__DATOS__/sondeo.txt", sb.ToString());
return resumen;
