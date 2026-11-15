using ElBosque.Interaction;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Cameras
{
    /// <summary>
    /// Único responsable de la cámara (§11.1). Resuelve el modo por prioridad (inspección, zona TER,
    /// ISO; §11.7), ejecuta las transiciones y confirma cámara y contexto de entrada a la vez.
    ///
    /// Mezcla ortográfica↔perspectiva (§11.5): en la fase corta inicial se interpolan las matrices
    /// de proyección entre la ortográfica y una perspectiva casi ortográfica de igual encuadre (el
    /// plano del foco no cambia de tamaño); después la cámara se acerca interpolando foco, rotación,
    /// campo visual y altura visible en el foco, así el sujeto no da saltos de escala.
    /// </summary>
    [RequireComponent(typeof(Camera))]
    [DefaultExecutionOrder(100)]
    public class CameraDirector : MonoBehaviour
    {
        public enum Mode { Iso, Ter, Ins }

        [SerializeField] CameraRigISO iso;
        [SerializeField] CameraRigTER ter;
        [SerializeField] OcclusionFader occlusion;
        [SerializeField] CatMotor motor;
        [SerializeField] PlayerInputReader input;

        [Header("Transiciones (§11.4–11.6)")]
        [SerializeField] float isoTerSeconds = 0.75f;
        [SerializeField] float inspectionSeconds = 0.45f;
        [Tooltip("Duración de la mezcla de proyección ortográfica↔perspectiva.")]
        [SerializeField] float projectionBlendSeconds = 0.12f;
        [Tooltip("Perspectiva casi ortográfica que sustituye a ISO al empezar o terminar una transición.")]
        [SerializeField] float isoEquivalentFov = 14f;
        [Tooltip("Velocidad del gato mientras la cámara cruza un umbral.")]
        [SerializeField] float thresholdSpeedScale = 0.4f;
        [SerializeField] float alignSpeed = 2f;
        [Tooltip("Altura del cuerpo usada para decidir si el gato está dentro de una zona.")]
        [SerializeField] float bodyHeight = 0.4f;

        [Header("Accesibilidad (§11.10)")]
        [SerializeField] bool reducedTransitions;
        [SerializeField] float fadeSeconds = 0.12f;
        [Tooltip("Grados por píxel de ratón.")]
        [SerializeField] float mouseSensitivity = 0.12f;
        [SerializeField] float stickDegreesPerSecond = 120f;
        [SerializeField] bool invertY;

        Camera cam;
        Mode target = Mode.Iso;
        CameraZone zone;
        InspectionPoint inspection;
        InspectionPoint aligning;
        float inspectionYaw;
        float inspectionPitch;
        float inspectedSeconds;
        Renderer[] catRenderers;

        bool transitioning;
        float elapsed;
        float duration;
        CameraPose fromPose;
        float fromOrthoMix;
        CameraPose lastPose;
        float lastOrthoMix = 1f;

        /// <summary>Modo mostrado, o hacia el que se transita.</summary>
        public Mode Target => target;
        public bool IsTransitioning => transitioning;
        /// <summary>Encuadre estable: los encuentros pueden empezar (§11.7, camera_safe).</summary>
        public bool IsCameraSafe => !transitioning && aligning == null;
        public bool CanInspect => IsCameraSafe && inspection == null && target != Mode.Ins;
        public InspectionPoint ActiveInspection => target == Mode.Ins && !transitioning ? inspection : null;
        public CameraZone Zone => zone;
        public CameraRigTER Ter => ter;
        public float InspectionYaw => inspectionYaw;
        public float InspectionPitch => inspectionPitch;
        public float FadeAlpha { get; private set; }
        public bool ReducedTransitions
        {
            get => reducedTransitions;
            set => reducedTransitions = value;
        }

        void Awake()
        {
            cam = GetComponent<Camera>();
            catRenderers = motor.GetComponentsInChildren<Renderer>();
            iso.Snap();
            lastPose = iso.Pose;
            Apply(lastPose, 1f);
        }

        void OnValidate()
        {
            if (Application.isPlaying || iso == null || iso.Target == null) return;
            cam = GetComponent<Camera>();
            iso.Snap();
            Apply(iso.Pose, 1f);
        }

        void LateUpdate()
        {
            float dt = Time.deltaTime;
            CameraPose isoPose = iso.Evaluate(dt);
            // Primero la entrada (puede cerrar la inspección); después se resuelve el modo.
            if (aligning != null) UpdateAlignment(dt);
            if (!transitioning && target == Mode.Ins) UpdateInspection(dt);
            else if (!transitioning && target == Mode.Ter) ter.AddLook(LookDegrees(dt));

            CameraZone desiredZone = ResolveZone();
            Mode desired = inspection != null ? Mode.Ins : desiredZone != null ? Mode.Ter : Mode.Iso;
            bool zoneChanged = desiredZone != zone;
            zone = desiredZone;
            if (desired != target || (desired == Mode.Ter && zoneChanged)) BeginTransition(desired, zoneChanged);

            CameraPose destination = PoseFor(target, isoPose, dt);
            if (transitioning) AdvanceTransition(destination, dt);
            else Apply(destination, target == Mode.Iso ? 1f : 0f);

            occlusion.Tick(target != Mode.Ins);
        }

        // ---------- solicitudes ----------

        /// <summary>
        /// Pide una inspección (§11.6): alinea al gato con el punto, guarda el contexto de origen y
        /// después entra en INS. Se rechaza durante una transición u otra inspección.
        /// </summary>
        public bool RequestInspection(InspectionPoint point)
        {
            if (!CanInspect) return false;
            aligning = point;
            motor.Lock(this);
            input.SetContext(InputContext.Transition);
            return true;
        }

        void UpdateAlignment(float dt)
        {
            Vector3 offset = Vector3.ProjectOnPlane(aligning.ActorPosition - motor.transform.position, Vector3.up);
            motor.FaceTowards(aligning.ActorForward);
            if (offset.magnitude > 0.02f)
            {
                Vector3 step = Vector3.ClampMagnitude(offset, alignSpeed * dt);
                Vector3 moved = motor.MoveBy(step);
                // Si algo impide llegar, no empieza: se conserva el control (§11.6, punto 3).
                if (Vector3.Dot(moved, step.normalized) < step.magnitude * 0.3f)
                {
                    aligning = null;
                    motor.Unlock(this);
                    input.SetContext(InputContext.Exploration);
                }
                return;
            }

            inspection = aligning;
            aligning = null;
            inspectionYaw = 0f;
            inspectionPitch = 0f;
            inspectedSeconds = 0f;
        }

        void UpdateInspection(float dt)
        {
            inspectedSeconds += dt;
            Vector2 look = LookDegrees(dt);
            inspectionYaw = Mathf.Clamp(inspectionYaw + look.x, -inspection.YawLimit, inspection.YawLimit);
            inspectionPitch = Mathf.Clamp(inspectionPitch - look.y, inspection.PitchLimits.x, inspection.PitchLimits.y);
            if (input.CancelPressedThisFrame) CloseInspection();
        }

        /// <summary>Sale de INS hacia el contexto que corresponda ahora (TER si sigue en la zona, si no ISO).</summary>
        public void CloseInspection()
        {
            if (inspection == null) return;
            InspectionPoint closed = inspection;
            inspection = null;
            closed.NotifyClosed(inspectedSeconds);
        }

        CameraZone ResolveZone()
        {
            Vector3 body = motor.transform.position + Vector3.up * bodyHeight;
            if (zone != null && zone.Contains(body, withExitMargin: true)) return zone;
            foreach (CameraZone candidate in CameraZone.All)
            {
                if (candidate.Contains(body, withExitMargin: false)) return candidate;
            }
            return null;
        }

        // ---------- transiciones ----------

        void BeginTransition(Mode next, bool zoneChanged)
        {
            Mode previous = target;
            // Una transición en curso se redirige desde la vista actual, no desde su origen (§11.8).
            fromPose = lastPose;
            fromOrthoMix = lastOrthoMix;
            target = next;
            elapsed = 0f;
            duration = previous == Mode.Ins || next == Mode.Ins ? inspectionSeconds : isoTerSeconds;
            transitioning = true;

            if (next == Mode.Ter && (zoneChanged || previous == Mode.Iso)) ter.Begin(zone);
            if (next == Mode.Ins) SetCatVisible(false);
            motor.LatchMovementBasis();
            motor.SpeedScale = next == Mode.Ins || previous == Mode.Ins ? 1f : thresholdSpeedScale;
            input.SetContext(InputContext.Transition);
        }

        void AdvanceTransition(CameraPose destination, float dt)
        {
            elapsed += dt;
            float destinationOrthoMix = target == Mode.Iso ? 1f : 0f;

            if (reducedTransitions)
            {
                // Encuadres estables con un fundido breve en lugar de un recorrido de cámara.
                bool firstHalf = elapsed < fadeSeconds;
                FadeAlpha = firstHalf ? elapsed / fadeSeconds : 1f - (elapsed - fadeSeconds) / fadeSeconds;
                if (firstHalf) Apply(fromPose, fromOrthoMix);
                else Apply(destination, destinationOrthoMix);
                if (elapsed >= fadeSeconds * 2f) FinishTransition();
                return;
            }

            float t = Mathf.Clamp01(elapsed / duration);
            float mixShare = Mathf.Min(projectionBlendSeconds / duration, 0.3f);
            float startMix = mixShare * fromOrthoMix;
            float endMix = mixShare * destinationOrthoMix;

            CameraPose a = PerspectiveEquivalent(fromPose);
            CameraPose b = PerspectiveEquivalent(destination);
            float orthoMix;
            CameraPose pose;
            if (t < startMix)
            {
                // Fase 1: la ortográfica se convierte en perspectiva sin mover la cámara.
                orthoMix = fromOrthoMix * (1f - t / startMix);
                pose = a;
            }
            else if (t > 1f - endMix)
            {
                // Fase final: la perspectiva casi ortográfica se convierte en ortográfica.
                orthoMix = (t - (1f - endMix)) / endMix;
                pose = b;
            }
            else
            {
                orthoMix = 0f;
                float span = 1f - startMix - endMix;
                float s = span <= 0f ? 1f : Mathf.SmoothStep(0f, 1f, (t - startMix) / span);
                pose = Orbit(a, b, s);
            }

            Apply(pose, orthoMix);
            if (t >= 1f) FinishTransition();
        }

        void FinishTransition()
        {
            transitioning = false;
            FadeAlpha = 0f;
            motor.SpeedScale = 1f;
            if (target == Mode.Ins)
            {
                input.SetContext(InputContext.Inspection);
                inspectedSeconds = 0f;
                return;
            }
            SetCatVisible(true);
            motor.Unlock(this);
            input.SetContext(InputContext.Exploration);
        }

        CameraPose PoseFor(Mode which, CameraPose isoPose, float dt)
        {
            switch (which)
            {
                case Mode.Ter: return ter.Evaluate(dt);
                case Mode.Ins: return inspection.Pose(inspectionYaw, inspectionPitch);
                default: return isoPose;
            }
        }

        CameraPose PerspectiveEquivalent(CameraPose pose)
        {
            if (!pose.Orthographic) return pose;
            float distance = pose.OrthographicSize / Mathf.Tan(isoEquivalentFov * 0.5f * Mathf.Deg2Rad);
            CameraPose equivalent = CameraPose.Perspective(pose.Focus, pose.Rotation, distance, isoEquivalentFov);
            equivalent.OrthographicSize = pose.OrthographicSize;
            return equivalent;
        }

        /// <summary>Interpola alrededor del foco; la altura visible se mezcla en escala logarítmica.</summary>
        static CameraPose Orbit(CameraPose a, CameraPose b, float s)
        {
            Vector3 focus = Vector3.Lerp(a.Focus, b.Focus, s);
            Quaternion rotation = Quaternion.Slerp(a.Rotation, b.Rotation, s);
            float fov = Mathf.Lerp(a.FieldOfView, b.FieldOfView, s);
            float height = Mathf.Exp(Mathf.Lerp(Mathf.Log(a.VisibleHeight), Mathf.Log(b.VisibleHeight), s));
            float distance = height / (2f * Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad));
            CameraPose pose = CameraPose.Perspective(focus, rotation, distance, fov);
            pose.OrthographicSize = Mathf.Lerp(a.OrthographicSize, b.OrthographicSize, s);
            return pose;
        }

        /// <summary>Coloca la cámara. orthoMix: 1 = ortográfica pura, 0 = perspectiva pura.</summary>
        void Apply(CameraPose pose, float orthoMix)
        {
            transform.SetPositionAndRotation(pose.Position, pose.Rotation);
            lastPose = pose;
            lastOrthoMix = orthoMix;

            if (orthoMix >= 1f)
            {
                cam.ResetProjectionMatrix();
                cam.orthographic = true;
                cam.orthographicSize = pose.OrthographicSize > 0f ? pose.OrthographicSize : iso.OrthographicSize;
                lastPose.Orthographic = true;
                return;
            }

            cam.orthographic = false;
            cam.fieldOfView = pose.FieldOfView;
            if (orthoMix <= 0f)
            {
                cam.ResetProjectionMatrix();
                return;
            }

            float size = iso.OrthographicSize;
            Matrix4x4 ortho = Matrix4x4.Ortho(-size * cam.aspect, size * cam.aspect, -size, size, cam.nearClipPlane, cam.farClipPlane);
            Matrix4x4 perspective = Matrix4x4.Perspective(pose.FieldOfView, cam.aspect, cam.nearClipPlane, cam.farClipPlane);
            Matrix4x4 mixed = new Matrix4x4();
            for (int i = 0; i < 16; i++) mixed[i] = Mathf.Lerp(perspective[i], ortho[i], orthoMix);
            cam.projectionMatrix = mixed;
            lastPose.Orthographic = false;
        }

        // ---------- utilidades ----------

        Vector2 LookDegrees(float dt)
        {
            Vector2 raw = input.Look;
            Vector2 degrees = input.LookIsPointer ? raw * mouseSensitivity : raw * (stickDegreesPerSecond * dt);
            if (invertY) degrees.y = -degrees.y;
            return degrees;
        }

        /// <summary>En INS la cabeza y el cuerpo no tapan el objeto (§11.9).</summary>
        void SetCatVisible(bool visible)
        {
            foreach (Renderer renderer in catRenderers) renderer.forceRenderingOff = !visible;
        }
    }
}
