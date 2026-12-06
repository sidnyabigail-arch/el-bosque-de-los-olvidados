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
                        if (!Has(Asked)) return "Preguntar por el color de mi bufanda";
                        if (Has(TookStone) && !Has(Placed)) return "Dejar el guijarro en la concha";
                        return Has(Placed) && !Has(Ignored) ? "Observar con el guijarro presente" : "Volver a observar la espera";
                }
            }
        }

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (!Available || kind == Kind.Stone && Has(TookStone) || kind == Kind.Cupboard && Has(Drawer))
                return Availability.Hidden;
            if (encounter.Busy && (kind == Kind.Rim || kind == Kind.Recorder))
            {
                blockedReason = "Quédate a mirar hasta que termine la vuelta.";
                return Availability.Blocked;
            }
            return Availability.Ready;
        }
        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) != Availability.Ready) return null;
            switch (kind)
            {
                case Kind.Stone:
                    GameState.SetFlag(TookStone);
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
                    else if (!Has(Asked)) encounter.Begin(Action.Ask);
                    else if (Has(TookStone) && !Has(Ignored))
                    {
                        GameState.SetFlag(Placed);
                        encounter.Begin(Action.WithStone);
                    }
                    else encounter.Begin(Action.Observe);
                    break;
            }
            encounter.RefreshGuide();
            return null;
        }
    }
}
