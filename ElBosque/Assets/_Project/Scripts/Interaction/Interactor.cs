using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Elige un único objetivo activo por alcance, línea de visión, orientación y prioridad (§10.4).
    /// Versión mínima de P01: P02 añade acciones mantenidas, contextos de entrada e interfaz real.
    /// </summary>
    public class Interactor : MonoBehaviour
    {
        [SerializeField] PlayerInputReader input;
        [SerializeField] CatMotor motor;

        [Header("Selección")]
        [SerializeField] float range = 1.1f;
        [Tooltip("Margen extra antes de soltar el objetivo actual, para que el indicador no parpadee.")]
        [SerializeField] float keepRangeBonus = 0.25f;
        [Tooltip("Producto escalar mínimo entre la orientación del gato y la dirección al objeto.")]
        [SerializeField, Range(-1f, 1f)] float minFacing = 0.2f;
        [SerializeField] float maxHeightDifference = 1.2f;
        [SerializeField] float eyeHeight = 0.6f;
        [SerializeField] LayerMask sightBlockers = ~0;

        public IInteractable Current { get; private set; }
        public CatMotor Motor => motor;

        void Update()
        {
            Current = motor.IsBusy ? null : SelectTarget();
            if (Current != null && input.InteractPressedThisFrame) Current.Interact(this);
        }

        IInteractable SelectTarget()
        {
            IInteractable best = null;
            float bestScore = float.NegativeInfinity;
            Vector3 feet = transform.position;

            foreach (IInteractable candidate in InteractableRegistry.All)
            {
                if (!candidate.CanInteract(this)) continue;

                Vector3 offset = candidate.InteractionPoint - feet;
                if (Mathf.Abs(offset.y) > maxHeightDifference) continue;
                Vector3 flat = Vector3.ProjectOnPlane(offset, Vector3.up);
                float distance = flat.magnitude;
                bool isCurrent = candidate == Current;
                if (distance > range + (isCurrent ? keepRangeBonus : 0f)) continue;

                float facing = distance < 0.05f ? 1f : Vector3.Dot(transform.forward, flat / distance);
                if (facing < minFacing && !isCurrent) continue;
                if (IsHidden(candidate)) continue;

                float score = candidate.Priority * 10f + facing * 2f - distance + (isCurrent ? 0.5f : 0f);
                if (score > bestScore)
                {
                    bestScore = score;
                    best = candidate;
                }
            }

            return best;
        }

        bool IsHidden(IInteractable candidate)
        {
            Vector3 eye = transform.position + Vector3.up * eyeHeight;
            if (!Physics.Linecast(eye, candidate.InteractionPoint, out RaycastHit hit, sightBlockers, QueryTriggerInteraction.Ignore))
                return false;
            // Chocar con el propio objeto no lo oculta; una pared intermedia sí.
            return hit.collider.GetComponentInParent<IInteractable>() != candidate;
        }
    }
}
