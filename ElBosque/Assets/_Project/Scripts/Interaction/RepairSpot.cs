using ElBosque.Core;
using UnityEngine;
using UnityEngine.Events;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Reparación contextual en una posición definida (C01.02): se mantiene la interacción 0,6 s
    /// (§10.3) y las piezas se descuentan solo al completar, una vez (§10.5).
    /// </summary>
    public class RepairSpot : PersistentInteractable
    {
        [Tooltip("Verbo del indicador: «Reparar», «Colgar», «Colocar»…")]
        [SerializeField] string verb = "Reparar";
        [Tooltip("Objeto en la frase del indicador: «{verb} {label}».")]
        [SerializeField] string label = "paso";
        [SerializeField] ItemDefinition requiredItem;
        [SerializeField, Min(0)] int requiredAmount = 1;
        [SerializeField] float holdSeconds = 0.6f;
        [Tooltip("Visible mientras está roto.")]
        [SerializeField] GameObject brokenVisual;
        [Tooltip("Visible una vez reparado.")]
        [SerializeField] GameObject repairedVisual;
        [Tooltip("Colisión que impide pasar mientras está roto.")]
        [SerializeField] Collider blocker;
        [SerializeField] UnityEvent repaired = new UnityEvent();

        public bool IsRepaired => GameState.IsConsumed(PersistentId);
        /// <summary>Se avisa al completar la reparación (una sola vez).</summary>
        public UnityEvent Repaired => repaired;
        public override string Prompt => $"{verb} {label}";
        public override float HoldSeconds => holdSeconds;

        void Start() => ApplyState();

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (IsRepaired) return Availability.Hidden;
            int missing = requiredItem == null ? 0 : requiredAmount - Inventory.Count(requiredItem);
            if (missing <= 0) return Availability.Ready;
            blockedReason = missing == 1 ? $"Falta {requiredItem.Describe(1)}" : $"Faltan {requiredItem.Describe(missing)}";
            return Availability.Blocked;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (IsRepaired) return null;
            if (requiredItem != null && !Inventory.TryRemove(requiredItem, requiredAmount)) return null;
            GameState.TryConsume(PersistentId);
            ApplyState();
            repaired.Invoke();
            return null;
        }

        void ApplyState()
        {
            bool done = IsRepaired;
            if (brokenVisual != null) brokenVisual.SetActive(!done);
            if (repairedVisual != null) repairedVisual.SetActive(done);
            if (blocker != null) blocker.enabled = !done;
        }
    }
}
