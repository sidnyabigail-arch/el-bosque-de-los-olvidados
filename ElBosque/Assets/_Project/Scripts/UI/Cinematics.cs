using UnityEngine;

namespace ElBosque.UI
{
    /// <summary>Indica al HUD que hay una secuencia breve en curso y que se puede omitir.</summary>
    public static class Cinematics
    {
        public static bool Playing { get; set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode() => Playing = false;
    }
}
