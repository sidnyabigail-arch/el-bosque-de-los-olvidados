using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>Base de los interactuables de escena: registro, prioridad y punto de interacción.</summary>
    public abstract class Interactable : MonoBehaviour, IInteractable
    {
        [SerializeField] int priority;
        [Tooltip("Punto para alcance, orientación y línea de visión. Vacío = este objeto.")]
        [SerializeField] Transform point;

        public abstract string Prompt { get; }
        public int Priority => priority;
        protected void SetRuntimePriority(int value) => priority = value;
        public virtual Vector3 InteractionPoint => (point != null ? point : transform).position;
        public virtual float HoldSeconds => 0f;

        public abstract Availability GetAvailability(Interactor interactor, out string blockedReason);

        public abstract IInteractionSession Interact(Interactor interactor);

        protected virtual void OnEnable() => InteractableRegistry.Register(this);

        protected virtual void OnDisable() => InteractableRegistry.Unregister(this);
    }
}
