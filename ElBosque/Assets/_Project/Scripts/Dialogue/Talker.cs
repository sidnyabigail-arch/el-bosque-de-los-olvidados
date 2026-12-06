using ElBosque.Interaction;
using ElBosque.Core;
using ElBosque.Mission;
using UnityEngine;

namespace ElBosque.Dialogue
{
    /// <summary>Personaje con el que se puede hablar. Se gira hacia el gato al empezar.</summary>
    public class Talker : Interactable
    {
        [SerializeField] string displayName = "Mora";
        [SerializeField] DialogueAsset dialogue;
        [SerializeField] DialogueRunner runner;

        [Tooltip("Recordatorio de Valdara. Si hay un menú, se vuelve directamente a los temas.")]
        [SerializeField] string reminder;
        [Tooltip("Nodo alternativo mientras falte el hito, o al alcanzarlo si se marca la casilla.")]
        [SerializeField] string branchFlag, branchNode;
        [SerializeField] bool branchWhenReached;
        [System.Serializable]
        struct MilestoneEntry
        {
            public string flag, node;
            public bool reminderOnly;
        }
        [SerializeField] MilestoneEntry[] laterEntries;
        MilestoneEntry LaterEntry()
        {
            if (laterEntries != null)
                foreach (var entry in laterEntries)
                    if (GameState.Reached(entry.flag)) return entry;
            return default;
        }
        DialogueNode EntryBranch => LaterEntry().node is string node ? dialogue.Find(node) : !string.IsNullOrEmpty(branchFlag) && GameState.Reached(branchFlag) == branchWhenReached
            ? dialogue.Find(branchNode) : null;
        VillageRoutine routine;
        void Awake() => routine = GetComponent<VillageRoutine>();

        public DialogueAsset Conversation => dialogue;
        string ReadKey => $"dialogo/{dialogue.name}/saludo";
        string OfferedKey(DialogueChoice choice) => $"dialogo/{dialogue.name}/ofrecido/{choice.target}";
        bool ReadIntro => GameState.Reached(ReadKey) || (!string.IsNullOrEmpty(dialogue.Nodes[0].setFlag)
            && GameState.HasFlag(dialogue.Nodes[0].setFlag));

        public bool HasNews()
        {
            if (string.IsNullOrEmpty(reminder) || dialogue == null || dialogue.Nodes.Count == 0) return false;
            if (routine != null && routine.CallingBrumo) return !GameState.Reached("brumo_va_porche");
            var branch = EntryBranch;
            if (branch != null)
            {
                var later = LaterEntry();
                bool announce = later.node != null ? !later.reminderOnly : branchWhenReached;
                return announce && !GameState.Reached("dialogo/" + dialogue.name + "/" + branch.id);
            }
            if (!ReadIntro) return true;
            var menu = dialogue.Find("menu");
            if (menu == null) return false;
            foreach (var choice in menu.choices)
                if (!string.IsNullOrEmpty(choice.requiresFlag) && choice.Available && !GameState.Reached(OfferedKey(choice))
                    && !GameState.HasFlag($"dialogo/{dialogue.name}/{choice.text}")) return true;
            return false;
        }

        public string DisplayName => displayName;
        public override string Prompt => $"Hablar con {displayName}";

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            return runner.IsRunning ? Availability.Hidden : Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            Vector3 toCat = Vector3.ProjectOnPlane(interactor.transform.position - transform.position, Vector3.up);
            if (toCat.sqrMagnitude > 1e-4f) transform.rotation = Quaternion.LookRotation(toCat, Vector3.up);
            interactor.Motor.FaceTowards(-toCat);
            var branch = dialogue != null ? EntryBranch : null;
            if (branch != null)
            {
                GameState.TryConsume("dialogo/" + dialogue.name + "/" + branch.id);
                runner.BeginAt(dialogue, displayName, branch);
                return null;
            }
            if (string.IsNullOrEmpty(reminder) || dialogue == null || dialogue.Nodes.Count == 0)
            {
                runner.Begin(dialogue, displayName);
                return null;
            }

            if (routine != null && routine.CallingBrumo)
            {
                string invitation = GameState.HasFlag("brumo_va_porche") ? "Por aquí, la puerta da al patio."
                    : "Ven al porche de la cabaña. Tengo sitio para un huésped.";
                GameState.SetFlag("brumo_va_porche");
                runner.BeginAt(dialogue, displayName, new DialogueNode { lines = { new DialogueLine { text = invitation } } });
                return null;
            }
            DialogueNode first = dialogue.Nodes[0];
            DialogueNode menu = dialogue.Find("menu");
            if (ReadIntro)
            {
                first = menu ?? new DialogueNode { lines = { new DialogueLine { text = reminder } } };
            }
            GameState.SetFlag(ReadKey);
            if (menu != null)
            {
                foreach (var choice in menu.choices)
                    if (!string.IsNullOrEmpty(choice.requiresFlag) && choice.Available) GameState.SetFlag(OfferedKey(choice));
            }
            runner.BeginAt(dialogue, displayName, first);
            return null;
        }
    }
}
