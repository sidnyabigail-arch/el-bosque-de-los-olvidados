// Fotogramas por segundo en Play: tras 40 fotogramas de calentamiento, mide __N__ fotogramas seguidos (tiempo real de cada
// uno) y apunta media, mediana, percentil 95 y peor, con las cifras de dibujo del Editor (UnityStats) y lo que es del gato
// (triángulos de su malla, materiales). Resultado en AppDomain «gatoFps» (lo lee pasos.sh).
var old = System.AppDomain.CurrentDomain.GetData("gatoFpsCb") as UnityEngine.Events.UnityAction;
if (old != null) UnityEngine.Application.onBeforeRender -= old;
int total = __N__, n = 0;
var times = new System.Collections.Generic.List<float>();
long tris = 0, verts = 0; int batches = 0, setpass = 0, samples = 0;
System.AppDomain.CurrentDomain.SetData("gatoFps", "midiendo");
UnityEngine.Events.UnityAction cb = null;
cb = () =>
{
    if (!UnityEngine.Application.isPlaying) return;
    n++;
    if (n <= 40) return;
    times.Add(UnityEngine.Time.unscaledDeltaTime);
    if (n % 10 == 0) { tris += UnityEditor.UnityStats.triangles; verts += UnityEditor.UnityStats.vertices; batches += UnityEditor.UnityStats.drawCalls; setpass += UnityEditor.UnityStats.setPassCalls; samples++; }
    if (times.Count < total) return;
    UnityEngine.Application.onBeforeRender -= cb;
    times.Sort();
    float mean = 0f; foreach (var t in times) mean += t; mean /= times.Count;
    var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
    var smr = cat.GetComponentInChildren<UnityEngine.SkinnedMeshRenderer>();
    string mine = smr == null ? "-" : smr.sharedMesh.name + " " + (smr.sharedMesh.triangles.Length / 3) + " triángulos, " + smr.sharedMaterials.Length + " materiales (" + smr.sharedMaterials[0].name + "), " + smr.bones.Length + " huesos";
    System.AppDomain.CurrentDomain.SetData("gatoFps", "fps " + (1f / mean).ToString("0.0") + " (media de " + times.Count + "; " + (mean * 1000f).ToString("0.00") + " ms) · mediana " + (times[times.Count / 2] * 1000f).ToString("0.00") + " ms · p95 " + (times[(int)(times.Count * 0.95f)] * 1000f).ToString("0.00") + " ms · peor " + (times[times.Count - 1] * 1000f).ToString("0.00") + " ms · escena: " + (tris / UnityEngine.Mathf.Max(1, samples)) + " triángulos, " + (batches / UnityEngine.Mathf.Max(1, samples)) + " llamadas de dibujo, " + (setpass / UnityEngine.Mathf.Max(1, samples)) + " SetPass · gato: " + mine);
};
UnityEngine.Application.onBeforeRender += cb;
System.AppDomain.CurrentDomain.SetData("gatoFpsCb", cb);
return "midiendo " + total + " fotogramas";
