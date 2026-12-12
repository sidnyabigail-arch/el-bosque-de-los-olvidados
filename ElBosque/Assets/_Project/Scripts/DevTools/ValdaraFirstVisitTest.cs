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
        static bool panelOnly, retryOnly;
        VisualElement hud;
        VisualElement notice;
        Label goal;
        DialogueRunner talk;
        CameraDirector director;

        protected override string Title => "Valdara primera visita";

        public static void Run(string output) => StartVisit(output, false);
        public static void RunPanel(string output) => StartVisit(output, true);

        public static void RunRetry(string output) => StartVisit(output, false, true);

        static void StartVisit(string output, bool onlyDialogue, bool retry = false)
        {
            retryOnly = retry;
            panelOnly = onlyDialogue;
            folder = Path.GetFullPath(output);
            Directory.CreateDirectory(folder);
            Launch<ValdaraFirstVisitTest>();
        }

        IEnumerator CheckRetry(EncounterController encounter)
        {
            void Record(bool ok, string milestone)
            {
                Expect(ok, milestone);
                File.AppendAllText(Path.Combine(folder, "pasos-combate.txt"),
                    $"{Time.frameCount} · {(ok ? "OK" : "FALLO")} · {milestone}\n");
            }
            var enemy = encounter.Defensas?.Count == 1 ? encounter.Defensas[0] : null;
            var pulse = Motor.GetComponent<ElBosque.Resonance.ResonancePulse>();
            var health = Motor.GetComponent<Health>();
            var hint = hud.Q("hint");
            var key = hud.Q<Label>("hintKey");
            var text = hud.Q<Label>("hintText");
            if (!enemy || !enemy.Health || !health || !pulse || hint == null || key == null || text == null || notice == null)
            {
                Record(false, "Falta una dependencia del encuentro, la campanilla o el HUD");
                yield break;
            }
            if (encounter.Retries != 0 || encounter.Current != EncounterController.State.Active || !health.IsAlive)
            {
                Record(false, "La comprobación requiere el primer encuentro activo y salud positiva");
                yield break;
            }
            bool Showing(string glyph, string label) => hint.resolvedStyle.display == DisplayStyle.Flex
                && key.text == glyph && text.text == label;
            yield return WaitFor(() => encounter.Current == EncounterController.State.Retrying, 65f);
            bool fallen = encounter.Current == EncounterController.State.Retrying && !health.IsAlive;
            Record(fallen, "La Corteza causa la derrota mientras el mando queda en reposo");
            if (!fallen) yield break;
            yield return Frames(2);
            Record(hint.resolvedStyle.display == DisplayStyle.None, "La ayuda se retira durante la derrota");
            yield return WaitFor(() => Showing(Reader.ResonateGlyph, "Interrumpe con la campanilla"), 25f);
            bool bell = Showing(Reader.ResonateGlyph, "Interrumpe con la campanilla") && encounter.Retries == 1
                && encounter.Current == EncounterController.State.Active && health.Current == health.Max
                && enemy.Current == Corteza.State.Windup && pulse.CanReachNow(enemy);
            Record(bell && encounter.Retries > 0 && enemy.Current == Corteza.State.Windup,
                "El aviso del suelo coincide con el glifo de campanilla al reintentar");
            if (!bell) yield break;
            Record(!hint.worldBound.Overlaps(notice.worldBound), "La ayuda no se superpone al objetivo");
            // El sello anuncia el ataque desde el inicio. La grieta asoma después, cuando
            // los brazos tocan el suelo (CortezaRoots.RootsPose, a partir del 30 %).
            yield return WaitFor(() => enemy.Current != Corteza.State.Windup ||
                enemy.StateTime >= enemy.WindupDuration * .5f, enemy.WindupDuration);
            var crack = enemy.GetComponentsInChildren<Renderer>().FirstOrDefault(r => r.enabled && r.name.StartsWith("Grieta_Raices"));
            if (crack)
            {
                Vector3 center = crack.bounds.center;
                Vector3 viewport = View.WorldToViewportPoint(center);
                Vector2 point = RuntimePanelUtils.CameraTransformWorldToPanel(hint.panel, center, View);
                Record(enemy.Current == Corteza.State.Windup && Showing(Reader.ResonateGlyph, "Interrumpe con la campanilla")
                    && viewport.z > 0 && viewport.x >= 0 && viewport.x <= 1 && viewport.y >= 0 && viewport.y <= 1
                    && !hint.worldBound.Contains(point) && !notice.worldBound.Contains(point),
                    "El centro de la grieta visible queda fuera del objetivo y de la ayuda");
            }
            else Record(false, "La grieta del ataque debe estar activa a mitad del aviso");
            int pulsesBefore = pulse.PulsesFired;
            yield return Press(GamepadButton.North);
            bool stunned = enemy.Current == Corteza.State.Stunned && pulse.PulsesFired == pulsesBefore + 1 && pulse.CooldownRemaining > 0;
            Record(stunned, "El botón norte interrumpe la preparación");
            if (!stunned) yield break;
            Vector3 toward = Vector3.ProjectOnPlane(enemy.transform.position - Motor.transform.position, Vector3.up);
            if (toward.sqrMagnitude > .001f)
                yield return Hold(StickFor(toward.normalized), .18f);
            yield return WaitFor(() => Showing(Reader.AttackGlyph, "Golpea el sello con la zarpa"), .6f);
            bool claw = Showing(Reader.AttackGlyph, "Golpea el sello con la zarpa");
            Record(claw && enemy.SelloExpuesto, "La ayuda cambia a la zarpa con el sello al alcance");
            if (!claw) yield break;
            int before = enemy.Health.Current;
            yield return Press(GamepadButton.West);
            yield return WaitFor(() => enemy.Health.Current < before, 1f);
            Record(enemy.Health.Current < before, "El zarpazo indicado hace daño al sello");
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
                yield return Wait(.3f);
                if (talk.CurrentLine != null && talk.CurrentLine.text.Contains("piedra blanca")) yield return Capture("S01-mora-primera-tabla");
                if (talk.CurrentLine != null && talk.CurrentLine.text.Contains("por aquel ramal")) yield return Capture("S01-mora-segunda-tabla");
                yield return Press(talk.ShowingChoices ? GamepadButton.East : GamepadButton.South);
            }
            // La cámara acaba de quitar las bandas después de que el diálogo devuelva el mando.
            yield return WaitFor(() => !talk.IsRunning && !Cutscene.AnyPlaying && !Cinematics.Playing, 5f);
            yield return Frames(3);
        }

        // Reproduce una segunda visita que entra directamente al menú, sin dar el farol ni avanzar la misión.
        IEnumerator DialoguePanel()
        {
            var actors = FindObjectsByType<Talker>(FindObjectsInactive.Include);
            var mora = actors.First(t => t.Conversation && t.Conversation.name == "Mora_Entrada").Conversation;
            var brumo = actors.First(t => t.Conversation && t.Conversation.name == "Brumo").Conversation;
            var menu = brumo.Find("menu");
            var panel = hud.Q("dialogue");
            var title = panel.Q<Label>("dialogueSpeaker");
            var plain = panel.Q<Label>("dialogueText");
            var flow = panel.Q("dialogueTextFlow");
            var choices = panel.Q("dialogueChoices");
            bool Empty() => string.IsNullOrEmpty(plain.text) && plain.resolvedStyle.display == DisplayStyle.None
                && flow != null && flow.childCount == 0 && flow.resolvedStyle.display == DisplayStyle.None;

            var line = mora.Nodes[0].lines[0];
            talk.BeginAt(mora, "Mora", new DialogueNode { lines = { line } });
            yield return Frames(3);
            Expect(title.text == "Mora" && plain.text == line.text && plain.resolvedStyle.display == DisplayStyle.Flex,
                "El panel muestra la frase de Mora antes del cambio");
            ScreenCapture.CaptureScreenshot(Path.Combine(folder, "panel-01-mora.png"));
            yield return Frames(2);
            yield return Press(GamepadButton.South);
            Expect(!talk.IsRunning && Empty() && string.IsNullOrEmpty(title.text),
                "Cerrar limpia la frase, los retratos en línea y la cabecera");

            var exit = menu.choices.First(c => string.IsNullOrEmpty(c.target) && c.Available);
            string seen = $"dialogo/{brumo.name}/{exit.text}";
            bool wasSeen = GameState.HasFlag(seen);
            talk.BeginAt(brumo, "Brumo", menu);
            yield return Frames(3);
            Expect(talk.ShowingChoices && panel.resolvedStyle.display == DisplayStyle.Flex
                && title.text == "Conversación con Brumo" && Empty() && choices.childCount == talk.Choices.Count
                && choices.childCount > 0, "Los temas de Brumo aparecen sin la frase de Mora");
            ScreenCapture.CaptureScreenshot(Path.Combine(folder, "panel-02-brumo.png"));
            yield return Frames(2);
            yield return Press(GamepadButton.East);
            GameState.SetFlag(seen, wasSeen);
            Expect(!talk.IsRunning && choices.childCount == 0 && panel.resolvedStyle.display == DisplayStyle.None,
                "Salir de los temas vacía las opciones y oculta el panel");
        }

        protected override IEnumerator Checks()
        {
            var view = FindAnyObjectByType<HudView>();
            hud = view ? view.Root : null;
            if (hud == null) { Expect(false, "Falta el HUD en Valdara"); yield break; }
            notice = hud.Q("objectiveNotice");
            goal = notice?.Q<Label>("objectiveText");
            talk = FindAnyObjectByType<DialogueRunner>();
            director = FindAnyObjectByType<CameraDirector>();
            if (panelOnly)
            {
                yield return DialoguePanel();
                yield break;
            }
            bool fresh = Motor.gameObject.scene.name == "Valdara"
                && !GameState.HasFlag("mora_entrada") && !GameState.HasFlag("amanecer")
                && !GameState.Reached("valdara.tabla_1") && !GameState.Reached("valdara.puente_arroyo");
            Expect(fresh && goal != null && GameSettings.ShowObjective, "Partida nueva en Valdara, aviso de objetivo activado");
            if (!fresh || goal == null || !GameSettings.ShowObjective) yield break;
            File.WriteAllText(Path.Combine(folder, "observaciones.tsv"), "captura\tcontexto\tcamara\tobjetivo visible\tacción ofrecida\tsignos ! visibles\tflecha visible\n");
            var ayuda = hud.Q("senderoCoach");
            var primerPaso = ayuda?.Q<Label>("senderoTitle");
            yield return WaitFor(() => ayuda?.resolvedStyle.display == DisplayStyle.Flex, 5f);
            Expect(ayuda?.resolvedStyle.display == DisplayStyle.Flex && primerPaso?.text == "Da tus primeros pasos",
                "S00: la primera cartela enseña a moverse desde el arco");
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
            Expect(!Cutscene.AnyPlaying && !Cinematics.Playing && director.IsCameraSafe && Reader.IsGameplay && !Motor.IsLocked,
                "El diálogo de Mora devuelve cámara y control antes de entrar en el claro");
            yield return Capture("S01-dos-tablas");

            var first = FindObjectsByType<Pickup>().First(p => p.PersistentId == "valdara.tabla_1");
            yield return Focus(first, first.transform.position.y);
            if (Same(Interactor.Current, first)) yield return Press(GamepadButton.South);
            yield return Frames(3);
            Expect(GameState.Reached(first.PersistentId) && GoalContains("claro del mojón"), "S01: recoger la tabla del río orienta hacia la tabla del mojón");
            yield return Capture("S01-tabla-del-rio");

            var encounter = FindObjectsByType<EncounterController>().First(e => e.PersistentId == "valdara.encuentro_corteza");
            // La ruta empieza junto a la primera tabla y se recorre con el mando, sin entrar por teletransporte.
            Vector3[] route = { new Vector3(1.7f, 0f, -42f), new Vector3(3.9f, 0f, -45.4f), new Vector3(6.6f, 0f, -47.2f), new Vector3(8.5f, 0f, -50.6f) };
            foreach (Vector3 waypoint in route)
            {
                for (float t = 0f; t < 10f && !Cinematics.Playing && encounter.Current != EncounterController.State.Active; t += Time.deltaTime)
                {
                    Vector3 delta = Vector3.ProjectOnPlane(waypoint - Motor.transform.position, Vector3.up);
                    if (delta.magnitude < .55f) break;
                    UnityEngine.InputSystem.InputSystem.QueueStateEvent(Pad, new GamepadState { leftStick = StickFor(delta.normalized) });
                    yield return null;
                }
                UnityEngine.InputSystem.InputSystem.QueueStateEvent(Pad, new GamepadState());
                yield return Frames(2);
                if (Cinematics.Playing || encounter.Current == EncounterController.State.Active) break;
            }
            yield return WaitFor(() => encounter.Current == EncounterController.State.Active && director.IsCameraSafe, 18f);
            Expect(encounter.Current == EncounterController.State.Active && GoalContains("Desarma"), "S02: entrar al claro activa la Corteza y el objetivo de combate");
            yield return Capture("S02-corteza");
            if (retryOnly)
            {
                yield return CheckRetry(encounter);
                yield break;
            }
            // Final de combate asistido: se investiga la orientación y la recogida después, no la destreza combatiendo.
            encounter.transform.parent.GetComponentInChildren<Corteza>().ForceDisarmed();
            yield return WaitFor(() => GameState.Reached(encounter.PersistentId) && !director.CombatActive, 6f);
            var second = FindObjectsByType<Pickup>(FindObjectsInactive.Include).First(p => p.PersistentId == "valdara.tabla_2");
            yield return Focus(second, second.transform.position.y);
            if (Same(Interactor.Current, second)) yield return Press(GamepadButton.South);
            yield return Frames(3);
            Expect(GameState.Reached(second.PersistentId) && GoalContains("fragmento"), "S02: tras la resolución asistida, la segunda tabla se recoge y el aviso pide el fragmento");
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
            Expect(GameState.Reached(door.PersistentId) && GoalContains("puerta del fondo") && Notebook.Objective.Contains("caja"),
                "S08 situado: abrir el molino pregunta por la puerta del fondo y el cuaderno guarda el paso exacto");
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
