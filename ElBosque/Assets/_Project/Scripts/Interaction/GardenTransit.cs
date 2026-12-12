using System.Collections;
using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>
    /// El arco de raíces del Jardín, bajo el árbol de Lira. Una luz dorada tenue se enciende cuando Lira y el jugador cotejan las
    /// rutas de Nara (<see cref="Lit"/>) y el velo del hueco se aviva un instante al cruzar (<see cref="Surge"/>) y se asienta
    /// al llegar (<see cref="Settle"/>). Con movimiento reducido (Vfx.ReducedMotion) la luz no respira y el viaje es solo el
    /// fundido: el arco cambia de estado, no se anima. Nada depende del color: el arco apagado es una silueta oscura y el
    /// encendido tiene luz y velo visibles.
    /// </summary>
    public sealed class GardenTransit : MonoBehaviour
    {
        /// <summary>Las rutas de Nara ya están cotejadas: desde ahí el arco está vivo (el mismo flag que abre el viaje).</summary>
        public const string Lit = "nara_rutas_leidas";

        [SerializeField] Light glow;
        [SerializeField] Renderer veil;
        [SerializeField, Min(0f)] float idleIntensity = 2.6f;
        [SerializeField, Min(0f)] float surgeIntensity = 6.5f;
        [SerializeField, Range(0f, 2f)] float idleVeil = .55f;
        [SerializeField, Range(0f, 2f)] float surgeVeil = 1.25f;
        [SerializeField] Color veilColor = new Color(1f, .78f, .34f, 1f);

        MaterialPropertyBlock block;
        float level, surge;

        static readonly int BaseColor = Shader.PropertyToID("_BaseColor");
        static readonly int LegacyColor = Shader.PropertyToID("_Color");

        /// <summary>El arco está encendido (flag cotejado y luz ya subida).</summary>
        public bool IsLit => level > .5f;

        void Awake()
        {
            level = GameState.HasFlag(Lit) ? 1f : 0f;
            Apply(Time.time);
        }

        void Update()
        {
            float target = GameState.HasFlag(Lit) ? 1f : 0f;
            level = Mathf.MoveTowards(level, target, Time.unscaledDeltaTime / 1.2f);
            Apply(Time.time);
        }

        void Apply(float time)
        {
            // Respiración lenta: ±8 % de la luz. Con movimiento reducido, quieta.
            float breath = ElBosque.Vfx.Vfx.ReducedMotion ? 1f : 1f + .08f * Mathf.Sin(time * 1.3f);
            bool on = level > .001f;
            if (glow)
            {
                glow.enabled = on;
                glow.intensity = level * Mathf.Lerp(idleIntensity, surgeIntensity, surge) * breath;
            }
            if (!veil) return;
            veil.enabled = on;
            block ??= new MaterialPropertyBlock();
            veil.GetPropertyBlock(block);
            // ElBosque/Resplandor suma su tinte (el alfa no cuenta): la fuerza va en el color.
            float strength = level * Mathf.Lerp(idleVeil, surgeVeil, surge) * breath;
            var colour = new Color(veilColor.r * strength, veilColor.g * strength, veilColor.b * strength, 1f);
            block.SetColor(BaseColor, colour);
            block.SetColor(LegacyColor, colour);
            veil.SetPropertyBlock(block);
        }

        /// <summary>Aviva la luz hasta el máximo. Con movimiento reducido no espera: el fundido de quien llama basta.</summary>
        public IEnumerator Surge(float seconds)
        {
            if (ElBosque.Vfx.Vfx.ReducedMotion || seconds <= 0f) yield break;
            for (float t = 0f; t < seconds; t += Time.unscaledDeltaTime)
            {
                surge = Mathf.SmoothStep(0f, 1f, t / seconds);
                yield return null;
            }
            surge = 1f;
        }

        /// <summary>La luz avivada vuelve a su tenue de reposo (al llegar al arco).</summary>
        public IEnumerator Settle(float seconds)
        {
            if (ElBosque.Vfx.Vfx.ReducedMotion || seconds <= 0f)
            {
                surge = 0f;
                yield break;
            }
            float from = surge;
            for (float t = 0f; t < seconds; t += Time.unscaledDeltaTime)
            {
                surge = Mathf.SmoothStep(from, 0f, t / seconds);
                yield return null;
            }
            surge = 0f;
        }

        /// <summary>Al llegar de vuelta el arco empieza avivado, para asentarse mientras el fundido se levanta.</summary>
        public void StartSurged() => surge = ElBosque.Vfx.Vfx.ReducedMotion ? 0f : 1f;
    }
}
