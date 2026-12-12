using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;
using static ElBosque.Mission.GardenFawnInvestigation;

namespace ElBosque.Mission
{
    public sealed class GardenFawnStation : PersistentInteractable
    {
        public enum Kind { Rim, Stone, Recorder, Cupboard }
        [SerializeField] Kind kind;
        [SerializeField] GardenFawnInvestigation encounter;
        static bool Has(string key) => GameState.Reached(key);

        public override string Prompt
        {
            get
            {
                switch (kind)
                {
                    case Kind.Stone: return "Recoger el guijarro azul";
                    case Kind.Cupboard: return "Sacar la bandeja del armario";
                    case Kind.Recorder:
                        if (HasProofs && !Has(Classified)) return "Anotar qué es la cervatilla";
                        return Has(Recorded) ? "Reproducir y comparar la espera" : "Grabar una vuelta en el cilindro";
                    default:
                        if (!Has(Watched)) return "Observar una espera completa";
                        if (Has(TookStone) && !Has(Ignored))
                            return Has(Placed) ? "Observar con el guijarro presente" : "Dejar el guijarro en la concha";
                        return !Has(Asked) ? "Preguntar por el color de mi bufanda" : "Volver a observar la espera";
                }
            }
        }

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (!Available || kind == Kind.Stone && Has(TookStone) || kind == Kind.Cupboard && Has(Drawer))
                return Availability.Hidden;
            // El cartel de interacción tapa el brocal durante la comparación.
            // La observación sigue siendo libre: alejarse la interrumpe.
            if ((kind == Kind.Rim || kind == Kind.Recorder) &&
                (encounter.Busy || Has(GardenGuardian.Change))) return Availability.Hidden;
            return Availability.Ready;
        }
        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) != Availability.Ready) return null;
            interactor.Motor.FaceTowards(InteractionPoint - interactor.transform.position);
            switch (kind)
            {
                case Kind.Stone:
                    encounter.PickUpStone();
                    Messages.Show("Guardé el guijarro azul. Cabe en la concha junto al agua.");
                    break;
                case Kind.Cupboard:
                    GameState.SetFlag(Drawer);
                    Messages.Show("La bandeja sale entre cuatro apoyos de porcelana. Hay un registro familiar.");
                    break;
                case Kind.Recorder:
                    if (HasProofs && !Has(Classified)) encounter.Classify();
                    else encounter.Begin(Has(Recorded) ? Action.Replay : Action.Record);
                    break;
                case Kind.Rim:
                    if (!Has(Watched)) encounter.Begin(Action.Observe);
                    else if (Has(TookStone) && !Has(Ignored))
                        encounter.Begin(Action.WithStone);
                    else encounter.Begin(Has(Asked) ? Action.Observe : Action.Ask);
                    break;
            }
            encounter.RefreshGuide();
            return null;
        }
    }
}
