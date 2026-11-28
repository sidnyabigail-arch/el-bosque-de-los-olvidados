using ElBosque.Audio;
using ElBosque.Interaction;
using ElBosque.Vfx;
using UnityEngine;

namespace ElBosque.Player
{
    /// <summary>
    /// Polvo y efectos del desplazamiento del gato, sin tocar su motor: los pasos siguen la fase del ciclo del Animator
    /// (Caminar y Correr apoyan el pie izquierdo al empezar el ciclo y el derecho a la mitad, como mira CatSounds para el
    /// sonido; sin ese estado, por distancia), en el pie que apoya (hueso Humanoid, no un nombre de objeto). Marcha: un poco
    /// de polvo solo en tierra; carrera: en cada apoyo. Frenada y media vuelta corriendo, polvo de frenada; arrancar a
    /// correr, un impulso; llegar de un paso contextual, polvo de aterrizaje; recoger algo, su destello.
    /// Lo añade <see cref="ElBosque.Combat.CombatFeel"/> al cargar la escena si falta.
    /// </summary>
    [DefaultExecutionOrder(120)]
    public class CatMotionFx : MonoBehaviour
    {
        static readonly int LocomotionState = Animator.StringToHash("Locomoción");
        const float MinSpeed = 0.5f;
        const float RunDustSpeed = 3.0f;
        const float WalkStride = 0.44f;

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

        void Update()
        {
            if (motor == null) return;
            bool busy = motor.IsBusy;
            if (!busy && wasBusy) Vfx.Vfx.Play(VfxKey.PolvoAterrizaje, transform.position, transform.forward, 0.8f);
            wasBusy = busy;

            float speed = motor.PlanarVelocity.magnitude;
            bool grounded = controller == null || controller.isGrounded;
            if (busy || motor.IsLocked || speed < MinSpeed || !grounded)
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
            if (travelled < WalkStride) return;
            travelled -= WalkStride;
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
            int half = Mathf.FloorToInt(state.normalizedTime * 2f);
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
            Vector3 at = Foot(left);
            Vector3 heading = motor.PlanarVelocity.sqrMagnitude > 1e-4f ? motor.PlanarVelocity.normalized : transform.forward;
            if (speed >= RunDustSpeed) Vfx.Vfx.Play(VfxKey.PolvoCarrera, at, heading, 0.8f);
            // A ×0,5 las manchas medían 11–14 px desde la cámara de juego y casi no se veían.
            else if (Ground() == Surface.Tierra) Vfx.Vfx.Play(VfxKey.PolvoPaso, at, heading, 0.8f);
        }

        Vector3 Foot(bool left)
        {
            Vector3 at = transform.position;
            if (animator != null && animator.isHuman)
            {
                Transform foot = animator.GetBoneTransform(left ? HumanBodyBones.LeftFoot : HumanBodyBones.RightFoot);
                if (foot != null) at = new Vector3(foot.position.x, transform.position.y, foot.position.z);
            }
            return at;
        }

        Surface Ground()
        {
            if (sounds == null) sounds = GetComponent<CatSounds>();
            return sounds != null ? sounds.DetectSurface() : Surface.Tierra;
        }

        Vector3 Heading => motor.PlanarVelocity.sqrMagnitude > 1e-4f ? motor.PlanarVelocity.normalized : transform.forward;

        void OnBraked() => Vfx.Vfx.Play(VfxKey.PolvoFrenada, transform.position, Heading);

        void OnPivoted() => Vfx.Vfx.Play(VfxKey.PolvoFrenada, transform.position, Heading, 1.2f);

        void OnRunStarted() => Vfx.Vfx.Play(VfxKey.PolvoCarrera, transform.position, transform.forward, 1f);

        void OnInteracted(IInteractable target)
        {
            if (target is Pickup) Vfx.Vfx.Play(VfxKey.Recoger, target.InteractionPoint, transform.forward);
        }
    }
}
