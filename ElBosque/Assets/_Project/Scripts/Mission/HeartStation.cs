using ElBosque.Interaction;
using ElBosque.Resonance;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Acciones del final (C12, C13 y epílogo). El índice distingue portavoces, claros y testimonios.</summary>
    public enum HeartAction
    {
        Assembly, Speaker, Witness, Leave, Depart,
        Refuge, Defences, Encounter, MeetKeeper,
        KitchenWindow, KitchenCups, FalseBell, LeaveHouse,
        Principle, LastSeal,
        Hinge, Letter, Messenger, Visit, Table, Home,
        Retreat, Deliver
    }

    // El director resuelve TER en 100. El plano de las dos tazas parte de esa vista ya resuelta.
    [DefaultExecutionOrder(160)]
    public sealed class HeartStation : PersistentInteractable, IResonant, IInteractionBody
    {
        [SerializeField] HeartJourney journey;
        [SerializeField] HeartAction action;
        [SerializeField] int index;
        [Tooltip("Personaje o soporte de otra parte de la escena al que acompaña la estación (sin colgarse de él): Brumo camina por su taller.")]
        [SerializeField] Transform follow;
        [SerializeField] Vector3 followOffset;
        internal void ConfigureDelivery(HeartJourney owner, int slot, Transform lantern)
        {
            journey = owner;
            action = HeartAction.Deliver;
            index = slot;
            follow = lantern;
            followOffset = Vector3.up * .7f;
            transform.position = lantern.position + followOffset;
            SetRuntimeId("valdara.final.deliver." + slot);
            SetRuntimePriority(9);
        }
        public HeartAction Action => action;
        public int Index => index;
        public override string Prompt => journey.Verb(action, index);
        // Salir a mitad de combate pide mantener el botón, como el sello de retorno del ensayo.
        public override float HoldSeconds => action == HeartAction.Retreat ? .55f : 0f;
        public override Availability GetAvailability(Interactor actor, out string reason) => journey.Check(action, index, out reason);
        public override IInteractionSession Interact(Interactor actor)
        {
            if (GetAvailability(actor, out _) == Availability.Ready) journey.Use(action, index);
            return null;
        }
        public bool OwnsCollider(Collider hit) => follow && hit.transform.IsChildOf(follow);

        void LateUpdate()
        {
            if (follow) transform.position = follow.position + followOffset;
            if (action == HeartAction.Visit && journey) journey.FrameNaraVisit();
        }
        bool Rings => action == HeartAction.FalseBell || action == HeartAction.LastSeal;
        protected override void OnEnable()
        {
            base.OnEnable();
            if (Rings) Resonants.Register(this);
        }
        protected override void OnDisable()
        {
            if (Rings) Resonants.Unregister(this);
            base.OnDisable();
        }
        public float ResonanceDistance(Vector3 origin) =>
            journey.CanRing(action) ? Vector3.Distance(InteractionPoint, origin) : float.PositiveInfinity;
        public void Resonate(ResonancePulse pulse)
        {
            if (journey.CanRing(action)) journey.Ring(action);
        }
    }
}
