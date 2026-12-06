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

        public event Action FaseAplicada;
        public Phase Current { get; private set; }
        public float SunIntensity => sun.intensity;
        public Light Solar => sun;
        public System.Collections.Generic.IReadOnlyList<Light> Faroles => lamps;
        public Vector3 PesosDeFase { get; private set; } = Vector3.right;

        // La escena decide si participa. Sandbox y las partidas restauradas siguen aplicando la fase sin espera.
        public bool LuzViva { get; set; }
        [SerializeField, Min(0.05f)] float segundosDeTransicion = 2.8f;
        float tiempo, duracion;
        Preset origen, destino;
        Quaternion giroOrigen, giroDestino;
        Vector3 pesosOrigen, pesosDestino;

        Preset Perfil(Phase phase)
        {
            Preset p = phase == Phase.Night ? night : phase == Phase.Dawn ? dawn : evening;
            if (!LuzViva) return p;
            switch (phase)
            {
                case Phase.Night:
                    p.sunEuler = new Vector3(38f, -50f, 0f);
                    p.sunColor = new Color(.57f, .72f, .75f);
                    p.sunIntensity = .38f;
                    p.sky = new Color(.18f, .24f, .29f);
                    p.equator = new Color(.13f, .17f, .19f);
                    p.ground = new Color(.065f, .079f, .089f);
                    break;
                case Phase.Dawn:
                    p.sunEuler = new Vector3(14f, -70f, 0f);
                    p.sunColor = new Color(1f, .72f, .51f);
                    p.sunIntensity = 1.67f;
                    p.sky = new Color(.40f, .52f, .66f);
                    p.equator = new Color(.41f, .43f, .48f);
                    p.ground = new Color(.23f, .23f, .27f);
                    break;
                default:
                    p.sunEuler = new Vector3(24f, -50f, 0f);
                    p.sunColor = new Color(1f, .81f, .55f);
                    p.sunIntensity = 1.76f;
                    p.sky = new Color(.40f, .57f, .70f);
                    p.equator = new Color(.39f, .44f, .44f);
                    p.ground = new Color(.22f, .26f, .23f);
                    break;
            }
            return p;
        }

        static Vector3 Pesos(Phase fase) => fase == Phase.Night ? Vector3.up : fase == Phase.Dawn ? Vector3.forward : Vector3.right;

        public void Apply(Phase phase)
        {
            duracion = 0f;
            Current = phase;
            PesosDeFase = Pesos(phase);
            Preset p = Perfil(phase);
            sun.color = p.sunColor;
            sun.intensity = p.sunIntensity;
            sun.transform.rotation = Quaternion.Euler(p.sunEuler);
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = p.sky;
            RenderSettings.ambientEquatorColor = p.equator;
            RenderSettings.ambientGroundColor = p.ground;
            foreach (Light lamp in lamps) if (lamp) lamp.enabled = phase == Phase.Night;
            FaseAplicada?.Invoke();
        }

        /// <summary>Cambia la fase lógica al dormir y mezcla el cielo desde su estado visible, incluso si se interrumpe otra mezcla.</summary>
        public void TransitionTo(Phase phase)
        {
            if (!LuzViva) { Apply(phase); return; }
            Current = phase;
            destino = Perfil(phase);
            origen = new Preset { sunColor = sun.color, sunIntensity = sun.intensity, sky = RenderSettings.ambientSkyColor,
                equator = RenderSettings.ambientEquatorColor, ground = RenderSettings.ambientGroundColor };
            giroOrigen = sun.transform.rotation;
            giroDestino = Quaternion.Euler(destino.sunEuler);
            pesosOrigen = PesosDeFase;
            pesosDestino = Pesos(phase);
            tiempo = 0f;
            duracion = Mathf.Max(.05f, segundosDeTransicion);
        }

        void Update()
        {
            if (duracion <= 0f) return;
            tiempo += Time.deltaTime;
            if (tiempo >= duracion) { Apply(Current); return; }
            float t = Mathf.SmoothStep(0f, 1f, tiempo / duracion);
            PesosDeFase = Vector3.Lerp(pesosOrigen, pesosDestino, t);
            sun.color = Color.Lerp(origen.sunColor, destino.sunColor, t);
            sun.intensity = Mathf.Lerp(origen.sunIntensity, destino.sunIntensity, t);
            sun.transform.rotation = Quaternion.Slerp(giroOrigen, giroDestino, t);
            RenderSettings.ambientSkyColor = Color.Lerp(origen.sky, destino.sky, t);
            RenderSettings.ambientEquatorColor = Color.Lerp(origen.equator, destino.equator, t);
            RenderSettings.ambientGroundColor = Color.Lerp(origen.ground, destino.ground, t);
        }
    }
}
