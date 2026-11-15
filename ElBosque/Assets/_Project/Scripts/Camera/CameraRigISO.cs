using UnityEngine;

namespace ElBosque.Cameras
{
    /// <summary>
    /// Encuadre principal ortográfico (§11.3): azimut 45°, elevación 35°, unos 9,5 m de altura visible.
    /// Solo propone la pose; <see cref="CameraDirector"/> decide cuándo se usa.
    /// </summary>
    public class CameraRigISO : MonoBehaviour
    {
        [SerializeField] Transform target;
        [SerializeField] float azimuth = 45f;
        [SerializeField] float elevation = 35f;
        [Tooltip("Altura del mundo visible en pantalla, en metros.")]
        [SerializeField] float visibleHeight = 9.5f;
        [Tooltip("Solo aleja la cámara para que no recorte el escenario; en ortográfica no cambia el tamaño.")]
        [SerializeField] float distance = 40f;
        [SerializeField] Vector3 focusOffset = new Vector3(0f, 0.45f, 0f);
        [SerializeField] float followSharpness = 10f;

        Vector3 focus;
        bool initialized;
        Vector3? focusOverride;

        public Transform Target => target;
        public Quaternion Rotation => Quaternion.Euler(elevation, azimuth, 0f);
        public float OrthographicSize => visibleHeight * 0.5f;

        public CameraPose Pose => new CameraPose
        {
            Focus = focus,
            Rotation = Rotation,
            Position = focus - Rotation * Vector3.forward * distance,
            Orthographic = true,
            OrthographicSize = OrthographicSize,
        };

        /// <summary>Avanza el seguimiento. Se llama cada fotograma aunque otro modo esté activo.</summary>
        public CameraPose Evaluate(float deltaTime)
        {
            Vector3 desired = focusOverride ?? target.position + focusOffset;
            if (!initialized) Snap();
            else focus = Vector3.Lerp(focus, desired, 1f - Mathf.Exp(-followSharpness * deltaTime));
            return Pose;
        }

        /// <summary>Encuadra otro punto (cinemáticas breves); null vuelve a seguir al gato.</summary>
        public void OverrideFocus(Vector3? point) => focusOverride = point;

        public void Snap()
        {
            focus = target.position + focusOffset;
            initialized = true;
        }
    }
}
