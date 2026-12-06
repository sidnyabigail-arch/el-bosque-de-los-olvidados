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
using ElBosque.Resonance;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;

namespace ElBosque.DevTools
{
    /// <summary>Recorrido fotografiado S03–S07 en Play. Usar el cerrojo y respaldar la partida antes de lanzarlo.</summary>
    [DefaultExecutionOrder(201)] // Justo después de que el HUD haya decidido qué dibujará este fotograma.
    public class ValdaraJourneyTest : SandboxSelfTest
    {
        static string folder;
        DialogueRunner dialogue;
        CameraDirector cameraDirector;
        VisualElement notice;
        Label shownGoal;
        int framesBandedTalk, framesFilm, framesBeforeFold, leakedGoals;

        void LateUpdate()
        {
            if (notice == null) return;
            bool talk = Cutscene.AnyPlaying && dialogue.IsRunning && !Cinematics.Playing;
            bool beforeFold = GameState.Reached("valdara.encuentro_noche") && !GameState.HasFlag("pip_desplazado") && !Cinematics.Playing;
            if (talk) framesBandedTalk++;
            if (Cinematics.Playing) framesFilm++;
            if (beforeFold) framesBeforeFold++;
            if ((talk || Cinematics.Playing || beforeFold) && notice.style.display.value != DisplayStyle.None)
                leakedGoals++;
        }

        void ExpectGoal(string text)
        {
            Expect(notice.resolvedStyle.display == DisplayStyle.Flex && shownGoal.text == text,
                $"Objetivo visible al recuperar control: «{shownGoal.text}» (esperado «{text}»)");
        }
        protected override string Title => "Valdara S03–S07";

        public static void Run(string output)
        {
            Launch<ValdaraJourneyTest>();
            folder = output;
            Directory.CreateDirectory(output);
        }

        IEnumerator Capture(string name)
        {
            ScreenCapture.CaptureScreenshot(Path.Combine(folder, name + ".png"));
            File.AppendAllText(Path.Combine(folder, "recorrido.txt"), $"{name} · {Reader.Context} · {cameraDirector.Target} · {Notebook.Objective}\n");
            yield return Frames(2);
        }

        IEnumerator Near(IInteractable target)
        {
            Vector3 p = target.InteractionPoint;
            Teleport(new Vector3(p.x, 0f, p.z - 0.74f), 0f);
            yield return Wait(1.2f);
        }

        IEnumerator ApproachBed(RestPoint bed)
        {
            Vector3 point = bed.InteractionPoint;
            foreach (float yaw in new[] { 0f, -90f, 90f, 180f, -45f, 45f })
            {
                Vector3 at = point - Quaternion.Euler(0f, yaw, 0f) * Vector3.forward * .65f;
                at.y = bed.transform.position.y;
                if (!Motor.IsSpaceFree(at)) continue;
                Teleport(at, yaw);
                yield return Wait(1f);
                if (Same(Interactor.Current, bed)) yield break;
            }
            Expect(false, $"La cama se puede enfocar: {Describe(Interactor.Current)}");
        }

        T FindTarget<T>(string id) where T : PersistentInteractable =>
            FindObjectsByType<T>(FindObjectsInactive.Include).First(t => t.PersistentId == "valdara." + id);

        IEnumerator Lines()
        {
            for (int i = 0; i < 18 && dialogue.IsRunning && !dialogue.ShowingChoices; i++)
            {
                yield return Wait(0.22f);
                yield return Press(GamepadButton.South);
            }
        }

        IEnumerator Topic(string target)
        {
            yield return Lines();
            if (!dialogue.ShowingChoices) yield break;
            for (int i = 0; i < dialogue.Choices.Count && dialogue.Choices[dialogue.Selected].target != target; i++)
                yield return Hold(Vector2.down, 0.08f);
            if (dialogue.Choices[dialogue.Selected].target == target) yield return Press(GamepadButton.South);
        }

        IEnumerator CloseTalk()
        {
            yield return Lines();
            if (dialogue.ShowingChoices) yield return Press(GamepadButton.East);
            yield return Wait(0.85f);
        }

        IEnumerator Read(InspectionPoint point)
        {
            yield return Near(point);
            Expect(point.GetAvailability(Interactor, out var reason) == Availability.Ready, $"{point.Prompt} accesible ({reason})");
            point.Interact(Interactor);
            yield return WaitFor(() => Reader.Context == InputContext.Inspection, 5f);
            Expect(cameraDirector.ActiveInspection == point, "Encuadre de lectura de " + point.Title);
            yield return Wait(1.42f);
            yield return Capture(point.PersistentId);
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => Reader.Context == InputContext.Exploration, 5f);
            Expect(point.WasRead, point.Prompt);
        }

