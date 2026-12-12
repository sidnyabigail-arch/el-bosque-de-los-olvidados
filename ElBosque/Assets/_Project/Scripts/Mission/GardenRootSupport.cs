using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Las raíces se pueden apartar y los relieves leer en cualquier orden.</summary>
    public sealed class GardenRootSupport : PersistentInteractable
    {
        public enum Sign { Corola, Gotas, Atardecer }
        public const string Complete = "jardin_tres_soportes_examinados";
        public const string Conduit = "jardin_conducto_del_soporte_visto";
        public const string ConduitFilm = "jardin.corto.entrada_de_cristal";
        public const string Reported = "jardin_soportes_compartidos";
        const string Corola = "jardin.ciclo.corola", Gotas = "jardin.ciclo.gotas", Sol = "jardin.ciclo.sol";
        const float TravelSeconds = .78f;

        [SerializeField] Sign symbol;
        [SerializeField] SkinnedMeshRenderer strands;
        [SerializeField] GameObject carving;
        GardenGuardian guardian;
        string parted;
        float opening;

        static string Id(Sign sign) => sign switch { Sign.Corola => Corola, Sign.Gotas => Gotas, _ => Sol };
        // Si se abrió otra estela primero, la aguja espera a que se lea esa piedra.
        public static string GuideTarget
        {
            get
            {
                if (GameState.HasFlag(Corola + ".abierto") && !GameState.HasFlag(Corola)) return Corola;
                if (GameState.HasFlag(Gotas + ".abierto") && !GameState.HasFlag(Gotas)) return Gotas;
                if (GameState.HasFlag(Sol + ".abierto") && !GameState.HasFlag(Sol)) return Sol;
                return !GameState.HasFlag(Corola) ? Corola : !GameState.HasFlag(Gotas) ? Gotas : Sol;
            }
        }
        public static string GuideText
        {
            get
            {
                if ((GameState.HasFlag(Corola + ".abierto") && !GameState.HasFlag(Corola)) ||
                    (GameState.HasFlag(Gotas + ".abierto") && !GameState.HasFlag(Gotas)) ||
                    (GameState.HasFlag(Sol + ".abierto") && !GameState.HasFlag(Sol)))
                    return "Examina el relieve que dejaron a la vista las raíces.";
                if (GuideTarget == Corola)
                    return "Sigue las flores alrededor de la fuente. Sube las escaleras y aparta las raíces de las estelas.";
                return GuideTarget == Gotas ? "En la terraza, examina la estela oriental junto a la cierva." :
                    "Busca la estela del fondo de la terraza, bajo las ramas.";
            }
        }
        public static string Station(Sign sign) => Id(sign);
        string Title => symbol switch { Sign.Corola => "la corola", Sign.Gotas => "las tres gotas", _ => "el sol poniente" };
        string Note => symbol switch
        {
            Sign.Corola => "Una flor abierta. Sus cinco pétalos tienen el mismo dibujo que las flores que se abren en el paseo.",
            Sign.Gotas => "Tres gotas, como los tres saltos que vi en la fuente. Las raíces de esta piedra van hacia el agua.",
            _ => "El disco del sol toca una línea. El Jardín vuelve a esta luz mientras las tres piedras sujetan el recuerdo."
        };

        void Awake()
        {
            parted = PersistentId + ".abierto";
            guardian = FindAnyObjectByType<GardenGuardian>();
        }
        void Start() { opening = GameState.HasFlag(parted) ? 1f : 0f; Draw(); }
        void Update()
        {
            float target = GameState.HasFlag(parted) ? 1f : 0f;
            if (opening == target) return;
            opening = Mathf.MoveTowards(opening, target, Time.deltaTime / TravelSeconds);
            Draw();
        }
        void Draw()
        {
            strands.SetBlendShapeWeight(0, 100f * Mathf.SmoothStep(0, 1, opening));
            carving.SetActive(opening >= .42f);
        }

        public override float HoldSeconds => GameState.HasFlag(parted) ? 0f : .48f;
        public override string Prompt => !GameState.HasFlag(parted) ? "Apartar las raíces" :
            GameState.HasFlag(PersistentId) ? "Volver a mirar " + Title : "Examinar " + Title;

        public override Availability GetAvailability(Interactor interactor, out string reason)
        {
            reason = null;
            if ((guardian && guardian.InEncounter) || !GameState.HasFlag(GardenFountainLoop.Confirmed) ||
                !GameState.HasFlag(GardenPassage.Started))
                return Availability.Hidden;
            if (GameState.HasFlag(parted) && opening < .95f)
            {
                reason = "Las raíces se están apartando.";
                return Availability.Blocked;
            }
            return Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) != Availability.Ready) return null;
            interactor.Motor.FaceTowards(transform.position - interactor.transform.position);
            if (!GameState.HasFlag(parted))
            {
                GameState.SetFlag(parted);
                GameAudio.PlayAt(SoundKeys.CortezaRoots, InteractionPoint, 0f, .43f);
                Messages.Show("Las raíces ceden. Hay una talla en la piedra.");
            }
            else
            {
                if (!GameState.HasFlag(PersistentId))
                {
                    GameState.SetFlag(PersistentId);
                    Notebook.NotePlace(symbol == Sign.Atardecer ? "Estela del sol poniente" : "Estela de " + Title, Note);
                    GameAudio.PlayAt(SoundKeys.EvidenceNoted, InteractionPoint, 0f, .64f);
                }
                if (!GameState.HasFlag(Complete) && GameState.HasFlag(Corola) && GameState.HasFlag(Gotas) && GameState.HasFlag(Sol))
                {
                    GameState.SetFlag(Complete);
                    Notebook.NotePlace("Terraza de la Guardiana", "Las tres piedras sujetan la flor, el agua y la luz del atardecer. Mi tiza sigue en la losa. Se repite un recuerdo de este jardín.");
                    Messages.Show("Tres piedras sujetan lo que se repite. Desde la fuente se oye otra vez la misma voz.");
                }
                else if (symbol == Sign.Gotas && GameState.HasFlag(GardenFawnInvestigation.Classified))
                {
                    if (!GameState.HasFlag(Conduit))
                    {
                        GameState.SetFlag(Conduit);
                        var landing = GardenGreenhouse.ExteriorLanding;
                        if (landing)
                            GardenFountainLoop.ShowLandmark(gameObject, interactor.Motor, ConduitFilm, landing,
                                landing.forward * 4f + landing.right * 1.4f + Vector3.up * 2.4f,
                                -landing.forward + Vector3.up * 1.1f, "El conducto llega hasta esa puerta de cristal.");
                        Notebook.NotePlace("Conducto de la estela oriental", "El cilindro y la estela llevan el mismo signo. Las raíces siguen tensas. El conducto de luz continúa hasta el invernadero.");
                    }
                    Messages.Show("Las mismas tres gotas que en el cilindro. Las raíces siguen tensas y el conducto entra en el invernadero.");
                }
                else Messages.Show(Note);
            }
            Notebook.SetObjective(ValdaraGuide.Garden().Text);
            return null;
        }
    }
}
