using System;
using System.Collections;
using System.Collections.Generic;
using ElBosque.Combat;
using UnityEngine;

namespace ElBosque.Player
{
    /// <summary>
    /// Desplazamiento bípedo del gato sobre un CharacterController (H01, H06).
    /// Marcha y carrera son las iniciales de §10.3 (2,2 y 3,8 m/s), que se ajustan probando. El resto del tacto está en
    /// <see cref="CatMoves.Locomotion"/>: arranca deprisa hasta la marcha y pasa a la carrera en ~0,3 s (la mezcla de los
    /// dos ciclos se ve), para al paso en 0,1 s y frena desde la carrera en ~0,2 s. Al paso la dirección sigue al stick casi
    /// al momento; a la carrera el cuerpo y el desplazamiento giran a su ritmo (un arco, no un trompo) y un giro cerrado
    /// frena. Media vuelta corriendo: pivota (frena, gira 180° y sale andando). Avisa de frenadas, pivotes y arranques a la
    /// carrera para el Animator y el polvo.
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    public class CatMotor : MonoBehaviour
    {
        [Header("Velocidad (m/s)")]
        [SerializeField] float walkSpeed = 2.2f;
        [SerializeField] float runSpeed = 3.8f;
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
        float manualTurnSinceLatch;

        float pivotTime = -1f;
        Quaternion pivotFrom;
        Quaternion pivotTo;
        Vector3 pivotDirection;
        bool brakeSignalled;
        bool runStartSignalled;

        /// <summary>Hay una animación de paso u otra acción guionizada en curso.</summary>
        public bool IsBusy => scriptedMove != null;
        /// <summary>Alguna acción (reparar, empujar) ha tomado el desplazamiento; la gravedad sigue activa.</summary>
        public bool IsLocked => locks.Count > 0;
        public bool IsRunning { get; private set; }
        public Vector3 PlanarVelocity => planarVelocity;
        /// <summary>Multiplicador de velocidad (umbrales de transición, §11.4).</summary>
        public float SpeedScale { get; set; } = 1f;
        public bool IsBasisLatched => basisLatched;
        public float WalkSpeed => walkSpeed;
        public float RunSpeed => runSpeed;
        /// <summary>Media vuelta corriendo en curso.</summary>
        public bool IsPivoting => pivotTime >= 0f;
        /// <summary>Grados de la última media vuelta, con signo: positivo, hacia la derecha (visto desde arriba).</summary>
        public float PivotTurn { get; private set; }

        /// <summary>Se suelta el stick corriendo: frenada.</summary>
        public event Action Braked;
        /// <summary>Media vuelta corriendo.</summary>
        public event Action Pivoted;
        /// <summary>Arranca a correr desde casi parado.</summary>
        public event Action RunStarted;
        public event Action Teleported;

        void Awake() => controller = GetComponent<CharacterController>();

        public void Lock(object owner) => locks.Add(owner);

        public void Unlock(object owner) => locks.Remove(owner);

        /// <summary>Hay un bloqueo de alguien distinto de <paramref name="owner"/>.</summary>
        public bool IsLockedByOther(object owner) => locks.Count > (locks.Contains(owner) ? 1 : 0);

        /// <summary>Se pierde la inercia (empieza una esquiva o un golpe: el desplazamiento lo pone la acción).</summary>
        public void ClearPlanarVelocity()
        {
            planarVelocity = Vector3.zero;
            pivotTime = -1f;
        }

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
            manualTurnSinceLatch = 0f;
            basisLatched = true;
        }

        // Una mirada horizontal deliberada termina la protección del rumbo al cruzar un umbral.
        public void TrackManualOrbit(float horizontalDegrees)
        {
            if (!basisLatched) return;
            manualTurnSinceLatch += horizontalDegrees;
            if (Mathf.Abs(manualTurnSinceLatch) >= 2f) basisLatched = false;
        }

        void Update()
        {
            if (IsBusy) return;
            float dt = Time.deltaTime;

            Vector2 stick = input.Move;
            if (basisLatched && (stick.sqrMagnitude < 0.04f || Vector2.Angle(stick, latchedStick) > 25f)) basisLatched = false;

            Vector3 desired = IsLocked ? Vector3.zero : WorldDirection(stick);
            bool wantsMove = desired.sqrMagnitude > 0.01f;
            IsRunning = ReadRun(desired) && wantsMove;
            float walk = walkSpeed * SpeedScale;
            float run = runSpeed * SpeedScale;
            float speed = planarVelocity.magnitude;
            float runFactor = Mathf.InverseLerp(walk, run, speed);

            if (IsLocked) pivotTime = -1f;
            if (pivotTime >= 0f) UpdatePivot(dt, wantsMove);
            else if (wantsMove && speed > CatMoves.Locomotion.PivotMinSpeed * SpeedScale && Vector3.Angle(Flat(transform.forward), desired) > CatMoves.Locomotion.PivotAngle)
                StartPivot(desired);
            else UpdateVelocity(desired, wantsMove, walk, run, speed, runFactor, dt);

            Signal(wantsMove, speed, walk);

            if (controller.isGrounded && verticalVelocity < 0f) verticalVelocity = -2f;
            verticalVelocity += gravity * dt;

            Vector3 before = transform.position;
            controller.Move((planarVelocity + Vector3.up * verticalVelocity) * dt);
            // Tras chocar con una pared no se conserva una velocidad que la geometría ya anuló. Se mide solo lo que movió este
            // Move: CharacterController.velocity también cuenta lo que otros movieron en el fotograma (el avance de un golpe, la
            // esquiva) y el gato se quedaría con esa inercia.
            if (dt > 0f) planarVelocity = Vector3.ProjectOnPlane((transform.position - before) / dt, Vector3.up);

            if (pivotTime < 0f) Face(desired, Mathf.Lerp(CatMoves.Locomotion.WalkTurnRate, CatMoves.Locomotion.RunTurnRate, runFactor), dt);
        }