        IEnumerator ToggleObjective()
        {
            yield return Press(GamepadButton.Start);
            var panel = FindAnyObjectByType<PauseMenuView>().GetComponent<UIDocument>().rootVisualElement;
            foreach (string name in new[] { "Opciones", "Mostrar objetivo" })
            {
                bool Selected() => panel.Query<Label>().ToList().Any(l => l.text.StartsWith("›") && l.text.Contains(name));
                for (int i = 0; !Selected() && i < 12; i++) yield return Press(GamepadButton.DpadDown);
                if (!Selected()) break;
                if (name == "Mostrar objetivo") yield return Capture("S04-pausa");
                yield return Press(GamepadButton.South);
            }
            yield return Press(GamepadButton.Start);
        }

        IEnumerator Film(string label)
        {
            yield return WaitFor(() => Cinematics.Playing, 8f);
            int shot = 0;
            for (float elapsed = 0; elapsed < 20 && Cinematics.Playing; elapsed += 0.65f)
            {
                yield return Capture($"{label}-{shot++:00}");
                yield return Wait(0.65f);
            }
            Expect(shot >= 3 && !Cinematics.Playing, $"{label} completo ({shot} muestras)");
        }

        protected override IEnumerator Checks()
        {
            dialogue = FindAnyObjectByType<DialogueRunner>();
            cameraDirector = FindAnyObjectByType<CameraDirector>();
            notice = FindAnyObjectByType<HudView>().Root.Q("objectiveNotice");
            shownGoal = notice.Q<Label>("objectiveText");
            // Se arranca en S03; a partir de aquí se usan interacciones del juego.
            GameState.TryConsume("bienvenida_valdara");
            foreach (var film in FindObjectsByType<Cutscene>(FindObjectsInactive.Include))
                if (film.PlayWhen == "bienvenida_valdara") film.Resolve();

            var bed = FindAnyObjectByType<RestPoint>();
            yield return Frames(5);
            var brumo = FindObjectsByType<Talker>().First(t => t.DisplayName == "Brumo");
            yield return Near(brumo);
            yield return Capture("S03-carpinteria");
            GameState.SetFlag("llegada_plaza");
            Teleport(new Vector3(-28f, 0f, -0.5f), 0f);
            yield return WaitFor(() => !brumo.GetComponent<VillageRoutine>().CallingBrumo, 30f);
            yield return Wait(2f);
            yield return Near(brumo);
            yield return Capture("S03-brumo");
            brumo.Interact(Interactor);
            yield return Wait(0.6f);
            yield return Capture("S03-refugio");
            yield return CloseTalk();
            brumo.Interact(Interactor);
            yield return Wait(0.5f);
            yield return Capture("S03-segunda-charla");
            Expect(dialogue.ShowingChoices && !brumo.HasNews(), "Brumo abre sus temas al saludar de nuevo");
            yield return CloseTalk();
            var hook = FindTarget<RepairSpot>("gancho_farol");
            yield return WaitFor(() => hook.gameObject.activeInHierarchy && hook.GetAvailability(Interactor, out _) == Availability.Ready, 80f);
            Expect(hook.gameObject.activeInHierarchy && hook.GetAvailability(Interactor, out _) == Availability.Ready, "Pip sujeta el farol y Brumo lo ha entregado");
            yield return Near(hook);
            hook.Interact(Interactor);
            yield return Wait(1.7f);
            yield return Capture("S03-farol");
            yield return Press(GamepadButton.East);
            yield return Wait(1.2f);
            var box = FindAnyObjectByType<WitnessBox>();
            yield return Near(box);
            box.Interact(Interactor);
            yield return Wait(1.5f);
            yield return Capture("S03-cinta");
            yield return Press(GamepadButton.East);
            yield return Wait(1.2f);
            Expect(box.IsRegistered, "Caja registrada por interacción");
            yield return ApproachBed(bed);
            Expect(bed.GetAvailability(Interactor, out string why) == Availability.Blocked, why);
            yield return Capture("S04-cama-bloqueada");
            yield return Wait(25f);
            yield return Capture("S04-pista");
            Expect(notice != null && notice.Q("objectiveBearing").resolvedStyle.display == DisplayStyle.Flex, "La espera muestra la dirección");
            yield return ToggleObjective();
            yield return Frames(4);
            Expect(!GameSettings.ShowObjective && notice.resolvedStyle.display == DisplayStyle.None, "El ajuste oculta el aviso");
            yield return ToggleObjective();
            Expect(GameSettings.ShowObjective, "Al volver a opciones se puede reactivar la guía");
            var mora = FindObjectsByType<Talker>().First(t => t.DisplayName == "Mora" && t.transform.IsChildOf(GameObject.Find("Plaza").transform));
            yield return Near(mora);
            yield return Capture("S04-mora");
            mora.Interact(Interactor);
            yield return Topic("arraigo");
            yield return CloseTalk();
            var station = FindAnyObjectByType<SoporteDeLaPlaza>();
            var site = FindTarget<AnchorSite>("ancla_deposito");
            yield return Near(station);
            station.Interact(Interactor);
            yield return Frames(3);
            yield return Press(GamepadButton.DpadDown);
            yield return Wait(0.4f);
            yield return Capture("S04-eleccion");
            yield return Press(GamepadButton.South);
            yield return Wait(0.5f);
            Expect(site.IsChosen, "Depósito confirmado desde el panel");
            if (!site.IsChosen) yield break;
            yield return WaitFor(() => GameState.Reached(site.PersistentId + ".corto") && !Cutscene.AnyPlaying && Reader.IsGameplay, 15f);
            yield return ApproachBed(bed);
            yield return Press(GamepadButton.South);
            yield return Film("S05-despertar");
            yield return Wait(1.2f);
            yield return Capture("S05-control");
            ExpectGoal("Sigue los golpes al este de la plaza.");
            Expect(cameraDirector.Target == CameraDirector.Mode.Ter && Reader.IsGameplay && !Motor.IsLocked, "Control seguro en TER");
            yield return Near(mora);
            yield return Capture("S05-mora-de-noche");
            yield return Read(FindTarget<InspectionPoint>("cerradura_pip"));
            yield return WaitFor(() => dialogue.IsRunning, 4f);
            yield return CloseTalk();
            var encounter = FindObjectsByType<EncounterController>().First(e => e.PersistentId == "valdara.encuentro_noche");
            yield return WaitFor(() => encounter.Current == EncounterController.State.Active, 6f);
            yield return Capture("S06-combate");
            foreach (var enemy in GameObject.Find("Cortezas de la noche").GetComponentsInChildren<Corteza>())
            {
                for (int i = 0; i < 4 * Corteza.Hits && enemy.Health.IsAlive; i++)
                {
                    enemy.Health.TakeHit(new Hit { Amount = 1 });
                    yield return Wait(0.2f);
                }
            }
            yield return Film("S06-pliegue");
            yield return Frames(3);
            ExpectGoal(NightSequence.RetreatObjective);
            yield return Capture("S06-retirada");
            Expect(NightSequence.Current == NightSequence.Step.Displaced, "Casa desplazada tras el corto completo");
            var retreat = GameObject.Find(NightSequence.RetreatPointName).transform;
            // Tras el pliegue, el mando recorre la curva oriental hasta cruzar el umbral de la plaza.
            float distanceWalked=0f;
            foreach (var destination in new[] {new Vector3(27,0,-1.6f),new Vector3(23,0,-3.4f),new Vector3(18.5f,0,-3.2f),new Vector3(14,0,-2.2f),retreat.position})
            {
                for (int i=0;i<40 && !Cinematics.Playing;i++)
                {
                    Vector3 step=Vector3.ProjectOnPlane(destination-Motor.transform.position,Vector3.up);
                    if(step.magnitude<.48f) break;
                    Vector3 previous=Motor.transform.position;
                    yield return Hold(StickFor(step),.13f,false,false);
                    distanceWalked+=Vector3.Distance(previous,Motor.transform.position);
                }
            }
            Expect(Cinematics.Playing && distanceWalked>10f,"Retirada a pie por el camino este, "+distanceWalked.ToString("F1")+" m");
            yield return Film("S07-amanecer");
            yield return Frames(4);
            ExpectGoal("Encuentra una prueba de dónde está la casa");
            Expect(FindAnyObjectByType<HudView>().Root.Q<Label>("toast").text.Contains(AnchorNetwork.Chosen.Benefit),
                "La confirmación del guardado indica la consecuencia de la elección");
            var toast=FindAnyObjectByType<HudView>().Root.Q<Label>("toast");
            Expect(!notice.worldBound.Overlaps(toast.worldBound), "El guardado y el objetivo ocupan zonas distintas del HUD");
            yield return Capture("S07-consecuencia");
            yield return Read(FindTarget<InspectionPoint>("marca_explanada"));
            yield return Capture("S07-explanada");
            yield return Near(mora);
            mora.Interact(Interactor);
            yield return Topic("explanada");
            yield return Wait(0.4f);
            yield return Capture("S07-ayer");
            yield return Press(GamepadButton.South);
            yield return Wait(0.4f);
            yield return Capture("S07-marca");
            yield return CloseTalk();
            yield return Near(brumo);
            brumo.Interact(Interactor);
            yield return Topic("pip");
            yield return CloseTalk();
            Expect(framesBandedTalk > 0 && framesFilm > 0 && framesBeforeFold > 0 && leakedGoals == 0,
                $"Cartela oculta: {framesBandedTalk} frames de charla escenificada, {framesFilm} de corto y {framesBeforeFold} entre combate y pliegue; {leakedGoals} fugas");
            Expect(GameState.HasFlag("brumo_mapa"), "La cinta conservada conduce al mapa del molino");
            Expect(AnchorNetwork.DawnResolved && NightSequence.Current == NightSequence.Step.Dawn, "Amanecer y consecuencia del depósito");
        }
    }
}
#endif
