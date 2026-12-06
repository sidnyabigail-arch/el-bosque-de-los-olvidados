#if UNITY_EDITOR || DEBUG
using System.Collections;
using ElBosque.Cameras;
using ElBosque.Interaction;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    /// <summary>
    /// Aceptación de P01 (§13.1): direcciones en pantalla, velocidades, colisiones, paso
    /// contextual y oclusión. Uso en Play mode: <c>ElBosque.DevTools.P01SelfTest.Run();</c>
    /// </summary>
    public class P01SelfTest : SandboxSelfTest
    {
        protected override string Title => "P01";

        public static void Run() => Launch<P01SelfTest>();

        protected override IEnumerator Checks()
        {
            yield return CheckScreenDirections();
            yield return CheckSpeeds();
            yield return CheckHedgeBlocks();
            yield return CheckLedge();
            yield return CheckOcclusion();
        }

        IEnumerator CheckScreenDirections()
        {
            Teleport(new Vector3(0f, 0f, -8f), 0f);
            foreach (Vector2 stick in new[] { Vector2.up, Vector2.right, Vector2.down, Vector2.left })
            {
                // La cámara sigue al gato, así que se mide el desplazamiento en los ejes de pantalla.
                Vector3 before = Motor.transform.position;
                yield return Hold(stick, 0.6f);
                yield return Hold(Vector2.zero, 0.3f);
                Vector3 moved = Motor.transform.position - before;
                Vector2 delta = new Vector2(Vector3.Dot(moved, View.transform.right), Vector3.Dot(moved, View.transform.up));
                Vector3 after = View.WorldToViewportPoint(Motor.transform.position);
                float alignment = Vector2.Dot(delta.normalized, stick);
                Expect(alignment > 0.95f, $"Stick {stick} mueve hacia {delta.normalized} en pantalla (alineación {alignment:0.00})");
                Expect(after.x > 0.2f && after.x < 0.8f && after.y > 0.2f && after.y < 0.8f, $"Gato visible tras {stick} (viewport {after.x:0.00},{after.y:0.00})");
            }
        }

        IEnumerator CheckSpeeds()
        {
            Teleport(new Vector3(0f, 0f, -8f), 0f);
            yield return Hold(Vector2.right, 1.0f, release: false);
            float walk = Motor.PlanarVelocity.magnitude;
            Expect(Mathf.Abs(walk - 2.2f) < 0.15f, $"Marcha {walk:0.00} m/s (objetivo 2,2)");

            yield return Hold(Vector2.right, 1.0f, run: true, release: false);
            float run = Motor.PlanarVelocity.magnitude;
            Expect(Mathf.Abs(run - 3.8f) < 0.15f, $"Carrera {run:0.00} m/s (objetivo 3,8)");
            yield return Hold(Vector2.zero, 0.4f);
            Expect(Motor.PlanarVelocity.magnitude < 0.05f, "Se detiene al soltar");
        }

        IEnumerator CheckHedgeBlocks()
        {
            // Seto sur en z = -3,2 (grosor 0,25). Empujar hacia +Z del mundo durante 1,5 s.
            Teleport(new Vector3(5.6f, 0f, -4.6f), 0f);
            yield return Hold(StickFor(Vector3.forward), 1.5f, run: true);
            float z = Motor.transform.position.z;
            Expect(z < -3.3f, $"El seto detiene al gato (z = {z:0.00}, cara del seto en -3,33)");
        }

        IEnumerator CheckLedge()
        {
            // Sin paso contextual la plataforma de 0,5 m no se puede subir caminando.
            Teleport(new Vector3(1f, 0f, 5f), 0f);
            yield return Hold(StickFor(Vector3.forward), 1.0f);
            Expect(Motor.transform.position.y < 0.1f, $"No sube a la plataforma caminando (y = {Motor.transform.position.y:0.00})");

            Teleport(new Vector3(0f, 0f, 4.9f), 0f);
            yield return Hold(Vector2.zero, 0.2f);
            IInteractable target = Interactor.Current;
            Expect(target is ContextualStep, $"Objetivo frente al borde: {Describe(target)}");

            yield return Press(GamepadButton.South);
            yield return Hold(Vector2.zero, 0.8f);
            Vector3 p = Motor.transform.position;
            Expect(Mathf.Abs(p.y - 0.5f) < 0.05f && p.z > 5.9f, $"Paso contextual termina sobre la plataforma ({p.x:0.00}, {p.y:0.00}, {p.z:0.00})");
            Expect(!Motor.IsBusy, "Control devuelto tras el paso");

            yield return Hold(Vector2.zero, 0.2f);
            Expect(Interactor.Current == null, "Desde arriba el borde ya no se ofrece");
        }

        IEnumerator CheckOcclusion()
        {
            // El interior de la casa es zona TER desde P03; la oclusión ISO se prueba desde detrás.
            IsoOccluder backWalls = GameObject.Find("Casa de prueba/Muros traseros").GetComponent<IsoOccluder>();
            IsoOccluder tree = NearestOccluder(new Vector3(-3f, 0f, -5f));

            Teleport(new Vector3(-6f, 0f, 4.4f), 0f);
            yield return Hold(Vector2.zero, 0.4f);
            Expect(backWalls.IsHidden && backWalls.OpacityOfBody < .5f, "Detrás de la casa se ocultan sus muros traseros");

            float previousScale = Time.timeScale;
            try
            {
                Time.timeScale = 0;
                Teleport(new Vector3(-2.2f, 0f, -4.2f), 0f);
                yield return null;
                yield return null;
            }
            finally { Time.timeScale = previousScale; }
            yield return Hold(Vector2.zero, 0.6f);
            Expect(!backWalls.IsHidden && backWalls.OpacityOfBody == 1f, "Al alejarse los muros vuelven a verse");
            Expect(tree.IsHidden && tree.OpacityOfCrown < .5f, "Se reanuda el fundido de la copa detectada en pausa");
        }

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
    }
}
#endif
