using System;
using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Audio
{
    /// <summary>Canal de volumen de un sonido: cada uno tiene su control guardado en <see cref="GameAudio"/>.</summary>
    public enum SoundCategory { Effects, Ambience, Interface }

    /// <summary>
    /// Banco de sonidos del juego: una entrada por clave con sus variantes y cómo se reproduce. Lo rellena
    /// «El Bosque/Sonido/Instalar biblioteca» (GameAudioInstaller) desde <c>Assets/_Project/Audio/Juego/</c>; los
    /// ajustes por clave se pueden retocar a mano y se conservan al volver a instalar.
    /// Vive en <c>Assets/_Project/Audio/Resources/</c> para que el servicio exista en cualquier escena sin
    /// referencias (<see cref="GameAudio"/>).
    /// </summary>
    [CreateAssetMenu(menuName = "El Bosque/Banco de sonidos", fileName = "BancoSonidos")]
    public class SoundBank : ScriptableObject
    {
        /// <summary>Ruta dentro de Resources (sin extensión) donde el servicio busca el banco.</summary>
        public const string ResourcePath = "BancoSonidos";

        [Serializable]
        public class Entry
        {
            public string key;
            [Tooltip("Variantes: se elige una al azar, sin repetir la anterior.")]
            public AudioClip[] clips = new AudioClip[0];
            public SoundCategory category = SoundCategory.Effects;
            [Range(0f, 1f)] public float volume = 0.8f;
            [Tooltip("Variación aleatoria del volumen (fracción).")]
            [Range(0f, 0.5f)] public float volumeJitter = 0.08f;
            [Tooltip("Variación aleatoria del tono (fracción: 0,04 ≈ ±0,7 semitonos).")]
            [Range(0f, 0.3f)] public float pitchJitter = 0.04f;
            [Tooltip("En 3D, metros a los que suena entero; a partir de ahí se atenúa.")]
            public float minDistance = 4f;
            [Tooltip("En 3D, metros a partir de los que ya no se atenúa más.")]
            public float maxDistance = 40f;
            [Tooltip("Segundos mínimos entre dos reproducciones de esta clave (evita ametrallar).")]
            public float cooldown = 0.04f;
            [Tooltip("Voces simultáneas de esta clave como mucho.")]
            [Min(1)] public int maxVoices = 4;
            [Tooltip("En 3D, llega a cero en la distancia máxima. Sin marcar, la caída es logarítmica y a partir de la máxima deja de bajar: se sigue oyendo.")]
            public bool linearRolloff;
        }

        /// <summary>Ambiente de fondo de una escena cuando el gato no está en ninguna <see cref="AmbienceZone"/>.</summary>
        [Serializable]
        public class SceneAmbience
        {
            [Tooltip("Nombre de la escena (sin ruta ni extensión).")]
            public string scene;
            public string day;
            [Tooltip("Vacío = el de día.")]
            public string night;
            [Tooltip("Vacío = el de día.")]
            public string dawn;
            [Range(0f, 1f)] public float volume = 1f;
        }

        [SerializeField] List<Entry> entries = new List<Entry>();
        [SerializeField] List<SceneAmbience> sceneAmbience = new List<SceneAmbience>();
        [Tooltip("Al cargar una escena con gato, el servicio pone el oyente en el gato y añade CatSounds y CortezaSounds si faltan.")]
        [SerializeField] bool autoRig = true;
        [Tooltip("Segundos del fundido cruzado entre ambientes.")]
        [SerializeField] float ambienceFadeSeconds = 2.5f;

        Dictionary<string, Entry> lookup;

        public IReadOnlyList<Entry> Entries => entries;
        public IReadOnlyList<SceneAmbience> Scenes => sceneAmbience;
        public bool AutoRig => autoRig;
        public float AmbienceFadeSeconds => ambienceFadeSeconds;

        /// <summary>La entrada de la clave, o null si no existe o no tiene ningún clip.</summary>
        public Entry Find(string key)
        {
            if (string.IsNullOrEmpty(key)) return null;
            if (lookup == null)
            {
                lookup = new Dictionary<string, Entry>();
                foreach (Entry entry in entries)
                {
                    if (entry != null && !string.IsNullOrEmpty(entry.key) && entry.clips != null && entry.clips.Length > 0)
                        lookup[entry.key] = entry;
                }
            }
            return lookup.TryGetValue(key, out Entry found) ? found : null;
        }

        public SceneAmbience FindScene(string scene) => sceneAmbience.Find(s => s != null && s.scene == scene);

        /// <summary>Lo usa el instalador: sustituye las entradas y conserva los ambientes por escena.</summary>
        public void SetEntries(List<Entry> newEntries)
        {
            entries = newEntries;
            lookup = null;
        }

        public void SetSceneAmbience(List<SceneAmbience> scenes) => sceneAmbience = scenes;

        void OnValidate() => lookup = null;
    }
}
