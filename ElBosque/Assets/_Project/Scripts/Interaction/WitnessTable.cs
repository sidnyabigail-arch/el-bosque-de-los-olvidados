using ElBosque.Core;
using ElBosque.Mission;
using UnityEngine;

namespace ElBosque.Interaction
{
    public sealed class WitnessTable : PersistentInteractable
    {
        [SerializeField] PlazaTestigos gathering;
        public override string Prompt => GameState.Reached(PlazaTestigos.Ribbon) ? "Reunir las tres marcas" : "Extender la cinta y el recibo";
        public override Availability GetAvailability(Interactor interactor, out string reason)
        {
            reason = null;
            if (!GameState.Reached(ArchiveDrawer.Delivered) || GameState.Reached(PlazaTestigos.Complete) || GameState.Reached("plaza_vision_en_curso")) return Availability.Hidden;
            return !GameState.Reached(PlazaTestigos.Ribbon) || PlazaTestigos.AllProofs ? Availability.Ready : Availability.Hidden;
        }
        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor,out _) == Availability.Ready) gathering.Arrange();
            return null;
        }
    }
}
