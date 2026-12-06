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
        AnchorSite first;
        AnchorSite second;
        readonly PanelNavigation navigation = new PanelNavigation();
        int frameOpened;
        Vector3 soundOrigin;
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

        public void Open(AnchorSite target, AnchorSite alternativeAtStation = null, Transform station = null)
        {
            if (IsOpen) return;
            first = site = target;
            second = alternativeAtStation;
            soundOrigin = station != null ? station.position : target.transform.position;
            frameOpened = Time.frameCount;
            IsOpen = true;
            returnContext = input.Context;
            input.SetContext(InputContext.Menu);

            confirmKey.text = input.ConfirmGlyph;
            cancelKey.text = input.CancelGlyph;
            panel.RemoveFromClassList(Hidden);
            if (second != null)
            {
                title.text = "¿Adónde envías el fragmento?";
                benefit.text = "Mora firma ambas fichas: «Cruzo la pasarela al molino y guardo el lote en el depósito».";
                other.text = "Una pieza, un lugar. Elige con ↑ o ↓.";
                ShowDestinations();
                return;
            }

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
        }

        void ShowDestinations()
        {
            requirements.Clear();
            AddOption(first, "Pasarela", "Conservas el atajo al molino. Las raíces alcanzan las provisiones del depósito.");
            AddOption(second, "Depósito", "Salvas las provisiones y la cuerda. Vas por el puente de piedra y podrás despejar el atajo al volver.");
            panel.EnableInClassList("choice-panel--blocked", !site.RequirementsMet);
        }

        void AddOption(AnchorSite destination, string heading, string consequence)
        {
            var card = new Label(heading + "\n" + consequence) { pickingMode = PickingMode.Ignore };
            card.AddToClassList("choice");
            card.AddToClassList("anchor-destination");
            card.EnableInClassList("choice--selected", destination == site);
            requirements.Add(card);
        }

        void Update()
        {
            if (!IsOpen || Time.frameCount == frameOpened) return;
            if (second != null)
            {
                int step = navigation.Step(input.Navigate).y;
                AnchorSite highlighted = step < 0 ? first : step > 0 ? second : site;
                if (highlighted != site)
                {
                    site = highlighted;
                    GameAudio.Play(SoundKeys.UiMove);
                    ShowDestinations();
                }
            }
            if (input.CancelPressedThisFrame)
            {
                GameAudio.Play(SoundKeys.UiCancel);
                Close();
            }
            else if (input.ConfirmPressedThisFrame && site.RequirementsMet)
            {
                // La red acepta el soporte: la misma respuesta que en la caja de testigos y el molino (§14.3, §14.4).
                if (site.Activate()) GameAudio.PlayAt(SoundKeys.BellAnswer, soundOrigin);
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
