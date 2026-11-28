using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Cameras
{
    /// <summary>
    /// Oculta los grupos <see cref="IsoOccluder"/> que tapan al protagonista desde la cámara actual
    /// (§11.9). En ortográfica prueba a lo largo de la dirección de vista; en perspectiva, hacia la
    /// propia cámara, así que en un interior en TER no oculta las paredes que rodean al gato.
    /// </summary>
    [RequireComponent(typeof(Camera))]
    public class OcclusionFader : MonoBehaviour
    {
        [SerializeField] Transform target;
        [SerializeField] Vector3 targetOffset = new Vector3(0f, 0.45f, 0f);
        [SerializeField] float orthographicRadius = 0.35f;
        [SerializeField] float perspectiveRadius = 0.1f;
        [Tooltip("En perspectiva, distancia junto a la cámara que no se prueba.")]
        [SerializeField] float cameraClearance = 0.3f;
        [SerializeField] float orthographicRange = 60f;
        [Tooltip("Segundos que un grupo sigue oculto tras dejar de tapar, para evitar parpadeos.")]
        [SerializeField] float revealDelay = 0.2f;
        [SerializeField] LayerMask occlusionMask = ~0;

        Camera cam;
        // 32: un barrido puede cruzar varias sondas de un mismo grupo (las columnas del tronco del Corazón Blanco, hasta 8).
        readonly RaycastHit[] hits = new RaycastHit[32];
        readonly Dictionary<IsoOccluder, float> hiddenUntil = new Dictionary<IsoOccluder, float>();
        readonly List<IsoOccluder> toReveal = new List<IsoOccluder>();

        void Awake() => cam = GetComponent<Camera>();

        /// <summary>Se llama tras colocar la cámara. Inactivo (inspección) lo muestra todo.</summary>
        public void Tick(bool active)
        {
            float now = Time.time;
            if (active) HideBlockers(now);
            else now = float.PositiveInfinity;

            toReveal.Clear();
            foreach (KeyValuePair<IsoOccluder, float> pair in hiddenUntil)
            {
                if (pair.Value < now) toReveal.Add(pair.Key);
            }
            foreach (IsoOccluder occluder in toReveal)
            {
                hiddenUntil.Remove(occluder);
                if (occluder != null) occluder.SetHidden(false);
            }
        }

        void HideBlockers(float now)
        {
            Vector3 origin = target.position + targetOffset;
            Vector3 direction;
            float length;
            float radius;
            if (cam.orthographic)
            {
                direction = -transform.forward;
                length = orthographicRange;
                radius = orthographicRadius;
            }
            else
            {
                Vector3 toCamera = transform.position - origin;
                length = toCamera.magnitude - cameraClearance;
                if (length <= 0f) return;
                direction = toCamera.normalized;
                radius = perspectiveRadius;
            }

            int count = Physics.SphereCastNonAlloc(origin, radius, direction, hits, length, occlusionMask, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < count; i++)
            {
                IsoOccluder occluder = hits[i].collider.GetComponentInParent<IsoOccluder>();
                if (occluder == null || !occluder.DetectedBy(hits[i].collider)) continue;
                occluder.SetHidden(true);
                hiddenUntil[occluder] = now + revealDelay;
            }
        }
    }
}
