using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Player
{
    /// <summary>
    /// Desplazamiento bípedo del gato sobre un CharacterController (H01, H06).
    /// Los valores por defecto son los iniciales de §10.3: se ajustan probando, no son definitivos.
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    public class CatMotor : MonoBehaviour
    {
        [Header("Velocidad (m/s)")]
        [SerializeField] float walkSpeed = 2.2f;
        [SerializeField] float runSpeed = 3.8f;
        [SerializeField] float acceleration = 20f;
        [SerializeField] float deceleration = 28f;
        [Tooltip("Grados por segundo al orientarse hacia el desplazamiento.")]
        [SerializeField] float turnSpeed = 720f;
        [SerializeField] float gravity = -20f;
        [Tooltip("Correr alterna con una pulsación en vez de mantenerse (opción de §10.1).")]
        [SerializeField] bool runToggle;

        [Header("Referencias")]
        [SerializeField] PlayerInputReader input;
        [Tooltip("Transform cuyos ejes horizontales definen 'arriba' en pantalla (la cámara activa).")]
        [SerializeField] Transform movementBasis;

        CharacterController controller;
        Vector3 planarVelocity;
        float verticalVelocity;
        bool runToggled;
        Coroutine scriptedMove;
        readonly Collider[] overlapBuffer = new Collider[8];
        readonly HashSet<object> locks = new HashSet<object>();
        bool basisLatched;
        Vector3 latchedForward;
        Vector3 latchedRight;
        Vector2 latchedStick;

        /// <summary>Hay una animación de paso u otra acción guionizada en curso.</summary>
        public bool IsBusy => scriptedMove != null;
        /// <summary>Alguna acción (reparar, empujar) ha tomado el desplazamiento; la gravedad sigue activa.</summary>
        public bool IsLocked => locks.Count > 0;
        public bool IsRunning { get; private set; }
        public Vector3 PlanarVelocity => planarVelocity;
        /// <summary>Multiplicador de velocidad (umbrales de transición, §11.4).</summary>
        public float SpeedScale { get; set; } = 1f;
        public bool IsBasisLatched => basisLatched;

        void Awake() => controller = GetComponent<CharacterController>();

        public void Lock(object owner) => locks.Add(owner);

        public void Unlock(object owner) => locks.Remove(owner);

        /// <summary>Hay un bloqueo de alguien distinto de <paramref name="owner"/>.</summary>
        public bool IsLockedByOther(object owner) => locks.Count > (locks.Contains(owner) ? 1 : 0);

        /// <summary>
        /// Conserva los ejes de movimiento actuales mientras el jugador mantenga la misma entrada,
        /// para que un cambio de cámara no gire de golpe un avance mantenido (§11.4, puntos 1 y 4).
        /// Los ejes nuevos se aplican al soltar el stick o al cambiarlo de forma deliberada.
        /// </summary>
        public void LatchMovementBasis()
        {
            Vector2 stick = input.Move;
            if (stick.sqrMagnitude < 0.04f) return;
            (latchedForward, latchedRight) = BasisAxes();
            latchedStick = stick.normalized;
            basisLatched = true;
        }

        void Update()
        {
            if (IsBusy) return;

            Vector2 stick = input.Move;
            if (basisLatched && (stick.sqrMagnitude < 0.04f || Vector2.Angle(stick, latchedStick) > 25f)) basisLatched = false;

            Vector3 desired = IsLocked ? Vector3.zero : WorldDirection(stick);
            IsRunning = ReadRun(desired) && desired.sqrMagnitude > 0.01f;
            Vector3 targetVelocity = desired * ((IsRunning ? runSpeed : walkSpeed) * SpeedScale);
            float rate = targetVelocity.sqrMagnitude > planarVelocity.sqrMagnitude ? acceleration : deceleration;
            planarVelocity = Vector3.MoveTowards(planarVelocity, targetVelocity, rate * Time.deltaTime);

            if (controller.isGrounded && verticalVelocity < 0f) verticalVelocity = -2f;
            verticalVelocity += gravity * Time.deltaTime;

            controller.Move((planarVelocity + Vector3.up * verticalVelocity) * Time.deltaTime);
            // Tras chocar con una pared no se conserva una velocidad que la geometría ya anuló.
            planarVelocity = Vector3.ProjectOnPlane(controller.velocity, Vector3.up);

            Face(desired);
        }

        /// <summary>Desplaza al gato respetando colisiones (empujar, acompañar un mecanismo). Devuelve lo recorrido.</summary>
        public Vector3 MoveBy(Vector3 delta)
        {
            Vector3 before = transform.position;
            controller.Move(delta);
            return transform.position - before;
        }

        public void FaceTowards(Vector3 direction)
        {
            Vector3 flat = Vector3.ProjectOnPlane(direction, Vector3.up);
            if (flat.sqrMagnitude > 1e-4f) transform.rotation = Quaternion.LookRotation(flat, Vector3.up);
        }

        /// <summary>Recolocación directa (puntos de control, pruebas). No comprueba geometría.</summary>
        public void Teleport(Vector3 position, Quaternion rotation)
        {
            controller.enabled = false;
            transform.SetPositionAndRotation(position, rotation);
            planarVelocity = Vector3.zero;
            verticalVelocity = 0f;
            controller.enabled = true;
        }

        /// <summary>
        /// Convierte la entrada 2D en una dirección sobre el suelo: arriba es la parte superior
        /// de la pantalla, sin la inclinación vertical de la cámara (§10.2).
        /// </summary>
        public Vector3 WorldDirection(Vector2 stick)
        {
            (Vector3 forward, Vector3 right) = basisLatched ? (latchedForward, latchedRight) : BasisAxes();
            return Vector3.ClampMagnitude(forward * stick.y + right * stick.x, 1f);
        }

        (Vector3 forward, Vector3 right) BasisAxes()
        {
            Vector3 forward = Vector3.ProjectOnPlane(movementBasis.forward, Vector3.up);
            if (forward.sqrMagnitude < 1e-4f) forward = Vector3.ProjectOnPlane(movementBasis.up, Vector3.up);
            forward.Normalize();
            return (forward, Vector3.Cross(Vector3.up, forward));
        }

        /// <summary>
        /// Paso contextual sobre un borde marcado. No empieza si la llegada está ocupada:
        /// el jugador conserva el control y no atraviesa geometría (§10.5).
        /// </summary>
        public bool TryStepUp(Vector3 landing, float duration)
        {
            if (IsBusy || !IsSpaceFree(landing)) return false;
            scriptedMove = StartCoroutine(StepUpRoutine(landing, duration));
            return true;
        }

        /// <summary>Comprueba que la cápsula del gato cabe con los pies en <paramref name="feet"/>.</summary>
        public bool IsSpaceFree(Vector3 feet)
        {
            // Se deja libre la altura de un escalón: suelos y umbrales bajos no cuentan como obstáculo.
            float radius = controller.radius;
            Vector3 bottom = feet + Vector3.up * (radius + controller.stepOffset);
            Vector3 top = feet + Vector3.up * (controller.height - radius);
            int count = Physics.OverlapCapsuleNonAlloc(bottom, top, radius, overlapBuffer, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < count; i++)
            {
                if (!overlapBuffer[i].transform.IsChildOf(transform)) return false;
            }
            return true;
        }

        bool ReadRun(Vector3 desired)
        {
            if (!runToggle) return input.RunHeld;
            if (input.RunPressedThisFrame) runToggled = !runToggled;
            if (desired.sqrMagnitude < 0.01f) runToggled = false;
            return runToggled;
        }

        void Face(Vector3 direction)
        {
            if (direction.sqrMagnitude < 0.01f) return;
            Quaternion target = Quaternion.LookRotation(direction, Vector3.up);
            transform.rotation = Quaternion.RotateTowards(transform.rotation, target, turnSpeed * Time.deltaTime);
        }

        IEnumerator StepUpRoutine(Vector3 landing, float duration)
        {
            controller.enabled = false;
            planarVelocity = Vector3.zero;
            verticalVelocity = 0f;
            IsRunning = false;

            Vector3 start = transform.position;
            Quaternion startRotation = transform.rotation;
            Vector3 flat = Vector3.ProjectOnPlane(landing - start, Vector3.up);
            Quaternion endRotation = flat.sqrMagnitude > 1e-4f ? Quaternion.LookRotation(flat) : startRotation;

            // Primero sube y después avanza, para no rozar la arista con el cuerpo.
            for (float t = 0f; t < 1f; t += Time.deltaTime / duration)
            {
                float rise = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(t / 0.6f));
                float advance = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((t - 0.45f) / 0.55f));
                Vector3 position = Vector3.Lerp(start, landing, advance);
                position.y = Mathf.Lerp(start.y, landing.y, rise);
                transform.SetPositionAndRotation(position, Quaternion.Slerp(startRotation, endRotation, Mathf.Clamp01(t * 3f)));
                yield return null;
            }

            transform.SetPositionAndRotation(landing, endRotation);
            controller.enabled = true;
            scriptedMove = null;
        }
    }
}
