using System;
using System.Collections.Generic;
using ElBosque.Interaction;
using UnityEngine;

namespace ElBosque.Audio
{
    /// <summary>
    /// Acústica de un interior (C03.02: «el sonido exterior se atenúa de forma progresiva»). Mientras el gato está en la
    /// caja, los emisores de fuera (el río, la rueda) pasan por un paso bajo que se cierra poco a poco; los de dentro, al
    /// revés, suenan apagados desde fuera. Los que están tras la compuerta suenan apagados hasta que se abre, así que se
    /// puede seguir el mecanismo de oído (§14.4: los indicios conservan su causa física). No mueve ninguna fuente ni toca
    /// volúmenes; el fondo lo cambia la <see cref="AmbienceZone"/> del interior con el fundido del servicio.
    /// </summary>
    public class InteriorAcoustics : MonoBehaviour
    {
        const float Clear = 22000f;

        [Tooltip("Caja del interior (ejes locales, centrada en el objeto).")]
        [SerializeField] Vector3 size = new Vector3(8f, 5f, 14f);
        [Tooltip("Frecuencia de corte (Hz) de lo que suena al otro lado de los muros.")]
        [SerializeField] float muffledCutoff = 700f;
        [SerializeField] float fadeSeconds = 1.2f;
        [Tooltip("Emisores de dentro: apagados desde fuera.")]
        [SerializeField] AmbientEmitter[] inside = new AmbientEmitter[0];

        [Header("Tras la compuerta")]
        [SerializeField] AmbientEmitter[] behindGate = new AmbientEmitter[0];
        [SerializeField] SlidingGate gate;
        [SerializeField] float gateCutoff = 420f;

        readonly List<AmbientEmitter> outside = new List<AmbientEmitter>();
        readonly Dictionary<AmbientEmitter, AudioLowPassFilter> filters = new Dictionary<AmbientEmitter, AudioLowPassFilter>();
        float level;
        float gateLevel;

        /// <summary>0 = el gato está fuera; 1 = dentro, con lo de fuera del todo apagado. Para pruebas.</summary>
        public float Level => level;

        public bool Contains(Vector3 point)
        {
            Vector3 local = transform.InverseTransformPoint(point);
            return Mathf.Abs(local.x) <= size.x * 0.5f && Mathf.Abs(local.y) <= size.y * 0.5f && Mathf.Abs(local.z) <= size.z * 0.5f;
        }

        void Start()
        {
            foreach (AmbientEmitter emitter in FindObjectsByType<AmbientEmitter>(FindObjectsInactive.Include))
                if (Array.IndexOf(inside, emitter) < 0 && Array.IndexOf(behindGate, emitter) < 0) outside.Add(emitter);
            AudioService service = AudioService.Instance;
            // Al cargar dentro no se oye cómo se cierra el filtro: ya está cerrado.
            if (service != null && Contains(service.ReferencePoint)) level = 1f;
            gateLevel = gate == null || gate.IsOpen ? 1f : 0f;
        }

        void Update()
        {
            AudioService service = AudioService.Instance;
            // En pausa las fuentes están paradas: el filtro sigue donde estaba.
            if (service == null || AudioListener.pause) return;
            float step = Time.unscaledDeltaTime / Mathf.Max(0.05f, fadeSeconds);
            level = Mathf.MoveTowards(level, Contains(service.ReferencePoint) ? 1f : 0f, step);
            float gateTarget = gate == null || gate.IsOpen ? 1f : 0f;
            // Al cargar, la palanca abre su compuerta en su Start: el filtro no barre, ya está abierto.
            gateLevel = Time.timeSinceLevelLoad < 1f ? gateTarget : Mathf.MoveTowards(gateLevel, gateTarget, step);

            float t = Mathf.SmoothStep(0f, 1f, level);
            float fromInside = Cutoff(t, muffledCutoff), fromOutside = Cutoff(1f - t, muffledCutoff);
            float throughGate = Mathf.Min(fromOutside, Cutoff(1f - gateLevel, gateCutoff));
            foreach (AmbientEmitter emitter in outside) Apply(emitter, fromInside);
            foreach (AmbientEmitter emitter in inside) Apply(emitter, fromOutside);
            foreach (AmbientEmitter emitter in behindGate) Apply(emitter, throughGate);
        }

        /// <summary>De abierto (0) a apagado (1) por octavas: un paso lineal en hercios se oiría solo al final.</summary>
        static float Cutoff(float muffle, float muffled) => Mathf.Exp(Mathf.Lerp(Mathf.Log(Clear), Mathf.Log(muffled), muffle));

        void Apply(AmbientEmitter emitter, float cutoff)
        {
            if (emitter == null) return;
            if (!filters.TryGetValue(emitter, out AudioLowPassFilter filter) || filter == null)
            {
                // El emisor crea su fuente al activarse: hasta entonces no hay nada que filtrar.
                AudioSource source = emitter.GetComponentInChildren<AudioSource>(true);
                if (source == null) return;
                filter = source.GetComponent<AudioLowPassFilter>();
                if (filter == null) filter = source.gameObject.AddComponent<AudioLowPassFilter>();
                filter.lowpassResonanceQ = 1f;
                filters[emitter] = filter;
            }
            // Abierto del todo no hace falta filtro.
            filter.enabled = cutoff < Clear * 0.98f;
            filter.cutoffFrequency = cutoff;
        }

        void OnDrawGizmosSelected()
        {
            Gizmos.color = new Color(1f, 0.7f, 0.3f, 0.6f);
            Gizmos.matrix = transform.localToWorldMatrix;
            Gizmos.DrawWireCube(Vector3.zero, size);
        }
    }
}
