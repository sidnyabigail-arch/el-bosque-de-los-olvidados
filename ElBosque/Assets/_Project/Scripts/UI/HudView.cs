using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.Resonance;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    /// <summary>
    /// Interfaz mínima del prototipo (HUD.uxml): indicador de interacción sobre el objeto con el
    /// glifo del dispositivo en uso (§10.1, §10.4), progreso al mantener, motivo de bloqueo,
    /// avisos de inventario, caja de diálogo con preguntas, texto legible de las inspecciones
    /// (§11.9) y el fundido de las transiciones reducidas (§11.10).
    /// </summary>
    [RequireComponent(typeof(UIDocument))]
    // Después del director de cámaras: el indicador se coloca con la cámara de este mismo fotograma.
    [DefaultExecutionOrder(200)]
    public class HudView : MonoBehaviour
    {
        const string Hidden = "hidden";

        [SerializeField] Interactor interactor;
        [SerializeField] PlayerInputReader input;
        [SerializeField] DialogueRunner dialogue;
        [SerializeField] CameraDirector director;
        [SerializeField] Health playerHealth;
        [SerializeField] ResonancePulse pulse;
        [SerializeField] Camera worldCamera;
        [Tooltip("Altura sobre el punto de interacción a la que flota el indicador.")]
        [SerializeField] float promptHeight = 0.35f;
        [SerializeField] float toastSeconds = 1.8f;

        VisualElement prompt;
        VisualElement promptHold;
        VisualElement promptHoldFill;
        Label promptKey;
        Label promptText;
        Label promptReason;
        Label toast;
        VisualElement dialogueBox;
        Label speaker;
        Label lineText;
        VisualElement choices;
        Label confirmKey;
        Label confirmHint;
        VisualElement cancelGroup;
        Label cancelKey;
        VisualElement inspectionPanel;
        Label inspectionTitle;
        Label inspectionBody;
        Label inspectionCancelKey;
        Label bookControls;
        VisualElement fade;
        VisualElement health;
        VisualElement hint;
        Label hintKey;
        Label hintText;
        int shownHealth = -1;
        VisualElement resonance;
        VisualElement resonanceFill;
        Label resonanceKey;
        InspectionPoint shownInspection;
        float toastUntil;
        float promptVisibleAfter;
        ObjectiveNotice objective;
        EncounterController defensaNocturna, defensaDelCanal, defensaDelMojon;
        Health raizDePractica;
        MuescasDeSujecion[] muescas;

        public VisualElement Root { get; private set; }

        void OnEnable()
        {
            Root = GetComponent<UIDocument>().rootVisualElement;
            foreach (var encuentro in FindObjectsByType<EncounterController>(FindObjectsInactive.Include))
            {
                if (encuentro.gameObject.scene != gameObject.scene) continue;
                if (encuentro.EsDefensaNocturna) defensaNocturna = encuentro;
                else if (encuentro.PersistentId == "valdara.molino.defensa") defensaDelCanal = encuentro;
                else if (encuentro.PersistentId == ValdaraGuide.ClaroDelMojon)
                {
                    defensaDelMojon = encuentro;
                    var raiz = encuentro.transform.parent.GetComponentInChildren<Breakable>(true);
                    if (raiz) raizDePractica = raiz.GetComponent<Health>();
                }
            }
            if (gameObject.scene.name == "Valdara" || gameObject.scene.name == GardenPassage.Garden || gameObject.scene.name == "PantanoOlvido" || gameObject.scene.name == "AldeaSumergida")
                objective = new ObjectiveNotice(Root.Q("hud"), interactor.transform, worldCamera);
            prompt = Root.Q("prompt");
            promptHold = Root.Q("promptHold");
            promptHoldFill = Root.Q("promptHoldFill");
            promptKey = Root.Q<Label>("promptKey");
            promptText = Root.Q<Label>("promptText");
            promptReason = Root.Q<Label>("promptReason");
            toast = Root.Q<Label>("toast");
            dialogueBox = Root.Q("dialogue");
            speaker = Root.Q<Label>("dialogueSpeaker");
            lineText = Root.Q<Label>("dialogueText");
            choices = Root.Q("dialogueChoices");
            confirmKey = Root.Q<Label>("dialogueConfirmKey");
            confirmHint = Root.Q<Label>("dialogueConfirmHint");
            cancelGroup = Root.Q("dialogueCancel");
            cancelKey = Root.Q<Label>("dialogueCancelKey");
            inspectionPanel = Root.Q("inspection");
            inspectionTitle = Root.Q<Label>("inspectionTitle");
            inspectionBody = Root.Q<Label>("inspectionBody");
            inspectionCancelKey = Root.Q<Label>("inspectionCancelKey");
            bookControls = Root.Q<Label>("bookControls");
            fade = Root.Q("fade");
            health = Root.Q("health");
            hint = Root.Q("hint");
            hintKey = Root.Q<Label>("hintKey");
            hintText = Root.Q<Label>("hintText");
            health.Clear();
            for (int i = 0; i < playerHealth.Max; i++)
            {
                var pip = new VisualElement { pickingMode = PickingMode.Ignore };
                pip.AddToClassList("pip");
                health.Add(pip);
            }
            shownHealth = -1;
            resonance = Root.Q("resonance");
            resonanceFill = Root.Q("resonanceFill");
            resonanceKey = Root.Q<Label>("resonanceKey");
            Messages.Shown += ShowToast;

            dialogue.Changed += RefreshDialogue;
            input.DeviceChanged += OnDeviceChanged;
            Inventory.Changed += ShowInventoryChange;
            RefreshDialogue();
        }

        void OnDisable()
        {
            if (muescas != null)
            {
                foreach (var marca in muescas) marca.RemoveFromHierarchy();
                muescas = null;
            }
            objective?.RemoveFromHierarchy();
            objective = null;
            dialogue.Changed -= RefreshDialogue;
            input.DeviceChanged -= OnDeviceChanged;
            Inventory.Changed -= ShowInventoryChange;
            Messages.Shown -= ShowToast;
        }

        void LateUpdate()
        {
            objective?.Tick(input.IsGameplay && !Cinematics.Playing, director);
            UpdatePrompt();
            UpdateInspection();
            UpdateHealth();
            UpdateSujeciones();
            UpdateHint();
            UpdateResonance();
            fade.style.opacity = director.FadeAlpha;
            if (toastUntil > 0f && Time.time >= toastUntil)
            {
                toast.AddToClassList(Hidden);
                toastUntil = 0f;
            }
        }

        void UpdatePrompt()
        {
            IInteractable target = interactor.Current;
            // Al salir de una charla otro plano puede tomar la cámara tras una breve transición.
            if (Cutscene.AnyPlaying) promptVisibleAfter = Time.unscaledTime + .25f;
            bool visible = target != null && input.IsGameplay && !dialogue.IsRunning && Time.unscaledTime >= promptVisibleAfter;
            prompt.EnableInClassList(Hidden, !visible);
            if (!visible) return;

            bool blocked = interactor.CurrentAvailability == Availability.Blocked;
            prompt.EnableInClassList("prompt--blocked", blocked);
            promptKey.text = input.InteractGlyph;
            promptText.text = target.Prompt;
            bool showHold = target.HoldSeconds > 0f && !blocked;
            promptReason.text = showHold ? "Mantén pulsado hasta llenar la barra." : interactor.BlockedReason;
            promptReason.EnableInClassList(Hidden, !blocked && !showHold);
            promptHold.EnableInClassList(Hidden, !showHold);
            if (showHold) promptHoldFill.style.width = Length.Percent(interactor.HoldProgress * 100f);

            // Posición dinámica: el indicador flota sobre el objeto, no sobre el gato.
            Vector3 world = target.InteractionPoint + Vector3.up * promptHeight;
            Vector2 position = RuntimePanelUtils.CameraTransformWorldToPanel(prompt.panel, world, worldCamera);
            if (target is GardenFountainLoop && director.Target == CameraDirector.Mode.Iso)
            {
                // Deja a la vista el brocal, las flores y la losa mientras el jugador observa el ciclo.
                var area = Root.contentRect;
                position = new Vector2(area.width * .74f, area.height * .81f);
            }
            prompt.style.left = position.x;
            prompt.style.top = position.y;
        }

        void UpdateSujeciones()
        {
            if (!defensaNocturna || defensaNocturna.PersistentId != "valdara.encuentro_noche") return;
            bool visible = defensaNocturna.Current == EncounterController.State.Active && input.IsGameplay
                && !director.CinematicActive && director.FadeAlpha <= .05f;
            if (muescas == null)
            {
                if (!visible) return;
                var defensas = defensaNocturna.Defensas;
                var hud = Root.Q("hud");
                muescas = new MuescasDeSujecion[defensas.Count];
                for (int i = 0; i < defensas.Count; i++)
                {
                    muescas[i] = new MuescasDeSujecion(defensas[i], i + 1);
                    hud.Insert(0, muescas[i]);
                }
            }
            foreach (var marca in muescas) marca.Situar(worldCamera, visible);
        }

        void UpdateHealth()
        {
            health.EnableInClassList(Hidden, !director.CombatActive && playerHealth.Current == playerHealth.Max);
            if (playerHealth.Current == shownHealth) return;
            shownHealth = playerHealth.Current;
            for (int i = 0; i < health.childCount; i++) health[i].EnableInClassList("pip--empty", i >= shownHealth);
        }

        void UpdateResonance()
        {
            // Solo en exploración o combate: en paneles, diálogos e inspecciones no se puede usar.
            resonance.EnableInClassList(Hidden, !input.IsGameplay || director.Target != CameraDirector.Mode.Iso);
            resonanceKey.text = input.ResonateGlyph;
            float ready = 1f - pulse.CooldownRemaining / pulse.Cooldown;
            resonanceFill.style.width = Length.Percent(ready * 100f);
        }

        void UpdateHint()
        {
            if (Cinematics.Playing)
            {
                // Al final de una secuencia que ya no se puede omitir no se ofrece «Omitir».
                hint.EnableInClassList(Hidden, Cinematics.SkipUnavailable);
                hintText.text = "Omitir";
                hintKey.text = input.ConfirmGlyph;
                return;
            }
            if (MostrarAyudaDelMojon()) return;
            bool enElCanal = defensaDelCanal && defensaDelCanal.Current == EncounterController.State.Active;
            Corteza atacante = enElCanal && defensaDelCanal.Defensas.Count == 1 ? defensaDelCanal.Defensas[0]
                : defensaNocturna ? defensaNocturna.AmenazaNocturna : null;
            if (input.Context == InputContext.Combat && atacante && !atacante.IsDisarmed)
            {
                bool aviso = atacante.Current == Corteza.State.Windup;
                bool expuesta = atacante.SelloExpuesto;
                bool enAlcance = atacante.AlAlcanceDelZarpazo(interactor.transform.position);
                if (atacante.MuestraPrimeraReplica)
                {
                    hint.RemoveFromClassList(Hidden);
                    hintKey.text = input.AttackGlyph;
                    hintText.text = "Golpea el sello desde el arco";
                    return;
                }
                if (enElCanal && (atacante.Current == Corteza.State.Approach || expuesta && !enAlcance))
                {
                    hint.RemoveFromClassList(Hidden);
                    hintKey.text = input.LastDevice == InputDeviceKind.Gamepad ? "L" : "WASD";
                    hintText.text = expuesta ? "Acércate para golpear el sello" : "Acércate y espera el brillo del sello";
                    return;
                }
                if (!enElCanal && defensaNocturna.PersistentId == "valdara.encuentro_noche" &&
                    ((expuesta && !enAlcance) || atacante.Current == Corteza.State.Approach))
                {
                    hint.RemoveFromClassList(Hidden);
                    hintKey.text = input.LastDevice == InputDeviceKind.Gamepad ? "L" : "WASD";
                    hintText.text = expuesta ? "Entra en el arco junto al sello" : enAlcance ? "Rodéala hasta que se abra el sello" : "Acércate a la Corteza del rombo";
                    return;
                }
                if (aviso || expuesta)
                {
                    bool puedeInterrumpir = aviso && pulse.CooldownRemaining <= 0f
                        && atacante.ResonanceDistance(pulse.transform.position + Vector3.up * .5f) <= pulse.Radius;
                    hint.RemoveFromClassList(Hidden);
                    hintKey.text = expuesta ? input.AttackGlyph : puedeInterrumpir ? input.ResonateGlyph : input.DodgeGlyph;
                    hintText.text = expuesta ? "Golpea el sello expuesto" : puedeInterrumpir ? "Interrumpe el sello" : "Esquiva las grietas";
                    return;
                }
            }
            TutorialHint active = dialogue.IsRunning || director.ActiveInspection != null ? null : TutorialHint.At(interactor.transform.position + Vector3.up * 0.4f);
            bool practicaDelMojon = active && defensaDelMojon && active.Kind == TutorialHint.Action.Attack
                && active.transform.parent == defensaDelMojon.transform.parent;
            if (practicaDelMojon && (defensaDelMojon.Current == EncounterController.State.Completed
                || (raizDePractica && !raizDePractica.IsAlive))) active = null;
            hint.EnableInClassList(Hidden, active == null);
            if (active == null) return;
            hintText.text = practicaDelMojon ? "Practica con la raíz junto al camino" : active.Text;
            hintKey.text = active.Kind == TutorialHint.Action.Attack ? input.AttackGlyph
                : active.Kind == TutorialHint.Action.Dodge ? input.DodgeGlyph
                : active.Kind == TutorialHint.Action.Resonate ? input.ResonateGlyph
                : active.Kind == TutorialHint.Action.Run ? input.RunGlyph
                : active.Kind == TutorialHint.Action.Notebook ? input.NotebookGlyph
                : input.InteractGlyph;
        }

        bool MostrarAyudaDelMojon()
        {
            if (!defensaDelMojon) return false;
            var estado = defensaDelMojon.Current;
            if (estado == EncounterController.State.Idle || estado == EncounterController.State.Completed) return false;

            // La indicación del combate tiene prioridad sobre los volúmenes de práctica y esquiva.
            if (estado != EncounterController.State.Active || input.Context != InputContext.Combat
                || !playerHealth.IsAlive || defensaDelMojon.Defensas.Count != 1)
            {
                hint.AddToClassList(Hidden);
                return true;
            }
            var corteza = defensaDelMojon.Defensas[0];
            if (!corteza || corteza.Emerging || !corteza.Health.IsAlive)
            {
                hint.AddToClassList(Hidden);
                return true;
            }
            hint.RemoveFromClassList(Hidden);
            if (corteza.Current == Corteza.State.Windup || corteza.Current == Corteza.State.Strike)
            {
                hintKey.text = input.DodgeGlyph;
                hintText.text = "Esquiva las raíces del suelo";
            }
            else if ((corteza.Current != Corteza.State.Approach && !corteza.SelloExpuesto)
                || corteza.Health.ProtectionRemaining > 0f)
            {
                hint.AddToClassList(Hidden);
            }
            else if (corteza.AlAlcanceDelZarpazo(interactor.transform.position))
            {
                hintKey.text = input.AttackGlyph;
                hintText.text = "Golpea a la Corteza";
            }
            else
            {
                hintKey.text = input.LastDevice == InputDeviceKind.Gamepad ? "L" : "WASD";
                hintText.text = "Acércate a la Corteza";
            }
            return true;
        }

        void UpdateInspection()
        {
            InspectionPoint active = director.ActiveInspection;
            BookReading book = director.Reading;
            var witness = active as WitnessInspection;
            bool onObject = book || witness;
            bookControls.EnableInClassList(Hidden, !onObject || input.IsPaused);
            if (onObject && !input.IsPaused) bookControls.text = witness ? witness.Controls(input) : book.Controls(input);
            if (active == shownInspection) return;
            shownInspection = active;
            toast.style.visibility = onObject ? new StyleEnum<Visibility>(Visibility.Hidden) : StyleKeyword.Null;
            inspectionPanel.EnableInClassList(Hidden, active == null || onObject);
            if (active == null) return;
            inspectionTitle.text = active.Title;
            inspectionBody.text = active.Body;
            inspectionCancelKey.text = input.CancelGlyph;
        }

        void RefreshDialogue()
        {
            bool running = dialogue.IsRunning;
            dialogueBox.EnableInClassList(Hidden, !running);
            if (!running) return;

            choices.Clear();
            confirmKey.text = input.ConfirmGlyph;
            cancelKey.text = input.CancelGlyph;
            cancelGroup.EnableInClassList(Hidden, !dialogue.CanLeave);

            if (dialogue.ShowingChoices)
            {
                speaker.AddToClassList(Hidden);
                lineText.AddToClassList(Hidden);
                confirmHint.text = "Elegir";
                for (int i = 0; i < dialogue.Choices.Count; i++)
                {
                    DialogueChoice choice = dialogue.Choices[i];
                    var label = new Label(choice.text) { pickingMode = PickingMode.Ignore };
                    label.AddToClassList("choice");
                    label.EnableInClassList("choice--seen", dialogue.IsSeen(choice));
                    label.EnableInClassList("choice--selected", i == dialogue.Selected);
                    choices.Add(label);
                }
            }
            else
            {
                speaker.RemoveFromClassList(Hidden);
                lineText.RemoveFromClassList(Hidden);
                speaker.text = dialogue.Speaker;
                lineText.text = dialogue.CurrentLine.text;
                confirmHint.text = "Continuar";
            }
        }

        void OnDeviceChanged(InputDeviceKind kind) => RefreshDialogue();

        void ShowInventoryChange(ItemDefinition item, int delta)
        {
            ShowToast(delta > 0
                ? $"+{item.Describe(delta)}  ·  tienes {Inventory.Count(item)}"
                : $"−{item.Describe(-delta)}");
        }

        void ShowToast(string message)
        {
            toast.text = message;
            toast.RemoveFromClassList(Hidden);
            // En el Jardín, las indicaciones del circuito y de la campanilla deben poder leerse de pie.
            float duration = toastSeconds;
            if (gameObject.scene.name == ElBosque.Interaction.GardenPassage.Garden)
                duration = Mathf.Max(duration, Mathf.Clamp(.65f + message.Length / 17f, 2.2f, 12f));
            toastUntil = Time.time + duration;
        }
    }
}
