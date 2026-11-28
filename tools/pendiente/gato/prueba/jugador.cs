// «Jugador» de la prueba del gato de Tripo (el del combate, con el modo «giros»): corre dentro de InputSystem.onBeforeUpdate (solo en las actualizaciones del juego,
// Dynamic) y solo encola estados del mando virtual «Pers2Pad» (stick, X golpe, B esquiva, Y resonancia, L3 correr), como una
// persona: no llama a ningún componente del juego. Lleva una lista de pasos; cada paso mira el estado y dice cuándo ha
// terminado. Pide las ráfagas del registrador (AppDomain «combateCaptura»). Modo __MODO__:
//   raiz     cadena de tres golpes contra la raíz de práctica (la rompe el remate), un golpe al aire, esquiva con stick y sin
//            stick, y arranque–carrera–frenada–carrera–media vuelta–giro al paso;
//   corteza  en el claro: quieto, encaja tres golpes (el primero en ráfaga) y cae (ráfaga de la pantalla con el fundido); al
//            volver, pulso durante el aviso y la cadena entera mientras está aturdida; si aún no cae, esquiva y golpea.
// Estado en AppDomain «jugador»; se quita con lib.sh → jugador_off.
var mode = "__MODO__";
var pad = (UnityEngine.InputSystem.Gamepad)System.Linq.Enumerable.First(UnityEngine.InputSystem.InputSystem.devices, d => d.name == "Pers2Pad");
var old = System.AppDomain.CurrentDomain.GetData("jugadorCb") as System.Action;
if (old != null) UnityEngine.InputSystem.InputSystem.onBeforeUpdate -= old;
var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
var combat = cat.GetComponent<ElBosque.Combat.CatCombat>();
var health = cat.GetComponent<ElBosque.Combat.Health>();
var director = UnityEngine.Object.FindAnyObjectByType<ElBosque.Cameras.CameraDirector>();
var chain = ElBosque.Combat.CatMoves.Chain;
int frame = 0, actStart = 0, act = 0, pressLeft = 0, fallbackSwings = 0;
var press = UnityEngine.InputSystem.LowLevel.GamepadButton.West;
UnityEngine.Vector2 stick = UnityEngine.Vector2.zero;
bool run = false;
string note = "";
System.Func<UnityEngine.Vector3, UnityEngine.Vector3> flat = v => UnityEngine.Vector3.ProjectOnPlane(v, UnityEngine.Vector3.up);
System.Func<UnityEngine.Vector3, UnityEngine.Vector2> toStick = d =>
{
    var cam = UnityEngine.Camera.main.transform;
    var f = flat(cam.forward).normalized; var r = flat(cam.right).normalized;
    return new UnityEngine.Vector2(UnityEngine.Vector3.Dot(d, r), UnityEngine.Vector3.Dot(d, f));
};
System.Action<string> cap = t => System.AppDomain.CurrentDomain.SetData("combateCaptura", t);
System.Action<UnityEngine.InputSystem.LowLevel.GamepadButton, int> tap = (b, n) => { press = b; pressLeft = n; };
System.Func<int> since = () => frame - actStart;
var acts = new System.Collections.Generic.List<System.Func<bool>>();
System.Action<int> wait = n => acts.Add(() => since() >= n);

