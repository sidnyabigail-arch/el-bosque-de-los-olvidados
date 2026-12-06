using System;
using System.Collections.Generic;
using ElBosque.Core;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Dialogue
{
    /// <summary>
    /// Ejecuta una conversación en el contexto de diálogo (§10.7): E/A avanza o elige, Esc/B sale
    /// solo en los menús que ofrecen salida, y nada del mundo responde mientras tanto.
    /// Recuerda las preguntas ya hechas (§10.5, «preguntas vistas»).
    /// </summary>
    public class DialogueRunner : MonoBehaviour
    {
        [SerializeField] PlayerInputReader input;
        [SerializeField, Range(0.1f, 0.9f)] float navigateThreshold = 0.5f;
        [SerializeField] float navigateRepeat = 0.3f;

        DialogueAsset asset;
        DialogueNode node;
        int lineIndex;
        string defaultSpeaker;
        InputContext returnContext;
        int lastNavigation;
        float nextRepeat;
        readonly List<DialogueChoice> visibleChoices = new List<DialogueChoice>();

        public bool IsRunning => asset != null;
        public bool ShowingChoices { get; private set; }
        public int Selected { get; private set; }
        public IReadOnlyList<DialogueChoice> Choices => visibleChoices;
        public string Speaker => string.IsNullOrEmpty(CurrentLine?.speaker) ? defaultSpeaker : CurrentLine.speaker;
        /// <summary>Con quién es la conversación (el nombre que se pasó a <see cref="Begin"/>).</summary>
        public string DefaultSpeaker => IsRunning ? defaultSpeaker : null;
        public DialogueLine CurrentLine => node != null && lineIndex < node.lines.Count ? node.lines[lineIndex] : null;
        public bool CanLeave => ShowingChoices && ExitIndex() >= 0;

        /// <summary>Cualquier cambio visible: línea, preguntas, selección, inicio o fin.</summary>
        public event Action Changed;

        public void Begin(DialogueAsset dialogue, string speaker)
        {
            if (dialogue != null && dialogue.Nodes.Count > 0) BeginAt(dialogue, speaker, dialogue.Nodes[0]);
        }

        internal void BeginAt(DialogueAsset dialogue, string speaker, DialogueNode first)
        {
            if (IsRunning || dialogue == null || dialogue.Nodes.Count == 0) return;
            asset = dialogue;
            defaultSpeaker = speaker;
            returnContext = input.Context;
            input.SetContext(InputContext.Dialogue);
            Enter(first);
        }

        public bool IsSeen(DialogueChoice choice) => GameState.HasFlag(SeenKey(choice));

        void Update()
        {
            if (!IsRunning) return;
            if (ShowingChoices)
            {
                UpdateChoices();
                return;
            }
            if (!input.ConfirmPressedThisFrame) return;
            lineIndex++;
            if (lineIndex < node.lines.Count) Changed?.Invoke();
            else AfterLines();
        }

        void Enter(DialogueNode next)
        {
            node = next;
            lineIndex = 0;
            ShowingChoices = false;
            if (!string.IsNullOrEmpty(node.setFlag)) GameState.SetFlag(node.setFlag);
            if (node.giveItem != null && GameState.TryConsume($"dialogo/{asset.name}/{node.id}/objeto"))
                Inventory.Add(node.giveItem, Mathf.Max(1, node.giveAmount));
            if (node.lines.Count == 0) AfterLines();
            else Changed?.Invoke();
        }

        void AfterLines()
        {
            visibleChoices.Clear();
            foreach (DialogueChoice choice in node.choices)
            {
                if (choice.Available) visibleChoices.Add(choice);
            }

            if (visibleChoices.Count > 0)
            {
                ShowingChoices = true;
                Selected = node.focusFirstChoice ? 0 : FirstUnseen();
                lastNavigation = 0;
                Changed?.Invoke();
            }
            else if (!string.IsNullOrEmpty(node.next))
            {
                Enter(asset.Find(node.next));
            }
            else
            {
                End();
            }
        }

        void UpdateChoices()
        {
            int step = ReadNavigation();
            if (step != 0)
            {
                Selected = (Selected + step + visibleChoices.Count) % visibleChoices.Count;
                Changed?.Invoke();
            }

            if (input.ConfirmPressedThisFrame) Choose(Selected);
            else if (input.CancelPressedThisFrame && ExitIndex() >= 0) Choose(ExitIndex());
        }

        void Choose(int index)
        {
            DialogueChoice choice = visibleChoices[index];
            GameState.SetFlag(SeenKey(choice));
            ShowingChoices = false;
            if (string.IsNullOrEmpty(choice.target)) End();
            else Enter(asset.Find(choice.target));
        }

        void End()
        {
            asset = null;
            node = null;
            ShowingChoices = false;
            visibleChoices.Clear();
            input.SetContext(returnContext == InputContext.Dialogue ? InputContext.Exploration : returnContext);
            Changed?.Invoke();
        }

        int ReadNavigation()
        {
            float y = input.Navigate.y;
            int direction = y > navigateThreshold ? -1 : y < -navigateThreshold ? 1 : 0;
            if (direction == 0)
            {
                lastNavigation = 0;
                return 0;
            }
            if (direction != lastNavigation || Time.unscaledTime >= nextRepeat)
            {
                lastNavigation = direction;
                nextRepeat = Time.unscaledTime + navigateRepeat;
                return direction;
            }
            return 0;
        }

        int FirstUnseen()
        {
            for (int i = 0; i < visibleChoices.Count; i++)
            {
                if (!IsSeen(visibleChoices[i]) && !string.IsNullOrEmpty(visibleChoices[i].target)) return i;
            }
            return 0;
        }

        int ExitIndex() => visibleChoices.FindIndex(choice => string.IsNullOrEmpty(choice.target));

        string SeenKey(DialogueChoice choice) => $"dialogo/{asset.name}/{choice.text}";
    }
}
