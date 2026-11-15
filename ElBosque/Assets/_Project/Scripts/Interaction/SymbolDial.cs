using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Rueda de un símbolo: cada interacción pasa al siguiente. El indicador nombra el símbolo
    /// visible, así la pista no depende de la calidad del arte (P08). Se guarda en GameState.
    /// </summary>
    public class SymbolDial : PersistentInteractable
    {
        [SerializeField] string label = "primer símbolo";
        [SerializeField] SymbolLock owner;
        [SerializeField] string[] symbols = { "gota", "rueda", "casa" };
        [Tooltip("Un visual por símbolo, en el mismo orden.")]
        [SerializeField] GameObject[] visuals;

        public int Index => Mathf.RoundToInt(GameState.GetValue(PersistentId, 0f)) % symbols.Length;
        public string Current => symbols[Index];
        public override string Prompt => $"Girar el {label} ({Current})";

        void Start() => Show();

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (owner.IsSolved) return Availability.Hidden;
            blockedReason = owner.BlockedReason();
            return blockedReason == null ? Availability.Ready : Availability.Blocked;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            GameState.SetValue(PersistentId, (Index + 1) % symbols.Length);
            Show();
            return null;
        }

        void Show()
        {
            for (int i = 0; i < visuals.Length; i++) visuals[i].SetActive(i == Index);
        }
    }
}
