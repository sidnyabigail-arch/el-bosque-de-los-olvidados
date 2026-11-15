#if UNITY_EDITOR || DEBUG
using System.Collections;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;

namespace ElBosque.DevTools
{
    /// <summary>
    /// Aceptación de P04 (§13.1): ataque con ventana activa y recuperación, esquiva que respeta
    /// colisiones y se detiene ante una pared, patrón anunciado de la Corteza, salud con reintento
    /// y un encuentro cuyo primer ataque nunca coincide con una cámara que todavía cambia.
    /// Uso en Play mode: <c>ElBosque.DevTools.P04SelfTest.Run();</c>
    /// </summary>
    public class P04SelfTest : SandboxSelfTest
    {
        static readonly Vector3 InsideArena = new Vector3(15f, 0f, 12.5f);

        CameraDirector director;
        EncounterController encounter;
        Corteza corteza;
        Health catHealth;
        CatCombat combat;
        Health root;

        protected override string Title => "P04";

        public static void Run() => Launch<P04SelfTest>();

        protected override IEnumerator Checks()
        {
            director = FindAnyObjectByType<CameraDirector>();
            encounter = FindAnyObjectByType<EncounterController>();
            corteza = FindAnyObjectByType<Corteza>();
            catHealth = Motor.GetComponent<Health>();
            combat = Motor.GetComponent<CatCombat>();
            root = GameObject.Find("Raíz de práctica").GetComponent<Health>();

            yield return CheckDodge();
            yield return CheckAttack();
            yield return CheckEncounterWaitsForCamera();
            yield return CheckAnnouncedStrikeAndDodge();
            yield return CheckDefeatAndRetry();
            yield return CheckDisarm();
        }

        IEnumerator CheckDodge()
        {
            Teleport(new Vector3(15f, 0f, 5f), 0f);
            yield return Frames(3);
            Vector3 start = Motor.transform.position;
            InputSystem.QueueStateEvent(Pad, new GamepadState { leftStick = StickFor(Vector3.right) }.WithButton(GamepadButton.East));
            yield return null;
            InputSystem.QueueStateEvent(Pad, new GamepadState());
            int dodgeFrames = 0;
            int invulnerableFrames = 0;
            for (float t = 0f; t < 0.5f; t += Time.deltaTime)
            {
                yield return null;
                if (!combat.IsDodging) continue;
                dodgeFrames++;
                if (catHealth.Invulnerable()) invulnerableFrames++;
            }
            Expect(dodgeFrames > 0 && invulnerableFrames == dodgeFrames, $"Invulnerable durante todo el desplazamiento de la esquiva ({invulnerableFrames} de {dodgeFrames} fotogramas)");
            Vector3 moved = Motor.transform.position - start;
            Expect(Mathf.Abs(moved.x - 1.2f) < 0.06f && Mathf.Abs(moved.z) < 0.06f, $"La esquiva recorre 1,2 m hacia la dirección pedida ({moved.x:0.00}, {moved.z:0.00})");

            // Recuperación: otra esquiva pulsada nada más terminar la primera se descarta.
            Vector3 beforeSecond = Motor.transform.position;
            yield return Press(GamepadButton.East);
            yield return Wait(0.6f);
            Expect((Motor.transform.position - beforeSecond).magnitude < 0.05f, "Durante la recuperación no se encadena otra esquiva");

            // Contra el muro este (cara en x = 19,3): la esquiva se detiene sin atravesarlo.
            Teleport(new Vector3(18.6f, 0f, 9.5f), 0f);
            yield return Frames(3);
            start = Motor.transform.position;
            yield return HoldState(new GamepadState { leftStick = StickFor(Vector3.right) }.WithButton(GamepadButton.East), 0.05f);
            yield return Wait(0.5f);
            float x = Motor.transform.position.x;
            Expect(x <= 19.3f - 0.18f + 0.03f && x - start.x < 0.6f, $"Una pared detiene la esquiva (x = {x:0.00}, cara del muro en 19,30)");
            Expect(!combat.IsDodging && !Motor.IsLocked, "Tras chocar se recupera el control");
        }

