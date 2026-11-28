using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>
    /// Parada de golpe: congela el mundo unas decenas de milisegundos reales al conectar un golpe o recibirlo. Baja
    /// <see cref="Time.timeScale"/> a <see cref="Slow"/> (no a 0: con 0 el CharacterController no tiene velocidad y hay quien
    /// lee «tiempo a 0» como la pausa) y lo devuelve a lo que había.
    /// - Una parada que llega durante otra solo la alarga si dura más; no se apilan (un golpe de varios fotogramas no congela
    ///   el juego).
    /// - Cuenta en segundos reales; con el reloj a pasos fijos (<see cref="Time.captureFramerate"/>, grabaciones y pruebas),
    ///   en los pasos de ese reloj, para que dure lo mismo en fotogramas aunque cada uno tarde más en dibujarse.
    /// - Convive con la pausa (PauseMenuView guarda el timeScale que encuentra y lo devuelve al cerrar) y con quien cambie
    ///   el reloj a propósito (pruebas a cámara lenta): solo restaura si el timeScale sigue siendo el que puso; si es 0 (la
    ///   pausa) espera a que vuelva, y si es otro, se retira sin tocarlo.
    /// </summary>
    public sealed class HitStop : MonoBehaviour
    {
        /// <summary>Fracción del tiempo que corre durante la parada.</summary>
        public const float Slow = 0.02f;

        static HitStop instance;
        float baseScale = 1f;
        float written = -1f;
        float remaining;
        int skipFrame = -1;

        /// <summary>Hay una parada en curso.</summary>
        public static bool Active => instance != null && instance.written >= 0f;
        /// <summary>Segundos reales del último fotograma (con el reloj a pasos fijos, su paso).</summary>
        public static float RealDeltaTime => Time.captureDeltaTime > 0f ? Time.captureDeltaTime : Time.unscaledDeltaTime;
        /// <summary>Paradas pedidas desde el arranque (pruebas).</summary>
        public static int Count { get; private set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetShared()
        {
            instance = null;
            Count = 0;
        }

        /// <summary>Congela el mundo <paramref name="seconds"/> segundos reales.</summary>
        public static void Request(float seconds)
        {
            if (seconds <= 0f || !Application.isPlaying) return;
            if (instance == null)
            {
                var go = new GameObject("Parada de golpe") { hideFlags = HideFlags.HideInHierarchy };
                DontDestroyOnLoad(go);
                instance = go.AddComponent<HitStop>();
            }
            instance.Begin(seconds);
        }

        void Begin(float seconds)
        {
            if (written >= 0f)
            {
                // Ya congelado: como mucho se alarga.
                remaining = Mathf.Max(remaining, seconds);
                return;
            }
            // En pausa (0) no se congela nada: ya está quieto.
            if (Time.timeScale <= 0f) return;
            baseScale = Time.timeScale;
            written = baseScale * Slow;
            Time.timeScale = written;
            // El fotograma en curso ya está congelado; cuenta desde el siguiente.
            remaining = seconds;
            skipFrame = Time.frameCount;
            Count++;
            CombatLog.Add($"parada {seconds:0.000} s");
        }

        void Update()
        {
            if (written < 0f) return;
            if (!Mathf.Approximately(Time.timeScale, written))
            {
                // En pausa se espera; si otro cambió el reloj, se le deja.
                if (Time.timeScale <= 0f) return;
                written = -1f;
                CombatLog.Add("parada cedida a otro reloj");
                return;
            }
            if (Time.frameCount != skipFrame) remaining -= RealDeltaTime;
            if (remaining > 0f) return;
            Time.timeScale = baseScale;
            written = -1f;
            CombatLog.Add("fin de la parada");
        }

        void OnDestroy()
        {
            if (instance == this) instance = null;
            if (written >= 0f && Mathf.Approximately(Time.timeScale, written)) Time.timeScale = baseScale;
        }
    }
}
