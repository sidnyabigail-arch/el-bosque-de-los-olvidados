using UnityEngine;

namespace ElBosque.Cameras
{
    /// <summary>
    /// Tercera persona en una zona preparada (§11.3): perspectiva de 55°, seguimiento a unos 2 m
    /// mirando al torso, mirada limitada a ±60° respecto a la orientación base de la zona y
    /// de −15° a +25° en vertical. Se acerca antes de atravesar una pared (§11.9).
    /// </summary>
    public class CameraRigTER : MonoBehaviour
    {
        [SerializeField] Transform target;
        [SerializeField] float fieldOfView = 55f;
        [SerializeField] float distance = 2f;
        [Tooltip("Por encima de la cabeza del gato chibi (0,85 m): la cámara mira por encima, no a través.")]
        [SerializeField] float pivotHeight = 1f;
        [Tooltip("Inclinación inicial; positivo mira hacia abajo.")]
        [SerializeField] float defaultPitch = 18f;
        [SerializeField] Vector2 pitchLimits = new Vector2(-15f, 25f);
        [SerializeField] float yawLimit = 60f;
        [Tooltip("Suavizado hacia el ángulo pedido: los límites se sienten blandos, no como un tope seco.")]
        [SerializeField] float lookSharpness = 14f;

        [Header("Colisión")]
        [SerializeField] float collisionRadius = 0.12f;
        [SerializeField] float minDistance = 0.35f;
        [SerializeField] float recoverSpeed = 2.5f;
        [SerializeField] LayerMask obstacles = ~0;

        CameraZone zone;
        float targetYaw;
        float targetPitch;
        float yaw;
        float pitch;
        float currentDistance;
        bool snapDistance;

        public float YawOffset => yaw;
        public float Pitch => pitch;
        public float YawLimit => yawLimit;
        public Vector2 PitchLimits => pitchLimits;

        /// <summary>Entra en una zona: la mirada vuelve a la orientación base.</summary>
        public void Begin(CameraZone newZone)
        {
            zone = newZone;
            targetYaw = yaw = 0f;
            targetPitch = pitch = defaultPitch;
            snapDistance = true;
        }

        /// <summary>Mirada en grados (x = derecha, y = arriba).</summary>
        public void AddLook(Vector2 degrees)
        {
            targetYaw = Mathf.Clamp(targetYaw + degrees.x, -yawLimit, yawLimit);
            targetPitch = Mathf.Clamp(targetPitch - degrees.y, pitchLimits.x, pitchLimits.y);
        }

        public CameraPose Evaluate(float deltaTime)
        {
            float k = 1f - Mathf.Exp(-lookSharpness * deltaTime);
            yaw = Mathf.Lerp(yaw, targetYaw, k);
            pitch = Mathf.Lerp(pitch, targetPitch, k);

            Quaternion rotation = Quaternion.Euler(pitch, zone.BaseYaw + yaw, 0f);
            Vector3 pivot = target.position + Vector3.up * pivotHeight;
            float wanted = distance;
            if (Physics.SphereCast(pivot, collisionRadius, rotation * Vector3.back, out RaycastHit hit, distance, obstacles, QueryTriggerInteraction.Ignore))
                wanted = Mathf.Max(minDistance, hit.distance);

            // Ante una pared se acerca en el acto; al despejarse recupera distancia poco a poco.
            currentDistance = snapDistance || wanted < currentDistance
                ? wanted
                : Mathf.MoveTowards(currentDistance, wanted, recoverSpeed * deltaTime);
            snapDistance = false;

            CameraPose pose = CameraPose.Perspective(pivot, rotation, currentDistance, fieldOfView);
            return pose;
        }
    }
}
