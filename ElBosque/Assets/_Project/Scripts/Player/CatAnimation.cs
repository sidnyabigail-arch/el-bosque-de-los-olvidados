using System.Collections.Generic;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Resonance;
using UnityEngine;

namespace ElBosque.Player
{
    /// <summary>
    /// Traduce el estado del gato a su Animator (§14.1). La animación no mueve al gato: el desplazamiento sigue siendo de
    /// CatMotor y CatCombat.
    /// - Locomoción: «Velocidad» mezcla reposo, marcha y carrera de forma continua (el árbol de CharacterImport ajusta cada
    ///   ciclo al ritmo de sus apoyos); girando en el sitio recibe una velocidad pequeña para que los pies den pasitos.
    /// - Golpes de la cadena, esquiva (adelante o atrás), golpe recibido y derrota: cada uno su estado (tabla de clips de
    ///   <see cref="CatMoves"/>), puesto en el fotograma en que empieza; al terminar se vuelve a la locomoción. Con un
    ///   controlador antiguo, sin esos estados, los disparadores de siempre (Ataque, Esquiva, Impacto).
    /// - Media vuelta corriendo («Giro» hacia la izquierda y su espejo «GiroDerecha»), frenada («Frenada») y arranque a la
    ///   carrera («ArranqueCarrera»), si el controlador los tiene.
    /// - El cuerpo se inclina con la aceleración: adelante al arrancar, atrás al frenar y hacia dentro al girar corriendo; y
    ///   un poco hacia el golpe en la cadena. Se inclina el modelo desde los pies.
    /// - Empujar y alcanzar mientras duran; usar objeto, resonar, paso contextual y despertar, con sus disparadores.
    /// Desde 2026-11-16 la isométrica ya no imita el pixel art: la animación es continua también en ISO. La ruta antigua (pocos
    /// dibujos por segundo y 8 direcciones respecto a la cámara) queda con <see cref="steppedInIso"/>.
    /// </summary>
    [DefaultExecutionOrder(100)]
    public class CatAnimation : MonoBehaviour
    {
        const string LocomotionName = "Locomoción";
        static readonly int Speed = Animator.StringToHash("Velocidad");
        static readonly int Pushing = Animator.StringToHash("Empujando");
        static readonly int Holding = Animator.StringToHash("Sosteniendo");
        static readonly int Attack = Animator.StringToHash("Ataque");
        static readonly int Dodge = Animator.StringToHash("Esquiva");
        static readonly int Impact = Animator.StringToHash("Impacto");
        static readonly int Use = Animator.StringToHash("Usar");
        static readonly int Resonate = Animator.StringToHash("Resonar");
        static readonly int StepUp = Animator.StringToHash("Subir");
        static readonly int Wake = Animator.StringToHash("Despertar");

        [SerializeField] Animator animator;
        [SerializeField] CatMotor motor;
        [SerializeField] CatCombat combat;
        [SerializeField] Health health;
        [SerializeField] ResonancePulse pulse;
        [SerializeField] Interactor interactor;
        [SerializeField] CameraDirector director;
        [Tooltip("El modelo: se inclina con la aceleración (y, con steppedInIso, se gira por separado en 8 direcciones).")]
        [SerializeField] Transform visual;
        [Tooltip("ISO a saltos, como un sprite: pocos dibujos por segundo y 8 direcciones. Apagado (lo vigente): continuo.")]
        [SerializeField] bool steppedInIso;
        [Tooltip("Dibujos por segundo en ISO con steppedInIso.")]
        [SerializeField] float drawingsPerSecond = 12f;
        [SerializeField] float facingStep = 45f;
        [Tooltip("Suavizado de la velocidad que mezcla reposo, caminar y correr.")]
        [SerializeField] float speedDamping = 0.08f;
        [SerializeField] string[] wakeFlags = { "noche", "amanecer" };

        enum Action { None, Attack, Dodge, Hurt, Defeat, Pivot, Brake, RunStart }

        readonly Dictionary<string, bool> hasState = new Dictionary<string, bool>();
        Action action;
        float actionUntil;
        int pulses;
        bool wasStepping;
        bool[] wakeSeen;
        float pending;

        Vector3 lastVelocity;
        Vector3 smoothedAccel;
        float pitch, pitchSpeed, roll, rollSpeed;
        float lastYaw;
        float previousSpeed;

        /// <summary>Estado de acción que puso este componente (pruebas): «» si va la locomoción.</summary>
        public string CurrentAction { get; private set; } = "";
        public float LeanPitch => pitch;
        public float LeanRoll => roll;

        bool Drawn => steppedInIso && director.Target == CameraDirector.Mode.Iso && !director.IsTransitioning;

        void Awake()
        {
            animator.keepAnimatorStateOnDisable = true;
            if (!TryGetComponent<CatScarfMotion>(out var scarf)) scarf = gameObject.AddComponent<CatScarfMotion>();
            scarf.Bind(animator, motor, director);
        }

