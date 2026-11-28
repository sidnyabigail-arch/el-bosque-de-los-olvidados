// Registrador de un corto en Play: en cada fotograma (Application.onBeforeRender), mientras hay un Cutscene en curso, pide
// una captura cada PASO segundos del corto y apunta el estado; después del corto, cuatro capturas más y se quita solo.
// No toca nada del juego. Lo pone corto.sh → registra <etiqueta> <paso>; estado en AppDomain «corto».
var dir = "__DIR__"; var tag = "__TAG__"; float step = __PASO__f;
var old = System.AppDomain.CurrentDomain.GetData("cortoCb") as UnityEngine.Events.UnityAction;
if (old != null) UnityEngine.Application.onBeforeRender -= old;
float next = 0f, endedAt = -1f, lineAt = -1f; int shots = 0, after = 0, lines = 0; bool began = false;
ElBosque.Dialogue.DialogueLine lastLine = null;
var talkRunner = UnityEngine.Object.FindAnyObjectByType<ElBosque.Dialogue.DialogueRunner>();
float[] afterTimes = { 0.3f, 1.2f, 2.5f, 4f };
System.IO.Directory.CreateDirectory(dir);
string logPath = System.IO.Path.Combine(dir, tag + "_registro.txt");
System.IO.File.WriteAllText(logPath, "");
System.Func<UnityEngine.Vector3, string> v = p => p.x.ToString("0.00") + " " + p.y.ToString("0.00") + " " + p.z.ToString("0.00");
UnityEngine.Events.UnityAction cb = null;
cb = () =>
{
    if (!UnityEngine.Application.isPlaying) return;
    ElBosque.Mission.Cutscene c = null;
    foreach (var k in UnityEngine.Object.FindObjectsByType<ElBosque.Mission.Cutscene>(UnityEngine.FindObjectsInactive.Exclude)) if (k.IsPlaying) c = k;
    string shot;
    // Durante una conversación del corto su reloj está parado: se captura cada línea nueva, 0,45 s después (la cámara ya ha
    // cambiado de plano).
    var cur = talkRunner != null && talkRunner.IsRunning ? talkRunner.CurrentLine : null;
    if (c != null && cur != null && cur != lastLine) { lastLine = cur; lineAt = UnityEngine.Time.realtimeSinceStartup + 0.45f; }
    if (c != null && lineAt > 0f)
    {
        if (UnityEngine.Time.realtimeSinceStartup < lineAt) return;
        lineAt = -1f; lines++;
        shot = tag + "_" + ((int)(c.CurrentTime * 100f)).ToString("0000") + "d" + lines.ToString("00");
    }
    else if (c != null)
    {
        began = true;
        if (c.CurrentTime < next) return;
        shot = tag + "_" + ((int)(c.CurrentTime * 100f)).ToString("0000");
        next = (UnityEngine.Mathf.Floor(c.CurrentTime / step) + 1f) * step;
    }
    else
    {
        if (!began) return;
        if (endedAt < 0f) endedAt = UnityEngine.Time.realtimeSinceStartup;
        if (after >= afterTimes.Length)
        {
            UnityEngine.Application.onBeforeRender -= cb;
            System.AppDomain.CurrentDomain.SetData("corto", "acabado " + shots);
            return;
        }
        if (UnityEngine.Time.realtimeSinceStartup - endedAt < afterTimes[after]) return;
        shot = tag + "_fin" + after;
        after++;
    }
    UnityEngine.ScreenCapture.CaptureScreenshot(System.IO.Path.Combine(dir, shot + ".png"));
    shots++;
    var line = new System.Text.StringBuilder(shot);
    foreach (var n in UnityEngine.Object.FindObjectsByType<ElBosque.Mission.NpcAnimator>(UnityEngine.FindObjectsInactive.Exclude))
        if (n.name.StartsWith("Pip")) line.Append(" | pip " + v(n.transform.position) + " y" + n.transform.eulerAngles.y.ToString("0") + " clip " + (n.CurrentClip ?? "-") + " bucle " + (n.CurrentLoop ?? "-") + (n.IsHolding ? " lleva" : ""));
    foreach (var p in UnityEngine.Object.FindObjectsByType<ElBosque.Interaction.Pickup>(UnityEngine.FindObjectsInactive.Include))
        if (p.name == "Carrete (suelo)") line.Append(" | carrete " + (p.gameObject.activeInHierarchy ? v(p.transform.position) + " esc " + p.transform.localScale.x.ToString("0.00") : "oculto"));
    var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
    var cam = UnityEngine.Camera.main;
    line.Append(" | gato " + v(cat.transform.position) + " y" + cat.transform.eulerAngles.y.ToString("0") + " " + cat.GetComponent<ElBosque.Player.PlayerInputReader>().Context);
    line.Append(" | cam " + v(cam.transform.position) + (cam.orthographic ? " orto" : " fov " + cam.fieldOfView.ToString("0")));
    line.Append(" | cine " + ElBosque.UI.Cinematics.Playing + (ElBosque.UI.Cinematics.SkipUnavailable ? " sin omitir" : ""));
    if (talkRunner != null && talkRunner.IsRunning && talkRunner.CurrentLine != null) line.Append(" | dice " + talkRunner.Speaker + ": " + talkRunner.CurrentLine.text);
    line.Append(" | t " + UnityEngine.Time.time.ToString("0.00") + " fps " + (1f / UnityEngine.Mathf.Max(UnityEngine.Time.unscaledDeltaTime, 0.001f)).ToString("0"));
    System.IO.File.AppendAllText(logPath, line + "\n");
    System.AppDomain.CurrentDomain.SetData("corto", "va " + shots + " " + shot);
};
UnityEngine.Application.onBeforeRender += cb;
System.AppDomain.CurrentDomain.SetData("cortoCb", cb);
System.AppDomain.CurrentDomain.SetData("corto", "esperando");
return "registrador puesto";
