using System;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ElBosque.Rendering
{
    /// <summary>
    /// Luz volumétrica (frente V del plan «Luz viva», docs/PLAN-LUZ-VIVA.md): bruma con altura que recoge la luz
    /// del sol con su sombra (haces entre copas y casas), la luz del cielo y un halo de las luces locales
    /// cercanas (faroles y ventanas). La pinta <see cref="VolumetricLightFeature"/> antes del posprocesado.
    ///
    /// Con <see cref="intensity"/> a 0 (el valor por defecto) el pase ni siquiera se encola: una escena que no lo
    /// pida se ve exactamente igual que sin la feature.
    ///
    /// Modelo: la densidad de la bruma es <see cref="density"/> a la altura <see cref="baseHeight"/> y por debajo,
    /// y cae a la mitad cada <see cref="heightFalloff"/> × 0,69 m por encima (exponencial). Solo se integra dentro
    /// de esa capa: con la cámara ISO a 40 m casi todo el rayo va por aire vacío.
    /// </summary>
    [Serializable, VolumeComponentMenu("El Bosque/Luz volumétrica")]
    [SupportedOnRenderPipeline(typeof(UniversalRenderPipelineAsset))]
    [DisplayInfo(name = "Luz volumétrica")]
    public sealed class VolumetricLight : VolumeComponent, IPostProcessComponent
    {
        [Tooltip("Cuánto del efecto se aplica. 0 = apagado (el pase no se ejecuta); 1 = entero.")]
        [DisplayInfo(name = "Intensidad")]
        public ClampedFloatParameter intensity = new ClampedFloatParameter(0f, 0f, 1f);

        [Header("Bruma")]
        [Tooltip("Densidad (extinción por metro) a la altura base y por debajo. 0,01–0,03 = bruma dorada ligera; 0,1–0,25 = niebla espesa.")]
        [DisplayInfo(name = "Densidad")]
        public MinFloatParameter density = new MinFloatParameter(0.02f, 0f);

        [Tooltip("Altura del mundo (m) donde la bruma es más densa: el suelo o el agua.")]
        [DisplayInfo(name = "Altura base (m)")]
        public FloatParameter baseHeight = new FloatParameter(0f);

        [Tooltip("Metros por encima de la base en que la densidad cae a 1/e (37 %). La capa acaba a 4,5 veces esta altura.")]
        [DisplayInfo(name = "Caída con la altura (m)")]
        public MinFloatParameter heightFalloff = new MinFloatParameter(3f, 0.1f);

        [Tooltip("Tope de lo que la bruma puede tapar (1 - transmitancia). Mantiene legible lo jugable con niebla espesa.")]
        [DisplayInfo(name = "Opacidad máxima")]
        public ClampedFloatParameter maxOpacity = new ClampedFloatParameter(0.5f, 0f, 1f);

        [Header("Bruma baja (río, hondonadas)")]
        [Tooltip("Densidad (extinción por metro) de una segunda capa, fina y pegada al suelo, que se calcula sin pasos (sin ruido). 0 = no hay. 0,3–1 = niebla de cauce.")]
        [DisplayInfo(name = "Bruma baja: densidad")]
        public MinFloatParameter groundFogDensity = new MinFloatParameter(0f, 0f);

        [Tooltip("Altura del mundo (m) donde la bruma baja es más densa: la lámina de agua o el fondo de la hondonada.")]
        [DisplayInfo(name = "Bruma baja: altura (m)")]
        public FloatParameter groundFogHeight = new FloatParameter(0f);

        [Tooltip("Metros por encima de esa altura en que la bruma baja cae a 1/e (37 %). Corta = solo dentro del cauce.")]
        [DisplayInfo(name = "Bruma baja: caída (m)")]
        public MinFloatParameter groundFogFalloff = new MinFloatParameter(0.3f, 0.05f);

        [Tooltip("Difunde la luz del cielo en la bruma baja del río y suaviza las sombras que atraviesan la corriente.")]
        [DisplayInfo(name = "Bruma baja: iluminación difusa")]
        public BoolParameter groundFogDiffuse = new BoolParameter(false);

        [Header("Sol (haces)")]
        [Tooltip("Cuánta luz del sol (la luz principal, con su sombra) recoge la bruma.")]
        [DisplayInfo(name = "Fuerza del sol")]
        public MinFloatParameter sunStrength = new MinFloatParameter(1f, 0f);

        [Tooltip("Tinte de la luz del sol en la bruma (multiplica el color de la luz principal).")]
        [DisplayInfo(name = "Tinte del sol")]
        public ColorParameter sunTint = new ColorParameter(Color.white, false, false, true);

        [Tooltip("Dispersión hacia delante (Henyey-Greenstein). 0 = igual en todas direcciones; 0,6 = brilla mucho mirando hacia el sol.")]
        [DisplayInfo(name = "Anisotropía")]
        public ClampedFloatParameter anisotropy = new ClampedFloatParameter(0.2f, -0.6f, 0.9f);

        [Header("Cielo")]
        [Tooltip("Cuánta luz del cielo (la luz ambiente de la escena) recoge la bruma. Es lo que se ve sin sol, p. ej. en un pantano cubierto.")]
        [DisplayInfo(name = "Fuerza del cielo")]
        public MinFloatParameter ambientStrength = new MinFloatParameter(0.6f, 0f);

        [Tooltip("Tinte de la luz del cielo en la bruma.")]
        [DisplayInfo(name = "Tinte del cielo")]
        public ColorParameter ambientTint = new ColorParameter(Color.white, false, false, true);

        [Tooltip("Luz del cielo que conserva la bruma a la sombra del sol (0 = ninguna, 1 = toda). Más bajo = haces más marcados.")]
        [DisplayInfo(name = "Cielo en la sombra")]
        public ClampedFloatParameter ambientInShadow = new ClampedFloatParameter(0.6f, 0f, 1f);

        [Header("Movimiento")]
        [Tooltip("Cuánto varía la densidad de un sitio a otro (0 = uniforme).")]
        [DisplayInfo(name = "Ruido")]
        public ClampedFloatParameter noiseStrength = new ClampedFloatParameter(0.4f, 0f, 1f);

        [Tooltip("Tamaño de los jirones de bruma, en metros.")]
        [DisplayInfo(name = "Tamaño del ruido (m)")]
        public MinFloatParameter noiseSize = new MinFloatParameter(9f, 0.5f);

        [Tooltip("Velocidad del viento que arrastra la bruma (m/s, en X y Z del mundo). El de la hierba sopla hacia (0,8, 0,6).")]
        [DisplayInfo(name = "Viento (m/s)")]
        public Vector2Parameter wind = new Vector2Parameter(new Vector2(0.24f, 0.18f));

        [Header("Luces locales (halos)")]
        [Tooltip("Fuerza del halo de las luces locales en la bruma. Se calcula sin pasos: sin ruido.")]
        [DisplayInfo(name = "Fuerza de los halos")]
        public MinFloatParameter localLightStrength = new MinFloatParameter(1f, 0f);

        [Tooltip("Densidad mínima para los halos: así un farol tiene halo aunque la bruma sea casi nula.")]
        [DisplayInfo(name = "Densidad de los halos")]
        public MinFloatParameter localLightDensity = new MinFloatParameter(0.04f, 0f);

        [Tooltip("Radio del núcleo del halo (m): más grande = halo más suave y menos puntual.")]
        [DisplayInfo(name = "Núcleo del halo (m)")]
        public MinFloatParameter localLightCore = new MinFloatParameter(0.35f, 0.05f);

        [Tooltip("Radio máximo del halo en metros, independiente del alcance de la luz sobre las superficies. 0 conserva el alcance de la luz.")]
        [DisplayInfo(name = "Alcance máximo del halo (m)")]
        public MinFloatParameter localLightRange = new MinFloatParameter(0f, 0f);

        public bool IsActive() => intensity.value > 0f;
    }
}