if (mode == "raiz")
{
    var rootGo = UnityEngine.GameObject.Find("Raíz de práctica");
    var root = rootGo.transform.position;
    // Hacia el claro (sin la marca de Mora el encuentro no se arma): campo abierto.
    UnityEngine.Vector3 runDir = new UnityEngine.Vector3(0.43f, 0f, -0.9f).normalized;
    UnityEngine.Vector3 side = UnityEngine.Vector3.zero;
    acts.Add(() => { note = "espera"; return since() > 20 && combat.Phase == "listo"; });
    acts.Add(() =>
    {
        var d = flat(root - cat.transform.position);
        if (d.magnitude <= 0.80f) { stick = UnityEngine.Vector2.zero; return true; }
        stick = toStick(d.normalized) * (d.magnitude < 1.3f ? 0.35f : 0.8f); note = "va a la raíz " + d.magnitude.ToString("0.00");
        return false;
    });
    wait(14);
    acts.Add(() => { cap("raiz_cadena"); tap(UnityEngine.InputSystem.LowLevel.GamepadButton.West, 2); note = "golpe"; return true; });
    acts.Add(() => { if (combat.ChainStep == 0 && combat.ActionTime >= chain[0].ChainOpen + 0.034f) { tap(UnityEngine.InputSystem.LowLevel.GamepadButton.West, 2); note = "revés"; return true; } return false; });
    acts.Add(() => { if (combat.ChainStep == 1 && combat.ActionTime >= chain[1].ChainOpen + 0.034f) { tap(UnityEngine.InputSystem.LowLevel.GamepadButton.West, 2); note = "remate"; return true; } return false; });
    acts.Add(() => combat.ChainStep == 2);
    acts.Add(() => !combat.IsAttacking);
    acts.Add(() => { if (since() < 14) return false; cap(null); return true; });
    // Golpe al aire, de espaldas a la raíz.
    acts.Add(() => { var away = flat(cat.transform.position - root).normalized; side = UnityEngine.Vector3.Cross(UnityEngine.Vector3.up, away); stick = toStick(away) * 0.6f; note = "se aparta"; return since() >= 14; });
    acts.Add(() => { stick = UnityEngine.Vector2.zero; return since() >= 12; });
    acts.Add(() => { cap("aire"); tap(UnityEngine.InputSystem.LowLevel.GamepadButton.West, 2); note = "al aire"; return true; });
    acts.Add(() => since() > 3 && !combat.IsAttacking);
    acts.Add(() => { if (since() < 8) return false; cap(null); return true; });
    // Esquiva hacia un lado y sin stick (atrás).
    acts.Add(() => { cap("esquiva"); stick = toStick(side); tap(UnityEngine.InputSystem.LowLevel.GamepadButton.East, 3); note = "esquiva"; return true; });
    acts.Add(() => { if (since() == 4) stick = UnityEngine.Vector2.zero; return since() > 4 && !combat.IsDodging && !combat.IsDodgeRecovering; });
    acts.Add(() => { if (since() < 6) return false; cap(null); return true; });
    wait(10);
    acts.Add(() => { cap("esquiva_atras"); stick = UnityEngine.Vector2.zero; tap(UnityEngine.InputSystem.LowLevel.GamepadButton.East, 3); note = "esquiva atrás"; return true; });
    acts.Add(() => since() > 4 && !combat.IsDodging && !combat.IsDodgeRecovering);
    acts.Add(() => { if (since() < 6) return false; cap(null); return true; });
    wait(10);
    // Arranque, carrera, frenada, carrera, media vuelta, giro al paso y parada.
    acts.Add(() => { cap("locomocion"); stick = toStick(runDir); run = true; note = "corre"; return since() >= 30; });
    acts.Add(() => { stick = UnityEngine.Vector2.zero; run = false; note = "frena"; return since() >= 18; });
    acts.Add(() => { stick = toStick(runDir); run = true; note = "corre otra vez"; return since() >= 18; });
    acts.Add(() => { stick = toStick(-runDir); run = true; note = "media vuelta"; return since() >= 24; });
    acts.Add(() => { stick = toStick(UnityEngine.Vector3.Cross(UnityEngine.Vector3.up, -runDir)); run = false; note = "giro al paso"; return since() >= 22; });
    acts.Add(() => { stick = UnityEngine.Vector2.zero; note = "para"; return since() >= 16; });
    acts.Add(() => { cap(null); note = "acabado"; return true; });
}
else if (mode == "andar")
{
    // Marcha, marcha lenta y carrera largas en línea recta (para medir si los pies resbalan), con ráfaga.
    UnityEngine.Vector3 a = new UnityEngine.Vector3(0.43f, 0f, -0.9f).normalized;
    acts.Add(() => { note = "espera"; return since() > 20 && combat.Phase == "listo"; });
    acts.Add(() => { cap("andar"); stick = toStick(a); run = false; note = "anda"; return since() >= 60; });
    acts.Add(() => { stick = toStick(-a) * 0.45f; run = false; note = "anda despacio"; return since() >= 60; });
    acts.Add(() => { stick = toStick(a); run = true; note = "corre"; return since() >= 60; });
    acts.Add(() => { stick = UnityEngine.Vector2.zero; run = false; note = "para"; return since() >= 25; });
    acts.Add(() => { cap(null); note = "acabado"; return true; });
}
else if (mode == "giros")
{
    // Medias vueltas corriendo hacia la derecha y hacia la izquierda (150°: el lado no es ambiguo), con ráfaga.
    UnityEngine.Vector3 a = new UnityEngine.Vector3(0.43f, 0f, -0.9f).normalized;
    UnityEngine.Vector3 right = UnityEngine.Quaternion.Euler(0f, 150f, 0f) * a;
    UnityEngine.Vector3 left = UnityEngine.Quaternion.Euler(0f, -150f, 0f) * right;
    acts.Add(() => { note = "espera"; return since() > 20 && combat.Phase == "listo"; });
    acts.Add(() => { cap("giros"); stick = toStick(a); run = true; note = "corre"; return since() >= 30; });
    acts.Add(() => { stick = toStick(right); run = true; note = "media vuelta a la derecha"; return since() >= 26; });
    acts.Add(() => { stick = toStick(left); run = true; note = "media vuelta a la izquierda"; return since() >= 26; });
    acts.Add(() => { stick = UnityEngine.Vector2.zero; run = false; note = "frena"; return since() >= 20; });
    acts.Add(() => { cap(null); note = "acabado"; return true; });
}
else if (mode == "barrido")
{
    // El barrido de las Cortezas de la noche, en la del claro (se le enciende sweepEnabled solo en esta partida): pegado a
    // ella cuando empieza el ataque, quieto el primero (ráfaga «barrido»), esquivando hacia atrás el segundo.
    ElBosque.Combat.Corteza k = null;
    foreach (var c in UnityEngine.Object.FindObjectsByType<ElBosque.Combat.Corteza>(UnityEngine.FindObjectsInactive.Exclude))
        if (k == null || (c.transform.position - new UnityEngine.Vector3(8.5f, 0f, -50.6f)).sqrMagnitude < (k.transform.position - new UnityEngine.Vector3(8.5f, 0f, -50.6f)).sqrMagnitude) k = c;
    typeof(ElBosque.Combat.Corteza).GetField("sweepEnabled", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).SetValue(k, true);
    var into = new UnityEngine.Vector3(8.0f, 0f, -50.2f);
    System.Func<float> dist = () => flat(k.transform.position - cat.transform.position).magnitude;
    int sweeps = 0;
    acts.Add(() => { note = "espera"; return since() > 20 && combat.Phase == "listo"; });
    acts.Add(() =>
    {
        var d = flat(into - cat.transform.position);
        if (d.magnitude <= 0.4f || k.Current == ElBosque.Combat.Corteza.State.Approach) { stick = UnityEngine.Vector2.zero; return true; }
        stick = toStick(d.normalized) * 0.8f; note = "entra al claro " + d.magnitude.ToString("0.0") + " corteza " + k.Current;
        return false;
    });
    // Se pega a ella hasta que empiece el ataque; si es el de raíces, sale de la franja y vuelve a probar.
    acts.Add(() =>
    {
        if (k.Current == ElBosque.Combat.Corteza.State.Windup)
        {
            stick = UnityEngine.Vector2.zero;
            if (k.CurrentPattern == ElBosque.Combat.Corteza.Pattern.Sweep) { cap(sweeps == 0 ? "barrido" : "barrido_esquiva"); note = "barrido " + (sweeps + 1); return true; }
            var local = k.transform.InverseTransformPoint(cat.transform.position);
            stick = toStick(local.x >= 0f ? k.transform.right : -k.transform.right); note = "raíces: se aparta"; return false;
        }
        var d = flat(k.transform.position - cat.transform.position);
        stick = d.magnitude > 0.6f ? toStick(d.normalized) * 0.5f : UnityEngine.Vector2.zero; note = "se pega " + d.magnitude.ToString("0.00") + " " + k.Current;
        return false;
    });
    acts.Add(() =>
    {
        float u = k.StateTime / UnityEngine.Mathf.Max(0.01f, k.WindupDuration);
        if (sweeps == 1 && k.Current == ElBosque.Combat.Corteza.State.Windup && u >= 0.55f && !combat.IsDodging && pressLeft == 0) { tap(UnityEngine.InputSystem.LowLevel.GamepadButton.East, 3); note = "esquiva el barrido"; }
        return k.Current == ElBosque.Combat.Corteza.State.Recovery && k.StateTime > 0.5f;
    });
    acts.Add(() => { cap(null); sweeps++; note = "barrido " + sweeps + " visto"; return true; });
    // El segundo: vuelve a pegarse y esquiva.
    acts.Add(() =>
    {
        if (k.Current == ElBosque.Combat.Corteza.State.Windup && k.CurrentPattern == ElBosque.Combat.Corteza.Pattern.Sweep) { stick = UnityEngine.Vector2.zero; cap("barrido_esquiva"); return true; }
        if (k.Current == ElBosque.Combat.Corteza.State.Windup) { var local = k.transform.InverseTransformPoint(cat.transform.position); stick = toStick(local.x >= 0f ? k.transform.right : -k.transform.right); return false; }
        var d = flat(k.transform.position - cat.transform.position);
        stick = d.magnitude > 0.6f ? toStick(d.normalized) * 0.5f : UnityEngine.Vector2.zero; note = "se pega otra vez " + d.magnitude.ToString("0.00");
        return false;
    });
    acts.Add(() =>
    {
        float u = k.StateTime / UnityEngine.Mathf.Max(0.01f, k.WindupDuration);
        if (k.Current == ElBosque.Combat.Corteza.State.Windup && u >= 0.55f && !combat.IsDodging && pressLeft == 0) { tap(UnityEngine.InputSystem.LowLevel.GamepadButton.East, 3); note = "esquiva el barrido"; }
        return k.Current == ElBosque.Combat.Corteza.State.Recovery && k.StateTime > 0.5f;
    });
    acts.Add(() => { cap(null); note = "acabado"; return true; });
}
else if (mode == "corteza")
{
    ElBosque.Combat.Corteza k = null;
    foreach (var c in UnityEngine.Object.FindObjectsByType<ElBosque.Combat.Corteza>(UnityEngine.FindObjectsInactive.Exclude))
        if (k == null || (c.transform.position - new UnityEngine.Vector3(8.5f, 0f, -50.6f)).sqrMagnitude < (k.transform.position - new UnityEngine.Vector3(8.5f, 0f, -50.6f)).sqrMagnitude) k = c;
    ElBosque.Combat.EncounterController encounter = null;
    foreach (var e in UnityEngine.Object.FindObjectsByType<ElBosque.Combat.EncounterController>(UnityEngine.FindObjectsInactive.Exclude))
        if ((e.transform.position - new UnityEngine.Vector3(8.5f, 0f, -50.6f)).sqrMagnitude < 4f) encounter = e;
    var into = new UnityEngine.Vector3(8.0f, 0f, -50.2f);
    System.Func<float> dist = () => flat(k.transform.position - cat.transform.position).magnitude;
    acts.Add(() => { note = "espera"; return since() > 20 && combat.Phase == "listo"; });
    acts.Add(() =>
    {
        var d = flat(into - cat.transform.position);
        if (d.magnitude <= 0.4f || k.Current == ElBosque.Combat.Corteza.State.Approach) { stick = UnityEngine.Vector2.zero; return true; }
        stick = toStick(d.normalized) * 0.8f; note = "entra al claro " + d.magnitude.ToString("0.0") + " corteza " + k.Current;
        return false;
    });
    // Quieto: el primer golpe en ráfaga.
    acts.Add(() => { stick = UnityEngine.Vector2.zero; note = "quieto, espera el aviso"; if (k.Current != ElBosque.Combat.Corteza.State.Windup) return false; cap("dano"); return true; });
    acts.Add(() => health.Current < health.Max);
    acts.Add(() => { if (combat.IsHurt || since() < 14) return false; cap(null); return true; });
    // El golpe que lo vence: la pantalla de juego, con el fundido, cada dos fotogramas.
    acts.Add(() => { note = "quieto hasta caer"; if (health.Current != 1 || k.Current != ElBosque.Combat.Corteza.State.Windup) return false; System.AppDomain.CurrentDomain.SetData("combatePaso", 2); cap("pantalla_derrota"); return true; });
    acts.Add(() => encounter != null && encounter.Retries >= 1 && encounter.Current == ElBosque.Combat.EncounterController.State.Idle && director.FadeAlpha < 0.01f);
    // Desde aquí, sacudidas de cámara a 0 (la opción del menú): el trauma sube pero el encuadre no se mueve.
    acts.Add(() => { if (since() < 8) return false; cap(null); System.AppDomain.CurrentDomain.SetData("combatePaso", 1); ElBosque.Core.GameSettings.CameraShake = 0f; note = "sacudidas a 0"; return true; });
    // Vuelve a entrar; pulso en el aviso y la cadena entera mientras está aturdida.
    acts.Add(() =>
    {
        var d = flat(into - cat.transform.position);
        if (d.magnitude <= 0.4f || k.Current == ElBosque.Combat.Corteza.State.Approach) { stick = UnityEngine.Vector2.zero; return true; }
        stick = toStick(d.normalized) * 0.8f; note = "vuelve al claro " + d.magnitude.ToString("0.0") + " corteza " + k.Current;
        return false;
    });
    acts.Add(() => { stick = UnityEngine.Vector2.zero; note = "espera el aviso de cerca"; if (k.Current != ElBosque.Combat.Corteza.State.Windup || dist() > 1.45f) return false; cap("pulso"); tap(UnityEngine.InputSystem.LowLevel.GamepadButton.North, 2); return true; });
    acts.Add(() => { note = "pulso"; if (k.Current != ElBosque.Combat.Corteza.State.Stunned) return since() > 30; stick = toStick(flat(k.transform.position - cat.transform.position).normalized) * 0.3f; tap(UnityEngine.InputSystem.LowLevel.GamepadButton.West, 2); cap("cadena_corteza"); return true; });
    acts.Add(() => { stick = UnityEngine.Vector2.zero; if (combat.ChainStep == 0 && combat.ActionTime >= chain[0].ChainOpen + 0.034f) { tap(UnityEngine.InputSystem.LowLevel.GamepadButton.West, 2); note = "revés"; return true; } return since() > 40; });
    acts.Add(() => { if (combat.ChainStep == 1 && combat.ActionTime >= chain[1].ChainOpen + 0.034f) { tap(UnityEngine.InputSystem.LowLevel.GamepadButton.West, 2); note = "remate"; return true; } return since() > 40; });
    acts.Add(() => since() > 3 && !combat.IsAttacking);
    // Si aún no cae: esquiva al ver el aviso y golpea en la recuperación.
    acts.Add(() =>
    {
        if (k.IsDisarmed) { note = "vencida"; return true; }
        if (since() > 420) { note = "no cae"; return true; }
        var local = k.transform.InverseTransformPoint(cat.transform.position);
        bool inStrip = local.z > -0.3f && local.z < 2.3f && UnityEngine.Mathf.Abs(local.x) < 0.9f;
        float u = k.StateTime / UnityEngine.Mathf.Max(0.01f, k.WindupDuration);
        stick = UnityEngine.Vector2.zero;
        if (k.Current == ElBosque.Combat.Corteza.State.Windup && inStrip && u >= 0.45f && !combat.IsDodging && pressLeft == 0)
        {
            stick = toStick(local.x >= 0f ? k.transform.right : -k.transform.right); tap(UnityEngine.InputSystem.LowLevel.GamepadButton.East, 3); note = "esquiva";
        }
        else if (k.Current == ElBosque.Combat.Corteza.State.Recovery || k.Current == ElBosque.Combat.Corteza.State.Stunned)
        {
            var d = flat(k.transform.position + k.transform.forward * 0.8f - cat.transform.position);
            if (d.magnitude > 0.35f) { stick = toStick(d.normalized) * 0.8f; note = "se acerca"; }
            else if (!combat.IsAttacking && pressLeft == 0 && since() % 8 == 0) { tap(UnityEngine.InputSystem.LowLevel.GamepadButton.West, 2); fallbackSwings++; note = "golpea"; }
        }
        return false;
    });
    acts.Add(() => { if (since() < 45) return false; cap(null); ElBosque.Core.GameSettings.CameraShake = 1f; note = "acabado"; return true; });
}

