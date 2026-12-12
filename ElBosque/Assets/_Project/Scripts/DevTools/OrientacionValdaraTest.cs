#if UNITY_EDITOR || DEBUG
using System.Collections;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Interaction;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    /// <summary>
    /// QA de orientación de Valdara (R6, 2026-12-09): la entrada a la biblioteca de Lira se ofrece al llegar al descansillo
    /// desde las dos orillas del puente B, y el arco del Jardín bajo su árbol se ofrece de pie bajo él. Anota posición,
    /// rumbo, foco, cámara y qué tapa la vista al objetivo. Uso en Play con Valdara recién abierta:
    /// <c>ElBosque.DevTools.OrientacionValdaraTest.Run();</c> y leer <c>SandboxSelfTest.Report</c> cuando <c>Finished</c>.
    /// </summary>
    public class OrientacionValdaraTest : SandboxSelfTest
    {
        CameraDirector director;
        protected override string Title => "Orientación en Valdara · entrada a la biblioteca";

        public static void Run() => Launch<OrientacionValdaraTest>();

        protected override IEnumerator Checks()
        {
            Rebind();
            director = FindAnyObjectByType<CameraDirector>();
            // Sin bienvenida ni cortos pendientes que tomen la cámara.
            GameState.TryConsume("bienvenida_valdara");
            foreach (ElBosque.Mission.Cutscene cutscene in FindObjectsByType<ElBosque.Mission.Cutscene>(FindObjectsInactive.Include))
                if (cutscene.PlayWhen == "bienvenida_valdara") cutscene.Resolve();
            yield return WaitFor(() => Reader.IsGameplay && director.IsCameraSafe, 10f);
            var entry = FindObjectsByType<LibraryPassage>().Single(p => p.PersistentId == "valdara.biblioteca.entrada");
            var threshold = entry.transform;
            Vector3 stairs = threshold.TransformPoint(new Vector3(0f, 0f, -5.45f));
            Vector3 step = threshold.TransformPoint(new Vector3(0f, 0f, -2.75f));
            Vector3 landing = threshold.TransformPoint(new Vector3(0f, 0f, -1f));

            // Orilla de la plaza: se cruza el puente B entero, como el jugador que viene de la aldea.
            yield return Approach("orilla de la plaza (este)", entry, new Vector3(-25.9f, 0f, 26.8f), -60f,
                new[] { new Vector3(-33.2f, 0f, 30.7f), new Vector3(-37f, 0f, 31.4f), new Vector3(-41.5f, 0f, 33.2f), stairs, step, landing });
            // Orilla del árbol: el jugador que ya cruzó y llega al claro (o vuelve del arco del Jardín).
            yield return Approach("orilla del árbol (oeste), boca del puente", entry, new Vector3(-33.2f, 0f, 30.7f), 120f,
                new[] { new Vector3(-37f, 0f, 31.4f), new Vector3(-41.5f, 0f, 33.2f), stairs, step, landing });
            yield return Approach("orilla del árbol (oeste), corro de losas", entry, new Vector3(-43.8f, 0f, 33.4f), 20f,
                new[] { stairs, step, landing });
        }

        IEnumerator Approach(string label, LibraryPassage entry, Vector3 start, float yaw, Vector3[] route)
        {
            Teleport(start, yaw);
            yield return Frames(3);
            foreach (Vector3 point in route) yield return WalkTo(point, 6f);
            yield return WaitFor(() => Same(Interactor.Current, entry), 2f);
            Vector3 p = Motor.transform.position;
            string blocker = Blocker(entry.transform.TransformPoint(new Vector3(0f, 1.1f, 0f)));
            Expect(Same(Interactor.Current, entry),
                $"{label}: en ({p.x:0.0}, {p.y:0.00}, {p.z:0.0}), rumbo {Motor.transform.eulerAngles.y:0}°, foco {Describe(Interactor.Current)}, " +
                $"cámara {director.Target}, segura {director.IsCameraSafe}, vista a la puerta: {blocker}");
        }

        IEnumerator WalkTo(Vector3 target, float timeout)
        {
            for (float t = 0f; t < timeout; t += Time.deltaTime)
            {
                Vector3 d = target - Motor.transform.position;
                d.y = 0f;
                if (d.magnitude < 0.45f) break;
                InputSystem.QueueStateEvent(Pad, new GamepadState { leftStick = StickFor(d.normalized) });
                yield return null;
            }
            InputSystem.QueueStateEvent(Pad, new GamepadState());
            yield return Frames(2);
        }

        // Qué hay entre la cámara y el punto: el gato no cuenta.
        string Blocker(Vector3 world)
        {
            if (!View) return "sin cámara";
            Vector3 from = View.transform.position;
            foreach (RaycastHit hit in Physics.RaycastAll(from, world - from, Vector3.Distance(from, world) - .2f, ~0, QueryTriggerInteraction.Ignore).OrderBy(h => h.distance))
                if (!hit.collider.transform.IsChildOf(Motor.transform))
                    return hit.collider.transform.parent ? hit.collider.transform.parent.name + "/" + hit.collider.name : hit.collider.name;
            return "libre";
        }
    }
}
#endif
