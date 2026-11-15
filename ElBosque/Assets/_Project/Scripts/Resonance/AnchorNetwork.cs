using System.Collections.Generic;
using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Resonance
{
    /// <summary>
    /// Pequeña red de arraigo de la aldea (§5.4, §9.6): una sola unidad de capacidad y dos destinos
    /// preparados. La elección, la capacidad y la consecuencia se guardan juntas en GameState, y
    /// repetir una activación no consume ni entrega nada otra vez.
    /// </summary>
    public static class AnchorNetwork
    {
        const string ActivatedEvent = "ancla/activada";
        const string DawnEvent = "ancla/amanecer";
        const string ChoicePrefix = "ancla/eleccion/";

        static readonly List<AnchorSite> sites = new List<AnchorSite>();

        public static IReadOnlyList<AnchorSite> Sites => sites;
        public static int Capacity => 1;
        public static bool HasChoice => GameState.IsConsumed(ActivatedEvent);
        public static bool DawnResolved => GameState.IsConsumed(DawnEvent);

        public static bool IsChosen(AnchorSite site) => GameState.HasFlag(ChoicePrefix + site.PersistentId);

        public static AnchorSite Chosen => sites.Find(IsChosen);

        public static void Register(AnchorSite site)
        {
            if (!sites.Contains(site)) sites.Add(site);
        }

        public static void Unregister(AnchorSite site) => sites.Remove(site);

        /// <summary>Ocupa la única capacidad con este lugar. False si ya estaba ocupada.</summary>
        public static bool TryActivate(AnchorSite site)
        {
            if (!GameState.TryConsume(ActivatedEvent)) return false;
            GameState.SetFlag(ChoicePrefix + site.PersistentId);
            return true;
        }

        /// <summary>Aplica la consecuencia del amanecer a cada lugar, una sola vez.</summary>
        public static bool ResolveDawn()
        {
            if (!HasChoice || !GameState.TryConsume(DawnEvent)) return false;
            foreach (AnchorSite site in sites) site.ApplyDawn(IsChosen(site));
            return true;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode() => sites.Clear();
    }
}
