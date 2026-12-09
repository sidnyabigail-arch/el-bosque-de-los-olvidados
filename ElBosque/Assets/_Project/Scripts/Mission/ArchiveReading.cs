using ElBosque.Interaction;
using UnityEngine;

namespace ElBosque.Regions.Archive
{
    public sealed class ArchiveReading : InspectionPoint
    {
        [SerializeField]
        ArchiveExpedition expedition;
        [SerializeField]
        ArchiveAction action;
        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (!ArchiveStation.Visible(action, 0))
                return Availability.Hidden;
            blockedReason = ArchiveStation.Locked(action, 0);
            return blockedReason == null ? base.GetAvailability(interactor, out blockedReason) : Availability.Blocked;
        }
        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) != Availability.Ready)
                return null;
            expedition.Project(action);
            return base.Interact(interactor);
        }
        public void FinishReading() => expedition.CloseRead(action);
    }
}
