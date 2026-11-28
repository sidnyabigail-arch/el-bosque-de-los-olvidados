using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Audio
{
    /// <summary>
    /// Aves sueltas sobre el fondo de día: frases cortas (<see cref="SoundKeys.BirdPhrase"/>) separadas por silencios
    /// al azar, cada una desde un punto distinto alrededor del oyente. El servicio no repite dos veces seguidas la misma
    /// variante y le varía el tono (el banco da ±6 %). Solo con un fondo de día (bosque o aldea) y nunca de noche:
    /// así no hay un bucle que se reconozca al repetirse. Lo añade <see cref="AudioService"/>.
    /// Callan un momento cuando un pájaro sale volando (<see cref="Hush"/>, 2026-11-27): el susto no se pisa con un
    /// canto, y los pájaros de verdad también se callan al oír una alarma.
    /// </summary>
    public class AmbientScatter : MonoBehaviour
    {
        [Tooltip("Segundos de silencio entre una frase y la siguiente (mínimo, máximo).")]
        [SerializeField] Vector2 silence = new Vector2(3f, 12f);
        [Tooltip("Metros al oyente (mínimo, máximo).")]
        [SerializeField] Vector2 distance = new Vector2(6f, 18f);
        [Tooltip("Grados sobre el horizonte: las aves están en las copas (mínimo, máximo).")]
        [SerializeField] Vector2 elevation = new Vector2(8f, 40f);
        [Tooltip("Lo que dura de media una frase: el silencio se cuenta desde que acaba.")]
        [SerializeField] float phraseSeconds = 1.3f;

        float nextAt = -1f;
        static float hushUntil = -1f;

        /// <summary>Ninguna frase durante <paramref name="seconds"/> segundos (reloj sin escalar) desde ahora.</summary>
        public static void Hush(float seconds) => hushUntil = Mathf.Max(hushUntil, Time.unscaledTime + seconds);

        /// <summary>Si ahora tocan aves. Para pruebas y para quien quiera mirarlo.</summary>
        public static bool Wanted(AudioService service)
        {
            if (service == null || service.CurrentPhase == TimeOfDay.Phase.Night) return false;
            string bed = service.CurrentAmbience;
            return bed == SoundKeys.AmbForestDay || bed == SoundKeys.AmbVillage;
        }

        void Update()
        {
            AudioService service = AudioService.Instance;
            // En pausa no se acumulan: el reloj es sin escalar, así que al volver sale la que tocara.
            if (service == null || AudioListener.pause) return;
            if (!Wanted(service))
            {
                nextAt = -1f;
                return;
            }
            float now = Time.unscaledTime;
            if (nextAt < 0f)
            {
                // La primera entra antes que las demás: al llegar a una zona no se espera un silencio entero.
                nextAt = now + Random.Range(silence.x * 0.5f, silence.y * 0.5f);
                return;
            }
            if (now < hushUntil)
            {
                // Tras el susto, la siguiente frase entra un poco después de que acabe el silencio, no justo al acabar.
                if (nextAt < hushUntil) nextAt = hushUntil + Random.Range(0.5f, 2.5f);
                return;
            }
            if (now < nextAt) return;
            Transform listener = service.Listener;
            if (listener == null) return;

            float yaw = Random.Range(0f, 360f) * Mathf.Deg2Rad;
            float pitch = Random.Range(elevation.x, elevation.y) * Mathf.Deg2Rad;
            var direction = new Vector3(Mathf.Cos(yaw) * Mathf.Cos(pitch), Mathf.Sin(pitch), Mathf.Sin(yaw) * Mathf.Cos(pitch));
            GameAudio.PlayAt(SoundKeys.BirdPhrase, listener.position + direction * Random.Range(distance.x, distance.y));
            nextAt = now + phraseSeconds + Random.Range(silence.x, silence.y);
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode() => hushUntil = -1f;
    }
}
