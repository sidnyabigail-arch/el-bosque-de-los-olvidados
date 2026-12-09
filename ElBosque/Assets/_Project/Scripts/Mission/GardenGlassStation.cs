using ElBosque.Core;
using ElBosque.Interaction;
using UnityEngine;

namespace ElBosque.Mission
{
    public sealed class GardenGlassStation : PersistentInteractable
    {
        [SerializeField] GardenGreenhouse circuit;
        public override string Prompt
        {
            get
            {
                switch (PersistentId)
                {
                    case GardenGreenhouse.Entrance: return "Entrar en el invernadero";
                    case GardenGreenhouse.Exit: return "Volver al Jardín";
                    case GardenGreenhouse.Selector: return "Girar el selector (" + GardenGreenhouse.Season + ")";
                    case GardenGreenhouse.West: return "Orientar el espejo del rosetón";
                    default: return "Orientar el espejo del cilindro";
                }
            }
        }
        public override Availability GetAvailability(Interactor interactor, out string reason)
        {
            reason = null;
            if (circuit.Crossing) return Availability.Hidden;
            if (PersistentId==GardenGreenhouse.Exit) return Availability.Ready;
            if (!GardenGreenhouse.Available) return Availability.Hidden;
            if (PersistentId != GardenGreenhouse.Entrance && GameState.Reached(GardenGreenhouse.Lit))
                return Availability.Hidden;
            return Availability.Ready;
        }
        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor,out _) != Availability.Ready) return null;
            if (PersistentId==GardenGreenhouse.Entrance || PersistentId==GardenGreenhouse.Exit)
                circuit.Pass(PersistentId==GardenGreenhouse.Exit);
            else circuit.Turn(PersistentId);
            return null;
        }
    }
}