        /// <summary>Velocidad y dirección por separado: la dirección gira a su ritmo y la rapidez acelera o frena con el suyo.</summary>
        void UpdateVelocity(Vector3 desired, bool wantsMove, float walk, float run, float speed, float runFactor, float dt)
        {
            float targetSpeed = desired.magnitude * (IsRunning ? run : walk);
            Vector3 heading = speed > 0.05f ? planarVelocity / speed : Flat(transform.forward).normalized;
            if (wantsMove)
            {
                Vector3 want = desired.normalized;
                // Desde casi parado sale directamente hacia el stick.
                if (speed < 0.3f) heading = want;
                else
                {
                    float rate = Mathf.Lerp(CatMoves.Locomotion.WalkHeadingRate, CatMoves.Locomotion.RunHeadingRate, runFactor);
                    heading = Vector3.RotateTowards(heading, want, rate * dt, 0f);
                }
                // A la carrera un giro cerrado cuesta velocidad.
                float sharp = Mathf.InverseLerp(30f, CatMoves.Locomotion.PivotAngle, Vector3.Angle(heading, want));
                targetSpeed *= Mathf.Lerp(1f, CatMoves.Locomotion.SharpTurnSpeed, sharp * runFactor);
            }
            else targetSpeed = 0f;

            float accel;
            if (targetSpeed > speed) accel = speed < walk - 0.05f ? CatMoves.Locomotion.StartAcceleration : CatMoves.Locomotion.RunAcceleration;
            else accel = speed > walk + 0.3f ? CatMoves.Locomotion.RunBrake : CatMoves.Locomotion.StopDeceleration;
            float newSpeed = Mathf.MoveTowards(speed, targetSpeed, accel * dt);
            planarVelocity = heading * newSpeed;
        }

        void StartPivot(Vector3 desired)
        {
            pivotTime = 0f;
            pivotDirection = desired.normalized;
            pivotFrom = transform.rotation;
            pivotTo = Quaternion.LookRotation(pivotDirection, Vector3.up);
            // El giro va por el lado más corto (Slerp): el mismo que da el ángulo con signo.
            PivotTurn = Vector3.SignedAngle(Flat(transform.forward), pivotDirection, Vector3.up);
            CombatLog.Add($"media vuelta corriendo a {planarVelocity.magnitude:0.00} m/s");
            Pivoted?.Invoke();
        }

        /// <summary>Frena en seco, gira 180° de forma lineal y sale andando en la dirección nueva.</summary>
        void UpdatePivot(float dt, bool wantsMove)
        {
            pivotTime += dt;
            float u = Mathf.Clamp01(pivotTime / CatMoves.Locomotion.PivotSeconds);
            transform.rotation = Quaternion.Slerp(pivotFrom, pivotTo, u);
            planarVelocity = Vector3.MoveTowards(planarVelocity, Vector3.zero, CatMoves.Locomotion.PivotBrake * dt);
            if (u < 1f) return;
            pivotTime = -1f;
            planarVelocity = wantsMove ? pivotDirection * CatMoves.Locomotion.PivotExitSpeed * SpeedScale : Vector3.zero;
        }

        void Signal(bool wantsMove, float speed, float walk)
        {
            if (wantsMove) brakeSignalled = false;
            else if (!brakeSignalled && !IsLocked && speed > CatMoves.Locomotion.BrakeEventSpeed * SpeedScale)
            {
                brakeSignalled = true;
                CombatLog.Add($"frenada desde {speed:0.00} m/s");
                Braked?.Invoke();
            }
            if (!wantsMove || speed > walk) runStartSignalled = false;
            else if (!runStartSignalled && IsRunning && speed < 0.5f)
            {
                runStartSignalled = true;
                RunStarted?.Invoke();
            }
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
            pivotTime = -1f;
            controller.enabled = true;
            Teleported?.Invoke();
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

        void Face(Vector3 direction, float degreesPerSecond, float dt)
        {
            if (direction.sqrMagnitude < 0.01f) return;
            Quaternion target = Quaternion.LookRotation(direction, Vector3.up);
            transform.rotation = Quaternion.RotateTowards(transform.rotation, target, degreesPerSecond * dt);
        }

        static Vector3 Flat(Vector3 v) => Vector3.ProjectOnPlane(v, Vector3.up);

        IEnumerator StepUpRoutine(Vector3 landing, float duration)
        {
            controller.enabled = false;
            planarVelocity = Vector3.zero;
            verticalVelocity = 0f;
            IsRunning = false;
            pivotTime = -1f;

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
