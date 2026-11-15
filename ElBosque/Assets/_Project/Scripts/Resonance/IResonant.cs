using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Resonance
{
    /// <summary>Algo que responde al pulso de la campanilla dentro de su radio.</summary>
    public interface IResonant
    {
        /// <summary>Distancia desde el origen del pulso hasta la parte más cercana de este objeto.</summary>
        float ResonanceDistance(Vector3 origin);

        void Resonate(ResonancePulse pulse);
    }

    /// <summary>Objetos activos que pueden responder a un pulso.</summary>
    public static class Resonants
    {
        static readonly List<IResonant> all = new List<IResonant>();

        public static IReadOnlyList<IResonant> All => all;

        public static void Register(IResonant resonant)
        {
            if (!all.Contains(resonant)) all.Add(resonant);
        }

        public static void Unregister(IResonant resonant) => all.Remove(resonant);

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode() => all.Clear();
    }
}
