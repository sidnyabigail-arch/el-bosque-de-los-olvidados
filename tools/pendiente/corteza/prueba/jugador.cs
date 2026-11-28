// «Jugador» de la prueba de la Corteza v4 (a partir de tools/pendiente/personajes/prueba/jugador.cs): corre dentro de
// InputSystem.onBeforeUpdate y solo encola estados del mando virtual «Pers2Pad» (stick, B para esquivar, X para golpear), como
// una persona que mira el suelo. No llama a ningún componente del juego. Modo __MODO__:
//   esquiva  esquiva cuando ya se ve el aviso (raíces: a un lado, a mitad del aviso; barrido: hacia atrás, al 60 %) y golpea
//            de frente durante la recuperación;
//   quieto   se queda donde está, sin esquivar ni golpear (para perder);
//   pegado   esquiva igual, pero en la recuperación solo se arrima a 0,6 m de su frente, sin golpear (así la siguiente es un
//            barrido si la Corteza barre, y la Corteza no cae);
//   arrimado se arrima a 0,6 m de su frente y se queda, sin esquivar ni golpear (el barrido tiene que alcanzarle).
// Cada pulsación se mantiene unas cuantas actualizaciones de entrada (esquivar 4, golpear 2), como un dedo: con una sola, a
// veces el juego no la veía. Si tras esquivar no está esquivando y sigue en la zona, vuelve a pulsar. Solo actúa en las
// actualizaciones del juego (Dynamic), no en las del Editor.
// Se quita con lib.sh → jugador_off (mismas claves de AppDomain). Estado en AppDomain «jugador».
var mode = "__MODO__";
var pad = (UnityEngine.InputSystem.Gamepad)System.Linq.Enumerable.First(UnityEngine.InputSystem.InputSystem.devices, d => d.name == "Pers2Pad");
var old = System.AppDomain.CurrentDomain.GetData("jugadorCb") as System.Action;
if (old != null) UnityEngine.InputSystem.InputSystem.onBeforeUpdate -= old;
int frame = 0, dodgedAt = -999, swings = 0, lastAttack = -999, dodges = 0, hold = 0;
var held = new UnityEngine.InputSystem.LowLevel.GamepadState();
float reach = mode == "esquiva" ? 0.8f : 0.6f;
bool dodge = mode == "esquiva" || mode == "pegado", strike = mode == "esquiva";
System.Action cb = null;
cb = () =>
{
    if (!UnityEngine.Application.isPlaying) return;
    // Solo en las actualizaciones del juego: una pulsación encolada en una actualización del Editor la procesa el Editor y
    // el juego no la ve como «pulsado en este fotograma» (así se perdían esquivas sueltas).
    if (UnityEngine.InputSystem.LowLevel.InputState.currentUpdateType != UnityEngine.InputSystem.LowLevel.InputUpdateType.Dynamic) return;
    frame++;
    if (hold > 0) { hold--; UnityEngine.InputSystem.InputSystem.QueueStateEvent(pad, held); return; }
    var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
    ElBosque.Combat.Corteza k = null;
    foreach (var c in UnityEngine.Object.FindObjectsByType<ElBosque.Combat.Corteza>(UnityEngine.FindObjectsInactive.Exclude))
        if (!c.IsDisarmed && !c.Emerging && (k == null || (c.transform.position - cat.transform.position).sqrMagnitude < (k.transform.position - cat.transform.position).sqrMagnitude)) k = c;
    var s = new UnityEngine.InputSystem.LowLevel.GamepadState();
    string note = "sin corteza";
    if (k != null && cat != null && mode != "quieto")
    {
        var cam = UnityEngine.Camera.main.transform;
        var f = UnityEngine.Vector3.ProjectOnPlane(cam.forward, UnityEngine.Vector3.up).normalized;
        var r = UnityEngine.Vector3.ProjectOnPlane(cam.right, UnityEngine.Vector3.up).normalized;
        System.Func<UnityEngine.Vector3, UnityEngine.Vector2> toStick = d => new UnityEngine.Vector2(UnityEngine.Vector3.Dot(d, r), UnityEngine.Vector3.Dot(d, f));
        var local = k.transform.InverseTransformPoint(cat.transform.position);
        var st = k.Current;
        bool sweep = k.CurrentPattern == ElBosque.Combat.Corteza.Pattern.Sweep;
        float u = k.StateTime / UnityEngine.Mathf.Max(0.01f, k.WindupDuration);
        bool inStrip = local.z > -0.3f && local.z < 2.3f && UnityEngine.Mathf.Abs(local.x) < 0.9f;
        bool inFan = new UnityEngine.Vector2(local.x, local.z).magnitude < 2.0f;
        var combat = cat.GetComponent<ElBosque.Combat.CatCombat>();
        bool dodging = combat != null && combat.IsDodging;
        if (dodge && !dodging && st == ElBosque.Combat.Corteza.State.Windup && frame - dodgedAt > 12 && (sweep ? inFan && u >= 0.6f : inStrip && u >= 0.45f))
        {
            // Raíces: fuera de la franja, hacia el lado que tenga más cerca. Barrido: lejos de ella.
            var away = UnityEngine.Vector3.ProjectOnPlane(cat.transform.position - k.transform.position, UnityEngine.Vector3.up).normalized;
            var dir = sweep ? away : (local.x >= 0f ? k.transform.right : -k.transform.right);
            s.leftStick = toStick(dir).normalized;
            s = s.WithButton(UnityEngine.InputSystem.LowLevel.GamepadButton.East);
            dodgedAt = frame; dodges++; held = s; hold = 3;
            note = sweep ? "esquiva atrás" : "esquiva a un lado";
        }
        else if (st == ElBosque.Combat.Corteza.State.Recovery || st == ElBosque.Combat.Corteza.State.Stunned
            || (mode == "arrimado" && st == ElBosque.Combat.Corteza.State.Approach))
        {
            var front = k.transform.position + k.transform.forward * reach;
            var d = UnityEngine.Vector3.ProjectOnPlane(front - cat.transform.position, UnityEngine.Vector3.up);
            var toK = UnityEngine.Vector3.ProjectOnPlane(k.transform.position - cat.transform.position, UnityEngine.Vector3.up);
            if (d.magnitude > 0.3f) { s.leftStick = toStick(d.normalized); note = "se acerca"; }
            else if (UnityEngine.Vector3.Angle(cat.transform.forward, toK) > 25f) { s.leftStick = toStick(toK.normalized) * 0.3f; note = "se gira"; }
            else if (!strike) note = "arrimado, sin golpear";
            else if (frame - lastAttack > 14) { s = s.WithButton(UnityEngine.InputSystem.LowLevel.GamepadButton.West); lastAttack = frame; swings++; note = "golpea"; held = s; hold = 1; }
            else note = "espera";
        }
        else if (dodging) note = "esquivando";
        else note = "espera";
        System.AppDomain.CurrentDomain.SetData("jugador", mode + " " + st + (sweep ? " barrido" : " raíces") + " " + note + " vida corteza " + k.Health.Current + " gato " + cat.GetComponent<ElBosque.Combat.Health>().Current + " zarpazos " + swings + " esquivas " + dodges);
    }
    else System.AppDomain.CurrentDomain.SetData("jugador", mode + " " + (k != null ? "quieto " + k.Current + " gato " + cat.GetComponent<ElBosque.Combat.Health>().Current : note));
    // Solo lleva el mando mientras la Corteza pelea: antes (dentro del mojón, saliendo) y después lo puede llevar otro (camina).
    bool fighting = k != null && k.Current != ElBosque.Combat.Corteza.State.Dormant && k.Current != ElBosque.Combat.Corteza.State.Returning;
    if (fighting && mode != "quieto") UnityEngine.InputSystem.InputSystem.QueueStateEvent(pad, s);
};
UnityEngine.InputSystem.InputSystem.onBeforeUpdate += cb;
System.AppDomain.CurrentDomain.SetData("jugadorCb", cb);
return "jugador " + mode + " puesto";
