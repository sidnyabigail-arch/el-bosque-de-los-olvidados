using System.Collections;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Resonance
{
    /// <summary>
    /// Caja de testigos (C02.02, R08): se coloca la prueba, suena la campanilla y un hilo dorado
    /// une ambos objetos un instante. El cuaderno anota la prueba con su procedencia y el objeto
    /// vuelve al bolso. Ocurre una sola vez y antes de cualquier cambio.
    /// </summary>
    public class WitnessBox : PersistentInteractable
    {
        [SerializeField] ItemDefinition proofItem;
        [SerializeField] EvidenceDefinition evidence;
        [SerializeField] string where = "Caja de testigos";
        [SerializeField] string preservedFlag = "prueba_cinta_preservada";
        [SerializeField] string objectiveAfter;

        [Header("Ceremonia")]
        [SerializeField] GameObject proofVisual;
        [SerializeField] LineRenderer goldenThread;
        [SerializeField] float ceremonySeconds = 1.2f;

        public bool IsRegistered => GameState.IsConsumed(PersistentId);
        bool GuestBox => PersistentId == "valdara.caja_testigos.cinta";
        public override string Prompt => GuestBox ? "Poner la cinta y tocar la campanilla" : $"Registrar la {proofItem.DisplayName}";

        void Awake()
        {
            if (proofVisual != null) proofVisual.SetActive(false);
            if (goldenThread != null) goldenThread.enabled = false;
        }

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (IsRegistered) return Availability.Hidden;
            if (Inventory.Has(proofItem, 1)) return Availability.Ready;
            if (GuestBox) return Availability.Hidden;
            blockedReason = "Necesitas algo que registrar";
            return Availability.Blocked;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (!Inventory.Has(proofItem, 1) || !GameState.TryConsume(PersistentId)) return null;
            GameState.SetFlag(preservedFlag);
            Notebook.Record(evidence, where);
            Notebook.SetObjective(objectiveAfter);
            if (!GuestBox) Messages.Show($"Prueba registrada: {evidence.Title}");
            StartCoroutine(Ceremony());
            return null;
        }

        IEnumerator Ceremony()
        {
            if (proofVisual != null) proofVisual.SetActive(true);
            if (goldenThread != null) goldenThread.enabled = true;
            yield return new WaitForSeconds(ceremonySeconds);
            // La prueba vuelve al bolso; su firma queda registrada en la caja.
            if (proofVisual != null) proofVisual.SetActive(false);
            if (goldenThread != null) goldenThread.enabled = false;
        }
    }
}