System.Action cb = null;
cb = () =>
{
    if (!UnityEngine.Application.isPlaying) return;
    if (UnityEngine.InputSystem.LowLevel.InputState.currentUpdateType != UnityEngine.InputSystem.LowLevel.InputUpdateType.Dynamic) return;
    frame++;
    // Un paso que no acaba en 15 s (de juego) para la prueba: sin ráfagas eternas.
    if (act < acts.Count && frame - actStart > 450 && !note.StartsWith("acabado")) { cap(null); note = "acabado: ATASCADO en el paso " + act + " (" + note + ")"; act = acts.Count; }
    if (act < acts.Count && acts[act]()) { act++; actStart = frame; }
    var s = new UnityEngine.InputSystem.LowLevel.GamepadState();
    s.leftStick = stick;
    if (run) s = s.WithButton(UnityEngine.InputSystem.LowLevel.GamepadButton.LeftStick);
    if (pressLeft > 0) { s = s.WithButton(press); pressLeft--; }
    UnityEngine.InputSystem.InputSystem.QueueStateEvent(pad, s);
    System.AppDomain.CurrentDomain.SetData("jugador", mode + " paso " + act + "/" + acts.Count + " " + note + " · " + combat.Phase + " vida " + health.Current + (fallbackSwings > 0 ? " golpes extra " + fallbackSwings : ""));
};
UnityEngine.InputSystem.InputSystem.onBeforeUpdate += cb;
System.AppDomain.CurrentDomain.SetData("jugadorCb", cb);
return "jugador " + mode + " puesto (" + acts.Count + " pasos)";
