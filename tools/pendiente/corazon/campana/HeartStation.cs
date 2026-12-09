using ElBosque.Interaction;
using ElBosque.Resonance;
using UnityEngine;

namespace ElBosque.Mission
{
    public enum HeartAction
    {
        Assembly, Witness, Leave, Depart, Refuge, Defences, Encounter, MeetKeeper,
        KitchenWindow, KitchenCups, FalseBell, LastSeal, Principle, Dawn,
        Hinge, Letter, Messenger, Visit, Table, Home
    }

    public sealed class HeartStation : PersistentInteractable, IResonant
    {
        [SerializeField] HeartJourney journey;
        [SerializeField] HeartAction action;
        [SerializeField] int index;
        public override string Prompt => journey.Verb(action,index);
        public override Availability GetAvailability(Interactor actor,out string reason) => journey.Check(action,index,out reason);
        public override IInteractionSession Interact(Interactor actor)
        {
            if(GetAvailability(actor,out _)==Availability.Ready) journey.Use(action,index);
            return null;
        }
        protected override void OnEnable()
        {
            base.OnEnable();
            if(action==HeartAction.FalseBell || action==HeartAction.LastSeal) Resonants.Register(this);
        }
        protected override void OnDisable() { Resonants.Unregister(this);base.OnDisable(); }
        public float ResonanceDistance(Vector3 origin) => Vector3.Distance(InteractionPoint,origin);
        public void Resonate(ResonancePulse pulse)
        {
            if (GetAvailability(null,out _)==Availability.Ready) journey.Ring(action);
        }
    }
}
