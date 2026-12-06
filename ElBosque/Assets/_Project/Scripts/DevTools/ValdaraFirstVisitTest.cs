#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;

namespace ElBosque.DevTools
{
    /// <summary>Primera visita a Mora y estados situados del molino. Ejecutar en una sesión nueva de Valdara.</summary>
    public class ValdaraFirstVisitTest : SandboxSelfTest
    {
        static string folder;
        VisualElement hud;
        VisualElement notice;
        Label goal;
        DialogueRunner talk;
        CameraDirector director;

        protected override string Title => "Valdara primera visita";

        public static void Run(string output)
        {
            folder = Path.GetFullPath(output);
            Directory.CreateDirectory(folder);
            Launch<ValdaraFirstVisitTest>();
        }

        bool GoalContains(string text) => notice.resolvedStyle.display == DisplayStyle.Flex && goal.text.Contains(text);

        int Badges() => hud.Query<Label>().ToList().Count(label => label.text == "!"
            && label.resolvedStyle.display == DisplayStyle.Flex && label.worldBound.Overlaps(hud.worldBound));

        IEnumerator Capture(string name)
        {
            yield return Frames(2);
            ScreenCapture.CaptureScreenshot(Path.Combine(folder, name + ".png"));
            bool arrow = notice.Q("objectiveBearing").resolvedStyle.display == DisplayStyle.Flex;
            string visible = notice.resolvedStyle.display == DisplayStyle.Flex ? goal.text : "(oculto)";
            File.AppendAllText(Path.Combine(folder, "observaciones.tsv"),
                $"{name}\t{Reader.Context}\t{director.Target}\t{visible}\t{PromptText()}\t{Badges()}\t{arrow}\n");
            yield return Frames(2);
        }

        // El traslado acorta el recorrido. El punto tiene que seleccionarse y responder al mando real del juego.
        IEnumerator Focus(IInteractable target, float feetY)
        {
            foreach (float yaw in new[] { 0f, -90f, 90f, 180f, -45f, 45f, -135f, 135f })
            {
                Vector3 p = target.InteractionPoint - Quaternion.Euler(0f, yaw, 0f) * Vector3.forward * .78f;
                p.y = feetY;
                Teleport(p, yaw);
                yield return Wait(.28f);
                yield return WaitFor(() => director.IsCameraSafe && Reader.IsGameplay, 2.5f);
                if (Same(Interactor.Current, target)) yield break;
            }
            Expect(false, $"Se puede enfocar {target.Prompt}; se ofrece {Describe(Interactor.Current)}");
        }

        IEnumerator FinishTalk()
        {
            for (int i = 0; i < 16 && talk.IsRunning; i++)
            {
                yield return Wait(.14f);
                yield return Press(talk.ShowingChoices ? GamepadButton.East : GamepadButton.South);
            }
            // La cámara acaba de quitar las bandas después de que el diálogo devuelva el mando.
            yield return WaitFor(() => !talk.IsRunning && !Cutscene.AnyPlaying && !Cinematics.Playing, 5f);
            yield return Frames(3);
        }

