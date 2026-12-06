using ElBosque.Core;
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
        public override string Prompt => "Apartar las raíces con el gancho";
        public override float HoldSeconds => .85f;

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (GameState.Reached(Hito) || !AnchorNetwork.DawnResolved ||
                !GameState.HasFlag("ancla/eleccion/valdara.ancla_deposito")) return Availability.Hidden;
            if (!GameState.Reached("molino_restaurado")) blockedReason = "Las raíces están tensas. Primero devuelve el agua al molino.";
            else if (!Inventory.Has(cuerda, 1)) blockedReason = "Hay una cuerda con gancho en el depósito del puente de piedra.";
            return blockedReason == null ? Availability.Ready : Availability.Blocked;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) != Availability.Ready || !Inventory.TryRemove(cuerda, 1)) return null;
            GameState.TryConsume(Hito);
            pasarela.Apply(false);
            Notebook.NotePlace("Pasarela del molino", "La cuerda del depósito permitió retirar las raíces. Ya se cruza por las dos orillas.");
            return null;
        }
    }
}
