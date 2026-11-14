using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>Interactuables activos en la escena. Suficiente para escenas pequeñas del prototipo.</summary>
    public static class InteractableRegistry
    {
        static readonly List<IInteractable> all = new List<IInteractable>();

        public static IReadOnlyList<IInteractable> All => all;

        public static void Register(IInteractable interactable)
        {
            if (!all.Contains(interactable)) all.Add(interactable);
        }

        public static void Unregister(IInteractable interactable) => all.Remove(interactable);

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode() => all.Clear();
    }
}
