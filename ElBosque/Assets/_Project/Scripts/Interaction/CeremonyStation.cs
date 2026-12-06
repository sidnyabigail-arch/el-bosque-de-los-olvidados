using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Interaction
{
    public sealed class CeremonyStation : PersistentInteractable
    {
        public const string Invited = "memoria_compartida";
        public const string Prepared = "ceremonia_preparada";
        public const string RibbonNote = "ceremonia_nota_cinta";
        public const string HouseNote = "ceremonia_nota_casa";
        public const string Touched = "ceremonia_soporte_tocado";
        public const string Registered = "protagonista_registrado";
        public const string SharedNetwork = "red_arraigos_compartidos";
        public const string NoteId = "valdara.registro.nota";
        public const string SupportId = "valdara.registro.soporte";
        public const string BellId = "valdara.registro.campanilla";
        public static bool HasNote => GameState.HasFlag(RibbonNote) || GameState.HasFlag(HouseNote);

        public enum Step { Note, Support, Bell }
        [SerializeField] Step step;
        [SerializeField] DialogueRunner runner;
        [SerializeField] DialogueAsset dialogue;
        [SerializeField] CeremonyBinding binding;

        public override string Prompt => step == Step.Note ? "Dejar una anotación en el atril" :
            step == Step.Bell ? "Preparar el toque de registro" :
            GameState.HasFlag(Registered) ? "Escuchar el vínculo del cuaderno" : "Apoyar la pata en el soporte";

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (!GameState.HasFlag(Invited) || runner.IsRunning) return Availability.Hidden;
            if (GameState.HasFlag(Registered)) return step == Step.Support ? Availability.Ready : Availability.Hidden;
            if (!GameState.HasFlag(Prepared)) return Availability.Hidden;
            bool ready = step == Step.Note ? !HasNote :
                         step == Step.Support ? HasNote && !GameState.HasFlag(Touched) : GameState.HasFlag(Touched);
            return ready ? Availability.Ready : Availability.Hidden;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) != Availability.Ready) return null;
            interactor.Motor.FaceTowards(InteractionPoint - interactor.Motor.transform.position);
            if (step == Step.Support)
            {
                if (GameState.HasFlag(Registered))
                {
                    binding.SoundLink();
                    Messages.Show("El cuaderno y la caja responden al mismo toque.");
                }
                else
                {
                    GameState.SetFlag(Touched);
                    GameAudio.PlayAt(SoundKeys.Place, InteractionPoint);
                    binding.LightLink();
                    Messages.Show("La huella encaja. La campanilla del atril espera tu decisión.");
                }
            }
            else runner.Begin(dialogue, step == Step.Note ? "Tú" : "Lira");
            return null;
        }

        public static bool TryGuide(bool inLibrary, out string text, out string target)
        {
            text = target = null;
            if (!GameState.HasFlag(Invited)) return false;
            if (GameState.HasFlag(Registered))
                text = "Tu anotación está a salvo. Puedes consultarla en el cuaderno del atril.";
            else if (!inLibrary)
            {
                text = "Reúnete con Lira y Brumo en la biblioteca del árbol.";
                target = "valdara.biblioteca.entrada";
            }
            else if (!GameState.HasFlag(Prepared))
            {
                text = "Habla con Lira en la biblioteca. Puedes preguntarle por el registro.";
                target = "Lira_DosCopias";
            }
            else if (!HasNote)
            {
                text = "Deja una observación tuya en el cuaderno del atril, junto a la campanilla.";
                target = NoteId;
            }
            else if (!GameState.HasFlag(Touched))
            {
                text = "Apoya la pata en el soporte bajo la caja de testigos, en el archivo de cajones.";
                target = SupportId;
            }
            else
            {
                text = "Cuando quieras registrarte, vuelve a la campanilla del atril.";
                target = BellId;
            }
            return true;
        }
    }
}
