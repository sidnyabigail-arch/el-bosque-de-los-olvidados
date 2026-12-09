using ElBosque.Core;
using ElBosque.Interaction;
using UnityEngine;

namespace ElBosque.Mission
{
    public sealed class GardenGuardianStation : PersistentInteractable
    {
        [SerializeField] GardenGuardian guardian;
        public override string Prompt => PersistentId == GardenGuardian.Shrine
            ? "Leer la inscripción del santuario" : guardian.AllFree ? "Escuchar a la Guardiana" : "Acercar la campanilla a las astas";
        public override Availability GetAvailability(Interactor interactor,out string reason)
        {
            reason = null;
            if (!GardenGreenhouse.Finished || guardian.InEncounter) return Availability.Hidden;
            if (PersistentId == GardenGuardian.Shrine)
                return GameState.HasFlag(GardenGuardian.Consent) ? Availability.Ready : Availability.Hidden;
            return Availability.Ready;
        }
        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor,out _) != Availability.Ready) return null;
            if (PersistentId == GardenGuardian.Shrine) guardian.ReadSeal();
            else guardian.Approach();
            return null;
        }
    }
}
