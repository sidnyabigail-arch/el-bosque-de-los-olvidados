using UnityEngine;

namespace ElBosque.Audio
{
    /// <summary>
    /// Puerta de entrada al sonido del juego: los scripts piden un sonido por clave (<see cref="SoundKeys"/>) y no
    /// guardan referencias a clips ni a fuentes. Nunca rompe nada: sin servicio, sin banco o sin clip, no suena
    /// (y avisa una sola vez por clave).
    ///
    /// El servicio (<see cref="AudioService"/>) se crea solo al arrancar, con el banco de
    /// <c>Resources/BancoSonidos</c>, y pasa de una escena a otra: así suena en todas las escenas sin tocar sus
    /// constructores. Si la escena ya trae uno, se usa ese.
    ///
    /// Volúmenes 0–1 guardados en PlayerPrefs para el menú de opciones: <see cref="EffectsVolume"/> (efectos e
    /// interfaz) y <see cref="AmbienceVolume"/> (fondos y bucles con posición). El volumen general NO está aquí: es
    /// <see cref="AudioListener.volume"/>, que guarda <c>GameSettings.MasterVolume</c> (menú de pausa) y multiplica
    /// todo, también el cómic.
    /// </summary>
    public static class GameAudio
    {
        const string EffectsPref = "opciones/volumen_efectos";
        const string AmbiencePref = "opciones/volumen_ambiente";

        static float effects = -1f, ambience = -1f;
        static bool missingBankWarned;

        /// <summary>Efectos e interfaz, 0–1. Se guarda en PlayerPrefs al cambiarlo.</summary>
        public static float EffectsVolume
        {
            get { Load(); return effects; }
            set { Load(); effects = Mathf.Clamp01(value); PlayerPrefs.SetFloat(EffectsPref, effects); }
        }

        /// <summary>Ambientes de fondo y bucles con posición (río, molino), 0–1. Se guarda en PlayerPrefs al cambiarlo.</summary>
        public static float AmbienceVolume
        {
            get { Load(); return ambience; }
            set { Load(); ambience = Mathf.Clamp01(value); PlayerPrefs.SetFloat(AmbiencePref, ambience); }
        }

        /// <summary>Volumen de un canal (la interfaz sigue al de efectos).</summary>
        public static float CategoryVolume(SoundCategory category) => category == SoundCategory.Ambience ? AmbienceVolume : EffectsVolume;

        /// <summary>Sonido sin posición (interfaz, cuaderno). Los de interfaz suenan también con el juego en pausa.</summary>
        public static void Play(string key, float delay = 0f) => Service?.PlayInternal(key, null, delay, 1f);

        /// <summary>Sonido en un punto del mundo: se oye desde donde esté el oyente (junto al gato, §14.4).</summary>
        public static void PlayAt(string key, Vector3 position, float delay = 0f) => Service?.PlayInternal(key, position, delay, 1f);

        /// <summary>Como <see cref="PlayAt(string, Vector3, float)"/> con un factor de volumen (0–1) propio del sitio de llamada.</summary>
        public static void PlayAt(string key, Vector3 position, float delay, float volumeScale) => Service?.PlayInternal(key, position, delay, volumeScale);

        /// <summary>
        /// Mantiene un bucle mientras se llame cada fotograma (empujar la caja). Cada <paramref name="owner"/> tiene su
        /// propia voz; al dejar de llamarlo se apaga con un fundido corto.
        /// </summary>
        public static void Sustain(string key, object owner, Vector3 position) => Service?.SustainInternal(key, owner, position);

        static AudioService Service
        {
            get
            {
                if (AudioService.Instance != null) return AudioService.Instance;
                if (!Application.isPlaying || AudioService.ShuttingDown) return null;
                var bank = Resources.Load<SoundBank>(SoundBank.ResourcePath);
                if (bank == null)
                {
                    if (!missingBankWarned) Debug.LogWarning($"[El Bosque] No hay banco de sonidos en Resources/{SoundBank.ResourcePath}: el juego sigue en silencio (El Bosque/Sonido/Instalar biblioteca)");
                    missingBankWarned = true;
                    return null;
                }
                return AudioService.Create(bank);
            }
        }

        static void Load()
        {
            if (effects >= 0f) return;
            effects = Mathf.Clamp01(PlayerPrefs.GetFloat(EffectsPref, 1f));
            ambience = Mathf.Clamp01(PlayerPrefs.GetFloat(AmbiencePref, 1f));
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode()
        {
            effects = ambience = -1f;
            missingBankWarned = false;
        }

        /// <summary>Prepara el servicio en la primera escena: ambiente y oyente listos aunque nadie haya pedido aún un sonido.</summary>
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot() => _ = Service;
    }
}
