using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Audio
{
    /// <summary>
    /// Grillos de la noche como capa propia (<see cref="SoundKeys.AmbCrickets"/>): no suenan seguidos, sino a ratos.
    /// Cantan unos segundos, se callan y vuelven, con fundidos largos y tiempos al azar. Solo de noche y con el fondo de
    /// bosque nocturno. Su volumen sigue al canal de ambiente. Lo añade <see cref="AudioService"/>.
    /// </summary>
    public class CricketLayer : MonoBehaviour
    {
        [Tooltip("Segundos que cantan (mínimo, máximo).")]
        [SerializeField] Vector2 singSeconds = new Vector2(6f, 18f);
        [Tooltip("Segundos que callan (mínimo, máximo).")]
        [SerializeField] Vector2 restSeconds = new Vector2(4f, 14f);
        [Tooltip("Segundos de cada fundido (mínimo, máximo).")]
        [SerializeField] Vector2 fadeSeconds = new Vector2(1.5f, 3f);

        AudioSource source;
        SoundBank.Entry entry;
        bool resolved;
        bool singing;
        float changeAt = -1f;
        float fade = 2f;
        float level;

        /// <summary>Envolvente actual, 0–1. Para pruebas.</summary>
        public float Level => level;
        /// <summary>Si en este tramo tocan grillos. Para pruebas.</summary>
        public bool Singing => singing;

        void Awake()
        {
            var go = new GameObject("Grillos");
            go.transform.SetParent(transform, false);
            source = go.AddComponent<AudioSource>();
            source.playOnAwake = false;
            source.loop = true;
            source.spatialBlend = 0f;
            source.dopplerLevel = 0f;
            source.priority = 100;
            source.volume = 0f;
        }

        void Update()
        {
            AudioService service = AudioService.Instance;
            // En pausa la fuente se queda donde está y sigue sola al reanudar.
            if (service == null || AudioListener.pause) return;
            if (!resolved)
            {
                resolved = true;
                entry = service.Resolve(SoundKeys.AmbCrickets);
                if (entry != null) source.clip = entry.clips[Random.Range(0, entry.clips.Length)];
            }
            if (entry == null) return;

            bool night = service.CurrentPhase == TimeOfDay.Phase.Night && service.CurrentAmbience == SoundKeys.AmbForestNight;
            float now = Time.unscaledTime;
            if (!night)
            {
                singing = false;
                changeAt = -1f;
            }
            else if (changeAt < 0f || now >= changeAt)
            {
                // Al caer la noche empiezan pronto; después se alternan.
                singing = changeAt >= 0f ? !singing : true;
                fade = Random.Range(fadeSeconds.x, fadeSeconds.y);
                changeAt = now + fade + (singing ? Random.Range(singSeconds.x, singSeconds.y) : Random.Range(restSeconds.x, restSeconds.y));
            }

            level = Mathf.MoveTowards(level, singing ? 1f : 0f, Time.unscaledDeltaTime / Mathf.Max(0.05f, fade));
            if (level <= 0f)
            {
                if (source.isPlaying) source.Stop();
                source.volume = 0f;
                return;
            }
            if (!source.isPlaying)
            {
                source.time = Random.Range(0f, source.clip.length * 0.9f);
                source.Play();
            }
            source.volume = Mathf.Sin(level * Mathf.PI * 0.5f) * entry.volume * GameAudio.AmbienceVolume;
        }
    }
}
