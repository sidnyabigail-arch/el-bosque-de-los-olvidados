#if UNITY_EDITOR
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;

namespace ElBosque.DevTools
{
    /// <summary>Pruebas de aventura que recorren el mapa y sus interacciones con mando virtual.</summary>
    public abstract class RecorridoConMandoTest : SandboxSelfTest
    {
        protected abstract string OutputFolder { get; }
        protected CameraDirector director;
        protected DialogueRunner talk;
        protected float metres;
        protected bool blocked;
        protected readonly List<string> spoken = new List<string>();

        protected void Bind()
        {
            Rebind();
            director = View.GetComponent<CameraDirector>();
            talk = FindAnyObjectByType<DialogueRunner>();
        }

        protected void Log(string text) => File.AppendAllText(Path.Combine(OutputFolder,"recorrido.txt"),
            $"{Time.time:F1} s · {metres:F1} m · {(Motor ? Motor.transform.position.ToString() : UnityEngine.SceneManagement.SceneManager.GetActiveScene().name)} · {text}\n");

        protected bool Check(bool ok, string text)
        {
            Expect(ok,text);
            Log((ok ? "OK · " : "FALLO · ") + text);
            return ok;
        }

        protected void Stop(string reason)
        {
            Check(false,reason);
            blocked = true;
        }

        protected IEnumerator Photo(string name)
        {
            if (Application.isBatchMode) yield break;
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(Path.Combine(OutputFolder, name+".png"));
            yield return Frames(2);
        }

        protected string Objective() => FindAnyObjectByType<HudView>().Root.Q<Label>("objectiveText")?.text ?? "";
        protected static string Bag()
        {
            var ids = new List<string>(); var amounts = new List<int>();
            Inventory.Export(ids,amounts);
            return string.Join(", ",ids.Select((id,i)=>id+"="+amounts[i]).OrderBy(s=>s));
        }
        protected static PersistentInteractable Spot(string id) => FindObjectsByType<PersistentInteractable>(FindObjectsInactive.Include)
            .FirstOrDefault(t=>t.PersistentId==id && t.gameObject.activeInHierarchy);
        protected static Talker Npc(string asset) => FindObjectsByType<Talker>().FirstOrDefault(t=>t.Conversation && t.Conversation.name==asset);
        protected static Vector3 P(float x,float z) => new Vector3(x,0,z);
        protected static Vector3 Flat(Vector3 a) => Vector3.ProjectOnPlane(a,Vector3.up);
        protected bool Inspecting => director.ActiveInspection && director.Target == CameraDirector.Mode.Ins && director.IsCameraSafe;

        // Desvío local cuando una silla, un testigo o la esquina de una mesa corta el tramo directo.
        // Todos los pasos de la ruta se ejecutan con el stick; el sondeo solo elige una dirección.
        protected List<Vector3> Detour(Vector3 goal, float radius, bool requireFloor = false)
        {
            Vector3 origin = Motor.transform.position;
            const float cell = .40f;
            int extent = Mathf.Min(26,Mathf.CeilToInt(Flat(goal-origin).magnitude/cell)+7);
            var first = Vector2Int.zero;
            var previous = new Dictionary<Vector2Int,Vector2Int> { [first] = first };
            var queue = new Queue<Vector2Int>(); queue.Enqueue(first);
            var offsets = new[] {Vector2Int.up,Vector2Int.right,Vector2Int.down,Vector2Int.left};
            Vector3 World(Vector2Int node) => origin+P(node.x*cell,node.y*cell);
            Vector2Int best = first;
            float bestDistance = Flat(goal-origin).magnitude;
            while (queue.Count > 0)
            {
                var node = queue.Dequeue();
                float gap = Flat(World(node)-goal).magnitude;
                if (gap < bestDistance) { best=node; bestDistance=gap; }
                if (gap <= Mathf.Max(.36f,radius)) break;
                foreach (var offset in offsets)
                {
                    var next = node+offset;
                    if (Mathf.Abs(next.x)>extent || Mathf.Abs(next.y)>extent || previous.ContainsKey(next)) continue;
                    if (!Motor.IsSpaceFree(World(next))) continue;
                    if (requireFloor && !Physics.Raycast(World(next) + Vector3.up * .22f,
                            Vector3.down, .50f, ~0, QueryTriggerInteraction.Ignore)) continue;
                    previous[next]=node; queue.Enqueue(next);
                }
            }
            var result = new List<Vector3>();
            for (var n=best;n!=first;n=previous[n]) result.Add(World(n));
            result.Reverse();
            return result;
        }

        protected virtual IEnumerator AvisoDeAcceso(IInteractable target) { yield break; }

