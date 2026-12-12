using ElBosque.Core;
using ElBosque.Mission;
using ElBosque.Resonance;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>Las dos orillas comparten la misma cuerda, el mismo bloqueo y el mismo hito de recuperación.</summary>
    public sealed class RecuperarPasarela : Interactable
    {
        public const string Hito = "valdara.pasarela_recuperada";
        [SerializeField] SectorVariant pasarela;
        [SerializeField] ItemDefinition cuerda;
        public override string Prompt => TimoMachineQuest.Rewarded ? "Despejar con el gancho del taller" : "Apartar las raíces con el gancho";
        public override float HoldSeconds => .85f;

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (GameState.Reached(Hito) || !AnchorNetwork.DawnResolved ||
                !GameState.HasFlag("ancla/eleccion/valdara.ancla_deposito")) return Availability.Hidden;
            if (!GameState.Reached("molino_restaurado")) blockedReason = "Las raíces están tensas. Primero devuelve el agua al molino.";
            else if (!TimoMachineQuest.Rewarded && !Inventory.Has(cuerda, 1))
                blockedReason = "Hay una cuerda con gancho en el depósito del puente de piedra.";
            return blockedReason == null ? Availability.Ready : Availability.Blocked;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) != Availability.Ready) return null;
            bool taller = TimoMachineQuest.Rewarded;
            if (!taller && !Inventory.TryRemove(cuerda, 1)) return null;
            GameState.TryConsume(Hito);
            pasarela.Apply(false);
            Notebook.NotePlace("Pasarela del molino", taller
                ? "Con el gancho de repuesto que envió Timo apartamos las raíces. Se puede cruzar desde las dos orillas."
                : "La cuerda del depósito permitió retirar las raíces. Ya se cruza por las dos orillas.");
            return null;
        }
    }
}
