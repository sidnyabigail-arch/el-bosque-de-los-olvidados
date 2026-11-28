using System.Collections.Generic;
using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Audio
{
    /// <summary>
    /// Zona de ambiente de fondo (2D): mientras el gato está dentro, suena su ambiente en lugar del de la escena.
    /// Si se solapan varias, gana la de más prioridad (y, a igual prioridad, la más pequeña: la más concreta).
    /// La forma es una caja (<see cref="size"/>, girada con el objeto) o, con <see cref="radius"/> mayor que cero,
    /// un cilindro vertical. Cada fase horaria de <see cref="TimeOfDay"/> puede tener su propio ambiente; sin
    /// noche o sin amanecer se usa el de día.
    /// No usa física: el servicio pregunta por un punto, así que no depende de capas ni de disparadores.
    /// </summary>
    public class AmbienceZone : MonoBehaviour
    {
        static readonly List<AmbienceZone> all = new List<AmbienceZone>();

        [SerializeField] string dayKey = SoundKeys.AmbForestDay;
        [Tooltip("Vacío = el de día.")]
        [SerializeField] string nightKey = SoundKeys.AmbForestNight;
        [Tooltip("Vacío = el de día.")]
        [SerializeField] string dawnKey;
        [SerializeField, Range(0f, 1f)] float volume = 1f;
        [SerializeField] int priority;
        [Tooltip("Tamaño de la caja en metros (ejes locales, centrada en el objeto).")]
        [SerializeField] Vector3 size = new Vector3(20f, 12f, 20f);
        [Tooltip("Mayor que cero: cilindro vertical de este radio y la altura de la caja.")]
        [SerializeField, Min(0f)] float radius;

        public int Priority => priority;
        public float Volume => volume;

        /// <summary>Configura la zona desde código (constructores de escena).</summary>
        public void Configure(string day, string night, string dawn, Vector3 boxSize, float cylinderRadius = 0f, int zonePriority = 0, float zoneVolume = 1f)
        {
            dayKey = day;
            nightKey = night;
            dawnKey = dawn;
            size = boxSize;
            radius = cylinderRadius;
            priority = zonePriority;
            volume = zoneVolume;
        }

        public string KeyFor(TimeOfDay.Phase phase) => AudioService.Pick(phase, dayKey, nightKey, dawnKey);

        public bool Contains(Vector3 point)
        {
            Vector3 local = transform.InverseTransformPoint(point);
            Vector3 half = size * 0.5f;
            if (Mathf.Abs(local.y) > half.y) return false;
            if (radius > 0f)
            {
                // El radio está en metros del mundo aunque el objeto tenga escala.
                Vector3 flat = point - transform.position;
                flat.y = 0f;
                return flat.sqrMagnitude <= radius * radius;
            }
            return Mathf.Abs(local.x) <= half.x && Mathf.Abs(local.z) <= half.z;
        }

        float Extent => radius > 0f ? Mathf.PI * radius * radius : size.x * size.z;

        /// <summary>La zona activa que contiene el punto con más prioridad, o null.</summary>
        public static AmbienceZone Best(Vector3 point)
        {
            AmbienceZone best = null;
            foreach (AmbienceZone zone in all)
            {
                if (!zone.Contains(point)) continue;
                if (best == null || zone.priority > best.priority || (zone.priority == best.priority && zone.Extent < best.Extent)) best = zone;
            }
            return best;
        }

        void OnEnable()
        {
            if (!all.Contains(this)) all.Add(this);
        }

        void OnDisable() => all.Remove(this);

        void OnDrawGizmosSelected()
        {
            Gizmos.color = new Color(0.4f, 0.8f, 1f, 0.6f);
            if (radius > 0f)
            {
                Gizmos.matrix = Matrix4x4.TRS(transform.position, Quaternion.identity, new Vector3(1f, 0.02f, 1f));
                Gizmos.DrawWireSphere(Vector3.zero, radius);
                return;
            }
            Gizmos.matrix = transform.localToWorldMatrix;
            Gizmos.DrawWireCube(Vector3.zero, size);
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode() => all.Clear();
    }
}
