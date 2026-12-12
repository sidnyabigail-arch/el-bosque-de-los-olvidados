#if UNITY_EDITOR || DEBUG
using System.Collections;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;

namespace ElBosque.DevTools
{
    /// <summary>
    /// Aceptación de P05 (§13.1): pulso con enfriamiento y efecto acotado, caja de testigos con
    /// entrada de cuaderno y procedencia, dos soportes con una sola capacidad y las consecuencias
    /// de la elección al amanecer; ambas rutas siguen llevando al otro lado y repetir no entrega nada.
    /// Uso en Play mode: <c>P05SelfTest.Run("puente")</c> o <c>P05SelfTest.Run("deposito")</c>,
    /// cada una en una sesión nueva.
    /// </summary>
    public class P05SelfTest : SandboxSelfTest
    {
        static string choice = "puente";

        CameraDirector director;
        ResonancePulse pulse;
        NotebookView notebook;
        AnchorChoiceView panel;
        DialogueRunner runner;
        Talker mora;
        WitnessBox box;
        RestPoint bed;
        AnchorSite chosen;
        AnchorSite other;
        InspectionPoint chosenFicha;

        protected override string Title => $"P05 ({choice})";

        public static void Run(string election = "puente")
        {
            choice = election;
            Launch<P05SelfTest>();
        }

        protected override IEnumerator Checks()
        {
            director = FindAnyObjectByType<CameraDirector>();
            pulse = Motor.GetComponent<ResonancePulse>();
            notebook = FindAnyObjectByType<NotebookView>();
            panel = FindAnyObjectByType<AnchorChoiceView>();
            runner = FindAnyObjectByType<DialogueRunner>();
            mora = FindAnyObjectByType<Talker>();
            box = FindAnyObjectByType<WitnessBox>();
            bed = FindAnyObjectByType<RestPoint>();
            AnchorSite[] sites = FindObjectsByType<AnchorSite>();
            chosen = sites.First(s => s.PersistentId == (choice == "puente" ? "sandbox.ancla_atajo" : "sandbox.ancla_deposito"));
            other = sites.First(s => s != chosen);
            chosenFicha = FindObjectsByType<InspectionPoint>().First(p => p.PersistentId == (choice == "puente" ? "sandbox.ficha_atajo" : "sandbox.ficha_deposito"));

            yield return CheckNotebook();
            yield return CheckPulse();
            yield return CheckWitnessBox();
            yield return CheckAnchorChoice();
            yield return CheckDawn();
            yield return CheckPulseInterruptsCorteza();
        }

        IEnumerator CheckNotebook()
        {
            Teleport(new Vector3(0f, 0f, -8f), 0f);
            yield return Frames(3);
            yield return Press(GamepadButton.Select);
            Expect(notebook.IsOpen && Reader.Context == InputContext.Menu && !string.IsNullOrEmpty(Notebook.Objective),
                $"El cuaderno se abre con el objetivo actual («{Notebook.Objective}»)");
            yield return Press(GamepadButton.DpadRight);
            Notebook.Entry letter = Notebook.Entries.FirstOrDefault(e => e.Evidence.Id == "carta_nara");
            Expect(notebook.Tab == 1 && letter.Evidence != null && letter.Evidence.Provenance == Provenance.Exterior,
                "Pestaña de pruebas: la carta de Nara figura como prueba exterior");
            yield return Press(GamepadButton.Select);
            Expect(!notebook.IsOpen && Reader.Context == InputContext.Exploration, "El cuaderno se cierra y vuelve la exploración");
        }

        IEnumerator CheckPulse()
        {
            ResonantConnection connection = FindAnyObjectByType<ResonantConnection>();
            Teleport(new Vector3(-12f, 0f, 2f), 0f);
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Iso && director.IsCameraSafe, 2f);
            Expect(!connection.IsRevealed, "La conexión no se ve sin el pulso");
            yield return Press(GamepadButton.North);
            Expect(pulse.PulsesFired == 1 && connection.IsRevealed, "El pulso revela la conexión blanca cercana");
            yield return Press(GamepadButton.North);
            Expect(pulse.PulsesFired == 1 && pulse.CooldownRemaining > 3.5f, $"Enfriamiento: no hay otro pulso hasta pasados 4 s (quedan {pulse.CooldownRemaining:0.0} s)");

            Teleport(new Vector3(-6f, 0f, -8f), 0f);
            yield return WaitFor(() => !connection.IsRevealed, 7f);
            Expect(!connection.IsRevealed, "La conexión se apaga sola a los pocos segundos");
            yield return Press(GamepadButton.North);
            Expect(pulse.PulsesFired == 2 && !connection.IsRevealed, "Pasado el enfriamiento hay pulso, y lejos de la conexión no la revela (efecto acotado)");
        }

