using System;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Elige un único objetivo por alcance, línea de visión, orientación y prioridad (§10.4) y
    /// ejecuta su contrato (§10.5): pulsación, mantener (reparar) o sesión continua (empujar).
    /// Una acción iniciada pertenece a su objetivo hasta terminar o cancelarse; cancelar no gasta nada.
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

        enum State { Selecting, Holding, Session }

        State state;
        float holdTime;
        IInteractionSession session;

        public IInteractable Current { get; private set; }
        public Availability CurrentAvailability { get; private set; }
        public string BlockedReason { get; private set; }
        /// <summary>Progreso 0–1 de una interacción mantenida; 0 si no hay ninguna.</summary>
        public float HoldProgress => state == State.Holding ? Mathf.Clamp01(holdTime / Current.HoldSeconds) : 0f;
        public bool IsActing => state != State.Selecting;
        public bool IsHolding => state == State.Holding;
        /// <summary>Acción mantenida en curso (empujar la caja), o null.</summary>
        public IInteractionSession ActiveSession => state == State.Session ? session : null;
        /// <summary>Se ejecutó una interacción (al pulsar, o al completar la pulsación mantenida).</summary>
        public event Action<IInteractable> Interacted;
        public CatMotor Motor => motor;
        public PlayerInputReader Input => input;

        void Update()
        {
            if (!input.IsGameplay || motor.IsBusy)
            {
                StopAction();
                Current = null;
                return;
            }

            if (state == State.Holding)
            {
                UpdateHold();
                return;
            }
            if (state == State.Session)
            {
                UpdateSession();
                return;
            }

            Current = SelectTarget(out Availability availability, out string reason);
            CurrentAvailability = availability;
            BlockedReason = reason;
            if (Current == null || availability != Availability.Ready || !input.InteractPressedThisFrame) return;

            if (Current.HoldSeconds > 0f)
            {
                state = State.Holding;
                holdTime = 0f;
                motor.Lock(this);
            }
            else
            {
                Execute(Current);
            }
        }

        void OnDisable() => StopAction();

        void Execute(IInteractable target)
        {
            session = target.Interact(this);
            Interacted?.Invoke(target);
            if (session == null) return;
            state = State.Session;
            motor.Lock(this);
        }

        void UpdateHold()
        {
            bool stillValid = Current.GetAvailability(this, out _) == Availability.Ready
                && Distance(Current) <= range + keepRangeBonus;
            if (!input.InteractHeld || !stillValid)
            {
                // Soltar antes de tiempo cancela sin descontar recursos (§10.5).
                StopAction();
                return;
            }

            holdTime += Time.deltaTime;
            if (holdTime < Current.HoldSeconds) return;
            StopAction();
            Execute(Current);
        }

        void UpdateSession()
        {
            if (!input.InteractHeld || !session.Tick(this, Time.deltaTime)) StopAction();
        }

        void StopAction()
        {
            if (state == State.Session) session.End(this);
            session = null;
            state = State.Selecting;
            holdTime = 0f;
            motor.Unlock(this);
        }

        IInteractable SelectTarget(out Availability availability, out string reason)
        {
            IInteractable best = null;
            float bestScore = float.NegativeInfinity;
            availability = Availability.Hidden;
            reason = null;

            foreach (IInteractable candidate in InteractableRegistry.All)
            {
                Vector3 offset = candidate.InteractionPoint - transform.position;
                if (Mathf.Abs(offset.y) > maxHeightDifference) continue;
                float distance = Distance(candidate);
                bool isCurrent = candidate == Current;
                if (distance > range + (isCurrent ? keepRangeBonus : 0f)) continue;

                Vector3 flat = Vector3.ProjectOnPlane(offset, Vector3.up);
                Vector3 aim = transform.forward;
                float keepScore = isCurrent ? 0.5f : 0f;
                if (candidate is SymbolDial dial)
                {
                    // Al recorrer la fila de lado se opera el disco de enfrente. Dar la espalda al muro lo suelta.
                    aim = dial.transform.forward;
                    if (Vector3.Dot(transform.forward, aim) < -0.7f || Vector3.Dot(flat, aim) <= 0f) continue;
                    if (isCurrent) keepScore = 0.05f;
                }
                float facing = distance < 0.05f ? 1f : Vector3.Dot(aim, flat / distance);
                if (facing < minFacing && !isCurrent) continue;

                Availability candidateAvailability = candidate.GetAvailability(this, out string candidateReason);
                if (candidateAvailability == Availability.Hidden) continue;
                if (IsHidden(candidate)) continue;

                // La orientación pesa más que la distancia: mirar al tirador gana al NPC de al lado.
                float score = candidate.Priority * 10f + facing * 2f - distance + keepScore;
                if (score <= bestScore) continue;
                bestScore = score;
                best = candidate;
                availability = candidateAvailability;
                reason = candidateReason;
            }

            return best;
        }

        float Distance(IInteractable candidate) =>
            Vector3.ProjectOnPlane(candidate.InteractionPoint - transform.position, Vector3.up).magnitude;

        bool IsHidden(IInteractable candidate)
        {
            Vector3 eye = transform.position + Vector3.up * eyeHeight;
            if (!Physics.Linecast(eye, candidate.InteractionPoint, out RaycastHit hit, sightBlockers, QueryTriggerInteraction.Ignore))
                return false;
            // Chocar con el propio objeto no lo oculta; una pared intermedia sí.
            if (hit.collider.GetComponentInParent<IInteractable>() == candidate) return false;
            return !(candidate is IInteractionBody body && body.OwnsCollider(hit.collider));
        }
    }
}
