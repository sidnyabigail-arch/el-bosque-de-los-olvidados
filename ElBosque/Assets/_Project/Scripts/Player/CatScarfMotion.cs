using ElBosque.Cameras;
using ElBosque.Rendering;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Player
{
    /// <summary>Inercia y brisa del cabo libre sobre los cuatro huesos animados del modelo de Tripo.</summary>
    // Update retira el añadido antes de la evaluación manual de CatAnimation (+100) o de Mecanim.
    // LateUpdate lee la pose resultante, incluso si el Animator se saltó el dibujo o quedó fuera de cámara.
    [DisallowMultipleComponent, DefaultExecutionOrder(-80)]
    public sealed class CatScarfMotion : MonoBehaviour
    {
        // La tercera junta es el pliegue escalonado de la tela. La mayor parte del giro se reparte en las demás.
        static readonly float[] Limits = { 8f, 7f, 2f, 5f };
        static readonly float[] Response = { .10f, .14f, .18f, .21f };
        readonly Transform[] bones = new Transform[4];
        readonly Vector3[] localAxis = new Vector3[4];
        readonly Quaternion[] animated = new Quaternion[4], written = new Quaternion[4];
        readonly Vector3[] bend = new Vector3[4], springVelocity = new Vector3[4];
        CatMotor motor;
        CameraDirector director;
        Vector3 lastPosition, lastVelocity;
        float lastYaw;
        bool initialized, applied;

        internal void Bind(Animator animator, CatMotor owner, CameraDirector cameraDirector)
        {
            motor = owner;
            director = cameraDirector;
            Transform bone = animator.transform.Find("Gato/Hips/Spine/Spine1/Bufanda1");
            if (!bone && animator.isHuman && animator.avatar && animator.avatar.isValid)
            {
                Transform chest = animator.GetBoneTransform(HumanBodyBones.Chest);
                if (chest) bone = chest.Find("Bufanda1");
            }
            for (int i = 0; i < bones.Length; i++)
            {
                if (!bone) { enabled = false; return; }
                bones[i] = bone;
                if (i + 1 < bones.Length)
                    bone = bone.Find("Bufanda" + (i + 2));
            }
            for (int i = 0; i < 3; i++) localAxis[i] = bones[i + 1].localPosition.normalized;
            // El FBX conserva el mismo eje longitudinal en los cuatro huesos, sin hueso terminal auxiliar.
            localAxis[3] = localAxis[2];
            if (isActiveAndEnabled)
            {
                motor.Teleported -= ResetMotion;
                motor.Teleported += ResetMotion;
            }
            ResetMotion();
        }

        void OnEnable()
        {
            if (motor) motor.Teleported += ResetMotion;
            ResetMotion();
        }

        void OnDisable()
        {
            if (motor) motor.Teleported -= ResetMotion;
            ResetMotion();
        }

        void ResetMotion()
        {
            RestorePose();
            initialized = false;
            for (int i = 0; i < bend.Length; i++) bend[i] = springVelocity[i] = Vector3.zero;
        }

        void RestorePose()
        {
            if (!applied) return;
            for (int i = 0; i < bones.Length; i++)
            {
                // Otra evaluación del rig (Timeline, Animator.Update) puede haber sustituido ya nuestra rotación.
                if (bones[i] && bones[i].localRotation.Equals(written[i]))
                    bones[i].localRotation = animated[i];
            }
            applied = false;
        }

        void Update() => RestorePose();

        Vector3 Wind(Vector3 position)
        {
            if (director && director.Zone && !director.Zone.OpenAir) return Vector3.zero;
            var volume = VolumeManager.instance.stack?.GetComponent<VolumetricLight>();
            Vector2 wind = volume != null ? volume.wind.value : new Vector2(.24f, .18f);
            Vector2 xz = new Vector2(position.x, position.z);
            float along = Vector2.Dot(xz, wind.normalized);
            // Mismas dos ráfagas de DibujoComun.hlsl, en metros de mundo y segundos de juego.
            float gust = .5f + .5f * Mathf.Sin(along * .33f - Time.time * 1.5f);
            float swell = .5f + .5f * Mathf.Sin(along * .09f - Time.time * .45f + 1.7f);
            float sway = (.2f + .8f * gust) * (.5f + .5f * swell);
            return new Vector3(wind.x, 0f, wind.y) * sway;
        }

        void LateUpdate()
        {
            if (!bones[3] || !motor) return;
            var position = transform.position;
            float yaw = transform.eulerAngles.y;
            float dt = Time.deltaTime;
            if (Vfx.Vfx.ReducedMotion || !initialized || (position - lastPosition).sqrMagnitude > 1f || dt > .15f)
            {
                ResetMotion();
                lastPosition = position;
                lastVelocity = Vector3.zero;
                lastYaw = yaw;
                initialized = !Vfx.Vfx.ReducedMotion;
                return;
            }
            if (dt > .00001f)
            {
                // La cápsula también avanza durante esquivas, ataques y desplazamientos guionizados.
                // Quitamos Y para que peldaños y corrección de contacto del suelo no agiten el cabo.
                Vector3 measured = Vector3.ProjectOnPlane(position - lastPosition, Vector3.up) / dt;
                Vector3 velocity = Vector3.Lerp(lastVelocity, measured, 1f - Mathf.Exp(-dt / .028f));
                Vector3 acceleration = Vector3.ClampMagnitude((velocity - lastVelocity) / dt, 24f);
                float angularSpeed = Mathf.Clamp(Mathf.DeltaAngle(lastYaw, yaw) * Mathf.Deg2Rad / dt, -12f, 12f);
                // El extremo retrasado barre un arco al girar incluso cuando el gato pivota en el sitio.
                Vector3 tipRadius = Vector3.ProjectOnPlane(bones[3].position - position, Vector3.up);
                Vector3 turn = Vector3.Cross(Vector3.up * angularSpeed, tipRadius);
                Vector3 force = Wind(position) * 1.8f - velocity * .22f - acceleration * .035f - turn * .55f;
                force = Vector3.ClampMagnitude(force, 1f);
                for (int i = 0; i < bend.Length; i++)
                    bend[i] = Vector3.SmoothDamp(bend[i], force, ref springVelocity[i], Response[i], Mathf.Infinity, dt);
                lastVelocity = velocity;
            }
            lastPosition = position;
            lastYaw = yaw;
            // El cabo nace al lado del hombro. Limitar el movimiento ya filtrado en el marco
            // actual evita que una inercia del giro anterior atraviese pecho o brazo al frenar.
            Vector3 outward = Vector3.ProjectOnPlane(bones[0].position - bones[0].parent.position, Vector3.up).normalized;
            Vector3 forward = transform.forward;
            for (int i = 0; i < bones.Length; i++)
            {
                Transform bone = bones[i];
                animated[i] = bone.localRotation;
                Vector3 direction = bend[i];
                direction -= outward * (.80f * Mathf.Min(0f, Vector3.Dot(direction, outward)));
                direction -= forward * (.88f * Mathf.Max(0f, Vector3.Dot(direction, forward)));
                Vector3 axis = Vector3.Cross(bone.TransformDirection(localAxis[i]), direction);
                float angle = Mathf.Min(1f, axis.magnitude) * Limits[i];
                if (angle > .001f) bone.rotation = Quaternion.AngleAxis(angle, axis) * bone.rotation;
                written[i] = bone.localRotation;
            }
            applied = true;
        }
    }
}
