using ElBosque.Cameras;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>
    /// Señal de daño (§10.7): destello de color en los renderers y, si se indica, una sacudida
    /// de cámara que respeta la opción de accesibilidad del director.
    /// </summary>
    [RequireComponent(typeof(Health))]
    public class HitFlash : MonoBehaviour
    {
        [SerializeField] Color flashColor = new Color(1f, 0.35f, 0.3f);
        [SerializeField] float seconds = 0.15f;
        [SerializeField] CameraDirector shakeCamera;
        [SerializeField] float shakeAmplitude = 0.12f;

        Renderer[] renderers;
        Color[][] baseColors;
        MaterialPropertyBlock block;
        float flashUntil;
        bool flashing;

        void Awake()
        {
            renderers = GetComponentsInChildren<Renderer>();
            // Un renderer puede tener varios materiales (el gato tiene siete): se guarda el color de cada uno.
            baseColors = new Color[renderers.Length][];
            for (int i = 0; i < renderers.Length; i++)
            {
                Material[] materials = renderers[i].sharedMaterials;
                baseColors[i] = new Color[materials.Length];
                for (int m = 0; m < materials.Length; m++)
                    baseColors[i][m] = materials[m] != null && materials[m].HasProperty("_BaseColor") ? materials[m].GetColor("_BaseColor") : Color.white;
            }
            block = new MaterialPropertyBlock();
            GetComponent<Health>().Damaged += OnDamaged;
        }

        void OnDamaged(Hit hit)
        {
            flashUntil = Time.time + seconds;
            SetFlash(true);
            if (shakeCamera != null) shakeCamera.Shake(shakeAmplitude, 0.2f);
        }

        void Update()
        {
            if (flashing && Time.time >= flashUntil) SetFlash(false);
        }

        void SetFlash(bool on)
        {
            flashing = on;
            // Solo se toca el color base: otros valores del bloque (el sello de la Corteza) se conservan.
            for (int i = 0; i < renderers.Length; i++)
            {
                for (int m = 0; m < baseColors[i].Length; m++)
                {
                    renderers[i].GetPropertyBlock(block, m);
                    block.SetColor("_BaseColor", on ? flashColor : baseColors[i][m]);
                    renderers[i].SetPropertyBlock(block, m);
                }
            }
        }
    }
}
