using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.UI;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Recorridos cortos de un personaje provisional, cada uno disparado por un hito (C01.04 y C02.02: Pip cruza el
    /// camino y se le cae el carrete, sigue a su sitio de la plaza y corre a la cabaña de Brumo). Los tramos van en
    /// orden y cada uno sale de donde acabó el anterior. Al cargar, el personaje aparece al final del último tramo cuyo
    /// hito ya se alcanzó: su posición no se guarda, sale de los hitos. Mientras camina no se le puede hablar, y si
    /// alguien le habla de cerca se queda quieto hasta que acaba la conversación.
    /// </summary>
    public class ScriptedWalk : MonoBehaviour
    {
        [System.Serializable]
        public class Leg
        {
            [Tooltip("Empieza al alcanzarse cualquiera de estos hitos (marca o evento consumido).")]
            public string[] when = new string[0];
            [Tooltip("No empieza hasta que el jugador tiene el control (por ejemplo, al acabar una cinemática).")]
            public bool waitForControl;
            public Vector3[] points = new Vector3[0];
            [Tooltip("Metros por segundo.")]
            public float speed = 1.5f;
            [Tooltip("Hacia dónde mira al llegar.")]
            public float endYaw;
            [Tooltip("Índice del punto en que suelta lo que lleva; −1 = no suelta nada.")]
            public int dropAt = -1;
            [Tooltip("Marca que se activa al llegar al final del tramo.")]
            public string arrivedFlag;
            [Tooltip("Guía (con «guideKey»): en estos puntos (índices) se para, se vuelve hacia el gato y lo llama, y sigue cuando "
                + "el gato se acerca. Pip también sigue si el gato se adelanta hacia Brumo.")]
            public int[] waitAt = new int[0];
        }

        [SerializeField] Leg[] legs = new Leg[0];
        [SerializeField] PlayerInputReader input;
        [SerializeField] DialogueRunner runner;
        [Tooltip("Su animación, si la tiene: Caminar mientras avanza (Llevar si lleva el carrete) y quieto si no.")]
        [SerializeField] NpcAnimator animator;

        [Header("Lo que se le cae")]
        [Tooltip("Lo que lleva en la mano. Desaparece al soltarlo y vuelve con «returnedKey».")]
        [SerializeField] GameObject carried;
        [Tooltip("El objeto del suelo: cae de la mano a su sitio de la escena.")]
        [SerializeField] Transform dropped;
        [SerializeField] string droppedFlag;
        [Tooltip("Hito en que se lo devuelven: vuelve a llevarlo.")]
        [SerializeField] string returnedKey;

        [Header("Guía")]
        [Tooltip("Solo guía (espera en los puntos «waitAt» de cada tramo) desde este hito; sin él va de un tirón.")]
        [SerializeField] string guideKey;
        [Tooltip("Sigue cuando el gato está a menos de esto.")]
        [SerializeField] float guideRadius = 4f;
        [Tooltip("Espera máxima para recorridos sin reagrupamiento. En el camino de Pip decide la posición del gato.")]
        [SerializeField] float guideWait = 12f;
        [Tooltip("Lo que dura su gesto de llamar al pararse (habla).")]
        [SerializeField] float callSeconds = 1.3f;

        [Header("Paso")]
        [Tooltip("Altura de los saltitos al caminar.")]
        [SerializeField] float hop = 0.05f;
        [SerializeField] float turnSpeed = 540f;
        [Tooltip("Distancia al gato por debajo de la cual una conversación en curso lo detiene.")]
        [SerializeField] float talkDistance = 2.5f;

        int current = -1;
        int point;
        bool walking;
        bool hasDropped;
        bool settling;
        float hopTime;
        float targetYaw;
        Vector3 feet;
        Interactable[] interactables;
        Vector3 restPosition;
        Quaternion restRotation;
        float fallTime = -1f;
        float waiting = -1f;
        Vector3 fallFrom;
        Quaternion fallRotation;

        const float FallSeconds = 0.35f;

        public bool IsWalking => walking;
        public int CurrentLeg => current;
        /// <summary>Si en este fotograma ha avanzado (camina y no está parado por una conversación).</summary>
        public bool IsMoving { get; private set; }

        void Awake()
        {
            interactables = GetComponentsInChildren<Interactable>(true);
            if (dropped != null)
            {
                restPosition = dropped.position;
                restRotation = dropped.rotation;
            }
            feet = transform.position;
            targetYaw = transform.eulerAngles.y;
        }

        /// <summary>
        /// Al volver a activarse tras un corto que lo movió (Cutscene lo apaga mientras dura) sigue desde donde está, y lo
        /// que se le cayó en él ya no lo lleva.
        /// </summary>
        void OnEnable()
        {
            feet = transform.position;
            if (!string.IsNullOrEmpty(droppedFlag) && GameState.Reached(droppedFlag)) hasDropped = true;
        }

        void Start()
        {
            // Lo ya ocurrido (al cargar una partida) no se vuelve a caminar: aparece al final del último tramo.
            int done = -1;
            for (int i = 0; i < legs.Length; i++)
                if (AnyReached(legs[i])) done = i;
            // El carrete dispara la salida hacia Brumo. Al cargar antes de la llegada real,
            // se retoma el paseo desde la plaza; «pip_en_cabana» distingue una llegada ya guardada.
            if (done >= 0 && GuiaDePip && legs[done].arrivedFlag == LlegadaDePip
                && !GameState.Reached(LlegadaDePip) && !GameState.Reached("brumo_conocido"))
                done--;
            if (done >= 0 && NightEscort && !GameState.HasFlag(NightSequence.DoorFlag)) done--;
            for (int i = 0; i <= done; i++)
            {
                if (legs[i].dropAt >= 0) Drop(instant: true);
                if (!string.IsNullOrEmpty(legs[i].arrivedFlag)) GameState.SetFlag(legs[i].arrivedFlag);
            }
            if (done >= 0)
            {
                Leg leg = legs[done];
                if (leg.points.Length > 0) feet = leg.points[leg.points.Length - 1];
                targetYaw = leg.endYaw;
                transform.SetPositionAndRotation(feet, Quaternion.Euler(0f, targetYaw, 0f));
                current = done;
            }
            RefreshCarried();
        }

        void Update()
        {
            IsMoving = false;
            Step();
            if (animator != null) animator.SetMoving(IsMoving);
        }

        void Step()
        {
            if (fallTime >= 0f) UpdateFall();
            RefreshCarried();

            if (!walking)
            {
                if (current + 1 < legs.Length && Ready(legs[current + 1])) Begin(current + 1);
                else
                {
                    // Al llegar se gira hacia su sitio; después ya no (al hablarle, mira al gato).
                    if (settling) settling = !Turn(targetYaw);
                    return;
                }
            }
            // Si le están hablando de cerca, espera a que acabe la conversación.
            if (runner != null && runner.IsRunning && input != null && Vector3.Distance(input.transform.position, transform.position) < talkDistance)
            {
                transform.position = feet;
                return;
            }
            Walk();
            IsMoving = walking && waiting < 0f;
        }

        bool Ready(Leg leg) => (!leg.waitForControl || input == null || input.IsGameplay) && AnyReached(leg);

        static bool AnyReached(Leg leg)
        {
            foreach (string key in leg.when)
                if (!string.IsNullOrEmpty(key) && GameState.Reached(key)) return true;
            return false;
        }

        void Begin(int leg)
        {
            current = leg;
            point = 0;
            Vector3[] path = legs[leg].points;
            if (NightEscort && path.Length > 0)
            {
                int checkpoint = Mathf.Clamp(Mathf.RoundToInt(GameState.GetValue(NightCheckpoint, -1)), -1, path.Length - 1);
                if (checkpoint >= 0)
                {
                    feet = transform.position = path[checkpoint];
                    point = checkpoint + 1;
                    if (System.Array.IndexOf(legs[leg].waitAt, checkpoint) >= 0) waiting = 0f;
                }
            }
            walking = point < path.Length;
            SetInteractable(!walking);
            if (!walking) Arrive();
        }

        const string NightCheckpoint = "valdara/pip_paso_noche";
        bool NightEscort => guideKey == NightSequence.HelpFlag;
        const string LlegadaDePip = "pip_en_cabana";
        bool GuiaDePip => guideKey == "pip_guia_cabana" && GameState.Reached(guideKey);
        bool Guiding => !string.IsNullOrEmpty(guideKey) && GameState.Reached(guideKey);

        void Walk()
        {
            Leg leg = legs[current];
            if (waiting >= 0f)
            {
                if (!UpdateWait()) return;
                if (point >= leg.points.Length)
                {
                    Arrive();
                    return;
                }
            }
            // Si el tramo siguiente ya toca, se da prisa.
            float speed = leg.speed;
            if (current + 1 < legs.Length && AnyReached(legs[current + 1])) speed = Mathf.Max(speed, legs[current + 1].speed);
            // Corriendo sin clip de Correr, no más deprisa de lo que dan sus pasos: si no, patina.
            if (animator != null) speed = animator.LimitSpeed(speed);

            Vector3 target = leg.points[point];
            Vector3 flat = Vector3.ProjectOnPlane(target - feet, Vector3.up);
            float step = speed * Time.deltaTime;
            if (flat.magnitude <= step)
            {
                feet = target;
                if (point == leg.dropAt) Drop(instant: false);
                int reached = point;
                if (NightEscort) GameState.SetValue(NightCheckpoint, reached);
                point++;
                if (Guiding && leg.waitAt != null && System.Array.IndexOf(leg.waitAt, reached) >= 0)
                {
                    waiting = 0f;
                    transform.position = feet;
                    return;
                }
                if (point >= leg.points.Length)
                {
                    Arrive();
                    return;
                }
            }
            else
            {
                feet = Vector3.MoveTowards(feet, target, step);
                Turn(Mathf.Atan2(flat.x, flat.z) * Mathf.Rad2Deg);
            }
            // Saltitos de conejo: unos tres por segundo, más seguidos al correr.
            hopTime += Time.deltaTime * (2.4f + speed * 0.5f);
            transform.position = feet + Vector3.up * (Mathf.Abs(Mathf.Sin(hopTime * Mathf.PI)) * hop);
        }

        // Un atajo del jugador vale igual que seguir al guía: se le puede adelantar en
        // cualquiera de los puntos que restan del camino, incluido el porche de Brumo.
        bool GatoPorDelante(Vector3 gato)
        {
            float radio2 = guideRadius * guideRadius;
            for (int i = current; i < legs.Length; i++)
            {
                var tramo = legs[i];
                for (int j = i == current ? point : 0; j < tramo.points.Length; j++)
                {
                    Vector3 delta = gato - tramo.points[j];
                    if (delta.x * delta.x + delta.z * delta.z <= radio2) return true;
                }
                if (tramo.arrivedFlag == LlegadaDePip) break;
            }
            return false;
        }

        /// <summary>
        /// En un punto de guía mira al gato y lo llama. Pip reanuda la marcha al reagruparse o si el gato se adelanta.
        /// Los demás recorridos conservan su espera máxima.
        /// </summary>
        bool UpdateWait()
        {
            waiting += Time.deltaTime;
            Transform cat = input != null ? input.transform : null;
            if (cat != null)
            {
                Vector3 toCat = Vector3.ProjectOnPlane(cat.position - feet, Vector3.up);
                if (toCat.sqrMagnitude > 0.01f) Turn(Mathf.Atan2(toCat.x, toCat.z) * Mathf.Rad2Deg);
            }
            bool near = cat == null || Vector3.ProjectOnPlane(cat.position - feet, Vector3.up).magnitude <= guideRadius;
            if (animator != null) animator.SetTalking(!near && waiting < callSeconds);
            if ((GuiaDePip || NightEscort) && cat != null)
            {
                if (!near && (NightEscort || !GameState.Reached("brumo_conocido")) && !GatoPorDelante(cat.position)) return false;
            }
            else if (waiting < 0.5f || (!near && waiting < guideWait)) return false;
            waiting = -1f;
            if (animator != null) animator.SetTalking(false);
            return true;
        }

        void Arrive()
        {
            Leg leg = legs[current];
            walking = false;
            settling = true;
            targetYaw = leg.endYaw;
            transform.position = feet;
            if (NightEscort)
            {
                SetInteractable(false);
                StartCoroutine(CallAtDoor(leg.arrivedFlag));
                return;
            }
            SetInteractable(true);
            if (!string.IsNullOrEmpty(leg.arrivedFlag)) GameState.SetFlag(leg.arrivedFlag);
        }

        System.Collections.IEnumerator CallAtDoor(string arrivedFlag)
        {
            // El último paso deja sitio a los tres golpes del clip, antes de ofrecer la cerradura.
            GameAudio.PlayAt(SoundKeys.PipKnock, feet, .70f);
            yield return new WaitForSeconds(1.55f);
            Messages.Show("Pip: «¡Papá, abre!»");
            GameState.SetFlag(arrivedFlag);
            SetInteractable(true);
        }

        /// <summary>Gira hacia <paramref name="yaw"/>; devuelve true cuando ya mira hacia allí.</summary>
        bool Turn(float yaw)
        {
            Quaternion goal = Quaternion.Euler(0f, yaw, 0f);
            transform.rotation = Quaternion.RotateTowards(transform.rotation, goal, turnSpeed * Time.deltaTime);
            return Quaternion.Angle(transform.rotation, goal) < 0.5f;
        }

        void Drop(bool instant)
        {
            if (hasDropped) return;
            hasDropped = true;
            if (!string.IsNullOrEmpty(droppedFlag)) GameState.SetFlag(droppedFlag);
            if (dropped == null || instant) return;
            // Cae de la mano a su sitio, rodando un poco.
            fallFrom = carried != null ? carried.transform.position : transform.position + Vector3.up * 0.35f;
            fallRotation = carried != null ? carried.transform.rotation : restRotation;
            fallTime = 0f;
            dropped.SetPositionAndRotation(fallFrom, fallRotation);
        }

        void UpdateFall()
        {
            fallTime += Time.deltaTime;
            float t = Mathf.Clamp01(fallTime / FallSeconds);
            Vector3 p = Vector3.Lerp(fallFrom, restPosition, t);
            // Cae acelerando y da un botecito al tocar el suelo.
            p.y = Mathf.Lerp(fallFrom.y, restPosition.y, t * t) + (t > 0.8f ? Mathf.Sin((t - 0.8f) / 0.2f * Mathf.PI) * 0.03f : 0f);
            dropped.SetPositionAndRotation(p, Quaternion.Slerp(fallRotation, restRotation, t));
            if (t >= 1f) fallTime = -1f;
        }

        void RefreshCarried()
        {
            if (carried == null) return;
            bool holding = !hasDropped || (!string.IsNullOrEmpty(returnedKey) && GameState.Reached(returnedKey));
            if (carried.activeSelf != holding) carried.SetActive(holding);
        }

        void SetInteractable(bool value)
        {
            foreach (Interactable interactable in interactables)
                if (interactable != null) interactable.enabled = value;
        }
    }
}
