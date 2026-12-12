using System.Collections.Generic;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Control común de los personajes de la aldea modelados en Blender (Mora, Brumo, Pip; Art/Personajes). Los estados del
    /// Animator se llaman como los clips (Reposo, Hablar, Caminar, Senalar, Martillar, Llevar, Sorpresa: NpcImport) y no
    /// tienen transiciones: este componente elige con fundidos.
    /// Solo, hace lo de siempre: su bucle de reposo (<see cref="IdleClip"/>: Reposo, o Martillar para Brumo), Hablar
    /// mientras su línea está en pantalla (DialogueRunner) o con <see cref="SetTalking"/>, Caminar o Llevar al moverse
    /// (<see cref="SetMoving"/>; si nadie lo llama, lo deduce de la velocidad), Correr si va deprisa y tiene ese clip, y el
    /// gesto que pida una línea (<see cref="DialogueLine.gesture"/>), girándose antes hacia el sitio si la línea lo trae.
    /// <see cref="Play(string)"/> pone cualquier clip a mano y <see cref="PlayTowards"/>, apuntando a un sitio. Sin Correr,
    /// <see cref="LimitSpeed"/> dice a quien lo mueve hasta dónde puede ir sin que los pies resbalen.
    /// Las piezas colgadas de huesos (Carrete, Cinta_Violeta, Brumo_Mazo, Brumo_Lapiz) se muestran, se sueltan en el mundo
    /// y se recogen por su nombre. La que lleva en las manos (<see cref="heldPart"/>, el carrete de Pip) solo se ve con los
    /// brazos en su postura: caminando con Llevar o, parado o hablando, con la capa «Brazos» (los brazos de Llevar quietos
    /// encima del resto). Si un personaje no tiene un clip o una pieza, la llamada no hace nada.
    /// </summary>
    [DefaultExecutionOrder(100)]
    public class NpcAnimator : MonoBehaviour
    {
        const string RestClip = "Reposo";
        const string TalkClip = "Hablar";
        const string WalkClip = "Caminar";
        const string CarryClip = "Llevar";
        const string RunClip = "Correr";
        const string RunCarryClip = "CorrerCarrete";
        const string ArmsLayer = "Brazos";
        static readonly int EsPersonaje = Shader.PropertyToID("_EsPersonaje");
        static readonly int StepRate = Animator.StringToHash("Paso");
        static readonly string[] KnownParts = { "Carrete", "Cinta_Violeta", "Brumo_Mazo", "Brumo_Lapiz", "Elio_Ramo", "Farol de mano" };

        [SerializeField] Animator animator;
        [Tooltip("Opcional: con él habla solo mientras su línea está en pantalla.")]
        [SerializeField] DialogueRunner runner;
        [Tooltip("Nombre con el que habla: el de su Talker o el «speaker» de los momentos de guion.")]
        [SerializeField] string speaker = "Mora";
        [Tooltip("Quien le habla (el gato). Solo cuenta la conversación si está a menos de talkRange: hay varias Moras en la escena.")]
        [SerializeField] Transform listener;
        [SerializeField] float talkRange = 8f;

        [Header("Sin conversar ni caminar")]
        [Tooltip("Bucle cuando no conversa ni camina: Reposo, o Martillar para Brumo en su banco.")]
        [SerializeField] string idleClip = RestClip;
        [Tooltip("Al acabar la conversación vuelve a mirar hacia donde miraba al empezar (Brumo, hacia su banco).")]
        [SerializeField] bool returnToStartYaw;
        [SerializeField] float returnTurnSpeed = 220f;

        [Header("Caminar")]
        [Tooltip("Metros por segundo a los que el ciclo de Caminar no patina (zancada medida en el FBX).")]
        [SerializeField] float walkClipSpeed = 0.6f;
        [Tooltip("Lo mismo para Llevar.")]
        [SerializeField] float carryClipSpeed = 0.4f;
        [Tooltip("Velocidad máxima de reproducción del ciclo: más rápido parece un temblor, así que a partir de ahí patina.")]
        [SerializeField] float maxStepRate = 3f;
        [Tooltip("Mientras nadie llame a SetMoving: por debajo de esta velocidad (m/s) está parado.")]
        [SerializeField] float movingThreshold = 0.15f;
        [Tooltip("Desde esta velocidad (m/s) corre: con Correr si lo tiene; si no, LimitSpeed lo frena hasta que no patine.")]
        [SerializeField] float runThreshold = 1.9f;
        [Tooltip("Metros por segundo a los que Correr no patina; 0 = no tiene Correr.")]
        [SerializeField] float runClipSpeed;
        [Tooltip("Lo mismo para CorrerCarrete (correr con lo que lleva en las manos); 0 = no lo tiene.")]
        [SerializeField] float runCarryClipSpeed;

        [Header("Señalar")]
        [Tooltip("Hacia dónde queda la mano que señala respecto a su frente, en grados (+ = a su derecha). Medido en el clip.")]
        [SerializeField] float pointAngle;
        [Tooltip("Grados por segundo, como mucho, al girarse hacia lo que señala y al volver.")]
        [SerializeField] float aimTurnSpeed = 240f;

        [Header("Piezas")]
        [Tooltip("La pieza que lleva en las manos (el carrete de Pip): la lleva si está activa y en su hueso.")]
        [SerializeField] string heldPart = "Carrete";
        [Tooltip("La pieza que regala (la cinta de Pip): se oculta al alcanzarse givenAwayKey, en cuanto acaba esa conversación.")]
        [SerializeField] string givenAwayPart = "Cinta_Violeta";
        [SerializeField] string givenAwayKey;
        [Tooltip("Clips que ya traen las manos en la pieza que lleva: con ellos se ve sin la capa «Brazos».")]
        [SerializeField] string[] holdingClips = { CarryClip, RunCarryClip, "Tropezar", "Oreja" };
        [Tooltip("La pieza de las manos se ve siempre que la lleva, con cualquier clip, y sin la capa «Brazos» (Pip v2 la sujeta de lado fuera de Llevar).")]
        [SerializeField] bool heldAlwaysVisible;

        [Header("Fundidos")]
        [SerializeField] float loopFade = 0.2f;
        [SerializeField] float playFade = 0.12f;
        [SerializeField] float armsBlendSpeed = 8f;

        class Piece
        {
            public Transform transform;
            public Transform bone;
            public Vector3 localPosition;
            public Quaternion localRotation;
            public Renderer[] renderers;
        }

        readonly Dictionary<string, bool> clips = new Dictionary<string, bool>();
        readonly Dictionary<string, Piece> pieces = new Dictionary<string, Piece>();
        Quaternion startRotation;
        Vector3 lastPosition;
        float speed;
        bool partner;
        bool dialogueTalking;
        bool talkingSet;
        bool? movingSet;
        bool moving;
        bool started;
        bool initialized;
        bool hasStepRate;
        DialogueLine lastLine;
        string currentLoop;
        string played;
        string playedDuring;
        bool playedLoops;
        bool playedHolds;
        float playedAt;
        float playedLength;
        int armsLayer = -1;
        float armsWeight;
        string aimClip;
        string aimDuring;
        Quaternion aimRotation;
        Quaternion backRotation;
        bool aiming;
        bool aimedPlaying;
        bool turningBack;

        // ---------- API ----------

        public Animator Animator => animator;
        /// <summary>Habla: lo pidió <see cref="SetTalking"/> o su línea está en pantalla.</summary>
        public bool IsTalking => talkingSet || dialogueTalking;
        public bool IsMoving => moving;
        /// <summary>Lleva la pieza de las manos (activa y en su hueso).</summary>
        public bool IsHolding
        {
            get
            {
                Piece piece = Find(heldPart);
                return piece != null && piece.transform.gameObject.activeSelf && piece.transform.parent == piece.bone;
            }
        }
        /// <summary>Bucle que toca ahora sin contar <see cref="Play(string)"/>.</summary>
        public string CurrentLoop => currentLoop;
        /// <summary>Lo que puso <see cref="Play(string)"/> y sigue sonando; null si va solo.</summary>
        public string CurrentClip => played;
        /// <summary>Bucle cuando no conversa ni camina (Reposo; Martillar para Brumo).</summary>
        public string IdleClip
        {
            get => idleClip;
            set => idleClip = value;
        }

        public bool HasClip(string clip)
        {
            // Antes de que el Animator esté listo no se sabe: si se apuntara el «no», ya no lo encontraría nunca.
            if (string.IsNullOrEmpty(clip) || animator == null || animator.runtimeAnimatorController == null || !animator.isInitialized) return false;
            if (!clips.TryGetValue(clip, out bool found))
            {
                found = animator.HasState(0, Animator.StringToHash(clip)) || animator.HasState(0, Animator.StringToHash("Base Layer." + clip));
                clips[clip] = found;
            }
            return found;
        }

        public void Play(string clip) => Play(clip, playFade);

        /// <summary>
        /// Como <see cref="Play(string)"/>, pero al acabar se queda en el último dibujo (Sobresalto de Elio) hasta <see cref="Stop"/>,
        /// otro Play o hasta que cambie lo que toca.
        /// </summary>
        public void PlayAndHold(string clip)
        {
            Play(clip, playFade);
            if (played == clip) playedHolds = true;
        }

        /// <summary>
        /// Pone <paramref name="clip"/> ya, con fundido. Si no es un bucle (Senalar, Sorpresa), al acabar vuelve solo al bucle
        /// que toque. Si es un bucle, sigue en él hasta <see cref="Stop"/>, otro Play o hasta que cambie lo que toca (empieza o
        /// deja de hablar o de moverse).
        /// </summary>
        public void Play(string clip, float fade)
        {
            if (!HasClip(clip) || !animator.isActiveAndEnabled) return;
            played = clip;
            playedHolds = false;
            playedDuring = Desired();
            AnimationClip source = Clip(clip);
            playedLoops = source != null && source.isLooping;
            playedLength = source != null ? source.length : 1.5f;
            playedAt = Time.time;
            animator.CrossFadeInFixedTime(clip, fade, 0, 0f);
            currentLoop = null;
            started = true;
        }

        /// <summary>
        /// Se gira poco a poco hasta que la mano de <paramref name="clip"/> (Senalar) apunta a <paramref name="target"/>, lo pone
        /// y, al acabar, vuelve a mirar hacia donde miraba. Sin el clip no hace nada.
        /// </summary>
        public void PlayTowards(string clip, Vector3 target)
        {
            if (!HasClip(clip)) return;
            Vector3 flat = Vector3.ProjectOnPlane(target - transform.position, Vector3.up);
            if (flat.sqrMagnitude < 0.01f)
            {
                Play(clip);
                return;
            }
            // Si todavía volvía de otro gesto, al acabar este vuelve al mismo sitio.
            if (!aiming && !aimedPlaying && !turningBack) backRotation = transform.rotation;
            aimRotation = Quaternion.Euler(0f, Mathf.Atan2(flat.x, flat.z) * Mathf.Rad2Deg - pointAngle, 0f);
            aimClip = clip;
            aimDuring = Desired();
            aiming = true;
            aimedPlaying = false;
            turningBack = false;
        }

        /// <summary>Deja lo puesto con <see cref="Play(string)"/> o <see cref="PlayTowards"/> y vuelve al bucle que toque.</summary>
        public void Stop()
        {
            played = null;
            if (aiming || aimedPlaying) EndAim();
        }

        /// <summary>
        /// La velocidad (m/s) a la que puede ir sin que los pies resbalen. Solo cambia algo si iba a correr: la de Correr, o la
        /// de Caminar (o Llevar) si no tiene ese clip, a la cadencia máxima. La llama quien lo mueve (ScriptedWalk).
        /// </summary>
        public float LimitSpeed(float wanted)
        {
            if (wanted < runThreshold) return wanted;
            // Con clip de correr, solo lo que dé ese clip a la cadencia máxima; sin él, el de andar.
            string fast = FastClip();
            float natural = fast != null ? Natural(fast) : Natural(SlowClip());
            return natural > 0f ? Mathf.Min(wanted, natural * maxStepRate) : wanted;
        }

        bool CanRun => runClipSpeed > 0f && HasClip(RunClip);
        bool CanRunCarrying => IsHolding && runCarryClipSpeed > 0f && HasClip(RunCarryClip);

        /// <summary>Habla aunque no haya una línea suya en pantalla (o deja de hacerlo, si no la hay).</summary>
        public void SetTalking(bool talking) => talkingSet = talking;

        /// <summary>Camina (Caminar, o Llevar si lleva la pieza de las manos) o se para. Desde la primera llamada ya no lo
        /// deduce de la velocidad; la velocidad real sigue marcando el ritmo del paso.</summary>
        public void SetMoving(bool value) => movingSet = value;

        /// <summary>Vuelve a deducir de la velocidad si camina (deja sin efecto el último <see cref="SetMoving"/>).</summary>
        public void ClearMoving() => movingSet = null;

        /// <summary>
        /// Mantiene visible la pieza de las manos (el carrete) aunque el clip puesto no la sujete; mientras es false, solo se
        /// ve con los clips de <c>holdingClips</c> (Llevar, CorrerCarrete, Tropezar, Oreja) o con la capa «Brazos».
        /// </summary>
        public bool KeepHeldVisible { get; set; }

        /// <summary>La pieza por su nombre (Carrete, Cinta_Violeta, Brumo_Mazo, Brumo_Lapiz); null si este personaje no la tiene.</summary>
        public Transform Part(string name) => Find(name)?.transform;

        public void SetPartVisible(string name, bool visible)
        {
            Piece piece = Find(name);
            if (piece != null && piece.transform.gameObject.activeSelf != visible) piece.transform.gameObject.SetActive(visible);
        }

        /// <summary>La suelta en el mundo donde está ahora (<c>SetParent(null, true)</c>). El carrete tiene el origen en su base.</summary>
        public Transform DropPart(string name)
        {
            Piece piece = Find(name);
            if (piece == null) return null;
            piece.transform.SetParent(null, true);
            SetRenderers(piece, true);
            return piece.transform;
        }

        /// <summary>La vuelve a su hueso, en su sitio de siempre, y la muestra.</summary>
        public void PickUpPart(string name)
        {
            Piece piece = Find(name);
            if (piece == null) return;
            piece.transform.SetParent(piece.bone, false);
            piece.transform.SetLocalPositionAndRotation(piece.localPosition, piece.localRotation);
            piece.transform.gameObject.SetActive(true);
        }

        public bool IsPartDropped(string name)
        {
            Piece piece = Find(name);
            return piece != null && piece.transform.parent != piece.bone;
        }

        // ---------- Ciclo ----------

        void Awake()
        {
            if (animator == null) animator = GetComponentInChildren<Animator>();
            startRotation = transform.rotation;
            lastPosition = transform.position;
            if (animator == null) return;
            // Los aldeanos usan el mismo sombreador pintado que el pueblo. Marca su silueta una
            // sola vez, incluidas las piezas que más adelante pasan de la mano al suelo.
            var propiedades = new MaterialPropertyBlock();
            foreach (Renderer pieza in animator.GetComponentsInChildren<Renderer>(true))
            {
                pieza.GetPropertyBlock(propiedades);
                propiedades.SetFloat(EsPersonaje, 1f);
                pieza.SetPropertyBlock(propiedades);
            }
            animator.keepAnimatorStateOnDisable = true;
            animator.applyRootMotion = false;
            // Las piezas se apuntan antes de que nadie las mueva: su hueso y su sitio en él.
            foreach (Transform t in animator.GetComponentsInChildren<Transform>(true))
            {
                if (System.Array.IndexOf(KnownParts, t.name) < 0 || pieces.ContainsKey(t.name)) continue;
                pieces[t.name] = new Piece
                {
                    transform = t, bone = t.parent, localPosition = t.localPosition, localRotation = t.localRotation,
                    renderers = t.GetComponentsInChildren<Renderer>(true),
                };
            }
        }

        void Start()
        {
            if (listener == null)
            {
                var input = FindAnyObjectByType<PlayerInputReader>();
                if (input != null) listener = input.transform;
            }
            lastPosition = transform.position;
        }

        void OnEnable()
        {
            lastPosition = transform.position;
            speed = 0f;
            // Al aparecer (FlagGate, carga) entra en su bucle sin fundido y en una fase cualquiera.
            started = false;
            currentLoop = null;
            played = null;
            partner = false;
            aiming = aimedPlaying = turningBack = false;
            UpdateGiven();
        }

        /// <summary>Capas y parámetros del controlador, la primera vez que el Animator está listo.</summary>
        void Init()
        {
            initialized = true;
            armsLayer = animator.GetLayerIndex(ArmsLayer);
            foreach (AnimatorControllerParameter parameter in animator.parameters)
                if (parameter.nameHash == StepRate) hasStepRate = true;
        }

        void Update()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f || animator == null || animator.runtimeAnimatorController == null || !animator.isInitialized) return;
            if (!initialized) Init();

            // Velocidad real sobre el suelo, para el ritmo del paso. Un salto grande es un teletransporte (al cargar).
            Vector3 delta = Vector3.ProjectOnPlane(transform.position - lastPosition, Vector3.up);
            lastPosition = transform.position;
            float measured = delta.magnitude / dt;
            if (measured > 20f) measured = 0f;
            speed = Mathf.Lerp(speed, measured, 1f - Mathf.Exp(-dt / 0.1f));
            moving = movingSet ?? speed > movingThreshold;

            dialogueTalking = UpdateConversation(out DialogueLine line);
            string loop = Desired();
            if (moving && hasStepRate)
                animator.SetFloat(StepRate, Natural(loop) > 0f ? Mathf.Clamp(speed / Natural(loop), 0.5f, maxStepRate) : 1f);

            // Gesto que pide la línea que acaba de aparecer, girándose antes hacia el sitio si lo trae.
            if (dialogueTalking && line != lastLine && !string.IsNullOrEmpty(line.gesture))
            {
                if (line.aimGesture) PlayTowards(line.gesture, line.gestureTarget);
                else Play(line.gesture);
            }
            lastLine = dialogueTalking ? line : null;

            if (played != null && (loop != playedDuring || PlayFinished())) played = null;
            UpdateAim(loop, dt);
            if (played == null) PlayLoop(loop);

            UpdateArms(loop);
            UpdateGiven();

            if (returnToStartYaw && !partner && !moving && !aiming && !aimedPlaying)
                transform.rotation = Quaternion.RotateTowards(transform.rotation, startRotation, returnTurnSpeed * dt);
        }

        /// <summary>El bucle que toca: moverse, hablar, escuchar (Reposo) o su reposo propio.</summary>
        string Desired() =>
            moving ? Locomotion()
            : IsTalking ? TalkClip
            : partner ? RestClip
            : idleClip;

        /// <summary>Si conversa con el gato (la conversación es con él) y si la línea en pantalla es suya.</summary>
        bool UpdateConversation(out DialogueLine line)
        {
            line = null;
            bool near = listener == null || Vector3.Distance(listener.position, transform.position) <= talkRange;
            partner = runner != null && runner.IsRunning && near && runner.DefaultSpeaker == speaker;
            if (!partner || runner.ShowingChoices) return false;
            line = runner.CurrentLine;
            return line != null && runner.Speaker == speaker;
        }

        /// <summary>
        /// Andar o correr (con la pieza en las manos, Llevar o CorrerCarrete): el que menos tenga que acelerar o frenar su ciclo
        /// para la velocidad real. El cambio está en la media geométrica de sus dos velocidades, con un 10 % de margen para que
        /// no vaya y vuelva.
        /// </summary>
        string Locomotion()
        {
            string slow = SlowClip(), fast = FastClip();
            if (fast == null || Natural(slow) <= 0f) return slow;
            float edge = Mathf.Sqrt(Natural(slow) * Natural(fast)) * (currentLoop == fast ? 0.9f : 1.1f);
            return speed >= edge ? fast : slow;
        }

        string SlowClip() => IsHolding && HasClip(CarryClip) ? CarryClip : WalkClip;
        string FastClip() => CanRunCarrying ? RunCarryClip : CanRun ? RunClip : null;

        float Natural(string clip) =>
            clip == RunCarryClip ? runCarryClipSpeed : clip == RunClip ? runClipSpeed : clip == CarryClip ? carryClipSpeed : walkClipSpeed;

        /// <summary>El giro hacia lo que va a señalar, el gesto cuando ya apunta y la vuelta cuando acaba.</summary>
        void UpdateAim(string loop, float dt)
        {
            if (aiming)
            {
                // Si cambia lo que hace (deja de hablar, echa a andar), ya no señala.
                if (loop != aimDuring) EndAim();
                else if (TurnTowards(aimRotation, dt) < 3f)
                {
                    aiming = false;
                    Play(aimClip);
                    aimedPlaying = played == aimClip;
                    if (!aimedPlaying) EndAim();
                }
            }
            else if (aimedPlaying && played != aimClip) EndAim();

            if (!turningBack) return;
            // Al acabar la conversación Brumo vuelve a su banco por su cuenta; si echa a andar, manda quien lo mueve.
            if (moving || (returnToStartYaw && !partner) || TurnTowards(backRotation, dt) < 0.5f) turningBack = false;
        }

        void EndAim()
        {
            aiming = false;
            aimedPlaying = false;
            turningBack = true;
        }

        /// <summary>Gira hacia <paramref name="goal"/>, más despacio al llegar; devuelve los grados que faltan.</summary>
        float TurnTowards(Quaternion goal, float dt)
        {
            float left = Quaternion.Angle(transform.rotation, goal);
            transform.rotation = Quaternion.RotateTowards(transform.rotation, goal, Mathf.Min(aimTurnSpeed, Mathf.Max(60f, left * 5f)) * dt);
            return Quaternion.Angle(transform.rotation, goal);
        }

        bool PlayFinished()
        {
            if (playedLoops || playedHolds) return false;
            // Respaldo por tiempo, por si el estado no llega a entrar (un fundido interrumpido).
            if (Time.time - playedAt > playedLength + 0.5f) return true;
            AnimatorStateInfo info = animator.IsInTransition(0) ? animator.GetNextAnimatorStateInfo(0) : animator.GetCurrentAnimatorStateInfo(0);
            if (!info.IsName(played)) return false;
            // Sale un poco antes del final para fundirse con el bucle en vez de quedarse quieto en el último dibujo.
            return info.normalizedTime >= 1f - loopFade / Mathf.Max(0.1f, playedLength);
        }

        void PlayLoop(string loop)
        {
            if (!HasClip(loop)) loop = RestClip;
            if (!HasClip(loop)) return;
            if (!started)
            {
                // Fase al azar: dos personajes juntos no respiran a la vez.
                started = true;
                currentLoop = loop;
                animator.Play(loop, 0, Random.value);
                return;
            }
            if (loop == currentLoop)
            {
                // Si algo lo sacó de su estado, vuelve sin esperar a otro cambio.
                if (!animator.IsInTransition(0) && !animator.GetCurrentAnimatorStateInfo(0).IsName(loop))
                    animator.CrossFadeInFixedTime(loop, loopFade, 0);
                return;
            }
            currentLoop = loop;
            animator.CrossFadeInFixedTime(loop, loopFade, 0);
        }

        /// <summary>
        /// Brazos de llevar encima del resto mientras lleva la pieza y no camina con Llevar (que ya los trae). La pieza solo
        /// se ve con los brazos en esa postura: con otro clip puesto, o sin la capa, se esconde.
        /// </summary>
        void UpdateArms(string loop)
        {
            Piece piece = Find(heldPart);
            bool holding = IsHolding;
            // ¿El clip que suena ya sujeta la pieza? (el puesto con Play, o el bucle)
            bool carrying = System.Array.IndexOf(holdingClips, played ?? loop) >= 0;
            bool arms = !heldAlwaysVisible && holding && !carrying && played == null && armsLayer >= 0;
            armsWeight = Mathf.MoveTowards(armsWeight, arms ? 1f : 0f, armsBlendSpeed * Time.deltaTime);
            if (armsLayer >= 0) animator.SetLayerWeight(armsLayer, armsWeight);
            if (piece != null && piece.transform.parent == piece.bone) SetRenderers(piece, holding && (carrying || arms || KeepHeldVisible || heldAlwaysVisible));
        }

        void UpdateGiven()
        {
            if (string.IsNullOrEmpty(givenAwayKey)) return;
            Piece piece = Find(givenAwayPart);
            if (piece == null || !piece.transform.gameObject.activeSelf || piece.transform.parent != piece.bone) return;
            if (GameState.Reached(givenAwayKey) && !partner) piece.transform.gameObject.SetActive(false);
        }

        static void SetRenderers(Piece piece, bool visible)
        {
            foreach (Renderer renderer in piece.renderers)
                if (renderer != null && renderer.enabled != visible) renderer.enabled = visible;
        }

        Piece Find(string name) => !string.IsNullOrEmpty(name) && pieces.TryGetValue(name, out Piece piece) && piece.transform != null ? piece : null;

        AnimationClip Clip(string name)
        {
            foreach (AnimationClip clip in animator.runtimeAnimatorController.animationClips)
                if (clip != null && clip.name == name) return clip;
            return null;
        }
    }
}
