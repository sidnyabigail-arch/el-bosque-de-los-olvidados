using ElBosque.Audio;
using ElBosque.Player;
using ElBosque.Resonance;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    /// <summary>
    /// Panel de la elección de arraigo (C02.03, §9.6): explica qué se conserva y qué se pierde antes
    /// de confirmar, recuerda que el camino principal sigue abierto y muestra qué componentes faltan.
    /// </summary>
    [RequireComponent(typeof(UIDocument))]
    [DefaultExecutionOrder(200)]
    public class AnchorChoiceView : MonoBehaviour
    {
        const string Hidden = "hidden";

        [SerializeField] PlayerInputReader input;

        VisualElement panel;
        Label title;
        Label benefit;
        Label other;
        VisualElement requirements;
        Label confirmKey;
        Label cancelKey;
        AnchorSite site;
        InputContext returnContext;

        public bool IsOpen { get; private set; }
        public AnchorSite Site => site;

        void OnEnable()
        {
            VisualElement root = GetComponent<UIDocument>().rootVisualElement;
            panel = root.Q("anchorChoice");
            title = root.Q<Label>("anchorTitle");
            benefit = root.Q<Label>("anchorBenefit");
            other = root.Q<Label>("anchorOther");
            requirements = root.Q("anchorRequirements");
            confirmKey = root.Q<Label>("anchorConfirmKey");
            cancelKey = root.Q<Label>("anchorCancelKey");
        }

        public void Open(AnchorSite target)
        {
            if (IsOpen) return;
            site = target;
            IsOpen = true;
            returnContext = input.Context;
            input.SetContext(InputContext.Menu);

            title.text = $"Proteger el {site.Label}";
            benefit.text = $"Si lo proteges: {site.Benefit}";
            AnchorSite alternative = null;
            foreach (AnchorSite candidate in AnchorNetwork.Sites)
            {
                if (candidate != site) alternative = candidate;
            }
            other.text = alternative != null ? $"A cambio, {alternative.LossIfOther}" : "";

            requirements.Clear();
            foreach ((string label, bool met) in site.Requirements())
            {
                var line = new Label($"{(met ? "Listo" : "Falta")} · {label}") { pickingMode = PickingMode.Ignore };
                line.AddToClassList("requirement");
                line.EnableInClassList("requirement--missing", !met);
                requirements.Add(line);
            }
            panel.EnableInClassList("choice-panel--blocked", !site.RequirementsMet);
            confirmKey.text = input.ConfirmGlyph;
            cancelKey.text = input.CancelGlyph;
            panel.RemoveFromClassList(Hidden);
        }

        void Update()
        {
            if (!IsOpen) return;
            if (input.CancelPressedThisFrame)
            {
                GameAudio.Play(SoundKeys.UiCancel);
                Close();
            }
            else if (input.ConfirmPressedThisFrame && site.RequirementsMet)
            {
                // La red acepta el soporte: la misma respuesta que en la caja de testigos y el molino (§14.3, §14.4).
                if (site.Activate()) GameAudio.PlayAt(SoundKeys.BellAnswer, site.transform.position);
                Close();
            }
            else if (input.ConfirmPressedThisFrame) GameAudio.Play(SoundKeys.UiBlocked);
        }

        void Close()
        {
            IsOpen = false;
            panel.AddToClassList(Hidden);
            input.SetContext(returnContext == InputContext.Menu ? InputContext.Exploration : returnContext);
        }
    }
}
