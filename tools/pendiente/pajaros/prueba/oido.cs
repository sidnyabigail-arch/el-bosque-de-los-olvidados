// Oído de la prueba de los pájaros, en Play: en cada fotograma (Application.onBeforeRender) apunta en __DIR__
//   huidas.txt   cada pájaro que echa a volar (su pose de reposo se apaga): hora de juego y sin escalar, su bandada (el padre),
//                dónde está, a cuánto del gato y del oyente;
//   sonidos.txt  cada sonido que empieza en una voz del servicio de sonido (AudioService): clip, a cuánto del oyente, volumen de
//                la fuente, distancias y caída, la ganancia por distancia que le toca y el total en dB (volumen × distancia);
//   salida.txt   el nivel RMS (dBFS) de lo que sale por el oyente (AudioListener.GetOutputData, 1024 muestras) cada fotograma;
//   gato.txt     dónde está el gato cada 0,25 s.
// No toca nada del juego. Se quita con pajaros.sh → oido_off.
var dir = "__DIR__";
System.IO.Directory.CreateDirectory(dir);
var old = System.AppDomain.CurrentDomain.GetData("pajarosOidoCb") as UnityEngine.Events.UnityAction;
if (old != null) UnityEngine.Application.onBeforeRender -= old;
var inv = System.Globalization.CultureInfo.InvariantCulture;
System.Func<float, string> F = v => v.ToString("0.00", inv);
var birds = UnityEngine.Object.FindObjectsByType<ElBosque.Mission.FleeOnApproach>(UnityEngine.FindObjectsInactive.Include);
var rest = new UnityEngine.GameObject[birds.Length];
var was = new bool[birds.Length];
for (int i = 0; i < birds.Length; i++)
{
    foreach (UnityEngine.Transform c in birds[i].transform) if (c.name.StartsWith("Pajaro_Posado")) rest[i] = c.gameObject;
    was[i] = rest[i] != null && rest[i].activeSelf;
}
string huidas = System.IO.Path.Combine(dir, "huidas.txt"), sonidos = System.IO.Path.Combine(dir, "sonidos.txt"), salida = System.IO.Path.Combine(dir, "salida.txt"), gato = System.IO.Path.Combine(dir, "gato.txt");
System.IO.File.WriteAllText(huidas, "# t_juego t_real pájaro bandada x y z | a_gato a_oyente\n");
System.IO.File.WriteAllText(sonidos, "# t_juego t_real clip | a_oyente | volumen min max caida | ganancia_distancia dB_total\n");
System.IO.File.WriteAllText(salida, "# t_juego rms_dBFS\n");
System.IO.File.WriteAllText(gato, "# t_juego x z\n");
var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
UnityEngine.AudioSource[] sources = new UnityEngine.AudioSource[0];
float rescan = -1f, nextCat = -1f;
var lastClip = new System.Collections.Generic.Dictionary<UnityEngine.AudioSource, UnityEngine.AudioClip>();
var lastPlaying = new System.Collections.Generic.Dictionary<UnityEngine.AudioSource, bool>();
var lastTime = new System.Collections.Generic.Dictionary<UnityEngine.AudioSource, float>();
var buf = new float[1024];
int flights = 0, starts = 0;
var outLines = new System.Text.StringBuilder();
UnityEngine.Events.UnityAction cb = null;
cb = () =>
{
    if (!UnityEngine.Application.isPlaying) return;
    var svc = ElBosque.Audio.AudioService.Instance;
    if (svc == null || cat == null) return;
    var lis = svc.Listener;
    if (lis == null) return;
    float t = UnityEngine.Time.time, u = UnityEngine.Time.unscaledTime;
    var cp = cat.transform.position;
    for (int i = 0; i < birds.Length; i++)
    {
        if (birds[i] == null) continue;
        bool now = rest[i] != null && rest[i].activeSelf;
        if (was[i] && !now)
        {
            flights++;
            var bp = birds[i].transform.position;
            System.IO.File.AppendAllText(huidas, F(t) + " " + F(u) + " " + i + " " + birds[i].transform.parent.name.Replace(' ', '_') + " " + F(bp.x) + " " + F(bp.y) + " " + F(bp.z)
                + " | " + F(UnityEngine.Vector3.Distance(bp, cp)) + " " + F(UnityEngine.Vector3.Distance(bp, lis.position)) + "\n");
        }
        was[i] = now;
    }
    if (u > rescan) { sources = svc.GetComponentsInChildren<UnityEngine.AudioSource>(true); rescan = u + 2f; }
    foreach (var src in sources)
    {
        if (src == null) continue;
        bool playing = src.isPlaying; var clip = src.clip;
        bool wasPlaying = lastPlaying.TryGetValue(src, out bool wp) && wp;
        lastClip.TryGetValue(src, out var pc);
        float lt = lastTime.TryGetValue(src, out float l) ? l : 0f;
        bool started = playing && clip != null && !src.loop && (!wasPlaying || clip != pc || src.time + 0.05f < lt);
        if (started)
        {
            starts++;
            float d = src.spatialBlend > 0.5f ? UnityEngine.Vector3.Distance(src.transform.position, lis.position) : 0f;
            float g = 1f;
            if (src.spatialBlend > 0.5f)
            {
                if (src.rolloffMode == UnityEngine.AudioRolloffMode.Linear) g = UnityEngine.Mathf.Clamp01(1f - (d - src.minDistance) / UnityEngine.Mathf.Max(0.01f, src.maxDistance - src.minDistance));
                else g = d <= src.minDistance ? 1f : src.minDistance / UnityEngine.Mathf.Min(d, src.maxDistance);
                if (d <= src.minDistance) g = 1f;
            }
            float total = src.volume * g;
            System.IO.File.AppendAllText(sonidos, F(t) + " " + F(u) + " " + clip.name + " | " + F(d) + " | " + F(src.volume) + " " + F(src.minDistance) + " " + F(src.maxDistance) + " "
                + (src.spatialBlend > 0.5f ? src.rolloffMode.ToString() : "2D") + " | " + F(g) + " " + (total > 0f ? (20f * UnityEngine.Mathf.Log10(total)).ToString("0.0", inv) : "-inf") + "\n");
        }
        lastPlaying[src] = playing; lastClip[src] = clip; lastTime[src] = src.time;
    }
    UnityEngine.AudioListener.GetOutputData(buf, 0);
    double acc = 0; foreach (var x in buf) acc += x * x;
    double rms = System.Math.Sqrt(acc / buf.Length);
    outLines.Append(F(t)).Append(' ').Append(rms > 0 ? (20 * System.Math.Log10(rms)).ToString("0.0", inv) : "-120").Append('\n');
    if (u > nextCat)
    {
        nextCat = u + 0.25f;
        System.IO.File.AppendAllText(gato, F(t) + " " + F(cp.x) + " " + F(cp.z) + "\n");
        System.IO.File.AppendAllText(salida, outLines.ToString()); outLines.Clear();
    }
    System.AppDomain.CurrentDomain.SetData("pajarosOido", flights + " huidas, " + starts + " sonidos");
};
UnityEngine.Application.onBeforeRender += cb;
System.AppDomain.CurrentDomain.SetData("pajarosOidoCb", cb);
return "oído puesto: " + birds.Length + " pájaros, " + rest.Length + " poses de reposo · fase " + ElBosque.Audio.AudioService.Instance.CurrentPhase + " · fondo " + ElBosque.Audio.AudioService.Instance.CurrentAmbience;