        protected override IEnumerator Checks()
        {
            hud = FindAnyObjectByType<HudView>().Root;
            notice = hud.Q("objectiveNotice");
            goal = notice?.Q<Label>("objectiveText");
            talk = FindAnyObjectByType<DialogueRunner>();
            director = FindAnyObjectByType<CameraDirector>();
            bool fresh = Motor.gameObject.scene.name == "Valdara"
                && !GameState.HasFlag("mora_entrada") && !GameState.HasFlag("amanecer")
                && !GameState.Reached("valdara.tabla_1") && !GameState.Reached("valdara.puente_arroyo");
            Expect(fresh && goal != null && GameSettings.ShowObjective, "Partida nueva en Valdara, aviso de objetivo activado");
            if (!fresh || goal == null || !GameSettings.ShowObjective) yield break;
            File.WriteAllText(Path.Combine(folder, "observaciones.tsv"), "captura\tcontexto\tcamara\tobjetivo visible\tacción ofrecida\tsignos ! visibles\tflecha visible\n");
            Expect(GoalContains("Mora") && GoalContains("puente"), "S00: la primera cartela nombra a Mora y el puente");
            yield return Capture("S00-inicio");

            var chalk = FindObjectsByType<Examinable>().First(p => p.PersistentId == "valdara.tiza_arco");
            yield return Focus(chalk, chalk.InteractionPoint.y - .45f);
            if (Same(Interactor.Current, chalk)) yield return Press(GamepadButton.South);
            Expect(GameState.Reached(chalk.PersistentId), "S00: el mando examina la marca de tiza del arco");
            yield return Capture("S00-marca-de-tiza");

            var mora = FindObjectsByType<Talker>().First(t => t.Conversation != null && t.Conversation.name == "Mora_Entrada");
            yield return Focus(mora, mora.transform.position.y);
            yield return Wait(.8f);
            Expect(Same(Interactor.Current, mora) && mora.HasNews() && Badges() == 1, "S00: Mora es seleccionable y se ve un signo antes de hablar");
            yield return Capture("S00-mora-puente");
            if (Same(Interactor.Current, mora)) yield return Press(GamepadButton.South);
            Expect(talk.IsRunning && talk.DefaultSpeaker == "Mora" && GameState.HasFlag("mora_entrada"), "S00: hablar con el mando inicia la presentación");
            yield return Capture("S00-saludo");
            yield return FinishTalk();
            Expect(!mora.HasNews() && Badges() == 0 && GoalContains("tablas"), "S01: al acabar el saludo desaparece el signo y aparecen las tablas");
            yield return Capture("S01-dos-tablas");

            var first = FindObjectsByType<Pickup>().First(p => p.PersistentId == "valdara.tabla_1");
            yield return Focus(first, first.transform.position.y);
            if (Same(Interactor.Current, first)) yield return Press(GamepadButton.South);
            yield return Frames(3);
            Expect(GameState.Reached(first.PersistentId) && GoalContains("claro del mojón"), "S01: recoger la tabla del río orienta hacia la tabla del mojón");
            yield return Capture("S01-tabla-del-rio");

            var encounter = FindObjectsByType<EncounterController>().First(e => e.PersistentId == "valdara.encuentro_corteza");
            Teleport(encounter.transform.position, 45f);
            yield return WaitFor(() => encounter.Current == EncounterController.State.Active && director.IsCameraSafe, 8f);
            Expect(encounter.Current == EncounterController.State.Active && GoalContains("Desarma"), "S02: entrar al claro activa la Corteza y el objetivo de combate");
            yield return Capture("S02-corteza");
            // Final de combate asistido: se investiga la orientación y la recogida después, no la destreza combatiendo.
            encounter.transform.parent.GetComponentInChildren<Corteza>().ForceDisarmed();
            yield return WaitFor(() => GameState.Reached(encounter.PersistentId) && !director.CombatActive, 6f);
            var second = FindObjectsByType<Pickup>(FindObjectsInactive.Include).First(p => p.PersistentId == "valdara.tabla_2");
            yield return Focus(second, second.transform.position.y);
            if (Same(Interactor.Current, second)) yield return Press(GamepadButton.South);
            yield return Frames(3);
            Expect(GameState.Reached(second.PersistentId) && GoalContains("Repara el puente"), "S02: tras la resolución asistida, la segunda tabla se recoge con el mando y el aviso pide reparar");
            yield return Capture("S02-tablas-completas");

            // S08/S09 situados. Solo se preparan hitos de misión en memoria. La puerta y el diálogo se accionan con el mando.
            GameState.SetFlag("llegada_plaza");
            GameState.SetFlag("amanecer");
            GameState.SetFlag("brumo_mapa");
            var door = FindObjectsByType<Door>().First(d => d.PersistentId == "valdara.molino.puerta");
            yield return Focus(door, door.transform.position.y);
            Expect(GoalContains("molino") && Same(Interactor.Current, door), "S08 situado: el aviso lleva al molino y la puerta se puede accionar");
            yield return Capture("S08-situado-puerta");
            if (Same(Interactor.Current, door)) yield return Press(GamepadButton.South);
            yield return Wait(.6f);
            Expect(GameState.Reached(door.PersistentId) && GoalContains("mantenimiento"), "S08 situado: abrir el molino da el objetivo del cuarto");
            Vector3 inside = door.transform.position + Vector3.right * 2.1f;
            Teleport(inside, 90f);
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Ter && director.IsCameraSafe, 4f);
            Expect(director.Target == CameraDirector.Mode.Ter, "S08 situado: la observación de la ayuda se hace dentro del vestíbulo en TER");
            yield return Wait(25.5f);
            yield return Capture("S08-situado-vestibulo-tras-esperar");

            GameState.SetFlag("molino_restaurado");
            yield return Wait(.5f);
            var patio = FindObjectsByType<Talker>().First(t => t.Conversation != null && t.Conversation.name == "Mora_Placa");
            yield return Focus(patio, patio.transform.position.y);
            yield return Wait(1f);
            Expect(GoalContains("Mora") && GoalContains("copia") && Same(Interactor.Current, patio), "S09 situado: el objetivo menciona la copia y el patio ofrece hablar con Mora");
            yield return Capture("S09-situado-mora");
            bool copied = GameState.Reached("valdara.molino.copia_placa");
            if (Same(Interactor.Current, patio)) yield return Press(GamepadButton.South);
            File.AppendAllText(Path.Combine(folder, "observaciones.tsv"),
                $"# S09 situado: copia recogida={copied}, cierre iniciado al hablar con Mora={GameState.HasFlag("fin_vista_previa")}\n");
            yield return FinishTalk();
            Expect(!copied && !GameState.HasFlag("lira_espera") && !GameState.HasFlag("fin_vista_previa"),
                "Mora pide la copia ausente y deja el recorrido abierto");
            yield return Capture("S09-situado-despedida");
        }
    }
}
#endif
