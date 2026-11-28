using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Audio
{
    /// <summary>
    /// Bucle de ambiente con posición (el río, la rueda del molino): se oye más o menos según lo cerca que esté el
    /// oyente, y por el lado en que está. Con una línea de puntos (el cauce) la fuente se coloca en el punto de la
    /// línea más cercano al oyente, así un río entero suena desde su orilla y no desde un punto.
    /// Puede esperar a un hito de <see cref="GameState"/> (la rueda solo suena con agua cuando se restaura el
    /// circuito) y se funde al empezar y al parar. Su volumen sigue al canal de ambiente.
    /// </summary>
    public class AmbientEmitter : MonoBehaviour
    {
        [SerializeField] string key = SoundKeys.AmbRiver;
        [SerializeField, Range(0f, 1f)] float volume = 1f;
        [Tooltip("Metros a los que suena entero.")]
        [SerializeField] float minDistance = 3f;
        [Tooltip("Metros a partir de los que ya no se oye.")]
        [SerializeField] float maxDistance = 30f;
        [Tooltip("Línea (en coordenadas del mundo) a lo largo de la que suena; vacía = en este objeto.")]
        [SerializeField] Vector3[] path = new Vector3[0];
        [Tooltip("Solo suena a partir de este hito (GameState.Reached); vacío = siempre.")]
        [SerializeField] string requiredFlag;
        [Tooltip("Al revés: deja de sonar a partir del hito.")]
        [SerializeField] bool stopAtFlag;
        [SerializeField] float fadeSeconds = 1.5f;

        AudioSource source;
        SoundBank.Entry entry;
        float level;
        bool resolved;

        /// <summary>Configura el emisor desde código (constructores de escena).</summary>
        public void Configure(string soundKey, float emitterVolume, float near, float far, Vector3[] line = null, string flag = null, bool silenceAtFlag = false)
        {
            key = soundKey;
            volume = emitterVolume;
            minDistance = near;
            maxDistance = far;
            path = line ?? new Vector3[0];
            requiredFlag = flag;
            stopAtFlag = silenceAtFlag;
            resolved = false;
        }

        void OnEnable()
        {
            if (source == null)
            {
                var go = new GameObject("Fuente");
                go.transform.SetParent(transform, false);
                source = go.AddComponent<AudioSource>();
                source.playOnAwake = false;
                source.loop = true;
                source.spatialBlend = 1f;
                source.dopplerLevel = 0f;
                source.priority = 100;
                // Lineal: llega a cero en la distancia máxima, sin un suelo que se oiga desde toda la escena.
                source.rolloffMode = AudioRolloffMode.Linear;
            }
            level = 0f;
            source.volume = 0f;
        }

        void OnDisable()
        {
            if (source != null) source.Stop();
        }

        void Update()
        {
            AudioService service = AudioService.Instance;
            if (service == null) return;
            // En pausa la fuente se queda donde está y sigue sola al reanudar: no se relanza ni avanza el fundido.
            if (AudioListener.pause) return;
            if (!resolved)
            {
                resolved = true;
                // Sin clip, el servicio avisa una vez por clave y el emisor se queda callado.
                entry = service.Resolve(key);
                if (entry == null) return;
                source.clip = entry.clips[Random.Range(0, entry.clips.Length)];
            }
            if (entry == null) return;

            bool hasFlag = !string.IsNullOrEmpty(requiredFlag);
            bool on = !hasFlag || (stopAtFlag ? !GameState.Reached(requiredFlag) : GameState.Reached(requiredFlag));
            level = Mathf.MoveTowards(level, on ? 1f : 0f, Time.unscaledDeltaTime / Mathf.Max(0.05f, fadeSeconds));
            if (level <= 0f)
            {
                if (source.isPlaying) source.Stop();
                return;
            }
            if (!source.isPlaying)
            {
                source.time = Random.Range(0f, source.clip.length * 0.9f);
                source.Play();
            }

            Transform listener = service.Listener;
            if (path != null && path.Length > 0 && listener != null) source.transform.position = Closest(listener.position);
            source.minDistance = Mathf.Max(0.1f, minDistance);
            source.maxDistance = Mathf.Max(source.minDistance + 0.1f, maxDistance);
            source.volume = level * volume * entry.volume * GameAudio.AmbienceVolume;
        }

        Vector3 Closest(Vector3 point)
        {
            if (path.Length == 1) return path[0];
            Vector3 best = path[0];
            float bestDistance = float.PositiveInfinity;
            for (int i = 1; i < path.Length; i++)
            {
                Vector3 a = path[i - 1], ab = path[i] - a;
                float t = Mathf.Clamp01(Vector3.Dot(point - a, ab) / Mathf.Max(ab.sqrMagnitude, 1e-6f));
                Vector3 candidate = a + ab * t;
                float distance = (candidate - point).sqrMagnitude;
                if (distance >= bestDistance) continue;
                bestDistance = distance;
                best = candidate;
            }
            return best;
        }

        void OnDrawGizmosSelected()
        {
            Gizmos.color = new Color(0.3f, 0.6f, 1f, 0.8f);
            if (path == null || path.Length == 0)
            {
                Gizmos.DrawWireSphere(transform.position, minDistance);
                return;
            }
            for (int i = 1; i < path.Length; i++) Gizmos.DrawLine(path[i - 1], path[i]);
        }
    }
}
