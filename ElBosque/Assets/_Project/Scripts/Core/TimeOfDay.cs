using System;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Core
{
    /// <summary>
    /// Fases horarias visibles del prototipo (§9.2, §14.3), dirigidas por la misión y no por un reloj:
    /// tarde cálida, noche azul y violeta con señales cálidas, y amanecer.
    /// Los preajustes cuentan con el posprocesado del ambiente (SandboxBuilder.Ambiente.cs), que es el
    /// mismo en las tres fases: este calienta y desatura los tonos medios y lleva las sombras al verde
    /// azulado. Por eso el cielo de la tarde es frío (sombras verde azulado) y la noche lleva algo más de
    /// rojo y de luz que sin él: de noche casi todo cae en la zona de sombra de la corrección.
    /// </summary>
    public class TimeOfDay : MonoBehaviour
    {
        public enum Phase { Evening, Night, Dawn }

        [Serializable]
        public struct Preset
        {
            public Color sunColor;
            public float sunIntensity;
            public Vector3 sunEuler;
            public Color sky;
            public Color equator;
            public Color ground;
        }

        [SerializeField] Light sun;
        [Tooltip("Faroles de la aldea: solo se encienden de noche, cuando orientan (§14.3).")]
        [SerializeField] Light[] lamps = new Light[0];
        // Tarde dorada: sol miel algo más fuerte, cielo frío para las sombras y horizonte rosado. Iguales que
        // SandboxBuilder.BuildLighting, que construye la escena ya en la tarde.
        [SerializeField] Preset evening = new Preset
        {
            sunColor = new Color(1f, 0.84f, 0.66f), sunIntensity = 1.3f, sunEuler = new Vector3(42f, -35f, 0f),
            sky = new Color(0.42f, 0.54f, 0.68f), equator = new Color(0.56f, 0.47f, 0.42f), ground = new Color(0.24f, 0.22f, 0.2f),
        };
        // Luna lavanda por debajo de 0,5 (P06SelfTest) y cielo violeta: se lee el camino sin perder la noche;
        // las ventanas y los faroles siguen siendo lo más claro.
        [SerializeField] Preset night = new Preset
        {
            sunColor = new Color(0.56f, 0.56f, 0.9f), sunIntensity = 0.4f, sunEuler = new Vector3(55f, 20f, 0f),
            sky = new Color(0.26f, 0.24f, 0.44f), equator = new Color(0.18f, 0.15f, 0.28f), ground = new Color(0.06f, 0.06f, 0.09f),
        };
        // Amanecer rosado y más fresco que la tarde; el sol algo más alto para que las sombras largas no
        // cubran la aldea entera.
        [SerializeField] Preset dawn = new Preset
        {
            sunColor = new Color(1f, 0.76f, 0.7f), sunIntensity = 1.1f, sunEuler = new Vector3(18f, -60f, 0f),
            sky = new Color(0.5f, 0.52f, 0.72f), equator = new Color(0.54f, 0.45f, 0.46f), ground = new Color(0.2f, 0.18f, 0.18f),
        };

        public Phase Current { get; private set; }
        public float SunIntensity => sun.intensity;

        public void Apply(Phase phase)
        {
            Current = phase;
            Preset preset = phase == Phase.Night ? night : phase == Phase.Dawn ? dawn : evening;
            sun.color = preset.sunColor;
            sun.intensity = preset.sunIntensity;
            sun.transform.rotation = Quaternion.Euler(preset.sunEuler);
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = preset.sky;
            RenderSettings.ambientEquatorColor = preset.equator;
            RenderSettings.ambientGroundColor = preset.ground;
            foreach (Light lamp in lamps) lamp.enabled = phase == Phase.Night;
        }
    }
}
