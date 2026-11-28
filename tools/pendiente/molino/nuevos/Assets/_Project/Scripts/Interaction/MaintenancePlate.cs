using ElBosque.Core;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Placa de mantenimiento del molino (C03.01): se lee sin cambiar de cámara y deja una nota en «Lugares». Al leer
    /// <see cref="evidenceAt"/> placas del mismo grupo se anota la prueba que las reúne: el molino alimentaba varias anclas.
    /// </summary>
    public class MaintenancePlate : PersistentInteractable
    {
        [SerializeField] string label = "placa de mantenimiento";
        [TextArea(2, 4)] [SerializeField] string observation;
        [Tooltip("Lugar y nota del cuaderno; sin lugar no se anota.")]
        [SerializeField] string placeName;
        [TextArea(2, 4)] [SerializeField] string note;

        [Header("Prueba del grupo")]
        [Tooltip("Identificador del grupo: cuenta las leídas y es el evento que se consume al reunir la prueba.")]
        [SerializeField] string group;
        [SerializeField, Min(1)] int evidenceAt = 2;
        [SerializeField] EvidenceDefinition evidence;
        [SerializeField] string evidenceWhere;

        public override string Prompt => $"Leer {label}";

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            return Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            Messages.Show(observation);
            if (!GameState.TryConsume(PersistentId)) return null;
            if (!string.IsNullOrEmpty(placeName)) Notebook.NotePlace(placeName, note);
            if (string.IsNullOrEmpty(group)) return null;

            string counter = group + "/leidas";
            int read = Mathf.RoundToInt(GameState.GetValue(counter, 0f)) + 1;
            GameState.SetValue(counter, read);
            if (read >= evidenceAt && GameState.TryConsume(group)) Notebook.Record(evidence, evidenceWhere);
            return null;
        }
    }
}
