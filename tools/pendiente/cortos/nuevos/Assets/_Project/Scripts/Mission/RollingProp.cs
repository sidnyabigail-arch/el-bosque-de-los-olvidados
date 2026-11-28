using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Algo que rueda por un camino dado y se para al final (C01.04: el carrete de Pip, hacia el charco). El tramo rápido lo
    /// lleva el corto (<see cref="Cutscene"/>, paso Mover por los mismos puntos); al llamar a <see cref="Creep"/> sigue solo
    /// y despacio desde donde esté, ya con el jugador al mando, y se detiene en el último punto: no hay fallo. Al cargar una
    /// partida en la que ya cayó aparece parado allí. Vive en un objeto siempre activo: lo que rueda puede estar oculto.
    /// Mientras no lo recogen, una cinta marca por el suelo lo que ha desenrollado y un brillo lo señala en isométrica.
    /// </summary>
    public class RollingProp : MonoBehaviour
    {
        [Tooltip("Lo que se mueve: su raíz, apoyada en el suelo y mirando hacia donde va.")]
        [SerializeField] Transform prop;
        [Tooltip("Lo que gira al rodar.")]
        [SerializeField] Transform roll;
        [Tooltip("Radio, en metros, a tamaño 1.")]
        [SerializeField] float radius = 0.041f;
        [Tooltip("Camino entero por el suelo, desde donde cae hasta donde se para.")]
        [SerializeField] Vector3[] path = new Vector3[0];
        [Tooltip("Metros por segundo al empezar a rodar solo; frena de forma uniforme hasta pararse al final.")]
        [SerializeField] float creepSpeed = 0.3f;

        [Header("Que se lea en isométrica")]
        [Tooltip("Tamaño con el que se ve jugando (en los primeros planos del corto va a tamaño 1).")]
        [SerializeField] float gameScale = 1f;
        [Tooltip("Segundos que tarda en crecer, mientras la cámara se aleja.")]
        [SerializeField] float growSeconds = 1.4f;
        [Tooltip("Se enciende cuando ya se puede recoger.")]
        [SerializeField] GameObject glow;
        [Tooltip("Cinta desenrollada por el suelo (LineRenderer de cara a la cámara).")]
        [SerializeField] LineRenderer trail;
        [SerializeField] float trailLift = 0.012f;

        [Header("Hitos")]
        [Tooltip("Si ya se alcanzó al cargar la escena, aparece parado al final.")]
        [SerializeField] string fallenKey;
        [Tooltip("Al alcanzarse ya no hay nada que mover (lo han recogido).")]
        [SerializeField] string takenKey;

        /// <summary>A menos de esta altura sobre el camino ya ha tocado el suelo: antes no deja cinta.</summary>
        const float TouchHeight = 0.04f;

        float[] along;
        float length;
        bool creeping;
        bool touched;
        float creepFrom, creepSeconds, creepTime, travelled;
        float growFrom, growTime = -1f;

        /// <summary>Rueda solo (para pruebas).</summary>
        public bool IsCreeping => creeping;
        public Vector3 End => path.Length > 0 ? path[path.Length - 1] : transform.position;

        void Awake()
        {
            along = new float[path.Length];
            for (int i = 1; i < path.Length; i++) along[i] = along[i - 1] + Vector3.Distance(path[i - 1], path[i]);
            length = path.Length > 0 ? along[path.Length - 1] : 0f;
        }

        void Start()
        {
            if (string.IsNullOrEmpty(fallenKey) || !GameState.Reached(fallenKey) || path.Length < 2) return;
            Settle();
        }

        /// <summary>Al cargar: parado al final, con su tamaño de juego y la cinta por todo el camino.</summary>
        void Settle()
        {
            touched = true;
            prop.SetPositionAndRotation(End, Heading(length));
            prop.localScale = Vector3.one * gameScale;
            if (glow != null) glow.SetActive(true);
        }

        /// <summary>Sigue rodando despacio desde donde esté hasta el final del camino (lo pide el corto al soltarlo).</summary>
        public void Creep()
        {
            if (prop == null || path.Length < 2 || Taken) return;
            touched = true;
            creeping = true;
            creepFrom = travelled = Closest(prop.position);
            creepTime = 0f;
            creepSeconds = 2f * (length - creepFrom) / Mathf.Max(creepSpeed, 0.01f);
            growFrom = prop.localScale.x;
            growTime = 0f;
            if (glow != null) glow.SetActive(true);
        }

        bool Taken => !string.IsNullOrEmpty(takenKey) && GameState.Reached(takenKey);

        void Update()
        {
            if (prop == null || path.Length < 2 || !prop.gameObject.activeInHierarchy) return;
            float dt = Time.deltaTime;
            if (growTime >= 0f && !Mathf.Approximately(prop.localScale.x, gameScale))
            {
                growTime += dt;
                prop.localScale = Vector3.one * Mathf.SmoothStep(growFrom, gameScale, growTime / Mathf.Max(growSeconds, 0.01f));
            }
            if (creeping) UpdateCreep(dt);
        }

        // Después del corto, que coloca el carrete en su Update (orden 1000): la cinta llega hasta donde está este fotograma.
        void LateUpdate()
        {
            if (trail == null || prop == null || path.Length < 2 || !prop.gameObject.activeInHierarchy) return;
            UpdateTrail();
        }

        void UpdateCreep(float dt)
        {
            creepTime = Mathf.Min(creepTime + dt, creepSeconds);
            float gone = creepSeconds > 0f ? creepSpeed * creepTime - creepSpeed * creepTime * creepTime / (2f * creepSeconds) : 0f;
            float distance = Mathf.Min(creepFrom + gone, length);
            prop.SetPositionAndRotation(PointAt(distance), Heading(distance));
            if (roll != null) roll.Rotate(prop.right, (distance - travelled) / (radius * prop.lossyScale.x) * Mathf.Rad2Deg, Space.World);
            travelled = distance;
            if (creepTime >= creepSeconds) creeping = false;
        }

        void UpdateTrail()
        {
            float distance = Closest(prop.position);
            Vector3 ground = PointAt(distance);
            if (!touched) touched = prop.position.y - ground.y < TouchHeight && Vector3.Distance(prop.position, ground) < 0.3f;
            if (!touched)
            {
                trail.positionCount = 0;
                return;
            }
            int last = 0;
            while (last + 1 < path.Length && along[last + 1] < distance) last++;
            trail.positionCount = last + 2;
            for (int i = 0; i <= last; i++) trail.SetPosition(i, path[i] + Vector3.up * trailLift);
            trail.SetPosition(last + 1, ground + Vector3.up * trailLift);
        }

        // ---------- Camino ----------

        Vector3 PointAt(float distance)
        {
            int k = Segment(distance);
            float span = along[k] - along[k - 1];
            return span > 1e-5f ? Vector3.Lerp(path[k - 1], path[k], (distance - along[k - 1]) / span) : path[k];
        }

        Quaternion Heading(float distance)
        {
            int k = Segment(distance);
            Vector3 flat = Vector3.ProjectOnPlane(path[k] - path[k - 1], Vector3.up);
            return flat.sqrMagnitude > 1e-6f ? Quaternion.LookRotation(flat, Vector3.up) : prop.rotation;
        }

        int Segment(float distance)
        {
            int k = 1;
            while (k < path.Length - 1 && distance > along[k]) k++;
            return k;
        }

        /// <summary>Metros de camino hasta su punto más cercano a <paramref name="position"/>.</summary>
        float Closest(Vector3 position)
        {
            float best = float.MaxValue, at = 0f;
            for (int i = 1; i < path.Length; i++)
            {
                Vector3 a = path[i - 1], d = path[i] - a;
                float t = d.sqrMagnitude > 1e-8f ? Mathf.Clamp01(Vector3.Dot(position - a, d) / d.sqrMagnitude) : 0f;
                float distance = (a + d * t - position).sqrMagnitude;
                if (distance >= best) continue;
                best = distance;
                at = along[i - 1] + d.magnitude * t;
            }
            return at;
        }
    }
}
