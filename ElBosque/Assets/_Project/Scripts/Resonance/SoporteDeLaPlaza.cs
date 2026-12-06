using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Resonance
{
    /// <summary>Derivación del pozo. Las dos copias firmadas se leen juntas antes de colocar la única pieza.</summary>
    public sealed class SoporteDeLaPlaza : PersistentInteractable
    {
        public const string Id = "valdara.soporte_plaza";
        [SerializeField] AnchorSite pasarela;
        [SerializeField] AnchorSite deposito;
        [SerializeField] AnchorChoiceView panel;

        public override string Prompt => "Comparar los dos destinos";

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (!GameState.HasFlag("prueba_cinta_preservada") || AnchorNetwork.HasChoice) return Availability.Hidden;
            if (!GameState.HasFlag("noche"))
            {
                blockedReason = "La elección se hace al anochecer, cuando los vecinos encienden los faroles.";
                return Availability.Blocked;
            }
            if (pasarela.HasSupport) return Availability.Ready;
            blockedReason = "La ranura necesita el fragmento del claro del mojón.";
            return Availability.Blocked;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) != Availability.Ready) return null;
            pasarela.LeerCopiaFirmada();
            deposito.LeerCopiaFirmada();
            panel.Open(pasarela, deposito, transform);
            return null;
        }
    }
}
