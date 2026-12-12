using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ElBosque.Cameras
{
    /// <summary>
    /// Único responsable de la cámara (§11.1). Resuelve el modo por prioridad (inspección, zona TER,
    /// ISO; §11.7), ejecuta las transiciones y confirma cámara y contexto de entrada a la vez.
    ///
    /// Mezcla ortográfica↔perspectiva (§11.5): durante toda la transición se interpolan foco,
    /// rotación, altura visible en el foco y la fuerza de perspectiva u = tan(fov/2), que vale 0 en
    /// ortográfica. Así la distorsión entre profundidades acelera y frena una sola vez y el sujeto no
    /// cambia de escala. Por debajo de una perspectiva casi ortográfica se mezclan matrices, eligiendo
    /// la proporción que produce exactamente esa fuerza (la mezcla lineal colapsaría al final).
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
        [Tooltip("Ojos del gato: origen de la cámara en primera persona (INS).")]
        [SerializeField] Transform eyes;

        [Header("Transiciones (§11.4–11.6)")]
        [SerializeField] float isoTerSeconds = 0.75f;
        [SerializeField] float inspectionSeconds = 0.45f;
        [Tooltip("Campo visual por debajo del cual la perspectiva se completa mezclando matrices con la ortográfica. "
            + "Fija la distancia máxima de la cámara en las transiciones (dentro de la distancia de sombras).")]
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
        [Tooltip("Intensidad de las sacudidas de cámara: 0 las desactiva (§10.7). Se multiplica por la opción del jugador (menú de pausa).")]
        [SerializeField, Range(0f, 1f)] float shakeScale = 1f;
        [Tooltip("Metros que se desplaza el encuadre con el trauma al máximo (la sacudida es trauma²).")]
        [SerializeField] float shakeMaxOffset = 0.28f;
        [Tooltip("Grados de giro sobre el eje de la vista con el trauma al máximo.")]
        [SerializeField] float shakeMaxRoll = 0.8f;
        [Tooltip("Trauma que se pierde por segundo real.")]
        [SerializeField] float shakeDecay = 1.8f;
        [Tooltip("Rapidez del ruido de la sacudida.")]
        [SerializeField] float shakeFrequency = 18f;

        // En perspectiva el plano lejano de ISO (220 m en Valdara) mete en la vista todo el bosque, con sus
        // sombras: TER e INS costaban cuatro veces más que ISO. Las distancias se cuentan desde el foco, así
        // que al empezar una transición, con la cámara aún a ~40 m, se ve lo mismo que en ISO.
        [Header("Rendimiento en perspectiva (TER, INS y transiciones)")]
        [Tooltip("Metros que se dibujan más allá del foco. En ISO se usa el plano lejano de la cámara. 0 = sin límite propio.")]
        [SerializeField] float perspectiveFarClip = 60f;
        [Tooltip("Metros con sombra más allá del foco, sin pasar de la distancia de sombras de URP. 0 = la de URP.")]
        [SerializeField] float perspectiveShadowDistance = 30f;
        [Tooltip("Metros más allá del foco a los que deja de dibujarse la capa «Decorado» (matas, flores, setas, matorrales sueltos). 0 = plano lejano.")]
        [SerializeField] float perspectiveDecorDistance = 30f;

        const string DecorLayer = "Decorado";

        Camera cam;
        DetalleBosqueTER detalleBosque;
        float isoFarClip;
        float[] isoLayerDistances;
        readonly float[] layerDistances = new float[32];
        int decorLayer = -1;
        bool perspectiveCulling;
        bool returningFromOpenAir;
        float shadowLimit = float.PositiveInfinity;
        UniversalRenderPipelineAsset shadowAsset;
        float savedShadowDistance;
        Mode target = Mode.Iso;
        bool primerEncuadre = true;
        CameraZone zone;
        string zonaDeVueltaAlCargar;

        // La aparición dentro de un corredor no es una entrada a través de su puerta del fondo.
        public void EncuadrarPosicionGuardada(string zonaDeVuelta) => zonaDeVueltaAlCargar = zonaDeVuelta ?? string.Empty;
        InspectionPoint inspection;
        InspectionPoint aligning;
        public BookReading Reading { get; private set; }
        float inspectionYaw;
        float inspectionPitch;
        float inspectedSeconds;
        Renderer[] catRenderers;

        bool capturedTerMouse;
        CursorLockMode previousCursorMode;
        bool previousCursorVisible;
        bool transitioning;
        bool protegerGiroDeGaleria;
        float elapsed;
        float duration;
        CameraPose fromPose;
        float fromOrthoMix;
        CameraPose lastPose;
        float lastOrthoMix = 1f;

        /// <summary>Modo mostrado, o hacia el que se transita.</summary>
        public Mode Target => target;
        public bool IsTransitioning => transitioning;
        /// <summary>Transiciones iniciadas desde el arranque (incluidas las redirigidas).</summary>
        public int TransitionsBegun { get; private set; }
        /// <summary>Encuadre estable: los encuentros pueden empezar (§11.7, camera_safe).</summary>
        public bool IsCameraSafe => !transitioning && aligning == null;
        public bool CanInspect => IsCameraSafe && inspection == null && target != Mode.Ins && !CombatActive && !CinematicActive;
        /// <summary>
        /// Encuentro en curso (§11.7): no se puede iniciar una inspección y las zonas TER se ignoran,
        /// porque el combate es siempre isométrico (§11.3).
        /// </summary>
        public bool CombatActive { get; set; }
        /// <summary>Secuencia narrativa en curso (§11.7, prioridad 2): la cámara se queda en ISO.</summary>
        public bool CinematicActive { get; set; }
        public float ShakeScale
        {
            get => shakeScale;
            set => shakeScale = Mathf.Clamp01(value);
        }
        public InspectionPoint ActiveInspection => target == Mode.Ins && !transitioning ? inspection : null;
        /// <summary>Encuadre aplicado en el último fotograma, foco incluido (sin la sacudida). Lo lee el desenfoque de maqueta.</summary>
        public CameraPose AppliedPose => lastPose;
        /// <summary>El gato al que sigue la cámara (el desenfoque de maqueta lo mantiene nítido).</summary>
        public Transform Subject => motor != null ? motor.transform : null;
        /// <summary>Encuadre isométrico que propone el rig ahora (el del primer fotograma de juego al volver a ISO).</summary>
        public CameraPose IsoPose => iso.Pose;
        public CameraZone Zone => zone;
        /// <summary>Permiso de pulso de la zona que solicita realmente el encuadre TER estable.</summary>
        public bool AllowTerResonance => target == Mode.Ter && IsCameraSafe && inspection == null
            && !CombatActive && !CinematicActive && zone != null && zone.isActiveAndEnabled
            && zone.AllowTerResonance && ResolveZone() == zone;
        public CameraRigTER Ter => ter;
        public float InspectionYaw => inspectionYaw;
        public float InspectionPitch => inspectionPitch;
        /// <summary>Negro sobre la vista (lo dibuja el HUD): el de las transiciones reducidas o el que pide alguien (<see cref="OverlayFade"/>).</summary>
        public float FadeAlpha => Mathf.Max(transitionFade, OverlayFade);
        /// <summary>Fundido pedido desde fuera, 0–1 (la derrota y el reintento, §12.4).</summary>
        public float OverlayFade { get; set; }
        /// <summary>Trauma de la sacudida, 0–1.</summary>
        public float Trauma => trauma;
        /// <summary>Metros que la sacudida movió el encuadre en el último fotograma (pruebas).</summary>
        public float LastShakeOffset { get; private set; }
        public bool ReducedTransitions
        {
            get => reducedTransitions || GameSettings.ReducedMotion;
            set => reducedTransitions = value;
        }

        void Awake()
        {
            cam = GetComponent<Camera>();
            detalleBosque = GetComponent<DetalleBosqueTER>();
            // Lo que trae la cámara es lo de ISO; la perspectiva parte de ahí y vuelve a ello.
            isoFarClip = cam.farClipPlane;
            isoLayerDistances = cam.layerCullDistances;
            decorLayer = LayerMask.NameToLayer(DecorLayer);
            catRenderers = motor.GetComponentsInChildren<Renderer>();
            iso.Snap();
            lastPose = iso.Pose;
            Apply(lastPose, 1f);
        }

        void OnEnable()
        {
            RenderPipelineManager.beginCameraRendering += LimitShadows;
            RenderPipelineManager.endCameraRendering += RestoreShadows;
        }

        void OnDisable()
        {
            SetTerMouseCapture(false);
            if (Reading) Reading.Release();
            Reading = null;
            RenderPipelineManager.beginCameraRendering -= LimitShadows;
            RenderPipelineManager.endCameraRendering -= RestoreShadows;
            RestoreShadowDistance();
            if (detalleBosque) detalleBosque.Aplicar(false);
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
            // CloseInspection también llega desde fuera (un encuentro que empieza): sin inspección no hay vista que mover.
            if (!transitioning && target == Mode.Ins && inspection != null) UpdateInspection(dt);
            else if (!transitioning && target == Mode.Ter && input.IsGameplay && !CinematicActive)
            {
                var look = LookDegrees(dt, preciseStick: true);
                motor.TrackManualOrbit(ter.AddLook(look));
            }

            CameraZone desiredZone = ResolveZone();
            Mode desired = inspection != null ? Mode.Ins : desiredZone != null ? Mode.Ter : Mode.Iso;
            CameraZone previousZone = zone;
            zone = desiredZone;
            // Start ya ha colocado al gato en la posición inicial o guardada.
            if (primerEncuadre && desired == Mode.Ter && zone.ZoneId == "valdara.sendero.bosque")
            {
                target = desired;
                ter.Begin(zone, zonaDeVueltaAlCargar);
            }
            else if (desired != target || (desired == Mode.Ter && zone != previousZone))
                BeginTransition(desired, previousZone);
            primerEncuadre = false;

            zonaDeVueltaAlCargar = null;
            CameraPose destination = PoseFor(target, isoPose, dt);
            if (transitioning) AdvanceTransition(destination, dt);
            else Apply(destination, target == Mode.Iso ? 1f : 0f);
            ApplyShake();

            bool despejarCopa = !transitioning && !CinematicActive && target == Mode.Ter &&
                zone && zone.ZoneId == "valdara.sendero.bosque";
            occlusion.Tick(target != Mode.Ins, despejarCopa);
            SetTerMouseCapture(!Application.isBatchMode && Application.isFocused && target == Mode.Ter &&
                IsCameraSafe && input.IsGameplay && !CinematicActive && input.LastDevice == InputDeviceKind.KeyboardMouse);
        }

        void OnApplicationFocus(bool focused)
        {
            if (!focused) SetTerMouseCapture(false);
        }

        void SetTerMouseCapture(bool capture)
        {
            if (capture == capturedTerMouse) return;
            capturedTerMouse = capture;
            if (capture)
            {
                previousCursorMode = Cursor.lockState;
                previousCursorVisible = Cursor.visible;
                Cursor.lockState = CursorLockMode.Locked;
                Cursor.visible = false;
            }
            else
            {
                Cursor.lockState = previousCursorMode;
                Cursor.visible = previousCursorVisible;
            }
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
            Vector3 feet = motor.transform.position;
            Vector3 offset = aligning.ReadFromReach ? Vector3.zero : Vector3.ProjectOnPlane(aligning.ActorPosition - feet, Vector3.up);
            motor.FaceTowards(aligning.ReadFromReach ? aligning.SubjectPosition - feet : aligning.ActorForward);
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
            if (Reading)
            {
                if (Reading.Tick(dt, input, ReducedTransitions)) { CloseInspection(); return; }
            }
            Vector2 look = LookDegrees(dt);
            inspectionYaw = Mathf.Clamp(inspectionYaw + look.x, -inspection.YawLimit, inspection.YawLimit);
            inspectionPitch = Mathf.Clamp(inspectionPitch - look.y, inspection.PitchLimits.x, inspection.PitchLimits.y);
            if (!Reading && input.CancelPressedThisFrame) CloseInspection();
        }

        /// <summary>Sale de INS hacia el contexto que corresponda ahora (TER si sigue en la zona, si no ISO).</summary>
        public void CloseInspection()
        {
            if (inspection == null) return;
            InspectionPoint closed = inspection;
            inspection = null;
            bool complete = !Reading || Reading.ReadyToRecord;
            if (Reading) Reading.Release();
            Reading = null;
            if (complete) closed.NotifyClosed(inspectedSeconds);
        }

        CameraZone ResolveZone()
        {
            Vector3 body = motor.transform.position + Vector3.up * bodyHeight;
            if (CombatActive || CinematicActive) return null;
            // Una zona desactivada (su sector se sustituyó) deja de contar aunque el gato siga dentro.
            if (zone != null && zone.isActiveAndEnabled && zone.Contains(body, withExitMargin: true)) return zone;
            foreach (CameraZone candidate in CameraZone.All)
            {
                if (candidate.Contains(body, withExitMargin: false))
                    return candidate.GaleriaContigua && candidate.GaleriaContigua.Contains(body, false)
                        ? candidate.GaleriaContigua : candidate;
            }
            return null;
        }

        // ---------- transiciones ----------

        void BeginTransition(Mode next, CameraZone previousZone)
        {
            Mode previous = target;
            protegerGiroDeGaleria = previous == Mode.Ter && next == Mode.Ter &&
                ((previousZone && previousZone.ProtegerGiroDeGaleria) || (zone && zone.ProtegerGiroDeGaleria));
            returningFromOpenAir = previous == Mode.Ter && next == Mode.Iso && previousZone != null && previousZone.OpenAir;
            TransitionsBegun++;
            // Una transición en curso se redirige desde la vista actual, no desde su origen (§11.8).
            fromPose = lastPose;
            fromOrthoMix = lastOrthoMix;
            target = next;
            elapsed = 0f;
            duration = previous == Mode.Ins || next == Mode.Ins ? inspectionSeconds : isoTerSeconds;
            transitioning = true;

            if (next == Mode.Ter && (zone != previousZone || previous == Mode.Iso)) ter.Begin(zone, zonaDeVueltaAlCargar);
            if (next == Mode.Ins) SetCatVisible(false);
            motor.LatchMovementBasis();
            motor.SpeedScale = next == Mode.Ins || previous == Mode.Ins ? 1f : thresholdSpeedScale;
            input.SetContext(InputContext.Transition);
        }

        void AdvanceTransition(CameraPose destination, float dt)
        {
            elapsed += dt;
            float destinationOrthoMix = target == Mode.Iso ? 1f : 0f;

            if (ReducedTransitions)
            {
                // Encuadres estables con un fundido breve en lugar de un recorrido de cámara.
                bool firstHalf = elapsed < fadeSeconds;
                transitionFade = firstHalf ? elapsed / fadeSeconds : 1f - (elapsed - fadeSeconds) / fadeSeconds;
                if (firstHalf) Apply(fromPose, fromOrthoMix);
                else Apply(destination, destinationOrthoMix);
                if (elapsed >= fadeSeconds * 2f) FinishTransition();
                return;
            }

            float t = Mathf.Clamp01(elapsed / duration);
            CameraPose pose = Blend(fromPose, fromOrthoMix, destination, destinationOrthoMix, Mathf.SmoothStep(0f, 1f, t), out float orthoMix);
            if (protegerGiroDeGaleria) pose = ter.RecortarGiroInterior(pose);
            Apply(pose, orthoMix);
            if (t >= 1f) FinishTransition();
        }

        /// <summary>Completa el encuadre de llegada cuando la interpolación ha quedado detenida.</summary>
        internal void RestoreTravelView()
        {
            if (Reading) Reading.Release();
            Reading = null;
            inspection = null;
            aligning = null;
            zone = ResolveZone();
            target = zone ? Mode.Ter : Mode.Iso;
            if (zone) ter.Begin(zone);
            iso.Snap();
            transitioning = false;
            transitionFade = 0;
            returningFromOpenAir = false;
            motor.SpeedScale = 1;
            SetCatVisible(true);
            motor.Unlock(this);
            if (input.Context == InputContext.Transition || input.Context == InputContext.Inspection)
                input.SetContext(InputContext.Exploration);
            Apply(PoseFor(target, iso.Pose, 1f/60f), target == Mode.Iso ? 1 : 0);
        }

        void FinishTransition()
        {
            transitioning = false;
            transitionFade = 0f;
            motor.SpeedScale = 1f;
            if (target == Mode.Ins)
            {
                input.SetContext(InputContext.Inspection);
                Reading = inspection.GetComponent<BookReading>();
                if (Reading) Reading.Open(cam, ReducedTransitions);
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
                case Mode.Ter:
                    // Lateral y retroceso pertenecen al jugador. Girar hacia esas zancadas convertiría
                    // un desplazamiento recto relativo a la cámara en una espiral.
                    var move = input.Move;
                    bool follow = !ReducedTransitions && input.IsGameplay && !transitioning &&
                                  move.y > .2f && Mathf.Abs(move.x) < .30f * move.y;
                    return ter.Evaluate(dt, follow);
                // El gato ya está alineado e inmóvil: sus ojos reales son el origen de la primera persona.
                case Mode.Ins: return inspection.Pose(eyes.position, inspectionYaw, inspectionPitch);
                default: return isoPose;
            }
        }

        /// <summary>
        /// Interpola dos encuadres alrededor del foco. La altura visible se mezcla en escala
        /// logarítmica (el sujeto crece o mengua a ritmo constante) y la fuerza de perspectiva de forma
        /// lineal, de modo que la ortográfica es solo el extremo de un único movimiento.
        /// Pública para las cinemáticas que devuelven la cámara a ISO sin corte (VillageFlyover).
        /// </summary>
        public CameraPose Blend(CameraPose a, float aOrthoMix, CameraPose b, float bOrthoMix, float s, out float orthoMix)
        {
            Vector3 focus = Vector3.Lerp(a.Focus, b.Focus, s);
            Quaternion rotation = Quaternion.Slerp(a.Rotation, b.Rotation, s);
            // En una esquina el brazo puede retraerse hasta el foco. Desplazar el origen del
            // logaritmo solo en ese tramo conserva ambos extremos, incluso a distancia cero.
            float heightA = VisibleHeight(a);
            float heightB = VisibleHeight(b);
            float offset = Mathf.Max(0f, .05f - Mathf.Min(heightA, heightB));
            float height = Mathf.Max(0f, Mathf.Exp(Mathf.Lerp(Mathf.Log(heightA + offset), Mathf.Log(heightB + offset), s)) - offset);
            float strength = Mathf.Lerp(Strength(a, aOrthoMix), Strength(b, bOrthoMix), s);
            float equivalentStrength = Mathf.Tan(isoEquivalentFov * 0.5f * Mathf.Deg2Rad);

            float fov;
            orthoMix = 0f;
            if (strength >= equivalentStrength)
            {
                fov = 2f * Mathf.Atan(strength) * Mathf.Rad2Deg;
            }
            else
            {
                // Con matrices mezcladas en proporción m, la fuerza real es u·(1−m)/((1−m) + m/d), muy
                // poco lineal en m: casi no cambia y luego cae de golpe. Se despeja m para obtener r = u/u₀.
                fov = isoEquivalentFov;
                float distance = Mathf.Max(.0001f, height / (2f * equivalentStrength));
                float r = strength / equivalentStrength;
                orthoMix = (1f - r) / ((1f - r) + r / distance);
            }

            CameraPose pose = CameraPose.Perspective(focus, rotation, height / (2f * Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad)), fov);
            pose.OrthographicSize = height * 0.5f;
            return pose;
        }

        /// <summary>Fuerza de perspectiva u = tan(fov/2) de un encuadre, incluida una mezcla con la ortográfica.</summary>
        static float Strength(CameraPose pose, float orthoMix)
        {
            if (pose.Orthographic || orthoMix >= 1f) return 0f;
            float strength = Mathf.Tan(pose.FieldOfView * 0.5f * Mathf.Deg2Rad);
            if (orthoMix <= 0f) return strength;
            float weightedDistance = (1f - orthoMix) * Vector3.Distance(pose.Position, pose.Focus);
            return strength * weightedDistance / (weightedDistance + orthoMix);
        }

        /// <summary>Altura visible en el foco; con matrices mezcladas es la del tamaño ortográfico equivalente.</summary>
        static float VisibleHeight(CameraPose pose) => pose.OrthographicSize > 0f ? pose.OrthographicSize * 2f : pose.VisibleHeight;

        /// <summary>Coloca la cámara. orthoMix: 1 = ortográfica pura, 0 = perspectiva pura.</summary>
        void Apply(CameraPose pose, float orthoMix)
        {
            transform.SetPositionAndRotation(pose.Position, pose.Rotation);
            lastPose = pose;
            lastOrthoMix = orthoMix;
            // Antes de las matrices: la mezcla de proyecciones usa el plano lejano.
            ApplyDepthBudget(orthoMix < 1f, Vector3.Distance(pose.Position, pose.Focus));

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

            // Ortográfica del mismo encuadre en el foco: el plano del foco no cambia al mezclar.
            float size = pose.OrthographicSize;
            Matrix4x4 ortho = Matrix4x4.Ortho(-size * cam.aspect, size * cam.aspect, -size, size, cam.nearClipPlane, cam.farClipPlane);
            Matrix4x4 perspective = Matrix4x4.Perspective(pose.FieldOfView, cam.aspect, cam.nearClipPlane, cam.farClipPlane);
            Matrix4x4 mixed = new Matrix4x4();
            for (int i = 0; i < 16; i++) mixed[i] = Mathf.Lerp(perspective[i], ortho[i], orthoMix);
            cam.projectionMatrix = mixed;
            lastPose.Orthographic = false;
        }

        // ---------- rendimiento en perspectiva ----------

        /// <summary>Devuelve al juego el alcance de la pose actual cuando una cinemática deja de escribir sobre la cámara.</summary>
        public void RestoreGameplayDepth()
        {
            if (!cam || isoFarClip <= 0f) return;
            cam.layerCullDistances = isoLayerDistances;
            perspectiveCulling = false;
            ApplyDepthBudget(lastOrthoMix < 1f, Vector3.Distance(lastPose.Position, lastPose.Focus));
        }

        /// <summary>
        /// En perspectiva se limita el detalle por su distancia al foco. En los exteriores de Valdara
        /// se conserva el plano lejano de la escena para no cortar el bosque al caminar.
        /// </summary>
        void ApplyDepthBudget(bool perspective, float focusDistance)
        {
            // En el editor (OnValidate) no ha corrido Awake: la cámara no se toca.
            if (isoFarClip <= 0f) return;
            bool dejandoExterior = transitioning && returningFromOpenAir;
            bool bosqueTER = detalleBosque && detalleBosque.isActiveAndEnabled && perspective && (target == Mode.Ter || dejandoExterior);
            if (detalleBosque) detalleBosque.Aplicar(bosqueTER);
            if (!perspective)
            {
                cam.farClipPlane = isoFarClip;
                shadowLimit = float.PositiveInfinity;
                if (perspectiveCulling)
                {
                    cam.layerCullDistances = isoLayerDistances;
                    perspectiveCulling = false;
                }
                return;
            }

            bool exterior = bosqueTER && (dejandoExterior || (zone != null && zone.OpenAir));
            float fondo = perspectiveFarClip;
            float decorado = perspectiveDecorDistance;
            if (bosqueTER)
            {
                fondo = exterior ? 0f : DetalleBosqueTER.FondoInterior;
                decorado = exterior ? DetalleBosqueTER.DecoradoExterior : DetalleBosqueTER.DecoradoInterior;
            }
            float sombra = bosqueTER ? DetalleBosqueTER.Sombras : perspectiveShadowDistance;
            cam.farClipPlane = fondo > 0f ? Mathf.Min(isoFarClip, focusDistance + fondo) : isoFarClip;
            shadowLimit = sombra > 0f ? focusDistance + sombra : float.PositiveInfinity;
            if (decorLayer < 0 || decorado <= 0f) return;
            // Corte plano, como el plano lejano (la cámara no usa el esférico); las capas a 0 siguen con el plano lejano.
            System.Array.Copy(isoLayerDistances, layerDistances, layerDistances.Length);
            if (exterior)
            {
                float limite = focusDistance + DetalleBosqueTER.ObjetosExterior;
                layerDistances[0] = isoLayerDistances[0] > 0f ? Mathf.Min(isoLayerDistances[0], limite) : limite;
            }
            layerDistances[decorLayer] = focusDistance + decorado;
            cam.layerCullDistances = layerDistances;
            perspectiveCulling = true;
        }

        /// <summary>
        /// La distancia de sombras es del recurso de URP, compartido con la vista de escena: se acorta solo
        /// mientras se dibuja esta cámara y se restaura al terminar, así el archivo nunca cambia. URP la
        /// lee al preparar la cámara, después de beginCameraRendering.
        /// </summary>
        void LimitShadows(ScriptableRenderContext context, Camera camera)
        {
            if (camera != cam || float.IsInfinity(shadowLimit)) return;
            var asset = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            if (asset == null || asset.shadowDistance <= shadowLimit) return;
            shadowAsset = asset;
            savedShadowDistance = asset.shadowDistance;
            asset.shadowDistance = shadowLimit;
        }

        void RestoreShadows(ScriptableRenderContext context, Camera camera)
        {
            if (camera == cam) RestoreShadowDistance();
        }

        void RestoreShadowDistance()
        {
            if (shadowAsset == null) return;
            shadowAsset.shadowDistance = savedShadowDistance;
            shadowAsset = null;
        }

        // ---------- utilidades ----------

        float transitionFade;
        float trauma;
        float shakeClock;

        /// <summary>
        /// Sacudida breve con la forma de antes (amplitud en metros): se convierte en el trauma que da ese desplazamiento
        /// máximo. La duración ya no se usa: el trauma decae a su ritmo.
        /// </summary>
        public void Shake(float amplitude, float seconds) => AddTrauma(Mathf.Sqrt(Mathf.Clamp01(amplitude / Mathf.Max(1e-3f, shakeMaxOffset))));

        /// <summary>Suma trauma (0–1). La sacudida es su cuadrado: los golpes leves apenas mueven, los fuertes sí.</summary>
        public void AddTrauma(float amount)
        {
            if (amount <= 0f) return;
            trauma = Mathf.Clamp01(trauma + amount);
        }

        /// <summary>
        /// Ruido suave (Perlin, no un valor al azar en cada fotograma) bajo un trauma que decae en tiempo real: sigue durante
        /// la parada de golpe y vuelve exactamente al encuadre. En pausa (timeScale 0) no se mueve. Se escala con la opción
        /// del director y con la del jugador (<see cref="GameSettings.CameraShake"/>): con cualquiera de las dos a 0, nada.
        /// </summary>
        void ApplyShake()
        {
            LastShakeOffset = 0f;
            if (trauma <= 0f || Time.timeScale <= 0f) return;
            // En tiempo real (o en los pasos del reloj fijo de las grabaciones): sigue durante la parada de golpe.
            float dt = Time.captureDeltaTime > 0f ? Time.captureDeltaTime : Time.unscaledDeltaTime;
            trauma = Mathf.Max(0f, trauma - shakeDecay * dt);
            shakeClock += dt * shakeFrequency;
            float strength = trauma * trauma * shakeScale * GameSettings.CameraShake;
            if (strength <= 0f) return;
            float x = Mathf.PerlinNoise(shakeClock, 0.17f) * 2f - 1f;
            float y = Mathf.PerlinNoise(0.53f, shakeClock) * 2f - 1f;
            float r = Mathf.PerlinNoise(shakeClock * 0.7f, 3.1f) * 2f - 1f;
            Vector3 offset = (transform.right * x + transform.up * y) * (shakeMaxOffset * strength);
            transform.position += offset;
            LastShakeOffset = offset.magnitude;
            transform.rotation = Quaternion.AngleAxis(r * shakeMaxRoll * strength, transform.forward) * transform.rotation;
        }

        Vector2 LookDegrees(float dt, bool preciseStick = false)
        {
            // Ratón y stick se suman con su propia escala: usar los dos a la vez no cambia la sensibilidad.
            var stick = input.LookStick;
            if (preciseStick) stick *= Mathf.Lerp(.45f, 1f, stick.magnitude);
            Vector2 degrees = input.LookDelta * mouseSensitivity + stick * (stickDegreesPerSecond * dt);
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