        void Start()
        {
            pulses = pulse.PulsesFired;
            lastYaw = transform.eulerAngles.y;
            // Lo que ya pasó antes de cargar no se vuelve a animar.
            wakeSeen = new bool[wakeFlags.Length];
            for (int i = 0; i < wakeFlags.Length; i++) wakeSeen[i] = GameState.HasFlag(wakeFlags[i]);
        }

        void OnEnable()
        {
            health.Died += OnDied;
            interactor.Interacted += OnInteracted;
            if (combat != null)
            {
                combat.AttackStarted += OnAttackStarted;
                combat.DodgeStarted += OnDodgeStarted;
                combat.HurtStarted += OnHurt;
            }
            else health.Damaged += OnHurt;
            motor.Pivoted += OnPivoted;
            motor.Braked += OnBraked;
            motor.RunStarted += OnRunStarted;
        }

        void OnDisable()
        {
            health.Died -= OnDied;
            interactor.Interacted -= OnInteracted;
            if (combat != null)
            {
                combat.AttackStarted -= OnAttackStarted;
                combat.DodgeStarted -= OnDodgeStarted;
                combat.HurtStarted -= OnHurt;
            }
            else health.Damaged -= OnHurt;
            motor.Pivoted -= OnPivoted;
            motor.Braked -= OnBraked;
            motor.RunStarted -= OnRunStarted;
        }

        void Update()
        {
            float dt = Time.deltaTime;
            float speed = motor.PlanarVelocity.magnitude;
            float yaw = transform.eulerAngles.y;
            float yawRate = dt > 1e-5f ? Mathf.Abs(Mathf.DeltaAngle(lastYaw, yaw)) / dt : 0f;
            lastYaw = yaw;
            float paced = speed;
            // Girando en el sitio los pies dan pasitos en vez de pivotar como un trompo.
            if (action == Action.None && speed < 0.6f && yawRate > 240f && !motor.IsBusy) paced = Mathf.Max(paced, CatMoves.Locomotion.TurnStepSpeed);
            animator.SetFloat(Speed, paced, speedDamping, dt);
            animator.SetBool(Pushing, interactor.ActiveSession is RailPushable);
            animator.SetBool(Holding, interactor.IsHolding);

            UpdateAction(speed);
            previousSpeed = speed;

            if (pulse.PulsesFired != pulses)
            {
                pulses = pulse.PulsesFired;
                animator.SetTrigger(Resonate);
            }
            if (motor.IsBusy && !wasStepping) animator.SetTrigger(StepUp);
            wasStepping = motor.IsBusy;

            for (int i = 0; i < wakeFlags.Length; i++)
            {
                if (wakeSeen[i] || !GameState.HasFlag(wakeFlags[i])) continue;
                wakeSeen[i] = true;
                animator.SetTrigger(Wake);
            }

            Advance(dt, speed);
        }

        // ---------- acciones ----------

        void UpdateAction(float speed)
        {
            switch (action)
            {
                case Action.Attack:
                    if (combat == null || !combat.IsAttacking) EndAction(0.12f);
                    break;
                case Action.Dodge:
                    if (combat == null || !combat.IsDodging) EndAction(0.10f);
                    break;
                case Action.Hurt:
                    if (combat == null ? Time.time >= actionUntil : !combat.IsHurt) EndAction(0.12f);
                    break;
                case Action.Defeat:
                    // Vuelve en negro (EncounterController): sin fundido.
                    if (health.IsAlive)
                    {
                        action = Action.None;
                        CurrentAction = "";
                        animator.Play(LocomotionName, 0, 0f);
                    }
                    break;
                case Action.Pivot:
                    if (Time.time >= actionUntil) EndAction(0.08f);
                    break;
                case Action.RunStart:
                    if (!motor.IsRunning || Time.time >= actionUntil) EndAction(0.08f);
                    break;
                case Action.Brake:
                    // Si vuelve a andar a mitad de la frenada, la locomoción manda.
                    if (Time.time >= actionUntil || (speed > 0.8f && speed > previousSpeed + 1e-3f)) EndAction(0.10f);
                    break;
            }
        }

        void OnAttackStarted(CatMoves.Attack move, int step)
        {
            if (!Play(move.State, Action.Attack, step == 0 ? 0.05f : 0.04f, float.PositiveInfinity)) animator.SetTrigger(Attack);
        }

        void OnDodgeStarted(bool backward)
        {
            string state = backward ? CatMoves.Dodge.BackwardState : CatMoves.Dodge.ForwardState;
            if (!Play(state, Action.Dodge, 0.03f, float.PositiveInfinity)) animator.SetTrigger(Dodge);
        }

        void OnHurt(Hit hit)
        {
            if (!Play(CatMoves.Hurt.State, Action.Hurt, 0.03f, CatMoves.Hurt.HitStun)) animator.SetTrigger(Impact);
        }

        void OnDied() => Play(CatMoves.Defeat.State, Action.Defeat, 0.25f, float.PositiveInfinity);

        void OnPivoted()
        {
            if (action != Action.None && action != Action.Brake) return;
            // «Giro» está animado hacia la izquierda; hacia la derecha, su espejo (si el controlador lo tiene).
            string state = motor.PivotTurn > 0f && Has(CatMoves.Locomotion.PivotRightState) ? CatMoves.Locomotion.PivotRightState : CatMoves.Locomotion.PivotState;
            Play(state, Action.Pivot, 0.05f, CatMoves.Locomotion.PivotSeconds);
        }

