using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    [RequireComponent(typeof(UIDocument))]
    [DefaultExecutionOrder(200)]
    public class NotebookView : MonoBehaviour
    {
        const string Hidden = "hidden";
        const int TravelSketchTab = 3;
        [SerializeField] PlayerInputReader input;
        [SerializeField] CameraDirector director;
        [SerializeField] DialogueRunner dialogue;

        VisualElement panel, list, source, seal, enlargedPanel;
        VisualElement[] tabs;
        ScrollView indexScroll, readingScroll;
        Image illustration, enlargedIllustration;
        Texture2D travelSketch;
        Label title, text, meta, category, indexTitle, folio, controls, closeKey, enlargeHint, readMore, zoomHelp;
        VisualElement newEvidence, newPlaces, padKey;
        readonly PanelNavigation navigation = new PanelNavigation();
        InputContext returnContext;
        int tab, selected, hintLevel;
        int indexTab = -1;
        bool reading;
        IVisualElementScheduledItem pendingFold;

        public bool IsOpen { get; private set; }
        public int Tab => tab;
        internal bool HasTravelSketch => travelSketch != null;
        internal bool HasSeenTravelSketch { get; private set; }
        internal bool OpenToTravelSketch { get; set; }
        public string OpenPlaceName => IsOpen && tab == 2 && selected >= 0 && selected < Notebook.Places.Count
            ? Notebook.Places[selected].Name : null;
        bool CanConsultGardenHint => tab == 0 && gameObject.scene.name == GardenPassage.Garden && GardenFawnInvestigation.Investigating;
        bool Zoomed => !enlargedPanel.ClassListContains(Hidden);
        bool CanOpen => !director.CombatActive && director.IsCameraSafe && !dialogue.IsRunning;
        bool HasOverflow => readingScroll.verticalScroller.highValue > 2;
        bool HasImage => illustration.image != null;
        int ItemCount => tab == 1 ? Notebook.Entries.Count : tab == 2 ? Notebook.Places.Count : 0;

        void OnEnable()
        {
            panel = GetComponent<UIDocument>().rootVisualElement.Q("notebook");
            travelSketch = gameObject.scene.name == "Sandbox" ? null : Resources.Load<Texture2D>("MapaDeViaje");
            var mapTab = panel.Q("sectionTravelSketch");
            mapTab.EnableInClassList(Hidden, !HasTravelSketch);
            tabs = HasTravelSketch
                ? new[] { panel.Q("sectionObjective"), panel.Q("sectionEvidence"), panel.Q("sectionPlaces"), mapTab }
                : new[] { panel.Q("sectionObjective"), panel.Q("sectionEvidence"), panel.Q("sectionPlaces") };
            list = panel.Q("notebookList");
            indexScroll = panel.Q<ScrollView>("notebookIndexScroll");
            readingScroll = panel.Q<ScrollView>("notebookReading");
            title = panel.Q<Label>("notebookTitle");
            text = panel.Q<Label>("notebookText");
            meta = panel.Q<Label>("notebookMeta");
            category = panel.Q<Label>("notebookCategory");
            indexTitle = panel.Q<Label>("notebookIndexTitle");
            folio = panel.Q<Label>("notebookFolio");
            controls = panel.Q<Label>("notebookControls");
            controls.enableRichText = true;
            closeKey = panel.Q<Label>("notebookCloseKey");
            padKey = panel.Q("notebookPadKey");
            readMore = panel.Q<Label>("notebookReadMore");
            enlargeHint = panel.Q<Label>("notebookEnlargeHint");
            source = panel.Q("notebookSource");
            seal = panel.Q("notebookSeal");
            illustration = panel.Q<Image>("notebookIllustration");
            enlargedPanel = panel.Q("notebookZoom");
            enlargedIllustration = panel.Q<Image>("notebookZoomImage");
            zoomHelp = panel.Q<Label>("zoomHelp");
            newEvidence = panel.Q("newEvidence");
            newPlaces = panel.Q("newPlaces");
            illustration.scaleMode = enlargedIllustration.scaleMode = ScaleMode.ScaleToFit;
            panel.RegisterCallback<ClickEvent>(OnClick);
            readingScroll.contentContainer.RegisterCallback<GeometryChangedEvent>(OnLayout);
            readingScroll.contentViewport.RegisterCallback<GeometryChangedEvent>(OnLayout);
            seal.generateVisualContent += DrawSeal;
            Notebook.Changed += Refresh;
            input.DeviceChanged += OnDeviceChanged;
        }

        void OnDisable()
        {
            Notebook.Changed -= Refresh;
            input.DeviceChanged -= OnDeviceChanged;
            panel.UnregisterCallback<ClickEvent>(OnClick);
            readingScroll.contentContainer.UnregisterCallback<GeometryChangedEvent>(OnLayout);
            readingScroll.contentViewport.UnregisterCallback<GeometryChangedEvent>(OnLayout);
            seal.generateVisualContent -= DrawSeal;
            pendingFold?.Pause();
            if (IsOpen) Close();
            pendingFold?.Pause();
            panel.AddToClassList(Hidden);
        }

        void OnLayout(GeometryChangedEvent evt)
        {
            if (IsOpen) panel.schedule.Execute(UpdateControls);
        }

        void Update()
        {
            if (!IsOpen)
            {
                if (input.NotebookPressedThisFrame && CanOpen) Open();
                return;
            }
            if (input.NotebookPressedThisFrame) { Close(); return; }
            if (input.CancelPressedThisFrame)
            {
                if (Zoomed) SetIllustrationZoom(false);
                else if (reading) SetReading(false);
                else Close();
                return;
            }
            if (Zoomed)
            {
                if (input.ConfirmPressedThisFrame) SetIllustrationZoom(false);
                return;
            }
            if (input.ConfirmPressedThisFrame)
            {
                if (CanConsultGardenHint && hintLevel < 2) ConsultHint();
                else if (tab == TravelSketchTab && HasImage) SetIllustrationZoom(true);
                else if (HasOverflow && !reading) SetReading(true);
                else if (HasImage) SetIllustrationZoom(true);
                else if (tab == 0 && Notebook.Entries.Count > 0 && !reading) OpenLastEvidence();
                return;
            }
            Vector2Int step = navigation.Step(input.Navigate);
            if (step == Vector2Int.zero) return;
            if (reading)
            {
                readingScroll.scrollOffset += Vector2.up * (step.y * readingScroll.contentViewport.layout.height * .65f);
                return;
            }
            if (step.x != 0) SelectTab((tab + step.x + tabs.Length) % tabs.Length);
            else if (ItemCount > 1) SelectEntry((selected + step.y + ItemCount) % ItemCount);
        }

        void OnClick(ClickEvent evt)
        {
            if (!IsOpen || evt.button != 0) return;
            for (var target = evt.target as VisualElement; target != null && target != panel; target = target.parent)
            {
                if (Zoomed) { if (target == zoomHelp || target == enlargedIllustration) { SetIllustrationZoom(false); return; } continue; }
                if (target.name == "notebookClose") { Close(); return; }
                if (target == readMore) { SetReading(!reading); return; }
                if (target == meta && CanConsultGardenHint) { ConsultHint(); return; }
                if ((target == enlargeHint || target == illustration) && HasImage) { SetIllustrationZoom(true); return; }
                if (target.name == "lastEvidence") { OpenLastEvidence(); return; }
                if (target.parent == list && target.userData is int index) { SelectEntry(index); return; }
                int section = System.Array.IndexOf(tabs, target);
                if (section >= 0) { SelectTab(section); return; }
            }
        }

        void Open()
        {
            IsOpen = true;
            hintLevel = 0;
            returnContext = input.Context;
            input.SetContext(InputContext.Menu);
            pendingFold?.Pause();
            panel.RemoveFromClassList(Hidden);
            bool still = ElBosque.Vfx.Vfx.ReducedMotion;
            panel.EnableInClassList("folio-still", still);
            panel.EnableInClassList("folio-fold", !still);
            if (!still) pendingFold = panel.schedule.Execute(() => panel.RemoveFromClassList("folio-fold")).StartingIn(16);
            GameAudio.Play(SoundKeys.NotebookOpen);
            if (OpenToTravelSketch && HasTravelSketch && tab != TravelSketchTab) SelectTab(TravelSketchTab);
            else Refresh();
        }

        void Close()
        {
            SetIllustrationZoom(false);
            reading = false;
            IsOpen = false;
            input.SetContext(returnContext == InputContext.Menu ? InputContext.Exploration : returnContext);
            pendingFold?.Pause();
            if (!isActiveAndEnabled || ElBosque.Vfx.Vfx.ReducedMotion) panel.AddToClassList(Hidden);
            else
            {
                panel.AddToClassList("folio-fold");
                pendingFold = panel.schedule.Execute(() => panel.AddToClassList(Hidden)).StartingIn(95);
            }
            GameAudio.Play(SoundKeys.NotebookClose);
        }

        void SelectTab(int section)
        {
            if (section == tab) return;
            tab = section;
            selected = hintLevel = 0;
            reading = false;
            readingScroll.scrollOffset = indexScroll.scrollOffset = Vector2.zero;
            GameAudio.Play(SoundKeys.NotebookPage);
            Refresh();
        }

        void SelectEntry(int index)
        {
            selected = index;
            reading = false;
            readingScroll.scrollOffset = Vector2.zero;
            GameAudio.Play(SoundKeys.UiMove);
            Refresh();
        }

        void OpenLastEvidence()
        {
            if (Notebook.Entries.Count == 0) return;
            tab = 1;
            SelectEntry(Notebook.Entries.Count - 1);
        }

        void SetReading(bool value)
        {
            reading = value;
            if (!value) readingScroll.scrollOffset = Vector2.zero;
            UpdateControls();
        }

        void SetIllustrationZoom(bool open)
        {
            enlargedIllustration.image = open ? illustration.image : null;
            enlargedPanel.EnableInClassList(Hidden, !open);
            panel.EnableInClassList("notebook--zoom", open);
            UpdateControls();
        }

        void ConsultHint()
        {
            hintLevel = Mathf.Min(2, hintLevel + 1);
            Refresh();
        }

        void OnDeviceChanged(InputDeviceKind device)
        {
            if (!IsOpen) return;
            if (CanConsultGardenHint) ShowObjectiveHint();
            UpdateControls();
        }

        void ShowObjectiveHint()
        {
            if (hintLevel == 0) meta.text = input.ConfirmGlyph + " · Consultar una pista";
            else if (hintLevel == 1) meta.text = "Observa lo que se repite junto al agua. ¿Qué ocurre si cambias algo?\n" + input.ConfirmGlyph + " · Precisar la pista";
            else meta.text = GardenFawnInvestigation.NextHint;
        }

        void Refresh()
        {
            if (!IsOpen) return;
            for (int i = 0; i < tabs.Length; i++) tabs[i].EnableInClassList("folio-tab--active", i == tab);
            panel.EnableInClassList("notebook--sketch", tab == TravelSketchTab);
            selected = Mathf.Clamp(selected, 0, Mathf.Max(0, ItemCount - 1));
            if (tab != indexTab || (tab != 0 && ItemCount != list.childCount))
            {
                list.Clear();
                indexTab = tab;
            }
            indexTitle.text = tab == 0 ? "Última prueba" : tab == 1 ? "Índice de pruebas" : "Índice de lugares";
            category.EnableInClassList(Hidden, tab == 0 || tab == TravelSketchTab);
            category.text = tab == 0 ? "Objetivo" : tab == 1 ? "Prueba reunida" : "Lugar anotado";
            illustration.image = null;
            meta.text = "";
            if (tab == 0)
            {
                AddLatest();
                title.text = CanConsultGardenHint ? "La niña de la fuente" : "Objetivo actual";
                text.text = string.IsNullOrWhiteSpace(Notebook.Objective) ? "Aún no hay un objetivo anotado." : Notebook.Objective;
                if (CanConsultGardenHint)
                {
                    text.text += GardenFawnInvestigation.Observations();
                    ShowObjectiveHint();
                }
            }
            else if (tab == TravelSketchTab)
            {
                title.text = "Croquis del bosque";
                text.text = "Tu viaje empieza en el sendero de Valdara. Irás descubriendo los demás lugares durante la aventura.";
                illustration.image = travelSketch;
                HasSeenTravelSketch = true;
            }
            else if (ItemCount == 0)
            {
                title.text = tab == 1 ? "Pruebas" : "Lugares";
                text.text = tab == 1 ? "Todavía no has anotado ninguna prueba." : "Todavía no has anotado ningún lugar.";
            }
            else if (tab == 1)
            {
                var entry = Notebook.Entries[selected];
                Notebook.MarkRead(entry.Evidence);
                for (int i = 0; i < ItemCount; i++) AddItem(i, Notebook.Entries[i].Evidence.Title, Notebook.IsUnread(Notebook.Entries[i].Evidence));
                title.text = entry.Evidence.Title;
                text.text = entry.Evidence.Description;
                meta.text = (string.IsNullOrWhiteSpace(entry.Where) ? "" : entry.Where + "\n") + EvidenceDefinition.Describe(entry.Evidence.Provenance);
                illustration.image = entry.Evidence.Illustration;
                seal.MarkDirtyRepaint();
            }
            else
            {
                var place = Notebook.Places[selected];
                Notebook.MarkRead(place);
                for (int i = 0; i < ItemCount; i++) AddItem(i, Notebook.Places[i].Name, Notebook.IsUnread(Notebook.Places[i]));
                title.text = place.Name;
                text.text = place.Note;
            }
            newEvidence.EnableInClassList(Hidden, !Notebook.HasUnreadEvidence);
            newPlaces.EnableInClassList(Hidden, !Notebook.HasUnreadPlaces);
            illustration.style.display = HasImage ? DisplayStyle.Flex : DisplayStyle.None;
            enlargeHint.EnableInClassList(Hidden, !HasImage);
            source.EnableInClassList(Hidden, string.IsNullOrEmpty(meta.text));
            seal.EnableInClassList(Hidden, tab != 1);
            meta.EnableInClassList("folio-action", CanConsultGardenHint && hintLevel < 2);
            folio.text = ItemCount > 1 ? (selected + 1) + " de " + ItemCount : "";
            folio.EnableInClassList(Hidden, ItemCount <= 1);
            UpdateControls();
        }

        void AddItem(int index, string name, bool unread)
        {
            VisualElement row;
            if (index < list.childCount) row = list[index];
            else
            {
                row = new VisualElement { userData = index };
                row.AddToClassList("folio-row");
                var label = new Label();
                label.AddToClassList("folio-row-title");
                row.Add(label);
                var flag = new Label("Sin leer");
                flag.AddToClassList("folio-unread");
                row.Add(flag);
                list.Add(row);
            }
            ((Label)row[0]).text = name;
            row[1].EnableInClassList(Hidden, !unread);
            row.EnableInClassList("folio-row--selected", index == selected);
            if (index != selected) return;
            // Al cambiar de pestaña las filas todavía esperan su primer cálculo de geometría.
            if (row.layout.height > 0) indexScroll.ScrollTo(row);
            row.schedule.Execute(() =>
            {
                if (IsOpen && index == selected && row.parent == list) indexScroll.ScrollTo(row);
            }).StartingIn(16);
        }

        void AddLatest()
        {
            if (Notebook.Entries.Count == 0)
            {
                if (list.Q("emptyEvidence") != null) return;
                list.Clear();
                var empty = new Label("Todavía no hay pruebas.") { name = "emptyEvidence" };
                empty.AddToClassList("folio-meta");
                list.Add(empty);
                return;
            }

            var card = list.Q("lastEvidence");
            if (card == null)
            {
                list.Clear();
                card = new VisualElement { name = "lastEvidence" };
                card.AddToClassList("folio-context");
                var art = new Image { scaleMode = ScaleMode.ScaleToFit };
                art.AddToClassList("folio-context-art");
                card.Add(art);
                var heading = new Label();
                heading.AddToClassList("folio-row-title");
                card.Add(heading);
                var where = new Label();
                where.AddToClassList("folio-meta");
                card.Add(where);
                list.Add(card);
            }
            var entry = Notebook.Entries[Notebook.Entries.Count - 1];
            var image = (Image)card[0];
            image.image = entry.Evidence.Illustration;
            image.EnableInClassList(Hidden, image.image == null);
            ((Label)card[1]).text = entry.Evidence.Title;
            ((Label)card[2]).text = entry.Where;
        }

        void UpdateControls()
        {
            if (!IsOpen) return;
            bool pad = input.LastDevice == InputDeviceKind.Gamepad;
            closeKey.text = input.NotebookGlyph;
            closeKey.EnableInClassList(Hidden, pad);
            padKey.EnableInClassList(Hidden, !pad);
            padKey.tooltip = "Botón de vista";
            zoomHelp.text = input.ConfirmGlyph + " · Volver al cuaderno";
            enlargeHint.text = (tab == TravelSketchTab || reading || !HasOverflow ? input.ConfirmGlyph + " · " : "") + "Ampliar la imagen";
            readMore.EnableInClassList(Hidden, tab == TravelSketchTab || !HasOverflow && !reading);
            readMore.text = reading ? input.CancelGlyph + " · Volver al índice" : input.ConfirmGlyph + " · Leer la ficha";
            string horizontal = pad ? "<size=145%>◀ ▶</size>" : "<size=120%>← →</size>";
            string vertical = pad ? "<size=145%>▲ ▼</size>" : "<size=120%>↑ ↓</size>";
            if (reading) controls.text = vertical + "  Desplazar la lectura";
            else if (tab == 0 && !CanConsultGardenHint && Notebook.Entries.Count > 0 && !HasOverflow)
                controls.text = horizontal + "  Pestañas  ·  " + input.ConfirmGlyph + "  Abrir última prueba";
            else controls.text = horizontal + "  Pestañas" + (ItemCount > 1 ? "  ·  " + vertical + "  Elegir anotación" : "");
        }

        void DrawSeal(MeshGenerationContext context)
        {
            if (tab != 1 || selected >= Notebook.Entries.Count) return;
            var pen = context.painter2D;
            pen.lineWidth = 2.5f;
            pen.strokeColor = new Color32(79, 91, 65, 255);
            pen.BeginPath();
            pen.Arc(new Vector2(24,24), 20, 0, 360);
            pen.Stroke();
            pen.BeginPath();
            void Line(float x, float y, float x2, float y2)
            {
                pen.MoveTo(new Vector2(x, y)); pen.LineTo(new Vector2(x2, y2));
            }
            switch (Notebook.Entries[selected].Evidence.Provenance)
            {
                case Provenance.Exterior:
                    Line(18,33,18,14); Line(18,14,30,14); Line(30,14,30,33);
                    Line(11,24,26,24); Line(22,20,26,24); Line(22,28,26,24);
                    break;
                case Provenance.WitnessBox:
                    Line(13,20,35,20); Line(13,20,13,32); Line(13,32,35,32); Line(35,32,35,20);
                    Line(13,20,17,15); Line(17,15,31,15); Line(31,15,35,20); Line(24,20,24,26);
                    break;
                default:
                    Line(24,13,24,33); Line(18,20,30,20); Line(13,25,17,30);
                    Line(17,30,24,33); Line(24,33,31,30); Line(31,30,35,25);
                    break;
            }
            pen.Stroke();
        }
    }
}
