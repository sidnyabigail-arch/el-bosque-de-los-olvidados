// Paseante de la prueba de los pájaros: anda una lista de puntos con el mando virtual «Pers2Pad», como una persona. Corre dentro
// de InputSystem.onBeforeUpdate solo en las actualizaciones del juego (Dynamic) y solo encola estados del mando: el stick
// apunta al siguiente punto según la cámara y se suelta al final. No llama a ningún componente del juego. Llega a un punto a
// 1,3 m. Si en 4 s no se ha acercado medio metro, se aparta a un lado 1 s; si un punto le cuesta más de 14 s, lo salta (y lo
// apunta). Con __CORRE__ = true lleva L3 (correr). Estado en AppDomain «pajarosPaseo»; se quita con pajaros.sh → paseo_off.
var ruta = "__RUTA__";
bool corre = __CORRE__;
var pad = (UnityEngine.InputSystem.Gamepad)System.Linq.Enumerable.First(UnityEngine.InputSystem.InputSystem.devices, d => d.name == "Pers2Pad");
var old = System.AppDomain.CurrentDomain.GetData("pajarosPaseoCb") as System.Action;
if (old != null) UnityEngine.InputSystem.InputSystem.onBeforeUpdate -= old;
var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
var inv = System.Globalization.CultureInfo.InvariantCulture;
var puntos = new System.Collections.Generic.List<UnityEngine.Vector3>();
foreach (var par in ruta.Split(';'))
{
    var xz = par.Split(',');
    puntos.Add(new UnityEngine.Vector3(float.Parse(xz[0], inv), 0f, float.Parse(xz[1], inv)));
}
int i = 0, saltados = 0;
float inicio = -1f, desde = 0f, mejor = float.MaxValue, mejorDesde = 0f, aparta = -1f, andado = 0f;
UnityEngine.Vector3 antes = cat.transform.position;
string nota = "";
System.Action cb = null;
cb = () =>
{
    if (!UnityEngine.Application.isPlaying) return;
    if (UnityEngine.InputSystem.LowLevel.InputState.currentUpdateType != UnityEngine.InputSystem.LowLevel.InputUpdateType.Dynamic) return;
    float t = UnityEngine.Time.time;
    if (inicio < 0f) { inicio = t; desde = t; mejorDesde = t; }
    var s = new UnityEngine.InputSystem.LowLevel.GamepadState();
    var p = cat.transform.position;
    andado += UnityEngine.Vector3.ProjectOnPlane(p - antes, UnityEngine.Vector3.up).magnitude;
    antes = p;
    if (i < puntos.Count)
    {
        var d = puntos[i] - p; d.y = 0f;
        if (d.magnitude < 1.3f) { i++; desde = t; mejor = float.MaxValue; mejorDesde = t; }
        else
        {
            if (d.magnitude < mejor - 0.5f) { mejor = d.magnitude; mejorDesde = t; }
            if (t - mejorDesde > 4f && aparta < 0f) { aparta = t; mejorDesde = t; }
            if (t - desde > 14f) { i++; saltados++; nota += " salta " + i; desde = t; mejor = float.MaxValue; mejorDesde = t; }
            var cam = UnityEngine.Camera.main.transform;
            var f = UnityEngine.Vector3.ProjectOnPlane(cam.forward, UnityEngine.Vector3.up).normalized;
            var r = UnityEngine.Vector3.ProjectOnPlane(cam.right, UnityEngine.Vector3.up).normalized;
            var n = d.normalized;
            if (aparta >= 0f) { if (t - aparta < 1f) n = UnityEngine.Vector3.Cross(UnityEngine.Vector3.up, n); else aparta = -1f; }
            s.leftStick = new UnityEngine.Vector2(UnityEngine.Vector3.Dot(n, r), UnityEngine.Vector3.Dot(n, f)).normalized;
            if (corre) s = s.WithButton(UnityEngine.InputSystem.LowLevel.GamepadButton.LeftStick);
        }
    }
    UnityEngine.InputSystem.InputSystem.QueueStateEvent(pad, s);
    string estado = i >= puntos.Count ? "acabado" : "punto " + (i + 1) + "/" + puntos.Count;
    System.AppDomain.CurrentDomain.SetData("pajarosPaseo", estado + " · " + (t - inicio).ToString("0.0", inv) + " s · " + andado.ToString("0", inv) + " m · en "
        + p.x.ToString("0.0", inv) + " " + p.z.ToString("0.0", inv) + " · saltados " + saltados + nota);
    if (i >= puntos.Count) { UnityEngine.InputSystem.InputSystem.onBeforeUpdate -= cb; System.AppDomain.CurrentDomain.SetData("pajarosPaseoCb", null); }
};
UnityEngine.InputSystem.InputSystem.onBeforeUpdate += cb;
System.AppDomain.CurrentDomain.SetData("pajarosPaseoCb", cb);
System.AppDomain.CurrentDomain.SetData("pajarosPaseo", "empieza");
return "paseante puesto: " + puntos.Count + " puntos" + (corre ? ", corriendo" : "");
