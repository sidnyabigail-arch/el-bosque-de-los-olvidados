using ElBosque.Resonance;
using ElBosque.Interaction;
using ElBosque.Vfx;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>
    /// Defensa automática de madera (C01.03, §3.6): se acerca despacio y ataca con un patrón anunciado; después se queda
    /// un buen rato desprotegida. Mientras está preparada (antes de que el encuentro tenga la cámara estable) no hace daño.
    /// Si el encuentro se suspende, vuelve andando a su sitio y recupera la sujeción.
    /// - Raíces (todas, la única de la Corteza del tutorial): clava los brazos en el suelo con el sello encendido; la tierra
    ///   se agrieta y asoman puntas en la franja que va a golpear (aviso, 0,8 s); brotan raíces gruesas que dañan esa franja
    ///   (0,2 s) y se retiran mientras ella sigue atascada (recuperación, 1,3 s). La franja es la del golpe frontal de antes:
    ///   1,6 m por delante y 0,9 m de ancho. Lo que se ve en el suelo lo pone <see cref="CortezaRoots"/>.
    /// - Barrido (solo con <see cref="sweepEnabled"/>, las Cortezas de la noche): si el gato está pegado a ella al empezar
    ///   el ataque, lleva el brazo de raíz atrás (aviso, 0,9 s, abanico de grietas en el suelo), barre su frente (0,27 s,
    ///   1,45 m, ±110°) y queda desequilibrada (1,2 s). Se evita apartándose o con una esquiva a tiempo.
    /// Nunca atacan dos a la vez: una Corteza no empieza su aviso mientras otra avisa o golpea (ningún golpe inevitable).
    /// Al vencerla se desarma: el sello parpadea y se apaga, el modelo se desmonta (CortezaAnimator) y a los pocos segundos
    /// los restos se hunden en la tierra y desaparecen; queda el fragmento de soporte. Si se carga la partida con ella ya
    /// vencida, no queda nada.
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    public class Corteza : MonoBehaviour, IResonant
    {
        public enum State { Dormant, Approach, Windup, Strike, Recovery, Stunned, Returning, Disarmed }
        public enum Pattern { Roots, Sweep }

        [SerializeField] Health health;
        [Tooltip("Parte visual que se inclina al anunciar y al recuperarse.")]
        [SerializeField] Transform body;
        [Tooltip("Sello blanco que se enciende durante el aviso.")]
        [SerializeField] Renderer seal;
        [Tooltip("Marca simple del área (§14.3) para la Corteza de primitivas. Con CortezaRoots, vacío: el suelo lo pone él.")]
        [SerializeField] GameObject telegraph;
        [Tooltip("Se activa al desarmarla (fragmento de soporte, C01.03).")]
        [SerializeField] GameObject dropOnDisarm;
        Pickup botin;
        Renderer piezaBotin;
        ParticleSystem brilloBotin;
        ParticleSystem.Particle[] puntosBotin;

        [Header("Patrón: raíces")]
        [SerializeField] float moveSpeed = 1.1f;
        [SerializeField] float turnSpeed = 200f;
        [Tooltip("Distancia a la que empieza a anunciar el ataque.")]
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

        [Header("Patrón: barrido (Cortezas de la noche)")]
        [SerializeField] bool sweepEnabled;
        [Tooltip("Barre si el gato está más cerca que esto al empezar el ataque; si no, raíces.")]
        [SerializeField] float sweepCloseDistance = 0.95f;
        [SerializeField] float sweepWindupSeconds = 0.9f;
        [SerializeField] float sweepStrikeSeconds = 0.27f;
        [SerializeField] float sweepRecoverySeconds = 1.2f;
        [Tooltip("Alcance de las garras al barrer, desde su centro.")]
        [SerializeField] float sweepRadius = 1.45f;
        [Tooltip("Grados a cada lado del frente que cubre el barrido.")]
        [SerializeField] float sweepHalfAngle = 110f;

        [Header("Salida del mojón")]
        [Tooltip("Espera dentro de su mojón, sin verse ni chocar, hasta que el encuentro la prepara; entonces sale de él (C01.03).")]
        [SerializeField] bool emerges;
        [SerializeField] float emergeSeconds = 0.9f;
        [Tooltip("Metros que sube el cuerpo al salir.")]
        [SerializeField] float emergeDepth = 1.2f;
        [Tooltip("Punto lateral del que sale el cuerpo, en coordenadas locales del enemigo. Cero mantiene la salida vertical.")]
        [SerializeField] Vector2 origenDeSalida;

        [Header("Derrota")]
        [Tooltip("Segundos que el sello parpadea antes de apagarse.")]
        [SerializeField] float sealFlickerSeconds = 0.9f;
        [Tooltip("Segundos desde que se desarma hasta que los restos empiezan a hundirse.")]
        [SerializeField] float vanishDelay = 4.2f;
        [SerializeField] float sinkSeconds = 1.4f;
        [Tooltip("Metros que bajan los restos hasta perderse bajo la tierra.")]
        [SerializeField] float sinkDepth = 0.8f;

        // Brillo del sello al parpadear (inicio en fracción de sealFlickerSeconds, intensidad): cada vez más débil.
        static readonly Vector2[] Flicker =
        {
            new Vector2(0f, 1f), new Vector2(0.09f, 0f), new Vector2(0.17f, 0.75f), new Vector2(0.25f, 0f), new Vector2(0.4f, 0.5f),
            new Vector2(0.47f, 0f), new Vector2(0.62f, 0.3f), new Vector2(0.67f, 0f), new Vector2(0.8f, 0.14f), new Vector2(0.85f, 0f),
        };

        // La Corteza que está avisando o golpeando: las demás esperan su turno.
        static Corteza attacker;

        Corteza pareja;
        bool tieneTurno;
        bool parejaDelPorche;
        bool contactoConPareja;
        float tiempoAtascada, recorridoLateral;
        int ladoDePaso = 1;
        Vector3 direccionLateral;
        bool cedeAlRecobrarse;
        bool ensenaReplica;
        int saludAlExponer;
        float finDeReplica;
        internal bool MuestraPrimeraReplica => ensenaReplica && tieneTurno && SelloExpuesto;
        bool EsperaElPrimerGolpe => MuestraPrimeraReplica && health.Current == saludAlExponer && Time.time < finDeReplica;
        internal bool GuardaElFlanco { get; private set; }
        internal bool LlevaElAtaque => !pareja || !pareja.isActiveAndEnabled || pareja.IsDisarmed || tieneTurno;

        // En la primera noche la segunda defensa guarda su lado de la puerta. Se relevan cuando
        // termina la ventana para responder, incluida la retirada de las raíces del suelo.
        internal void Emparejar(Corteza otra, bool primera, bool porcheDeValdara)
        {
            pareja = otra;
            parejaDelPorche = porcheDeValdara;
            ladoDePaso = 1;
            tieneTurno = primera;
            ensenaReplica = porcheDeValdara && primera;
            cedeAlRecobrarse = false;
            GuardaElFlanco = false;
        }

        State state = State.Dormant;
        Pattern pattern = Pattern.Roots;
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
        Color[] sealGlow;
        bool sealOut;
        bool vanished;
        /// <summary>0 = dentro del mojón, 1 = fuera del todo. Sin salida del mojón, siempre 1.</summary>
        float emerged = 1f;

        public State Current => state;
        internal bool SelloExpuesto => state == State.Stunned || state == State.Recovery;
        internal Vector3 PuntoSobreElSello => new Vector3(transform.position.x, controller.bounds.max.y + .25f, transform.position.z);
        internal float RadioDeZarpazo => controller.radius * Mathf.Max(transform.lossyScale.x, transform.lossyScale.z)
            + CatMoves.Chain[0].Reach + CatMoves.Chain[0].Lunge;
        internal bool AlAlcanceDelZarpazo(Vector3 pies)
        {
            var ligero = CatMoves.Chain[0];
            Vector3 borde = CatCombat.Closest(controller, pies + Vector3.up * .45f);
            Vector3 delta = Vector3.ProjectOnPlane(borde-pies, Vector3.up);
            float alcance = ligero.Reach + ligero.Lunge;
            return delta.sqrMagnitude <= alcance*alcance;
        }
        public bool IsDisarmed => state == State.Disarmed;
        public Health Health => health;
        /// <summary>Patrón del ataque en curso (o del último): raíces o barrido.</summary>
        public Pattern CurrentPattern => pattern;
        /// <summary>Segundos en el estado actual.</summary>
        public float StateTime => stateTime;
        public float WindupDuration => pattern == Pattern.Sweep ? sweepWindupSeconds : windupSeconds;
        public float StrikeDuration => pattern == Pattern.Sweep ? sweepStrikeSeconds : strikeSeconds;
        public float RecoveryDuration => pattern == Pattern.Sweep ? sweepRecoverySeconds : recoverySeconds;
        /// <summary>Puede barrer (Cortezas de la noche).</summary>
        public bool SweepEnabled => sweepEnabled;
        /// <summary>Momento del primer golpe desde la última activación (para comprobar camera_safe).</summary>
        public float FirstStrikeTime { get; private set; } = -1f;
        /// <summary>Todavía dentro del mojón o saliendo de él: no se mueve ni golpea.</summary>
        public bool Emerging => emerged < 1f;
        /// <summary>Vencida y con los restos hundiéndose en la tierra.</summary>
        public bool Sinking => state == State.Disarmed && !vanished && stateTime >= vanishDelay;
        /// <summary>Vencida y sin restos: ni se ve ni choca.</summary>
        public bool Vanished => vanished;

        // Sin recarga del dominio al entrar en Play, lo estático sobrevive: se vacía al empezar.
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetShared() => attacker = null;

        /// <summary>
        /// Impactos que aguanta (§10.3 decía 3 ataques ligeros; 2026-11-26: 5). Con 3, una sola cadena (golpe, revés y remate)
        /// la vencía y el remate casi nunca se veía empujar; ahora la cadena quita 4 (el remate quita 2: CatMoves.Chain) y hace
        /// falta un segundo ciclo. Se fija al despertar: vale para las Cortezas ya guardadas en las escenas con 3.
        /// </summary>
        public const int Hits = 5;

        void Awake()
        {
            health.SetMaxHits(Hits);
            Init();
            homePosition = transform.position;
            homeRotation = transform.rotation;
            health.Died += Disarm;
            SetTelegraph(false);
            if (emerges && state != State.Disarmed) Hide();
        }

        /// <summary>Lo que hace falta aunque se llame antes de Awake (una Corteza vencida al cargar).</summary>
        void Init()
        {
            if (controller == null) controller = GetComponent<CharacterController>();
            if (sealBlock != null) return;
            sealBlock = new MaterialPropertyBlock();
            if (dropOnDisarm && dropOnDisarm.TryGetComponent(out botin))
                piezaBotin = dropOnDisarm.GetComponentInChildren<Renderer>(true);
            // La luz propia de las grietas del sello (sus materiales emisivos, después de la piedra): se apaga con él.
            if (seal == null) return;
            Material[] materials = seal.sharedMaterials;
            sealGlow = new Color[materials.Length];
            for (int i = 1; i < materials.Length; i++)
                if (materials[i] != null && materials[i].HasProperty("_EmissionColor")) sealGlow[i] = materials[i].GetColor("_EmissionColor");
        }

        /// <summary>Queda visible y quieta, sin hacer daño, hasta <see cref="Activate"/>.</summary>
        public void Prepare(Transform player)
        {
            target = player;
            targetHealth = player.GetComponent<IDamageable>();
            targetCollider = player.GetComponent<Collider>();
            if (state != State.Disarmed) Enter(State.Dormant);
            // Sale del mojón mientras la cámara pasa a la isométrica.
            if (emerges && state != State.Disarmed && emerged <= 0f) Show(0f);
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
            Init();
            controller.enabled = false;
            transform.SetPositionAndRotation(homePosition, homeRotation);
            controller.enabled = true;
            health.Restore();
            vanished = false;
            sealOut = false;
            SetSealCracks(1f);
            if (body != null)
            {
                body.gameObject.SetActive(true);
                body.localPosition = Vector3.zero;
                body.localRotation = Quaternion.identity;
                body.localScale = Vector3.one;
            }
            ApagarBrilloBotin();
            if (dropOnDisarm != null) dropOnDisarm.SetActive(false);
            pattern = Pattern.Roots;
            Enter(State.Dormant);
            // Vuelve a meterse en su mojón: saldrá otra vez cuando el encuentro empiece de nuevo.
            if (emerges) Hide();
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

        /// <summary>Restaura una Corteza ya vencida (encuentro completado en una partida cargada): sin restos.</summary>
        public void ForceDisarmed()
        {
            Init();
            health.SetEmpty();
            // Ni dentro del mojón ni saliendo: simplemente ya no está.
            emerged = 1f;
            Enter(State.Disarmed);
            stateTime = vanishDelay + sinkSeconds;
            sealOut = true;
            SetSeal(Color.black);
            SetSealCracks(0f);
            if (dropOnDisarm != null) dropOnDisarm.SetActive(true);
            Vanish();
        }

        void Update()
        {
            stateTime += Time.deltaTime;
            if (emerged > 0f && emerged < 1f) Rise(Time.deltaTime);
            switch (state)
            {
                case State.Approach: UpdateApproach(); break;
                case State.Windup: UpdateWindup(); break;
                case State.Strike: UpdateStrike(); break;
                case State.Recovery: UpdateRecovery(); break;
                case State.Stunned:
                    if (stateTime >= stunSeconds)
                        Enter(EsperaElPrimerGolpe ? State.Recovery : State.Approach);
                    break;
                case State.Returning: UpdateReturn(); break;
                case State.Disarmed: UpdateDisarmed(); break;
            }
        }

        void OnEnable() => Resonants.Register(this);

        void OnDisable()
        {
            ApagarBrilloBotin();
            Resonants.Unregister(this);
            if (attacker == this) attacker = null;
        }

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
            if (pareja)
            {
                // En el porche, la primera defensa enseña dónde contraatacar. Si el pulso la
                // interrumpe, la pausa del cuerpo continúa como recuperación al acabar el aturdimiento.
                if (ensenaReplica && tieneTurno && !SelloExpuesto && (next == State.Stunned || next == State.Recovery))
                {
                    saludAlExponer = health.Current;
                    finDeReplica = Time.time + 2.5f;
                }
                if (next == State.Stunned) cedeAlRecobrarse = LlevaElAtaque;
                if (next == State.Approach && (state == State.Recovery || (state == State.Stunned && cedeAlRecobrarse)))
                {
                    ensenaReplica = false;
                    tieneTurno = false;
                    pareja.tieneTurno = true;
                    cedeAlRecobrarse = false;
                }
            }
            GuardaElFlanco = false;
            tiempoAtascada = recorridoLateral = 0f;
            state = next;
            stateTime = 0f;
            // El turno de atacar: se toma al avisar y se suelta al acabar el golpe (o si algo lo corta).
            if (next == State.Windup) attacker = this;
            else if (next != State.Strike && attacker == this) attacker = null;
            SetTelegraph(next == State.Windup || next == State.Strike);
            if (pareja && (next == State.Recovery || next == State.Stunned))
                SetSeal(new Color(0.32f, 1.5f, 1.3f)); // Sujeción expuesta sobre la madera: fría frente al aviso cálido.
            else
                SetSeal(next == State.Windup || next == State.Strike || next == State.Disarmed ? sealCharged * 2.5f : sealIdle * 0.6f);
        }

        /// <summary>Ninguna otra Corteza está avisando o golpeando.</summary>
        bool MayAttack => attacker == null || attacker == this || !attacker.isActiveAndEnabled
            || (attacker.state != State.Windup && attacker.state != State.Strike);

        void UpdateApproach()
        {
            // No avanza hasta haber salido del todo del mojón.
            if (Emerging) return;
            Vector3 toTarget = Vector3.ProjectOnPlane(target.position - transform.position, Vector3.up);
            if (!LlevaElAtaque)
            {
                // Regresa al exterior de su propio flanco. No sigue al gato ni se amontona detrás de quien golpea.
                Vector3 lado = Vector3.ProjectOnPlane(homePosition - pareja.homePosition, Vector3.up).normalized;
                Vector3 aLaGuardia = Vector3.ProjectOnPlane(homePosition + lado * 0.7f - transform.position, Vector3.up);
                GuardaElFlanco = aLaGuardia.sqrMagnitude < 0.12f * 0.12f;
                Face(GuardaElFlanco ? toTarget : aLaGuardia);
                if (!GuardaElFlanco)
                    controller.Move(Vector3.ClampMagnitude(aLaGuardia, moveSpeed * Time.deltaTime) + Vector3.down * (2f * Time.deltaTime));
                return;
            }
            GuardaElFlanco = false;
            Face(toTarget);
            if (toTarget.magnitude <= engageDistance && FacingTarget(toTarget))
            {
                // Espera su turno donde está, sin echarse encima del gato.
                if (!MayAttack) return;
                pattern = sweepEnabled && toTarget.magnitude < sweepCloseDistance ? Pattern.Sweep : Pattern.Roots;
                Enter(State.Windup);
                return;
            }
            if (parejaDelPorche && tieneTurno && pareja && pareja.isActiveAndEnabled &&
                pareja.Current == State.Approach && toTarget.magnitude > engageDistance)
            {
                AvanzarEnElPorche(toTarget);
                return;
            }
            tiempoAtascada = recorridoLateral = 0f;
            controller.Move((toTarget.normalized * moveSpeed + Vector3.down * 2f) * Time.deltaTime);
        }

        void OnControllerColliderHit(ControllerColliderHit hit)
        {
            if (parejaDelPorche && pareja && hit.collider == pareja.controller)
                contactoConPareja = true;
        }

        void AvanzarEnElPorche(Vector3 alGato)
        {
            Vector3 haciaGato = alGato.normalized;
            if (recorridoLateral > 0f)
            {
                Vector3 aLaPareja = Vector3.ProjectOnPlane(pareja.transform.position - transform.position, Vector3.up);
                float tramo = Vector3.Dot(aLaPareja, haciaGato);
                float ancho = controller.bounds.extents.x + pareja.controller.bounds.extents.x;
                if (tramo <= 0f || tramo >= alGato.magnitude || (aLaPareja - haciaGato * tramo).sqrMagnitude > ancho * ancho)
                    tiempoAtascada = recorridoLateral = 0f;
            }
            bool rodeando = recorridoLateral > 0f;
            Vector3 direccion = rodeando ? direccionLateral : haciaGato;
            float paso = moveSpeed * Time.deltaTime;
            Vector3 antes = transform.position;
            contactoConPareja = false;
            controller.Move(direccion * paso + Vector3.down * (2f * Time.deltaTime));
            float avance = Vector3.Dot(transform.position - antes, direccion);
            if (rodeando)
            {
                recorridoLateral = Mathf.Max(0f, recorridoLateral - Mathf.Max(0f, avance));
                // Al encontrar una pared lateral, vuelve a medir el atasco y prueba el lado contrario.
                tiempoAtascada = avance < paso * .2f ? tiempoAtascada + Time.deltaTime : 0f;
                if (tiempoAtascada >= .45f) recorridoLateral = 0f;
                if (recorridoLateral <= .01f) tiempoAtascada = recorridoLateral = 0f;
                return;
            }
            tiempoAtascada = contactoConPareja && avance < paso * .2f ? tiempoAtascada + Time.deltaTime : 0f;
            if (tiempoAtascada < .75f) return;

            direccionLateral = Vector3.Cross(Vector3.up, haciaGato) * ladoDePaso;
            ladoDePaso = -ladoDePaso;
            recorridoLateral = controller.bounds.extents.x + pareja.controller.bounds.extents.x + .12f;
            tiempoAtascada = 0f;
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
            // Se echa hacia atrás: el aviso se lee por la postura, el sello y el suelo (la figura de primitivas; el modelo
            // tiene sus clips y CortezaAnimator anula esta inclinación).
            float t = Mathf.Clamp01(stateTime / WindupDuration);
            if (body != null) body.localRotation = Quaternion.Euler(-18f * Mathf.SmoothStep(0f, 1f, t), 0f, 0f);
            if (t >= 1f)
            {
                struckThisSwing = false;
                Enter(State.Strike);
            }
        }

        void UpdateStrike()
        {
            float t = Mathf.Clamp01(stateTime / StrikeDuration);
            if (body != null) body.localRotation = Quaternion.Euler(Mathf.Lerp(-18f, 28f, t), 0f, 0f);
            bool inArea = pattern == Pattern.Sweep ? TargetInSweepArea() : TargetInStrikeArea();
            if (!struckThisSwing && inArea)
            {
                struckThisSwing = true;
                if (FirstStrikeTime < 0f) FirstStrikeTime = Time.time;
                targetHealth.TakeHit(new Hit { Source = gameObject, Direction = HitDirection(), Amount = 1 });
            }
            if (t >= 1f) Enter(State.Recovery);
        }

        void UpdateRecovery()
        {
            // Recuperación larga e inclinada hacia delante: el momento de golpear.
            float t = Mathf.Clamp01(stateTime / RecoveryDuration);
            if (body != null) body.localRotation = Quaternion.Euler(Mathf.Lerp(28f, 0f, Mathf.SmoothStep(0.6f, 1f, t)), 0f, 0f);
            if (t >= 1f && !EsperaElPrimerGolpe) Enter(State.Approach);
        }

        void Disarm()
        {
            // Una Corteza vencida queda a la vista aunque se cargue la partida con ella aún dentro del mojón.
            if (Emerging) Show(1f);
            Enter(State.Disarmed);
            sealOut = false;
            if (body != null)
            {
                body.localRotation = Quaternion.identity;
                body.localScale = new Vector3(1f, 0.55f, 1f);
            }
            if (dropOnDisarm != null) dropOnDisarm.SetActive(true);
        }

        /// <summary>El sello parpadea y se apaga; tras <see cref="vanishDelay"/> los restos se hunden y desaparecen.</summary>
        void UpdateDisarmed()
        {
            ActualizarBrilloBotin();
            if (vanished) return;
            if (!sealOut)
            {
                float u = stateTime / Mathf.Max(0.01f, sealFlickerSeconds);
                float level = 0f;
                if (u < 1f)
                    foreach (Vector2 step in Flicker)
                        if (u >= step.x) level = step.y;
                if (u >= 1f) sealOut = true;
                SetSeal(sealCharged * (2.5f * level));
                SetSealCracks(level);
            }
            if (stateTime < vanishDelay) return;
            float s = Mathf.Clamp01((stateTime - vanishDelay) / Mathf.Max(0.01f, sinkSeconds));
            // Arranca despacio y se acelera: se la traga la tierra.
            if (body != null) body.localPosition = Vector3.down * (sinkDepth * s * s);
            // Hundida a medias ya no estorba al gato.
            if (s > 0.25f && controller.enabled) controller.enabled = false;
            if (s >= 1f) Vanish();
        }

        // El botín tiene su propio hito. En el porche, por ejemplo, la primera astilla
        // aún no puede recogerse mientras siga en pie la segunda Corteza.
        void ActualizarBrilloBotin()
        {
            if (!botin || !botin.isActiveAndEnabled || !piezaBotin || !piezaBotin.enabled
                || !piezaBotin.gameObject.activeInHierarchy || piezaBotin.forceRenderingOff
                || Core.GameState.IsConsumed(botin.PersistentId) || botin.GetAvailability(null, out _) != Availability.Ready)
            {
                ApagarBrilloBotin();
                return;
            }
            if (!brilloBotin)
            {
                // Un dibujo sobre la pieza real. Sin luces puntuales ni material por objeto.
                var b = new VfxLibrary.Builder(VfxKey.Recoger, botin.transform, VfxAssets.Shared);
                puntosBotin = new ParticleSystem.Particle[2];
                brilloBotin = b.Layer("Brillo del botín", true, VfxShape.Brillo, 1f, puntosBotin.Length);
                b.Look(brilloBotin, AnimationCurve.Linear(0f, 0f, 1f, 0f), .92f, 0f, .88f, .04f);
                var principal = brilloBotin.main;
                principal.loop = true;
                principal.scalingMode = ParticleSystemScalingMode.Shape;
            }
            if (!brilloBotin.isPlaying) brilloBotin.Play(false);
            Bounds limites = piezaBotin.bounds;
            Vector3 encima = limites.center + Vector3.up * (limites.extents.y + .025f);
            float pulso = Vfx.Vfx.ReducedMotion ? 0f : Mathf.Sin(Time.time * 2.6f);
            puntosBotin[0] = new ParticleSystem.Particle
            {
                position = encima, startSize = .51f + .035f * pulso,
                startColor = new Color(1f, .58f, .12f, .43f + .05f * pulso),
                startLifetime = 1f, remainingLifetime = 1f, randomSeed = 1
            };
            puntosBotin[1] = new ParticleSystem.Particle
            {
                position = encima + Vector3.up * (.10f + .018f * pulso), startSize = .135f,
                startColor = new Color(1f, .91f, .62f, .93f),
                startLifetime = 1f, remainingLifetime = 1f, randomSeed = 2
            };
            brilloBotin.SetParticles(puntosBotin, puntosBotin.Length);
        }

        void ApagarBrilloBotin()
        {
            if (brilloBotin && brilloBotin.isPlaying)
                brilloBotin.Stop(false, ParticleSystemStopBehavior.StopEmittingAndClear);
        }

        void Vanish()
        {
            vanished = true;
            if (body != null) body.gameObject.SetActive(false);
            controller.enabled = false;
        }

        /// <summary>Dentro del mojón: sin cuerpo visible ni colisión (el gato no choca con nada invisible).</summary>
        void Hide()
        {
            emerged = 0f;
            if (body != null)
            {
                body.localPosition = new Vector3(origenDeSalida.x,-emergeDepth,origenDeSalida.y);
                body.gameObject.SetActive(false);
            }
            controller.enabled = false;
        }

        void Show(float progress)
        {
            emerged = Mathf.Max(progress, 1e-4f);
            controller.enabled = true;
            if (body != null) body.gameObject.SetActive(true);
            Rise(0f);
        }

        /// <summary>Sube del suelo con un frenado al final y un leve vaivén, como algo que se desencaja.</summary>
        void Rise(float deltaTime)
        {
            emerged = Mathf.Min(1f, emerged + deltaTime / Mathf.Max(emergeSeconds, 0.01f));
            float k = 1f - (1f - emerged) * (1f - emerged) * (1f - emerged);
            if (body == null) return;
            // La cabeza rompe el suelo junto a la piedra. Solo después se desplaza hacia el eje del combate.
            // El CharacterController y el aviso del golpe permanecen en su punto de juego.
            float desdeLaPiedra = 1f - Mathf.SmoothStep(0f,1f,Mathf.InverseLerp(.23f,1f,emerged));
            body.localPosition = new Vector3(origenDeSalida.x * desdeLaPiedra,
                -emergeDepth * (1f-k), origenDeSalida.y * desdeLaPiedra);
            float sway = Mathf.Sin(emerged * Mathf.PI * 3f) * (1f - emerged) * 9f;
            body.localRotation = Quaternion.Euler(sway, 0f, -sway * 0.6f);
            if (emerged >= 1f) body.localRotation = Quaternion.identity;
        }

        bool TargetInStrikeArea()
        {
            if (targetCollider == null) return false;
            Vector3 local = transform.InverseTransformPoint(targetCollider.bounds.center);
            float radius = targetCollider.bounds.extents.x;
            return local.z > -radius && local.z < strikeReach + radius && Mathf.Abs(local.x) < strikeHalfWidth + radius;
        }

        /// <summary>El gato está en el abanico que barren las garras: a su alcance y a menos de sweepHalfAngle del frente.</summary>
        bool TargetInSweepArea()
        {
            if (targetCollider == null) return false;
            Vector3 local = transform.InverseTransformPoint(targetCollider.bounds.center);
            float radius = targetCollider.bounds.extents.x;
            float distance = new Vector2(local.x, local.z).magnitude;
            if (distance > sweepRadius + radius) return false;
            // Pegado a su cuerpo cuenta siempre; si no, el ángulo con el margen del tamaño del gato.
            if (distance <= controller.radius + radius) return true;
            float angle = Mathf.Abs(Mathf.Atan2(local.x, local.z) * Mathf.Rad2Deg);
            return angle <= sweepHalfAngle + Mathf.Asin(Mathf.Clamp01(radius / distance)) * Mathf.Rad2Deg;
        }

        /// <summary>Hacia dónde empuja el golpe: las raíces, de frente; el barrido, de lado (de su derecha a su izquierda).</summary>
        Vector3 HitDirection()
        {
            if (pattern != Pattern.Sweep || targetCollider == null) return transform.forward;
            Vector3 radial = Vector3.ProjectOnPlane(targetCollider.bounds.center - transform.position, Vector3.up).normalized;
            Vector3 across = Vector3.Cross(Vector3.up, radial);
            return (radial + across).normalized;
        }

        bool FacingTarget(Vector3 toTarget) => Vector3.Angle(transform.forward, toTarget) < 20f;

        void Face(Vector3 direction)
        {
            if (direction.sqrMagnitude < 1e-4f) return;
            transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(direction), turnSpeed * Time.deltaTime);
        }

        void SetTelegraph(bool visible)
        {
            // La marca simple solo sirve para el ataque de raíces (es su franja).
            if (telegraph != null) telegraph.SetActive(visible && pattern == Pattern.Roots);
        }

        void SetSeal(Color emission)
        {
            if (seal == null) return;
            Init();
            seal.GetPropertyBlock(sealBlock, 0);
            sealBlock.SetColor("_EmissionColor", emission);
            seal.SetPropertyBlock(sealBlock, 0);
        }

        /// <summary>La luz de las grietas del sello (sus otros materiales emisivos), de 0 (apagada) a 1 (la suya).</summary>
        void SetSealCracks(float level)
        {
            if (seal == null) return;
            Init();
            if (sealGlow == null) return;
            for (int i = 1; i < sealGlow.Length; i++)
            {
                if (sealGlow[i].maxColorComponent <= 0.001f) continue;
                seal.GetPropertyBlock(sealBlock, i);
                sealBlock.SetColor("_EmissionColor", sealGlow[i] * level);
                seal.SetPropertyBlock(sealBlock, i);
            }
        }
    }
}
