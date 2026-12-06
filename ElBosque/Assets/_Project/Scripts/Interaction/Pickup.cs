using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>Objeto que se recoge con una pulsación; el inventario se actualiza una sola vez (§10.5).</summary>
    public class Pickup : PersistentInteractable
    {
        [SerializeField] ItemDefinition item;
        [SerializeField, Min(1)] int amount = 1;

        [Tooltip("Objeto adicional del mismo lote; ambos se entregan una sola vez.")]
        [SerializeField] ItemDefinition companionItem;

        [SerializeField] string bundleLabel;

        [Tooltip("La pieza se ve en el suelo, pero solo se ofrece recogerla cuando se alcanza este hito.")]
        [SerializeField] string requiredFlag;

        public ItemDefinition Item => item;
        public override string Prompt => "Recoger " + (string.IsNullOrEmpty(bundleLabel) ? item.DisplayName : bundleLabel);

        void Start()
        {
            if (GameState.IsConsumed(PersistentId)) gameObject.SetActive(false);
        }

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            return string.IsNullOrEmpty(requiredFlag) || GameState.Reached(requiredFlag)
                ? Availability.Ready : Availability.Hidden;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) != Availability.Ready) return null;
            // El evento consumido garantiza una sola entrega aunque llegue otra pulsación.
            if (GameState.TryConsume(PersistentId))
            {
                Inventory.Add(item, amount);
                if (companionItem != null) Inventory.Add(companionItem, 1);
            }
            gameObject.SetActive(false);
            return null;
        }
    }
}
