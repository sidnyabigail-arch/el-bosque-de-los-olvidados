using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;
using static ElBosque.Regions.Archive.ArchiveExpedition;

namespace ElBosque.Regions.Archive
{
    public enum ArchiveAction
    {
        ReturnMark,
        ShortcutLatch,
        MarketMouth,
        TerraceMouth,
        ShelterDoor,
        Records,
        Family,
        RibbonMount,
        Escort,
        Give,
        Tie,
        Emulsion,
        PowerCut,
        Photo,
        OldEvacuation,
        OldRepair,
        OldFarewell,
        Order,
        RepairTool,
        ProtectedRecord,
        Slide,
        Filter,
        Finalize,
        AtHome, Loft, Cabin, Neighbour, RememberBrumo, RememberMora, ShelterFeed, MarketBoard
    }

    public sealed class ArchiveStation : PersistentInteractable
    {
        [SerializeField]
        ArchiveExpedition expedition;
        [SerializeField]
        ArchiveAction action;
        [SerializeField]
        string caption;
        [SerializeField] Transform witness;

        void LateUpdate()
        {
            if (witness) transform.SetPositionAndRotation(witness.position, witness.rotation);
        }
        [SerializeField]
        int index;
        public const string FeedId = "subbosque.derivacion_refugio";
        public const string BoardId = "subbosque.tablero_orientacion";
        public void ConfigureMarketBoard(ArchiveExpedition owner)
        {
            expedition = owner;
            action = ArchiveAction.MarketBoard;
            caption = "Consultar el plano del mercado";
            SetRuntimeId(BoardId);
            SetRuntimePriority(2);
        }
        public void ConfigureShelterFeed(ArchiveExpedition owner)
        {
            expedition = owner;
            action = ArchiveAction.ShelterFeed;
            caption = "Girar la derivación hacia la puerta";
            SetRuntimeId(FeedId);
            SetRuntimePriority(4);
        }
        public override string Prompt => action == ArchiveAction.ShelterDoor
                                             ? Has(FeedRestored) ? "Sostener el cerrojo mientras Elio empuja" : "Comparar las fibras del cerrojo con la cinta"
                                         : action == ArchiveAction.Escort ? expedition.EscortPrompt
                                         : action == ArchiveAction.ReturnMark && Has(ReturnMarked)
                                             ? "Consultar el plano del mercado"
                                             : caption;
        public override float HoldSeconds =>
            (action == ArchiveAction.ShelterDoor && Has(FeedRestored)) || action == ArchiveAction.RepairTool ? .7f : 0;

