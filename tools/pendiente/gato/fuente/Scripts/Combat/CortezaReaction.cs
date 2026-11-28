using ElBosque.Vfx;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>
    /// Cómo encaja una Corteza los golpes del gato y lo que se ve de sus ataques, sin tocar su lógica (mira su estado como
    /// CortezaAnimator y CortezaSounds). Lo añade <see cref="CombatFeel"/> al cargar la escena si falta.
    /// - Cada golpe la empuja lo que dice el golpe (<see cref="Hit.Knockback"/>: el remate, mucho más) con su
    ///   CharacterController, y la hace cabecear como madera golpeada: el golpe la echa atrás, el revés la retuerce hacia
    ///   un lado y el remate la tumba hacia atrás con un rebote largo. La postura del golpe ya está puesta en el fotograma
    ///   del contacto, para que se vea durante la parada de golpe. No corta sus ataques: solo el pulso los interrumpe (H07).
    /// - Astillas en el punto de contacto, más con el remate.
    /// - Aviso, raíces que salen, interrupción del pulso (con un tambaleo) y derrota: sus efectos en el momento del cambio. El
    ///   aviso se apaga en el acto si el ataque no llega a salir (el pulso lo corta): un aviso que sigue en el suelo diría que
    ///   el golpe viene.
    /// Se inclina el modelo (el hijo animado) desde su base, después de CortezaAnimator; en la Corteza de primitivas, el
    /// «Cuerpo». Si otro script ha vuelto a escribir la rotación, se parte de la suya: nada se acumula.
    /// </summary>
    [DefaultExecutionOrder(150)]
    [RequireComponent(typeof(Corteza))]
    public class CortezaReaction : MonoBehaviour
    {
        // Muelle de la inclinación: rígido y poco amortiguado (madera que vibra).
        const float Stiffness = 380f;
        const float Damping = 11f;
        const float KnockbackSeconds = 0.14f;
        /// <summary>Escala de las astillas por golpe de la cadena (golpe, revés, remate).</summary>
        static readonly float[] AstillasByChain = { 1f, 1.1f, 1.3f };

        static readonly float[] TiltByChain = { 7f, 8f, 17f };
        static readonly float[] TwistByChain = { 0f, 14f, 4f };

        Corteza corteza;
        CharacterController controller;
        Health health;
        Transform pivot;

        Corteza.State last;
        bool started;
        VfxHandle warning;

        // Inclinación en el mundo: hacia dónde (horizontal) y cuánto, y giro sobre la vertical.
        Vector3 tiltDirection = Vector3.forward;
        float tilt, tiltSpeed, twist, twistSpeed;
        Quaternion baseLocal = Quaternion.identity;
        Quaternion lastWritten = Quaternion.identity;
        bool applied;

        Vector3 pushDirection;
        float pushTotal, pushDone, pushTime = -1f;

        public int HitsReacted { get; private set; }

        void Awake()
        {
            corteza = GetComponent<Corteza>();
            controller = GetComponent<CharacterController>();
            health = corteza.Health;
            Animator animator = GetComponentInChildren<Animator>(true);
            pivot = animator != null ? animator.transform : transform.Find("Cuerpo");
        }

        void OnEnable()
        {
            started = false;
            if (health == null) return;
            health.Damaged += OnHit;
            health.Died += OnDied;
        }

        void OnDisable()
        {
            warning.StopImmediately();
            if (health == null) return;
            health.Damaged -= OnHit;
            health.Died -= OnDied;
        }

        void OnHit(Hit hit)
        {
            HitsReacted++;
            int chain = Mathf.Clamp(hit.Chain, 1, 3) - 1;
            Vector3 direction = Vector3.ProjectOnPlane(hit.Direction, Vector3.up);
            if (direction.sqrMagnitude < 1e-4f) direction = -transform.forward;
            direction.Normalize();

            // Retroceso: el que pide el golpe; uno de otro origen, un poco.
            pushDirection = direction;
            pushTotal = hit.Chain > 0 ? hit.Knockback : 0.08f;
            pushDone = 0f;
            pushTime = 0f;

            // La postura del golpe, ya en este fotograma, y un impulso para el rebote.
            tiltDirection = direction;
            float peak = TiltByChain[chain];
            tilt = peak * 0.7f;
            tiltSpeed = peak * 14f;
            // El revés viene de la izquierda del gato: retuerce hacia su derecha.
            float side = chain == 1 ? -1f : 1f;
            twist = TwistByChain[chain] * side * 0.7f;
            twistSpeed = TwistByChain[chain] * side * 12f;

            Vector3 point = hit.HasPoint ? hit.Point : transform.position + Vector3.up * 0.6f;
            // Astillas a la escala del gato (0,85 m): con ×1,8 el remate las sacaba de hasta 0,45 m.
            Vfx.Vfx.Play(VfxKey.CortezaAstillas, point, direction, AstillasByChain[chain]);
            CombatLog.Add($"{name} encaja el golpe {chain + 1}: retrocede {pushTotal:0.00} m, se inclina {peak:0} grados (vida {health.Current})");
        }

        void OnDied() => Vfx.Vfx.Play(VfxKey.CortezaDerrota, transform.position + Vector3.up * 0.6f, transform.forward);

        void Update()
        {
            Corteza.State state = corteza.Current;
            if (!started)
            {
                started = true;
                last = state;
            }
            else if (state != last)
            {
                // Lo que no sea golpear corta el aviso (interrumpida, vuelta a casa, reintento).
                if (last == Corteza.State.Windup && state != Corteza.State.Strike) warning.StopImmediately();
                last = state;
                bool sweep = corteza.CurrentPattern == Corteza.Pattern.Sweep;
                Vector3 front = transform.position + transform.forward * (sweep ? 0.8f : 0.9f);
                switch (state)
                {
                    case Corteza.State.Windup:
                        // Con la duración real del aviso, para que su borde se cierre en el momento del golpe (en el aviso no se
                        // mueve); con el asa se apaga si el pulso corta el ataque. Raíces: centro de la franja; barrido: sus pies.
                        warning.StopImmediately();
                        warning = sweep
                            ? Vfx.Vfx.PlayFor(VfxKey.CortezaAvisoBarrido, transform.position, transform.forward, corteza.WindupDuration)
                            : Vfx.Vfx.PlayFor(VfxKey.CortezaAviso, transform.position + transform.forward * 0.9f, transform.forward, corteza.WindupDuration);
                        break;
                    case Corteza.State.Strike:
                        Vfx.Vfx.Play(VfxKey.CortezaRaizSale, front, transform.forward, sweep ? 1.2f : 1f);
                        break;
                    case Corteza.State.Stunned:
                        // El pulso cortó la sujeción: se tambalea, y se ve dónde.
                        Vfx.Vfx.Play(VfxKey.PulsoInterrumpe, transform.position + Vector3.up * 0.6f, transform.forward);
                        tiltDirection = -transform.forward;
                        tilt = 6f;
                        tiltSpeed = 40f;
                        twistSpeed = 160f;
                        CombatLog.Add($"{name} interrumpida por el pulso");
                        break;
                }
            }

            if (pushTime < 0f) return;
            pushTime += Time.deltaTime;
            float u = Mathf.Clamp01(pushTime / KnockbackSeconds);
            float want = pushTotal * (1f - (1f - u) * (1f - u));
            float length = want - pushDone;
            pushDone = want;
            if (length > 1e-5f && controller != null && controller.enabled) controller.Move(pushDirection * length);
            if (u >= 1f) pushTime = -1f;
        }

        void LateUpdate()
        {
            if (pivot == null) return;
            float dt = Time.deltaTime;
            // Muelle amortiguado hacia 0 (semiimplícito: estable con fotogramas largos).
            tiltSpeed += (-Stiffness * tilt - Damping * tiltSpeed) * dt;
            tilt += tiltSpeed * dt;
            twistSpeed += (-Stiffness * twist - Damping * twistSpeed) * dt;
            twist += twistSpeed * dt;

            // Lo que otro escribió este fotograma manda; si nadie la tocó, se quita lo nuestro del anterior.
            Quaternion current = pivot.localRotation;
            if (!applied || current != lastWritten) baseLocal = current;
            bool resting = Mathf.Abs(tilt) < 0.05f && Mathf.Abs(tiltSpeed) < 0.5f && Mathf.Abs(twist) < 0.05f && Mathf.Abs(twistSpeed) < 0.5f;
            if (resting)
            {
                tilt = tiltSpeed = twist = twistSpeed = 0f;
                if (applied) pivot.localRotation = baseLocal;
                applied = false;
                return;
            }
            pivot.localRotation = baseLocal;
            Vector3 axis = Vector3.Cross(Vector3.up, tiltDirection);
            Quaternion world = Quaternion.AngleAxis(tilt, axis) * Quaternion.AngleAxis(twist, Vector3.up);
            pivot.rotation = world * pivot.rotation;
            lastWritten = pivot.localRotation;
            applied = true;
        }
    }
}