        IEnumerator CheckWitnessBox()
        {
            ItemDefinition ribbon = GameObject.Find("Cinta violeta").GetComponent<Pickup>().Item;
            yield return Approach(box.InteractionPoint, CameraDirector.Mode.Ter);
            Expect(Same(Interactor.Current, box) && Interactor.BlockedReason == "Necesitas algo que registrar", $"Caja de testigos sin prueba: «{Interactor.BlockedReason}»");

            yield return Approach(bed.InteractionPoint, CameraDirector.Mode.Ter);
            Expect(Same(Interactor.Current, bed) && Interactor.CurrentAvailability == Availability.Blocked && Interactor.BlockedReason?.Contains("cinta a salvo en su caja") == true,
                $"No se puede descansar sin registrar la cinta: «{Interactor.BlockedReason}»");

            yield return Approach(new Vector3(-6.9f, 0.03f, -1.1f), CameraDirector.Mode.Iso);
            yield return Press(GamepadButton.South);
            Expect(Inventory.Count(ribbon) == 1, "Se recoge la cinta violeta");

            yield return Approach(box.InteractionPoint, CameraDirector.Mode.Ter);
            yield return Press(GamepadButton.South);
            Notebook.Entry entry = Notebook.Entries.FirstOrDefault(e => e.Evidence.Id == "cinta_pip");
            Expect(GameState.HasFlag("prueba_cinta_preservada") && entry.Evidence != null && entry.Evidence.Provenance == Provenance.WitnessBox
                && entry.Where == "Caja de testigos de la cabaña", "La cinta queda registrada con su procedencia: caja de testigos de la cabaña");
            Expect(Inventory.Count(ribbon) == 1, "La cinta vuelve al bolso");
            yield return Frames(3);
            Expect(!Same(Interactor.Current, box), "La caja no ofrece registrarla otra vez");
            box.Interact(Interactor);
            Expect(Notebook.Entries.Count(e => e.Evidence.Id == "cinta_pip") == 1, "Repetir el registro no duplica la prueba");
        }

