#if UNITY_EDITOR || DEBUG
using System.Collections;
using System.Text;
using ElBosque.Cameras;
using ElBosque.Interaction;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.Rendering;

namespace ElBosque.DevTools
{
    /// <summary>
    /// Autoprueba de aceptación de P01 sobre Sandbox_P01 (§13.1). Conduce al gato con un mando
    /// virtual y comprueba direcciones en pantalla, velocidades, colisiones, paso contextual y oclusión.
    /// Uso en Play mode: <c>ElBosque.DevTools.P01SelfTest.Run();</c> y leer <see cref="Report"/>.
    /// </summary>
    public class P01SelfTest : MonoBehaviour
    {
        public static string Report { get; private set; } = "sin ejecutar";
        public static bool Finished { get; private set; }

        Gamepad pad;
        CatMotor motor;
        CharacterController controller;
        Interactor interactor;
        Camera view;
        readonly StringBuilder log = new StringBuilder();
        int failures;

        public static void Run()
        {
            Finished = false;
            Report = "en curso";
            new GameObject("P01 SelfTest").AddComponent<P01SelfTest>();
        }

        IEnumerator Start()
        {
            motor = FindAnyObjectByType<CatMotor>();
            controller = motor.GetComponent<CharacterController>();
            interactor = motor.GetComponent<Interactor>();
            view = Camera.main;
            pad = InputSystem.AddDevice<Gamepad>("P01 Virtual Pad");

            yield return Hold(Vector2.zero, 0.5f);
            yield return CheckScreenDirections();
            yield return CheckSpeeds();
            yield return CheckHedgeBlocks();
            yield return CheckLedge();
            yield return CheckOcclusion();

            InputSystem.RemoveDevice(pad);
            log.Insert(0, failures == 0 ? "P01 OK\n" : $"P01 con {failures} fallo(s)\n");
            Report = log.ToString();
            Finished = true;
            Debug.Log("[P01SelfTest]\n" + Report);
            Destroy(gameObject);
        }

        IEnumerator CheckScreenDirections()
        {
            Teleport(new Vector3(0f, 0f, -8f), 0f);
            foreach (Vector2 stick in new[] { Vector2.up, Vector2.right, Vector2.down, Vector2.left })
            {
                // La cámara sigue al gato, así que se mide el desplazamiento en los ejes de pantalla.
                Vector3 before = motor.transform.position;
                yield return Hold(stick, 0.6f);
                yield return Hold(Vector2.zero, 0.3f);
                Vector3 moved = motor.transform.position - before;
                Vector2 delta = new Vector2(Vector3.Dot(moved, view.transform.right), Vector3.Dot(moved, view.transform.up));
                Vector3 after = view.WorldToViewportPoint(motor.transform.position);
                float alignment = Vector2.Dot(delta.normalized, stick);
                Expect(alignment > 0.95f, $"Stick {stick} mueve hacia {delta.normalized} en pantalla (alineación {alignment:0.00})");
                Expect(after.x > 0.2f && after.x < 0.8f && after.y > 0.2f && after.y < 0.8f, $"Gato visible tras {stick} (viewport {after.x:0.00},{after.y:0.00})");
            }
        }

        IEnumerator CheckSpeeds()
        {
            Teleport(new Vector3(0f, 0f, -8f), 0f);
            yield return Hold(Vector2.right, 1.0f, release: false);
            float walk = motor.PlanarVelocity.magnitude;
            Expect(Mathf.Abs(walk - 2.2f) < 0.15f, $"Marcha {walk:0.00} m/s (objetivo 2,2)");

            yield return Hold(Vector2.right, 1.0f, run: true, release: false);
            float run = motor.PlanarVelocity.magnitude;
            Expect(Mathf.Abs(run - 3.8f) < 0.15f, $"Carrera {run:0.00} m/s (objetivo 3,8)");
            yield return Hold(Vector2.zero, 0.4f);
            Expect(motor.PlanarVelocity.magnitude < 0.05f, "Se detiene al soltar");
        }

        IEnumerator CheckHedgeBlocks()
        {
            // Seto sur en z = -3,2 (grosor 0,25). Empujar hacia +Z del mundo durante 1,5 s.
            Teleport(new Vector3(5.6f, 0f, -4.6f), 0f);
            yield return Hold(StickFor(Vector3.forward), 1.5f, run: true);
            float z = motor.transform.position.z;
            Expect(z < -3.3f, $"El seto detiene al gato (z = {z:0.00}, cara del seto en -3,33)");
        }