        public static bool Visible(ArchiveAction a, int i)
        {
            if (a == ArchiveAction.RememberBrumo)
                return Has("subbosque.familia_alojada") && !Has(BrumoRecall);
            if (a == ArchiveAction.RememberMora)
                return Has(BrumoRecall) && !Has(MoraRecall);
            if (a is ArchiveAction.AtHome or ArchiveAction.Loft or ArchiveAction.Cabin)
                return Has(Rescued);
            if (!Has(Started))
                return false;
            return a switch { ArchiveAction.ReturnMark or ArchiveAction.MarketBoard => true,
                              ArchiveAction.ShortcutLatch => Has(ReturnMarked) && !Has(ShortcutOpen),
                              ArchiveAction.MarketMouth or ArchiveAction.TerraceMouth => Has(ShortcutOpen),
                              ArchiveAction.ShelterDoor => BothCrossings && !Has(ArchiveExpedition.Door),
                              ArchiveAction.ShelterFeed => BothCrossings && Has(LatchRead) && !Has(FeedRestored) && !Has(ArchiveExpedition.Door),
                              ArchiveAction.Neighbour => Has(ArchiveExpedition.Door) && !Has(Rescued),
                              ArchiveAction.Records or ArchiveAction.Family => Has(ArchiveExpedition.Door) && !Has(Ribbon),
                              ArchiveAction.RibbonMount => Has(Food) && Has(NewWitness) && !Has(Ribbon),
                              ArchiveAction.Escort => Has(Ribbon) && !Has(FamilyAtWell),
                              ArchiveAction.Give or ArchiveAction.Tie => Has(FamilyAtWell) && !Has(Rescued),
                              ArchiveAction.Emulsion => Has(Rescued) && !Has(Emulsion) && !Has(Cut),
                              ArchiveAction.PowerCut => Has(Emulsion) && !Has(Cut),
                              ArchiveAction.Photo => Has(Cut),
                              ArchiveAction.OldEvacuation or ArchiveAction.OldRepair or ArchiveAction.OldFarewell =>
                                  Has(Photo),
                              ArchiveAction.Order => AllPlates,
                              ArchiveAction.RepairTool => Has(Order) && !Has(Tool),
                              ArchiveAction.ProtectedRecord => Has(Tool),
                              ArchiveAction.Slide => Has(Nara) && !Has(Inserted(i)),
                              ArchiveAction.Filter => AllSlides,
                              ArchiveAction.Finalize => Has(Read) && !Has(Authority),
                              _ => false };
        }
        public static string Locked(ArchiveAction a, int i)
        {
            if (a == ArchiveAction.ShelterDoor && (!RibbonProof || !Evidence("envio_refugio")))
                return "El soporte conserva fibras violetas. Compara la cinta y el registro de los envíos del molino.";
            if (a == ArchiveAction.ShelterDoor && Has(LatchRead) && !Has(FeedRestored))
                return "Sigue el tubo violeta hasta la llave de paso junto a las entregas.";
            if (a == ArchiveAction.Photo && (!Evidence("foto_alma_nara") || !Has(CeremonyStation.Registered)))
                return "Lira guarda el registro de la ceremonia. Compáralo también con la fotografía exterior de Alma y " +
                       "Nara.";
            if (a == ArchiveAction.Slide && (!Has(Testimonies[i]) || !Evidence(Testimonies[i])))
                return "El atril espera un testimonio ya verificado en la región.";
            return null;
        }
        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (!Visible(action, index) || expedition.Crossing || (witness && !witness.gameObject.activeInHierarchy))
                return Availability.Hidden;
            if ((action is ArchiveAction.ReturnMark or ArchiveAction.MarketBoard) && SubbosquePlanoVista.Abierta)
                return Availability.Hidden;
            blockedReason = Locked(action, index);
            return blockedReason == null ? Availability.Ready : Availability.Blocked;
        }
        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) != Availability.Ready)
                return null;
            switch (action)
            {
            case ArchiveAction.MarketBoard:
                SubbosquePlanoVista.Abrir(interactor, SubbosquePlano.Mercado);
                break;
            case ArchiveAction.ReturnMark:
                if (!Has(ReturnMarked))
                {
                    Notebook.NotePlace("El pozo y el mercado", "Una placa repite el signo de la plaza. La luz del mercado " +
                                                               "señala la entrada del atajo hacia el refugio.");
                    expedition.Mark(ReturnMarked, "Has fijado el regreso al pozo. La luz del mercado marca el otro umbral.");
                }
                SubbosquePlanoVista.Abrir(interactor);
                break;
            case ArchiveAction.ShortcutLatch:
                expedition.Mark(ShortcutOpen,
                                "Las dos señales se encienden a la vez. Puedes comprobar hacia dónde abre cada umbral.");
                break;
            case ArchiveAction.MarketMouth:
                expedition.Cross(false);
                break;
            case ArchiveAction.TerraceMouth:
                expedition.Cross(true);
                break;
            case ArchiveAction.ShelterDoor:
                expedition.WorkShelterLatch();
                break;
            case ArchiveAction.ShelterFeed:
                expedition.RestoreShelterFeed();
                break;
            case ArchiveAction.Family:
                expedition.TellFamily();
                break;
            case ArchiveAction.RibbonMount:
                expedition.Mark(
                    Ribbon,
                    "La cinta queda en el soporte. Pip y Elio salen contigo. Si te separas, te esperarán en la pasarela.");
                break;
            case ArchiveAction.Escort:
                expedition.ToggleWait();
                break;
            case ArchiveAction.Give:
                expedition.EndRescue(true);
                break;
            case ArchiveAction.Tie:
                expedition.EndRescue(false);
                break;
            case ArchiveAction.PowerCut:
                expedition.Mark(
                    Cut, "La emulsión deja de latir. El borde separa las capas y deja visible su orden de actualización.");
                break;
            case ArchiveAction.RepairTool:
                expedition.Mark(Tool,
                                "Has reunido las dos mitades. El resorte mantiene abierto el canal protegido de Nara.");
                break;
            case ArchiveAction.ProtectedRecord:
                expedition.NaraRecording();
                break;
            case ArchiveAction.Slide:
                expedition.Mark(Inserted(index),
                                "La ranura reconoce el testimonio y lo enfrenta con el original del lector.");
                break;
            case ArchiveAction.Finalize:
                expedition.SealMandate(transform);
                break;
            case ArchiveAction.Loft:
            case ArchiveAction.Cabin:
                expedition.ChangeFloor(action == ArchiveAction.Loft);
                break;
            case ArchiveAction.Neighbour:
                expedition.HearNeighbour();
                break;
            case ArchiveAction.RememberBrumo:
            case ArchiveAction.RememberMora:
                expedition.Remember(action);
                break;
            case ArchiveAction.AtHome:
                expedition.SpeakAtHome();
                break;
            }
            return null;
        }
    }
}
