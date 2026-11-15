using System;
using UnityEngine;

namespace ElBosque.UI
{
    /// <summary>Avisos breves para el HUD desde cualquier sistema (registro de pruebas, arraigo, amanecer).</summary>
    public static class Messages
    {
        public static event Action<string> Shown;

        public static void Show(string text) => Shown?.Invoke(text);

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode() => Shown = null;
    }
}
