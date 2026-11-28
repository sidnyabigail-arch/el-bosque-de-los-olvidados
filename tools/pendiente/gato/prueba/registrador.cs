// Registrador del gato de Tripo en Play (el del combate, más la cola, el cabo de la bufanda y los pies): en cada fotograma (Application.onBeforeRender) apunta en por_fotograma.txt el reloj (de
// juego, real y timeScale), el gato (posición, rumbo, velocidad, fase de CatCombat, paso de la cadena, tiempo de la acción,
// invulnerable, vida), su Animator (estado, tiempo normalizado, acción de CatAnimation, inclinación), la Corteza más cercana
// y la cámara (trauma, negro, parada de golpe). Mientras el jugador pide una ráfaga (AppDomain «combateCaptura» = nombre)
// guarda además la imagen de ese fotograma: con una cámara de prueba que copia la de juego (con su sacudida) más cerca del
// gato (JPG 960×600); las ráfagas que empiezan por «pantalla» guardan la pantalla de juego tal cual (con la interfaz y el
// fundido). Cada imagen apunta su línea en <ráfaga>_indice.txt. No toca nada del juego. Se quita con combate.sh → registra_off.
var dir = "__DIR__";
var old = System.AppDomain.CurrentDomain.GetData("combateRegCb") as UnityEngine.Events.UnityAction;
if (old != null) UnityEngine.Application.onBeforeRender -= old;
System.IO.Directory.CreateDirectory(dir);
string logPath = System.IO.Path.Combine(dir, "por_fotograma.txt");
System.IO.File.WriteAllText(logPath, "fotograma t_juego t_real timeScale | gato x z rumbo vel fase paso t_acción inv vida | anim estado t_norm acción incl_adelante/lado | huesos Tail3 Bufanda3 (rotación local, euler) pies (dedos) y manos izq/der (x y z del mundo) | corteza | cámara\n");
string[] names = { "Locomoción", "GiroDerecha", "Golpe", "Reves", "Remate", "Esquiva", "EsquivaAtras", "Impacto", "Derrota", "Giro", "Frenada", "ArranqueCarrera", "Ataque", "Usar", "Resonar", "Subir", "Despertar", "Empujar", "Alcanzar" };
UnityEngine.Camera shotCam = null; UnityEngine.RenderTexture rt = null; UnityEngine.Texture2D tex = null;
const int W = 960, H = 600;
string lastTag = null; int index = 0;
UnityEngine.Transform[] bones = null; UnityEngine.Animator bonesOf = null;
System.Func<UnityEngine.Animator, string> stateOf = a =>
{
    if (a == null || !a.isActiveAndEnabled) return "-";
    var i = a.GetCurrentAnimatorStateInfo(0); string s = "?";
    foreach (var n in names) if (i.shortNameHash == UnityEngine.Animator.StringToHash(n)) s = n;
    if (a.IsInTransition(0)) { var x = a.GetNextAnimatorStateInfo(0); foreach (var n in names) if (x.shortNameHash == UnityEngine.Animator.StringToHash(n)) s += ">" + n; }
    return s + " " + i.normalizedTime.ToString("0.00");
};
UnityEngine.Events.UnityAction cb = null;
cb = () =>
{
    if (!UnityEngine.Application.isPlaying) return;
    var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
    if (cat == null) return;
    var combat = cat.GetComponent<ElBosque.Combat.CatCombat>();
    var anim = cat.GetComponent<ElBosque.Player.CatAnimation>();
    var animator = cat.GetComponentInChildren<UnityEngine.Animator>();
    var health = cat.GetComponent<ElBosque.Combat.Health>();
    var director = UnityEngine.Object.FindAnyObjectByType<ElBosque.Cameras.CameraDirector>();
    ElBosque.Combat.Corteza k = null;
    foreach (var c in UnityEngine.Object.FindObjectsByType<ElBosque.Combat.Corteza>(UnityEngine.FindObjectsInactive.Exclude))
        if (k == null || (c.transform.position - cat.transform.position).sqrMagnitude < (k.transform.position - cat.transform.position).sqrMagnitude) k = c;
    var p = cat.transform.position;
    var sb = new System.Text.StringBuilder();
    sb.Append(UnityEngine.Time.frameCount).Append(' ').Append(UnityEngine.Time.time.ToString("0.000")).Append(' ').Append(UnityEngine.Time.unscaledTime.ToString("0.000")).Append(' ').Append(UnityEngine.Time.timeScale.ToString("0.00"));
    sb.Append(" | gato ").Append(p.x.ToString("0.000")).Append(' ').Append(p.z.ToString("0.000")).Append(" y").Append(cat.transform.eulerAngles.y.ToString("0")).Append(" v").Append(cat.PlanarVelocity.magnitude.ToString("0.00"));
    sb.Append(' ').Append(combat.Phase).Append(" paso").Append(combat.ChainStep).Append(" t").Append(combat.ActionTime.ToString("0.000")).Append(combat.IsInvulnerable ? " INV" : "").Append(" vida").Append(health.Current);
    sb.Append(" | anim ").Append(stateOf(animator)).Append(' ').Append(anim != null ? anim.CurrentAction : "").Append(" incl ").Append(anim != null ? anim.LeanPitch.ToString("0.0") + "/" + anim.LeanRoll.ToString("0.0") : "-");
    if (animator != null)
    {
        if (bones == null || bonesOf != animator)
        {
            bonesOf = animator; bones = new UnityEngine.Transform[2];
            foreach (var t in animator.GetComponentsInChildren<UnityEngine.Transform>(true)) { if (t.name == "Tail3") bones[0] = t; if (t.name == "Bufanda3") bones[1] = t; }
        }
        System.Func<UnityEngine.Transform, string> rot = t => t == null ? "-" : t.localEulerAngles.x.ToString("0.0") + "/" + t.localEulerAngles.y.ToString("0.0") + "/" + t.localEulerAngles.z.ToString("0.0");
        System.Func<UnityEngine.HumanBodyBones, string> foot = b => { var t = animator.isHuman ? animator.GetBoneTransform(b) : null; return t == null ? "-" : t.position.x.ToString("0.0000") + " " + t.position.y.ToString("0.0000") + " " + t.position.z.ToString("0.0000"); };
        sb.Append(" | huesos ").Append(rot(bones[0])).Append(' ').Append(rot(bones[1])).Append(" pies ").Append(foot(UnityEngine.HumanBodyBones.LeftToes)).Append(" , ").Append(foot(UnityEngine.HumanBodyBones.RightToes))
          .Append(" manos ").Append(foot(UnityEngine.HumanBodyBones.LeftHand)).Append(" , ").Append(foot(UnityEngine.HumanBodyBones.RightHand));
    }
    if (k != null)
    {
        var kp = k.transform.position;
        sb.Append(" | corteza ").Append(k.Current).Append(' ').Append(k.StateTime.ToString("0.00")).Append(" vida").Append(k.Health.Current).Append(' ').Append(kp.x.ToString("0.000")).Append(' ').Append(kp.z.ToString("0.000"))
          .Append(" a ").Append(UnityEngine.Vector3.ProjectOnPlane(kp - p, UnityEngine.Vector3.up).magnitude.ToString("0.00"));
    }
    if (director != null) sb.Append(" | ").Append(director.Target).Append(director.IsTransitioning ? "→" : "").Append(" trauma ").Append(director.Trauma.ToString("0.00")).Append(" sacudida ").Append((director.LastShakeOffset * 100f).ToString("0.0")).Append("cm").Append(" negro ").Append(director.FadeAlpha.ToString("0.00"));
    if (ElBosque.Combat.HitStop.Active) sb.Append(" PARADA");
    string tag = System.AppDomain.CurrentDomain.GetData("combateCaptura") as string;
    if (tag != null) sb.Append(" [").Append(tag).Append(']');
    System.IO.File.AppendAllText(logPath, sb.ToString() + "\n");

    if (tag != lastTag) { lastTag = tag; index = 0; }
    if (tag == null) return;
    int stride = System.AppDomain.CurrentDomain.GetData("combatePaso") is int n0 && n0 > 0 ? n0 : 1;
    int i0 = index++;
    if (i0 % stride != 0 || i0 >= 600) return;
    string file = System.IO.Path.Combine(dir, tag + "_" + i0.ToString("000"));
    System.IO.File.AppendAllText(System.IO.Path.Combine(dir, tag + "_indice.txt"), System.IO.Path.GetFileName(file) + " | " + sb.ToString() + "\n");
    if (tag.StartsWith("pantalla"))
    {
        UnityEngine.ScreenCapture.CaptureScreenshot(file + ".png");
        return;
    }
    var main = UnityEngine.Camera.main;
    if (shotCam == null)
    {
        var go = new UnityEngine.GameObject("Cámara de prueba (gato)");
        shotCam = go.AddComponent<UnityEngine.Camera>();
        rt = new UnityEngine.RenderTexture(W, H, 24);
        tex = new UnityEngine.Texture2D(W, H, UnityEngine.TextureFormat.RGB24, false);
    }
    shotCam.CopyFrom(main);
    shotCam.enabled = false;
    shotCam.aspect = (float)W / H;
    if (main.orthographic) shotCam.orthographicSize = main.orthographicSize * 0.42f;
    else shotCam.fieldOfView = main.fieldOfView * 0.42f;
    shotCam.transform.SetPositionAndRotation(main.transform.position, main.transform.rotation);
    shotCam.targetTexture = rt; shotCam.Render(); shotCam.targetTexture = null;
    var prev = UnityEngine.RenderTexture.active; UnityEngine.RenderTexture.active = rt;
    tex.ReadPixels(new UnityEngine.Rect(0, 0, W, H), 0, 0); tex.Apply(); UnityEngine.RenderTexture.active = prev;
    System.IO.File.WriteAllBytes(file + ".jpg", UnityEngine.ImageConversion.EncodeToJPG(tex, 88));
};
UnityEngine.Application.onBeforeRender += cb;
System.AppDomain.CurrentDomain.SetData("combateRegCb", cb);
return "registrador (gato) puesto en " + dir;
