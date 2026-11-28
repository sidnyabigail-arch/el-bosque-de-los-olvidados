using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Animalillo que espanta el gato: al acercarse sale volando (o corriendo) en dirección contraria, sube,
    /// se encoge y desaparece. Vuelve a su sitio cuando el gato se ha alejado un rato.
    ///
    /// Bandada (2026-11-27): los de <see cref="flock"/> salen a la vez que el primero que se asusta, cada uno con un
    /// pequeño retraso, y el grupo suena una sola vez: el reclamo de alarma (<see cref="SoundKeys.BirdAlarm"/>, solo
    /// de día: de noche no se oye ningún pájaro) y el aleteo. Dos huidas que suenan quedan separadas al menos
    /// <see cref="MinCryGap"/> segundos (la que llega antes se ve, pero calla), y las aves sueltas de ambiente
    /// (<see cref="AmbientScatter"/>) callan un momento después del susto.
    /// </summary>
    public class FleeOnApproach : MonoBehaviour
    {
        /// <summary>Segundos mínimos entre dos huidas que suenan, en todo el juego: así no se encadenan.</summary>
        public const float MinCryGap = 2.5f;
        /// <summary>Segundos que callan las aves sueltas después de un susto.</summary>
        const float AmbientHush = 4f;

        [SerializeField] float radius = 3.2f;
        [SerializeField] float speed = 5f;
        [Tooltip("Cuánto sube por cada metro que se aleja; 0 para los que huyen por el suelo.")]
        [SerializeField] float climb = 0.9f;
        [SerializeField] float seconds = 2.6f;
        [SerializeField] float returnAfter = 25f;
        [Tooltip("Pose de vuelo: se enciende al huir y se apaga la de reposo.")]
        [SerializeField] GameObject resting;
        [SerializeField] GameObject flying;
        [Tooltip("Los de la misma bandada: salen con este y el grupo suena una vez.")]
        [SerializeField] FleeOnApproach[] flock = new FleeOnApproach[0];

        static float lastCry = -100f;

        /// <summary>Hora (sin escalar) de la última huida que sonó. Para pruebas.</summary>
        public static float LastCry => lastCry;
        /// <summary>Cuántas huidas han empezado y cuántas sonaron desde que se entró en Play. Para pruebas.</summary>
        public static int Flights { get; private set; }
        public static int Cries { get; private set; }
        /// <summary>Si este está volando o escondido (no en su sitio).</summary>
        public bool Away => fleeing >= 0f;

        Transform cat;
        Vector3 home, direction, scale, startleFrom;
        float fleeing = -1f, away, startleIn = -1f;

        void Start()
        {
            var motor = FindAnyObjectByType<CatMotor>();
            if (motor != null) cat = motor.transform;
            home = transform.position;
            scale = transform.localScale;
            Pose(false);
        }

        void Update()
        {
            if (cat == null) return;
            if (fleeing < 0f)
            {
                if (!gameObject.activeSelf) return;
                if (startleIn >= 0f)
                {
                    // Otro de la bandada se asustó: este sale un poco después, sin sonar.
                    startleIn -= Time.deltaTime;
                    if (startleIn < 0f) Flee(startleFrom, false);
                    return;
                }
                Vector3 offset = home - cat.position;
                offset.y = 0f;
                if (offset.sqrMagnitude > radius * radius) return;
                Flee(cat.position, true);
                return;
            }

            fleeing += Time.deltaTime;
            if (fleeing < seconds)
            {
                transform.position += direction * (speed * Time.deltaTime);
                // Aleteo: el cuerpo se estira y se encoge; al final se pierde de vista.
                float flap = 1f + 0.18f * Mathf.Sin(fleeing * 32f);
                float shrink = Mathf.Clamp01((seconds - fleeing) / 0.6f);
                transform.localScale = new Vector3(scale.x * flap, scale.y, scale.z) * shrink;
                return;
            }
            transform.localScale = Vector3.zero;
            away += Time.deltaTime;
            Vector3 gap = home - cat.position;
            gap.y = 0f;
            if (away < returnAfter || gap.sqrMagnitude < radius * radius * 9f) return;
            transform.position = home;
            transform.localScale = scale;
            fleeing = -1f;
            away = 0f;
            Pose(false);
        }

        /// <summary>Echa a volar alejándose de <paramref name="from"/>. El primero de la bandada avisa a los demás y suena.</summary>
        void Flee(Vector3 from, bool first)
        {
            Vector3 offset = home - from;
            offset.y = 0f;
            Vector3 flat = offset.sqrMagnitude > 0.01f ? offset.normalized : transform.forward;
            // Cada uno con su rumbo: no salen en paralelo.
            if (!first) flat = Quaternion.Euler(0f, Random.Range(-30f, 30f), 0f) * flat;
            direction = flat + Vector3.up * climb;
            transform.rotation = Quaternion.LookRotation(new Vector3(direction.x, 0f, direction.z));
            fleeing = 0f;
            startleIn = -1f;
            away = 0f;
            Pose(true);
            Flights++;
            if (!first) return;
            foreach (FleeOnApproach mate in flock)
                if (mate != null && mate != this) mate.Startle(from);
            Cry();
        }

        /// <summary>Lo asusta otro de su bandada: sale enseguida, con un retraso al azar.</summary>
        void Startle(Vector3 from)
        {
            if (fleeing >= 0f || startleIn >= 0f || !isActiveAndEnabled) return;
            startleFrom = from;
            startleIn = Random.Range(0.03f, 0.2f);
        }

        /// <summary>Una vez por bandada y como mucho una cada <see cref="MinCryGap"/> s: reclamo (de día) y aleteo.</summary>
        void Cry()
        {
            if (climb <= 0f) return;
            float now = Time.unscaledTime;
            if (now - lastCry < MinCryGap) return;
            lastCry = now;
            Cries++;
            AudioService service = AudioService.Instance;
            bool night = service != null && service.CurrentPhase == TimeOfDay.Phase.Night;
            if (!night) GameAudio.PlayAt(SoundKeys.BirdAlarm, transform.position);
            GameAudio.PlayAt(SoundKeys.BirdsFlee, transform.position, night ? 0f : 0.05f);
            AmbientScatter.Hush(AmbientHush);
        }

        void Pose(bool inFlight)
        {
            if (resting != null) resting.SetActive(!inFlight);
            if (flying != null) flying.SetActive(inFlight);
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode()
        {
            lastCry = -100f;
            Flights = 0;
            Cries = 0;
        }
    }
}