        protected IEnumerator Travel(Vector3 point,float radius=.46f, IInteractable focus=null, bool mandatory=true)
        {
            if (blocked) yield break;
            float start=Time.time;
            float limit=Flat(point-Motor.transform.position).magnitude/1.4f+5f;
            float monitor=start;
            Vector3 sample=Motor.transform.position;
            List<Vector3> bypass=null;
            int waypoint=0;
            while (Time.time-start<limit)
            {
                if (focus!=null && Same(Interactor.Current,focus) && Interactor.CurrentAvailability==Availability.Ready) break;
                if(focus!=null && Interactor.CurrentAvailability==Availability.Blocked)
                    yield return AvisoDeAcceso(focus);
                Vector3 pos=Motor.transform.position;
                if (Flat(point-pos).magnitude < radius) break;
                if (Time.time-monitor>1.0f)
                {
                    if (Flat(sample-pos).magnitude<.12f)
                    {
                        bypass=Detour(point,radius); waypoint=0;
                        if (bypass.Count==0) break;
                    }
                    monitor=Time.time; sample=pos;
                }
                if (bypass!=null && waypoint<bypass.Count && Flat(bypass[waypoint]-pos).magnitude<.17f) waypoint++;
                Vector3 dest=bypass!=null && waypoint<bypass.Count ? bypass[waypoint] : point;
                Vector3 delta=Flat(dest-pos);
                bool run=delta.magnitude>1.5f;
                yield return Hold(StickFor(delta), run?.09f:.045f,run,false);
                metres+=Flat(Motor.transform.position-pos).magnitude;
            }
            yield return Hold(Vector2.zero,.06f);
            if (mandatory && Flat(point-Motor.transform.position).magnitude > radius+.30f)
                Stop($"El camino se atasca hacia ({point.x:F2}, {point.z:F2}). Objetivo visible «{Objective()}»");
        }

        protected IEnumerator Route(string name,params Vector3[] points)
        {
            float start=metres;
            Log("Inicio a pie · "+name);
            foreach (var point in points) { yield return Travel(point); if (blocked) yield break; }
            Check(true,$"{name} a pie · {metres-start:F1} m recorridos");
        }

        protected IEnumerator CaminoDeBrumoALira()
        {
            yield return Route("De la carpintería a la biblioteca", P(-15.4f, 3.1f), P(-13.2f, 2.4f), P(-9, 1.1f),
                               P(-7, 4.8f), P(-6.3f, 6.6f), P(-9.6f, 12), P(-12.6f, 17.5f), P(-14.6f, 23),
                               P(-18.2f, 25.1f), P(-22.6f, 26.4f), P(-26.4f, 27.2f), P(-30f, 29), P(-33.2f, 30.7f),
                               P(-37f, 31.4f), P(-41.5f, 33.2f));
            var entry = Spot("valdara.biblioteca.entrada");
            foreach (float approach in new[] { -5.45f, -2.75f, -1f })
                yield return Travel(entry.transform.TransformPoint(new Vector3(0, 0, approach)), .59f);
            yield return Use(entry);
            yield return Wait(1.3f);
        }

        protected IEnumerator CaminoDeLiraATimo()
        {
            yield return Use(Spot("valdara.biblioteca.salida"));
            yield return Wait(1.3f);
            yield return Route("Del archivo al taller de Timo", P(-41.5f, 33.2f), P(-37f, 31.4f), P(-33.2f, 30.7f),
                               P(-30f, 29), P(-26.4f, 27.2f), P(-22.6f, 26.4f), P(-18.2f, 25.1f), P(-14.6f, 23),
                               P(-12.6f, 17.5f), P(-9.6f, 12), P(-6.3f, 6.6f), P(-3.8f, 8.2f), P(2.8f, 8.2f),
                               P(6.3f, 6.6f), P(10f, 11f), P(13.4f, 16.8f), P(16.8f, 22f));
        }

