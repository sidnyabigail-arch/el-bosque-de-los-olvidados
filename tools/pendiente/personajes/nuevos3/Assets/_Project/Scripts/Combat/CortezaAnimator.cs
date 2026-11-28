using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>
    /// Anima la Corteza modelada (Art/Personajes/fbx/Corteza.fbx) a partir del estado público de <see cref="Corteza"/>, sin
    /// tocar su script: Latente (Dormant), Emerger al salir del mojón, Caminar (Approach y Returning), Cargar, Golpe,
    /// Recuperar, Aturdida y Desarmada, que se queda en su último dibujo. Los estados del Animator se llaman como los clips
    /// (EditorTools.NpcImport) y se eligen desde aquí: Golpe tras Cargar y Recuperar tras Golpe entran sin fundido, porque
    /// cada clip empieza en la última pose del anterior; el resto, con un fundido corto.
    /// Corteza.cs sigue moviendo, inclinando, aplastando y ocultando «Cuerpo»; el modelo cuelga de él en «Visual», y aquí se
    /// anula la inclinación y el aplastado (los clips ya traen esas posturas). La subida del mojón sí se conserva.
    /// Una Corteza ya vencida al cargar la partida (ForceDisarmed, que no avisa por Health.Died) aparece directamente en el
    /// último dibujo de Desarmada, sin animar. La pausa (timeScale 0) congela el Animator igual que la lógica.
    /// </summary>
    [DefaultExecutionOrder(100)]
    [RequireComponent(typeof(Corteza))]
    public class CortezaAnimator : MonoBehaviour
    {
        public const string Dormant = "Latente";
        public const string Emerge = "Emerger";
        public const string Walk = "Caminar";
        public const string Windup = "Cargar";
        public const string Strike = "Golpe";
        public const string Recovery = "Recuperar";
        public const string Stunned = "Aturdida";
        public const string Disarmed = "Desarmada";
        static readonly int StepRate = Animator.StringToHash("Paso");

        [SerializeField] Corteza corteza;
        [SerializeField] Animator animator;
        [Tooltip("El «Cuerpo» que mueve Corteza.cs.")]
        [SerializeField] Transform body;
        [Tooltip("El modelo, hijo de body: anula la inclinación y el aplastado que Corteza.cs da a body.")]
        [SerializeField] Transform visual;
        [Tooltip("Metros por segundo a los que Caminar no patina (medido en el clip).")]
        [SerializeField] float walkClipSpeed = 0.35f;
        [Tooltip("La moveSpeed de Corteza.cs, para acelerar Caminar sin que resbale.")]
        [SerializeField] float moveSpeed = 1.1f;
        [SerializeField] float fade = 0.09f;

        string current;
        bool diedInPlay;
        bool wasVisible;
        bool hasStepRate;
        bool initialized;

        /// <summary>El clip que está poniendo (null antes del primero o con el cuerpo oculto en el mojón).</summary>
        public string CurrentClip => current;

        void Awake()
        {
            if (corteza == null) corteza = GetComponent<Corteza>();
            if (animator != null)
            {
                animator.applyRootMotion = false;
                animator.keepAnimatorStateOnDisable = false;
            }
        }

        void OnEnable()
        {
            if (corteza != null && corteza.Health != null) corteza.Health.Died += OnDied;
        }

        void OnDisable()
        {
            if (corteza != null && corteza.Health != null) corteza.Health.Died -= OnDied;
        }

        // Solo al vencerla jugando; ForceDisarmed (partida cargada) no pasa por aquí.
        void OnDied() => diedInPlay = true;

        void Update()
        {
            if (corteza == null || animator == null || animator.runtimeAnimatorController == null) return;
            // Dentro del mojón el cuerpo está apagado, y con él el Animator: al volver a verse empieza de cero.
            bool visible = animator.isActiveAndEnabled && animator.isInitialized;
            if (!visible)
            {
                wasVisible = false;
                current = null;
                return;
            }
            if (!initialized)
            {
                initialized = true;
                foreach (AnimatorControllerParameter parameter in animator.parameters)
                    if (parameter.nameHash == StepRate) hasStepRate = true;
            }

            string next = Desired();
            // Si se reintenta tras vencerla (ResetToStart), la próxima caída vuelve a ser «jugando».
            if (next != Disarmed) diedInPlay = false;
            if (!wasVisible)
            {
                wasVisible = true;
                // Recién visible: saliendo del mojón, desde el principio de Emerger; vencida sin haberla visto caer, en el
                // último dibujo de Desarmada; si no, en su bucle, sin fundido.
                if (next == Disarmed && !diedInPlay) Jump(Disarmed, 1f);
                else Jump(next, 0f);
                return;
            }
            if (next == current) return;
            if (next == Disarmed && !diedInPlay) Jump(Disarmed, 1f);
            else if ((current == Windup && next == Strike) || (current == Strike && next == Recovery) || next == Emerge) Jump(next, 0f);
            else CrossFade(next);
        }

        void LateUpdate()
        {
            if (visual == null || body == null) return;
            // Al salir del mojón se deja el vaivén del script; después, la postura es la del clip.
            bool cancel = corteza != null && !corteza.Emerging;
            visual.localRotation = cancel ? Quaternion.Inverse(body.localRotation) : Quaternion.identity;
            Vector3 s = body.localScale;
            visual.localScale = cancel && s.x > 1e-4f && s.y > 1e-4f && s.z > 1e-4f ? new Vector3(1f / s.x, 1f / s.y, 1f / s.z) : Vector3.one;
        }

        string Desired()
        {
            if (corteza.IsDisarmed) return Disarmed;
            if (corteza.Emerging) return Emerge;
            switch (corteza.Current)
            {
                case Corteza.State.Approach:
                case Corteza.State.Returning:
                    if (hasStepRate) animator.SetFloat(StepRate, Mathf.Clamp(moveSpeed / Mathf.Max(0.05f, walkClipSpeed), 0.5f, 4f));
                    return Walk;
                case Corteza.State.Windup: return Windup;
                case Corteza.State.Strike: return Strike;
                case Corteza.State.Recovery: return Recovery;
                case Corteza.State.Stunned: return Stunned;
                default: return Dormant;
            }
        }

        void Jump(string clip, float normalizedTime)
        {
            if (!Has(clip)) return;
            current = clip;
            animator.Play(clip, 0, normalizedTime);
            // Que la pose esté ya en este dibujo (una Corteza vencida al cargar no se ve de pie ni un instante).
            animator.Update(0f);
        }

        void CrossFade(string clip)
        {
            if (!Has(clip)) return;
            current = clip;
            animator.CrossFadeInFixedTime(clip, fade, 0, 0f);
        }

        bool Has(string clip) => animator.HasState(0, Animator.StringToHash(clip)) || animator.HasState(0, Animator.StringToHash("Base Layer." + clip));
    }
}
