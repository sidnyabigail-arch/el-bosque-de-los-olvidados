#if BOSQUE_PRUEBAS_PLAZA
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.DevTools
{
    public sealed class PlazaTestStation : PersistentInteractable
    {
        int destination;
        int openedFrame;
        CatMotor cat;
        PlayerInputReader input;
        VisualElement panel;
        Button travelButton;
        Button cancelButton;
        Button[] moments;
        Label hint;
        int selected;
        bool navigationArmed;
        readonly PanelNavigation navigation = new PanelNavigation();
        public bool IsOpen => panel != null;
        bool Returning => destination < 0;
        string Title => Returning ? "Plaza de Valdara" : PlazaTestRoutes.Title(destination);
        public override string Prompt => "TP de pruebas · " + (Returning ? "Volver a la plaza" : Title);
        public override Vector3 InteractionPoint => transform.position + Vector3.up * .43f;

        internal void Configure(int index)
        {
            destination = index;
            SetRuntimeId(index < 0 ? "pruebas.plaza.volver" : "pruebas.plaza." + (index + 1));
        }

        public override Availability GetAvailability(Interactor interactor, out string reason)
        {
            reason = null;
            return IsOpen ? Availability.Hidden : Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            var hud = FindAnyObjectByType<HudView>();
            if (IsOpen || !hud || hud.Root == null) return null;
            input = interactor.GetComponent<PlayerInputReader>();
            cat = interactor.GetComponent<CatMotor>();
            if (!input || !cat || input.Context != InputContext.Exploration) return null;
            openedFrame = Time.frameCount;
            cat.Lock(this);
            input.SetContext(InputContext.Menu);
            panel = new VisualElement { name = "plaza-test-confirmacion" };
            panel.style.position = Position.Absolute;
            panel.style.left = panel.style.right = panel.style.top = panel.style.bottom = 0;
            panel.style.backgroundColor = new Color(.025f, .05f, .06f, .82f);
            panel.style.alignItems = Align.Center;
            panel.style.justifyContent = Justify.Center;
            hud.Root.Add(panel);
            var card = new VisualElement();
            panel.Add(card);
            card.style.width = Length.Percent(85);
            card.style.maxWidth = 740;
            card.style.paddingLeft = card.style.paddingRight = 28;
            card.style.paddingTop = card.style.paddingBottom = 22;
            card.style.backgroundColor = new Color(.09f, .15f, .16f);
            var title = new Label(Title) { name = "plaza-test-titulo" };
            title.style.fontSize = 32;
            title.style.color = new Color(1f, .87f, .6f);
            card.Add(title);
            if (!Returning)
            {
                var heading = new Label("Cómo llegar en la historia");
                heading.style.fontSize = 22;
                heading.style.color = new Color(1f, .87f, .6f);
                heading.style.marginTop = 12;
                card.Add(heading);
            }
            var detail = new Label(Returning ? "Termina la visita y vuelve a los puestos de viaje." : PlazaTestRoutes.Description(destination));
            detail.style.whiteSpace = WhiteSpace.Normal;
            detail.style.fontSize = 22;
            detail.style.color = Color.white;
            detail.style.marginBottom = 16;
            card.Add(detail);
            if (!Returning)
            {
                selected = 0;
                navigationArmed = false;
                var choose = new Label("Qué quieres probar");
                choose.style.fontSize = 24;
                choose.style.color = new Color(1f, .87f, .6f);
                card.Add(choose);
                moments = new Button[PlazaTestRoutes.MomentCount(destination)];
                for (int i = 0; i < moments.Length; i++)
                {
                    int option = i;
                    var button = new Button(() => SelectMoment(option)) { focusable = false };
                    button.name = "plaza-test-momento-" + i;
                    button.style.fontSize = 22;
                    button.style.minHeight = 38;
                    button.style.unityTextAlign = TextAnchor.MiddleLeft;
                    button.style.paddingLeft = 16;
                    moments[i] = button;
                    card.Add(button);
                }
                hint = new Label { name = "plaza-test-accion" };
                hint.style.whiteSpace = WhiteSpace.Normal;
                hint.style.fontSize = 21;
                hint.style.color = Color.white;
                hint.style.marginTop = hint.style.marginBottom = 8;
                card.Add(hint);
                SelectMoment(0);
            }
            travelButton = AddButton(card, true);
            cancelButton = AddButton(card, false);
            UpdateGlyphs(input.LastDevice);
            input.DeviceChanged += UpdateGlyphs;
            return null;
        }

        void SelectMoment(int index)
        {
            selected = index;
            for (int i = 0; i < moments.Length; i++)
            {
                bool active = i == index;
                moments[i].text = (active ? "›  " : "    ") + PlazaTestRoutes.Action(destination, i);
                moments[i].style.color = active ? new Color(1f, .87f, .6f) : Color.white;
                moments[i].style.backgroundColor = active ? new Color(.18f, .32f, .32f) : new Color(.1f, .18f, .19f);
            }
            hint.text = PlazaTestRoutes.Hint(destination, index);
        }

        void UpdateGlyphs(InputDeviceKind device)
        {
            travelButton.text = input.ConfirmGlyph + "   " + (Returning ? "Volver a la plaza" : "Empezar prueba");
            cancelButton.text = input.CancelGlyph + "   Cancelar";
        }

        Button AddButton(VisualElement card, bool accept)
        {
            var button = new Button(() => Choose(accept)) { focusable = false };
            button.style.fontSize = 22;
            button.style.minHeight = 42;
            card.Add(button);
            return button;
        }

        void Update()
        {
            if (!IsOpen || Time.frameCount == openedFrame) return;
            if (moments != null)
            {
                var raw = input.Navigate;
                if (!navigationArmed) navigationArmed = raw.sqrMagnitude < .25f;
                if (navigationArmed)
                {
                    Vector2Int step = navigation.Step(raw);
                    int delta = step.y != 0 ? step.y : step.x;
                    if (delta != 0) SelectMoment((selected + delta + moments.Length) % moments.Length);
                }
            }
            if (input.CancelPressedThisFrame) Choose(false);
            else if (input.ConfirmPressedThisFrame) Choose(true);
        }

        void Choose(bool accept)
        {
            if (!IsOpen || Time.frameCount == openedFrame) return;
            Close();
            if (!accept) return;
            if (Returning) PlazaTestRoutes.ReturnToPlaza();
            else PlazaTestRoutes.Travel(destination, selected);
        }

        void Close()
        {
            if (!IsOpen) return;
            if (input) input.DeviceChanged -= UpdateGlyphs;
            travelButton = cancelButton = null;
            moments = null;
            hint = null;
            panel.RemoveFromHierarchy();
            panel = null;
            if (cat) cat.Unlock(this);
            if (input && input.Context == InputContext.Menu) input.SetContext(InputContext.Exploration);
        }

        protected override void OnDisable()
        {
            Close();
            base.OnDisable();
        }
    }
}
#endif
