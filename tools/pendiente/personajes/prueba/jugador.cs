// «Jugador» de la Corteza para la prueba: corre dentro de InputSystem.onBeforeUpdate y solo encola estados del mando
// virtual «Pers2Pad» (stick, B para esquivar, X para golpear), como haría una persona con reflejos. No llama a ningún
// componente del juego. Se instala con lib.sh → jugador_on y se quita con jugador_off. Estado en AppDomain «jugador».
var IS = typeof(UnityEngine.InputSystem.InputSystem);
var pad = (UnityEngine.InputSystem.Gamepad)System.Linq.Enumerable.First(UnityEngine.InputSystem.InputSystem.devices, d => d.name == "Pers2Pad");
var old = System.AppDomain.CurrentDomain.GetData("jugadorCb") as System.Action;
if (old != null) UnityEngine.InputSystem.InputSystem.onBeforeUpdate -= old;
int frame = 0, dodgedAt = -999, hits = 0, lastAttack = -999;
ElBosque.Combat.Corteza.State last = ElBosque.Combat.Corteza.State.Dormant;
System.Action cb = null;
cb = () =>
{
    if (!UnityEngine.Application.isPlaying) return;
    frame++;
    var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
    ElBosque.Combat.Corteza k = null;
    foreach (var c in UnityEngine.Object.FindObjectsByType<ElBosque.Combat.Corteza>(UnityEngine.FindObjectsInactive.Exclude))
        if (!c.IsDisarmed && (k == null || (c.transform.position - cat.transform.position).sqrMagnitude < (k.transform.position - cat.transform.position).sqrMagnitude)) k = c;
    var s = new UnityEngine.InputSystem.LowLevel.GamepadState();
    string note = "sin corteza";
    if (k != null && cat != null)
    {
        var cam = UnityEngine.Camera.main.transform;
        var f = UnityEngine.Vector3.ProjectOnPlane(cam.forward, UnityEngine.Vector3.up).normalized;
        var r = UnityEngine.Vector3.ProjectOnPlane(cam.right, UnityEngine.Vector3.up).normalized;
        System.Func<UnityEngine.Vector3, UnityEngine.Vector2> toStick = d => new UnityEngine.Vector2(UnityEngine.Vector3.Dot(d, r), UnityEngine.Vector3.Dot(d, f));
        var local = k.transform.InverseTransformPoint(cat.transform.position);
        bool inFront = local.z > -0.3f && local.z < 2.3f && UnityEngine.Mathf.Abs(local.x) < 0.9f;
        var st = k.Current;
        if (st == ElBosque.Combat.Corteza.State.Windup && inFront && frame - dodgedAt > 30)
        {
            // Esquiva hacia el lado que tenga más cerca.
            var side = (local.x >= 0f ? k.transform.right : -k.transform.right);
            s.leftStick = toStick(side).normalized;
            s = s.WithButton(UnityEngine.InputSystem.LowLevel.GamepadButton.East);
            dodgedAt = frame;
            note = "esquiva";
        }
        else if (st == ElBosque.Combat.Corteza.State.Recovery || st == ElBosque.Combat.Corteza.State.Stunned)
        {
            var front = k.transform.position + k.transform.forward * 0.8f;
            var d = UnityEngine.Vector3.ProjectOnPlane(front - cat.transform.position, UnityEngine.Vector3.up);
            var toK = UnityEngine.Vector3.ProjectOnPlane(k.transform.position - cat.transform.position, UnityEngine.Vector3.up);
            if (d.magnitude > 0.35f) { s.leftStick = toStick(d.normalized); note = "se acerca"; }
            else if (UnityEngine.Vector3.Angle(cat.transform.forward, toK) > 25f) { s.leftStick = toStick(toK.normalized) * 0.3f; note = "se gira"; }
            else if (frame - lastAttack > 14) { s = s.WithButton(UnityEngine.InputSystem.LowLevel.GamepadButton.West); lastAttack = frame; hits++; note = "golpea"; }
            else note = "espera";
        }
        else if (frame - dodgedAt < 8) { note = "acaba la esquiva"; }
        else
        {
            // Acercándose ella: espera quieto dentro del claro (apartarse lo sacaba del encuentro).
            note = "espera";
        }
        last = st;
        System.AppDomain.CurrentDomain.SetData("jugador", st + " " + note + " vida corteza " + k.Health.Current + " gato " + cat.GetComponent<ElBosque.Combat.Health>().Current + " golpes " + hits);
    }
    else System.AppDomain.CurrentDomain.SetData("jugador", note);
    UnityEngine.InputSystem.InputSystem.QueueStateEvent(pad, s);
};
UnityEngine.InputSystem.InputSystem.onBeforeUpdate += cb;
System.AppDomain.CurrentDomain.SetData("jugadorCb", cb);
return "jugador puesto";
