using System;
using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Core
{
    /// <summary>Recuentos de objetos del gato. Forma parte del estado que P06 guardará.</summary>
    public static class Inventory
    {
        static readonly Dictionary<string, int> counts = new Dictionary<string, int>();

        /// <summary>Objeto y cambio aplicado (positivo al recoger, negativo al gastar).</summary>
        public static event Action<ItemDefinition, int> Changed;

        public static int Count(ItemDefinition item) => counts.TryGetValue(item.Id, out int count) ? count : 0;

        public static bool Has(ItemDefinition item, int amount) => Count(item) >= amount;

        public static void Add(ItemDefinition item, int amount)
        {
            counts[item.Id] = Count(item) + amount;
            Changed?.Invoke(item, amount);
        }

        public static bool TryRemove(ItemDefinition item, int amount)
        {
            if (!Has(item, amount)) return false;
            counts[item.Id] = Count(item) - amount;
            Changed?.Invoke(item, -amount);
            return true;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode()
        {
            counts.Clear();
            Changed = null;
        }
    }
}