        IEnumerator CheckLedge()
        {
            // Sin paso contextual la plataforma de 0,5 m no se puede subir caminando.
            Teleport(new Vector3(1f, 0f, 5f), 0f);
            yield return Hold(StickFor(Vector3.forward), 1.0f);
            Expect(motor.transform.position.y < 0.1f, $"No sube a la plataforma caminando (y = {motor.transform.position.y:0.00})");

            Teleport(new Vector3(0f, 0f, 4.9f), 0f);
            yield return Hold(Vector2.zero, 0.2f);
            IInteractable target = interactor.Current;
            Expect(target is ContextualStep, $"Objetivo frente al borde: {(target == null ? "ninguno" : target.Prompt)}");

            yield return Press(GamepadButton.South);
            yield return Hold(Vector2.zero, 0.8f);
            Vector3 p = motor.transform.position;
            Expect(Mathf.Abs(p.y - 0.5f) < 0.05f && p.z > 5.9f, $"Paso contextual termina sobre la plataforma ({p.x:0.00}, {p.y:0.00}, {p.z:0.00})");
            Expect(controller.enabled && !motor.IsBusy, "Control devuelto tras el paso");

            yield return Hold(Vector2.zero, 0.2f);
            Expect(interactor.Current == null, "Desde arriba el borde ya no se ofrece");
        }

        IEnumerator CheckOcclusion()
        {
            IsoOccluder facade = GameObject.Find("Fachada y tejado").GetComponent<IsoOccluder>();
            IsoOccluder tree = NearestOccluder(new Vector3(-3f, 0f, -5f));

            Teleport(new Vector3(-5.5f, 0f, 2.5f), 0f);
            yield return Hold(Vector2.zero, 0.4f);
            Expect(IsHidden(facade), "Dentro de la casa se ocultan fachada y tejado");

            Teleport(new Vector3(-2.2f, 0f, -4.2f), 0f);
            yield return Hold(Vector2.zero, 0.6f);
            Expect(!IsHidden(facade), "Al salir la fachada vuelve a verse");
            Expect(IsHidden(tree), "Detrás del árbol se oculta su copa");
        }

        // ---------- utilidades ----------

        static bool IsHidden(IsoOccluder occluder) =>
            occluder.GetComponentInChildren<Renderer>().shadowCastingMode == ShadowCastingMode.ShadowsOnly;

        static IsoOccluder NearestOccluder(Vector3 position)
        {
            IsoOccluder nearest = null;
            float best = float.PositiveInfinity;
            foreach (IsoOccluder occluder in FindObjectsByType<IsoOccluder>())
            {
                float distance = (occluder.transform.position - position).sqrMagnitude;
                if (distance < best)
                {
                    best = distance;
                    nearest = occluder;
                }
            }
            return nearest;
        }

        Vector2 StickFor(Vector3 world)
        {
            Vector3 forward = motor.WorldDirection(Vector2.up);
            Vector3 right = motor.WorldDirection(Vector2.right);
            return new Vector2(Vector3.Dot(world, right), Vector3.Dot(world, forward)).normalized;
        }

        void Teleport(Vector3 position, float yaw)
        {
            controller.enabled = false;
            motor.transform.SetPositionAndRotation(position, Quaternion.Euler(0f, yaw, 0f));
            controller.enabled = true;
        }

        IEnumerator Hold(Vector2 stick, float seconds, bool run = false, bool release = true)
        {
            var state = new GamepadState { leftStick = stick };
            if (run) state = state.WithButton(GamepadButton.LeftStick);
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                InputSystem.QueueStateEvent(pad, state);
                yield return null;
            }
            if (!release) yield break;
            InputSystem.QueueStateEvent(pad, new GamepadState());
            yield return null;
        }

        IEnumerator Press(GamepadButton button)
        {
            InputSystem.QueueStateEvent(pad, new GamepadState().WithButton(button));
            yield return null;
            yield return null;
            InputSystem.QueueStateEvent(pad, new GamepadState());
            yield return null;
        }

        void Expect(bool ok, string message)
        {
            if (!ok) failures++;
            log.AppendLine($"{(ok ? "OK  " : "FALLO")} {message}");
        }
    }
}
#endif
