using ElBosque.Interaction;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// La cama de la cabaña (C02.04): solo se habilita cuando la tarde ya ha caído y el jugador ha
    /// confirmado el arraigo. Tras la desaparición lleva al amanecer. Mientras falte algo del orden de
    /// §12.2 la interfaz dice qué.
    /// </summary>
    public class RestPoint : PersistentInteractable
    {
        [SerializeField] NightSequence night;
        [SerializeField] string requiredFlag = "prueba_cinta_preservada";

        public override string Prompt => NightSequence.Current == NightSequence.Step.Displaced ? "Dormir hasta el amanecer" : "Dormir";

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (night.RestHidden) return Availability.Hidden;
            blockedReason = night.RestBlockedReason(requiredFlag);
            return blockedReason == null ? Availability.Ready : Availability.Blocked;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            night.Rest(requiredFlag);
            return null;
        }
    }
}
