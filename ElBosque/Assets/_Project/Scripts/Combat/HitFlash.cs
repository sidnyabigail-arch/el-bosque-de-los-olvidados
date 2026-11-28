using ElBosque.Cameras;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>
    /// Señal de daño (§10.7): destello de color en los renderers y, si se indica, una sacudida
    /// de cámara que respeta la opción de accesibilidad del director. Si la protección tras el golpe es larga (la del gato,
    /// 0,6 s), mientras dura el color late suave hacia un tono claro: se ve que no le pueden volver a dar. Late seis veces por
    /// segundo con poco contraste, sin destellos fuertes.
    /// </summary>
    [RequireComponent(typeof(Health))]
    public class HitFlash : MonoBehaviour
    {
        const float BlinkMinProtection = 0.3f;
        const float BlinkHz = 6f;
        const float BlinkTint = 0.35f;
        static readonly Color BlinkColor = new Color(1f, 0.95f, 0.85f);

        [SerializeField] Color flashColor = new Color(1f, 0.35f, 0.3f);
        [SerializeField] float seconds = 0.15f;
        [SerializeField] CameraDirector shakeCamera;
        [SerializeField] float shakeAmplitude = 0.12f;

        Health health;
        Renderer[] renderers;
        Color[][] baseColors;
        MaterialPropertyBlock block;
        float flashUntil;
        bool flashing;
        bool tinted;

        void Awake()
        {
            health = GetComponent<Health>();
            block = new MaterialPropertyBlock();
            health.Damaged += OnDamaged;
        }

        // Los colores base se leen en Start, no en Awake: al cargar una escena, Player/CatLook cambia el material del gato
        // (el de Tripo, con textura) después de los Awake y antes de los Start.
        void Start() => CaptureBaseColors();

        void CaptureBaseColors()
        {
            renderers = GetComponentsInChildren<Renderer>();
            // Un renderer puede tener varios materiales (el gato antiguo tiene diez): se guarda el color de cada uno.
            baseColors = new Color[renderers.Length][];
            for (int i = 0; i < renderers.Length; i++)
            {
                Material[] materials = renderers[i].sharedMaterials;
                baseColors[i] = new Color[materials.Length];
                for (int m = 0; m < materials.Length; m++)
                    baseColors[i][m] = materials[m] != null && materials[m].HasProperty("_BaseColor") ? materials[m].GetColor("_BaseColor") : Color.white;
            }
        }

        void OnDamaged(Hit hit)
        {
            flashUntil = Time.time + seconds;
            flashing = true;
            Paint(1f, flashColor);
            if (shakeCamera != null) shakeCamera.Shake(shakeAmplitude, 0.2f);
        }

        void Update()
        {
            if (flashing && Time.time < flashUntil) return;
            if (flashing)
            {
                flashing = false;
                tinted = true;
            }
            float left = health.ProtectionRemaining;
            if (health.IsAlive && health.ProtectionSeconds >= BlinkMinProtection && left > 0f)
            {
                float pulse = 0.5f - 0.5f * Mathf.Cos(left * BlinkHz * 2f * Mathf.PI);
                Paint(pulse * BlinkTint, BlinkColor);
                tinted = true;
            }
            else if (tinted)
            {
                Paint(0f, BlinkColor);
                tinted = false;
            }
        }

        /// <summary>Mezcla el color base de cada material hacia <paramref name="color"/>; 0 = el suyo.</summary>
        void Paint(float amount, Color color)
        {
            // Solo se toca el color base: otros valores del bloque (el sello de la Corteza) se conservan.
            if (baseColors == null) CaptureBaseColors();
            for (int i = 0; i < renderers.Length; i++)
            {
                if (renderers[i] == null) continue;
                for (int m = 0; m < baseColors[i].Length; m++)
                {
                    renderers[i].GetPropertyBlock(block, m);
                    block.SetColor("_BaseColor", Color.Lerp(baseColors[i][m], color, amount));
                    renderers[i].SetPropertyBlock(block, m);
                }
            }
        }
    }
}
