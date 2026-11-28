using System.Collections.Generic;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.Audio
{
    /// <summary>
    /// Reproduce los sonidos del juego (H08, §14.4). Un solo servicio para todas las escenas: lo crea
    /// <see cref="GameAudio"/> al arrancar, o lo deja preparado en la escena el instalador.
    ///
    /// - Efectos de un disparo, en 2D o en un punto del mundo, desde un grupo fijo de voces. Cada clave elige
    ///   una variante sin repetir la anterior, con algo de tono y volumen al azar, respeta su enfriamiento y su
    ///   número máximo de voces; si no quedan voces libres se roba la que antes iba a terminar.
    /// - Pausa (menú de pausa: <see cref="AudioListener.pause"/>): la interfaz sigue sonando
    ///   (<see cref="AudioSource.ignoreListenerPause"/>); lo demás que se pida mientras tanto no se guarda para luego.
    /// - Bucles mantenidos (<see cref="GameAudio.Sustain"/>), una voz por dueño.
    /// - Ambiente de fondo en 2D: el de la <see cref="AmbienceZone"/> de más prioridad que contiene al gato, o el
    ///   de la escena según el banco, con la variante de día, noche o amanecer de <see cref="TimeOfDay"/>. Al
    ///   cambiar se funde con el siguiente.
    /// - Al cargar una escena con gato pone el oyente en el gato (<see cref="ListenerRig"/>) y añade
    ///   <see cref="CatSounds"/> al gato y <see cref="CortezaSounds"/> a cada Corteza si faltan (se puede desactivar
    ///   en el banco); <see cref="GameSoundCues"/> escucha lo demás de la escena.
    /// </summary>
    [DefaultExecutionOrder(-50)]
    public class AudioService : MonoBehaviour
    {
        public static AudioService Instance { get; private set; }
        /// <summary>El juego se está cerrando (o sale de Play): no se crea otro servicio.</summary>
        public static bool ShuttingDown { get; private set; }

        [SerializeField] SoundBank bank;
        [Tooltip("Voces para efectos de un disparo.")]
        [SerializeField, Min(4)] int voiceCount = 24;

        sealed class Voice
        {
            public AudioSource Source;
            public string Key;
            public float BusyUntil;
        }

        sealed class Loop
        {
            public AudioSource Source;
            public SoundBank.Entry Entry;
            public float LastRefresh;
            public float Level;
        }

        readonly List<Voice> voices = new List<Voice>();
        readonly Dictionary<object, Loop> loops = new Dictionary<object, Loop>();
        readonly List<object> finishedLoops = new List<object>();
        readonly Stack<AudioSource> spareLoopSources = new Stack<AudioSource>();
        readonly Dictionary<string, float> lastPlayed = new Dictionary<string, float>();
        readonly Dictionary<string, int> lastVariant = new Dictionary<string, int>();
        readonly HashSet<string> warned = new HashSet<string>();

        readonly AudioSource[] bed = new AudioSource[2];
        readonly SoundBank.Entry[] bedEntry = new SoundBank.Entry[2];
        readonly float[] bedLevel = new float[2];
        readonly float[] bedGain = new float[2];
        int bedFront;

        Transform cat;
        TimeOfDay timeOfDay;
        AudioListener fallbackListener;
        string sceneName = "";
        Scene refreshedScene;

        public SoundBank Bank => bank;
        /// <summary>Punto desde el que se oye: el oyente del gato si lo hay; si no, el AudioListener de la escena.</summary>
        public Transform Listener => ListenerRig.Active != null ? ListenerRig.Active.transform : fallbackListener != null ? fallbackListener.transform : null;
        /// <summary>Quién elige la zona de ambiente: el gato; sin gato, el oyente.</summary>
        public Vector3 ReferencePoint => cat != null ? cat.position : Listener != null ? Listener.position : Vector3.zero;
        /// <summary>Clave del ambiente de fondo que suena ahora (null si ninguno). Para pruebas.</summary>
        public string CurrentAmbience => bedEntry[bedFront]?.key;
        /// <summary>Fase horaria de la escena (sin <see cref="TimeOfDay"/>, la tarde).</summary>
        public TimeOfDay.Phase CurrentPhase => timeOfDay != null ? timeOfDay.Current : TimeOfDay.Phase.Evening;

        internal static AudioService Create(SoundBank soundBank)
        {
            var go = new GameObject("Sonido del juego");
            go.SetActive(false);
            var service = go.AddComponent<AudioService>();
            service.bank = soundBank;
            go.SetActive(true);
            return service;
        }

        void Awake()
        {
            if (Instance != null && Instance != this)
            {
                // Ya hay uno que viene de la escena anterior: se queda ese, con su ambiente sonando.
                Destroy(gameObject);
                return;
            }
            Instance = this;
            if (transform.parent != null) transform.SetParent(null, true);
            DontDestroyOnLoad(gameObject);
            BuildVoices();
            gameObject.AddComponent<AmbientScatter>();
            gameObject.AddComponent<CricketLayer>();
            SceneManager.sceneLoaded += OnSceneLoaded;
            GameSoundCues.Attach();
            Refresh(SceneManager.GetActiveScene());
        }

        void OnDestroy()
        {
            if (Instance != this) return;
            SceneManager.sceneLoaded -= OnSceneLoaded;
            GameSoundCues.Detach();
            Instance = null;
        }

        void OnApplicationQuit() => ShuttingDown = true;

        void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (mode == LoadSceneMode.Single) Refresh(scene);
        }

        /// <summary>Recoge el gato, la hora del día y el oyente de la escena; prepara el oyente y los sonidos propios.</summary>
        void Refresh(Scene scene)
        {
            // Un servicio puesto en la escena pasa por aquí en Awake y otra vez con sceneLoaded: una vez por escena.
            if (scene == refreshedScene) return;
            refreshedScene = scene;
            sceneName = scene.name;
            var motor = FindAnyObjectByType<CatMotor>();
            cat = motor != null ? motor.transform : null;
            timeOfDay = FindAnyObjectByType<TimeOfDay>();
            if (bank != null && bank.AutoRig)
            {
                if (motor != null)
                {
                    if (motor.GetComponent<CatSounds>() == null) motor.gameObject.AddComponent<CatSounds>();
                    ListenerRig.Ensure(motor.transform);
                }
                // También las inactivas: las Cortezas de la noche se encienden con el combate.
                foreach (Corteza corteza in FindObjectsByType<Corteza>(FindObjectsInactive.Include))
                    if (corteza.GetComponent<CortezaSounds>() == null) corteza.gameObject.AddComponent<CortezaSounds>();
            }
            fallbackListener = FindAnyObjectByType<AudioListener>();
            GameSoundCues.Bind();
        }

        void BuildVoices()
        {
            for (int i = 0; i < voiceCount; i++)
            {
                AudioSource source = NewSource($"Voz {i:00}", false);
                voices.Add(new Voice { Source = source });
            }
            for (int i = 0; i < bed.Length; i++)
            {
                bed[i] = NewSource($"Ambiente {i}", true);
                bed[i].spatialBlend = 0f;
                bed[i].priority = 96;
            }
        }

        AudioSource NewSource(string name, bool loop)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            var source = go.AddComponent<AudioSource>();
            source.playOnAwake = false;
            source.loop = loop;
            source.dopplerLevel = 0f;
            source.rolloffMode = AudioRolloffMode.Logarithmic;
            source.spread = 0f;
            return source;
        }

        // ---------- Efectos ----------

        internal void PlayInternal(string key, Vector3? position, float delay, float volumeScale)
        {
            SoundBank.Entry entry = Resolve(key);
            if (entry == null) return;
            bool ui = entry.category == SoundCategory.Interface;
            // En pausa solo suena la interfaz; lo demás no se acumula para sonar todo junto al reanudar.
            if (AudioListener.pause && !ui) return;
            float channel = GameAudio.CategoryVolume(entry.category);
            if (channel <= 0f || volumeScale <= 0f) return;

            float now = Time.unscaledTime;
            if (lastPlayed.TryGetValue(key, out float last) && now - last < entry.cooldown) return;
            int playing = 0;
            foreach (Voice voice in voices)
                if (voice.Key == key && voice.BusyUntil > now) playing++;
            if (playing >= entry.maxVoices) return;

            AudioClip clip = PickVariant(entry);
            if (clip == null) return;
            lastPlayed[key] = now;

            Voice target = TakeVoice(now);
            AudioSource source = target.Source;
            source.Stop();
            source.clip = clip;
            source.ignoreListenerPause = ui;
            if (position.HasValue)
            {
                source.transform.position = position.Value;
                source.spatialBlend = 1f;
                source.minDistance = Mathf.Max(0.1f, entry.minDistance);
                source.maxDistance = Mathf.Max(source.minDistance + 0.1f, entry.maxDistance);
                source.rolloffMode = entry.linearRolloff ? AudioRolloffMode.Linear : AudioRolloffMode.Logarithmic;
            }
            else
            {
                source.transform.localPosition = Vector3.zero;
                source.spatialBlend = 0f;
            }
            float pitch = 1f + Random.Range(-entry.pitchJitter, entry.pitchJitter);
            source.pitch = pitch;
            source.volume = Mathf.Clamp01(entry.volume * volumeScale * (1f + Random.Range(-entry.volumeJitter, entry.volumeJitter))) * channel;
            source.priority = ui ? 32 : 128;
            target.Key = key;
            target.BusyUntil = now + Mathf.Max(0f, delay) + clip.length / Mathf.Max(0.1f, pitch) + 0.05f;
            if (delay > 0f) source.PlayDelayed(delay);
            else source.Play();
        }

        Voice TakeVoice(float now)
        {
            Voice oldest = voices[0];
            foreach (Voice voice in voices)
            {
                if (voice.BusyUntil <= now) return voice;
                if (voice.BusyUntil < oldest.BusyUntil) oldest = voice;
            }
            return oldest;
        }

        /// <summary>Una variante al azar, distinta de la anterior de la misma clave.</summary>
        AudioClip PickVariant(SoundBank.Entry entry)
        {
            int count = entry.clips.Length;
            if (count == 1) return entry.clips[0];
            int index = Random.Range(0, count);
            if (lastVariant.TryGetValue(entry.key, out int previous) && index == previous) index = (index + 1 + Random.Range(0, count - 1)) % count;
            lastVariant[entry.key] = index;
            return entry.clips[index];
        }

        /// <summary>La entrada de la clave, o null (avisando una sola vez por clave) si no hay clip.</summary>
        internal SoundBank.Entry Resolve(string key)
        {
            if (string.IsNullOrEmpty(key)) return null;
            SoundBank.Entry entry = bank != null ? bank.Find(key) : null;
            if (entry == null && warned.Add(key)) Debug.LogWarning($"[El Bosque] Sonido sin clip: «{key}» (no suena; se avisa una vez)");
            return entry;
        }

        // ---------- Bucles mantenidos ----------

        internal void SustainInternal(string key, object owner, Vector3 position)
        {
            if (owner == null) return;
            if (!loops.TryGetValue(owner, out Loop loop))
            {
                SoundBank.Entry entry = Resolve(key);
                if (entry == null || AudioListener.pause) return;
                AudioClip clip = PickVariant(entry);
                AudioSource source = spareLoopSources.Count > 0 ? spareLoopSources.Pop() : NewSource("Bucle", true);
                source.clip = clip;
                source.spatialBlend = 1f;
                source.minDistance = Mathf.Max(0.1f, entry.minDistance);
                source.maxDistance = Mathf.Max(source.minDistance + 0.1f, entry.maxDistance);
                source.volume = 0f;
                source.time = Random.Range(0f, clip.length * 0.8f);
                source.Play();
                loop = new Loop { Source = source, Entry = entry };
                loops[owner] = loop;
            }
            loop.LastRefresh = Time.unscaledTime;
            loop.Source.transform.position = position;
        }

        void UpdateLoops(float now, float dt)
        {
            // Se mantiene mientras alguien lo pida en cada fotograma; a pocos fotogramas por segundo, algo más.
            float hold = Mathf.Max(0.15f, dt * 2.5f);
            foreach (KeyValuePair<object, Loop> pair in loops)
            {
                Loop loop = pair.Value;
                bool active = now - loop.LastRefresh < hold;
                loop.Level = Mathf.MoveTowards(loop.Level, active ? 1f : 0f, dt / (active ? 0.06f : 0.18f));
                loop.Source.volume = loop.Level * loop.Entry.volume * GameAudio.CategoryVolume(loop.Entry.category);
                if (!active && loop.Level <= 0f) finishedLoops.Add(pair.Key);
            }
            foreach (object owner in finishedLoops)
            {
                AudioSource source = loops[owner].Source;
                source.Stop();
                source.clip = null;
                spareLoopSources.Push(source);
                loops.Remove(owner);
            }
            finishedLoops.Clear();
        }

        // ---------- Ambiente de fondo ----------

        void Update()
        {
            float now = Time.unscaledTime;
            float dt = Time.unscaledDeltaTime;
            UpdateLoops(now, dt);
            UpdateBed(dt);
            GameSoundCues.Tick();
        }

        void UpdateBed(float dt)
        {
            if (bank == null) return;
            TimeOfDay.Phase phase = timeOfDay != null ? timeOfDay.Current : TimeOfDay.Phase.Evening;
            string key;
            float gain;
            AmbienceZone zone = AmbienceZone.Best(ReferencePoint);
            if (zone != null)
            {
                key = zone.KeyFor(phase);
                gain = zone.Volume;
            }
            else
            {
                SoundBank.SceneAmbience scene = bank.FindScene(sceneName);
                key = scene == null ? null : Pick(phase, scene.day, scene.night, scene.dawn);
                gain = scene?.volume ?? 0f;
            }

            SoundBank.Entry wanted = string.IsNullOrEmpty(key) ? null : Resolve(key);
            if (wanted != bedEntry[bedFront])
            {
                // El que sonaba pasa atrás y se apaga; el nuevo entra por la otra fuente.
                bedFront = 1 - bedFront;
                AudioSource next = bed[bedFront];
                next.Stop();
                bedEntry[bedFront] = wanted;
                bedLevel[bedFront] = 0f;
                if (wanted != null)
                {
                    next.clip = PickVariant(wanted);
                    next.time = Random.Range(0f, next.clip.length * 0.9f);
                    next.Play();
                }
            }
            bedGain[bedFront] = gain;

            float rate = dt / Mathf.Max(0.05f, bank.AmbienceFadeSeconds);
            float channel = GameAudio.AmbienceVolume;
            for (int i = 0; i < bed.Length; i++)
            {
                bedLevel[i] = Mathf.MoveTowards(bedLevel[i], i == bedFront && bedEntry[i] != null ? 1f : 0f, rate);
                float full = bedEntry[i] == null ? 0f : bedGain[i] * bedEntry[i].volume * channel;
                // Fundido de igual potencia: a mitad del cruce no baja el total.
                bed[i].volume = full * Mathf.Sin(bedLevel[i] * Mathf.PI * 0.5f);
                if (i != bedFront && bedLevel[i] <= 0f && bed[i].isPlaying) bed[i].Stop();
            }
        }

        internal static string Pick(TimeOfDay.Phase phase, string day, string night, string dawn)
        {
            if (phase == TimeOfDay.Phase.Night && !string.IsNullOrEmpty(night)) return night;
            if (phase == TimeOfDay.Phase.Dawn && !string.IsNullOrEmpty(dawn)) return dawn;
            return day;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode()
        {
            Instance = null;
            ShuttingDown = false;
        }
    }
}
