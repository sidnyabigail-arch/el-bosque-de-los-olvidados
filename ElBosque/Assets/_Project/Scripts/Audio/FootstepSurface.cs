using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Audio
{
    /// <summary>Material del suelo para los pasos. Hierba y tierra comparten sonido.</summary>
    public enum Surface { Tierra, Madera, Piedra }

    /// <summary>
    /// Marca explícita del suelo bajo los pasos. Dos usos:
    /// - En un objeto con colisión (o en uno de sus padres): ese suelo es de este material.
    /// - Con <see cref="zone"/>: una caja (ejes locales, centrada en el objeto) que manda sobre lo que haya debajo,
    ///   para suelos dibujados sin colisión propia (las losas de la plaza sobre el terreno, un camino pintado).
    /// Sin marca, <see cref="CatSounds"/> lo deduce del nombre del material y del objeto (ver allí).
    /// </summary>
    public class FootstepSurface : MonoBehaviour
    {
        static readonly List<FootstepSurface> zones = new List<FootstepSurface>();

        static readonly RaycastHit[] hits = new RaycastHit[8];

        internal static bool SueloBajo(Vector3 pie, Transform jugador, int mascara, out RaycastHit apoyo)
        {
            int cuenta = Physics.RaycastNonAlloc(pie + Vector3.up * .3f, Vector3.down, hits, 1.2f, mascara,
                QueryTriggerInteraction.Ignore);
            apoyo = default;
            float distancia = float.PositiveInfinity;
            for (int i = 0; i < cuenta; i++)
            {
                var golpe = hits[i];
                if (golpe.distance >= distancia || golpe.collider.transform.IsChildOf(jugador)) continue;
                distancia = golpe.distance;
                apoyo = golpe;
            }
            return cuenta > 0 && apoyo.collider != null;
        }

        [SerializeField] Surface surface = Surface.Madera;
        [Tooltip("Actúa como zona (caja) en lugar de marcar la colisión de este objeto.")]
        [SerializeField] bool zone;
        [SerializeField] Vector3 size = new Vector3(4f, 2f, 4f);
        [Tooltip("Mayor que cero: la zona es un cilindro vertical de este radio y la altura de la caja.")]
        [SerializeField, Min(0f)] float radius;
        [Tooltip("Entre zonas solapadas gana la de más prioridad.")]
        [SerializeField] int priority;

        [SerializeField] bool cambiaEnAltura;
        [SerializeField] float cotaLocal;
        [SerializeField] Surface materialSuperior;
        public void ConfigurarTramoSuperior(Surface superior, float desde)
        {
            cambiaEnAltura = true;
            materialSuperior = superior;
            cotaLocal = desde;
        }
        public Surface MaterialEn(Vector3 punto) =>
            cambiaEnAltura && transform.InverseTransformPoint(punto).y > cotaLocal ? materialSuperior : surface;

        public Surface Kind => surface;
        public bool IsZone => zone;

        /// <summary>Configura la marca desde código (constructores de escena).</summary>
        public void Configure(Surface kind, bool asZone = false, Vector3? zoneSize = null, int zonePriority = 0, float zoneRadius = 0f)
        {
            bool wasZone = zone && isActiveAndEnabled;
            cambiaEnAltura = false;
            surface = kind;
            zone = asZone;
            if (zoneSize.HasValue) size = zoneSize.Value;
            priority = zonePriority;
            radius = zoneRadius;
            if (wasZone != (zone && isActiveAndEnabled))
            {
                if (zone && isActiveAndEnabled) zones.Add(this);
                else zones.Remove(this);
            }
        }

        bool Contains(Vector3 point)
        {
            Vector3 local = transform.InverseTransformPoint(point);
            Vector3 half = size * 0.5f;
            if (radius > 0f)
            {
                Vector3 flat = point - transform.position;
                flat.y = 0f;
                return Mathf.Abs(local.y) <= half.y && flat.sqrMagnitude <= radius * radius;
            }
            return Mathf.Abs(local.x) <= half.x && Mathf.Abs(local.y) <= half.y && Mathf.Abs(local.z) <= half.z;
        }

        /// <summary>La zona de más prioridad que contiene el punto.</summary>
        public static bool TryZone(Vector3 point, out Surface found)
        {
            FootstepSurface best = null;
            foreach (FootstepSurface candidate in zones)
                if (candidate.Contains(point) && (best == null || candidate.priority > best.priority)) best = candidate;
            found = best != null ? best.surface : Surface.Tierra;
            return best != null;
        }

        void OnEnable()
        {
            if (zone && !zones.Contains(this)) zones.Add(this);
        }

        void OnDisable() => zones.Remove(this);

        void OnDrawGizmosSelected()
        {
            if (!zone) return;
            Gizmos.color = new Color(0.9f, 0.7f, 0.3f, 0.6f);
            Gizmos.matrix = transform.localToWorldMatrix;
            Gizmos.DrawWireCube(Vector3.zero, size);
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode() => zones.Clear();
    }
}
