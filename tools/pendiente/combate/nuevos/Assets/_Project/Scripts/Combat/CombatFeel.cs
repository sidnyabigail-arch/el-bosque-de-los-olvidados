using ElBosque.Audio;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.Combat
{
    /// <summary>
    /// Monta lo que el combate y el desplazamiento necesitan en escenas ya construidas, sin reconstruirlas ni guardarlas: al
    /// cargar cada escena añade <see cref="CortezaReaction"/> a cada Corteza (también a las apagadas, como las de la noche) y
    /// <see cref="CatMotionFx"/> al gato si les faltan. Sirve igual en todas las regiones.
    /// También tiene la ayuda de sonido para claves preparadas que aún no tienen archivo.
    /// </summary>
    public static class CombatFeel
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Install()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneLoaded += OnSceneLoaded;
            Rig();
        }

        static void OnSceneLoaded(Scene scene, LoadSceneMode mode) => Rig();

        /// <summary>Añade lo que falte en las escenas abiertas.</summary>
        public static void Rig()
        {
            foreach (Corteza corteza in Object.FindObjectsByType<Corteza>(FindObjectsInactive.Include))
                if (corteza.GetComponent<CortezaReaction>() == null) corteza.gameObject.AddComponent<CortezaReaction>();
            foreach (CatMotor motor in Object.FindObjectsByType<CatMotor>(FindObjectsInactive.Include))
                if (motor.GetComponent<CatMotionFx>() == null) motor.gameObject.AddComponent<CatMotionFx>();
        }

        /// <summary>La clave propia si el banco ya tiene su archivo; si no, la de reserva (como CortezaSounds).</summary>
        public static void PlayOwn(string key, string fallback, Vector3 position, float delay, float volume)
        {
            SoundBank bank = AudioService.Instance != null ? AudioService.Instance.Bank : null;
            SoundBank.Entry entry = bank != null ? bank.Find(key) : null;
            bool has = entry != null && entry.clips != null && entry.clips.Length > 0 && entry.clips[0] != null;
            GameAudio.PlayAt(has ? key : fallback, position, delay, volume);
        }
    }
}
