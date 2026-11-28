using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    /// <summary>
    /// Cuaderno (§10.6) con tres pestañas: objetivo actual, pruebas y lugares. Cada prueba dice qué
    /// es, dónde se obtuvo y por qué conserva validez. No se abre en combate.
    /// </summary>
    [RequireComponent(typeof(UIDocument))]
    [DefaultExecutionOrder(200)]
    public class NotebookView : MonoBehaviour
    {
        const string Hidden = "hidden";

        [SerializeField] PlayerInputReader input;
        [SerializeField] CameraDirector director;
        [SerializeField] DialogueRunner dialogue;

        VisualElement panel;
        Label[] tabs;
        VisualElement list;
        Label title;
        Label text;
        Label meta;
        Label closeKey;
        readonly PanelNavigation navigation = new PanelNavigation();
        InputContext returnContext;
        int tab;
        int selected;

        public bool IsOpen { get; private set; }
        public int Tab => tab;

        void OnEnable()
        {
            VisualElement root = GetComponent<UIDocument>().rootVisualElement;
            panel = root.Q("notebook");
            tabs = new[] { root.Q<Label>("tabObjective"), root.Q<Label>("tabEvidence"), root.Q<Label>("tabPlaces") };
            list = root.Q("notebookList");
            title = root.Q<Label>("notebookTitle");
            text = root.Q<Label>("notebookText");
            meta = root.Q<Label>("notebookMeta");
            closeKey = root.Q<Label>("notebookCloseKey");
            Notebook.Changed += Refresh;
        }

        void OnDisable() => Notebook.Changed -= Refresh;

        void Update()
        {
            if (!IsOpen)
            {
                if (input.NotebookPressedThisFrame && CanOpen) Open();
                return;
            }
            if (input.NotebookPressedThisFrame || input.CancelPressedThisFrame)
            {
                Close();
                return;
            }

            Vector2Int step = navigation.Step(input.Navigate);
            if (step.x != 0)
            {
                tab = (tab + step.x + tabs.Length) % tabs.Length;
                GameAudio.Play(SoundKeys.NotebookPage);
                selected = 0;
                Refresh();
            }
            else if (step.y != 0)
            {
                int count = ItemCount();
                if (count > 0) selected = (selected + step.y + count) % count;
                if (count > 1) GameAudio.Play(SoundKeys.UiMove);
                Refresh();
            }
        }

        bool CanOpen => !director.CombatActive && director.IsCameraSafe && !dialogue.IsRunning;

        void Open()
        {
            IsOpen = true;
            returnContext = input.Context;
            input.SetContext(InputContext.Menu);
            panel.RemoveFromClassList(Hidden);
            GameAudio.Play(SoundKeys.NotebookOpen);
            Refresh();
        }

        void Close()
        {
            IsOpen = false;
            input.SetContext(returnContext == InputContext.Menu ? InputContext.Exploration : returnContext);
            panel.AddToClassList(Hidden);
            GameAudio.Play(SoundKeys.NotebookClose);
        }

        int ItemCount() => tab == 0 ? 1 : tab == 1 ? Notebook.Entries.Count : Notebook.Places.Count;

        void Refresh()
        {
            if (!IsOpen) return;
            for (int i = 0; i < tabs.Length; i++) tabs[i].EnableInClassList("notebook__tab--active", i == tab);
            closeKey.text = input.NotebookGlyph;
            list.Clear();
            selected = Mathf.Clamp(selected, 0, Mathf.Max(0, ItemCount() - 1));

            switch (tab)
            {
                case 0:
                    AddItem("Objetivo actual", true);
                    Show("Objetivo actual", Notebook.Objective, "");
                    break;
                case 1:
                    for (int i = 0; i < Notebook.Entries.Count; i++) AddItem(Notebook.Entries[i].Evidence.Title, i == selected);
                    if (Notebook.Entries.Count == 0)
                    {
                        Show("Pruebas", "Todavía no has anotado ninguna prueba.", "");
                        break;
                    }
                    Notebook.Entry entry = Notebook.Entries[selected];
                    Show(entry.Evidence.Title, entry.Evidence.Description,
                        $"Dónde: {entry.Where}\nValidez: {EvidenceDefinition.Describe(entry.Evidence.Provenance)}");
                    break;
                default:
                    for (int i = 0; i < Notebook.Places.Count; i++) AddItem(Notebook.Places[i].Name, i == selected);
                    if (Notebook.Places.Count == 0)
                    {
                        Show("Lugares", "Todavía no has anotado ningún lugar.", "");
                        break;
                    }
                    Show(Notebook.Places[selected].Name, Notebook.Places[selected].Note, "");
                    break;
            }
        }

        void AddItem(string label, bool isSelected)
        {
            var item = new Label(label) { pickingMode = PickingMode.Ignore };
            item.AddToClassList("choice");
            item.EnableInClassList("choice--selected", isSelected);
            list.Add(item);
        }

        void Show(string heading, string body, string details)
        {
            title.text = heading;
            text.text = body;
            meta.text = details;
        }
    }
}
