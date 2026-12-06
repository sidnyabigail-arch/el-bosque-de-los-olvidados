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

        [Header("Al aire libre (CameraZone.OpenAir)")]
        [SerializeField] float openDistance = 3.8f;
        [SerializeField] float openPitch = 16f;
        [Tooltip("Grados por segundo con que la cámara se coloca detrás del gato cuando camina y no se mueve la mirada.")]
        [SerializeField] float followSpeed = 55f;
        [SerializeField] float followDelay = 0.8f;

        readonly RaycastHit[] hits = new RaycastHit[16];
        Vector3 lastPosition;
        float sinceLook;

        CameraZone zone;
        float giroDeEntrada;
        float targetYaw;
        float targetPitch;
        float yaw;
        float pitch;
        float currentDistance;
        bool snapDistance;

        public string ZonaDeVuelta => zone != null && giroDeEntrada == 180f ? zone.ZoneId : null;
        public float YawOffset => yaw;
        public float Pitch => pitch;
        public float YawLimit => yawLimit;
        public Vector2 PitchLimits => pitchLimits;

        /// <summary>Entra en una zona: la mirada vuelve a la orientación base.</summary>
        public void Begin(CameraZone newZone, string zonaDeVueltaGuardada = null)
        {
            zone = newZone;
            bool haciaLaSalida = zonaDeVueltaGuardada == null
                ? newZone.EntraPorElFondo(target.position)
                : !string.IsNullOrEmpty(zonaDeVueltaGuardada) && zonaDeVueltaGuardada == newZone.ZoneId;
            giroDeEntrada = haciaLaSalida ? 180f : 0f;
            targetYaw = yaw = 0f;
            targetPitch = pitch = newZone.OpenAir ? openPitch : Mathf.Clamp(newZone.InitialPitch(defaultPitch), pitchLimits.x, pitchLimits.y);
            snapDistance = true;
            lastPosition = target.position;
            sinceLook = followDelay;
            if (newZone.OpenAir)
            {
                // Empieza detrás del gato, mire adonde mire.
                targetYaw = yaw = Mathf.DeltaAngle(newZone.BaseYaw, target.eulerAngles.y);
            }
        }

        /// <summary>Mirada en grados (x = derecha, y = arriba).</summary>
        public void AddLook(Vector2 degrees)
        {
            if (degrees.sqrMagnitude > 1e-6f) sinceLook = 0f;
            targetYaw = zone != null && zone.OpenAir ? targetYaw + degrees.x : Mathf.Clamp(targetYaw + degrees.x, -yawLimit, yawLimit);
            targetPitch = Mathf.Clamp(targetPitch - degrees.y, pitchLimits.x, pitchLimits.y);
        }

        public CameraPose Evaluate(float deltaTime)
        {
            bool open = zone.OpenAir;
            if (open) Follow(deltaTime);
            float k = 1f - Mathf.Exp(-lookSharpness * deltaTime);
            yaw = Mathf.Lerp(yaw, targetYaw, k);
            pitch = Mathf.Lerp(pitch, targetPitch, k);

            Quaternion rotation = Quaternion.Euler(pitch, zone.BaseYaw + giroDeEntrada + yaw, 0f);
            Vector3 pivot = target.position + Vector3.up * pivotHeight;
            float reach = open ? openDistance : distance;
            float wanted = reach;
            if (open)
            {
                // Al aire libre solo estorba lo que se ve: los bloqueos invisibles y las cajas de ocultación de las
                // copas no acercan la cámara.
                int count = Physics.SphereCastNonAlloc(pivot, collisionRadius, rotation * Vector3.back, hits, reach, obstacles, QueryTriggerInteraction.Ignore);
                for (int i = 0; i < count; i++)
                {
                    Collider collider = hits[i].collider;
                    if (hits[i].distance <= 0f || collider.transform.IsChildOf(target) || collider.GetComponent<Renderer>() == null && collider.GetComponentInChildren<Renderer>() == null) continue;
                    wanted = Mathf.Min(wanted, Mathf.Max(minDistance, hits[i].distance));
                }
            }
            else if (Physics.SphereCast(pivot, collisionRadius, rotation * Vector3.back, out RaycastHit hit, reach, obstacles, QueryTriggerInteraction.Ignore))
                wanted = Mathf.Max(minDistance, hit.distance);

            // Ante una pared se acerca en el acto (al aire libre, deprisa pero sin salto); al despejarse recupera
            // distancia poco a poco.
            currentDistance = snapDistance || wanted < currentDistance && !open
                ? wanted
                : Mathf.MoveTowards(currentDistance, wanted, (wanted < currentDistance ? 9f : recoverSpeed) * deltaTime);
            snapDistance = false;

            CameraPose pose = CameraPose.Perspective(pivot, rotation, currentDistance, fieldOfView);
            return pose;
        }

        /// <summary>Si el gato camina y hace un rato que no se toca la mirada, la cámara gira despacio hasta ponerse detrás.</summary>
        void Follow(float deltaTime)
        {
            sinceLook += deltaTime;
            Vector3 step = target.position - lastPosition;
            lastPosition = target.position;
            step.y = 0f;
            if (deltaTime <= 0f || sinceLook < followDelay || step.magnitude / deltaTime < 0.6f) return;
            if (zone.EncuadrarCurva(target.position, step, zone.BaseYaw + targetYaw, out float curva))
            {
                // Mientras se mira con el stick, y durante un instante al soltarlo, manda esa mirada.
                if (sinceLook > 1.45f && Mathf.Abs(curva) > 2f)
                    targetYaw += Mathf.Clamp(curva * (1f - Mathf.Exp(-3f * deltaTime)), -followSpeed * deltaTime, followSpeed * deltaTime);
                return;
            }
            float heading = Mathf.Atan2(step.x, step.z) * Mathf.Rad2Deg;
            float gap = Mathf.DeltaAngle(zone.BaseYaw + targetYaw, heading);
            // Caminando hacia la cámara no gira: se dejaría atrás al gato dando vueltas.
            if (Mathf.Abs(gap) > 140f) return;
            targetYaw += Mathf.Clamp(gap, -followSpeed * deltaTime, followSpeed * deltaTime) * Mathf.Clamp01(Mathf.Abs(gap) / 30f);
        }
    }
}
