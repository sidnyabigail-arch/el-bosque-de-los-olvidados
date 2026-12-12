using System.Collections;
using System.Linq;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.Regions.Archive;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// El final de la campaña: la asamblea y la partida en Valdara (C12.01–C12.02), los claros, las tres fases del
    /// Conservador y el sello en el Corazón Blanco (C12.03–C13.05) y el epílogo en Valdara (E01–E03). La misma clase vive
    /// en las dos escenas; <see cref="inVillage"/> dice cuál.
    /// </summary>
    public sealed class HeartJourney : MonoBehaviour
    {
        // C11.06 → C12. El lector solo abre la asamblea; el consentimiento lo dan las comunidades.
        public const string ReaderReady = ArchiveExpedition.ReaderReady, LegacyReader = ArchiveExpedition.Authority;
        public const string Presented = "pacto.asamblea_presentada", Distributed = "pacto.autoridad_distribuida",
                            Prepared = "pacto.lista_de_partida", Departure = "corazon_partida_acordada";
        public const string ValdaraGate = "valdara.salida_hacia_corazon", HeartGate = "corazon.desde_valdara";
        // C12.03–C13.05
        public const string Met = "corazon.conservador_reconocido", First = "corazon.control_local_roto",
                            Postponed = "corazon.casa_pospuesta", Welcomed = "corazon.casa_bienvenida",
                            Window = "corazon.ventana_cotejada", Cups = "corazon.loza_cotejada",
                            Bell = "corazon.campanilla_falsa", House = "corazon.casa_contrastada",
                            Last = "corazon.orden_detenida", Restored = "pacto_restaurado";
        // C13.06 y epílogo
        public const string DawnSeen = "epilogo.amanecer", Hinge = "epilogo.cierre_reparado", Letter = "epilogo.carta_escrita",
                            Sent = "epilogo.carta_enviada", Visited = "epilogo.alma_en_la_casa",
                            Shared = "epilogo.mesa_compartida", Ended = "epilogo.paseo_libre";

        public static readonly string[] Speakers = { "Mora", "Brumo", "Lira", "Timo" };
        static readonly string[] Outcomes = {
            "El puesto de mapas sostiene el ancla de los caminos.",
            "La casa comunal queda como refugio provisional para quien aún no puede decidir.",
            "La biblioteca sostiene el ancla de los registros.",
            "Quien quiera salir puede tomar el camino exterior con Timo y volver cuando quiera."
        };
        public static readonly string[] Marks = { "testimonio_memoria", "testimonio_cambio", "testimonio_despedida" };
        public static readonly string[] Names = { "Memoria", "Cambio", "Despedida" };
        public const string Carrying = "pacto.testimonios_en_camino";
        public static string Delivered(int i) => "pacto.entregado." + Marks[i];
        static readonly int[] Hosts = { 2, 0, 3 };
        static readonly string[] Places = { "el farol de Lira, junto a la biblioteca", "el farol de Mora, en el puesto de mapas", "el farol de Timo, donde parte el camino exterior" };
        static int NextDelivery => System.Array.FindIndex(Marks, key => !Has("pacto.entregado." + key));
        readonly GameObject[] carriedWicks = new GameObject[3], installedWicks = new GameObject[3];

        void InstallDeliveryStations()
        {
            if (!inVillage || !assemblyGroup || !supportGlow || !cat) return;
            for (int i = 0; i < Marks.Length; i++)
            {
                var lantern = decidedMarks[Hosts[i]].transform;
                var point = new GameObject("Entrega de " + Names[i]);
                point.transform.SetParent(assemblyGroup.transform, false);
                point.AddComponent<HeartStation>().ConfigureDelivery(this, i, lantern);
                var wick = supportGlow.transform.Find("Testimonio de " + Names[i]);
                if (!wick) continue;
                carriedWicks[i] = Instantiate(wick.gameObject, cat.transform);
                carriedWicks[i].transform.localPosition = new Vector3((i - 1) * .095f, .55f, -.18f);
                carriedWicks[i].transform.localScale = Vector3.one * .62f;
                installedWicks[i] = Instantiate(wick.gameObject, lantern);
                installedWicks[i].transform.position = point.transform.position + Vector3.up * .12f;
            }
        }

        static readonly string[] Restores = {
            "Las personas pueden conservar sus nombres.",
            "Los lugares pueden cambiar con quienes los habitan.",
            "Nadie tiene que quedarse para sostener una frontera."
        };
        static readonly string[] Removes = {
            "rehacer a quien falta con lo que se recuerda de él",
            "devolver cada lugar a su copia guardada",
            "retener a quien quiere marcharse"
        };
        public static string Decision(int i) => "pacto.decide." + Speakers[i].ToLowerInvariant();
        public static string Clearing(int i) => "corazon.claro_seguro." + i;
        public static string Refuge(int i) => "corazon.refugio." + i;
        public static string Warning(int i) => "corazon.aviso." + i;
        public static string Kept(int i) => "corazon.soporte_estable." + i;
        public static string Principle(int i) => "corazon.permiso_devuelto." + i;
        static bool Has(string key) => GameState.Reached(key);
        public static bool ReaderDone => Has(ReaderReady) || Has(LegacyReader);
        public static bool AllDecided => Enumerable.Range(0, Speakers.Length).All(i => Has(Decision(i)));
        public static bool AllPrinciples => Enumerable.Range(0, 3).All(i => Has(Principle(i)));
        public static bool InStudy => Has(First) && !Has(House);

        [SerializeField] bool inVillage;
        [SerializeField] CatMotor cat;
        [SerializeField] CameraDirector director;
        [SerializeField] SaveSystem saves;
        [SerializeField] GameDatabase database;
        [SerializeField] DialogueRunner dialogue;
        [Header("Valdara")]
        [SerializeField] DialogueAsset assembly;
        [SerializeField] DialogueAsset[] speakerTalks;
        [SerializeField] DialogueAsset beforeDeparture, letterTalk, arrival, future;
        [SerializeField] GameObject assemblyGroup;
        [SerializeField] GameObject[] decidedMarks;
        [Tooltip("Lo que aparece cuando Mora marca la ruta y ya no se va: el poste al pie del arco norte.")]
        [SerializeField] GameObject[] routePieces;
        [SerializeField] GameObject supportGlow, archLantern, epilogueGroup, dawnFlight, traveller, letterOnTable;
        [SerializeField] GameObject hingeBroken, hingeFixed;
        [SerializeField] Transform alma, almaSeat;
        [Header("Corazón Blanco")]
        [SerializeField] DialogueAsset introduction, houseWelcome, renunciation;
        [SerializeField] EnsayoConservador defence;
        [SerializeField] HeartClearing[] clearings;
        [SerializeField] Transform falseHouse, houseDoor, arenaReturn;
        [SerializeField] GameObject naraNiche;
        [SerializeField] GameObject[] installedPrinciples;
        [SerializeField] Light[] dawnLights;

        VillageFlyover dawn;
        bool movingAlma, crossing;
        string pendingSave;
        int lastSignature = -1;

        public bool Crossing => crossing;
        public EnsayoConservador Defence => defence;
        public HeartClearing[] Clearings => clearings;
        public bool AlmaWalking => movingAlma;
        public const string NaraZone = "valdara.casa.nara";
        const string InNara = "epilogo.en_casa_nara", PathAlma = "epilogo.pasos_alma";
        NaraRoom nara;
        public bool Hugging => nara != null && nara.Embracing;
        public bool TableShot => nara != null && nara.Close;

        // Las estaciones de la visita ya están serializadas en Valdara. La sala se monta antes de la
        // primera actualización de cámara, también al cargar una partida guardada en plena visita.
        void Awake()
        {
            if (inVillage && epilogueGroup && Has(Restored))
            {
                nara = NaraRoom.Build(this);
                EastShelterRepair.Install(this, cat);
            }
        }

        void Start()
        {
            InstallDeliveryStations();
            if (dawnFlight) dawn = dawnFlight.GetComponent<VillageFlyover>();
            if (!inVillage)
            {
                CasasDeAlma.Cocina(falseHouse);
                if (defence)
                {
                    defence.Conservado = i => Has(Kept(i));
                    var supports = defence.Soportes;
                    for (int i = 0; i < supports.Length; i++)
                    {
                        int n = i;
                        supports[i].Restauracion += () => Connected(n);
                    }
                }
                if (InStudy && !Has(Postponed) && houseDoor && Vector3.Distance(cat.transform.position, houseDoor.position) > 16f)
                    MoveTo(houseDoor);
            }
            else if (nara != null) nara.Restore();
            else if (alma && almaSeat && Has(Visited)) alma.SetPositionAndRotation(almaSeat.position, almaSeat.rotation);
            Display();
        }

        void Update()
        {
            if (!string.IsNullOrEmpty(pendingSave) && !dialogue.IsRunning && !director.CinematicActive && !director.CombatActive &&
                !cat.IsLocked && !crossing)
            {
                saves.RequestSave(pendingSave);
                pendingSave = null;
            }
            int signature = Signature();
            if (signature != lastSignature)
            {
                // Una decisión que se tomó dentro de una conversación también se guarda y se ve.
                bool decided = lastSignature >= 0 && (signature & 0xF) != (lastSignature & 0xF);
                lastSignature = signature;
                Display();
                if (decided) Save("La asamblea · " + string.Join(", ", Speakers.Where((_, i) => Has(Decision(i)))) + " han decidido");
            }
            if (inVillage)
            {
                if (nara != null) nara.Tick();
                else WalkAlma();
                bool pendingDawn = Has(Restored) && !GameState.IsConsumed(DawnSeen);
                // El vuelo consume el evento al empezar. Deja que termine y devuelva la cámara antes de apagarlo.
                if (dawn)
                {
                    bool active = dawn.IsPlaying || (pendingDawn && !ElBosque.Vfx.Vfx.ReducedMotion);
                    if (dawnFlight.activeSelf != active) dawnFlight.SetActive(active);
                }
                if (pendingDawn && ElBosque.Vfx.Vfx.ReducedMotion && !crossing &&
                    director.IsCameraSafe && !director.CinematicActive && !dialogue.IsRunning)
                    StartCoroutine(StillDawn());
                return;
            }
            if (!defence || !defence.isActiveAndEnabled) return;
            if (!Has(First) && defence.Estado == EnsayoConservador.Fase.Defensa && !defence.FaseFinal &&
                defence.Restaurados >= defence.Soportes.Length)
            {
                defence.Salir();
                GameState.SetFlag(First);
                Messages.Show("Los tres testimonios alcanzan el núcleo. La arena se pliega como una página y detrás aparece una puerta.");
                StartCoroutine(Cross(houseDoor, "La casa que ofrece el archivo"));
            }
            if (Has(House) && !Has(Last) && defence.Estado == EnsayoConservador.Fase.Cedido)
            {
                defence.Salir();
                GameState.SetFlag(Last);
                Speak(renunciation, "Conservador");
                Save("El Conservador deja de resistir");
                Display();
            }
        }

        int Signature()
        {
            int s = 0, bit = 0;
            for (int i = 0; i < Speakers.Length; i++) if (Has(Decision(i))) s |= 1 << bit++; else bit++;
            foreach (string key in new[] { ReaderReady, LegacyReader, Presented, Distributed, Prepared, Departure, Met, First, Postponed,
                                           House, Last, Restored, DawnSeen, Hinge, Letter, Sent, Visited, Shared, Ended })
                if (Has(key)) s |= 1 << bit++; else bit++;
            for (int i = 0; i < 3; i++) if (Has(Principle(i)) || Has(Clearing(i))) s |= 1 << bit++; else bit++;
            if (Has(Carrying)) s |= 1 << bit;
            for (int i = 0; i < Marks.Length; i++) if (Has(Delivered(i))) s |= 1 << (bit + 1 + i);
            return s;
        }

        void Connected(int i)
        {
            if (Has(Kept(i))) return;
            GameState.SetFlag(Kept(i));
            Messages.Show(Names[i] + " alcanza el núcleo por su soporte. Ese soporte seguirá en pie si caes.");
        }

        void MoveTo(Transform t)
        {
            cat.Teleport(t.position, t.rotation);
            Physics.SyncTransforms();
        }

        IEnumerator Cross(Transform destination, string label)
        {
            if (crossing || !destination) yield break;
            crossing = true;
            try { yield return TravelArrival.Cross(cat, director, destination, this); }
            finally { crossing = false; }
            if (InStudy && !Has(Postponed) && !Has(Welcomed))
            {
                GameState.SetFlag(Welcomed);
                // C13.02: el croquis del prólogo sigue disponible aunque se haya saltado la apertura.
                var sketch = database ? database.FindEvidence("croquis_casa_alma") : null;
                if (sketch && !Notebook.Has(sketch)) Notebook.Record(sketch, "Cuaderno protegido · croquis del prólogo");
                Speak(houseWelcome, "Alma");
            }
            Save(label);
            Display();
        }

        /// <summary>C13.06 con movimiento reducido: sin vuelo, un fundido con los nombres que vuelven.</summary>
        IEnumerator StillDawn()
        {
            GameState.TryConsume(DawnSeen);
            crossing = true;
            cat.Lock(this);
            try
            {
                for (float t = 0; t < .6f; t += Time.unscaledDeltaTime) { director.OverlayFade = t / .6f; yield return null; }
                director.OverlayFade = 1;
                Messages.Show("Amanece sobre Valdara. Vuelven los nombres: la casa de Pip y Elio, el taller de Timo, " +
                              "la biblioteca de Lira, el puesto de mapas de Mora.");
                yield return new WaitForSecondsRealtime(2.4f);
                for (float t = 0; t < .8f; t += Time.unscaledDeltaTime) { director.OverlayFade = 1 - t / .8f; yield return null; }
            }
            finally
            {
                director.OverlayFade = 0;
                cat.Unlock(this);
                crossing = false;
            }
            Display();
        }

        void Speak(DialogueAsset words, string speaker)
        {
            if (words && !dialogue.IsRunning) dialogue.Begin(words, speaker);
        }

        void Save(string label) => pendingSave = label;

        void Display()
        {
            if (assemblyGroup) assemblyGroup.SetActive(ReaderDone && !Has(Departure));
            foreach (var piece in routePieces)
                if (piece) piece.SetActive(Has(Departure));
            for (int i = 0; i < decidedMarks.Length && i < Speakers.Length; i++)
                if (decidedMarks[i]) decidedMarks[i].SetActive(Has(Decision(i)) && !Has(Departure));
            for (int i = 0; i < Marks.Length; i++)
            {
                bool placed = Has(Delivered(i)) || Has(Distributed);
                if (carriedWicks[i]) carriedWicks[i].SetActive(Has(Carrying) && !placed);
                if (installedWicks[i]) installedWicks[i].SetActive(placed);
            }
            if (supportGlow) supportGlow.SetActive(Has(Distributed));
            if (archLantern) archLantern.SetActive(Has(Departure));
            if (epilogueGroup) epilogueGroup.SetActive(Has(Restored));
            if (traveller) traveller.SetActive(Has(Restored) && !Has(Sent));
            if (letterOnTable) letterOnTable.SetActive(Has(Restored) && !Has(Sent));
            if (hingeBroken) hingeBroken.SetActive(!Has(Hinge));
            if (hingeFixed) hingeFixed.SetActive(Has(Hinge));
            if (alma && !movingAlma) alma.gameObject.SetActive(Has(Visited) || (nara != null && nara.Entering));
            if (falseHouse) falseHouse.gameObject.SetActive(InStudy);
            if (naraNiche) naraNiche.SetActive(Has(Departure) && !Has(Restored));
            for (int i = 0; i < installedPrinciples.Length; i++)
                if (installedPrinciples[i]) installedPrinciples[i].SetActive(Has(Principle(i)));
            foreach (var lamp in dawnLights) if (lamp) lamp.enabled = Has(Restored);
            if (defence && !inVillage)
            {
                defence.gameObject.SetActive(Has(Departure) && !Has(Restored));
                ShowSupports();
            }
            string objective = inVillage ? VillageObjective() : HeartObjective();
            if (!string.IsNullOrEmpty(objective) && Notebook.Objective != objective) Notebook.SetObjective(objective);
        }

        /// <summary>
        /// Fuera del combate, los cristales de los nichos cuentan cómo va la campaña: enteros si nadie ha empezado el final o
        /// si el pacto está restaurado; si no, solo los que ya quedaron estables.
        /// </summary>
        void ShowSupports()
        {
            if (defence.Estado != EnsayoConservador.Fase.Fuera) return;
            var supports = defence.Soportes;
            for (int i = 0; i < supports.Length; i++)
                if (!Has(Departure) || Has(Restored) || Has(Kept(i))) supports[i].ConservarRestaurado(false);
                else supports[i].Reiniciar(false);
        }

        /// <summary>
        /// El objetivo del final y la estación que lo resuelve, para la guía de Valdara (HUD y cuaderno). Antes del lector del
        /// Subbosque devuelve false y manda la guía de siempre.
        /// </summary>
        public static bool TryGuide(out string text, out string target)
        {
            text = VillageObjective();
            target = null;
            if (text == null) return false;
            const string V = "valdara.final.";
            if (Has(Restored))
                target = Has(Ended) ? EastShelterRepair.Target : Has(Sent) && !Has(InNara) ? V + "visit.0"
                       : Has(Shared) ? V + "home.0" : Has(Visited) ? V + "table.0" : Has(Sent) ? V + "visit.0"
                       : Has(Letter) ? V + "messenger.0" : Has(Hinge) ? V + "letter.0" : V + "hinge.0";
            else if (Has(Departure)) target = ValdaraGate;
            else if (Has(Prepared)) target = V + "depart.0";
            else if (Has(Distributed)) target = V + "leave.0";
            else if (Has(Carrying) && NextDelivery >= 0) target = V + "deliver." + NextDelivery;
            else if (Has(Presented))
                target = AllDecided ? V + "witness.0" : V + "speaker." + Enumerable.Range(0, Speakers.Length).First(i => !Has(Decision(i)));
            else target = V + "assembly.0";
            return true;
        }

        static string VillageObjective()
        {
            if (!ReaderDone) return null;
            if (Has(Restored))
                return Has(Ended)   ? EastShelterRepair.Guide ?? "Los caminos siguen abiertos. ¿A dónde quiero ir hoy?"
                     : Has(Visited) && !Has(InNara) ? "Alma espera en casa de Nara. Puedo volver por la puerta."
                     : Has(Shared)  ? "Alma quiere decirme algo antes de volver a su casa."
                     : Has(Visited) ? "Alma ha llegado. ¿La acompaño hasta la mesa de Nara?"
                     : Has(Sent)    ? "Han pasado unos días. Alguien llama a la puerta de Nara."
                     : Has(Letter)  ? "¿Quién puede llevar mi carta por los caminos abiertos?"
                     : Has(Hinge)   ? "La carta para Alma sigue a medias en la mesa de la cabaña."
                                    : "Semanas después. El cierre de la cabaña que me prestó Brumo todavía cruje.";
            if (Has(Departure)) return "El arco del norte está abierto. Puedo ir al Corazón Blanco o terminar antes lo pendiente.";
            if (Has(Prepared)) return "Mora puede marcar en su mapa la ruta al Corazón Blanco.";
            if (Has(Distributed)) return "La aldea sostiene sus anclas. Nara espera junto al soporte de la plaza.";
            if (Has(Presented))
            {
                if (Has(Carrying))
                {
                    int next = NextDelivery;
                    return next < 0 ? "Los tres puestos responden. Vuelve al soporte de la plaza junto a Nara."
                        : "Lleva " + Names[next] + " a " + Places[next] + ".";
                }
                if (AllDecided) return "Recoge los tres testimonios en el soporte de la plaza para llevarlos a sus puestos.";
                var pending = Speakers.Where((_, i) => !Has(Decision(i)));
                return "¿Qué decide cada portavoz? Falta escuchar a " + string.Join(", ", pending) + ".";
            }
            return "La asamblea espera en la plaza. Mora guarda sitio en su puesto de mapas.";
        }

        static string HeartObjective()
        {
            if (!Has(Departure)) return null;
            return Has(Restored) ? "El pacto está restaurado. El sendero del sur vuelve a Valdara."
                 : Has(Last)     ? "¿Qué permiso devuelve cada testimonio al sello?"
                 : Has(House)    ? "Los tres soportes siguen en pie. Queda el sello del Conservador."
                 : Has(First)    ? (Has(Postponed) ? "La casa del archivo sigue esperando detrás del anillo."
                                                   : "¿Es esta la casa que dibujé antes de partir?")
                 : Has(Clearing(0)) && Has(Clearing(1))
                     ? (Has(Met) ? "¿Cómo llegan los tres testimonios al núcleo a través de la arena?"
                                 : "El círculo de raíces espera al final de la subida.")
                 : "¿Quién pide ayuda en los claros de la subida?";
        }

        public string Verb(HeartAction action, int i)
        {
            switch (action)
            {
                case HeartAction.Assembly: return "Presentar las pruebas a la asamblea";
                case HeartAction.Speaker: return "Escuchar a " + Speakers[i];
                case HeartAction.Witness: return Has(Carrying) ? "Escuchar con Nara la respuesta de los tres puestos" : "Recoger los tres testimonios";
                case HeartAction.Deliver: return "Encender con " + Names[i] + " el farol de " + Speakers[Hosts[i]];
                case HeartAction.Leave: return "Hablar con Nara antes de partir";
                case HeartAction.Depart: return "Pedir a Mora la ruta al Corazón Blanco";
                case HeartAction.Refuge: return clearings[i].RefugeAid ? clearings[i].RefugeAid.DoorPrompt : "Escuchar junto a la puerta";
                case HeartAction.Defences: return "Mirar las marcas del suelo";
                case HeartAction.Encounter: return "Cruzar el claro hacia el conducto";
                case HeartAction.MeetKeeper:
                    return !Has(Met) ? "Acercarse al círculo de raíces"
                         : InStudy  ? "Volver a la casa del archivo"
                         : Has(House) ? "Volver al sello del Conservador" : "Entrar en el anillo";
                case HeartAction.KitchenWindow: return "Cotejar la ventana con el croquis";
                case HeartAction.KitchenCups: return "Mirar las grapas de las dos tazas";
                case HeartAction.FalseBell: return "Escuchar la campanilla de la mesa";
                case HeartAction.LeaveHouse: return "Salir al borde del anillo";
                case HeartAction.Principle: return "Colocar " + Names[i] + " en el sello";
                case HeartAction.LastSeal: return "Mirar el sello del árbol";
                case HeartAction.Hinge: return "Arreglar el cierre de la cabaña";
                case HeartAction.Letter: return "Terminar la carta para Alma";
                case HeartAction.Messenger: return "Dar la carta a Timo";
                case HeartAction.Visit: return nara != null && nara.Inside ? "Volver a la aldea"
                    : Has(Visited) ? "Entrar en casa de Nara" : "Abrir la puerta";
                case HeartAction.Table: return "Sentarse a la mesa con Alma y Nara";
                case HeartAction.Retreat: return "Salir del anillo";
                default: return "Acompañar a Alma hasta el camino";
            }
        }

        public Availability Check(HeartAction action, int i, out string reason)
        {
            reason = null;
            // La salida voluntaria del anillo vale en pleno combate (CanInspect es falso mientras dura).
            if (action == HeartAction.Retreat)
                return !crossing && !dialogue.IsRunning && defence && defence.Estado != EnsayoConservador.Fase.Fuera &&
                       defence.Estado != EnsayoConservador.Fase.Cedido && defence.Estado != EnsayoConservador.Fase.Caida
                    ? Availability.Ready : Availability.Hidden;
            if (crossing || !director.CanInspect || dialogue.IsRunning) return Availability.Hidden;
            switch (action)
            {
                case HeartAction.Assembly:
                    if (!ReaderDone || Has(Presented)) return Availability.Hidden;
                    break;
                case HeartAction.Speaker:
                    if (!Has(Presented) || Has(Decision(i))) return Availability.Hidden;
                    break;
                case HeartAction.Witness:
                    if (!Has(Presented) || Has(Distributed)) return Availability.Hidden;
                    if (Has(Carrying) && NextDelivery >= 0) return Availability.Hidden;
                    if (!AllDecided)
                        reason = "Cada portavoz decide primero. Falta escuchar a " +
                                 string.Join(", ", Speakers.Where((_, k) => !Has(Decision(k)))) + ".";
                    break;
                case HeartAction.Deliver:
                    if (!Has(Carrying) || !Has(Decision(Hosts[i])) || Has(Distributed) || Has(Delivered(i))) return Availability.Hidden;
                    break;
                case HeartAction.Leave:
                    if (!Has(Distributed) || Has(Prepared)) return Availability.Hidden;
                    break;
                case HeartAction.Depart:
                    if (!Has(Prepared) || Has(Departure)) return Availability.Hidden;
                    break;
                case HeartAction.Refuge:
                    if (!Has(Departure) || Has(Refuge(i)) || clearings[i].Active) return Availability.Hidden;
                    break;
                case HeartAction.Defences:
                case HeartAction.Encounter:
                    if (!Has(Departure) || Has(Clearing(i)) || (clearings.Length > i && clearings[i].Active))
                        return Availability.Hidden;
                    if (action == HeartAction.Defences && Has(Warning(i))) return Availability.Hidden;
                    break;
                case HeartAction.MeetKeeper:
                    if (!Has(Departure) || Has(Last) || (defence && defence.Estado != EnsayoConservador.Fase.Fuera))
                        return Availability.Hidden;
                    if (InStudy && !Has(Postponed)) return Availability.Hidden;
                    if (!Has(Clearing(0)) || !Has(Clearing(1)))
                        reason = "Las raíces de los claros todavía cortan la subida.";
                    break;
                case HeartAction.KitchenWindow:
                case HeartAction.KitchenCups:
                case HeartAction.FalseBell:
                case HeartAction.LeaveHouse:
                    if (!InStudy || Has(Postponed)) return Availability.Hidden;
                    break;
                case HeartAction.Principle:
                    if (!Has(Last) || Has(Restored) || Has(Principle(i))) return Availability.Hidden;
                    if (!Has(Marks[i])) reason = "Este engaste espera el testimonio original de " + Names[i] + ".";
                    break;
                case HeartAction.LastSeal:
                    if (!Has(Last) || Has(Restored)) return Availability.Hidden;
                    break;
                case HeartAction.Hinge:
                    if (!Has(Restored) || Has(Hinge)) return Availability.Hidden;
                    break;
                case HeartAction.Letter:
                    if (!Has(Restored) || Has(Letter)) return Availability.Hidden;
                    break;
                case HeartAction.Messenger:
                    if (!Has(Restored) || Has(Sent)) return Availability.Hidden;
                    if (!Has(Letter)) reason = "La carta sigue a medias en la mesa de la cabaña.";
                    break;
                case HeartAction.Visit:
                    if (!Has(Sent) || (nara == null && Has(Visited))) return Availability.Hidden;
                    break;
                case HeartAction.Table:
                    if (!Has(Visited) || Has(Shared) || (nara != null && !nara.Inside)) return Availability.Hidden;
                    if (movingAlma) reason = "Alma todavía está entrando. Camina con ella hasta la mesa.";
                    break;
                case HeartAction.Home:
                    if (!Has(Shared) || Has(Ended) || (nara != null && !nara.Inside)) return Availability.Hidden;
                    break;
            }
            return reason == null ? Availability.Ready : Availability.Blocked;
        }

        public void Use(HeartAction action, int i)
        {
            switch (action)
            {
                case HeartAction.Assembly:
                    GameState.SetFlag(Presented);
                    Speak(assembly, "Nara");
                    Save("La asamblea en la plaza");
                    break;
                case HeartAction.Speaker:
                    Speak(speakerTalks[i], Speakers[i]);
                    break;
                case HeartAction.Deliver:
                    GameState.SetFlag(Delivered(i));
                    GameAudio.PlayAt(SoundKeys.BellAnswer, decidedMarks[Hosts[i]].transform.position);
                    Messages.Show(i == 2 ? "Timo enciende la señal. Quien salga podrá encontrar el camino de vuelta."
                        : Speakers[Hosts[i]] + " recibe " + Names[i] + ". Su farol responde desde el puesto.");
                    Save(Names[i] + " en el farol de " + Speakers[Hosts[i]]);
                    break;
                case HeartAction.Witness:
                    if (!Has(Carrying))
                    {
                        GameState.SetFlag(Carrying);
                        Messages.Show("Lira recibe Memoria. Mora espera Cambio. Timo llevará Despedida como luz de regreso.");
                        Save("Los testimonios salen de la plaza");
                        break;
                    }
                    GameState.SetFlag(Distributed);
                    Notebook.NotePlace("El soporte de la plaza", string.Join(" ", Outcomes) +
                        " Memoria, Cambio y Despedida sostienen ahora lo que aceptaron sostener: Nara ya no lo hace sola.");
                    GameAudio.PlayAt(SoundKeys.BellAnswer, cat.transform.position);
                    Messages.Show("Los tres testimonios laten en el soporte. Responden el puesto de mapas y la biblioteca; " +
                                  "la casa comunal queda como refugio y el camino exterior, abierto.");
                    Save("La aldea reparte el sostén");
                    break;
                case HeartAction.Leave:
                    GameState.SetFlag(Prepared);
                    Speak(beforeDeparture, "Nara");
                    Save("Nara está lista para partir");
                    break;
                case HeartAction.Depart:
                    GameState.SetFlag(Departure);
                    Notebook.NotePlace("Ruta al Corazón Blanco",
                        "Mora la marcó en su mapa: del arco sellado del norte a la subida del árbol. Se vuelve por el mismo camino.");
                    Messages.Show("Mora traza la ruta hasta el arco del norte. Puedes partir ya o terminar antes lo pendiente.");
                    Save("Preparados para el Corazón Blanco");
                    break;
                case HeartAction.Refuge:
                    if(clearings[i].RefugeAid)clearings[i].RefugeAid.AtDoor();
                    break;
                case HeartAction.Defences:
                    GameState.SetFlag(Warning(i));
                    Notebook.NotePlace("Raíces del claro " + (i + 1),
                        "Antes de cada golpe, la raíz marca en el suelo hasta dónde llega. Al pasar deja el conducto al descubierto.");
                    Messages.Show("El surco se dibuja antes de que la raíz salga. Fuera de la marca, el suelo está firme.");
                    break;
                case HeartAction.Encounter:
                    if (clearings.Length > i) clearings[i].Begin();
                    break;
                case HeartAction.MeetKeeper:
                    if (!Has(Met))
                    {
                        GameState.SetFlag(Met);
                        Speak(introduction, "Conservador");
                        Save("Ante el círculo de raíces");
                        break;
                    }
                    if (InStudy)
                    {
                        GameState.SetFlag(Postponed, false);
                        StartCoroutine(Cross(houseDoor, "De vuelta en la casa del archivo"));
                        break;
                    }
                    defence.gameObject.SetActive(true);
                    if (Has(House)) defence.EnterFinalSeal(); else defence.Entrar();
                    break;
                case HeartAction.KitchenWindow:
                case HeartAction.KitchenCups:
                {
                    bool window = action == HeartAction.KitchenWindow;
                    GameState.SetFlag(window ? Window : Cups);
                    string finding = window
                        ? "En mi croquis la ventana está a la izquierda del hogar. Aquí está en la pared de enfrente."
                        : "Las dos tazas tienen la misma grieta y las mismas dos grapas. En casa solo había una taza reparada.";
                    Notebook.NotePlace(window ? "La ventana de la casa copiada" : "Las tazas de la casa copiada", finding);
                    Messages.Show(finding);
                    break;
                }
                case HeartAction.FalseBell:
                    GameState.SetFlag(Bell);
                    GameAudio.PlayAt(SoundKeys.DialClick, cat.transform.position);
                    Messages.Show("Suena, pero no como la mía: le falta la firma de la campanera. Puedo hacer sonar la mía junto a la mesa.");
                    break;
                case HeartAction.LeaveHouse:
                    GameState.SetFlag(Postponed);
                    StartCoroutine(Cross(arenaReturn, "Fuera de la casa del archivo"));
                    break;
                case HeartAction.Principle:
                    GameState.SetFlag(Principle(i));
                    Notebook.NotePlace("Permiso de " + Names[i], Restores[i] + " La orden pierde: " + Removes[i] + ".");
                    GameAudio.PlayAt(SoundKeys.DialClick, cat.transform.position);
                    Messages.Show(Names[i] + " · " + Restores[i] + "  La orden ya no puede " + Removes[i] + ".");
                    if (installedPrinciples.Length > i && installedPrinciples[i]) installedPrinciples[i].SetActive(true);
                    break;
                case HeartAction.LastSeal:
                    Messages.Show(AllPrinciples ? "Los tres engastes están llenos. Haz sonar la campanilla junto al sello."
                                                : "Quedan engastes vacíos bajo el sello.");
                    break;
                case HeartAction.Hinge:
                    GameState.SetFlag(Hinge);
                    GameAudio.PlayAt(SoundKeys.DialClick, cat.transform.position);
                    Notebook.NotePlace("La cabaña prestada", "He arreglado el cierre que Brumo me enseñó a usar la primera noche. Ahora no cruje.");
                    Messages.Show("El cierre encaja con un chasquido limpio.");
                    Save("La cabaña reparada");
                    break;
                case HeartAction.Letter:
                    GameState.SetFlag(Letter);
                    Notebook.NotePlace("Carta para Alma", "Le he dibujado el camino hasta la casa de Nara. Queda un hueco para el sello.");
                    Speak(letterTalk, "Tú");
                    break;
                case HeartAction.Messenger:
                    GameState.SetFlag(Sent);
                    Messages.Show("Timo guarda la carta en la alforja, revisa la carretilla y toma el camino exterior.");
                    Save("La carta toma el camino exterior");
                    break;
                case HeartAction.Visit:
                    if (nara != null)
                    {
                        StartCoroutine(nara.Threshold(!nara.Inside));
                        break;
                    }
                    GameState.SetFlag(Visited);
                    if (alma) alma.gameObject.SetActive(true);
                    movingAlma = alma && almaSeat;
                    Messages.Show("Han pasado unos días. Alma está en la puerta de Nara.");
                    Save("La visita de Alma");
                    break;
                case HeartAction.Table:
                    GameState.SetFlag(Shared);
                    Speak(arrival, "Alma");
                    nara?.FrameTable();
                    Save("Dos tazas en la mesa de Nara");
                    break;
                case HeartAction.Retreat:
                    defence.Salir();
                    Messages.Show("Sales del anillo. Los soportes que quedaron estables siguen en pie.");
                    StartCoroutine(Cross(arenaReturn, "Fuera del anillo"));
                    break;
                case HeartAction.Home:
                    if (nara != null)
                    {
                        StartCoroutine(nara.Farewell());
                        break;
                    }
                    GameState.SetFlag(Ended);
                    Speak(future, "Alma");
                    Save("Un hogar con puertas abiertas");
                    break;
            }
            Display();
        }

        public void Secured(int i)
        {
            GameState.SetFlag(Clearing(i));
            Save("El claro " + (i + 1) + " queda libre");
            Messages.Show(Has(Refuge(i)) ? (i==0?"Desde la puerta, la familia levanta el farol para señalar el camino.":"La cuerda vuelve a aflojarse. Las vigías señalan la subida libre.")
                                         : "El conducto se apaga. La subida sigue libre.");
            Display();
        }

        public bool CanRing(HeartAction action) =>
            !crossing && director.CanInspect && !dialogue.IsRunning &&
            (action == HeartAction.FalseBell ? InStudy && !Has(Postponed)
           : action == HeartAction.LastSeal && Has(Last) && !Has(Restored));

        public void Ring(HeartAction action)
        {
            if (action == HeartAction.FalseBell)
            {
                if (!(Has(Window) && Has(Cups) && Has(Bell)))
                {
                    Messages.Show("Mi campanilla suena distinta. ¿Qué más no coincide con el croquis?");
                    return;
                }
                GameState.SetFlag(House);
                GameAudio.PlayAt(SoundKeys.BellAnswer, cat.transform.position);
                Notebook.NotePlace("La casa que ofrecía el archivo",
                    "Ventana cambiada de pared, dos tazas iguales y una campanilla sin firma. No me quedo en una copia.");
                Messages.Show("Las dos campanillas suenan juntas y la casa se deshace. Vuelves al borde del anillo.");
                StartCoroutine(Cross(arenaReturn, "El croquis deshace la casa copiada"));
            }
            if (action == HeartAction.LastSeal && AllPrinciples && !Has(Restored))
            {
                GameState.SetFlag(Restored);
                GameAudio.PlayAt(SoundKeys.BellAnswer, cat.transform.position);
                Notebook.NotePlace("Registro de las órdenes",
                    "Nara guarda el registro de las órdenes del Conservador para que los daños no se borren de la historia. " +
                    "La autoridad queda repartida entre las anclas que aceptaron.");
                var farewell = TestimonyFilms.Pact(gameObject, cat, defence, installedPrinciples);
                void SavePact() => Save("El pacto restaurado");
                if (farewell) farewell.Finished.AddListener(SavePact);
                else SavePact();
            }
            Display();
        }

        internal void FrameNaraVisit() => nara?.LateFrame();

        /// <summary>
        /// E02–03. El umbral sigue en la casa oriental de la loma. Al otro lado se reutilizan las mallas de
        /// Valdara sin instanciar puertas, misiones, lámparas ni conversaciones de otra casa. El progreso es la
        /// distancia normalizada del paseo y la posición del gato sigue a cargo de SaveSystem.
        /// </summary>
        sealed class NaraRoom
        {
            const string ReturnX = "epilogo.umbral_x", ReturnY = "epilogo.umbral_y", ReturnZ = "epilogo.umbral_z";
            readonly HeartJourney game;
            readonly Transform origin, entry, outside, door, mother;
            readonly Vector3 porch, firstStep;
            readonly NpcAnimator walker;
            readonly Camera view;
            readonly Arm left, right;
            readonly CameraZone zone;
            readonly Transform Cat, Alma, Seat;
            float distance, embrace, shot;
            bool framing, checkedSpawn;
            public bool Entering { get; private set; }
            public bool Inside => zone.Contains(Cat.position + Vector3.up * .45f, false);
            public bool Embracing => embrace > .8f && left.Ready && right.Ready;
            public bool Close => framing && shot > .95f;
            static bool Quiet => ElBosque.Vfx.Vfx.ReducedMotion;
            Vector3 At(float x, float y, float z) => origin.position + new Vector3(x, y, z);

            public static NaraRoom Build(HeartJourney owner)
            {
                var ep = owner.epilogueGroup.transform;
                var world = owner.transform.parent;
                var cabin = world ? world.Find("Cabaña de Brumo") : null;
                var furniture = ep.Find("La mesa de las dos tazas");
                var table = ep.Find("Sentarse a la mesa");
                var walk = ep.Find("Acompañar a Alma");
                var visit = ep.Find("La puerta de Nara");
                var nara = ep.Find("Nara en casa");
                if (!cabin || !furniture || !table || !walk || !visit || !nara || !owner.alma || !owner.almaSeat ||
                    !cabin.Find("Suelo interior") || !cabin.Find("Fachada y tejado/Casa_Fachada") ||
                    !cabin.Find("Muros traseros/Casa_Trasera"))
                {
                    Debug.LogWarning("La visita de Alma conserva el montaje anterior porque falta parte de la casa de Nara.", owner);
                    return null;
                }
                return new NaraRoom(owner, cabin, world.Find("Aldea/Biblioteca de Lira/Sala de lectura"),
                                    furniture, table, walk, visit, nara);
            }

            NaraRoom(HeartJourney owner, Transform cabin, Transform library, Transform furniture,
                     Transform table, Transform walk, Transform visit, Transform nara)
            {
                game = owner;
                Cat = game.cat.transform;
                Alma = game.alma;
                Seat = game.almaSeat;
                mother = nara;
                walker = Alma.GetComponent<NpcAnimator>();
                view = game.director.GetComponent<Camera>();
                var bones = Alma.GetComponentsInChildren<Transform>(true);
                left = new Arm(bones, "Left");
                right = new Arm(bones, "Right");
                door = visit;
                porch = door.position;
                origin = new GameObject("Casa de Nara · recibidor y comedor").transform;
                origin.SetParent(game.epilogueGroup.transform, false);
                origin.SetPositionAndRotation(new Vector3(-150, 0, 90), Quaternion.identity);
                Transform Part(string name, Vector3 local)
                {
                    var item = new GameObject(name).transform;
                    item.SetParent(origin, false);
                    item.localPosition = local;
                    return item;
                }
                void Decor(Transform source, Vector3 local, Vector3 size, float yaw = 0)
                {
                    if (!source || !source.TryGetComponent<MeshFilter>(out var mesh) ||
                        !source.TryGetComponent<MeshRenderer>(out var surface)) return;
                    var item = Part(source.name, local);
                    item.localScale = size;
                    item.localRotation = Quaternion.Euler(0, yaw, 0);
                    item.gameObject.AddComponent<MeshFilter>().sharedMesh = mesh.sharedMesh;
                    item.gameObject.AddComponent<MeshRenderer>().sharedMaterials = surface.sharedMaterials;
                }
                void Box(string name, Vector3 center, Vector3 size) =>
                    Part(name, center).gameObject.AddComponent<BoxCollider>().size = size;

                // A escala de los dos carriles de la visita. La puerta de la fachada queda cerrada y con
                // colisión. Se sale con el tirador o, tras la despedida, directamente al camino.
                var shell = new Vector3(5.8f / 4.5f, 1.22f, 7f / 3.5f);
                Decor(cabin.Find("Fachada y tejado/Casa_Fachada"), Vector3.zero, shell);
                Decor(cabin.Find("Muros traseros/Casa_Trasera"), Vector3.zero, shell);
                Decor(cabin.Find("Puerta/Bisagra/Hoja de puerta"), new Vector3(0, .76f, -3.46f), new Vector3(1.04f, 1.53f, .09f));
                Vector3 floor = new Vector3(5.8f, .1f, 7f);
                Decor(cabin.Find("Suelo interior"), Vector3.down * .05f, floor);
                Box("Piso de tablones", Vector3.down * .05f, floor);
                foreach (int side in new[] { -1, 1 })
                {
                    // En los extremos, el brazo de TER conserva al menos 35 cm. El pequeño
                    // retranqueo evita que el ojo atraviese la madera al mantener el stick.
                    Box("Tabique lateral", new Vector3(side * 2.68f, 1.36f, 0), new Vector3(.28f, 2.72f, 7f));
                    Box("Tabique del testero", new Vector3(0, 1.36f, side < 0 ? -3.20f : 3.5f), new Vector3(5.8f, 2.72f, .36f));
                    Box("Asiento de la mesa", new Vector3(side * 1.38f, .26f, 1.99f), new Vector3(.52f, .52f, .55f));
                }
                if (library)
                {
                    Decor(library.Find("Alfombra de la mesa de cotejo"), new Vector3(0, .008f, 1.86f),
                          new Vector3(.91f, 1, .93f), 90);
                    Decor(library.Find("Estantería del fondo 3"), new Vector3(-1.87f, 0, 3.02f), new Vector3(.88f, .94f, 1));
                    Box("Librero de Nara", new Vector3(-1.87f, .94f, 3.04f), new Vector3(1.4f, 1.88f, .4f));
                    Decor(library.Find("Librero bajo del umbral 1"), new Vector3(1.87f, 0, 3.02f), new Vector3(.86f, .39f, .92f));
                    Box("Aparador bajo", new Vector3(1.87f, .39f, 3.04f), new Vector3(1.37f, .78f, .37f));
                    Decor(library.Find("Ramo del cotejo"), new Vector3(1.64f, .78f, 3.02f), Vector3.one * .83f);
                    Decor(library.Find("Flores entre los libros"), new Vector3(-2.21f, 1.88f, 3.01f), Vector3.one * .65f);
                    Decor(library.Find("Hiedra junto al archivo"), new Vector3(-1.38f, 1.90f, 2.79f), Vector3.one * .43f, 10);
                }
                var light = Part("Luz de la ventana", new Vector3(1.36f, 1.94f, 1.33f)).gameObject.AddComponent<Light>();
                light.type = LightType.Point;
                light.color = new Color(1f, .79f, .56f);
                light.range = 5.7f;
                light.intensity = 2.45f;
                light.shadows = LightShadows.None;
                var volume = origin.gameObject.AddComponent<BoxCollider>();
                volume.isTrigger = true;
                volume.center = Vector3.up * 1.2f;
                volume.size = new Vector3(5.9f, 3.6f, 7.1f);
                zone = origin.gameObject.AddComponent<CameraZone>();
                zone.ConfigureInterior(NaraZone, 8f);

                entry = Part("Llegada a casa de Nara", new Vector3(-.16f, 0, -1.40f));
                entry.rotation = Quaternion.Euler(0, 34, 0);
                outside = Part("Camino de la casa de Nara", Vector3.zero);
                outside.SetPositionAndRotation(new Vector3(GameState.GetValue(ReturnX, porch.x + .88f),
                    GameState.GetValue(ReturnY, porch.y), GameState.GetValue(ReturnZ, porch.z)), Quaternion.Euler(0, 90, 0));
                firstStep = At(.65f, 0, -1.13f);
                furniture.SetPositionAndRotation(At(0, 0, 1.99f), Quaternion.Euler(0, 90, 0));
                // Los respaldos quedan detrás de las dos, sin atravesar la falda o el bastón.
                foreach (Transform piece in furniture)
                    if (piece.name.StartsWith("SillaDeNara", System.StringComparison.Ordinal))
                        piece.localPosition = new Vector3(0, 0, Mathf.Sign(piece.localPosition.z) * 1.38f);
                mother.SetPositionAndRotation(At(-.94f, 0, 1.97f), Quaternion.Euler(0, 106, 0));
                Seat.SetPositionAndRotation(At(.94f, 0, 1.97f), Quaternion.Euler(0, -106, 0));
                CasasDeAlma.Reencuentro(origin, furniture);
                table.position = At(0, 0, 1.24f);
                walk.position = At(.93f, 0, 1.62f);
                Physics.SyncTransforms();
            }

            public void Restore()
            {
                distance = Has(Shared) ? 1f : Mathf.Clamp01(GameState.GetValue(PathAlma, 0));
                PositionAlma();
                SetSide(Has(InNara));
            }

            void PositionAlma()
            {
                Alma.SetPositionAndRotation(Vector3.Lerp(firstStep, Seat.position, distance),
                    distance >= 1f ? Seat.rotation : Quaternion.LookRotation(Seat.position - firstStep));
                walker?.SetMoving(false);
            }

            void SetSide(bool indoors)
            {
                GameState.SetFlag(InNara, indoors);
                door.position = indoors ? At(0, 0, -2.89f) : porch;
                game.movingAlma = indoors && Has(Visited) && !Has(Shared) && distance < 1;
                if (!game.movingAlma) walker?.SetMoving(false);
            }

            public IEnumerator Threshold(bool enter, bool finish = false)
            {
                if (game.crossing) yield break;
                game.crossing = true;
                Entering = enter;
                bool first = enter && !Has(Visited);
                try
                {
                    if (enter)
                    {
                        // El punto desde el que se pudo pulsar A ya tiene suelo y espacio. Se conserva también
                        // si se guarda dentro, para no devolver al gato a una pared al recargar.
                        outside.position = Cat.position;
                        GameState.SetValue(ReturnX, Cat.position.x);
                        GameState.SetValue(ReturnY, Cat.position.y);
                        GameState.SetValue(ReturnZ, Cat.position.z);
                        PositionAlma();
                        Alma.gameObject.SetActive(true);
                        if (first) Alma.SetPositionAndRotation(entry.position + new Vector3(.40f, 0, .23f),
                                                            Quaternion.Euler(0, -121, 0));
                    }
                    walker?.SetMoving(false);
                    GameAudio.PlayAt(SoundKeys.DoorOpen, door.position);
                    yield return TravelArrival.Cross(game.cat, game.director, enter ? entry : outside, this);
                    if (Inside != enter) yield break;
                    GameAudio.PlayAt(SoundKeys.DoorClose, Cat.position);
                    if (first)
                    {
                        game.cat.Lock(this);
                        try { yield return Greeting(); }
                        finally { game.cat.Unlock(this); }
                        GameState.SetFlag(Visited);
                    }
                    SetSide(enter);
                    if (finish) GameState.SetFlag(Ended);
                    game.Save(enter ? "La visita de Alma" : finish ? "Un hogar con puertas abiertas" : "El camino de la casa de Nara");
                }
                finally
                {
                    Entering = false;
                    game.crossing = false;
                    game.Display();
                }
            }

            IEnumerator Greeting()
            {
                var initial = Alma.position;
                var near = Cat.position + new Vector3(.326f, 0, .155f);
                near.y = initial.y;
                bool quiet = Quiet;
                float seconds = quiet ? .46f : 1.75f;
                for (float t = 0; t < 1; t += Time.deltaTime / seconds)
                {
                    float meet = Mathf.SmoothStep(0, 1, t / .25f);
                    float release = Mathf.SmoothStep(0, 1, (t - .62f) / .38f);
                    embrace = quiet ? 1f : meet * (1 - release);
                    Alma.position = quiet ? near : Vector3.Lerp(Vector3.Lerp(initial, near, meet), firstStep, release);
                    Alma.rotation = Quaternion.Slerp(Quaternion.Euler(0, -121, 0), Quaternion.identity, quiet ? 0 : release);
                    yield return null;
                }
                embrace = 0;
                PositionAlma();
            }

            public void Tick()
            {
                if (!checkedSpawn)
                {
                    // SaveSystem.Start ya restituyó los pies. Partidas de la mesa exterior y retornos
                    // de otro mapa conservan todos sus hitos y vuelven a entrar por la puerta.
                    checkedSpawn = true;
                    if (Has(InNara) != Inside) { SetSide(Inside); game.Display(); }
                }
                if (!game.movingAlma || game.crossing || game.dialogue.IsRunning || Time.deltaTime <= 0) return;
                // Llega un poco antes que el jugador y espera si este se detiene. Si corre hasta el
                // fondo, Alma puede alcanzarlo sin que el jugador tenga que retroceder a buscarla.
                float permitted = Mathf.InverseLerp(entry.position.z - .44f, Seat.position.z - 1.24f, Cat.position.z);
                float step = .88f * Time.deltaTime / Vector3.Distance(firstStep, Seat.position);
                float next = Mathf.MoveTowards(distance, Mathf.Max(distance, permitted), step);
                walker?.SetMoving(next > distance);
                if (next <= distance) return;
                distance = next;
                GameState.SetValue(PathAlma, distance);
                Alma.position = Vector3.Lerp(firstStep, Seat.position, distance);
                if (distance < 1) return;
                game.movingAlma = false;
                walker?.SetMoving(false);
                Alma.rotation = Seat.rotation;
            }

            public void FrameTable() => framing = game.dialogue.IsRunning;

            public IEnumerator Farewell()
            {
                if (game.crossing) yield break;
                game.Speak(game.future, "Alma");
                FrameTable();
                while (game.dialogue.IsRunning) yield return null;
                yield return Threshold(false, true);
            }

            public void LateFrame()
            {
                if (embrace > 0)
                {
                    left.Reach(Alma, Cat, embrace);
                    right.Reach(Alma, Cat, embrace);
                }
                if (framing && !game.dialogue.IsRunning) framing = false;
                if (!framing && shot <= 0) return;
                // El director sigue en TER y actualiza su cámara cada fotograma. Solo se monta el
                // contraplano de las dos durante el diálogo, sin tomar el mando ni cambiar el contexto.
                if (game.director.Zone != zone || !game.director.IsCameraSafe || !view)
                {
                    shot = 0;
                    return;
                }
                float to = framing ? 1 : 0;
                shot = Quiet ? to : Mathf.MoveTowards(shot, to, Time.deltaTime / .32f);
                float blend = Mathf.SmoothStep(0, 1, shot);
                Vector3 focus = (Seat.position + mother.position) * .5f + Vector3.up * .64f;
                Vector3 eye = At(0, 1.38f, -.44f);
                var cam = view.transform;
                cam.SetPositionAndRotation(Vector3.Lerp(cam.position, eye, blend),
                    Quaternion.Slerp(cam.rotation, Quaternion.LookRotation(focus - eye), blend));
                float fit = 2 * Mathf.Rad2Deg * Mathf.Atan(1.35f / (Vector3.Distance(focus, eye) * Mathf.Max(.5f, view.aspect)));
                view.fieldOfView = Mathf.Lerp(view.fieldOfView, Mathf.Max(36, fit), blend);
            }

            // El personaje Generic tiene hombro, codo y muñeca. Se orientan por sus ejes medidos
            // después de evaluar Reposo, sin estirar el brazo ni asumir ejes locales de Blender.
            readonly struct Arm
            {
                readonly Transform upper, elbow, hand;
                public bool Ready => upper && elbow && hand;
                public Arm(Transform[] bones, string side)
                {
                    upper = System.Array.Find(bones, b => b.name == side + "Arm");
                    elbow = System.Array.Find(bones, b => b.name == side + "ForeArm");
                    hand = System.Array.Find(bones, b => b.name == side + "Hand");
                }
                public void Reach(Transform actor, Transform cat, float weight)
                {
                    if (!Ready) return;
                    float side = Mathf.Sign(Vector3.Dot(actor.right, upper.position - actor.position));
                    var outwards = actor.right * side;
                    Vector3 forward = Vector3.ProjectOnPlane(cat.position - actor.position, Vector3.up).normalized;
                    Aim(upper, elbow, forward + .56f * outwards - .25f * Vector3.up, weight);
                    Aim(elbow, hand, forward - .31f * outwards + .15f * Vector3.up, weight);
                }
                static void Aim(Transform joint, Transform end, Vector3 direction, float weight)
                {
                    var turn = Quaternion.FromToRotation(end.position - joint.position, direction);
                    joint.rotation = Quaternion.Slerp(Quaternion.identity, turn, weight) * joint.rotation;
                }
            }
        }

        void WalkAlma()
        {
            if (!movingAlma || dialogue.IsRunning || Time.deltaTime <= 0) return;
            var npc = alma.GetComponent<NpcAnimator>();
            Vector3 path = Vector3.ProjectOnPlane(almaSeat.position - alma.position, Vector3.up);
            bool moves = path.sqrMagnitude > .012f;
            bool near = Vector3.Distance(alma.position, cat.transform.position) < 3.3f;
            npc?.SetMoving(moves && near);
            // Alma camina con el jugador: si el gato se aleja, espera.
            if (moves && near)
            {
                alma.rotation = Quaternion.RotateTowards(alma.rotation, Quaternion.LookRotation(path), 130 * Time.deltaTime);
                alma.position = Vector3.MoveTowards(alma.position, new Vector3(almaSeat.position.x, alma.position.y, almaSeat.position.z),
                                                    .88f * Time.deltaTime);
            }
            if (!moves)
            {
                movingAlma = false;
                npc?.SetMoving(false);
                alma.rotation = almaSeat.rotation;
            }
        }
    }
}
