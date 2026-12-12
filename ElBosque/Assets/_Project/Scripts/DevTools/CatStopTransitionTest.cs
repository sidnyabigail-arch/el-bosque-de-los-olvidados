#if UNITY_EDITOR
using System.Collections;
using ElBosque.Combat;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    // Iniciar con el gato en suelo llano y al menos tres metros libres delante.
    public sealed class CatStopTransitionTest : SandboxSelfTest
    {
        protected override string Title => "Paradas del micho";
        public static void Run() => Launch<CatStopTransitionTest>();

        protected override IEnumerator Checks()
        {
            var visual = Motor.GetComponent<CatAnimation>();
            var fx = Motor.GetComponent<CatMotionFx>();
            if (!visual || !fx)
            {
                Expect(false, "Se necesitan CatAnimation y CatMotionFx sobre el jugador");
                yield break;
            }
            Vector2 adelante = StickFor(Motor.transform.forward);
            yield return Hold(adelante, .05f, true, false);
            Expect(visual.CurrentAction == CatMoves.Locomotion.RunStartState, "Entra en ArranqueCarrera");
            yield return Hold(Vector2.zero, .05f);
            Expect(!Motor.IsRunning && visual.CurrentAction != CatMoves.Locomotion.RunStartState,
                "Soltar el stick cancela el arranque antes de terminar el clip");
            yield return Wait(.25f);
            yield return Hold(adelante, .65f, true, false);
            if (Motor.PlanarVelocity.magnitude < CatMoves.Locomotion.PivotMinSpeed)
            {
                Expect(false, "No hay pista libre suficiente para probar el pivote");
                yield break;
            }
            yield return Hold(-adelante, .05f, true, false);
            if (!Motor.IsPivoting)
            {
                Expect(false, "No entró en la media vuelta");
                yield break;
            }
            InputSystem.QueueStateEvent(Pad, new GamepadState());
            yield return WaitFor(() => !Motor.IsPivoting, .5f);
            Expect(!Motor.IsPivoting && Motor.PlanarVelocity.magnitude < .05f,
                "El pivote termina en reposo al soltar el stick");
            var pie = Motor.transform.position;
            int contactos = fx.Footfalls;
            yield return Wait(.4f);
            Expect(Vector3.ProjectOnPlane(Motor.transform.position - pie, Vector3.up).magnitude < .01f &&
                fx.Footfalls == contactos, "Mantiene el apoyo con menos de un centímetro de deriva y sin pasos nuevos");
        }
    }
}
#endif
