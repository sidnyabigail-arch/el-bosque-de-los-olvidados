using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Caja que se desplaza por un carril corto (§9.7 pasos 4–5): se mantiene la interacción y se
    /// empuja o arrastra a lo largo del eje. Soltar termina; el tope del carril también.
    /// No usa física libre: la caja y el gato se mueven juntos y la caja nunca sale del carril.
    /// </summary>
    public class RailPushable : PersistentInteractable, IInteractionSession
    {
        [SerializeField] string label = "caja";
        [SerializeField] Transform railStart;
        [SerializeField] Transform railEnd;
        [SerializeField] BoxCollider body;
        [SerializeField] float speed = 1f;
        [Tooltip("Holgura lateral respecto al ancho de la caja para aceptar al gato detrás de ella.")]
        [SerializeField] float lateralTolerance = 0.2f;
        [Tooltip("Distancia máxima detrás de la cara de empuje.")]
        [SerializeField] float reach = 0.9f;
        [SerializeField] LayerMask obstacles = ~0;

        float travelled;

        Vector3 Axis => (railEnd.position - railStart.position).normalized;
        float Length => Vector3.Distance(railStart.position, railEnd.position);
        Vector3 Side => Vector3.Cross(Vector3.up, Axis);

        public bool AtEnd => travelled >= Length - 0.005f;
        public float Travelled => travelled;
        public override string Prompt => AtEnd ? "Tirar hacia atrás" : $"Empujar {label}";
        public override Vector3 InteractionPoint => body.bounds.center - Axis * ExtentAlong(Axis);

        void Start()
        {
            travelled = Mathf.Clamp(GameState.GetValue(PersistentId, 0f), 0f, Length);
            transform.position = railStart.position + Axis * travelled;
        }

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            // Solo desde la cara de empuje: detrás de la caja según el carril (§9.7: «lado válido»).
            Vector3 relative = interactor.transform.position - body.bounds.center;
            float behind = -Vector3.Dot(relative, Axis) - ExtentAlong(Axis);
            float lateral = Mathf.Abs(Vector3.Dot(relative, Side));
            bool onHandleSide = behind > 0f && behind < reach && lateral < ExtentAlong(Side) + lateralTolerance;
            return onHandleSide ? Availability.Ready : Availability.Hidden;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            interactor.Motor.FaceTowards(Axis);
            return this;
        }

        public bool Tick(Interactor interactor, float deltaTime)
        {
            float along = Vector3.Dot(interactor.Motor.WorldDirection(interactor.Input.Move), Axis);
            if (Mathf.Abs(along) < 0.3f) return true;

            float delta = Mathf.Clamp(travelled + Mathf.Sign(along) * speed * deltaTime, 0f, Length) - travelled;
            if (Mathf.Abs(delta) < 1e-5f) return along < 0f;

            if (delta > 0f)
            {
                // Empujar: primero la caja, si su camino está libre; después el gato detrás.
                if (PathBlocked(delta)) return true;
                Shift(delta);
                interactor.Motor.MoveBy(Axis * delta);
            }
            else
            {
                // Arrastrar: primero retrocede el gato; la caja lo sigue lo que él haya podido moverse.
                Vector3 moved = interactor.Motor.MoveBy(Axis * delta);
                Shift(Mathf.Max(delta, Vector3.Dot(moved, Axis)));
            }

            GameState.SetValue(PersistentId, travelled);
            return !(delta > 0f && AtEnd);
        }

        public void End(Interactor interactor) => GameState.SetValue(PersistentId, travelled);

        void Shift(float delta)
        {
            travelled += delta;
            transform.position = railStart.position + Axis * travelled;
        }

        bool PathBlocked(float distance)
        {
            Vector3 half = body.bounds.extents * 0.95f;
            half.y -= 0.03f;
            Vector3 center = body.bounds.center + Vector3.up * 0.03f;
            return Physics.BoxCast(center, half, Axis, out RaycastHit hit, Quaternion.identity, distance + 0.01f,
                obstacles, QueryTriggerInteraction.Ignore) && !hit.collider.transform.IsChildOf(transform);
        }

        float ExtentAlong(Vector3 direction)
        {
            Vector3 e = body.bounds.extents;
            return e.x * Mathf.Abs(direction.x) + e.y * Mathf.Abs(direction.y) + e.z * Mathf.Abs(direction.z);
        }
    }
}
