#if UNITY_EDITOR || DEBUG
using System.Collections;
using System.Linq;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    /// <summary>
    /// Aceptación de P02 (§13.1): una puerta junto a un NPC se seleccionan de forma predecible,
    /// cancelar una reparación no gasta recursos, recoger varias veces no duplica, el diálogo
    /// separa sus controles y cerrar con E/A no vuelve a abrirlo.
    /// Uso en Play mode: <c>ElBosque.DevTools.P02SelfTest.Run();</c>
    /// </summary>
    public class P02SelfTest : SandboxSelfTest
    {
        static readonly Vector3 DoorAndMoraSpot = new Vector3(-5.55f, 0f, -0.55f);
        static readonly Vector3 BridgeFront = new Vector3(-13f, 0f, -11.9f);

        Door door;
        Talker mora;
        DialogueRunner runner;
        Pickup plank1;
        Pickup plank2;
        RepairSpot bridge;
        RailPushable crate;
        Lever lever;
        SlidingGate gate;

        protected override string Title => "P02";

        public static void Run() => Launch<P02SelfTest>();

        protected override IEnumerator Checks()
        {
            door = FindAnyObjectByType<Door>();
            mora = FindAnyObjectByType<Talker>();
            runner = FindAnyObjectByType<DialogueRunner>();
            Pickup[] pickups = FindObjectsByType<Pickup>();
            plank1 = pickups.First(p => p.PersistentId == "sandbox.tabla_1");
            plank2 = pickups.First(p => p.PersistentId == "sandbox.tabla_2");
            bridge = FindAnyObjectByType<RepairSpot>();
            crate = FindAnyObjectByType<RailPushable>();
            lever = FindAnyObjectByType<Lever>();
            gate = FindAnyObjectByType<SlidingGate>();

            yield return CheckDoorBesideNpc();
            yield return CheckDialogue();
            yield return CheckPickupsAndRepair();
            yield return CheckRailPush();
            yield return CheckLever();
        }

        IEnumerator CheckDoorBesideNpc()
        {
            Teleport(DoorAndMoraSpot, YawTowards(DoorAndMoraSpot, door.InteractionPoint));
            int changes = 0;
            IInteractable last = null;
            for (int i = 0; i < 30; i++)
            {
                yield return null;
                if (Interactor.Current == last) continue;
                changes++;
                last = Interactor.Current;
            }
            Expect(Same(last, door) && changes == 1, $"Mirando al vano: objetivo {Describe(last)}, {changes} cambio(s) en 30 fotogramas");
            Expect(PromptText() == "Abrir puerta", $"Indicador del HUD: «{PromptText()}»");

            Teleport(DoorAndMoraSpot, YawTowards(DoorAndMoraSpot, mora.InteractionPoint));
            yield return Frames(3);
            Expect(Same(Interactor.Current, mora), $"Desde el mismo punto, mirando a Mora: {Describe(Interactor.Current)}");

            Teleport(DoorAndMoraSpot, YawTowards(DoorAndMoraSpot, door.InteractionPoint));
            yield return Frames(3);
            yield return Press(GamepadButton.South);
            yield return Wait(0.5f);
            Expect(door.IsOpen && PromptText() == "Cerrar puerta", $"La puerta se abre y el indicador ofrece «{PromptText()}»");
        }

        IEnumerator CheckDialogue()
        {
            Teleport(DoorAndMoraSpot, YawTowards(DoorAndMoraSpot, mora.InteractionPoint));
            yield return Frames(3);
            yield return Press(GamepadButton.South);
            Expect(runner.IsRunning && Reader.Context == InputContext.Dialogue, "Hablar abre el diálogo en su propio contexto");

            Vector3 before = Motor.transform.position;
            yield return Hold(Vector2.right, 0.4f);
            Expect((Motor.transform.position - before).magnitude < 0.01f, "Durante el diálogo el stick no mueve al gato");

            yield return AdvanceToChoices();
            Expect(runner.ShowingChoices && runner.Choices.Count == 4 && runner.Selected == 0,
                $"Menú con {runner.Choices.Count} preguntas, seleccionada la {runner.Selected}");

            yield return Press(GamepadButton.South);
            yield return AdvanceToChoices();
            Expect(GameState.HasFlag("pista_lira"), "Preguntar por Nara registra la pista de Lira");
            Expect(runner.IsSeen(runner.Choices[0]) && runner.Selected == 1, "La pregunta hecha queda marcada y se propone la siguiente");

            yield return Press(GamepadButton.East);
            Expect(!runner.IsRunning && Reader.Context == InputContext.Exploration, "Esc/B sale desde el menú y devuelve la exploración");

            // Elegir «Nada más» con E/A y mantenerla: no debe reabrirse la conversación (§10.7).
            yield return Frames(2);
            yield return Press(GamepadButton.South);
            yield return AdvanceToChoices();
            int exit = 0;
            for (int i = 0; i < runner.Choices.Count; i++)
                if (string.IsNullOrEmpty(runner.Choices[i].target)) exit = i;
            int presses = (exit - runner.Selected + runner.Choices.Count) % runner.Choices.Count;
            for (int i = 0; i < presses; i++) yield return Press(GamepadButton.DpadDown);
            Expect(runner.Selected == exit, $"Navegar hasta «{runner.Choices[runner.Selected].text}»");
            yield return HoldState(new GamepadState().WithButton(GamepadButton.South), 0.4f, release: false);
            Expect(!runner.IsRunning && Reader.Context == InputContext.Exploration, "Cerrar con E/A mantenida no reabre el diálogo");
            yield return Hold(Vector2.zero, 0.1f);
        }

        IEnumerator AdvanceToChoices()
        {
            for (int i = 0; i < 10 && runner.IsRunning && !runner.ShowingChoices; i++)
                yield return Press(GamepadButton.South);
        }

        IEnumerator CheckPickupsAndRepair()
        {
            ItemDefinition plank = plank1.Item;

            Teleport(Ground(plank1.transform.position) + Vector3.back * 0.8f, 0f);
            yield return Frames(3);
            Expect(Same(Interactor.Current, plank1) && PromptText() == "Recoger tabla", $"Frente a la tabla: {Describe(Interactor.Current)}");
            yield return Press(GamepadButton.South);
            Expect(Inventory.Count(plank) == 1 && !plank1.gameObject.activeSelf, "Recoger suma 1 tabla y la retira del suelo");
            plank1.Interact(Interactor);
            Expect(Inventory.Count(plank) == 1, "Una segunda activación no duplica la tabla");

            Teleport(BridgeFront, 0f);
            yield return Frames(3);
            Expect(Same(Interactor.Current, bridge) && Interactor.CurrentAvailability == Availability.Blocked && Interactor.BlockedReason == "Falta 1 tabla",
                $"Puente con piezas insuficientes: {Describe(Interactor.Current)}, motivo «{Interactor.BlockedReason}»");
            yield return Press(GamepadButton.South);
            Expect(!bridge.IsRepaired && Inventory.Count(plank) == 1, "Pulsar sin piezas no repara ni gasta nada");

            Teleport(Ground(plank2.transform.position) + Vector3.back * 0.8f, 0f);
            yield return Frames(3);
            yield return Press(GamepadButton.South);
            Expect(Inventory.Count(plank) == 2, "Segunda tabla recogida");

            Teleport(BridgeFront, 0f);
            yield return Frames(3);
            var hold = new GamepadState().WithButton(GamepadButton.South);
            yield return HoldState(hold, 0.3f);
            Expect(!bridge.IsRepaired && Inventory.Count(plank) == 2 && !Motor.IsLocked, "Soltar a los 0,3 s cancela sin gastar tablas y devuelve el control");

            yield return Frames(2);
            yield return HoldState(hold, 0.8f);
            Expect(bridge.IsRepaired && Inventory.Count(plank) == 0, $"Mantener 0,6 s repara y gasta 2 tablas una sola vez (quedan {Inventory.Count(plank)})");
            yield return Frames(3);
            Expect(!Same(Interactor.Current, bridge), "El puente reparado ya no se ofrece");

            yield return Hold(StickFor(Vector3.forward), 2f);
            Expect(Motor.transform.position.z > -9f, $"Se cruza el puente (z = {Motor.transform.position.z:0.00})");
        }

        IEnumerator CheckRailPush()
        {
            Vector3 start = crate.transform.position;
            Teleport(new Vector3(-16.5f, 0f, -7.2f), 90f);
            yield return Frames(3);
            Expect(Same(Interactor.Current, crate) && PromptText() == "Empujar caja", $"Detrás de la caja: {Describe(Interactor.Current)}");

            var push = new GamepadState { leftStick = StickFor(Vector3.right) }.WithButton(GamepadButton.South);
            yield return HoldState(push, 5.5f, release: false);
            float travelled = crate.transform.position.x - start.x;
            Expect(crate.AtEnd && Mathf.Abs(travelled - 4.2f) < 0.02f, $"La caja llega al tope sin pasarse ({travelled:0.00} m de 4,20)");
            Expect(Motor.transform.position.x > -12.6f, $"El gato acompaña a la caja (x = {Motor.transform.position.x:0.00})");
            Expect(!Interactor.IsActing && !Motor.IsLocked, "En el tope termina la acción y se recupera el control");
            yield return Hold(Vector2.zero, 0.1f);

            Teleport(new Vector3(-11.6f, 0f, -6.3f), 180f);
            yield return Frames(3);
            Expect(!Same(Interactor.Current, crate), $"Desde un lateral la caja no se ofrece: {Describe(Interactor.Current)}");
        }

        IEnumerator CheckLever()
        {
            Teleport(new Vector3(-10.2f, 0f, -6.1f), 0f);
            yield return Frames(3);
            Expect(Same(Interactor.Current, lever) && PromptText() == "Accionar palanca", $"Frente a la palanca: {Describe(Interactor.Current)}");
            yield return Press(GamepadButton.South);
            yield return Wait(0.8f);
            Expect(lever.IsOn && gate.IsOpen && !gate.GetComponent<Collider>().enabled, "La palanca abre la verja y deja de bloquear");
            Expect(!Same(Interactor.Current, lever), "La palanca usada ya no se ofrece");
        }

        static Vector3 Ground(Vector3 position) => new Vector3(position.x, 0f, position.z);
    }
}
#endif
