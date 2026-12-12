using System;
using System.Collections;
using System.Linq;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.Regions.Archive
{
    public sealed class ArchiveExpedition : MonoBehaviour
    {
        public const string Started = "subbosque_descenso_iniciado", HomeGate = "valdara.pozo_hacia_subbosque",
                            Well = "subbosque.desde_pozo";
        public const string ReturnMarked = "subbosque.regreso_fijado", ShortcutOpen = "subbosque.atajo_abierto",
                            ToMarket = "subbosque.atajo_al_mercado", ToTerrace = "subbosque.atajo_a_terraza";
        public const string LatchRead = "subbosque.fibras_del_cerrojo", FeedRestored = "subbosque.derivacion_reparada";
        public const string Door = "subbosque.refugio_abierto", Food = "subbosque.entregas_fechadas",
                            NewWitness = "subbosque.relato_pip_elio";
        public const string Ribbon = "subbosque.cinta_en_soporte", Guiding = "subbosque.escolta_en_marcha",
                            FamilyAtWell = "subbosque.familia_en_retorno";
        public const string Rescued = "subbosque_pip_elio_rescatados", RibbonGiven = "subbosque.cinta_devuelta",
                            RibbonTied = "subbosque.cinta_anudada";
        public const string Emulsion = "subbosque.foto_emulsion", Cut = "subbosque.foto_sin_raiz",
                            Photo = "subbosque.foto_contrastada";
        public const string Evacuation = "subbosque.archivo_evacuacion", Repair = "subbosque.archivo_reparacion",
                            Goodbye = "subbosque.archivo_despedida", Order = "subbosque.orden_retencion";
        public const string Tool = "subbosque.herramienta_reparada", Nara = "subbosque.registro_de_nara",
                            Read = "subbosque.filtro_identificado";
        public const string BrumoRecall = "subbosque.brumo_recuerda_a_pip", MoraRecall = "subbosque.mora_recuerda_a_elio";
        /// <summary>C11.06: el lector cotejó los tres testimonios. Abre la asamblea; NO es consentimiento.</summary>
        public const string ReaderReady = "subbosque.lector_preparado";
        /// <summary>Marca heredada del fin del lector. La siguen leyendo VillageCrisis, ArchiveStation, la prueba de C11 y las
        /// partidas guardadas, y es el id de la prueba «La orden y el filtro». No significa que la autoridad esté repartida:
        /// eso solo lo da la asamblea de C12.01 (<c>HeartJourney.Distributed</c>, «pacto.autoridad_distribuida»).</summary>
        public const string Authority = "subbosque_autoridad_distribuida";
        public static readonly string[] Testimonies = { "testimonio_memoria", "testimonio_cambio", "testimonio_despedida" };
        public static bool Has(string key) => GameState.Reached(key);
        public static bool Evidence(string id) => Notebook.Entries.Any(e => e.Evidence && e.Evidence.Id == id);
        public static string Inserted(int index) => "subbosque.lector." + Testimonies[index];
        public static bool AllPlates => Has(Evacuation) && Has(Repair) && Has(Goodbye);
        public static bool AllSlides => Enumerable.Range(0, 3).All(i => Has(Inserted(i)));
        public static bool BothCrossings => Has(ToMarket) && Has(ToTerrace);
        public static bool RibbonProof => Evidence("cinta_pip") || Has("prueba_cinta_preservada");

        [SerializeField]
        CatMotor cat;
        [SerializeField]
        CameraDirector cameraDirector;
        [SerializeField]
        GameObject stage, villageHome;
        [SerializeField]
        Examinable[] gallery;
        [SerializeField]
        Transform doorLeaf, repeatLayer, pip, elio, ribbonAtLatch, ribbonAtWell, townWrist;
        [SerializeField] Transform loftLanding, cabinLanding;
        public Transform[] EscortSupports => escort;
        public Transform Child => pip;
        public Transform Adult => elio;
        public int EscortStep => step;
        [SerializeField]
        NpcAnimator pipRig, elioRig;
        [SerializeField]
        Transform[] escort;
        [SerializeField]
        int marketStep;
        [SerializeField]
        Transform market, terrace;
        [SerializeField]
        Transform[] reliefs, figures, leaves;
        [SerializeField] Transform photoLayers, toolJaw;
        [SerializeField] Transform[] piecesInReader;
        float layerSpread, fittedTool;
        int showing = -1;
        float since;
        public void Project(ArchiveAction action)
        {
            if (action != ArchiveAction.OldEvacuation && action != ArchiveAction.OldRepair &&
                action != ArchiveAction.OldFarewell)
                return;
            showing = action == ArchiveAction.OldEvacuation ? 0 : action == ArchiveAction.OldRepair ? 1 : 2;
            since = Time.time;
        }
        void AnimateReliefs()
        {
            if (reliefs == null || reliefs.Length != 3)
                return;
            for (int i = 0; i < reliefs.Length; i++)
            {
                float t = Mathf.Clamp01((Time.time - since) / 4);
                bool lit = showing == i && t < 1;
                if (reliefs[i].gameObject.activeSelf != lit)
                    reliefs[i].gameObject.SetActive(lit);
                if (!lit)
                    continue;
                float ease = Mathf.SmoothStep(0, 1, t);
                figures[i].localPosition = i == 1 ? new Vector3(-.065f, .019f * Mathf.Sin(t * Mathf.PI), 0)
                                                  : Vector3.right *Mathf.Lerp(-.14f, .13f, ease);
                leaves[i].localRotation = i == 1 ? Quaternion.Euler(0, 0, Mathf.Lerp(-18, 0, ease))
                                                 : Quaternion.Euler(0, Mathf.Lerp(0, -78, Mathf.Clamp01(t * 3)), 0);
            }
        }
        [SerializeField]
        EvidenceDefinition familyRecord, photoRecord, operations, confrontation, mandate;
        [SerializeField]
        DialogueRunner dialogue;
        [SerializeField]
        DialogueAsset reunion, protectedRecord, temporaryHome;
        [SerializeField] DialogueAsset adjacentRoom, brumoMemory, moraMemory;
        [SerializeField] AudioSource residentVoice;
        public void HearNeighbour()
        {
            if (residentVoice && residentVoice.clip)
            {
                residentVoice.volume = .8f * GameAudio.EffectsVolume;
                residentVoice.Play();
            }
            dialogue.Begin(adjacentRoom, "Voz del cuarto contiguo");
        }
        public void Remember(ArchiveAction action)
        {
            bool brumo = action == ArchiveAction.RememberBrumo;
            dialogue.Begin(brumo ? brumoMemory : moraMemory, brumo ? "Brumo" : "Mora");
        }
        int step;
        float doorTravel;
        Vector3 closedDoor;
        bool waiting, lastFollowing, traversing;
        const string EscortWaiting = "subbosque/escolta_espera";
        public bool Waiting => waiting;
        public bool Crossing => traversing;
        public string EscortPrompt => Has(FamilyAtWell) ? "Esperar en el umbral de regreso"
                                      : waiting         ? "Continuar con Pip y Elio"
                                                        : "Pedir a la familia que espere";

        IEnumerator Start()
        {
            yield return null;
            if (gameObject.scene.name == "Valdara")
            {
                if (villageHome)
                    villageHome.SetActive(Has(Rescued));
                if (townWrist) townWrist.gameObject.SetActive(Has(RibbonGiven));
                yield break;
            }
            bool active = Has(Started);
            stage.SetActive(active);
            foreach (var exhibit in gallery)
                if (exhibit)
                    exhibit.enabled = !active;
            if (!active) yield break;
            PrepareMarketBoard();
            PreparePhotograph();
            PrepareWorkshop();
            PrepareShelterFeed();
            closedDoor = doorLeaf.localPosition;
            pip.gameObject.SetActive(Has(Door) && !Has(Rescued));
            elio.gameObject.SetActive(Has(Door) && !Has(Rescued));
            doorTravel = Has(Door) ? 1 : 0;
            step = Mathf.Clamp((int)GameState.GetValue("subbosque/escolta_paso", 0), 0, escort.Length - 1);
            SnapActors(step);
            if (Has(Door) && !Has(Ribbon) && !Has(Rescued)) PlaceFamilyAtEntrance(false);
            facade.Pose(doorTravel);
            waiting = GameState.GetValue(EscortWaiting, 0) > 0;
            Refresh();
        }

        public const string PhotoRoom = "subbosque.casa_fotografia";
        public Transform PhotoHouse { get; private set; }

        void PreparePhotograph()
        {
            // La casa del kit ya contiene un banco de fotografías junto a la pared del fondo.
            // El mostrador de la calle pertenece a la muestra del mapa.
            PhotoHouse = stage.transform.parent.parent.Find("Edificios, memorias y soportes/Casa_De_La_Fotografia");
            if (!PhotoHouse || !repeatLayer) return;
            var plate = repeatLayer.parent;
            plate.SetPositionAndRotation(PhotoHouse.TransformPoint(-.14f, .044f, 1.02f), PhotoHouse.rotation);
            // La bandeja original está a 0,805 m. El papel del banco llega a 0,665 unidades del modelo.
            float height = (.665f - .044f) * PhotoHouse.lossyScale.y;
            plate.localScale = new Vector3(1f, height / .805f, 1f);

            AddInterior(PhotoHouse, PhotoRoom, new Vector3(.1f, .85f, 0), new Vector3(3.2f, 2f, 3.1f));
        }

        public const string WorkshopRoom = "subbosque.taller_nara";
        public Transform Workshop { get; private set; }

        void PrepareWorkshop()
        {
            var town = stage.transform.parent.parent.Find("Edificios, memorias y soportes");
            if (!town || !toolJaw) return;
            Workshop = town.Find("Taller_De_Nara");
            var bench = town.Find("Mordaza_De_Nara");
            if (!Workshop || !bench) return;

            // En la muestra, el banco ocupa el paso ante el arco. En campaña va junto
            // a la bancada fija del fondo. La lengüeta animada sigue al útil de la mesa.
            bench.SetPositionAndRotation(Workshop.TransformPoint(0, .026f, .68f), Workshop.rotation);
            var tool = toolJaw.parent;
            tool.SetPositionAndRotation(bench.position, bench.rotation);
            // El borde delantero se ve desde el arco. El centro queda tras el colisionador de la mesa.
            foreach (Transform child in tool)
                if (child != toolJaw)
                    child.localPosition = new Vector3(0, .61f, -.46f);
            AddInterior(Workshop, WorkshopRoom, new Vector3(0, .85f, -.34f), new Vector3(1.66f, 2f, 3.16f));
            ArchiveWorkrooms.Build(town);
        }

        ArchiveShelterFacade facade;
        Transform feedLever;
        Vector3 pipeStart, pipeEnd;
        float leverTravel;
        Transform feedPulse;
        bool openingShelter;
        public bool OpeningShelter => openingShelter;

        void PrepareMarketBoard()
        {
            const string boardName = "Tablero de orientación del mercado";
            if (stage.transform.Find(boardName)) return;
            var table = stage.transform.parent.parent.Find("Edificios, memorias y soportes/Mesa_De_Comedor");
            if (!table || !table.TryGetComponent<MeshRenderer>(out var tableRenderer)) return;
            var wood = tableRenderer.sharedMaterials.FirstOrDefault(m => m && m.name.EndsWith("SBAb_Tabla"));
            if (!wood) wood = tableRenderer.sharedMaterial;

            var board = new GameObject(boardName).transform;
            board.SetParent(stage.transform, false);
            // Junto al puesto de frutos, con la cara hacia el desembarco.
            board.position = new Vector3(-8.29f, 0, -12.95f);
            void Plank(string label, Vector3 position, Vector3 size)
            {
                var part = GameObject.CreatePrimitive(PrimitiveType.Cube);
                part.name = label;
                part.transform.SetParent(board, false);
                part.transform.localPosition = position;
                part.transform.localScale = size;
                part.GetComponent<MeshRenderer>().sharedMaterial = wood;
            }
            Plank("Poste", new Vector3(0, .55f, .105f), new Vector3(.13f, 1.1f, .13f));
            Plank("Tabla de rutas", new Vector3(0, 1.14f, 0), new Vector3(1.32f, .62f, .09f));
            var paper = Resources.Load<Material>("LibroDeVela/TintaSobrePergamino");
            var inscription = Resources.Load<Texture2D>("TableroMercado");
            if (paper && inscription)
            {
                var face = GameObject.CreatePrimitive(PrimitiveType.Quad);
                face.name = "Inscripción del mercado";
                face.transform.SetParent(board, false);
                face.transform.localPosition = new Vector3(0, 1.14f, -.052f);
                face.transform.localScale = new Vector3(1.22f, .51f, 1);
                face.GetComponent<Collider>().enabled = false;
                var render = face.GetComponent<MeshRenderer>();
                render.sharedMaterial = paper;
                var properties = new MaterialPropertyBlock();
                properties.SetTexture("_BaseMap", inscription);
                properties.SetColor("_BaseColor", Color.white);
                properties.SetColor("_EmissionColor", Color.black);
                render.SetPropertyBlock(properties);
            }
            var point = new GameObject("Consulta del plano").transform;
            point.SetParent(board, false);
            point.localPosition = new Vector3(0, 1.05f, -.22f);
            point.gameObject.AddComponent<ArchiveStation>().ConfigureMarketBoard(this);
        }

        void PrepareShelterFeed()
        {
            var deliveries = stage.GetComponentsInChildren<ArchiveReading>(true)
                .First(r => r.PersistentId == "subbosque.leer_entregas");
            var house = stage.transform.parent.parent.Find("Edificios, memorias y soportes/Refugio_Oriental");
            facade = house.gameObject.AddComponent<ArchiveShelterFacade>();
            facade.Prepare();
            var palette = house.GetComponent<MeshRenderer>().sharedMaterials;
            var iron = palette.First(m => m.name.Contains("HierroForja"));
            var brass = palette.First(m => m.name.Contains("LatonArchivo"));
            var stone = palette.First(m => m.name.Contains("PiedraCeniza"));
            var violet = ribbonAtLatch.GetComponentInChildren<MeshRenderer>(true).sharedMaterial;
            pipeStart = facade.Socket;
            pipeEnd = deliveries.transform.position + Vector3.up * .12f;
            Transform Part(string name, PrimitiveType type, Vector3 pos, Vector3 scale, Material material)
            {
                var part = GameObject.CreatePrimitive(type);
                part.name = name;
                part.transform.SetParent(stage.transform, true);
                part.transform.position = pos;
                part.transform.localScale = scale;
                part.GetComponent<Collider>().enabled = false;
                part.GetComponent<MeshRenderer>().sharedMaterial = material;
                return part.transform;
            }
            Transform Tube(string name, Vector3 from, Vector3 to, float diameter, Material material)
            {
                var d = to - from;
                var joint = Part(name, PrimitiveType.Cylinder, (from + to) / 2,
                    new Vector3(diameter, d.magnitude * .5f, diameter), material);
                joint.up = d.normalized;
                return joint;
            }
            var axis = (pipeEnd-pipeStart).normalized;
            Tube("Conducción baja del refugio", pipeStart, pipeEnd, .066f, iron);
            for (int i = 0; i <= 3; i++)
            {
                var center = Vector3.Lerp(pipeStart, pipeEnd, i/3f);
                Tube("Abrazadera de latón", center-axis*.032f, center+axis*.032f, .102f, brass);
                Part("Pie de fundición", PrimitiveType.Cube, center - Vector3.up*.075f, new Vector3(.105f,.105f,.12f), iron);
            }
            Part("Codo de entrada", PrimitiveType.Sphere, pipeStart, Vector3.one*.14f, brass);
            Tube("Racor del zócalo", pipeStart, pipeStart+house.forward*.23f, .10f, iron);
            Part("Base de la llave", PrimitiveType.Cylinder, pipeEnd-Vector3.up*.06f,new Vector3(.31f,.06f,.31f),stone);
            var spindle = Tube("Cuerpo de la válvula",pipeEnd-Vector3.up*.06f,pipeEnd+Vector3.up*.16f,.16f,brass);
            feedLever = new GameObject("Volante de paso").transform;
            feedLever.SetParent(stage.transform,true); feedLever.position=pipeEnd+Vector3.up*.17f;
            for (int i=0; i<8; i++)
            {
                Vector3 Rim(int slot) => feedLever.position + Quaternion.Euler(0,slot*45,0)*Vector3.right*.18f;
                Tube("Aro de fundición",Rim(i),Rim(i+1),.038f,iron).SetParent(feedLever,true);
                if (i%2==0) Tube("Radio de latón",feedLever.position,Rim(i),.023f,brass).SetParent(feedLever,true);
            }
            spindle.gameObject.AddComponent<ArchiveStation>().ConfigureShelterFeed(this);
            feedPulse = Part("Testigo violeta", PrimitiveType.Sphere, pipeEnd, Vector3.one * .095f, violet);
            leverTravel = Has(FeedRestored) || Has(Door) ? 1 : 0;
        }

        void SaveShelterStep(string label) => FindAnyObjectByType<SaveSystem>()?.RequestSave(label, string.Empty);

        public void WorkShelterLatch()
        {
            if (!Has(LatchRead))
            {
                Mark(LatchRead, "Las fibras coinciden con la cinta. Bajo el polvo, el tubo vira hacia las cajas de entregas.");
                SaveShelterStep("Refugio · fibras reconocidas");
                return;
            }
            if (Has(FeedRestored) && !Has(Door)) StartCoroutine(OpenShelter());
        }

        public void RestoreShelterFeed()
        {
            Mark(FeedRestored, "La llave encaja. Tres golpes en la puerta. Elio: «¡Sujeta el pestillo! Yo empujo de este lado».");
            SaveShelterStep("Refugio · corriente restablecida");
        }

        void PlaceFamilyAtEntrance(bool emerging)
        {
            var house = facade.transform;
            var sill = facade.Threshold;
            pip.position = sill - house.right*.34f + house.forward*(emerging ? .20f : -.53f);
            elio.position = sill + house.right*.43f - house.forward*.20f;
            pip.rotation = elio.rotation = Quaternion.LookRotation(-house.forward);
        }

        IEnumerator OpenShelter()
        {
            openingShelter = true;
            PlaceFamilyAtEntrance(true);
            Mark(Door, "El pestillo cede bajo tu pata. Al otro lado, Elio empuja la hoja.");
            yield return null;
            elioRig?.PlayTowards("Senalar", doorLeaf.position);
            yield return new WaitForSeconds(.8f);
            Vector3 greeting = facade.Threshold - facade.transform.right*.34f - facade.transform.forward*.53f;
            while (!Move(pip, pipRig, greeting)) yield return null;
            pipRig?.PlayTowards("Senalar", cat.transform.position);
            Messages.Show("Pip asoma por el hueco: «¡Has seguido mi cinta!»");
            openingShelter = false;
            SaveShelterStep("Refugio · puerta abierta");
        }

        static void AddInterior(Transform building, string id, Vector3 center, Vector3 size)
        {
            var room = new GameObject(id).transform;
            room.SetParent(building, false);
            var volume = room.gameObject.AddComponent<BoxCollider>();
            volume.isTrigger = true;
            volume.center = center;
            volume.size = size;
            room.gameObject.AddComponent<CameraZone>().ConfigureInterior(id);
        }

        public static string Objective =>
            !Has(ReturnMarked) ? "¿Dónde vuelven a encontrarse las marcas del pozo y la luz del mercado?"
            : !Has(ShortcutOpen) ? "Sigue la luz del mercado y abre el umbral junto a la lámpara."
            : !Has(ToTerrace)  ? "Cruza por el umbral del mercado hasta la calle media."
            : !Has(ToMarket)   ? "Vuelve al mercado por el umbral de la calle media para comprobar el camino de regreso."
            : !Has(Door) && Has(FeedRestored) ? "Vuelve por el tubo hasta la puerta. Sujeta el cerrojo al oír a Elio."
            : !Has(Door) && Has(LatchRead) ? "Sigue el tubo violeta hasta las entregas al oeste. Gira la llave hacia el refugio."
            : !Has(Door)       ? "Busca el cerrojo del refugio en la galería oriental de la calle media. Compáralo con la cinta de Pip y el trazado del molino."
            : !Has(Food) || !Has(NewWitness)
                ? "Contrasta las entregas recientes y lo que vivieron Pip y Elio con la cinta de la primera noche."
            : !Has(Ribbon)  ? "Coloca la cinta en el soporte de salida y acompaña a la familia."
            : !Has(Rescued) ? EscortObjective
            : !Has(Emulsion) ? "Entra por el lateral de la casa de entramado de la calle oeste. Observa la fotografía del banco."
            : !Has(Cut) ? "Separa la raíz de la fotografía para ver sus capas."
            : !Has(Photo) ? "Compara las capas con la foto de Alma y Nara y la anotación de la ceremonia."
            : !Has(Order) ? "¿Qué hacía antes el Conservador? Tres placas antiguas y una orden reciente conservan los cambios."
            : !Has(Tool) ? "Sube los peldaños del campanario. Encaja la mordaza en el banco del fondo del taller."
            : !Has(Nara) ? "Reproduce el registro protegido de Nara en la herramienta reparada."
            : !Has(Authority) ? "Lleva Memoria, Cambio y Despedida al lector y contrasta la orden de la comunidad."
                              : "El lector espera el acuerdo de la aldea. Vuelve por el pozo a la asamblea de Valdara.";
        public void Mark(string flag, string text)
        {
            GameState.SetFlag(flag);
            Messages.Show(text);
            Refresh();
        }
        public void SpeakAtHome() => dialogue.Begin(temporaryHome, "Elio");
        public void ChangeFloor(bool up)
        {
            Transform destination = up ? loftLanding : cabinLanding;
            if (!destination || traversing) return;
            StartCoroutine(ReachLoft(destination));
        }
        IEnumerator ReachLoft(Transform destination)
        {
            traversing = true;
            try { yield return TravelArrival.Cross(cat, cameraDirector, destination, this); }
            finally { traversing = false; }
        }
        void Refresh()
        {
            if (gameObject.scene.name == "Subbosque")
                Notebook.SetObjective(Objective);
        }

        public void CloseRead(ArchiveAction action)
        {
            if (action == ArchiveAction.Records)
            {
                Notebook.NotePlace("Entregas recientes del refugio", "Las firmas y fechas en las entregas de agua y aceite son posteriores a la primera noche. La cinta sitúa a Pip en Valdara; estos registros documentan a los vivos en la galería.");
                Mark(Food, "El envoltorio, la fecha reciente y las firmas quedaron en el cuaderno.");
            }
            if (action == ArchiveAction.Emulsion)
            {
                Notebook.NotePlace("Emulsión alimentada por la raíz", "En la casa archivada el contorno del gato pulsa en la capa más reciente del papel.");
                Mark(Emulsion, "El ritmo de la emulsión coincide con el de la raíz. La foto exterior mantiene su imagen.");
            }
            if (action == ArchiveAction.Photo)
            {
                Notebook.Record(photoRecord, "Emulsión desconectada, fotografía exterior y anotación de la ceremonia");
                Mark(Photo, "Las capas muestran que la imagen fue actualizada después de tu registro.");
            }
            if (action is ArchiveAction.OldEvacuation or ArchiveAction.OldRepair or ArchiveAction.OldFarewell)
            {
                int i = action == ArchiveAction.OldEvacuation ? 0 : action == ArchiveAction.OldRepair ? 1 : 2;
                Notebook.NotePlace(new[] { "Placa de la evacuación", "Placa de la reparación", "Placa de la despedida" }[i],
                                   new[] { "El Conservador abrió el paso al refugio.", "El Conservador sostuvo el arco mientras los vecinos lo reparaban.", "La familia obtuvo permiso para marcharse." }[i]);
                Mark(new[] { Evacuation, Repair, Goodbye }[i],
                     new[] {
                         "Se oyen los pasos del traslado. El relieve marca la salida del refugio.",
                             "La escena muestra el arco sostenido mientras los vecinos lo reparan.",
                             "La familia cruza el umbral y la orden antigua permite su salida."
                     }[i]);
            }
            if (action == ArchiveAction.Order)
            {
                Notebook.Record(operations, "Tres relieves históricos y la orden posterior sellada en el archivo");
                Mark(Order, "La orden reciente sustituye el permiso de salida por retención y corrección.");
            }
            if (action == ArchiveAction.Filter)
                Mark(Read, "La orden de emergencia seguía activa. El filtro ocultaba al árbol los testimonios de la aldea.");
        }
        public void TellFamily()
        {
            dialogue.Begin(reunion, "Pip");
        }
        public void NaraRecording()
        {
            dialogue.Begin(protectedRecord, "Nara");
        }
        public void SealMandate(Transform desk)
        {
            if (Has(ReaderReady) || Has(Authority)) return;
            Notebook.Record(mandate, "Lector de los tres testimonios y red comunitaria sostenida");
            GameState.SetFlag(ReaderReady);
            GameState.SetFlag(Authority);
            Refresh();
            TestimonyFilms.Reader(gameObject, cat, piecesInReader, desk);
        }
        public void EndRescue(bool give)
        {
            GameState.SetFlag(give ? RibbonGiven : RibbonTied);
            Notebook.Record(familyRecord, "Cinta de la primera noche, entregas del refugio y relato de Pip y Elio");
            Mark(Rescued, give ? "Pip recibe su cinta. Elio espera junto a él para volver al refugio de viajeros."
                               : "Pip anuda la cinta en el poste. Elio se reúne con él para volver al refugio de viajeros.");
        }
        static string EscortObjective =>
            Has(FamilyAtWell) ? "Junto al pozo, puedes devolverle la cinta a Pip o anudarla con él en el poste."
            : GameState.GetValue(EscortWaiting, 0) > 0 ? "Pip y Elio te esperan donde os detuvisteis. Habla con Elio para seguir."
            : "Guía a Pip y Elio por el atajo del mercado hasta la señal del pozo.";

        public void ToggleWait()
        {
            waiting = !waiting;
            GameState.SetValue(EscortWaiting, waiting ? 1 : 0);
            Refresh();
            Messages.Show(waiting ? "Elio se queda con Pip en la losa segura. Puedes volver y pedirles continuar."
                                  : "Pip y Elio se preparan para seguir contigo.");
        }
        Vector3 Position(int i, bool child) => escort[i].position + escort[i].right * (child ? -.20f : .20f);
        void SnapActors(int i)
        {
            pip.SetPositionAndRotation(Position(i, true), escort[i].rotation);
            elio.SetPositionAndRotation(Position(i, false), escort[i].rotation);
        }
        bool Move(Transform actor, NpcAnimator rig, Vector3 toward)
        {
            Vector3 delta = toward - actor.position;
            if (delta.sqrMagnitude < .008f)
                return true;
            Vector3 flat = Vector3.ProjectOnPlane(delta, Vector3.up);
            if (flat.sqrMagnitude > .0001f)
                actor.rotation =
                    Quaternion.RotateTowards(actor.rotation, Quaternion.LookRotation(flat), Time.deltaTime * 230);
            actor.position =
                Vector3.MoveTowards(actor.position, toward, (rig ? rig.LimitSpeed(1.8f) : 1.8f) * Time.deltaTime);
            return false;
        }
        public void Cross(bool towardMarket)
        {
            if (!traversing)
                StartCoroutine(CrossArchive(towardMarket));
        }
        IEnumerator CrossArchive(bool toMarket)
        {
            traversing = true;
            cat.Lock(this);
            try
            {
                for (float t = 0; t < .22f; t += Time.unscaledDeltaTime)
                {
                    cameraDirector.OverlayFade = Mathf.SmoothStep(0, 1, t / .22f);
                    yield return null;
                }
                Transform arrival = toMarket ? market : terrace;
                cat.Teleport(arrival.position, arrival.rotation);
                yield return TravelArrival.Settle(cat, cameraDirector, arrival);
                if (toMarket && Has(Ribbon) && !waiting && step == marketStep - 1)
                {
                    step = marketStep;
                    SnapActors(step);
                    GameState.SetValue("subbosque/escolta_paso", step);
                }
                Mark(toMarket ? ToMarket : ToTerrace, toMarket ? "Has salido junto a la luz del mercado."
                                                               : "Al otro lado reconoces el mismo signo de retorno.");
                for (float t = 0; t < .22f; t += Time.unscaledDeltaTime)
                {
                    cameraDirector.OverlayFade = 1 - Mathf.SmoothStep(0, 1, t / .22f);
                    yield return null;
                }
            }
            finally
            {
                cat.Unlock(this);
                cameraDirector.OverlayFade = 0;
                traversing = false;
            }
        }
        void Update()
        {
            // Mercado y terraza solo están montados en Subbosque. Valdara tiene cuartos bajo cota cero.
            if (!market || !terrace || !cat || Time.timeScale == 0) return;
            if (!traversing && cat.transform.position.y < -4f)
            {
                var below = cat.transform.position;
                float DistanceTo(Transform landing) => Vector3.ProjectOnPlane(landing.position - below, Vector3.up).sqrMagnitude;
                bool canReachTerrace = !stage.activeSelf || Has(ToTerrace);
                var landing = canReachTerrace && DistanceTo(terrace) < DistanceTo(market) ? terrace : market;
                cat.Teleport(landing.position, landing.rotation);
                cameraDirector.RestoreTravelView();
                Messages.Show("Has vuelto a un umbral seguro del Subbosque.");
            }
            if (!stage.activeSelf || !pip) return;
            AnimateReliefs();
            if (feedLever)
            {
                leverTravel = Mathf.MoveTowards(leverTravel, Has(FeedRestored) || Has(Door) ? 1 : 0, Time.deltaTime * 1.7f);
                feedLever.rotation = Quaternion.Euler(0, Mathf.SmoothStep(0, 105, leverTravel), 0);
                feedPulse.gameObject.SetActive(Has(LatchRead) && !Has(Door));
                if (feedPulse.gameObject.activeSelf)
                {
                    float phase = Mathf.Repeat(Time.time * .65f, 1);
                    feedPulse.position = Vector3.Lerp(pipeStart, pipeEnd, Has(FeedRestored) ? 1 - phase : phase);
                }
            }
            if (ribbonAtLatch) ribbonAtLatch.gameObject.SetActive(Has(Ribbon) && !Has(Rescued));
            if (ribbonAtWell) ribbonAtWell.gameObject.SetActive(Has(RibbonTied));
            if (Has(NewWitness) && !Has("subbosque.relato_anotado"))
            {
                GameState.SetFlag("subbosque.relato_anotado");
                Notebook.NotePlace(
                    "Relato del refugio",
                    "Pip y Elio recuerdan una llegada y una entrega recientes, posteriores a la primera noche.");
                Refresh();
            }
            if (Has(Nara) && !Notebook.Has(confrontation))
            {
                Notebook.Record(confrontation, "Registro protegido reparado en el taller de Nara");
                Refresh();
            }
            doorTravel = Mathf.MoveTowards(doorTravel, Has(Door) ? 1 : 0, Time.deltaTime * 1.3f);
            if (facade) facade.Pose(doorTravel);
            doorLeaf.localPosition = closedDoor + Vector3.right * Mathf.SmoothStep(0, 1.0f, doorTravel);
            if (repeatLayer)
            {
                bool connected=!Has(Cut);
                repeatLayer.gameObject.SetActive(connected);
                if (connected) repeatLayer.localScale=Vector3.one*(1+.08f*Mathf.Sin(Time.time*2.4f));
                layerSpread=Mathf.MoveTowards(layerSpread,connected?0:1,Time.deltaTime*1.5f);
                photoLayers.localPosition=Vector3.right*Mathf.SmoothStep(0,.18f,layerSpread);
            }
            if (pip.gameObject.activeSelf != (Has(Door) && !Has(Rescued)))
            {
                pip.gameObject.SetActive(Has(Door) && !Has(Rescued));
                elio.gameObject.SetActive(Has(Door) && !Has(Rescued));
            }
            if (toolJaw)
            {
                fittedTool=Mathf.MoveTowards(fittedTool,Has(Tool)?1:0,Time.deltaTime*1.4f);
                toolJaw.localPosition=Vector3.Lerp(new Vector3(.22f,.69f,-.11f),new Vector3(.045f,.75f,-.04f),Mathf.SmoothStep(0,1,fittedTool));
                toolJaw.localRotation=Quaternion.Euler(0,Mathf.Lerp(-36,0,fittedTool),0);
            }
            for (int i=0;i<piecesInReader.Length;i++)
            {
                bool inserted=Has(Inserted(i));
                if(piecesInReader[i].gameObject.activeSelf!=inserted) piecesInReader[i].gameObject.SetActive(inserted);
            }
            bool canWalk = Has(Ribbon) && !Has(FamilyAtWell) && !waiting && !dialogue.IsRunning && !traversing &&
                           step + 1 < escort.Length && step + 1 != marketStep;
            bool close = Vector3.Distance(cat.transform.position, pip.position) < 4.4f &&
                         Vector3.Distance(cat.transform.position, elio.position) < 4.4f;
            bool follow = canWalk && close;
            if (follow)
            {
                bool a = Move(pip, pipRig, Position(step + 1, true)), b = Move(elio, elioRig, Position(step + 1, false));
                if (a && b)
                {
                    step++;
                    GameState.SetValue("subbosque/escolta_paso", step);
                    if (step == marketStep - 1)
                        Messages.Show("Pip y Elio esperan a tu lado. Cruza con ellos por el atajo hacia el mercado.");
                    if (step == escort.Length - 1)
                        Mark(FamilyAtWell, "Estamos junto al pozo. Pip mira la cinta antes de volver.");
                }
            }
            if (lastFollowing && !follow && canWalk && !close)
                Messages.Show("La familia espera donde os separasteis. Acércate para continuar.");
            lastFollowing = follow;
            pipRig?.SetMoving(follow || openingShelter && doorTravel >= .98f);
            elioRig?.SetMoving(follow);
        }
    }
}
