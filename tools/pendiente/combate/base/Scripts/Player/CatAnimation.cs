using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Resonance;
using UnityEngine;

namespace ElBosque.Player
{
    /// <summary>
    /// Traduce el estado del gato a su Animator (§14.1): reposo, caminar y correr según la velocidad;
    /// empujar y alcanzar mientras duran; y ataque, esquiva, impacto, usar objeto, resonar y paso
    /// contextual cuando ocurren. Al empezar la noche y al amanecer se despereza. La animación no
    /// mueve al gato: el desplazamiento sigue siendo de CatMotor.
    /// En ISO el juego tiene que parecer 2D dibujado: la animación avanza a pocos dibujos por segundo y
    /// el gato se orienta en 8 direcciones respecto a la cámara, como un sprite. Durante las
    /// transiciones y en TER e INS vuelve a ser continua: ahí es donde se descubre el volumen.
    /// </summary>
    [DefaultExecutionOrder(100)]
    public class CatAnimation : MonoBehaviour
    {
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
        [Tooltip("El modelo: se gira por separado para orientarse en 8 direcciones en ISO.")]
        [SerializeField] Transform visual;
        [Tooltip("Dibujos por segundo en ISO.")]
        [SerializeField] float drawingsPerSecond = 12f;
        [SerializeField] float facingStep = 45f;
        [Tooltip("Suavizado de la velocidad que mezcla reposo, caminar y correr.")]
        [SerializeField] float speedDamping = 0.08f;
        [SerializeField] string[] wakeFlags = { "noche", "amanecer" };

        int swings;
        int pulses;
        bool wasDodging;
        bool wasStepping;
        bool[] wakeSeen;
        float pending;

        bool Drawn => director.Target == CameraDirector.Mode.Iso && !director.IsTransitioning;

        void Awake() => animator.keepAnimatorStateOnDisable = true;

        void Start()
        {
            swings = combat.SwingsStarted;
            pulses = pulse.PulsesFired;
            // Lo que ya pasó antes de cargar no se vuelve a animar.
            wakeSeen = new bool[wakeFlags.Length];
            for (int i = 0; i < wakeFlags.Length; i++) wakeSeen[i] = GameState.HasFlag(wakeFlags[i]);
        }

        void OnEnable()
        {
            health.Damaged += OnDamaged;
            interactor.Interacted += OnInteracted;
        }

        void OnDisable()
        {
            health.Damaged -= OnDamaged;
            interactor.Interacted -= OnInteracted;
        }

        void Update()
        {
            animator.SetFloat(Speed, motor.PlanarVelocity.magnitude, speedDamping, Time.deltaTime);
            animator.SetBool(Pushing, interactor.ActiveSession is RailPushable);
            animator.SetBool(Holding, interactor.IsHolding);

            if (combat.SwingsStarted != swings)
            {
                swings = combat.SwingsStarted;
                animator.SetTrigger(Attack);
            }
            if (combat.IsDodging && !wasDodging) animator.SetTrigger(Dodge);
            wasDodging = combat.IsDodging;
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

            Advance();
        }

        /// <summary>En ISO, el Animator solo avanza en cada dibujo; fuera de ISO, cada fotograma.</summary>
        void Advance()
        {
            if (!Drawn)
            {
                animator.enabled = true;
                pending = 0f;
                visual.localRotation = Quaternion.identity;
                return;
            }
            animator.enabled = false;
            pending += Time.deltaTime;
            if (pending < 1f / drawingsPerSecond) return;
            animator.Update(pending);
            pending = 0f;
            // La orientación cambia solo con el dibujo, en pasos respecto a la cámara.
            float cameraYaw = director.transform.eulerAngles.y;
            float yaw = transform.eulerAngles.y;
            float snapped = cameraYaw + Mathf.Round(Mathf.DeltaAngle(cameraYaw, yaw) / facingStep) * facingStep;
            visual.localRotation = Quaternion.Euler(0f, Mathf.DeltaAngle(yaw, snapped), 0f);
        }

        void OnDamaged(Hit hit) => animator.SetTrigger(Impact);

        void OnInteracted(IInteractable target)
        {
            // Empujar tiene su propio ciclo; el resto alcanza el objeto con la mano.
            if (!(target is RailPushable)) animator.SetTrigger(Use);
        }
    }
}