        IEnumerator CheckAnchorChoice()
        {
            yield return Approach(chosen.InteractionPoint, CameraDirector.Mode.Iso);
            Expect(Same(Interactor.Current, chosen) && Interactor.BlockedReason == "Necesitas el soporte de Mora", $"Sin soporte: «{Interactor.BlockedReason}»");

            yield return TalkToMoraForSupport();
            Expect(GameState.HasFlag("mora_vinculo") && Inventory.Has(SupportItem(), 1), "Mora entrega el soporte y confirma que usa los dos lugares");

            yield return Approach(chosen.InteractionPoint, CameraDirector.Mode.Iso);
            yield return Press(GamepadButton.South);
            Label otherText = FindAnyObjectByType<HudView>().Root.Q<Label>("anchorOther");
            Expect(panel.IsOpen && Reader.Context == InputContext.Menu && otherText.text.Contains(other.LossIfOther),
                "El panel explica qué se pierde en el otro lugar antes de confirmar");
            yield return Press(GamepadButton.South);
            Expect(panel.IsOpen && !AnchorNetwork.HasChoice, "Sin leer la ficha testigo no se puede confirmar");
            yield return Press(GamepadButton.East);

            yield return Approach(chosenFicha.InteractionPoint, CameraDirector.Mode.Iso);
            yield return Press(GamepadButton.South);
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Ins && director.IsCameraSafe, 2f);
            yield return Wait(1.4f);
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Iso && director.IsCameraSafe, 2f);
            Expect(chosenFicha.WasRead && Notebook.Entries.Any(e => e.Evidence.Provenance == Provenance.ProtectedAnchor), "La ficha testigo queda anotada en el cuaderno");

            yield return Approach(chosen.InteractionPoint, CameraDirector.Mode.Iso);
            yield return Press(GamepadButton.South);
            yield return Press(GamepadButton.South);
            yield return Frames(2);
            Expect(AnchorNetwork.HasChoice && chosen.IsChosen && !other.IsChosen && !Inventory.Has(SupportItem(), 1),
                $"Se protege el {chosen.Label} y el soporte queda colocado allí");
            Expect(!panel.IsOpen && Reader.Context == InputContext.Exploration, "El panel se cierra tras confirmar");
            Expect(!chosen.Activate() && !other.Activate(), "Con la única capacidad ocupada no se puede activar otra vez ni el otro lugar");

            yield return Approach(other.InteractionPoint, CameraDirector.Mode.Iso);
            Expect(!Same(Interactor.Current, other), "El otro lugar ya no se ofrece");
        }

        IEnumerator CheckDawn()
        {
            yield return Approach(bed.InteractionPoint, CameraDirector.Mode.Ter);
            yield return Press(GamepadButton.South);
            Expect(NightSequence.Current == NightSequence.Step.Night, "Con la cinta registrada y la elección hecha se puede dormir: empieza la noche");
            // La noche se prueba en P06; aquí se resuelve con el atajo de pruebas para llegar al amanecer.
            FindAnyObjectByType<NightSequence>().DebugSkipNight();
            yield return Approach(bed.InteractionPoint, CameraDirector.Mode.Ter);
            yield return Press(GamepadButton.South);
            Expect(AnchorNetwork.DawnResolved, "Tras la noche se duerme hasta el amanecer y se aplica el arraigo");

            SectorVariant shortcut = GameObject.Find("Atajo del puente (variantes)").GetComponent<SectorVariant>();
            SectorVariant deposit = GameObject.Find("Depósito").GetComponent<SectorVariant>();
            bool bridge = choice == "puente";
            Expect(shortcut.IsAffected == !bridge && deposit.IsAffected == bridge,
                $"Cada elección deja su consecuencia: atajo {(shortcut.IsAffected ? "cubierto" : "abierto")}, depósito {(deposit.IsAffected ? "invadido" : "con lote")}");

            // El atajo según la elección; rodear la zanja por el oeste siempre llega al otro lado.
            Teleport(new Vector3(-13f, 0f, 3.3f), 0f);
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Iso && director.IsCameraSafe, 2f);
            yield return Hold(StickFor(Vector3.forward), 1.2f);
            bool crossed = Motor.transform.position.z > 5.3f;
            Expect(crossed == bridge, $"El atajo {(bridge ? "sigue abierto" : "está cubierto de raíces")} (z = {Motor.transform.position.z:0.00})");
            Teleport(new Vector3(-17.2f, 0f, 3.3f), 0f);
            yield return Frames(3);
            yield return Hold(StickFor(Vector3.forward), 1.4f);
            Expect(Motor.transform.position.z > 5.3f, "El camino principal (rodear la zanja) sigue llevando al otro lado");

            if (!bridge)
            {
                Pickup lot = deposit.GetComponentInChildren<Pickup>();
                yield return Approach(lot.InteractionPoint, CameraDirector.Mode.Iso);
                yield return Press(GamepadButton.South);
                Expect(Inventory.Count(lot.Item) == 2, "El depósito protegido conserva el lote de provisiones");
            }
        }

        IEnumerator CheckPulseInterruptsCorteza()
        {
            Corteza corteza = GameObject.Find("Arena P04 (Corteza)").GetComponentInChildren<Corteza>();
            Health health = Motor.GetComponent<Health>();
            Teleport(new Vector3(15f, 0f, 12.5f), 0f);
            yield return WaitFor(() => pulse.CooldownRemaining <= 0f && corteza.Current == Corteza.State.Windup, 10f);
            int before = health.Current;
            yield return Press(GamepadButton.North);
            Expect(corteza.Current == Corteza.State.Stunned, $"El pulso interrumpe el aviso de la Corteza ({corteza.Current})");
            yield return Wait(0.5f);
            Expect(health.Current == before, "El golpe interrumpido no llega");
            yield return WaitFor(() => corteza.Current != Corteza.State.Stunned, 1f);
            Expect(corteza.Current == Corteza.State.Approach, "Tras 0,8 s la Corteza vuelve a acercarse");
        }

        // ---------- utilidades ----------

        IEnumerator Approach(Vector3 point, CameraDirector.Mode expectedMode)
        {
            Vector3 feet = new Vector3(point.x, 0f, point.z - 0.75f);
            Teleport(feet, 0f);
            yield return WaitFor(() => director.Target == expectedMode && director.IsCameraSafe, 2f);
            yield return Frames(3);
        }

        IEnumerator TalkToMoraForSupport()
        {
            Vector3 spot = new Vector3(-5.55f, 0f, -0.55f);
            Teleport(spot, YawTowards(spot, mora.InteractionPoint));
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Iso && director.IsCameraSafe, 2f);
            yield return Frames(3);
            yield return Press(GamepadButton.South);
            yield return AdvanceToChoices();
            int target = IndexOf("arraigo");
            while (runner.ShowingChoices && runner.Selected != target) yield return Press(GamepadButton.DpadDown);
            yield return Press(GamepadButton.South);
            yield return AdvanceToChoices();
            yield return Press(GamepadButton.East);
            yield return Frames(2);
        }

        IEnumerator AdvanceToChoices()
        {
            for (int i = 0; i < 10 && runner.IsRunning && !runner.ShowingChoices; i++) yield return Press(GamepadButton.South);
        }

        int IndexOf(string target)
        {
            for (int i = 0; i < runner.Choices.Count; i++)
                if (runner.Choices[i].target == target) return i;
            return 0;
        }

        ItemDefinition SupportItem() => chosen.Support;
    }
}
#endif
