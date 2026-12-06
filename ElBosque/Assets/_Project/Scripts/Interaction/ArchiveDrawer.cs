using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>La signatura grabada en el tirador identifica el envío aunque la raíz corrija su etiqueta.</summary>
    public sealed class ArchiveDrawer : PersistentInteractable
    {
        public const string Mission = "biblioteca_concluida";
        public const string Marked = "estante_refugio_marcado";
        public const string Sealed = "registro_refugios";
        public const string Delivered = "refugio_entregado";
        public const int Shelter = 1;
        public static readonly string[] Stamps = { "I · rueda", "II · casa", "III · torre" };
        static readonly string[] Cards = { "valdara.biblioteca.ficha_1", "valdara.biblioteca.ficha_2", "valdara.biblioteca.ficha_3" };
        public static string Card(int index) => Cards[index];
        public static bool AllCards => GameState.Reached(Card(0)) && GameState.Reached(Card(1)) && GameState.Reached(Card(2));
        public static int Selected => (int)GameState.GetValue("archivo/ficha_elegida", -1);
        public static void Select(int index) => GameState.SetValue("archivo/ficha_elegida", index);

        [SerializeField] int slot;
        [SerializeField] bool witnessBox;
        [SerializeField] EvidenceDefinition evidence;
        public override string Prompt => witnessBox ? "Fijar la ficha en la caja" :
            GameState.Reached(PersistentId) ? "Marcar estante " + Stamps[slot] : "Retirar ficha " + Stamps[slot];

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (!GameState.Reached(Mission) || GameState.Reached(Sealed)) return Availability.Hidden;
            if (witnessBox) return GameState.Reached(Marked) ? Availability.Ready : Availability.Hidden;
            if (!GameState.Reached(PersistentId)) return Availability.Ready;
            return Selected >= 0 && !GameState.Reached(Marked) ? Availability.Ready : Availability.Hidden;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) != Availability.Ready) return null;
            if (witnessBox)
            {
                Notebook.Record(evidence, "Caja de testigos de Lira · biblioteca de Valdara");
                GameState.SetFlag(Sealed);
                GameAudio.PlayAt(SoundKeys.BellAnswer, transform.position);
                Messages.Show("Registro de refugios guardado en el cuaderno.");
            }
            else if (GameState.TryConsume(PersistentId))
            {
                GameAudio.Play(SoundKeys.NotebookPage);
                Messages.Show(AllCards ? "Tres fichas reunidas. Compáralas con la cinta en la mesa." :
                                         "Separaste la ficha " + Stamps[slot] + " para la mesa.");
            }
            else if (slot != Selected)
                Messages.Show("La signatura del tirador no coincide con la ficha que elegiste.");
            else if (slot != Shelter)
                Messages.Show("Este envío no comparte el sello de la cinta. Puedes elegir otra ficha en la mesa.");
            else
            {
                GameState.SetFlag(Marked);
                GameAudio.PlayAt(SoundKeys.NotebookOpen, transform.position);
                Messages.Show("El hilo quedó en el tirador. Fija la ficha en la caja de testigos.");
            }
            return null;
        }
    }
}