        IEnumerator CheckAttack()
        {
            Teleport(new Vector3(12.5f, 0f, 8.85f), 0f);
            yield return Frames(3);
            Expect(HintText() == "Golpea la raíz", $"Ayuda junto a la raíz: «{HintText()}»");

            int swings = combat.SwingsStarted;
            yield return Press(GamepadButton.West);
            yield return Wait(0.06f);
            yield return Press(GamepadButton.West);
            yield return Wait(0.45f);
            Expect(root.Current == 2 && combat.SwingsStarted == swings + 1, $"Un golpe resta un impacto y pulsar durante el golpe no inicia otro (salud {root.Current}, golpes {combat.SwingsStarted - swings})");

            Teleport(new Vector3(12.5f, 0f, 7.4f), 0f);
            yield return Frames(3);
            yield return Press(GamepadButton.West);
            yield return Wait(0.45f);
            Expect(root.Current == 2, $"A 2 m el golpe no alcanza (salud {root.Current})");

            Teleport(new Vector3(12.5f, 0f, 8.85f), 0f);
            yield return Frames(3);
            yield return Press(GamepadButton.West);
            yield return Wait(0.45f);
            yield return Press(GamepadButton.West);
            yield return Wait(0.45f);
            Expect(!root.IsAlive && !root.GetComponentInChildren<Collider>().enabled, "Tres golpes rompen la raíz de práctica y deja de bloquear");

            // Golpear mientras se camina no frena al gato.
            Teleport(new Vector3(15f, 0f, 5f), 90f);
            yield return Frames(3);
            int swingsBefore = combat.SwingsStarted;
            float slowest = float.PositiveInfinity;
            var walk = new GamepadState { leftStick = StickFor(Vector3.right) };
            for (float t = 0f; t < 0.8f; t += Time.deltaTime)
            {
                InputSystem.QueueStateEvent(Pad, t > 0.3f && t < 0.33f ? walk.WithButton(GamepadButton.West) : walk);
                yield return null;
                if (combat.IsAttacking) slowest = Mathf.Min(slowest, Motor.PlanarVelocity.magnitude);
            }
            InputSystem.QueueStateEvent(Pad, new GamepadState());
            Expect(combat.SwingsStarted == swingsBefore + 1 && slowest > 2.1f, $"Se golpea sin frenar (velocidad mínima durante el golpe {slowest:0.00} m/s)");
        }

        IEnumerator CheckEncounterWaitsForCamera()
        {
            // Desde dentro de la casa (TER) se salta a la arena: la cámara tarda en volver a ISO.
            Teleport(new Vector3(-6f, 0f, 2f), 0f);
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Ter && director.IsCameraSafe, 2f);
            Teleport(InsideArena, 0f);
            float teleportedAt = Time.time;
            float safeAt = -1f;
            for (float t = 0f; t < 2f && encounter.Current != EncounterController.State.Active; t += Time.deltaTime)
            {
                yield return null;
                if (safeAt < 0f && director.Target == CameraDirector.Mode.Iso && director.IsCameraSafe) safeAt = Time.time;
            }
            Expect(encounter.Current == EncounterController.State.Active && safeAt > teleportedAt + 0.5f && encounter.ActivatedAt >= safeAt - 0.001f,
                $"El encuentro espera a la cámara: estable a los {safeAt - teleportedAt:0.00} s, combate a los {encounter.ActivatedAt - teleportedAt:0.00} s");
            Expect(Reader.Context == InputContext.Combat && director.CombatActive, "Durante el encuentro el contexto es de combate");
            Expect(!HealthHidden(), "La salud se muestra durante el combate");
        }

