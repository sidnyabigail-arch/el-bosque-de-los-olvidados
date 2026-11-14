using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>Objeto que se recoge con una pulsación; el inventario se actualiza una sola vez (§10.5).</summary>
    public class Pickup : PersistentInteractable
    {
        [SerializeField] ItemDefinition item;
        [SerializeField, Min(1)] int amount = 1;

        public ItemDefinition Item => item;
        public override string Prompt => $"Recoger {item.DisplayName}";

        void Start()
        {
            if (GameState.IsConsumed(PersistentId)) gameObject.SetActive(false);
        }

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            return Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            // El evento consumido garantiza una sola entrega aunque llegue otra pulsación.
            if (GameState.TryConsume(PersistentId)) Inventory.Add(item, amount);
            gameObject.SetActive(false);
            return null;
        }
    }
}
