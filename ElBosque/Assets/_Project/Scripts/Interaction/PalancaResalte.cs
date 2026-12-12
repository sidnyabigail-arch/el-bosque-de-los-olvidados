using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Brillo tenue del pomo de la palanca del molino. No tiene temporizador: lo gobierna quien lo llame
    /// (la pista por atasco del molino) con <see cref="SetResalte"/>. 0 restaura el pomo mate; 1 es un
    /// resplandor ámbar suave, nunca un destello. Con movimiento reducido el brillo es estático. Una vez
    /// accionada la palanca se apaga solo. Solo realza la palanca, que ya se ve en la escena: no señala
    /// ninguna solución que el jugador no haya descubierto.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class PalancaResalte : MonoBehaviour
    {
        [SerializeField] Renderer pomo;
        [SerializeField] Color emision = new Color(1f, .74f, .32f);
        [Tooltip("Emisión con intensidad 1, para que el brillo sea sutil.")]
        [SerializeField, Range(0f, 1f)] float maximo = .55f;
        [SerializeField, Min(.5f)] float segundosDePulso = 2.4f;

        static readonly int EmissionColor = Shader.PropertyToID("_EmissionColor");
        MaterialPropertyBlock bloque;
        Lever palanca;
        float intensidad;

        public float Intensidad => intensidad;

        void Awake()
        {
            palanca = GetComponent<Lever>();
            enabled = false;
        }

        /// <summary>Intensidad del resalte, de 0 (mate) a 1 (brillo tenue). Fuera de rango se recorta.</summary>
        public void SetResalte(float valor)
        {
            intensidad = Mathf.Clamp01(valor);
            if (palanca != null && palanca.IsOn) intensidad = 0f;
            // Con movimiento reducido no hay respiración: el brillo queda fijo.
            enabled = intensidad > 0f && !ElBosque.Vfx.Vfx.ReducedMotion;
            Aplicar(1f);
        }

        void Update()
        {
            if (intensidad <= 0f || palanca != null && palanca.IsOn)
            {
                SetResalte(0f);
                return;
            }
            // Respiración lenta entre el 70 % y el 100 % del brillo.
            Aplicar(.85f + .15f * Mathf.Sin(Time.time * Mathf.PI * 2f / segundosDePulso));
        }

        void Aplicar(float factor)
        {
            if (pomo == null) return;
            if (intensidad <= 0f)
            {
                pomo.SetPropertyBlock(null);
                return;
            }
            bloque ??= new MaterialPropertyBlock();
            pomo.GetPropertyBlock(bloque);
            bloque.SetColor(EmissionColor, emision * (maximo * intensidad * factor));
            pomo.SetPropertyBlock(bloque);
        }
    }
}
