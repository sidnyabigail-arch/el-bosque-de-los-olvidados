using ElBosque.Audio;
using ElBosque.Combat;
using ElBosque.Interaction;
using ElBosque.Vfx;
using ElBosque.Weather;
using UnityEngine;

namespace ElBosque.Player
{
    /// <summary>
    /// Detecta cada apoyo del ciclo del Animator o, si no hay locomoción animada, por distancia.
    /// El sonido, las huellas, el polvo y las ondas usan el mismo punto de contacto.
    /// Lo añade <see cref="ElBosque.Combat.CombatFeel"/> al cargar la escena si falta.
    /// </summary>
    [DefaultExecutionOrder(120)]
    public class CatMotionFx : MonoBehaviour
    {
        static readonly int LocomotionState = Animator.StringToHash("Locomoción");
        const float MinSpeed = 0.5f;
        const float RunDustSpeed = 3.0f;
        // Medio ciclo a la velocidad nominal de la marcha y la carrera.
        internal const float WalkStepDistance = 2.2f * CatMoves.Locomotion.WalkCycleFrames / (2f * CatMoves.ClipFps);
        internal const float RunStepDistance = 3.8f * CatMoves.Locomotion.RunCycleFrames / (2f * CatMoves.ClipFps);

        internal static float DistancePerStep(float speed, float walkSpeed, float runSpeed, float walkDistance, float runDistance)
        {
            // El paso corto y el largo tienen el mismo período. Por debajo de la marcha lenta se mezcla con reposo.
            if (speed < walkSpeed && walkSpeed > 1f)
                return walkDistance * Mathf.Max(1f, speed) / walkSpeed;
            return Mathf.Lerp(walkDistance, runDistance, Mathf.InverseLerp(walkSpeed, runSpeed, speed));
        }

        CatMotor motor;
        CharacterController controller;
        Animator animator;
        Interactor interactor;
        CatSounds sounds;
        int halfCycle = int.MinValue;
        float travelled;
        bool leftNext = true;
        bool wasBusy;

        public int Footfalls { get; private set; }

        void Awake()
        {
            motor = GetComponent<CatMotor>();
            controller = GetComponent<CharacterController>();
            animator = GetComponentInChildren<Animator>();
            interactor = GetComponent<Interactor>();
        }

        void Start() => sounds = GetComponent<CatSounds>();

        void OnEnable()
        {
            if (motor != null)
            {
                motor.Braked += OnBraked;
                motor.Pivoted += OnPivoted;
                motor.RunStarted += OnRunStarted;
            }
            if (interactor != null) interactor.Interacted += OnInteracted;
        }

        void OnDisable()
        {
            if (motor != null)
            {
                motor.Braked -= OnBraked;
                motor.Pivoted -= OnPivoted;
                motor.RunStarted -= OnRunStarted;
            }
            if (interactor != null) interactor.Interacted -= OnInteracted;
        }

        // Mecanim ya evaluó los huesos del pie y la fase de contacto de este fotograma.
        void LateUpdate()
        {
            if (motor == null) return;
            bool busy = motor.IsBusy;
            if (!busy && wasBusy && !HayCapaEnElCentro()) Vfx.Vfx.Play(VfxKey.PolvoAterrizaje, transform.position, transform.forward, 0.8f);
            wasBusy = busy;

            float speed = motor.PlanarVelocity.magnitude;
            bool grounded = controller == null || controller.isGrounded;
            if (busy || motor.IsLocked || Time.deltaTime <= 0f || speed < (sounds ? sounds.VelocidadMinima : MinSpeed) || !grounded)
            {
                halfCycle = int.MinValue;
                travelled = 0f;
                return;
            }
            if (FollowAnimation(out bool contact, out bool left))
            {
                travelled = 0f;
                if (contact) Footfall(left, speed);
                return;
            }
            travelled += speed * Time.deltaTime;
            float stride = sounds ? sounds.Zancada(speed) : DistancePerStep(speed, motor.WalkSpeed, motor.RunSpeed,
                WalkStepDistance, RunStepDistance);
            if (travelled < stride) return;
            travelled -= stride;
            Footfall(leftNext, speed);
            leftNext = !leftNext;
        }

