using System.Collections;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Interaction;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Acabado del invernadero (R6, 2026-12-09): lo que responde al inspeccionar, sin tocar el puzle.
    /// - El cilindro de la Guardiana da UNA vuelta de latón con su sonido breve («Una vuelta, cuando ellos lo pidan»).
    /// - La placa del tope destella una vez para que el desgaste se vea, no solo se lea.
    /// Arranca cuando la cámara INS ya llegó (<see cref="CameraDirector.ActiveInspection"/>) y una vez por inspección.
    /// Movimiento reducido (Vfx.ReducedMotion o transiciones reducidas): el cilindro no gira ni el parche pulsa; el
    /// sonido, que informa, se conserva.
    /// </summary>
    public sealed class GardenGlassFeedback : MonoBehaviour
    {
        const float TurnSeconds = 1.05f, GlintSeconds = .9f;
        static readonly int BaseColor = Shader.PropertyToID("_BaseColor");

        [SerializeField] CameraDirector director;
        [SerializeField] Transform cylinder;
        [SerializeField] Renderer wearPatch;
        [SerializeField] Color wearColor = Color.white;
        /// <summary>Verdadero mientras el cilindro da su vuelta / el parche destella (las pruebas lo comprueban).</summary>
        public bool Turning { get; private set; }
        public bool Glinting { get; private set; }
        InspectionPoint shown;
        Quaternion rest;
        Vector3 axis = Vector3.right;
        Coroutine running;
        MaterialPropertyBlock block;

        static bool Still(CameraDirector director) => ElBosque.Vfx.Vfx.ReducedMotion || (director && director.ReducedTransitions);

        void Start()
        {
            if (!cylinder) return;
            rest = cylinder.localRotation;
            // El eje es el lado largo de la malla del cilindro.
            if (cylinder.TryGetComponent<MeshFilter>(out var filter) && filter.sharedMesh)
            {
                Vector3 size = filter.sharedMesh.bounds.size;
                axis = size.x >= size.y && size.x >= size.z ? Vector3.right : size.y >= size.z ? Vector3.up : Vector3.forward;
            }
        }

        void Update()
        {
            InspectionPoint now = director ? director.ActiveInspection : null;
            if (now == shown) return;
            shown = now;
            if (!now) return;
            if (now.PersistentId == GardenGreenhouse.Record) Begin(Turn());
            else if (now.PersistentId == GardenGreenhouse.Wear) Begin(Glint());
        }

        void OnDisable()
        {
            running = null;
            Turning = Glinting = false;
            if (cylinder) cylinder.localRotation = rest;
            Paint(1f);
        }

        void Begin(IEnumerator gesture)
        {
            if (running != null)
            {
                StopCoroutine(running);
                if (cylinder) cylinder.localRotation = rest;
                Paint(1f);
                Turning = Glinting = false;
            }
            running = StartCoroutine(gesture);
        }

        IEnumerator Turn()
        {
            if (!cylinder) yield break;
            GameAudio.PlayAt(SoundKeys.GlassCylinder, cylinder.position);
            if (Still(director)) yield break;
            Turning = true;
            for (float t = 0; t < TurnSeconds; t += Time.deltaTime)
            {
                // Sale rápido y frena: el trinquete del sonido se espacia igual.
                float k = 1f - Mathf.Pow(1f - t / TurnSeconds, 3f);
                cylinder.localRotation = rest * Quaternion.AngleAxis(360f * k, axis);
                yield return null;
            }
            cylinder.localRotation = rest;
            Turning = false;
        }

        IEnumerator Glint()
        {
            if (!wearPatch || Still(director)) yield break;
            Glinting = true;
            for (float t = 0; t < GlintSeconds; t += Time.deltaTime)
            {
                Paint(1f + .28f * Mathf.Sin(Mathf.PI * t / GlintSeconds));
                yield return null;
            }
            Paint(1f);
            Glinting = false;
        }

        void Paint(float brightness)
        {
            if (!wearPatch) return;
            block ??= new MaterialPropertyBlock();
            wearPatch.GetPropertyBlock(block);
            block.SetColor(BaseColor, new Color(wearColor.r * brightness, wearColor.g * brightness, wearColor.b * brightness, wearColor.a));
            wearPatch.SetPropertyBlock(block);
        }
    }
}
