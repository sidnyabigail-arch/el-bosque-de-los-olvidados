using ElBosque.Resonance;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>
    /// Defensa automática de madera (C01.03, §3.6): se acerca despacio, anuncia un golpe frontal
    /// con una marca en el suelo y el sello encendido, golpea y se queda un buen rato desprotegida.
    /// Al vencerla se desarma: queda un mecanismo vacío, no un cuerpo.
    /// Mientras está preparada (antes de que el encuentro tenga la cámara estable) no hace daño.
    /// Si el encuentro se suspende, vuelve andando a su sitio y recupera la sujeción.
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    public class Corteza : MonoBehaviour, IResonant
    {
        public enum State { Dormant, Approach, Windup, Strike, Recovery, Stunned, Returning, Disarmed }

        [SerializeField] Health health;
        [Tooltip("Parte visual que se inclina al anunciar y al recuperarse.")]
        [SerializeField] Transform body;
        [Tooltip("Sello blanco que se enciende durante el aviso.")]
        [SerializeField] Renderer seal;
        [Tooltip("Marca en el suelo con el área del golpe frontal (§14.3).")]
        [SerializeField] GameObject telegraph;
        [Tooltip("Se activa al desarmarla (fragmento de soporte, C01.03).")]
        [SerializeField] GameObject dropOnDisarm;

        [Header("Patrón")]
        [SerializeField] float moveSpeed = 1.1f;
        [SerializeField] float turnSpeed = 200f;
        [Tooltip("Distancia a la que empieza a anunciar el golpe.")]
        [SerializeField] float engageDistance = 1.3f;
        [SerializeField] float windupSeconds = 0.8f;
        [SerializeField] float strikeSeconds = 0.2f;
        [SerializeField] float recoverySeconds = 1.3f;
        [Tooltip("Interrupción del pulso de resonancia si está acercándose o anunciando (§10.3).")]
        [SerializeField] float stunSeconds = 0.8f;
        [SerializeField] float strikeReach = 1.6f;
        [SerializeField] float strikeHalfWidth = 0.45f;
        [SerializeField] Color sealIdle = new Color(0.8f, 0.8f, 0.75f);
        [SerializeField] Color sealCharged = new Color(1f, 0.95f, 0.8f);

        State state = State.Dormant;
        float stateTime;
        bool struckThisSwing;
        Transform target;
        IDamageable targetHealth;
        Collider targetCollider;
        CharacterController controller;
        Vector3 homePosition;
        Quaternion homeRotation;
        float returnLimit;
        MaterialPropertyBlock sealBlock;

        public State Current => state;
        public bool IsDisarmed => state == State.Disarmed;
        public Health Health => health;
        /// <summary>Momento del primer golpe desde la última activación (para comprobar camera_safe).</summary>
        public float FirstStrikeTime { get; private set; } = -1f;

        void Awake()
        {
            controller = GetComponent<CharacterController>();
            homePosition = transform.position;
            homeRotation = transform.rotation;
            sealBlock = new MaterialPropertyBlock();
            health.Died += Disarm;
            SetTelegraph(false);
        }

        /// <summary>Queda visible y quieta, sin hacer daño, hasta <see cref="Activate"/>.</summary>
        public void Prepare(Transform player)
        {
            target = player;
            targetHealth = player.GetComponent<IDamageable>();
            targetCollider = player.GetComponent<Collider>();
            if (state != State.Disarmed) Enter(State.Dormant);
        }

        public void Activate()
        {
            if (state != State.Dormant) return;
            FirstStrikeTime = -1f;
            Enter(State.Approach);
        }

        /// <summary>Vuelve al estado inicial (reintento desde un punto de control, §12.4).</summary>
        public void ResetToStart()
        {
            controller.enabled = false;
            transform.SetPositionAndRotation(homePosition, homeRotation);
            controller.enabled = true;
            health.Restore();
            if (body != null) body.localRotation = Quaternion.identity;
            if (body != null) body.localScale = Vector3.one;
            if (dropOnDisarm != null) dropOnDisarm.SetActive(false);
            Enter(State.Dormant);
        }

        /// <summary>El encuentro se ha suspendido: deja de perseguir y vuelve a su sitio.</summary>
        public void ReturnHome()
        {
            if (state == State.Disarmed) return;
            if (body != null) body.localRotation = Quaternion.identity;
            // Margen por si algo le corta el paso: entonces reaparece en su sitio.
            returnLimit = Vector3.Distance(transform.position, homePosition) / moveSpeed + 2f;
            Enter(State.Returning);
        }

        /// <summary>Restaura una Corteza ya vencida (encuentro completado en una partida cargada).</summary>
        public void ForceDisarmed()
        {
            health.SetEmpty();
            Disarm();
        }

        void Update()
        {
            stateTime += Time.deltaTime;
            switch (state)
            {
                case State.Approach: UpdateApproach(); break;
                case State.Windup: UpdateWindup(); break;
                case State.Strike: UpdateStrike(); break;
                case State.Recovery: UpdateRecovery(); break;
                case State.Stunned:
                    if (stateTime >= stunSeconds) Enter(State.Approach);
                    break;
                case State.Returning: UpdateReturn(); break;
            }
        }

        void OnEnable() => Resonants.Register(this);

        void OnDisable() => Resonants.Unregister(this);

        public float ResonanceDistance(Vector3 origin) => Vector3.Distance(origin, transform.position + Vector3.up * 0.5f) - controller.radius;

        /// <summary>El pulso corta el aviso o el avance: la sujeción débil cede un momento.</summary>
        public void Resonate(ResonancePulse pulse)
        {
            if (state != State.Approach && state != State.Windup) return;
            if (body != null) body.localRotation = Quaternion.identity;
            Enter(State.Stunned);
        }

        void Enter(State next)
        {
            state = next;
            stateTime = 0f;
            SetTelegraph(next == State.Windup || next == State.Strike);
            SetSeal(next == State.Windup || next == State.Strike ? sealCharged * 2.5f : sealIdle * (next == State.Disarmed ? 0.15f : 0.6f));
        }

        void UpdateApproach()
        {
            Vector3 toTarget = Vector3.ProjectOnPlane(target.position - transform.position, Vector3.up);
            Face(toTarget);
            if (toTarget.magnitude <= engageDistance && FacingTarget(toTarget))
            {
                Enter(State.Windup);
                return;
            }
            controller.Move((toTarget.normalized * moveSpeed + Vector3.down * 2f) * Time.deltaTime);
        }

        void UpdateReturn()
        {
            Vector3 toHome = Vector3.ProjectOnPlane(homePosition - transform.position, Vector3.up);
            if (toHome.magnitude <= 0.1f || stateTime >= returnLimit)
            {
                ResetToStart();
                return;
            }
            Face(toHome);
            controller.Move((toHome.normalized * moveSpeed + Vector3.down * 2f) * Time.deltaTime);
        }

        void UpdateWindup()
        {
            // Se echa hacia atrás: el aviso se lee por la postura, el sello y la marca del suelo.
            float t = Mathf.Clamp01(stateTime / windupSeconds);
            if (body != null) body.localRotation = Quaternion.Euler(-18f * Mathf.SmoothStep(0f, 1f, t), 0f, 0f);
            if (t >= 1f)
            {
                struckThisSwing = false;
                Enter(State.Strike);
            }
        }

        void UpdateStrike()
        {
            float t = Mathf.Clamp01(stateTime / strikeSeconds);
            if (body != null) body.localRotation = Quaternion.Euler(Mathf.Lerp(-18f, 28f, t), 0f, 0f);
            if (!struckThisSwing && TargetInStrikeArea())
            {
                struckThisSwing = true;
                if (FirstStrikeTime < 0f) FirstStrikeTime = Time.time;
                targetHealth.TakeHit(new Hit { Source = gameObject, Direction = transform.forward, Amount = 1 });
            }
            if (t >= 1f) Enter(State.Recovery);
        }

        void UpdateRecovery()
        {
            // Recuperación larga e inclinada hacia delante: el momento de golpear.
            float t = Mathf.Clamp01(stateTime / recoverySeconds);
            if (body != null) body.localRotation = Quaternion.Euler(Mathf.Lerp(28f, 0f, Mathf.SmoothStep(0.6f, 1f, t)), 0f, 0f);
            if (t >= 1f) Enter(State.Approach);
        }

        void Disarm()
        {
            Enter(State.Disarmed);
            if (body != null)
            {
                body.localRotation = Quaternion.identity;
                body.localScale = new Vector3(1f, 0.55f, 1f);
            }
            if (dropOnDisarm != null) dropOnDisarm.SetActive(true);
        }

        bool TargetInStrikeArea()
        {
            if (targetCollider == null) return false;
            Vector3 local = transform.InverseTransformPoint(targetCollider.bounds.center);
            float radius = targetCollider.bounds.extents.x;
            return local.z > -radius && local.z < strikeReach + radius && Mathf.Abs(local.x) < strikeHalfWidth + radius;
        }

        bool FacingTarget(Vector3 toTarget) => Vector3.Angle(transform.forward, toTarget) < 20f;

        void Face(Vector3 direction)
        {
            if (direction.sqrMagnitude < 1e-4f) return;
            transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(direction), turnSpeed * Time.deltaTime);
        }

        void SetTelegraph(bool visible)
        {
            if (telegraph != null) telegraph.SetActive(visible);
        }

        void SetSeal(Color emission)
        {
            if (seal == null) return;
            seal.GetPropertyBlock(sealBlock, 0);
            sealBlock.SetColor("_EmissionColor", emission);
            seal.SetPropertyBlock(sealBlock, 0);
        }
    }
}
