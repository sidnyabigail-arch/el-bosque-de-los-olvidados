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
        float recoveryDelay, distanceVelocity, previousDistanceGoal, shoulderBlend;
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
        public float AddLook(Vector2 degrees)
        {
            float previousYaw = targetYaw;
            if (degrees.sqrMagnitude > 1e-6f) sinceLook = 0f;
            targetYaw = zone != null && zone.OpenAir ? targetYaw + degrees.x : Mathf.Clamp(targetYaw + degrees.x, -yawLimit, yawLimit);
            targetPitch = Mathf.Clamp(targetPitch - degrees.y, pitchLimits.x, pitchLimits.y);
            return targetYaw - previousYaw;
        }

        public CameraPose Evaluate(float deltaTime, bool assistWalking = true)
        {
            bool open = zone.OpenAir;
            if (open) Follow(deltaTime, assistWalking);
            float k = 1f - Mathf.Exp(-lookSharpness * deltaTime);
            yaw = Mathf.Lerp(yaw, targetYaw, k);
            pitch = Mathf.Lerp(pitch, targetPitch, k);

            // En los umbrales con pared a la espalda, el hombro bajo acerca el
            // rostro al objetivo. Mezclar por la posición de los pies evita que
            // una colisión de cámara altere el encuadre de un fotograma al otro.
            float torre = 0f, taller = 0f;
            if (zone.ZoneId == "cumbres.Vestíbulo")
            {
                Vector3 local = zone.transform.InverseTransformPoint(target.position);
                torre = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-1.2f, -2.4f, local.z)) *
                        Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(1.8f, .86f, Mathf.Abs(local.x)));
            }
            else if (zone.ZoneId == "sumergida.casa_relojero")
            {
                float z = zone.transform.InverseTransformPoint(target.position).z;
                taller = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-.46f, -1.03f, z));
            }
            float inclinacion = Mathf.Clamp(pitch + 8f * torre - 5f * taller, pitchLimits.x, pitchLimits.y);
            Quaternion rotation = Quaternion.Euler(inclinacion, zone.BaseYaw + giroDeEntrada + yaw, 0f);
            Vector3 pivot = target.position + Vector3.up * pivotHeight;
            float reach = open ? openDistance : distance;
            Vector3 back = rotation * Vector3.back;
            const float approachMargin = .18f;
            float castLength = reach + approachMargin;
            float clearance = ClearLength(pivot,back,castLength,open);
            // Cerca del muro, el punto alto que sirve a dos metros deja al michi bajo el
            // encuadre. Bajamos hacia el torso y miramos por el mismo hombro durante el giro.
            float arm = snapDistance ? clearance : Mathf.Min(clearance,currentDistance);
            float framing = Mathf.SmoothStep(0f,1f,Mathf.InverseLerp(1.35f,.32f,arm));
            float blend = 1f - Mathf.Exp(-8f * deltaTime);
            shoulderBlend = snapDistance ? framing : Mathf.Lerp(shoulderBlend,framing,blend);
            if (shoulderBlend > .001f)
            {
                float altura = -.39f + .16f * torre + .22f * taller;
                Vector3 offset = (rotation * Vector3.right * .28f + Vector3.up * altura) * shoulderBlend;
                Vector3 direction = offset.normalized;
                pivot += direction * ClearLength(pivot,direction,offset.magnitude,open);
                clearance = Mathf.Min(clearance,ClearLength(pivot,back,castLength,open));
            }
            currentDistance = CollisionDistance(clearance,reach,approachMargin,deltaTime);
            snapDistance = false;

            float apertura = fieldOfView + 12f * torre + 4f * taller;
            CameraPose pose = CameraPose.Perspective(pivot, rotation, currentDistance, apertura);
            return pose;
        }

        // La pose TER final ya comprueba colisiones; al interpolar, el arco entre
        // ambos encuadres puede ser más ancho que el paso entre dos muros.
        internal CameraPose RecortarGiroInterior(CameraPose pose)
        {
            Vector3 brazo = pose.Position - pose.Focus;
            float largo = brazo.magnitude;
            if (largo <= .001f) return pose;
            Vector3 direccion = brazo / largo;
            float libre = ClearLength(pose.Focus, direccion, largo, false);
            if (libre < largo)
            {
                pose.Position = pose.Focus + direccion * libre;
                pose.OrthographicSize = pose.VisibleHeight * .5f;
            }
            return pose;
        }

        float ClearLength(Vector3 pivot, Vector3 direction, float length, bool open)
        {
            float clearance = NearestObstruction(pivot,direction,length,open,false);
            // El barrido puede omitir una superficie que ya roza la esfera. El rayo central
            // recupera el contacto cuando se mira hacia ella.
            return Mathf.Min(clearance,NearestObstruction(pivot,direction,clearance,open,true));
        }

        float CollisionDistance(float clearance, float reach, float approachMargin, float dt)
        {
            float stop = Mathf.Min(reach, clearance);
            float margin = Mathf.Min(approachMargin, clearance * .2f);
            float desired = Mathf.Clamp(clearance - margin, 0f, reach);
            bool opening = desired - previousDistanceGoal > .15f;
            previousDistanceGoal = desired;
            if (snapDistance)
            {
                distanceVelocity = 0f;
                recoveryDelay = 0f;
                return desired;
            }
            if (dt <= 0f) return Mathf.Min(currentDistance,stop);
            if (opening || desired < currentDistance - .002f) recoveryDelay = .10f;
            else recoveryDelay = Mathf.Max(0f, recoveryDelay - dt);
            if (desired > currentDistance && recoveryDelay > 0f)
            {
                distanceVelocity = 0f;
                return currentDistance;
            }
            float smoothTime = desired < currentDistance ? .09f : .22f;
            float speed = desired < currentDistance ? Mathf.Infinity : recoverSpeed;
            float next = Mathf.SmoothDamp(currentDistance,desired,ref distanceVelocity,smoothTime,speed,dt);
            // En un rincón manda el espacio disponible, incluso por debajo de la distancia cómoda.
            if (next > stop) { distanceVelocity = 0f; return stop; }
            return next;
        }

        float NearestObstruction(Vector3 pivot, Vector3 direction, float length, bool open, bool centerLine)
        {
            var found = hits;
            int count = centerLine
                ? Physics.RaycastNonAlloc(pivot,direction,found,length,obstacles,QueryTriggerInteraction.Ignore)
                : Physics.SphereCastNonAlloc(pivot,collisionRadius,direction,found,length,obstacles,QueryTriggerInteraction.Ignore);
            if (count == found.Length)
            {
                // Si el buffer se llena, podría faltar el obstáculo más cercano.
                found = centerLine
                    ? Physics.RaycastAll(pivot,direction,length,obstacles,QueryTriggerInteraction.Ignore)
                    : Physics.SphereCastAll(pivot,collisionRadius,direction,length,obstacles,QueryTriggerInteraction.Ignore);
                count = found.Length;
            }
            float nearest = length;
            for(int i=0;i<count;i++)
            {
                var hit=found[i];
                if (hit.collider.transform.IsChildOf(target)) continue;
                // Los volúmenes que solo limitan el paseo al aire libre no ocultan al gato.
                if (open && !hit.collider.GetComponent<Renderer>() && !hit.collider.GetComponentInChildren<Renderer>()) continue;
                if (hit.distance == 0f)
                {
                    if (hit.collider is BoxCollider || hit.collider is CapsuleCollider || hit.collider is SphereCollider ||
                        hit.collider is MeshCollider { convex: true })
                    {
                        Vector3 toSurface = hit.collider.ClosestPoint(pivot) - pivot;
                        if (toSurface.sqrMagnitude > .000001f && Vector3.Dot(direction,toSurface) <= 0f) continue;
                    }
                }
                nearest = Mathf.Min(nearest,centerLine ? Mathf.Max(0f,hit.distance-collisionRadius) : hit.distance);
            }
            return nearest;
        }

        /// <summary>Si el gato camina y hace un rato que no se toca la mirada, la cámara gira despacio hasta ponerse detrás.</summary>
        void Follow(float deltaTime, bool assistWalking)
        {
            sinceLook += deltaTime;
            Vector3 step = target.position - lastPosition;
            lastPosition = target.position;
            step.y = 0f;
            if (!assistWalking || deltaTime <= 0f || sinceLook < followDelay || step.magnitude / deltaTime < 0.6f) return;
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
