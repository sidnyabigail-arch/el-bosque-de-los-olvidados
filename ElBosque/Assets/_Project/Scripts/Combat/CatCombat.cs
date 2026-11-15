using System.Collections.Generic;
using ElBosque.Cameras;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>
    /// Ataque ligero y esquiva del gato (H04, H05; §10.3, §10.7). Solo en ISO y con el encuadre
    /// estable. El gato sigue desplazándose a su velocidad mientras golpea. Un ataque termina su
    /// recuperación antes de esquivar, pero una esquiva pulsada en sus últimos 0,12 s se ejecuta al
    /// acabar. La esquiva es invulnerable mientras dura el desplazamiento, respeta colisiones y se
    /// detiene ante una pared.
    /// </summary>
    public class CatCombat : MonoBehaviour
    {
        [SerializeField] PlayerInputReader input;
        [SerializeField] CatMotor motor;
        [SerializeField] Health health;
        [SerializeField] CameraDirector director;
        [Tooltip("Destello del golpe; se muestra solo en la ventana activa.")]
        [SerializeField] GameObject slashVisual;

        [Header("Ataque ligero")]
        [SerializeField] float attackSeconds = 0.30f;
        [SerializeField] Vector2 attackActive = new Vector2(0.08f, 0.14f);
        [SerializeField] float attackReach = 0.8f;
        [SerializeField] float attackHalfWidth = 0.4f;
        [SerializeField] LayerMask hitMask = ~0;

        [Header("Esquiva")]
        [SerializeField] float dodgeDistance = 1.2f;
        [SerializeField] float dodgeSeconds = 0.35f;
        [SerializeField] float dodgeRecovery = 0.35f;
        [SerializeField] float inputBuffer = 0.12f;

        enum State { Ready, Attacking, Dodging, DodgeRecovery }

        State state;
        float stateTime;
        float dodgeBufferedUntil = -1f;
        Vector3 dodgeDirection;
        float dodgeTravelled;
        readonly HashSet<IDamageable> struck = new HashSet<IDamageable>();
        readonly Collider[] overlap = new Collider[16];

        public bool IsAttacking => state == State.Attacking;
        public bool IsDodging => state == State.Dodging;
        /// <summary>Invulnerable durante todo el desplazamiento de la esquiva.</summary>
        public bool IsInvulnerable => state == State.Dodging;
        public int SwingsStarted { get; private set; }

        void Awake() => health.Invulnerable = () => IsInvulnerable;

        bool CanAct => input.IsGameplay && director.Target == CameraDirector.Mode.Iso && director.IsCameraSafe
            && !motor.IsBusy && !motor.IsLockedByOther(this) && health.IsAlive;

        void Update()
        {
            stateTime += Time.deltaTime;
            if (input.DodgePressedThisFrame) dodgeBufferedUntil = Time.time + inputBuffer;

            switch (state)
            {
                case State.Ready:
                    if (!CanAct) return;
                    if (Time.time <= dodgeBufferedUntil) StartDodge();
                    else if (input.AttackPressedThisFrame) StartAttack();
                    break;
                case State.Attacking:
                    UpdateAttack();
                    break;
                case State.Dodging:
                    UpdateDodge();
                    break;
                case State.DodgeRecovery:
                    // Se puede caminar, pero no encadenar otra esquiva; atacar sí.
                    if (stateTime >= dodgeRecovery) Enter(State.Ready);
                    else if (CanAct && input.AttackPressedThisFrame) StartAttack();
                    break;
            }
        }

        /// <summary>Corta cualquier acción en curso (derrota, reinicio).</summary>
        public void Cancel()
        {
            dodgeBufferedUntil = -1f;
            Enter(State.Ready);
        }

        void Enter(State next)
        {
            state = next;
            stateTime = 0f;
            // Solo la esquiva toma el desplazamiento; al golpear se sigue caminando o corriendo.
            bool locked = next == State.Dodging;
            if (locked) motor.Lock(this);
            else motor.Unlock(this);
            if (slashVisual != null) slashVisual.SetActive(false);
        }

        // ---------- ataque ----------

        void StartAttack()
        {
            Vector3 aim = motor.WorldDirection(input.Move);
            if (aim.sqrMagnitude > 0.04f) motor.FaceTowards(aim);
            struck.Clear();
            SwingsStarted++;
            Enter(State.Attacking);
        }

        void UpdateAttack()
        {
            if (stateTime < attackActive.x)
            {
                // Preparación: el golpe aún no alcanza.
            }
            else if (stateTime <= attackActive.y)
            {
                if (slashVisual != null) slashVisual.SetActive(true);
                StrikeInFront();
            }
            else if (slashVisual != null && slashVisual.activeSelf)
            {
                slashVisual.SetActive(false);
            }

            if (stateTime >= attackSeconds) Enter(State.Ready);
        }

        void StrikeInFront()
        {
            Vector3 center = transform.position + transform.forward * (attackReach * 0.5f) + Vector3.up * 0.45f;
            var halfExtents = new Vector3(attackHalfWidth, 0.45f, attackReach * 0.5f);
            int count = Physics.OverlapBoxNonAlloc(center, halfExtents, overlap, transform.rotation, hitMask, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < count; i++)
            {
                IDamageable target = overlap[i].GetComponentInParent<IDamageable>();
                if (target == null || ReferenceEquals(target, health) || !target.IsAlive) continue;
                // Un golpe por objetivo y ataque, aunque la ventana dure varios fotogramas.
                if (!struck.Add(target)) continue;
                target.TakeHit(new Hit { Source = gameObject, Direction = transform.forward, Amount = 1 });
            }
        }

        // ---------- esquiva ----------

        void StartDodge()
        {
            dodgeBufferedUntil = -1f;
            Vector3 wish = motor.WorldDirection(input.Move);
            // Sin dirección se retrocede: recolocarse sin dar la espalda al peligro.
            dodgeDirection = wish.sqrMagnitude > 0.04f ? wish.normalized : -transform.forward;
            dodgeTravelled = 0f;
            Enter(State.Dodging);
        }

        void UpdateDodge()
        {
            float t = Mathf.Clamp01(stateTime / dodgeSeconds);
            // Salida rápida y frenada al final.
            float target = dodgeDistance * (1f - (1f - t) * (1f - t));
            float step = target - dodgeTravelled;
            if (step > 0f)
            {
                Vector3 moved = motor.MoveBy(dodgeDirection * step);
                float along = Vector3.Dot(moved, dodgeDirection);
                dodgeTravelled += step;
                // Una pared detiene la esquiva en lugar de deslizar al gato a lo largo de ella.
                if (along < step * 0.5f)
                {
                    Enter(State.DodgeRecovery);
                    return;
                }
            }
            if (t >= 1f) Enter(State.DodgeRecovery);
        }

        void OnDrawGizmosSelected()
        {
            Gizmos.color = new Color(1f, 0.7f, 0.2f, 0.5f);
            Gizmos.matrix = Matrix4x4.TRS(transform.position + transform.forward * (attackReach * 0.5f) + Vector3.up * 0.45f, transform.rotation, Vector3.one);
            Gizmos.DrawWireCube(Vector3.zero, new Vector3(attackHalfWidth * 2f, 0.9f, attackReach));
        }
    }
}
