using UnityEngine;

namespace ElBosque.UI
{
    /// <summary>Indica al HUD que hay una secuencia breve en curso y que se puede omitir.</summary>
    public static class Cinematics
    {
        public static bool Playing { get; set; }
        /// <summary>La secuencia sigue, pero ya no se puede omitir (está acabando): el HUD no lo ofrece.</summary>
        public static bool SkipUnavailable { get; set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode()
        {
            Playing = false;
            SkipUnavailable = false;
        }
    }
}
