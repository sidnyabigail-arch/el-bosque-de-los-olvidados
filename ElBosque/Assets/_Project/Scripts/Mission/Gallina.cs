using System.Collections.Generic;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Gallina de la aldea: vida de fondo, sin misión, sin diálogo y sin colisionador (el gato la atraviesa si la
    /// alcanza). Vagabundea despacio dentro de un círculo, se para, picotea y ladea la cabeza; si el gato se acerca, se
    /// aparta con un trotecillo sin salir de su zona. De noche duerme agachada y en silencio; durante una secuencia se
    /// queda quieta y callada. Con <see cref="Time.timeScale"/> a 0 (menú de pausa) no hace nada.
    /// Se anima por código, girando sus piezas rígidas (Art/scripts/fauna_gallinas.py): cada una tiene el origen en su
    /// articulación. El suelo se busca con un rayo corto y lo que estorba, con una esfera a la altura del cuerpo; así no
    /// se mete en casas, vallas ni en el cauce, cuyas orillas tienen bloqueos y además quedan más bajas que su zona.
    /// </summary>
    public class Gallina : MonoBehaviour
    {
        enum State { Idle, Walk, Peck, Look, Trot, Sleep }

        struct Pose
        {
            public float bodyPitch, bodyRoll, drop, headPitch, headYaw, headRoll, wing, legs;
        }

        /// <summary>Clave del banco de sonido. Una clave sin clip no rompe nada: el servicio avisa una vez.</summary>
        const string CluckKey = "gallina_cacareo";
        /// <summary>Con el gato más lejos no se pide el sonido: no se oiría y gastaría voces del banco.</summary>
        const float HearRange = 24f;
        /// <summary>Segundos mínimos entre dos cacareos del mismo grupo: nunca todas a la vez.</summary>
        const float FlockGap = 12f;
        const float ProbeHeight = 0.24f, ProbeRadius = 0.13f, ProbeAhead = 0.3f;
        const float RayUp = 0.5f, RayDown = 0.7f;
        /// <summary>Lo más que el suelo puede apartarse de la altura de su sitio: el talud del cauce queda fuera.</summary>
        const float MaxHeightOffset = 0.22f;
        const float MinGroundNormal = 0.8f;
        const float StepsPerMeter = 5f;
        const float PeckSeconds = 0.62f;

        static readonly float[] EscapeFan = { 0f, 35f, -35f, 70f, -70f, 110f, -110f };
        static readonly float[] EscapeLengths = { 1.5f, 0.9f };
        static readonly Dictionary<int, float> LastCluck = new Dictionary<int, float>();
        static readonly RaycastHit[] Hits = new RaycastHit[8];

        [Header("Zona")]
        [Tooltip("Centro del círculo en el que vive, en coordenadas de mundo.")]
        [SerializeField] Vector3 home;
        [SerializeField] float roamRadius = 2.3f;
        [Tooltip("Grupo: dentro de un mismo grupo no cacarean a la vez.")]
        [SerializeField] int flock;

        [Header("Conducta")]
        [SerializeField] float walkSpeed = 0.42f;
        [SerializeField] float trotSpeed = 1.35f;
        [SerializeField] float turnSpeed = 300f;
        [Tooltip("Distancia al gato a la que se aparta.")]
        [SerializeField] float scareRadius = 1.8f;
        [SerializeField] float minCluckSeconds = 10f;
        [SerializeField] float maxCluckSeconds = 30f;

        [Header("Piezas")]
        [SerializeField] Transform body;
        [SerializeField] Transform head;
        [SerializeField] Transform wingLeft;
        [SerializeField] Transform wingRight;
        [SerializeField] Transform legLeft;
        [SerializeField] Transform legRight;
        [Tooltip("Párpados cerrados: solo se ven mientras duerme.")]
        [SerializeField] GameObject eyelids;

        System.Random random;
        Transform cat;
        TimeOfDay time;
        CameraDirector director;
        DialogueRunner runner;
        State state = State.Idle;
        Pose pose;
        Vector3 bodyRest, headRest, target;
        float homeHeight, stateLeft, stateClock, stride, gait, smoothGait, idleYaw, idleLookIn, cluckIn, scareCheckIn;
        int lookSide = 1;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode() => LastCluck.Clear();

        void Awake()
        {
            random = new System.Random(System.Environment.TickCount ^ Mathf.RoundToInt(transform.position.x * 137f + transform.position.z * 311f));
            if (body != null) bodyRest = body.localPosition;
            if (head != null) headRest = head.localPosition;
            if (eyelids != null) eyelids.SetActive(false);
        }

        void Start()
        {
            var motor = FindAnyObjectByType<CatMotor>();
            if (motor != null) cat = motor.transform;
            time = FindAnyObjectByType<TimeOfDay>();
            director = FindAnyObjectByType<CameraDirector>();
            runner = FindAnyObjectByType<DialogueRunner>();
            homeHeight = FindGround(home, out float ground) ? ground : transform.position.y;
            if (FindGround(transform.position, out float here))
            {
                Vector3 p = transform.position;
                p.y = here;
                transform.position = p;
            }
            stateLeft = Range(0.4f, 3f);
            idleLookIn = Range(0.5f, 2.5f);
            cluckIn = Range(minCluckSeconds * 0.3f, maxCluckSeconds);
        }

        void Update()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f || body == null) return;

            bool night = time != null && time.Current == TimeOfDay.Phase.Night;
            bool sequence = Cinematics.Playing || (director != null && director.CinematicActive);
            gait = 0f;
            if (night)
            {
                if (state != State.Sleep) Enter(State.Sleep, 0f);
            }
            else if (state == State.Sleep)
            {
                Enter(State.Idle, Range(0.6f, 2f));
            }
            else if (sequence)
            {
                if (state != State.Idle) Enter(State.Idle, 1f);
            }
            else
            {
                React(dt);
                Think(dt);
                Cluck(dt);
            }
            stateClock += dt;
            Animate(dt);
        }

        // ---------- Conducta ----------

        void Enter(State next, float seconds)
        {
            state = next;
            stateLeft = seconds;
            stateClock = 0f;
            if (eyelids != null) eyelids.SetActive(next == State.Sleep);
        }

        void React(float dt)
        {
            scareCheckIn -= dt;
            if (cat == null || state == State.Trot || scareCheckIn > 0f) return;
            Vector3 away = Flat(transform.position - cat.position);
            if (away.sqrMagnitude > scareRadius * scareRadius) return;
            if (PickEscape(away, out Vector3 point))
            {
                target = point;
                Enter(State.Trot, 1.6f);
            }
            else
            {
                // Acorralada contra una valla: se queda, y lo vuelve a mirar en un momento.
                scareCheckIn = 0.5f;
            }
        }

        void Think(float dt)
        {
            stateLeft -= dt;
            switch (state)
            {
                case State.Walk:
                    if (stateLeft <= 0f || !Step(walkSpeed, dt)) Enter(State.Idle, Range(0.8f, 3f));
                    break;
                case State.Trot:
                    if (stateLeft <= 0f || !Step(trotSpeed, dt)) Enter(State.Idle, Range(0.4f, 1.2f));
                    break;
                case State.Peck:
                case State.Look:
                    if (stateLeft <= 0f) Enter(State.Idle, Range(0.6f, 2.2f));
                    break;
                default:
                    idleLookIn -= dt;
                    if (idleLookIn <= 0f)
                    {
                        idleLookIn = Range(0.8f, 2.6f);
                        idleYaw = Range(-14f, 14f);
                    }
                    if (stateLeft <= 0f) ChooseNext();
                    break;
            }
        }

        void ChooseNext()
        {
            double roll = random.NextDouble();
            if (roll < 0.45 && PickWander(out Vector3 point))
            {
                target = point;
                Enter(State.Walk, 7f);
            }
            else if (roll < 0.82)
            {
                Enter(State.Peck, PeckSeconds * random.Next(2, 5));
            }
            else
            {
                lookSide = random.NextDouble() < 0.5 ? -1 : 1;
                Enter(State.Look, Range(0.9f, 1.7f));
            }
        }

        bool PickWander(out Vector3 point)
        {
            for (int i = 0; i < 6; i++)
            {
                float angle = Range(0f, Mathf.PI * 2f), reach = roamRadius * Mathf.Sqrt(Range(0f, 1f));
                point = home + new Vector3(Mathf.Cos(angle), 0f, Mathf.Sin(angle)) * reach;
                Vector3 to = Flat(point - transform.position);
                if (to.sqrMagnitude < 0.25f) continue;
                if (PathFree(to.normalized, to.magnitude)) return true;
            }
            point = transform.position;
            return false;
        }

        /// <summary>Hacia dónde apartarse: lo más opuesto al gato que quede libre y dentro de su zona.</summary>
        bool PickEscape(Vector3 away, out Vector3 point)
        {
            Vector3 basis = away.sqrMagnitude > 0.001f ? away.normalized : transform.forward;
            foreach (float angle in EscapeFan)
            {
                Vector3 direction = Quaternion.Euler(0f, angle, 0f) * basis;
                foreach (float length in EscapeLengths)
                {
                    if (!PathFree(direction, length)) continue;
                    point = transform.position + direction * length;
                    return true;
                }
            }
            point = transform.position;
            return false;
        }

        /// <summary>Da un paso hacia el objetivo. Devuelve false al llegar o si algo le corta el paso.</summary>
        bool Step(float speed, float dt)
        {
            Vector3 to = Flat(target - transform.position);
            float left = to.magnitude;
            if (left < 0.06f) return false;
            Quaternion look = Quaternion.LookRotation(to / left);
            transform.rotation = Quaternion.RotateTowards(transform.rotation, look, turnSpeed * dt);
            // Se encara antes de salir: no anda de lado.
            if (Quaternion.Angle(transform.rotation, look) > 55f) return true;

            float length = Mathf.Min(speed * dt, left);
            Vector3 direction = transform.forward;
            Vector3 next = transform.position + direction * length;
            if (Flat(next - home).sqrMagnitude > roamRadius * roamRadius) return false;
            if (Blocked(direction, ProbeAhead) || !WalkableAt(next, out float ground)) return false;
            next.y = Mathf.MoveTowards(transform.position.y, ground, dt);
            transform.position = next;
            stride += length * StepsPerMeter * Mathf.PI;
            gait = speed;
            return true;
        }

        bool PathFree(Vector3 direction, float length)
        {
            Vector3 end = transform.position + direction * length;
            if (Flat(end - home).sqrMagnitude > roamRadius * roamRadius) return false;
            if (Blocked(direction, length + ProbeRadius)) return false;
            return WalkableAt(transform.position + direction * (length * 0.5f), out _) && WalkableAt(end, out _);
        }

        bool Blocked(Vector3 direction, float length)
        {
            Vector3 origin = transform.position + Vector3.up * ProbeHeight;
            int count = Physics.SphereCastNonAlloc(origin, ProbeRadius, direction, Hits, length, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
            // Distancia 0 = ya lo tocaba al empezar: no cuenta, o se quedaría clavada para siempre junto a una valla.
            for (int i = 0; i < count; i++)
                if (Hits[i].distance > 0f && !IsCat(Hits[i].collider)) return true;
            return false;
        }

        bool WalkableAt(Vector3 point, out float ground) =>
            FindGround(point, out ground) && Mathf.Abs(ground - homeHeight) <= MaxHeightOffset;

        /// <summary>Altura del suelo bajo el punto: lo primero que toca un rayo corto, sin contar al gato.</summary>
        bool FindGround(Vector3 point, out float ground)
        {
            ground = point.y;
            Vector3 origin = new Vector3(point.x, point.y + RayUp, point.z);
            int count = Physics.RaycastNonAlloc(origin, Vector3.down, Hits, RayUp + RayDown, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
            int nearest = -1;
            for (int i = 0; i < count; i++)
                if (!IsCat(Hits[i].collider) && (nearest < 0 || Hits[i].distance < Hits[nearest].distance)) nearest = i;
            if (nearest < 0 || Hits[nearest].normal.y < MinGroundNormal) return false;
            ground = Hits[nearest].point.y;
            return true;
        }

        bool IsCat(Collider collider) => cat != null && collider.transform.IsChildOf(cat);

        void Cluck(float dt)
        {
            cluckIn -= dt;
            if (cluckIn > 0f) return;
            cluckIn = Range(minCluckSeconds, maxCluckSeconds);
            if (cat == null || Flat(cat.position - transform.position).sqrMagnitude > HearRange * HearRange) return;
            if (runner != null && runner.IsRunning) return;
            if (LastCluck.TryGetValue(flock, out float last) && Time.time - last < FlockGap) return;
            LastCluck[flock] = Time.time;
            GameAudio.PlayAt(CluckKey, transform.position + Vector3.up * 0.3f);
        }

        // ---------- Animación ----------

        void Animate(float dt)
        {
            Pose goal = default;
            float rate = 12f;
            switch (state)
            {
                case State.Idle:
                    goal.headYaw = idleYaw;
                    break;
                case State.Walk:
                    goal.bodyPitch = 5f;
                    goal.headPitch = -7f;
                    break;
                case State.Trot:
                    goal.bodyPitch = 12f;
                    goal.headPitch = -16f;
                    goal.wing = 24f + 12f * Mathf.Sin(stateClock * 26f);
                    rate = 18f;
                    break;
                case State.Peck:
                    float peck = PeckCurve(Mathf.Repeat(stateClock / PeckSeconds, 1f));
                    goal.bodyPitch = 36f * peck;
                    goal.headPitch = 62f * peck;
                    rate = 30f;
                    break;
                case State.Look:
                    goal.headPitch = -4f;
                    goal.headYaw = 34f * lookSide;
                    goal.headRoll = 20f * lookSide;
                    rate = 9f;
                    break;
                case State.Sleep:
                    goal.bodyPitch = 5f;
                    goal.drop = -0.058f + 0.0018f * Mathf.Sin(stateClock * 1.5f);
                    goal.headPitch = 30f;
                    goal.headYaw = 20f;
                    goal.headRoll = 9f;
                    goal.legs = -70f;
                    rate = 3.5f;
                    break;
            }

            float k = 1f - Mathf.Exp(-rate * dt);
            pose.bodyPitch = Mathf.Lerp(pose.bodyPitch, goal.bodyPitch, k);
            pose.bodyRoll = Mathf.Lerp(pose.bodyRoll, goal.bodyRoll, k);
            pose.drop = Mathf.Lerp(pose.drop, goal.drop, k);
            pose.headPitch = Mathf.Lerp(pose.headPitch, goal.headPitch, k);
            pose.headYaw = Mathf.Lerp(pose.headYaw, goal.headYaw, k);
            pose.headRoll = Mathf.Lerp(pose.headRoll, goal.headRoll, k);
            pose.wing = Mathf.Lerp(pose.wing, goal.wing, k);
            pose.legs = Mathf.Lerp(pose.legs, goal.legs, k);

            // El paso: patas alternas, un saltito del cuerpo y la cabeza que se adelanta en cada pisada.
            // Suavizado: al pararse las patas vuelven a su sitio en vez de saltar.
            smoothGait = Mathf.MoveTowards(smoothGait, gait, trotSpeed * 7f * dt);
            float moving = Mathf.Clamp01(smoothGait / Mathf.Max(walkSpeed, 0.01f));
            float pace = Mathf.InverseLerp(walkSpeed, trotSpeed, smoothGait);
            float swing = Mathf.Sin(stride) * Mathf.Lerp(24f, 34f, pace) * moving;
            float bob = Mathf.Abs(Mathf.Sin(stride)) * Mathf.Lerp(0.006f, 0.016f, pace) * moving;
            float sway = Mathf.Sin(stride) * 3f * moving;
            float thrust = Mathf.Sin(stride * 2f) * 0.012f * moving;

            body.localPosition = bodyRest + Vector3.up * (pose.drop + bob);
            body.localRotation = Quaternion.Euler(pose.bodyPitch, 0f, pose.bodyRoll + sway);
            if (head != null)
            {
                head.localPosition = headRest + Vector3.forward * thrust;
                head.localRotation = Quaternion.Euler(pose.headPitch, pose.headYaw, pose.headRoll);
            }
            if (wingRight != null) wingRight.localRotation = Quaternion.Euler(0f, 0f, pose.wing);
            if (wingLeft != null) wingLeft.localRotation = Quaternion.Euler(0f, 0f, -pose.wing);
            if (legLeft != null) legLeft.localRotation = Quaternion.Euler(pose.legs + swing, 0f, 0f);
            if (legRight != null) legRight.localRotation = Quaternion.Euler(pose.legs - swing, 0f, 0f);
        }

        /// <summary>Un picotazo: baja rápido, se queda un instante en el suelo y sube más despacio.</summary>
        static float PeckCurve(float t)
        {
            if (t < 0.32f) return Mathf.SmoothStep(0f, 1f, t / 0.32f);
            return t < 0.46f ? 1f : Mathf.SmoothStep(1f, 0f, (t - 0.46f) / 0.54f);
        }

        float Range(float a, float b) => a + (float)random.NextDouble() * (b - a);

        static Vector3 Flat(Vector3 v) => new Vector3(v.x, 0f, v.z);
    }
}