        IEnumerator CheckAnnouncedStrikeAndDodge()
        {
            yield return WaitFor(() => corteza.Current == Corteza.State.Windup, 8f);
            Expect(corteza.Current == Corteza.State.Windup && corteza.transform.Find("Marca del golpe").gameObject.activeSelf,
                "La Corteza anuncia el golpe con la marca del suelo");
            Expect(corteza.FirstStrikeTime < 0f || corteza.FirstStrikeTime > encounter.ActivatedAt, "Ningún golpe antes de habilitar el combate");

            yield return WaitFor(() => corteza.Current == Corteza.State.Recovery, 2f);
            Expect(catHealth.Current == 2, $"Quedarse quieto ante el golpe anunciado cuesta un impacto (salud {catHealth.Current})");
            float recoveryStart = Time.time;
            yield return WaitFor(() => corteza.Current != Corteza.State.Recovery, 3f);
            Expect(Time.time - recoveryStart > 1f, $"Recuperación larga tras el golpe ({Time.time - recoveryStart:0.00} s)");

            yield return WaitFor(() => corteza.Current == Corteza.State.Windup, 8f);
            Vector3 side = corteza.transform.right;
            yield return HoldState(new GamepadState { leftStick = StickFor(side) }.WithButton(GamepadButton.East), 0.05f);
            yield return WaitFor(() => corteza.Current == Corteza.State.Recovery, 2f);
            Expect(catHealth.Current == 2, $"Esquivar de lado al ver la marca evita el golpe (salud {catHealth.Current})");
        }

        IEnumerator CheckDefeatAndRetry()
        {
            // Quieto hasta caer: dos golpes más.
            yield return WaitFor(() => encounter.Retries > 0, 12f);
            yield return Frames(2);
            Transform checkpoint = GameObject.Find("Punto de control").transform;
            Expect(encounter.Retries == 1 && Vector3.Distance(Motor.transform.position, checkpoint.position) < 0.1f && catHealth.Current == catHealth.Max,
                $"Al caer se vuelve al punto de control con la salud completa (reintentos {encounter.Retries}, salud {catHealth.Current})");
            Expect(corteza.Current == Corteza.State.Dormant && corteza.Health.Current == corteza.Health.Max && Reader.Context == InputContext.Exploration,
                "La Corteza vuelve a su sitio sin daño y el combate se desactiva");
        }

        IEnumerator CheckDisarm()
        {
            Teleport(InsideArena, 0f);
            yield return WaitFor(() => encounter.Current == EncounterController.State.Active, 2f);
            for (int round = 0; round < 3 && !corteza.IsDisarmed; round++)
            {
                // Esquivar hacia atrás en el aviso y golpear durante la recuperación.
                yield return WaitFor(() => corteza.Current == Corteza.State.Windup, 8f);
                yield return Press(GamepadButton.East);
                yield return WaitFor(() => corteza.Current == Corteza.State.Recovery, 2f);
                Vector3 front = corteza.transform.position + corteza.transform.forward * 0.75f;
                Teleport(new Vector3(front.x, 0f, front.z), YawTowards(front, corteza.transform.position));
                for (int i = 0; i < 3 && !corteza.IsDisarmed; i++)
                {
                    yield return Press(GamepadButton.West);
                    yield return Wait(0.4f);
                }
            }
            yield return Frames(3);
            Expect(corteza.IsDisarmed && encounter.Current == EncounterController.State.Completed, $"Tres golpes desarman la Corteza y terminan el encuentro ({corteza.Current}, {encounter.Current})");
            Expect(Reader.Context == InputContext.Exploration && !director.CombatActive, "Al terminar se vuelve a la exploración");
            Expect(corteza.transform.Find("Fragmento de soporte").gameObject.activeSelf, "Queda un mecanismo vacío y un fragmento de soporte");
        }

        // ---------- utilidades ----------

        static string HintText()
        {
            VisualElement hudRoot = FindAnyObjectByType<HudView>().Root;
            return hudRoot.Q("hint").ClassListContains("hidden") ? null : hudRoot.Q<Label>("hintText").text;
        }

        static bool HealthHidden() => FindAnyObjectByType<HudView>().Root.Q("health").ClassListContains("hidden");
    }
}
#endif
