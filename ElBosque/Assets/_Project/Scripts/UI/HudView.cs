using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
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

        public VisualElement Root { get; private set; }

        void OnEnable()
        {
            Root = GetComponent<UIDocument>().rootVisualElement;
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
            dialogue.Changed -= RefreshDialogue;
            input.DeviceChanged -= OnDeviceChanged;
            Inventory.Changed -= ShowInventoryChange;
            Messages.Shown -= ShowToast;
        }

        void LateUpdate()
        {
            UpdatePrompt();
            UpdateInspection();
            UpdateHealth();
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
            bool visible = target != null && !dialogue.IsRunning;
            prompt.EnableInClassList(Hidden, !visible);
            if (!visible) return;

            bool blocked = interactor.CurrentAvailability == Availability.Blocked;
            prompt.EnableInClassList("prompt--blocked", blocked);
            promptKey.text = input.InteractGlyph;
            promptText.text = target.Prompt;
            promptReason.text = interactor.BlockedReason;
            promptReason.EnableInClassList(Hidden, !blocked);

            bool showHold = target.HoldSeconds > 0f && !blocked;
            promptHold.EnableInClassList(Hidden, !showHold);
            if (showHold) promptHoldFill.style.width = Length.Percent(interactor.HoldProgress * 100f);

            // Posición dinámica: el indicador flota sobre el objeto, no sobre el gato.
            Vector3 world = target.InteractionPoint + Vector3.up * promptHeight;
            Vector2 position = RuntimePanelUtils.CameraTransformWorldToPanel(prompt.panel, world, worldCamera);
            prompt.style.left = position.x;
            prompt.style.top = position.y;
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
            TutorialHint active = dialogue.IsRunning || director.ActiveInspection != null ? null : TutorialHint.At(interactor.transform.position + Vector3.up * 0.4f);
            hint.EnableInClassList(Hidden, active == null);
            if (active == null) return;
            hintText.text = active.Text;
            hintKey.text = active.Kind == TutorialHint.Action.Attack ? input.AttackGlyph
                : active.Kind == TutorialHint.Action.Dodge ? input.DodgeGlyph
                : active.Kind == TutorialHint.Action.Resonate ? input.ResonateGlyph
                : active.Kind == TutorialHint.Action.Run ? input.RunGlyph
                : active.Kind == TutorialHint.Action.Notebook ? input.NotebookGlyph
                : input.InteractGlyph;
        }

        void UpdateInspection()
        {
            InspectionPoint active = director.ActiveInspection;
            if (active == shownInspection) return;
            shownInspection = active;
            inspectionPanel.EnableInClassList(Hidden, active == null);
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
            toastUntil = Time.time + toastSeconds;
        }
    }
}
