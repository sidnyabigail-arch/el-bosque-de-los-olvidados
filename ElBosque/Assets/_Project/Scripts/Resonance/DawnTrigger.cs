using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Resonance
{
    /// <summary>
    /// Descanso provisional hasta que exista la primera noche (P06): pasa directamente al amanecer
    /// y aplica las consecuencias del arraigo. Respeta el orden de §12.2: no se descansa sin haber
    /// registrado la prueba y elegido qué proteger, y la interfaz dice qué falta.
    /// </summary>
    public class DawnTrigger : PersistentInteractable
    {
        [SerializeField] string prompt = "Dormir hasta el amanecer";
        [SerializeField] string requiredFlag = "prueba_cinta_preservada";
        [SerializeField] string objectiveAfter;

        public override string Prompt => prompt;

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (AnchorNetwork.DawnResolved) return Availability.Hidden;
            if (!GameState.HasFlag(requiredFlag)) blockedReason = "Antes: registra la cinta en la caja de testigos";
            else if (!AnchorNetwork.HasChoice) blockedReason = "Antes: elige qué proteger";
            return blockedReason == null ? Availability.Ready : Availability.Blocked;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (!AnchorNetwork.ResolveDawn()) return null;
            Notebook.SetObjective(objectiveAfter);
            Messages.Show("Amanece. Comprueba qué resistió.");
            return null;
        }
    }
}