        protected IEnumerator Use(Interactable target,bool keepHeld=false,bool completeHold=false)
        {
            if (blocked) yield break;
            if (!target) { Stop("Falta un objeto activo en la etapa actual · "+Objective()); yield break; }
            yield return WaitFor(()=>Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked,4);
            yield return AvisoDeAcceso(target);
            var aims=new List<Vector3>();
            if (target is InspectionPoint read) aims.Add(read.ActorPosition);
            var near=Flat(Motor.transform.position-target.InteractionPoint).normalized;
            if (near.sqrMagnitude<.1f) near=Vector3.back;
            foreach(float angle in new[]{0f,-45f,45f,-90f,90f,135f,-135f,180f})
                aims.Add(target.InteractionPoint+Quaternion.Euler(0,angle,0)*near*.70f);
            foreach(var aim in aims)
            {
                if (Same(Interactor.Current,target) && Interactor.CurrentAvailability==Availability.Ready) break;
                var feet=new Vector3(aim.x,Motor.transform.position.y,aim.z);
                if (!Motor.IsSpaceFree(feet) && Flat(feet-Motor.transform.position).magnitude<4f) continue;
                yield return Travel(aim,.23f,target,false);
                if (!Same(Interactor.Current,target))
                    yield return Hold(StickFor(Flat(target.InteractionPoint-Motor.transform.position)),.15f);
            }
            if (!Same(Interactor.Current,target) || Interactor.CurrentAvailability!=Availability.Ready)
            { Stop($"No pude enfocar {target.name} ({target.InteractionPoint}), se ofrece {Describe(Interactor.Current)}. {Interactor.BlockedReason}"); yield break; }
            yield return WaitFor(()=>PromptText()==target.Prompt,1.5f);
            Check(PromptText()==target.Prompt,"Acción visible · "+target.Prompt);
            if(keepHeld)
            {
                yield return HoldState(new GamepadState().WithButton(GamepadButton.South),.12f,false);
                if(!ReferenceEquals(Interactor.ActiveSession,target))Stop("El agarre no corresponde a "+target.name);
                yield break;
            }
            if (completeHold && target.HoldSeconds > 0f)
                yield return HoldState(new GamepadState().WithButton(GamepadButton.South),target.HoldSeconds+.15f);
            else
                yield return Press(GamepadButton.South);
            yield return Wait(.12f);
        }

        protected IEnumerator Lines()
        {
            for (int i=0;i<35 && talk.IsRunning && !talk.ShowingChoices;i++)
            {
                if(talk.CurrentLine!=null)
                {
                    spoken.Add(talk.CurrentLine.text);
                    Log(talk.Speaker+" · "+talk.CurrentLine.text);
                }
                yield return Wait(.14f); yield return Press(GamepadButton.South);
            }
        }
        protected IEnumerator Choose(string node)
        {
            yield return Lines();
            if (!talk.ShowingChoices || !talk.Choices.Any(c=>c.target==node))
            { Stop("La conversación no ofrece "+node+" · "+string.Join(" / ",talk.Choices.Select(c=>c.text)));yield break; }
            for (int n=0;n<talk.Choices.Count && talk.Choices[talk.Selected].target!=node;n++)
                yield return Press(GamepadButton.DpadDown);
            if (talk.Choices[talk.Selected].target!=node) { Stop("El mando no enfoca "+node);yield break; }
            Log("Elección · "+talk.Choices[talk.Selected].text);
            yield return Press(GamepadButton.South);
            yield return Wait(.13f);
        }

        protected bool ControlsInRoom(string zoneId) =>
            Reader.IsGameplay && !Motor.IsBusy && !Motor.IsLocked && director.CanInspect &&
            director.OverlayFade <= .01f && director.Target == CameraDirector.Mode.Ter &&
            director.Zone && director.Zone.ZoneId == zoneId && director.Zone.Contains(Motor.transform.position, false);

        // El margen de salida de la cámara puede mantener TER ya fuera de la sala. Comprobar
        // los pies antes de mover el stick y exigir desplazamiento real hacia el pasillo.
        protected IEnumerator CheckRoomControl(string zoneId, Vector3 towardAisle, string step)
        {
            if (blocked) yield break;
            yield return WaitFor(() => ControlsInRoom(zoneId), 5);
            if (!ControlsInRoom(zoneId)) { Stop("Sin control en la sala · " + step); yield break; }
            var start = Motor.transform.position;
            var direction = Flat(towardAisle).normalized;
            yield return Hold(StickFor(direction), .13f);
            yield return Hold(Vector2.zero, .18f);
            var moved = Flat(Motor.transform.position - start);
            metres += moved.magnitude;
            if (!Check(ControlsInRoom(zoneId) && Vector3.Dot(moved, direction) > .055f,
                       "El stick mueve al gato dentro de la sala · " + step))
                blocked = true;
        }

        protected IEnumerator ReloadRoom(string zoneId, string step)
        {
            if (blocked) yield break;
            if (!ControlsInRoom(zoneId)) { Stop("Fuera de la sala antes de guardar · " + step); yield break; }
            var feet = Motor.transform.position;
            var previous = Motor;
            yield return Reload(step);
            if (blocked) yield break;
            yield return WaitFor(() => ControlsInRoom(zoneId), 5);
            if (!Check(!previous && ControlsInRoom(zoneId) && Vector3.Distance(feet, Motor.transform.position) < .20f,
                       "La carga devuelve al mismo punto en TER con control · " + step))
                blocked = true;
        }

        protected IEnumerator Reload(string step)
        {
            var save=FindAnyObjectByType<SaveSystem>();
            save.RequestSave(step);
            yield return WaitFor(()=>!save.SavePending,6);
            if (!Check(save.HasSave && !save.SavePending && save.Load(),"Guardar y cargar · "+step)) { blocked=true; yield break; }
            yield return Frames(12);
            Bind();
            yield return WaitFor(()=>director.IsCameraSafe && Reader.IsGameplay,5);
        }

    }
}
#endif
