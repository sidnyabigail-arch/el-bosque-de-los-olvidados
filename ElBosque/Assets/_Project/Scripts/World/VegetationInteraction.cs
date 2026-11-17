using UnityEngine;
using ElBosque.Player;

namespace ElBosque.World
{
    /// <summary>
    /// Publica la posición y la estela corta del gato para que Dibujo.shader incline la vegetación cercana.
    /// Es un solo componente por escena: no crea colliders ni scripts por mata, flor o junco.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class VegetationInteraction : MonoBehaviour
    {
        const float HistoryStep = 0.16f;
        const float HistoryFade = 1.45f;
        const float ReactionRadius = 1.55f;
        const float ReactionBend = 0.17f;

        static readonly int PlayerId = Shader.PropertyToID("_VegetationPlayer");
        static readonly int MotionId = Shader.PropertyToID("_VegetationMotion");
        static readonly int ParamsId = Shader.PropertyToID("_VegetationParams");
        static readonly int Trail0Id = Shader.PropertyToID("_VegetationTrail0");
        static readonly int Trail1Id = Shader.PropertyToID("_VegetationTrail1");
        static readonly int Trail2Id = Shader.PropertyToID("_VegetationTrail2");
        static readonly int Trail3Id = Shader.PropertyToID("_VegetationTrail3");

        CatMotor motor;
        Vector3 lastPosition;
        Vector4 trail0;
        Vector4 trail1;
        Vector4 trail2;
        Vector4 trail3;
        float distanceSinceHistory;

        void Awake()
        {
            motor = GetComponent<CatMotor>();
            lastPosition = transform.position;
            distanceSinceHistory = HistoryStep;
            trail0 = trail1 = trail2 = trail3 = Vector4.zero;
        }

        void OnEnable() => Publish(transform.position, Vector3.zero);

        void LateUpdate()
        {
            Vector3 position = transform.position;
            Vector3 delta = position - lastPosition;
            delta.y = 0f;
            float dt = Mathf.Max(Time.deltaTime, 0.0001f);
            Vector3 velocity = motor != null ? motor.PlanarVelocity : delta / dt;
            distanceSinceHistory += delta.magnitude;

            // Se guarda una muestra cada pocos centímetros: la estela cubre el paso y se desvanece sin
            // generar objetos, memoria temporal ni consultas de física.
            if (distanceSinceHistory >= HistoryStep && delta.sqrMagnitude > 0.000001f)
            {
                trail3 = trail2;
                trail2 = trail1;
                trail1 = trail0;
                trail0 = new Vector4(position.x, position.y, position.z, 1f);
                distanceSinceHistory = 0f;
            }

            Fade(ref trail0, dt);
            Fade(ref trail1, dt);
            Fade(ref trail2, dt);
            Fade(ref trail3, dt);
            Publish(position, velocity);
            lastPosition = position;
        }

        static void Fade(ref Vector4 sample, float dt)
        {
            sample.w = Mathf.MoveTowards(sample.w, 0f, dt * HistoryFade);
        }

        void Publish(Vector3 position, Vector3 velocity)
        {
            Shader.SetGlobalVector(PlayerId, new Vector4(position.x, position.y, position.z, 1f));
            Shader.SetGlobalVector(MotionId, new Vector4(velocity.x, 0f, velocity.z, velocity.magnitude));
            Shader.SetGlobalVector(ParamsId, new Vector4(ReactionRadius, ReactionBend, 1f, 0f));
            Shader.SetGlobalVector(Trail0Id, trail0);
            Shader.SetGlobalVector(Trail1Id, trail1);
            Shader.SetGlobalVector(Trail2Id, trail2);
            Shader.SetGlobalVector(Trail3Id, trail3);
        }

        void OnDisable() => ClearGlobals();

        void OnDestroy() => ClearGlobals();

        static void ClearGlobals()
        {
            Shader.SetGlobalVector(PlayerId, Vector4.zero);
            Shader.SetGlobalVector(MotionId, Vector4.zero);
            Shader.SetGlobalVector(ParamsId, Vector4.zero);
            Shader.SetGlobalVector(Trail0Id, Vector4.zero);
            Shader.SetGlobalVector(Trail1Id, Vector4.zero);
            Shader.SetGlobalVector(Trail2Id, Vector4.zero);
            Shader.SetGlobalVector(Trail3Id, Vector4.zero);
        }
    }
}