        void OnBraked()
        {
            if (action == Action.None) Play(CatMoves.Locomotion.BrakeState, Action.Brake, 0.10f, CatMoves.Locomotion.BrakeSeconds);
        }

        void OnRunStarted()
        {
            if (action == Action.None) Play(CatMoves.Locomotion.RunStartState, Action.RunStart, 0.06f, CatMoves.Locomotion.RunStartSeconds);
        }

        /// <summary>Pone un estado del controlador; false si este controlador no lo tiene.</summary>
        bool Play(string state, Action kind, float fade, float seconds)
        {
            if (!Has(state)) return false;
            animator.CrossFadeInFixedTime(state, fade, 0, 0f);
            action = kind;
            actionUntil = Time.time + seconds;
            CurrentAction = state;
            return true;
        }

        void EndAction(float fade)
        {
            action = Action.None;
            CurrentAction = "";
            if (Has(LocomotionName)) animator.CrossFadeInFixedTime(LocomotionName, fade, 0);
        }

        bool Has(string state)
        {
            if (animator.runtimeAnimatorController == null || !animator.isInitialized) return false;
            if (hasState.TryGetValue(state, out bool known)) return known;
            bool has = animator.HasState(0, Animator.StringToHash(state)) || animator.HasState(0, Animator.StringToHash("Base Layer." + state));
            hasState[state] = has;
            return has;
        }

        // ---------- avance e inclinación ----------

        /// <summary>Continuo, con la inclinación del cuerpo; con steppedInIso, en ISO solo avanza en cada dibujo.</summary>
        void Advance(float dt, float speed)
        {
            if (!Drawn)
            {
                animator.enabled = true;
                pending = 0f;
                Lean(dt, speed);
                return;
            }
            animator.enabled = false;
            pending += dt;
            if (pending < 1f / drawingsPerSecond) return;
            animator.Update(pending);
            pending = 0f;
            // La orientación cambia solo con el dibujo, en pasos respecto a la cámara.
            float cameraYaw = director.transform.eulerAngles.y;
            float yaw = transform.eulerAngles.y;
            float snapped = cameraYaw + Mathf.Round(Mathf.DeltaAngle(cameraYaw, yaw) / facingStep) * facingStep;
            visual.localRotation = Quaternion.Euler(0f, Mathf.DeltaAngle(yaw, snapped), 0f);
        }

        void Lean(float dt, float speed)
        {
            if (dt <= 1e-5f) return;
            Vector3 velocity = motor.PlanarVelocity;
            Vector3 accel = (velocity - lastVelocity) / dt;
            lastVelocity = velocity;
            bool free = action == Action.None || action == Action.Brake || action == Action.Pivot || action == Action.RunStart;
            if (!free || motor.IsBusy) accel = Vector3.zero;
            smoothedAccel = Vector3.Lerp(smoothedAccel, accel, 1f - Mathf.Exp(-dt / 0.05f));

            float runFactor = Mathf.InverseLerp(motor.WalkSpeed, motor.RunSpeed, speed);
            float forwardAccel = Vector3.Dot(smoothedAccel, transform.forward);
            float sideAccel = Vector3.Dot(smoothedAccel, transform.right);
            float pitchTarget = Mathf.Clamp(forwardAccel * CatMoves.Locomotion.PitchPerAccel, -CatMoves.Locomotion.MaxPitchBack, CatMoves.Locomotion.MaxPitchForward);
            float rollTarget = Mathf.Clamp(-sideAccel * CatMoves.Locomotion.RollPerAccel * runFactor, -CatMoves.Locomotion.MaxRoll, CatMoves.Locomotion.MaxRoll);

            // En la cadena el cuerpo va hacia el golpe; el remate, con todo el peso.
            CatMoves.Attack move = combat != null ? combat.CurrentAttack : null;
            if (move != null)
            {
                float t = combat.ActionTime;
                float into = move.GroundSlam ? 10f : 4f;
                float rise = Mathf.InverseLerp(move.ActiveStart - 0.06f, move.ActiveStart, t);
                float fall = 1f - Mathf.InverseLerp(move.ActiveEnd, move.ActiveEnd + (move.GroundSlam ? 0.25f : 0.12f), t);
                pitchTarget = into * Mathf.Min(rise, fall);
                rollTarget = 0f;
            }

            pitch = Mathf.SmoothDamp(pitch, pitchTarget, ref pitchSpeed, CatMoves.Locomotion.LeanSmoothing, Mathf.Infinity, dt);
            roll = Mathf.SmoothDamp(roll, rollTarget, ref rollSpeed, CatMoves.Locomotion.LeanSmoothing, Mathf.Infinity, dt);
            visual.localRotation = Quaternion.Euler(pitch, 0f, roll);
        }

        void OnInteracted(IInteractable target)
        {
            // La sesión de empuje y el ascenso del motor ya activan su propia animación.
            if (!motor.IsBusy && !(target is RailPushable)) animator.SetTrigger(Use);
        }
    }
}