        bool FollowAnimation(out bool contact, out bool left)
        {
            contact = false;
            left = true;
            if (animator == null || animator.runtimeAnimatorController == null || !animator.isActiveAndEnabled) return false;
            AnimatorStateInfo state = animator.GetCurrentAnimatorStateInfo(0);
            if (state.shortNameHash != LocomotionState)
            {
                halfCycle = int.MinValue;
                return false;
            }
            int half = Mathf.FloorToInt((state.normalizedTime - (sounds ? sounds.FaseDeApoyo : 0f)) * 2f);
            if (halfCycle == int.MinValue || half < halfCycle)
            {
                halfCycle = half;
                return true;
            }
            if (half == halfCycle) return true;
            halfCycle = half;
            contact = true;
            left = (half & 1) == 0;
            return true;
        }

        void Footfall(bool left, float speed)
        {
            Footfalls++;
            Vector3 pie = Foot(left);
            bool tocando = FootstepSurface.SueloBajo(pie, transform, MascaraSuelo, out var apoyo) && apoyo.distance <= .64f;
            Vector3 punto = tocando ? apoyo.point : pie;
            Surface suelo = sounds ? sounds.SuperficieEn(pie, tocando ? apoyo : default) : Surface.Tierra;
            var clima = ClimaRegional.EnEscena(gameObject.scene);
            bool charco = false;
            float cantidad = clima && tocando ? clima.CapaEn(apoyo, out charco) : 0f;
            if (sounds && sounds.isActiveAndEnabled)
                sounds.Step(suelo, punto, speed, clima, cantidad, charco);
            if (!tocando) return;
            if (cantidad > .025f)
            {
                clima.Pisar(apoyo, Heading, speed, cantidad, charco);
                return;
            }
            if (speed >= RunDustSpeed) Vfx.Vfx.Play(VfxKey.PolvoCarrera, punto, Heading, .8f);
            else if (suelo == Surface.Tierra) Vfx.Vfx.Play(VfxKey.PolvoPaso, punto, Heading, .8f);
        }

        Vector3 Foot(bool left)
        {
            Vector3 at = transform.position;
            if (animator && animator.isHuman)
            {
                Transform foot = animator.GetBoneTransform(left ? HumanBodyBones.LeftFoot : HumanBodyBones.RightFoot);
                if (foot) return new Vector3(foot.position.x, at.y, foot.position.z);
            }
            return at + transform.right * (left ? -.092f : .092f);
        }

        int MascaraSuelo => sounds ? sounds.MascaraSuelo : Physics.DefaultRaycastLayers;
        Vector3 Heading => motor.PlanarVelocity.sqrMagnitude > 1e-4f ? motor.PlanarVelocity.normalized : transform.forward;

        bool HayCapaEnElCentro()
        {
            var clima = ClimaRegional.EnEscena(gameObject.scene);
            return clima && FootstepSurface.SueloBajo(transform.position, transform, MascaraSuelo, out var apoyo)
                && clima.CapaEn(apoyo, out _) > .025f;
        }

        void OnBraked()
        {
            if (!HayCapaEnElCentro()) Vfx.Vfx.Play(VfxKey.PolvoFrenada, transform.position, Heading);
        }

        void OnPivoted()
        {
            if (!HayCapaEnElCentro()) Vfx.Vfx.Play(VfxKey.PolvoFrenada, transform.position, Heading, 1.2f);
        }

        void OnRunStarted()
        {
            if (!HayCapaEnElCentro()) Vfx.Vfx.Play(VfxKey.PolvoCarrera, transform.position, transform.forward, 1f);
        }

        void OnInteracted(IInteractable target)
        {
            if (target is Pickup) Vfx.Vfx.Play(VfxKey.Recoger, target.InteractionPoint, transform.forward);
        }
    }
}
