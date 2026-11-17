using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Vaivén suave: sube y baja sin moverse del sitio y, si se le da una luz, la hace latir al mismo
    /// compás. Para lo que flota en el Jardín del Último Atardecer (el cristal del invernadero, la
    /// cervatilla de la fuente) y para el resplandor de cristales y astas.
    /// </summary>
    public class Hover : MonoBehaviour
    {
        [Tooltip("Cuánto sube y baja, en metros (0 = solo late la luz).")]
        [SerializeField] float height = 0.1f;
        [Tooltip("Segundos de cada vaivén.")]
        [SerializeField] float period = 4f;
        [Tooltip("Desfase entre 0 y 1, para que no todo se mueva a la vez.")]
        [SerializeField] float phase;
        [SerializeField] Light pulse;
        [Tooltip("Parte de la intensidad de la luz que sube y baja.")]
        [SerializeField] float pulseAmount = 0.15f;

        Vector3 rest;
        float baseIntensity;

        void Awake()
        {
            rest = transform.localPosition;
            if (pulse != null) baseIntensity = pulse.intensity;
        }

        void Update()
        {
            float wave = Mathf.Sin((Time.time / Mathf.Max(period, 0.01f) + phase) * 2f * Mathf.PI);
            if (height != 0f) transform.localPosition = rest + Vector3.up * (height * wave);
            if (pulse != null) pulse.intensity = baseIntensity * (1f + pulseAmount * wave);
        }
    }
}
