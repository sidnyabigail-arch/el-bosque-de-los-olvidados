using ElBosque.Interaction;
using UnityEngine;

namespace ElBosque.Mission
{
    public sealed class VillageCrisisStation : PersistentInteractable
    {
        public enum Action
        {
            Goodbye,
            Detector,
            Name,
            Nara,
            Return,
            LampPlan,
            Upgrade,
            Defend,
            BridgeLamp,
            Escort,
            WitnessBrumo,
            EnterHall,
            LeaveHall,
            InspectEcho,
            DismissRefugees,
            EnterCellar,
            LeaveCellar,
            Support,
            Transfer,
            RepairLamp
        }
        [SerializeField]
        VillageCrisis story;
        [SerializeField]
        Action action;
        [SerializeField]
        int index;
        public override string Prompt => story.Prompt(action, index);
        public override float HoldSeconds => action == Action.BridgeLamp || action == Action.Support ? .58f : 0;
        public override Availability GetAvailability(Interactor actor, out string reason)
        {
            reason = null;
            return story.Available(action, index) ? Availability.Ready : Availability.Hidden;
        }
        public override IInteractionSession Interact(Interactor actor)
        {
            if (story.Available(action, index))
                story.Use(action, index);
            return null;
        }
    }
}
