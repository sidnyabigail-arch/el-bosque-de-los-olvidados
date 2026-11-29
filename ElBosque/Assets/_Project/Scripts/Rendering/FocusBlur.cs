using System;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ElBosque.Rendering
{
    /// <summary>
    /// Desenfoque de maqueta (frente D del plan «Luz viva»): el plano del gato nítido y un desenfoque suave que crece
    /// hacia el fondo y hacia el primer término, como una maqueta fotografiada de cerca. Lo dibuja
    /// <see cref="FocusBlurFeature"/>; este componente de volumen solo guarda los ajustes.
    ///
    /// Todo se mide a lo largo de la vista (profundidad de cámara), en metros, desde el foco: el gato o el punto que
    /// encuadra la cámara (<see cref="FocusBlurFocus"/>). Alrededor del foco hay una franja nítida («nítido delante» y
    /// «nítido detrás»); a partir de ella el radio crece suavemente durante la «rampa» hasta el radio máximo, que se
    /// da en tanto por ciento de la altura de la pantalla (igual a cualquier resolución). Hay un perfil por modo de
    /// cámara (ISO, TER, INS) y el pase pasa de uno a otro con suavidad al cambiar de modo.
    ///
    /// Con la intensidad a 0 (el valor por defecto) el pase no se encola: una escena que no lo pida se ve igual que
    /// sin la feature. Los demás valores por defecto son los recomendados, así que un perfil solo necesita fijar la
    /// intensidad y lo que quiera cambiar.
    /// </summary>
    [Serializable, VolumeComponentMenu("El Bosque/Desenfoque de maqueta")]
    [SupportedOnRenderPipeline(typeof(UniversalRenderPipelineAsset))]
    public sealed class FocusBlur : VolumeComponent
    {
        [Tooltip("0 = apagado (el pase no se ejecuta). Multiplica el radio del desenfoque en todos los modos.")]
        public ClampedFloatParameter intensity = new ClampedFloatParameter(0f, 0f, 1f);

        [Header("ISO (isométrica, ortográfica)")]
        [Tooltip("Metros por delante del foco (hacia la cámara) que siguen nítidos.")]
        public MinFloatParameter isoNearSharp = new MinFloatParameter(3f, 0f);
        [Tooltip("Metros por detrás del foco que siguen nítidos.")]
        public MinFloatParameter isoFarSharp = new MinFloatParameter(3f, 0f);
        [Tooltip("Metros en los que el primer término pasa de nítido al radio máximo.")]
        public MinFloatParameter isoNearRamp = new MinFloatParameter(3.5f, 0.05f);
        [Tooltip("Metros en los que el fondo pasa de nítido al radio máximo.")]
        public MinFloatParameter isoFarRamp = new MinFloatParameter(3.5f, 0.05f);
        [Tooltip("Radio máximo del primer término, en % de la altura de la pantalla.")]
        public ClampedFloatParameter isoNearRadius = new ClampedFloatParameter(0.55f, 0f, 3f);
        [Tooltip("Radio máximo del fondo, en % de la altura de la pantalla.")]
        public ClampedFloatParameter isoFarRadius = new ClampedFloatParameter(0.5f, 0f, 3f);

        [Header("TER (tercera persona, perspectiva)")]
        public MinFloatParameter terNearSharp = new MinFloatParameter(1f, 0f);
        public MinFloatParameter terFarSharp = new MinFloatParameter(1.5f, 0f);
        public MinFloatParameter terNearRamp = new MinFloatParameter(0.8f, 0.05f);
        public MinFloatParameter terFarRamp = new MinFloatParameter(3f, 0.05f);
        public ClampedFloatParameter terNearRadius = new ClampedFloatParameter(0.4f, 0f, 3f);
        public ClampedFloatParameter terFarRadius = new ClampedFloatParameter(0.6f, 0f, 3f);

        [Header("INS (inspección en primera persona)")]
        public MinFloatParameter insNearSharp = new MinFloatParameter(0.25f, 0f);
        public MinFloatParameter insFarSharp = new MinFloatParameter(0.35f, 0f);
        public MinFloatParameter insNearRamp = new MinFloatParameter(0.3f, 0.05f);
        public MinFloatParameter insFarRamp = new MinFloatParameter(1.2f, 0.05f);
        public ClampedFloatParameter insNearRadius = new ClampedFloatParameter(0.5f, 0f, 3f);
        public ClampedFloatParameter insFarRadius = new ClampedFloatParameter(1.8f, 0f, 3f);

        [Header("Brillos (faroles y ventanas de noche)")]
        [Tooltip("Valor HDR (canal mayor) a partir del cual un punto pesa más en el desenfoque y abre en un disco.")]
        public MinFloatParameter highlightThreshold = new MinFloatParameter(1.2f, 0f);
        [Tooltip("Cuánto más pesa un punto brillante: 0 = como cualquier otro (el desenfoque solo lo reparte).")]
        public ClampedFloatParameter highlightBoost = new ClampedFloatParameter(0f, 0f, 4f);

        /// <summary>El volumen pide desenfoque. Además, la feature lo salta si los radios resultan nulos.</summary>
        public bool IsActive() => active && intensity.value > 0f;

        public FocusBlurProfile Iso => new FocusBlurProfile(isoNearSharp.value, isoFarSharp.value, isoNearRamp.value, isoFarRamp.value, isoNearRadius.value, isoFarRadius.value);
        public FocusBlurProfile Ter => new FocusBlurProfile(terNearSharp.value, terFarSharp.value, terNearRamp.value, terFarRamp.value, terNearRadius.value, terFarRadius.value);
        public FocusBlurProfile Ins => new FocusBlurProfile(insNearSharp.value, insFarSharp.value, insNearRamp.value, insFarRamp.value, insNearRadius.value, insFarRadius.value);

        /// <summary>Perfil mezclado con los pesos de cada modo (x = ISO, y = TER, z = INS; suman 1).</summary>
        public FocusBlurProfile Blend(Vector3 weights) => Iso * weights.x + Ter * weights.y + Ins * weights.z;
    }

    /// <summary>Ajustes de un modo de cámara. Distancias en metros a lo largo de la vista; radios en % de la altura.</summary>
    public struct FocusBlurProfile
    {
        public float NearSharp;
        public float FarSharp;
        public float NearRamp;
        public float FarRamp;
        public float NearRadius;
        public float FarRadius;

        public FocusBlurProfile(float nearSharp, float farSharp, float nearRamp, float farRamp, float nearRadius, float farRadius)
        {
            NearSharp = nearSharp;
            FarSharp = farSharp;
            NearRamp = nearRamp;
            FarRamp = farRamp;
            NearRadius = nearRadius;
            FarRadius = farRadius;
        }

        public static FocusBlurProfile operator *(FocusBlurProfile p, float k) =>
            new FocusBlurProfile(p.NearSharp * k, p.FarSharp * k, p.NearRamp * k, p.FarRamp * k, p.NearRadius * k, p.FarRadius * k);

        public static FocusBlurProfile operator +(FocusBlurProfile a, FocusBlurProfile b) =>
            new FocusBlurProfile(a.NearSharp + b.NearSharp, a.FarSharp + b.FarSharp, a.NearRamp + b.NearRamp, a.FarRamp + b.FarRamp,
                a.NearRadius + b.NearRadius, a.FarRadius + b.FarRadius);
    }
}
