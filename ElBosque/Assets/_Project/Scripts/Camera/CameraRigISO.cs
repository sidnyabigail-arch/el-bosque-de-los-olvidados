using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Cameras
{
    /// <summary>
    /// Cámara principal ortográfica (§11.3): azimut 45°, elevación 35°, unos 9,5 m de altura visible.
    /// Sigue al protagonista y oculta los grupos <see cref="IsoOccluder"/> que lo tapan (§11.9).
    /// </summary>
    [RequireComponent(typeof(Camera))]
    public class CameraRigISO : MonoBehaviour
    {
        [SerializeField] Transform target;

        [Header("Encuadre")]
        [SerializeField] float azimuth = 45f;
        [SerializeField] float elevation = 35f;
        [Tooltip("Altura del mundo visible en pantalla, en metros.")]
        [SerializeField] float visibleHeight = 9.5f;
        [Tooltip("Solo aleja la cámara para que no recorte el escenario; en ortográfica no cambia el tamaño.")]
        [SerializeField] float distance = 40f;
        [SerializeField] Vector3 focusOffset = new Vector3(0f, 0.45f, 0f);
        [SerializeField] float followSharpness = 10f;

        [Header("Oclusión")]
        [SerializeField] float occlusionRadius = 0.35f;
        [Tooltip("Segundos que un grupo sigue oculto tras dejar de tapar, para evitar parpadeos.")]
        [SerializeField] float revealDelay = 0.2f;
        [SerializeField] LayerMask occlusionMask = ~0;

        Camera cam;
        Vector3 focus;
        readonly RaycastHit[] hits = new RaycastHit[16];
        readonly Dictionary<IsoOccluder, float> hiddenUntil = new Dictionary<IsoOccluder, float>();
        readonly List<IsoOccluder> toReveal = new List<IsoOccluder>();

        public Transform Target => target;

        void Awake()
        {
            cam = GetComponent<Camera>();
            if (target != null) focus = target.position + focusOffset;
            Apply();
        }

        void LateUpdate()
        {
            if (target == null) return;
            Vector3 desired = target.position + focusOffset;
            focus = Vector3.Lerp(focus, desired, 1f - Mathf.Exp(-followSharpness * Time.deltaTime));
            Apply();
            UpdateOcclusion();
        }

        void OnValidate()
        {
            if (cam == null) cam = GetComponent<Camera>();
            if (!Application.isPlaying && target != null) focus = target.position + focusOffset;
            Apply();
        }

        void Apply()
        {
            Quaternion rotation = Quaternion.Euler(elevation, azimuth, 0f);
            transform.SetPositionAndRotation(focus - rotation * Vector3.forward * distance, rotation);
            cam.orthographic = true;
            cam.orthographicSize = visibleHeight * 0.5f;
        }

        void UpdateOcclusion()
        {
            // En ortográfica los rayos de vista son paralelos: se prueba desde el gato hacia atrás.
            Vector3 origin = target.position + focusOffset;
            int count = Physics.SphereCastNonAlloc(origin, occlusionRadius, -transform.forward, hits, distance,
                occlusionMask, QueryTriggerInteraction.Ignore);

            float now = Time.time;
            for (int i = 0; i < count; i++)
            {
                IsoOccluder occluder = hits[i].collider.GetComponentInParent<IsoOccluder>();
                if (occluder == null) continue;
                occluder.SetHidden(true);
                hiddenUntil[occluder] = now + revealDelay;
            }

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
    }
}
