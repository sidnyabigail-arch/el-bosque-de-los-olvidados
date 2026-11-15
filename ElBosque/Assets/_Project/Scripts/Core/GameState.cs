using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Core
{
    /// <summary>
    /// Estado persistente mínimo del prototipo (§12.1): eventos consumidos, marcas y valores.
    /// Por ahora vive en memoria; P06 lo serializa para guardar y cargar.
    /// </summary>
    public static class GameState
    {
        static readonly HashSet<string> consumedEvents = new HashSet<string>();
        static readonly HashSet<string> flags = new HashSet<string>();
        static readonly Dictionary<string, float> values = new Dictionary<string, float>();

        /// <summary>Marca un evento como ocurrido. Devuelve false si ya lo estaba: nada se entrega dos veces.</summary>
        public static bool TryConsume(string eventId) => consumedEvents.Add(eventId);

        public static bool IsConsumed(string eventId) => consumedEvents.Contains(eventId);

        public static bool HasFlag(string flag) => flags.Contains(flag);

        /// <summary>Hito del recorrido: una marca o un evento consumido con ese nombre.</summary>
        public static bool Reached(string key) => flags.Contains(key) || consumedEvents.Contains(key);

        public static void SetFlag(string flag, bool value = true)
        {
            if (value) flags.Add(flag);
            else flags.Remove(flag);
        }

        public static float GetValue(string key, float fallback) => values.TryGetValue(key, out float value) ? value : fallback;

        public static void SetValue(string key, float value) => values[key] = value;

        public static void Export(List<string> consumed, List<string> flagList, List<string> keys, List<float> numbers)
        {
            consumed.AddRange(consumedEvents);
            flagList.AddRange(flags);
            foreach (KeyValuePair<string, float> pair in values)
            {
                keys.Add(pair.Key);
                numbers.Add(pair.Value);
            }
        }

        public static void Import(IEnumerable<string> consumed, IEnumerable<string> flagList, IList<string> keys, IList<float> numbers)
        {
            ResetOnEnterPlayMode();
            foreach (string id in consumed) consumedEvents.Add(id);
            foreach (string flag in flagList) flags.Add(flag);
            for (int i = 0; i < keys.Count && i < numbers.Count; i++) values[keys[i]] = numbers[i];
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode()
        {
            consumedEvents.Clear();
            flags.Clear();
            values.Clear();
        }
    }
}
