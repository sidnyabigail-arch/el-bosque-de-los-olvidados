using ElBosque.Interaction;
using UnityEngine;

namespace ElBosque.Mission
{
    public sealed class EastShelterStation : PersistentInteractable
    {
        EastShelterRepair shelter;
        EastShelterRepair.Work work;
        internal void Configure(EastShelterRepair owner, string id, EastShelterRepair.Work action)
        {
            shelter = owner;
            work = action;
            SetRuntimeId(id);
            SetRuntimePriority(12);
        }

        public override string Prompt => work switch {
            EastShelterRepair.Work.Survey => "Examinar los cimientos del cobertizo",
            EastShelterRepair.Work.Timber => "Cargar el travesaño",
            EastShelterRepair.Work.Rope => "Tomar la maroma del alero",
            _ => "Descansar bajo el alero"
        };

        public override Availability GetAvailability(Interactor actor, out string reason)
        {
            reason = null;
            return shelter && shelter.Available(work) ? Availability.Ready : Availability.Hidden;
        }

        public override IInteractionSession Interact(Interactor actor)
        {
            if (shelter) shelter.Use(work);
            return null;
        }
    }
}
