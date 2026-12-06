using System;
using System.Collections.Generic;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Player;
using ElBosque.Vfx;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>
    /// Ataque ligero en cadena, esquiva y daño del gato (H04, H05; §10.3, §10.7). Los tiempos están en <see cref="CatMoves"/>.
    /// Solo en ISO y con el encuadre estable.
    /// - Cadena de tres golpes (golpe, revés, remate): pulsar dentro de la ventana de un golpe guarda el siguiente, que
    ///   empieza en su punto de corte; pulsar hasta 0,12 s después de acabar también lo sigue. Tras el remate, que tiene la
    ///   recuperación más larga, se vuelve a empezar. Pulsar antes de la ventana activa no cuenta.
    /// - Cada golpe se orienta hacia el enemigo más cercano dentro de un cono (apuntado suave, sin fijar la cámara) y avanza
    ///   un tramo corto hacia él, respetando colisiones y sin meterse encima. Durante el golpe no se camina; al final de la
    ///   recuperación mover el stick la corta.
    /// - Golpe que conecta: parada de golpe, trauma de cámara, efecto de impacto y sonido en el mismo fotograma del contacto,
    ///   y el golpe le dice a lo golpeado cuánto retrocede y qué paso de la cadena es. Al aire: solo la estela y el silbido.
    /// - Un golpe termina su recuperación antes de una esquiva (§10.7, también si se cortó andando); la esquiva pulsada en
    ///   sus últimos 0,12 s se hace al acabar. No se cancela el tramo activo.
    /// - Esquiva: arranca en el mismo fotograma de la pulsación, hacia el stick (o hacia atrás sin stick), invulnerable al
    ///   principio, frena con polvo y se detiene ante una pared en lugar de deslizarse por ella.
    /// - Recibir un golpe: parada, retroceso, un momento sin poder actuar (la pulsación de esquiva se guarda) y la protección
    ///   de <see cref="Health"/>.
    /// Lo que pasa queda en <see cref="CombatLog"/> para medirlo. Va después de CatMotor en cada fotograma (orden fijo en
    /// todas las escenas): el motor ya se ha movido cuando un golpe o una esquiva lo toman.
    /// </summary>
    [DefaultExecutionOrder(10)]
    public class CatCombat : MonoBehaviour
    {
        [SerializeField] PlayerInputReader input;
        [SerializeField] CatMotor motor;
        [SerializeField] Health health;
        [SerializeField] CameraDirector director;
        [Tooltip("Destello de primitivas de los constructores antiguos. Con la biblioteca de efectos (ElBosque.Vfx) ya no se enciende.")]
        [SerializeField] GameObject slashVisual;
        [SerializeField] LayerMask hitMask = ~0;

        enum State { Ready, Attacking, Dodging, DodgeRecovery, Hurt }

        const float BodyHeight = 0.45f;
        /// <summary>Con el gato vencido y nadie que lo recoja (sin encuentro activo), se le devuelve el control.</summary>
        const float DefeatFailsafe = 4f;

        State state;
        float stateTime;
        float dodgeBufferedUntil = -1f;
        float attackBufferedUntil = -1f;
        float dodgeAllowedAt = -1f;

        int step;
        int lastStep = -1;
        float lastEndedAt = -10f;
        bool queued;
        bool activeBegun;
        bool activeDone;
        bool connected;
        Collider aimCollider;
        internal EncounterController DefensaDelPorche { get; set; }
        float lungeTotal;
        float lungeDone;

        Vector3 dodgeDirection;
        Vector3 dodgeStart;
        float dodgeTravelled;
        bool dodgeBackward;
        bool dodgeBrakeDust;
        bool wasInvulnerable;

        Vector3 hurtDirection;
        float hurtPushed;
        int hurtFrame = -1;

        readonly HashSet<IDamageable> struck = new HashSet<IDamageable>();
        readonly Collider[] overlap = new Collider[24];

        /// <summary>Empieza un golpe de la cadena (paso 0–2).</summary>
        public event Action<CatMoves.Attack, int> AttackStarted;
        /// <summary>Primer fotograma de la ventana activa de un golpe.</summary>
        public event Action<CatMoves.Attack, int> AttackActive;
        /// <summary>Un golpe alcanza algo por primera vez en ese golpe; punto de contacto.</summary>
        public event Action<CatMoves.Attack, Vector3> AttackConnected;
        /// <summary>Empieza una esquiva; true si es hacia atrás (sin stick).</summary>
        public event Action<bool> DodgeStarted;
        /// <summary>El gato encaja un golpe (también el último).</summary>
        public event Action<Hit> HurtStarted;

        public bool IsAttacking => state == State.Attacking;
        public bool IsDodging => state == State.Dodging;
        public bool IsDodgeRecovering => state == State.DodgeRecovery;
        public bool IsHurt => state == State.Hurt;
        /// <summary>Invulnerable en la ventana inicial de la esquiva (<see cref="CatMoves.Dodge"/>).</summary>
        public bool IsInvulnerable => state == State.Dodging && stateTime >= CatMoves.Dodge.InvulnerableStart && stateTime <= CatMoves.Dodge.InvulnerableEnd;
        public int SwingsStarted { get; private set; }
        public int SwingsConnected { get; private set; }
        public int DodgesStarted { get; private set; }
        /// <summary>Paso de la cadena del golpe en curso (0 golpe, 1 revés, 2 remate); −1 sin golpe.</summary>
        public int ChainStep => state == State.Attacking ? step : -1;
        public CatMoves.Attack CurrentAttack => state == State.Attacking ? CatMoves.Chain[step] : null;
        public bool DodgingBackward => state == State.Dodging && dodgeBackward;
        /// <summary>Segundos desde que empezó la acción en curso.</summary>
        public float ActionTime => stateTime;
        /// <summary>El pulso de resonancia espera: golpe antes de su punto de corte, esquiva o golpe recibido.</summary>
        public bool BlocksPulse => (state == State.Attacking && stateTime < CatMoves.Chain[step].CancelAt) || state == State.Dodging || state == State.Hurt;
        /// <summary>Fase legible para el registro y las pruebas.</summary>
        public string Phase
        {
            get
            {
                switch (state)
                {
                    case State.Attacking:
                        CatMoves.Attack m = CatMoves.Chain[step];
                        return m.Name + (stateTime < m.ActiveStart ? " preparación" : stateTime <= m.ActiveEnd ? " activo" : " recuperación");
                    case State.Dodging: return IsInvulnerable ? "esquiva invulnerable" : "esquiva";
                    case State.DodgeRecovery: return "recuperación de esquiva";
                    case State.Hurt: return health.IsAlive ? "herido" : "vencido";
                    default: return "listo";
                }
            }
        }

        void Awake()
        {
            health.Invulnerable = () => IsInvulnerable;
            if (slashVisual != null) slashVisual.SetActive(false);
        }

        void OnEnable() => health.Damaged += OnDamaged;

        void OnDisable()
        {
            health.Damaged -= OnDamaged;
            if (motor != null) motor.Unlock(this);
        }

        bool CanAct => input.IsGameplay && director.Target == CameraDirector.Mode.Iso && director.IsCameraSafe
            && !motor.IsBusy && !motor.IsLockedByOther(this) && health.IsAlive;

        bool DodgeWanted => Time.time <= dodgeBufferedUntil;
        bool AttackWanted => Time.time <= attackBufferedUntil;

        void Update()
        {
            stateTime += Time.deltaTime;
            if (input.DodgePressedThisFrame)
            {
                dodgeBufferedUntil = Time.time + CatMoves.Dodge.Buffer;
                CombatLog.Add($"pulsa esquiva ({Phase})");
            }
            bool attackPressed = input.AttackPressedThisFrame;
            if (attackPressed)
            {
                attackBufferedUntil = Time.time + CatMoves.Dodge.Buffer;
                CombatLog.Add($"pulsa ataque ({Phase})");
            }

            switch (state)
            {
                case State.Ready:
                    if (!CanAct) break;
                    if (DodgeWanted && Time.time >= dodgeAllowedAt) StartDodge();
                    else if (AttackWanted) StartAttack(NextStep(), 0f);
                    break;
                case State.Attacking:
                    if (attackPressed && !queued && step < CatMoves.Chain.Length - 1 && stateTime >= CatMoves.Chain[step].ChainOpen)
                    {
                        queued = true;
                        attackBufferedUntil = -1f;
                        CombatLog.Add($"cadena guardada: {CatMoves.Chain[step + 1].Name}");
                    }
                    UpdateAttack();
                    break;
                case State.Dodging:
                    UpdateDodge();
                    break;
                case State.DodgeRecovery:
                    // Se puede caminar y golpear, pero no encadenar otra esquiva.
                    if (stateTime >= CatMoves.Dodge.Recovery)
                    {
                        CombatLog.Add("fin de la recuperación de la esquiva");
                        Enter(State.Ready);
                    }
                    else if (CanAct && AttackWanted) StartAttack(0, 0f);
                    break;
                case State.Hurt:
                    UpdateHurt();
                    break;
            }
        }

        /// <summary>Corta cualquier acción en curso (derrota, reinicio).</summary>
        public void Cancel()
        {
            dodgeBufferedUntil = -1f;
            attackBufferedUntil = -1f;
            dodgeAllowedAt = -1f;
            queued = false;
            lastStep = -1;
            Enter(State.Ready);
        }

        void Enter(State next, float carry = 0f)
        {
            state = next;
            stateTime = carry;
            // El golpe, la esquiva y el golpe recibido toman el desplazamiento; la gravedad sigue.
            if (next == State.Attacking || next == State.Dodging || next == State.Hurt) motor.Lock(this);
            else motor.Unlock(this);
        }

        // ---------- cadena ----------

        int NextStep()
        {
            bool chained = lastStep >= 0 && lastStep < CatMoves.Chain.Length - 1 && Time.time - lastEndedAt <= CatMoves.ChainGrace;
            return chained ? lastStep + 1 : 0;
        }

        void StartAttack(int index, float carry)
        {
            CatMoves.Attack m = CatMoves.Chain[index];
            step = index;
            queued = false;
            activeBegun = false;
            activeDone = false;
            connected = false;
            attackBufferedUntil = -1f;
            struck.Clear();
            SwingsStarted++;

            Vector3 intent = motor.WorldDirection(input.Move);
            if (intent.sqrMagnitude < 0.04f)
            {
                intent = transform.forward;
                // Solo un zarpazo parado junto al sello expuesto de S06 puede aprovechar este giro.
                // El stick conserva su dirección y el golpe sigue pasando por su caja y su avance normales.
                if (index == 0 && input.Move.sqrMagnitude < .0001f && motor.PlanarVelocity.sqrMagnitude < .04f && DefensaDelPorche && DefensaDelPorche.isActiveAndEnabled
                    && DefensaDelPorche.AmenazaNocturna is Corteza defensa && defensa.SelloExpuesto
                    && defensa.AlAlcanceDelZarpazo(transform.position))
                {
                    intent = defensa.transform.position - transform.position;
                    motor.FaceTowards(intent);
                }
            }
            intent = Flat(intent).normalized;
            aimCollider = FindTarget(intent, out float distance);
            lungeTotal = aimCollider != null ? Mathf.Clamp(distance - CatMoves.Assist.ContactGap, 0f, m.Lunge) : m.Lunge;
            lungeDone = 0f;
            // Sin objetivo se golpea hacia el stick, como siempre; con objetivo se gira hacia él durante la preparación.
            if (aimCollider == null) motor.FaceTowards(intent);
            motor.ClearPlanarVelocity();

            Enter(State.Attacking, carry);
            dodgeAllowedAt = Time.time - carry + m.Duration;
            CombatLog.Add($"inicia {m.Name} (paso {index + 1}) · objetivo {(aimCollider != null ? aimCollider.name + $" a {distance:0.00} m" : "ninguno")} · avance {lungeTotal:0.00} m");
            AttackStarted?.Invoke(m, index);
            UpdateAttack();
        }

        void UpdateAttack()
        {
            CatMoves.Attack m = CatMoves.Chain[step];
            if (stateTime < m.ActiveStart) Aim();
            Lunge(m);

            if (!activeBegun && stateTime >= m.ActiveStart) BeginActive(m);
            if (activeBegun && !activeDone)
            {
                Strike(m);
                if (stateTime >= m.ActiveEnd)
                {
                    activeDone = true;
                    CombatLog.Add($"fin de la ventana activa de {m.Name}{(connected ? "" : " (al aire)")}");
                }
            }

            if (queued && stateTime >= m.CancelAt && CanActIgnoringSelf())
            {
                lastStep = step;
                lastEndedAt = Time.time;
                StartAttack(step + 1, stateTime - m.CancelAt);
                return;
            }
            if (!queued && activeDone && stateTime >= m.MoveCancelAt && stateTime < m.Duration && !DodgeWanted && input.Move.sqrMagnitude > 0.04f)
            {
                CombatLog.Add($"corta la recuperación de {m.Name} andando");
                EndAttack(m);
                return;
            }
            if (stateTime >= m.Duration) EndAttack(m);
        }

        // Durante el golpe el motor está tomado por este mismo componente.
        bool CanActIgnoringSelf() => input.IsGameplay && director.Target == CameraDirector.Mode.Iso && director.IsCameraSafe && health.IsAlive;

        void EndAttack(CatMoves.Attack m)
        {
            lastStep = step;
            lastEndedAt = Time.time;
            CombatLog.Add($"fin de {m.Name}: recuperación terminada a los {stateTime:0.000} s");
            Enter(State.Ready);
        }

        void Aim()
        {
            if (aimCollider == null || !aimCollider.enabled) return;
            Vector3 to = Flat(Closest(aimCollider, transform.position + Vector3.up * BodyHeight) - transform.position);
            if (to.sqrMagnitude < 1e-4f) return;
            transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(to, Vector3.up), CatMoves.Assist.TurnRate * Time.deltaTime);
        }

        void Lunge(CatMoves.Attack m)
        {
            if (lungeTotal <= 0f) return;
            float span = Mathf.Max(1e-3f, m.LungeEnd - m.LungeStart);
            float u = Mathf.Clamp01((stateTime - m.LungeStart) / span);
            float want = lungeTotal * (1f - (1f - u) * (1f - u));
            float length = want - lungeDone;
            lungeDone = want;
            if (length <= 1e-4f) return;
            // No se mete encima del objetivo aunque este se mueva.
            if (aimCollider != null && aimCollider.enabled)
                length = Mathf.Min(length, Mathf.Max(0f, Flat(Closest(aimCollider, transform.position + Vector3.up * BodyHeight) - transform.position).magnitude - CatMoves.Assist.ContactGap));
            if (length > 1e-4f) motor.MoveBy(transform.forward * length);
        }

        void BeginActive(CatMoves.Attack m)
        {
            activeBegun = true;
            CombatLog.Add($"primer fotograma activo de {m.Name}");
            Vector3 at = transform.position + transform.forward * 0.4f + Vector3.up * BodyHeight;
            if (m.Hand == CatMoves.Hand.Both) CombatFeel.PlayOwn(SoundKeys.CatSwingHeavy, SoundKeys.CatSwing, at, 0f, 1f);
            else GameAudio.PlayAt(SoundKeys.CatSwing, at);
            // El arco del zarpazo, orientado al frente y pegado al gato (sigue el avance del golpe). En el centro del gato: el
            // arco ya va dibujado de 0,48 a 0,78 m por delante (VfxKey.EstelaGolpe1); adelantado 0,3 m acababa más lejos que el golpe.
            Vfx.Vfx.Attach(m.Trail, transform, new Vector3(0f, BodyHeight, 0f));
            if (m.GroundSlam) Vfx.Vfx.Play(VfxKey.PolvoAterrizaje, transform.position + transform.forward * (m.Reach * 0.6f), transform.forward, 0.8f);
            AttackActive?.Invoke(m, step);
        }

        void Strike(CatMoves.Attack m)
        {
            Vector3 center = transform.position + transform.forward * (m.Reach * 0.5f) + Vector3.up * BodyHeight;
            var halfExtents = new Vector3(m.HalfWidth, BodyHeight, m.Reach * 0.5f);
            int count = Physics.OverlapBoxNonAlloc(center, halfExtents, overlap, transform.rotation, hitMask, QueryTriggerInteraction.Ignore);
            Vector3 paw = transform.position + transform.forward * (m.Reach * 0.7f) + Vector3.up * BodyHeight;
            for (int i = 0; i < count; i++)
            {
                if (overlap[i].transform.IsChildOf(transform)) continue;
                IDamageable target = overlap[i].GetComponentInParent<IDamageable>();
                if (target == null || ReferenceEquals(target, health) || !target.IsAlive) continue;
                // Un golpe por objetivo y golpe, aunque la ventana dure varios fotogramas.
                if (!struck.Add(target)) continue;
                var targetHealth = target as Health;
                int before = targetHealth != null ? targetHealth.HitsTaken : -1;
                Vector3 point = Closest(overlap[i], paw);
                target.TakeHit(new Hit
                {
                    Source = gameObject, Direction = transform.forward, Amount = m.Damage, Knockback = m.Knockback, Chain = step + 1,
                    Point = point, HasPoint = true,
                });
                bool landed = targetHealth == null || targetHealth.HitsTaken > before;
                if (!landed)
                {
                    CombatLog.Add($"{m.Name} toca {overlap[i].name}, protegido");
                    continue;
                }
                if (connected) continue;
                Connect(m, point, overlap[i]);
            }
        }

        void Connect(CatMoves.Attack m, Vector3 point, Collider target)
        {
            connected = true;
            SwingsConnected++;
            CombatLog.Add($"contacto de {m.Name} con {target.name} en {point.x:0.00} {point.y:0.00} {point.z:0.00}");
            // Todo en este mismo fotograma: efecto, sonido, parada y cámara.
            Vfx.Vfx.Play(m.Impact, point, transform.forward, m.ImpactScale);
            if (m.Hand == CatMoves.Hand.Both) CombatFeel.PlayOwn(SoundKeys.HitHeavy, SoundKeys.ObjectBreak, point, 0f, 0.7f);
            HitStop.Request(m.HitStop);
            if (director != null) director.AddTrauma(m.Trauma);
            AttackConnected?.Invoke(m, point);
        }

        /// <summary>El enemigo vivo más cercano dentro del alcance y el cono del apuntado; distancia hasta su superficie.</summary>
        Collider FindTarget(Vector3 intent, out float distance)
        {
            distance = 0f;
            Vector3 origin = transform.position + Vector3.up * BodyHeight;
            int count = Physics.OverlapSphereNonAlloc(origin, CatMoves.Assist.Range + 0.6f, overlap, hitMask, QueryTriggerInteraction.Ignore);
            Collider best = null;
            float bestScore = float.PositiveInfinity;
            for (int i = 0; i < count; i++)
            {
                Collider candidate = overlap[i];
                if (candidate.transform.IsChildOf(transform)) continue;
                IDamageable target = candidate.GetComponentInParent<IDamageable>();
                if (target == null || ReferenceEquals(target, health) || !target.IsAlive) continue;
                Vector3 to = Flat(Closest(candidate, origin) - transform.position);
                float d = to.magnitude;
                if (d > CatMoves.Assist.Range) continue;
                float angle = d < 0.05f ? 0f : Vector3.Angle(intent, to);
                if (angle > CatMoves.Assist.HalfAngle) continue;
                float score = d + angle / 90f;
                if (score >= bestScore) continue;
                bestScore = score;
                best = candidate;
                distance = d;
            }
            return best;
        }

        // ---------- esquiva ----------

        void StartDodge()
        {
            dodgeBufferedUntil = -1f;
            attackBufferedUntil = -1f;
            Vector3 wish = motor.WorldDirection(input.Move);
            dodgeBackward = wish.sqrMagnitude <= 0.04f;
            // Sin dirección se retrocede: recolocarse sin dar la espalda al peligro. Con dirección, el cuerpo va hacia ella.
            dodgeDirection = dodgeBackward ? -Flat(transform.forward).normalized : Flat(wish).normalized;
            if (!dodgeBackward) motor.FaceTowards(dodgeDirection);
            motor.ClearPlanarVelocity();
            dodgeTravelled = 0f;
            dodgeBrakeDust = false;
            wasInvulnerable = false;
            dodgeStart = transform.position;
            DodgesStarted++;
            // El fotograma de la pulsación ya cuenta: el gato se mueve en él (arranque inmediato).
            Enter(State.Dodging, Time.deltaTime);
            CombatLog.Add($"inicia la esquiva {(dodgeBackward ? "hacia atrás" : "hacia el stick")} desde {dodgeStart.x:0.00} {dodgeStart.z:0.00}");
            Vfx.Vfx.Play(VfxKey.PolvoEsquiva, transform.position, dodgeDirection);
            DodgeStarted?.Invoke(dodgeBackward);
            UpdateDodge();
        }

        void UpdateDodge()
        {
            bool invulnerable = IsInvulnerable;
            if (invulnerable != wasInvulnerable)
            {
                CombatLog.Add(invulnerable ? $"invulnerable desde {stateTime:0.000} s" : $"vulnerable desde {stateTime:0.000} s");
                wasInvulnerable = invulnerable;
            }
            float t = Mathf.Clamp01(stateTime / CatMoves.Dodge.Duration);
            float target = CatMoves.Dodge.Distance * (1f - Mathf.Pow(1f - t, CatMoves.Dodge.EaseOut));
            float length = target - dodgeTravelled;
            if (length > 1e-4f)
            {
                Vector3 moved = motor.MoveBy(dodgeDirection * length);
                float along = Vector3.Dot(moved, dodgeDirection);
                dodgeTravelled += length;
                // Una pared detiene la esquiva en lugar de deslizar al gato a lo largo de ella.
                if (length > 0.004f && along < length * 0.5f)
                {
                    CombatLog.Add("la esquiva choca con algo y se detiene");
                    BrakeDust();
                    EndDodge();
                    return;
                }
            }
            if (!dodgeBrakeDust && t >= CatMoves.Dodge.BrakeDustAt) BrakeDust();
            if (t >= 1f) EndDodge();
        }

        void BrakeDust()
        {
            dodgeBrakeDust = true;
            Vfx.Vfx.Play(VfxKey.PolvoFrenada, transform.position, dodgeDirection);
        }

        void EndDodge()
        {
            Vector3 moved = Flat(transform.position - dodgeStart);
            CombatLog.Add($"fin de la esquiva: {moved.magnitude:0.000} m en {stateTime:0.000} s");
            Enter(State.DodgeRecovery);
        }

        // ---------- golpe recibido ----------

        void OnDamaged(Hit hit)
        {
            bool alive = health.IsAlive;
            CombatLog.Add($"el gato recibe un golpe de {(hit.Source != null ? hit.Source.name : "?")} (salud {health.Current}/{health.Max}, interrumpe {Phase})");
            Vector3 push = Flat(hit.Direction);
            hurtDirection = push.sqrMagnitude > 1e-4f ? push.normalized : -Flat(transform.forward).normalized;
            hurtPushed = 0f;
            hurtFrame = Time.frameCount;
            queued = false;
            attackBufferedUntil = -1f;
            dodgeAllowedAt = -1f;
            lastStep = -1;
            Vfx.Vfx.Play(VfxKey.GatoHerido, transform.position + Vector3.up * BodyHeight, -hurtDirection);
            HitStop.Request(alive ? CatMoves.Hurt.HitStop : CatMoves.Defeat.HitStop);
            Enter(State.Hurt);
            HurtStarted?.Invoke(hit);
        }

        void UpdateHurt()
        {
            // El fotograma del golpe no cuenta (el golpe llega antes que este Update y su deltaTime es aún el normal): si no,
            // un tercio del retroceso (0,13 de 0,35 m) se hacía de golpe en el fotograma del contacto, la parada de golpe lo
            // enseñaba ya desplazado y lo que se veía retroceder después eran 0,21 m. Ahora empieza con la parada.
            if (Time.frameCount == hurtFrame)
            {
                stateTime = 0f;
                return;
            }
            float u = Mathf.Clamp01(stateTime / CatMoves.Hurt.KnockbackSeconds);
            float want = CatMoves.Hurt.Knockback * (1f - (1f - u) * (1f - u));
            float length = want - hurtPushed;
            hurtPushed = want;
            if (length > 1e-4f) motor.MoveBy(hurtDirection * length);
            if (health.IsAlive && stateTime >= CatMoves.Hurt.HitStun)
            {
                CombatLog.Add("fin del golpe recibido");
                Enter(State.Ready);
            }
            else if (!health.IsAlive && stateTime >= DefeatFailsafe) Enter(State.Ready);
        }

        // ---------- utilidades ----------

        static Vector3 Flat(Vector3 v) => Vector3.ProjectOnPlane(v, Vector3.up);

        /// <summary>Punto de la colisión más cercano a <paramref name="point"/>, también para la cápsula de un CharacterController y mallas cóncavas.</summary>
        public static Vector3 Closest(Collider collider, Vector3 point)
        {
            switch (collider)
            {
                case CharacterController controller:
                {
                    Transform t = controller.transform;
                    Vector3 center = t.TransformPoint(controller.center);
                    float radius = controller.radius * Mathf.Max(Mathf.Abs(t.lossyScale.x), Mathf.Abs(t.lossyScale.z));
                    float half = Mathf.Max(0f, controller.height * Mathf.Abs(t.lossyScale.y) * 0.5f - radius);
                    Vector3 axisPoint = center + Vector3.up * Mathf.Clamp(point.y - center.y, -half, half);
                    Vector3 away = point - axisPoint;
                    return away.magnitude <= radius ? point : axisPoint + away.normalized * radius;
                }
                case MeshCollider mesh when !mesh.convex:
                case TerrainCollider _:
                    return collider.ClosestPointOnBounds(point);
                default:
                    return collider.ClosestPoint(point);
            }
        }

        void OnDrawGizmosSelected()
        {
            CatMoves.Attack m = CatMoves.Chain[Mathf.Clamp(step, 0, CatMoves.Chain.Length - 1)];
            Gizmos.color = new Color(1f, 0.7f, 0.2f, 0.5f);
            Gizmos.matrix = Matrix4x4.TRS(transform.position + transform.forward * (m.Reach * 0.5f) + Vector3.up * BodyHeight, transform.rotation, Vector3.one);
            Gizmos.DrawWireCube(Vector3.zero, new Vector3(m.HalfWidth * 2f, BodyHeight * 2f, m.Reach));
        }
    }
}
