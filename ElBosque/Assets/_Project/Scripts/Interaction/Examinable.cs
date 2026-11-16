using ElBosque.Core;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Detalle que se puede examinar sin cambiar de cámara: muestra una observación y la anota en el
    /// cuaderno una sola vez (C03.01: la rueda que gira sin agua).
    /// </summary>
    public class Examinable : PersistentInteractable
    {
        [SerializeField] string label = "detalle";
        [TextArea(2, 4)] [SerializeField] string observation;
        [Tooltip("Lugar y nota del cuaderno; sin lugar no se anota.")]
        [SerializeField] string placeName;
        [TextArea(2, 4)] [SerializeField] string note;
        [Tooltip("Deja de ofrecerse a partir de este hito; vacío = siempre.")]
        [SerializeField] string hiddenFrom;

        public override string Prompt => $"Examinar {label}";

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            return !string.IsNullOrEmpty(hiddenFrom) && GameState.Reached(hiddenFrom) ? Availability.Hidden : Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            Messages.Show(observation);
            if (GameState.TryConsume(PersistentId) && !string.IsNullOrEmpty(placeName)) Notebook.NotePlace(placeName, note);
            return null;
        }
    }
}
