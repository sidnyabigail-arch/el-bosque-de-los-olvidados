// Registrador de la Corteza en Play: en cada fotograma (Application.onBeforeRender) mira las Cortezas activas y pide capturas
// de pantalla en momentos fijos de cada ataque (aviso al 15, 42, 62 y 80 %; golpe a 0,03, 0,10 y 0,18 s; recuperación a 0,15,
// 0,45 y 0,85 s), de la derrota (de 0,1 a 6,2 s) y cuando el gato recibe un golpe o se reintenta el encuentro. Apunta cada cambio
// de estado, de vida y de reintentos con su instante. No toca nada del juego. Una captura por fotograma (en cola).
// Las capturas son de una cámara de prueba propia (1280×720, JPG), en diagonal delante de la Corteza y desde arriba como la
// isométrica pero más cerca: así ni el gato la tapa ni la tercera persona del final la deja fuera, y el Editor no se frena
// (la pantalla del Editor es 4K: cada captura de pantalla costaba ~0,3 s). Además, del primer ataque se guarda también la
// pantalla de juego tal cual («_pantalla», con la interfaz) en el aviso y en el golpe, y la del reintento.
// Lo pone corteza.sh → registra <etiqueta>; estado en AppDomain «cortezaReg»; se quita con registra_off.
var dir = "__DIR__"; var tag = "__TAG__";
var old = System.AppDomain.CurrentDomain.GetData("cortezaRegCb") as UnityEngine.Events.UnityAction;
if (old != null) UnityEngine.Application.onBeforeRender -= old;
System.IO.Directory.CreateDirectory(dir);
foreach (var f in System.IO.Directory.GetFiles(dir, tag + "_*")) System.IO.File.Delete(f);
string logPath = System.IO.Path.Combine(dir, tag + "_registro.txt");
System.IO.File.WriteAllText(logPath, "");
var state = new System.Collections.Generic.Dictionary<ElBosque.Combat.Corteza, ElBosque.Combat.Corteza.State>();
var attackOf = new System.Collections.Generic.Dictionary<ElBosque.Combat.Corteza, int>();
var lifeOf = new System.Collections.Generic.Dictionary<ElBosque.Combat.Corteza, int>();
var taken = new System.Collections.Generic.HashSet<string>();
var queue = new System.Collections.Generic.Queue<(string name, ElBosque.Combat.Corteza who, bool screen)>();
UnityEngine.Camera shotCam = null; UnityEngine.RenderTexture rt = null; UnityEngine.Texture2D tex = null;
System.Action<string, ElBosque.Combat.Corteza> shoot = (name, k) =>
{
    if (shotCam == null)
    {
        var go = new UnityEngine.GameObject("Cámara de prueba (Corteza)");
        shotCam = go.AddComponent<UnityEngine.Camera>();
        shotCam.CopyFrom(UnityEngine.Camera.main);
        shotCam.enabled = false;
        shotCam.orthographic = false;
        shotCam.fieldOfView = 30f;
        if (rt == null) { rt = new UnityEngine.RenderTexture(1280, 720, 24); tex = new UnityEngine.Texture2D(1280, 720, UnityEngine.TextureFormat.RGB24, false); }
    }
    var rot = UnityEngine.Quaternion.Euler(48f, k.transform.eulerAngles.y + 210f, 0f);
    var target = k.transform.position + k.transform.forward * 0.7f + UnityEngine.Vector3.up * 0.35f;
    shotCam.transform.SetPositionAndRotation(target - rot * UnityEngine.Vector3.forward * 6.2f, rot);
    shotCam.targetTexture = rt; shotCam.Render(); shotCam.targetTexture = null;
    var prev = UnityEngine.RenderTexture.active; UnityEngine.RenderTexture.active = rt;
    tex.ReadPixels(new UnityEngine.Rect(0, 0, 1280, 720), 0, 0); tex.Apply(); UnityEngine.RenderTexture.active = prev;
    System.IO.File.WriteAllBytes(System.IO.Path.Combine(dir, name + ".jpg"), UnityEngine.ImageConversion.EncodeToJPG(tex, 90));
};
float[] windup = { 0.15f, 0.42f, 0.62f, 0.8f }, strike = { 0.03f, 0.1f, 0.18f }, recovery = { 0.15f, 0.45f, 0.85f };
float[] disarm = { 0.1f, 0.5f, 1.0f, 1.5f, 2.0f, 2.5f, 3.0f, 3.6f, 4.3f, 4.7f, 5.1f, 5.5f, 6.2f };
int attacks = 0, shots = 0, catLife = -1, retries = -1, hurts = 0, sweeps = 0;
float retryShotAt = -1f;
System.Func<UnityEngine.Vector3, string> v = p => p.x.ToString("0.00") + " " + p.y.ToString("0.00") + " " + p.z.ToString("0.00");
System.Action<string> note = s => System.IO.File.AppendAllText(logPath, UnityEngine.Time.time.ToString("0.00") + " " + s + "\n");
UnityEngine.Events.UnityAction cb = null;
cb = () =>
{
    if (!UnityEngine.Application.isPlaying) return;
    var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
    if (cat == null) return;
    var catHealth = cat.GetComponent<ElBosque.Combat.Health>();
    var combat = cat.GetComponent<ElBosque.Combat.CatCombat>();
    var director = UnityEngine.Object.FindAnyObjectByType<ElBosque.Cameras.CameraDirector>();
    string catText = "gato " + v(cat.transform.position) + " vida " + catHealth.Current + (combat != null && combat.IsDodging ? " ESQUIVANDO" : "") + (combat != null && combat.IsAttacking ? " golpeando" : "")
        + " " + cat.GetComponent<ElBosque.Player.PlayerInputReader>().Context + (director != null && director.Target == ElBosque.Cameras.CameraDirector.Mode.Iso && director.IsCameraSafe ? "" : " (cámara sin ISO estable)");
    if (catLife >= 0 && catHealth.Current < catLife) { hurts++; note("GATO HERIDO " + catText); if (taken.Add("dano" + hurts)) queue.Enqueue((tag + "_dano" + hurts, null, false)); }
    catLife = catHealth.Current;
    int r = 0;
    foreach (var e in UnityEngine.Object.FindObjectsByType<ElBosque.Combat.EncounterController>(UnityEngine.FindObjectsInactive.Exclude)) r += e.Retries;
    if (retries >= 0 && r > retries) { note("REINTENTO " + r + " " + catText); queue.Enqueue((tag + "_reintento" + r + "_pantalla", null, true)); retryShotAt = UnityEngine.Time.time + 1.2f; }
    retries = r;
    if (retryShotAt > 0f && UnityEngine.Time.time >= retryShotAt) { queue.Enqueue((tag + "_reintento" + r + "b_pantalla", null, true)); retryShotAt = -1f; }
    int n = 0;
    ElBosque.Combat.Corteza nearest = null;
    foreach (var k in UnityEngine.Object.FindObjectsByType<ElBosque.Combat.Corteza>(UnityEngine.FindObjectsInactive.Exclude))
    {
        n++;
        if (nearest == null || (k.transform.position - cat.transform.position).sqrMagnitude < (nearest.transform.position - cat.transform.position).sqrMagnitude) nearest = k;
        string who = k.transform.parent.name.Contains("noche") ? "n" + n : "c";
        ElBosque.Combat.Corteza.State prev;
        bool known = state.TryGetValue(k, out prev);
        if (!known || prev != k.Current)
        {
            state[k] = k.Current;
            if (k.Current == ElBosque.Combat.Corteza.State.Windup)
            {
                attackOf[k] = ++attacks;
                if (k.CurrentPattern == ElBosque.Combat.Corteza.Pattern.Sweep) sweeps++;
            }
            var local = k.transform.InverseTransformPoint(cat.transform.position);
            note(who + " " + (known ? prev.ToString() : "-") + " -> " + k.Current + " " + k.CurrentPattern + " ataque " + (attackOf.ContainsKey(k) ? attackOf[k] : 0)
                + " vida " + k.Health.Current + " | " + catText + " | gato en ejes de ella x " + local.x.ToString("0.00") + " z " + local.z.ToString("0.00"));
        }
        int life;
        if (lifeOf.TryGetValue(k, out life) && k.Health.Current != life) note(who + " VIDA " + life + " -> " + k.Health.Current + " | " + catText);
        lifeOf[k] = k.Health.Current;
        int a = attackOf.ContainsKey(k) ? attackOf[k] : 0;
        float t = k.StateTime;
        string p = k.CurrentPattern == ElBosque.Combat.Corteza.Pattern.Sweep ? "b" : "r";
        // Las tres primeras de cada patrón enteras; después, solo el golpe.
        bool full = a <= 3 || (p == "b" && sweeps <= 3);
        switch (k.Current)
        {
            case ElBosque.Combat.Corteza.State.Windup:
                if (full) for (int i = 0; i < windup.Length; i++) if (t >= windup[i] * k.WindupDuration && taken.Add(who + a + "w" + i))
                {
                    queue.Enqueue((tag + "_" + who + "_a" + a + p + "_1aviso" + i, k, false));
                    if (a == 1 && i == 2) queue.Enqueue((tag + "_" + who + "_a" + a + p + "_1aviso" + i + "_pantalla", k, true));
                }
                break;
            case ElBosque.Combat.Corteza.State.Strike:
                for (int i = 0; i < strike.Length; i++) if ((full || i == 1) && t >= strike[i] && taken.Add(who + a + "s" + i))
                {
                    queue.Enqueue((tag + "_" + who + "_a" + a + p + "_2golpe" + i, k, false));
                    if (a == 1 && i == 1) queue.Enqueue((tag + "_" + who + "_a" + a + p + "_2golpe" + i + "_pantalla", k, true));
                }
                break;
            case ElBosque.Combat.Corteza.State.Recovery:
                if (full) for (int i = 0; i < recovery.Length; i++) if (t >= recovery[i] && taken.Add(who + a + "r" + i)) queue.Enqueue((tag + "_" + who + "_a" + a + p + "_3recupera" + i, k, false));
                break;
            case ElBosque.Combat.Corteza.State.Disarmed:
                for (int i = 0; i < disarm.Length; i++) if (t >= disarm[i] && t < disarm[i] + 0.4f && taken.Add(who + "d" + i))
                {
                    queue.Enqueue((tag + "_" + who + "_derrota" + i.ToString("00"), k, false));
                    var body = k.transform.Find("Cuerpo");
                    note(who + " derrota t " + t.ToString("0.00") + " cuerpo " + (body != null && body.gameObject.activeSelf ? "y " + body.localPosition.y.ToString("0.00") : "apagado") + " colisión " + k.GetComponent<UnityEngine.CharacterController>().enabled + (k.Vanished ? " SIN RESTOS" : ""));
                }
                break;
        }
    }
    if (queue.Count > 0)
    {
        var shot = queue.Dequeue();
        var who = shot.who != null ? shot.who : nearest;
        if (shot.screen || who == null) UnityEngine.ScreenCapture.CaptureScreenshot(System.IO.Path.Combine(dir, shot.name + ".png"));
        else shoot(shot.name, who);
        shots++;
        note("captura " + shot.name + " | " + catText);
    }
    System.AppDomain.CurrentDomain.SetData("cortezaReg", "va " + shots + " capturas, " + attacks + " ataques (" + sweeps + " barridos), " + hurts + " golpes al gato, " + r + " reintentos");
};
UnityEngine.Application.onBeforeRender += cb;
System.AppDomain.CurrentDomain.SetData("cortezaRegCb", cb);
System.AppDomain.CurrentDomain.SetData("cortezaReg", "esperando");
return "registrador puesto";
