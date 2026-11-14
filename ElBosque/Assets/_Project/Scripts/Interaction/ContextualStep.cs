using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Borde marcado que se supera con la acción de interactuar (H06, §10.5).
    /// No hay salto libre: solo se sube desde el lado de aproximación y hacia una llegada libre.
    /// </summary>
    public class ContextualStep : MonoBehaviour, IInteractable
    {
        [SerializeField] string prompt = "Subir al borde";
        [Tooltip("Arista marcada. Su eje Z (forward) apunta hacia el lado desde el que se sube.")]
        [SerializeField] Transform edge;
        [Tooltip("Posición de los pies al terminar el paso.")]
        [SerializeField] Transform landing;
        [SerializeField] float duration = 0.45f;

        public string Prompt => prompt;
        public int Priority => 0;
        public Vector3 InteractionPoint => edge.position;

        void OnEnable() => InteractableRegistry.Register(this);

        void OnDisable() => InteractableRegistry.Unregister(this);

        public bool CanInteract(Interactor interactor)
        {
            Vector3 feet = interactor.transform.position;
            bool below = feet.y < landing.position.y - 0.1f;
            bool onApproachSide = Vector3.Dot(feet - edge.position, edge.forward) > 0f;
            return below && onApproachSide;
        }

        public void Interact(Interactor interactor) => interactor.Motor.TryStepUp(landing.position, duration);

        void OnDrawGizmos()
        {
            if (edge == null || landing == null) return;
            Gizmos.color = Color.yellow;
            Gizmos.DrawLine(edge.position, landing.position);
            Gizmos.DrawWireSphere(landing.position, 0.18f);
            Gizmos.DrawRay(edge.position, edge.forward * 0.5f);
        }
    }
}
