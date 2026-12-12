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

        IEnumerator WalkTo(Vector3 destination, float tolerance = .20f)
        {
            for (float end = Time.time + 12f; Time.time < end;)
            {
                Vector3 delta = Vector3.ProjectOnPlane(destination - Motor.transform.position, Vector3.up);
                if (delta.magnitude <= tolerance) break;
                yield return Hold(StickFor(delta) * Mathf.Clamp(delta.magnitude * 2f, .32f, 1f), .08f, false, false);
            }
            yield return Hold(Vector2.zero, .15f);
            float distance = Vector3.ProjectOnPlane(destination - Motor.transform.position, Vector3.up).magnitude;
            if (distance > tolerance + .12f)
                Expect(false, $"El mando llega a {destination} (gato en {Motor.transform.position}, faltan {distance:F2} m)");
        }

        IEnumerator FocusWithPad(IInteractable target)
        {
            for (int i = 0; i < 55 && !Same(Interactor.Current, target); i++)
            {
                Vector3 delta = Vector3.ProjectOnPlane(target.InteractionPoint - Motor.transform.position, Vector3.up);
                yield return Hold(StickFor(delta) * .75f, .075f, false, false);
            }
            yield return Hold(Vector2.zero, .12f);
            Expect(Same(Interactor.Current, target), $"El mando enfoca «{target.Prompt}» desde {Motor.transform.position} (actual {Describe(Interactor.Current)}).");
        }

        IEnumerator CabinDoor(Door door)
        {
            yield return WalkTo(door.transform.position + Vector3.back * .72f);
            if (!door.IsOpen)
            {
                yield return FocusWithPad(door);
                yield return Press(GamepadButton.South);
                yield return Wait(.48f);
            }
            Expect(door.IsOpen, "La hoja de la cabaña abre desde el camino.");
        }

        IEnumerator ApproachBed(RestPoint bed, Door door)
        {
            yield return CabinDoor(door);
            yield return WalkTo(door.transform.position + Vector3.forward * .90f);
            yield return FocusWithPad(bed);
        }

        IEnumerator RoadToWell(bool returning)
        {
            var road = new[] { new Vector3(-26.3f, 0f, 1.1f), new Vector3(-22.5f, 0f, 2.4f),
                new Vector3(-17.5f, 0f, 3f), new Vector3(-13.5f, 0f, 2.4f), new Vector3(-9.6f, 0f, .6f),
                new Vector3(-6, 0f, -.9f), new Vector3(-3, 0f, -2.1f) };
            foreach (var point in returning ? road.Reverse() : road)
                yield return WalkTo(point, .30f);
        }

        void CheckResidentsAtNight(bool brumoOnPorch)
        {
            var markers = FindAnyObjectByType<VillageTalkMarkers>();
            var flags = System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance;
            var people = (Talker[])typeof(VillageTalkMarkers).GetField("villagers", flags).GetValue(markers);
            var badges = (Label[])typeof(VillageTalkMarkers).GetField("labels", flags).GetValue(markers);
            foreach (var resident in FindObjectsByType<VillageRoutine>(FindObjectsInactive.Include))
            {
                var speakers = resident.GetComponentsInChildren<Talker>(true);
                bool available = speakers.Any(t => t.isActiveAndEnabled || InteractableRegistry.All.Contains(t));
                bool icon = people.Where((p, i) => speakers.Contains(p) && badges[i].resolvedStyle.display != DisplayStyle.None).Any();
                var visual = resident.transform.Find("Visual");
                if (brumoOnPorch && speakers.Any(t => t.Conversation && t.Conversation.name == "Brumo"))
                {
                    Expect(visual && visual.gameObject.activeInHierarchy &&
                        speakers.Any(t => t.isActiveAndEnabled && InteractableRegistry.All.Contains(t)),
                        "Antes de dormir, Brumo sigue visible y disponible para conversar en el porche");
                    continue;
                }
                Expect(visual && !visual.gameObject.activeInHierarchy && !available && !icon,
                    $"{resident.name} en casa con su modelo oculto, sin interlocutor en el registro y sin icono (visible={visual && visual.gameObject.activeInHierarchy}, diálogo={available}, marca={icon}).");
            }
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

        IEnumerator Read(InspectionPoint point, bool withPad = false)
        {
            if (withPad) yield return FocusWithPad(point);
            else yield return Near(point);
            Expect(point.GetAvailability(Interactor, out var reason) == Availability.Ready, $"{point.Prompt} accesible ({reason})");
            if (withPad) yield return Press(GamepadButton.South);
            else point.Interact(Interactor);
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
            // Al ganar al guardián del mojón antes de entrar en Valdara se obtiene la pieza del pozo.
            var fragment = FindTarget<Pickup>("fragmento_corteza");
            fragment.Interact(Interactor);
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
            yield return FocusWithPad(box);
            yield return Press(GamepadButton.South);
            yield return Wait(1.5f);
            yield return Capture("S03-cinta");
            yield return Press(GamepadButton.East);
            yield return Wait(1.2f);
            Expect(box.IsRegistered, "Caja registrada por interacción");
            var door = bed.transform.parent.Find("Puerta").GetComponent<Door>();
            yield return ApproachBed(bed, door);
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
            Expect(!mora.isActiveAndEnabled, "Mora ya ha entrado en casa al anochecer.");
            var station = FindAnyObjectByType<SoporteDeLaPlaza>();
            var site = FindTarget<AnchorSite>("ancla_deposito");
            CheckResidentsAtNight(true);
            yield return WalkTo(door.transform.position + Vector3.forward * .65f);
            yield return WalkTo(door.transform.position + Vector3.back * .9f);
            yield return RoadToWell(false);
            yield return FocusWithPad(station);
            yield return Press(GamepadButton.South);
            yield return Frames(3);
            yield return Press(GamepadButton.DpadDown);
            yield return Wait(0.4f);
            yield return Capture("S04-eleccion");
            yield return Press(GamepadButton.South);
            yield return Wait(0.5f);
            Expect(site.IsChosen, "Depósito confirmado desde el panel");
            if (!site.IsChosen) yield break;
            yield return WaitFor(() => GameState.Reached(site.PersistentId + ".corto") && !Cutscene.AnyPlaying && Reader.IsGameplay, 15f);
            yield return RoadToWell(true);
            yield return ApproachBed(bed, door);
            yield return Press(GamepadButton.South);
            yield return Film("S05-despertar");
            yield return Wait(1.2f);
            yield return Capture("S05-control");
            yield return WaitFor(() => !brumo.isActiveAndEnabled, 10f);
            CheckResidentsAtNight(false);
            ExpectGoal("Habla con Pip en la puerta de la cabaña. Ha oído golpes y necesita ayuda.");
            Expect(cameraDirector.Target == CameraDirector.Mode.Ter && Reader.IsGameplay && !Motor.IsLocked, "Control seguro en TER");
            var pip = GameObject.Find("Mundo/Sector de Pip/Pip").GetComponent<Talker>();
            var listener = FindAnyObjectByType<AudioListener>();
            var audioProbe = listener.GetComponent<FirstNightAudioProbe>() ?? listener.gameObject.AddComponent<FirstNightAudioProbe>();
            audioProbe.FollowPorch(pip.GetComponent<ScriptedWalk>(), folder);
            yield return WalkTo(door.transform.position + Vector3.forward * .65f);
            if (!door.IsOpen) { yield return FocusWithPad(door); yield return Press(GamepadButton.South); yield return Wait(.48f); }
            yield return FocusWithPad(pip);
            yield return Press(GamepadButton.South);
            yield return CloseTalk();
            var lockPoint = FindTarget<InspectionPoint>("cerradura_pip");
            float followed = 0f;
            for (float start = Time.time; !GameState.HasFlag(NightSequence.DoorFlag) && Time.time - start < 85f;)
            {
                Vector3 direction = Vector3.ProjectOnPlane(pip.transform.position - Motor.transform.position, Vector3.up);
                Vector3 before = Motor.transform.position;
                yield return Hold(direction.magnitude > 1.2f ? StickFor(direction) : Vector2.zero, .12f, direction.magnitude > 4f, false);
                followed += Vector3.Distance(before, Motor.transform.position);
                if (direction.magnitude > 4f && followed > 6f && followed < 7f) yield return Capture("S05-escolta");
            }
            yield return Hold(Vector2.zero, .2f);
            Expect(followed > 35f, $"El mando recorrió {followed:F1} m tras el farol desde la cabaña hasta el porche.");
            Expect(GameState.HasFlag(NightSequence.DoorFlag), "Pip sigue el camino este y llama a su padre.");
            yield return Read(lockPoint, true);
            yield return WaitFor(() => dialogue.IsRunning, 4f);
            yield return CloseTalk();
            var encounter = FindObjectsByType<EncounterController>().First(e => e.PersistentId == "valdara.encuentro_noche");
            yield return WaitFor(() => encounter.Current == EncounterController.State.Active, 6f);
            yield return Capture("S06-combate");
            var combat = Motor.GetComponent<CatCombat>();
            int beforeHits = combat.SwingsConnected;
            for (float deadline = Time.time + 125f; Time.time < deadline && !Cinematics.Playing && encounter.Current != EncounterController.State.Completed;)
            {
                var enemy = encounter.AmenazaNocturna;
                if (!enemy) { yield return Frames(2); continue; }
                Vector3 offset = Vector3.ProjectOnPlane(enemy.transform.position - Motor.transform.position, Vector3.up);
                if (enemy.SelloExpuesto && enemy.AlAlcanceDelZarpazo(Motor.transform.position))
                {
                    yield return Hold(Vector2.zero,.09f);
                    yield return Press(GamepadButton.West);
                    yield return Wait(.14f);
                }
                else if (enemy.Current == Corteza.State.Windup && enemy.StateTime > enemy.WindupDuration * .33f)
                {
                    yield return Press(GamepadButton.North);
                    yield return Wait(.12f);
                }
                else if (offset.magnitude > .88f) yield return Hold(StickFor(offset),.09f,false,false);
                else yield return Hold(Vector2.zero,.07f);
            }
            Expect(encounter.Current == EncounterController.State.Completed && combat.SwingsConnected > beforeHits,
                $"Se desarman las defensas mediante acciones del mando ({combat.SwingsConnected-beforeHits} zarpazos conectados).");
            if(encounter.Current != EncounterController.State.Completed) yield break;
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
            ExpectGoal("Encuentra una prueba de dónde está la casa.");
            Expect(FindAnyObjectByType<HudView>().Root.Q<Label>("toast").text.Contains(AnchorNetwork.Chosen.Benefit),
                "La confirmación del guardado indica la consecuencia de la elección");
            var toast=FindAnyObjectByType<HudView>().Root.Q<Label>("toast");
            Expect(!notice.worldBound.Overlaps(toast.worldBound), "El guardado y el objetivo ocupan zonas distintas del HUD");
            yield return WaitFor(() => brumo.isActiveAndEnabled && InteractableRegistry.All.Contains(brumo), 10f);
            Expect(brumo.isActiveAndEnabled && brumo.transform.Find("Visual").gameObject.activeInHierarchy &&
                InteractableRegistry.All.Contains(brumo), "Brumo vuelve a ser visible y accesible durante el mismo amanecer");
            yield return Capture("S07-consecuencia");
            yield return Read(FindTarget<InspectionPoint>("marca_explanada"));
            yield return Capture("S07-explanada");
            yield return Read(FindTarget<InspectionPoint>("mapa_de_la_plaza"));
            yield return Near(mora);
            mora.Interact(Interactor);
            yield return Topic("explanada");
            yield return Wait(0.4f);
            Expect(dialogue.Speaker == "Mora" && dialogue.CurrentLine?.text.StartsWith("No recuerdo") == true,
                "Mora contesta antes de consultar su mapa");
            yield return Capture("S07-ayer");
            yield return Press(GamepadButton.South);
            yield return Wait(0.4f);
            yield return Capture("S07-marca");
            for (int i = 0; i < 6 && dialogue.IsRunning && dialogue.CurrentLine?.gesture != "MostrarCinta"; i++)
                yield return Press(GamepadButton.South);
            yield return Wait(.45f);
            Expect(dialogue.Speaker == "Tú" && GameObject.Find("Nudo y cabos de la cinta"),
                "El gato le muestra la cinta a Mora");
            yield return Capture("S07-cinta-mora");
            yield return CloseTalk();
            yield return WaitFor(() => !Cutscene.AnyPlaying && !Cinematics.Playing, 16f);
            Expect(!GameObject.Find("Nudo y cabos de la cinta"), "El gato vuelve a guardar la cinta");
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
