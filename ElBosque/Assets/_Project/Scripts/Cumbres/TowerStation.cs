using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Resonance;
using UnityEngine;

namespace ElBosque.Regiones.Cumbres
{
    public enum TowerAction { Enter, Exit, Pantry, FamilyPhoto, Table, Plaque, Slot, Lantern, Gallery, Key, Socket, Bell, Lookout, Return, SupportMap }
    public sealed class TowerStation : PersistentInteractable, IResonant
    {
        [SerializeField] NaraTower tower;
        [SerializeField] TowerAction action;
        [SerializeField] int index;
        public override string Prompt => tower.Verb(action,index);
        public override Availability GetAvailability(Interactor actor,out string reason) => tower.AvailabilityOf(action,index,out reason);
        public override IInteractionSession Interact(Interactor actor)
        {
            if (GetAvailability(actor,out _) == Availability.Ready) tower.Use(action,index);
            return null;
        }
        protected override void OnEnable() { base.OnEnable(); if(action==TowerAction.Bell || action==TowerAction.Table || action==TowerAction.Lantern) Resonants.Register(this); }
        protected override void OnDisable() { Resonants.Unregister(this);base.OnDisable(); }
        public float ResonanceDistance(Vector3 origin) => Vector3.Distance(origin,InteractionPoint);
        public void Resonate(ResonancePulse pulse)
        {
            if(action==TowerAction.Bell && tower.AvailabilityOf(action,index,out _)==Availability.Ready) tower.Ring();
            if(action==TowerAction.Lantern && tower.AvailabilityOf(action,index,out _)==Availability.Ready) tower.CompareSources();
        }
    }
}
