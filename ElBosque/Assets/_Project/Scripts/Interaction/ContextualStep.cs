using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Borde marcado que se supera con la acción de interactuar (H06, §10.5).
    /// No hay salto libre: solo se sube desde el lado de aproximación y hacia una llegada libre.
    /// </summary>
    public class ContextualStep : Interactable
    {
        [SerializeField] string prompt = "Subir al borde";
        [Tooltip("Arista marcada. Su eje Z (forward) apunta hacia el lado desde el que se sube.")]
        [SerializeField] Transform edge;
        [Tooltip("Posición de los pies al terminar el paso.")]
        [SerializeField] Transform landing;
        [SerializeField] float duration = 0.45f;
        [Tooltip("Si el borde es una caja de carril, solo se sube cuando llega al final (§9.7).")]
        [SerializeField] RailPushable platform;

        public override string Prompt => prompt;
        public override Vector3 InteractionPoint => edge.position;

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (platform != null && !platform.AtEnd) return Availability.Hidden;
            Vector3 feet = interactor.transform.position;
            bool below = feet.y < landing.position.y - 0.1f;
            bool onApproachSide = Vector3.Dot(feet - edge.position, edge.forward) > 0f;
            if (!below || !onApproachSide) return Availability.Hidden;
            if (interactor.Motor.IsSpaceFree(landing.position)) return Availability.Ready;
            blockedReason = "Algo ocupa el borde";
            return Availability.Blocked;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            interactor.Motor.TryStepUp(landing.position, duration);
            return null;
        }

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
