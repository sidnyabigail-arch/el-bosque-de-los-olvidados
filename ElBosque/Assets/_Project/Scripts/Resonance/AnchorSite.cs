using System.Collections.Generic;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Resonance
{
    /// <summary>
    /// Uno de los destinos de la elección de arraigo (C02.03). Activarlo exige los tres componentes
    /// de §5.2 (estructura reparada, testimonio comprobado y vínculo presente) y el soporte portátil.
    /// El panel explica la consecuencia antes de confirmar; al amanecer cada lugar aplica su variante.
    /// </summary>
    public class AnchorSite : PersistentInteractable
    {
        [Tooltip("En la frase: «Proteger el atajo del puente».")]
        [SerializeField] string label = "atajo del puente";
        [Tooltip("Qué se conserva si se protege este lugar.")]
        [SerializeField, TextArea(2, 4)] string benefit;
        [Tooltip("Qué le pasa a este lugar si se protege el otro.")]
        [SerializeField, TextArea(2, 4)] string lossIfOther;

        [Header("Componentes del arraigo (§5.2)")]
        [Tooltip("Estructura del lugar; vacío = ya reparada.")]
        [SerializeField] RepairSpot structure;
        [Tooltip("Ficha testigo que hay que examinar.")]
        [SerializeField] InspectionPoint testimony;
        [SerializeField] string bondFlag = "mora_vinculo";
        [SerializeField] string bondPerson = "Mora";
        [SerializeField] ItemDefinition support;
        [SerializeField] string supportPickup;
        bool UsesFoundFragment => !string.IsNullOrEmpty(supportPickup);

        [Header("Resultado")]
        [SerializeField] GameObject protectedVisual;
        [SerializeField] SectorVariant variant;
        [SerializeField] AnchorChoiceView view;
        [SerializeField] bool seEligeEnLaPlaza;
        [SerializeField, TextArea(2, 4)] string dawnNoteProtected;
        [SerializeField, TextArea(2, 4)] string dawnNoteLost;
        [SerializeField] string objectiveAfter;

        public string Label => label;
        public ItemDefinition Support => support;
        public string Benefit => benefit;
        public string LossIfOther => lossIfOther;
        public bool IsChosen => AnchorNetwork.IsChosen(this);
        public override string Prompt => $"Proteger el {label}";

        public bool HasStructure => structure == null || structure.IsRepaired;
        public bool HasTestimony => testimony == null || testimony.WasRead;
        public bool HasBond => GameState.HasFlag(bondFlag);
        public bool HasSupport => support == null || (Inventory.Has(support, 1) && (!UsesFoundFragment || GameState.Reached(supportPickup)));
        public bool RequirementsMet => HasStructure && HasTestimony && HasBond && HasSupport;

        /// <summary>Lista para el panel: cada componente y si ya se cumple.</summary>
        public IEnumerable<(string label, bool met)> Requirements()
        {
            yield return ("Estructura reparada", HasStructure);
            yield return ("Ficha testigo comprobada", HasTestimony);
            yield return ($"{bondPerson} confirma que usa el lugar", HasBond);
            yield return (UsesFoundFragment ? "Fragmento del mojón (una sola unidad)" : "Soporte portátil (capacidad 1)", HasSupport);
        }

        protected override void OnEnable()
        {
            base.OnEnable();
            AnchorNetwork.Register(this);
        }

        protected override void OnDisable()
        {
            base.OnDisable();
            AnchorNetwork.Unregister(this);
        }

        void Start()
        {
            if (protectedVisual != null) protectedVisual.SetActive(IsChosen);
            if (AnchorNetwork.DawnResolved && variant != null) variant.Apply(!IsChosen);
        }

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (seEligeEnLaPlaza || AnchorNetwork.HasChoice) return Availability.Hidden;
            if (HasSupport) return Availability.Ready;
            blockedReason = UsesFoundFragment ? "El fragmento de ancla está en el claro del mojón." : $"Necesitas el soporte de {bondPerson}";
            return Availability.Blocked;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (!seEligeEnLaPlaza) view.Open(this);
            return null;
        }

        /// <summary>Confirma la elección. False si falta algo o la capacidad ya está ocupada.</summary>
        public bool Activate()
        {
            if (!RequirementsMet || !AnchorNetwork.TryActivate(this)) return false;
            // El soporte queda colocado aquí: no se puede gastar en otra cosa sin saberlo.
            if (support != null) Inventory.TryRemove(support, 1);
            if (protectedVisual != null) protectedVisual.SetActive(true);
            Notebook.NotePlace(Capitalized(label), seEligeEnLaPlaza ? $"El fragmento colocado junto al pozo protege este lugar. {benefit}" :
                UsesFoundFragment ? $"Aquí quedó encajado el fragmento del mojón. {benefit}" : $"Protegido con el soporte de {bondPerson}. {benefit}");
            Notebook.SetObjective(objectiveAfter);
            Messages.Show($"El {label} queda protegido");
            return true;
        }

        internal void LeerCopiaFirmada()
        {
            if (testimony != null) testimony.RecordReading("Copia de la ficha firmada por Mora en el soporte del pozo");
            GameState.SetFlag(bondFlag);
        }

        public void ApplyDawn(bool protectedSite)
        {
            if (variant != null) variant.Apply(!protectedSite);
            Notebook.NotePlace(Capitalized(label), protectedSite ? dawnNoteProtected : dawnNoteLost);
        }

        static string Capitalized(string text) => string.IsNullOrEmpty(text) ? text : char.ToUpper(text[0]) + text.Substring(1);
    }
}
