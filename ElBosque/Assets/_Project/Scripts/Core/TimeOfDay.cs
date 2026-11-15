using System;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Core
{
    /// <summary>
    /// Fases horarias visibles del prototipo (§9.2, §14.3), dirigidas por la misión y no por un reloj:
    /// tarde cálida, noche azul y violeta con señales cálidas, y amanecer.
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
        [SerializeField] Preset evening = new Preset
        {
            sunColor = new Color(1f, 0.88f, 0.72f), sunIntensity = 1.4f, sunEuler = new Vector3(42f, -35f, 0f),
            sky = new Color(0.55f, 0.6f, 0.75f), equator = new Color(0.45f, 0.45f, 0.4f), ground = new Color(0.2f, 0.22f, 0.18f),
        };
        [SerializeField] Preset night = new Preset
        {
            sunColor = new Color(0.45f, 0.52f, 0.9f), sunIntensity = 0.3f, sunEuler = new Vector3(55f, 20f, 0f),
            sky = new Color(0.17f, 0.18f, 0.36f), equator = new Color(0.12f, 0.11f, 0.22f), ground = new Color(0.05f, 0.05f, 0.08f),
        };
        [SerializeField] Preset dawn = new Preset
        {
            sunColor = new Color(1f, 0.72f, 0.6f), sunIntensity = 1f, sunEuler = new Vector3(14f, -60f, 0f),
            sky = new Color(0.62f, 0.56f, 0.72f), equator = new Color(0.5f, 0.42f, 0.4f), ground = new Color(0.2f, 0.18f, 0.16f),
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
        }
    }
}
