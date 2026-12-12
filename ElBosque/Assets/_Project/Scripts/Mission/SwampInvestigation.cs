using System.Collections;
using System.Collections.Generic;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Pruebas del laboratorio del Pantano. Los contactos se pueden alinear por cualquier orden y volver a
    /// escuchar.</summary>
    public sealed partial class SwampInvestigation : MonoBehaviour
    {
        public const string Memory = "testimonio_memoria", Detector = "pantano_detector",
                            Recording = "pantano_eira_grabacion";
        public const string Started = "pantano_expedicion_iniciada", Assignment = "pantano_encargo",
                            Lamp = "pantano_lampara";
        public const string Rations = "pantano_provisiones", Route = "pantano_ruta", TimoVoice = "pantano_voz_presente";
        public const string Echo = "pantano_voz_caseta", Spare = "pantano_bobina_danada", Mounted = "pantano_bobina_montada";
        public const string Off = "pantano_coro_apagado", Master = "pantano_bobina_maestra",
                            MoraHeard = "pantano_mora_escucho";
        public const string MoraPaused = "pantano_mora_pidio_pausa", TimoMap = "valdara.pantano.mapa",
                            Pier = "pantano.regreso";
        public const string MasterStamp = "pantano_sello_bobina", ProtectedStamp = "pantano_sello_archivo";
        public const string Contact = "pantano_contacto_", Pipe = "pantano_tubo_";
        public const string Shelter = "pantano.refugio.regreso";
        public const string LaboratoryEntry = "pantano.laboratorio.entrada", LaboratoryExit = "pantano.laboratorio.salida",
                            LaboratoryRoom = "pantano.laboratorio.sala", LaboratoryDial = "pantano.laboratorio.manometro",
                            LaboratoryMaster = "pantano.laboratorio.maestra";
        public static bool Has(string flag) => GameState.Reached(flag);
        public static bool TrackingSwamp => GameState.GetValue("expedicion/preferida", 0) == 1;
        public static void PreferSwamp(bool yes) => GameState.SetValue("expedicion/preferida", yes? 1f: 2f);
        public static bool Packed => Has(Lamp) && Has(Rations);
        public static bool Voices => Has(TimoVoice) && Has(Echo);
        public static bool Three(string prefix) => Has(prefix + 0) && Has(prefix + 1) && Has(prefix + 2);

        [SerializeField]
        EvidenceDefinition tapeEvidence, memoryEvidence;
        [SerializeField]
        Transform cat, timo, shutter;
        float shutterRaised;
        [SerializeField]
        Transform[] timoWalk;
        [SerializeField]
        NpcAnimator timoAnimator;
        [SerializeField]
        AudioClip timoCall, moraCall, eiraCall;
        [SerializeField]
        AudioSource voice;
        [SerializeField]
        Transform window, movingGlint;
        [SerializeField]
        Transform[] glintRoute;
        float echoUntil, ambientVoiceAt;
        bool nextVoiceAtWindow;
        string ambientVoiceCaption;
        Cutscene windowEchoFilm;
        Vector3 readerLocation;
        float nextFragmentAt;
        bool replaying;
        int playbackIndex;
        public bool Replaying => replaying;
        public bool AtTheHut => window && timo && Vector3.Distance(window.position, timo.position) < 4.8f;
        public Transform Companion => timo;
        public System.Collections.Generic.IReadOnlyList<Transform> CompanionWalk => timoWalk;
        public string Direction(Vector3 source)
        {
            var cam = Camera.main;
            if (!cam || !cat)
                return "";
            Vector3 between = source - cat.position;
            Vector3 along = Vector3.ProjectOnPlane(cam.transform.forward, Vector3.up).normalized;
            float x = Vector3.Dot(cam.transform.right, between), z = Vector3.Dot(along, between);
            if (between.sqrMagnitude < .36f)
                return "junto a ti";
            if (Mathf.Abs(x) > Mathf.Abs(z))
                return x < 0 ? "a la izquierda" : "a la derecha";
            return z > 0 ? "al fondo" : "en primer plano";
        }
        void Emit(AudioClip clip, Vector3 at)
        {
            if (!voice || !clip)
                return;
            voice.transform.position = at;
            voice.Stop();
            voice.clip = clip;
            voice.volume = .8f * GameAudio.EffectsVolume;
            voice.Play();
        }
        public void ChorusEcho(Vector3 at)
        {
            Emit(timoCall, at);
            Messages.Show("Máscaras · " + Direction(at) + " · «¿Escuchas?» El barro bajo los juncos sigue inmóvil.");
        }
        public void HearTimo(Vector3 at, bool inWindow)
        {
            Emit(timoCall, at);
            if (inWindow)
                echoUntil = Time.time + 1.35f;
            else
                TimoSpeaks();
        }
        [SerializeField]
        GameObject portableLamp, luminousRoot, masterCoil;
        Light travelLight;
        float originalLampRange;
        const string WalkProgress = "pantano/timo/pasarela";
        float walkProgress = -1f;
        float timoGestureUntil;
        float timeInListening;
        bool playingRecording;

        internal string LocalQuestion =>
            EiraExpedition.Following ? EiraExpedition.Question
            : Has(EiraExpedition.Return) && !Has(EiraExpedition.Chart) ? "Eira ha vuelto a Valdara. Encuentra a Mora junto al pozo de la plaza."
            : !Voices && !AtTheHut ? "Acompaña a Timo por la pasarela hasta la caseta."
            : TrackingLight ? LampObjective
            : !Voices && Has(Echo) ? "La voz viene de la caseta. Escucha ahora a Timo en la pasarela."
            : !Voices && Has(TimoVoice) ? "Timo está a tu lado. Alumbra la ventana de la caseta con la lámpara."
            : !Voices         ? "¿Cómo oigo a Timo en la caseta si sigue a mi lado?"
            : !Has(Recording) ? "¿Qué voces guarda la bobina dañada del rellano del laboratorio?"
            : !Has(Off)       ? "¿Qué mantiene en marcha las máscaras del Coro?"
            : !Has(Master)    ? (InLaboratory || ExteriorBench
                ? "Recoge la bobina maestra del banco de instrumentos."
                : "La presión ha bajado. Vuelve al rellano y abre la puerta del laboratorio.")
            : InLaboratory    ? "Vuelve a la pasarela por la puerta. Lira puede cotejar la bobina."
                              : "¿Coincide la bobina maestra con la copia que Lira conserva en Valdara?";

        internal string LocalTarget =>
            EiraExpedition.Following ? EiraExpedition.Target
            : Has(EiraExpedition.Return) && !Has(EiraExpedition.Chart) ? Pier
            : TrackingLight ? null
            : !Voices          ? (AtTheHut && Has(TimoVoice) ? "pantano.voz.caseta" : "pantano.voz.timo")
            : !Has(Off)      ? null
            : !Has(Master)   ? (InLaboratory || ExteriorBench ? LaboratoryMaster : LaboratoryEntry)
            : InLaboratory   ? LaboratoryExit : Pier;

        internal void SaveCheckpoint(string label)
        {
            if (gameObject.scene.name != "PantanoOlvido") return;
            var save = FindAnyObjectByType<SaveSystem>();
            if (save) save.RequestSave(label, string.Empty);
        }

        static readonly string[] Fragments = { "Mora, en la grabación: «Eira, ¿llevas mi mapa?»",
                                               "Eira, en la grabación: «Voy dejando señales, hermana».",
                                               "Eira: «Si no me encuentras, mira en la estación de refugio»." };

        public void Align(int index, Vector3 source)
        {
            string key = Contact + index;
            bool connect = !Has(key + ".puesto");
            GameState.SetFlag(key + ".puesto", connect);
            if (connect)
            {
                GameState.SetFlag(key);
                GameAudio.PlayAt(SoundKeys.DialClick, source);
                Notebook.NotePlace("Lector del Pantano · contacto " + (index + 1), Fragments[index]);
                Emit(index == 0 ? moraCall : eiraCall, source);
                Messages.Show(Fragments[index]);
            }
            else
                Messages.Show("Contacto desconectado. Su fragmento sigue en el cuaderno.");
            if (Three(Contact) && !Has(Recording))
            {
                GameState.SetFlag(Recording);
                Notebook.Record(tapeEvidence, "Tres contactos de la bobina dañada, antesala del laboratorio del Pantano");
                Notebook.NotePlace("Estación de refugio", "La fecha y la firma de la grabación discrepan del registro " +
                                                              "corregido. Eira habla con Mora de la estación.");
                Notebook.SetObjective(LocalQuestion);
            }
            StartCoroutine(SaveAfterRelease(connect));
        }

        IEnumerator SaveAfterRelease(bool connected)
        {
            // El Interactor libera al gato al salir del Tick del contacto en este mismo fotograma.
            yield return null;
            SaveCheckpoint(connected ? "Contacto asentado en el lector" : "Contacto separado del lector");
        }

        public void ReplayFragments(Vector3 source)
        {
            if (replaying)
            {
                replaying = false;
                if (voice)
                    voice.Stop();
                Messages.Show("Lector en pausa. Los fragmentos ya registrados siguen en el cuaderno.");
                return;
            }
            readerLocation = source;
            replaying = true;
            nextFragmentAt = Time.time;
            PlayNextFragment();
        }
        void PlayNextFragment()
        {
            while (playbackIndex < Fragments.Length && !Has(Contact + playbackIndex))
                playbackIndex++;
            if (playbackIndex >= Fragments.Length)
            {
                replaying = false;
                playbackIndex = 0;
                return;
            }
            int i = playbackIndex++;
            Emit(i == 0 ? moraCall : eiraCall, readerLocation);
            Messages.Show(Fragments[i]);
            nextFragmentAt = Time.time + 3.65f;
        }

        public void Verify()
        {
            if (!Has(Master) || !Has(MasterStamp) || !Has(ProtectedStamp))
                return;
            GameState.SetFlag(Memory);
            GameState.SetFlag(Detector);
            Notebook.Record(memoryEvidence, "Bobina maestra del Pantano y registro de Lira en su armario aislado");
            Notebook.NotePlace("Detector de Timo", "La bobina maestra reconoce las pulsaciones pendientes del archivo. " +
                                                       "Una orden puede interrumpirse antes de cumplirse.");
            string next = Has("testimonio_cambio")
                              ? "Mora espera en la plaza para escuchar a Eira."
                              : "Mora espera en la plaza. La pista de Cambio sigue en el plano del Jardín.";
            Notebook.SetObjective(next);
            Messages.Show("Lira: «Las firmas coinciden. Registrar una vida nunca dio permiso para reemplazarla».");
        }

        // La escalera central y la terraza tienen barandas independientes. La junta
        // de 55 cm dejaba salir por detrás de la baranda sur del conducto oriental.
        void SecureChorusStairs()
        {
            var a = new Vector3(-2.729f, 1.29f, 19.688f);
            var b = new Vector3(-2.334f, 1.29f, 20.073f);
            var rail = new GameObject("Unión de la baranda este del Coro").transform;
            rail.SetPositionAndRotation((a + b) * .5f, Quaternion.LookRotation(b - a));
            rail.SetParent(transform, true);
            rail.gameObject.AddComponent<BoxCollider>().size = new Vector3(.14f, 1.18f, (b - a).magnitude + .12f);
        }

        Vector3 DryLanding(Vector3 from)
        {
            // No se concede acceso al Coro, al laboratorio ni a un tramo de la escolta por caer.
            // El centro está fuera del alcance de los tres chorros y deja libre la escalera.
            if (Has(Recording) && from.x > -12f && from.x < 1f && from.z > 18.5f && from.z < 30f)
                return new Vector3(-3.20f, .92f, 20.35f);
            if (Voices)
                foreach (Transform point in transform)
                    if (point.name == "Tablas secas del refugio") return point.position;
            return new Vector3(-6.072f, .04f, -16.083f);
        }

        static bool hasSunkenPassage;
        void Awake()
        {
            if (gameObject.scene.name == "PantanoOlvido")
            {
                SecureChorusStairs();
                // La pasarela más baja está a y=0. La sala del laboratorio está a y=8.
                var saves = FindAnyObjectByType<SaveSystem>();
                if (saves) saves.SetFallRecovery(-.15f, DryLanding);
            }
            if (portableLamp && portableLamp.TryGetComponent(out travelLight))
                originalLampRange = travelLight.range;
            // SaveSystem recoloca al gato en Start, antes de la primera evaluación de cámara.
            // Al llegar desde Valdara la marca Started se escribe más tarde, en RegionPassage.Start.
            if (gameObject.scene.name == "PantanoOlvido" && Has(Assignment) && Has("nara_rutas_leidas"))
                MountLaboratory();
            if (gameObject.scene.name != "Valdara")
                return;
            hasSunkenPassage = false;
            foreach (var passage in FindObjectsByType<RegionPassage>(FindObjectsInactive.Include))
                if (passage.PersistentId == "valdara.ruta_sumergida")
                {
                    hasSunkenPassage = true;
                    break;
                }
        }

        public static bool TryVillageGuide(bool inLibrary, out string question, out string target) =>
            TryVillageGuide(inLibrary, out question, out target, out _);

        /// <summary>Con paso exacto (<paramref name="step"/>) cuando la pregunta lo necesita: lo muestra el aviso retardado.</summary>
        public static bool TryVillageGuide(bool inLibrary, out string question, out string target, out string step)
        {
            question = null;
            target = null;
            step = null;
            if (!Has("nara_rutas_leidas"))
                return false;
            if (Has(Master) && !Has(Memory))
            {
                question = "¿Concuerda la firma de la bobina con el registro protegido de Lira?";
                target = !inLibrary             ? "valdara.biblioteca.entrada"
                         : !Has(MasterStamp)    ? "valdara.pantano.firma_bobina"
                         : !Has(ProtectedStamp) ? "valdara.pantano.firma_archivo"
                                                : "valdara.pantano.registro";
            }
            else if (Has(Memory))
            {
                if (!Has(MoraHeard))
                {
                    question = "¿Qué reconoce Mora cuando vuelve a oír a Eira?";
                    target = inLibrary ? "valdara.biblioteca.salida" : "valdara.pantano.mora";
                }
                else if (!Has("testimonio_cambio") && !Has(GardenPassage.Started))
                {
                    // El viaje al Jardín sale por el arco de raíces bajo el árbol de Lira; dentro, el paso es salir.
                    question = "¿Qué otra pista dejó Nara en la flor dorada del plano de Lira?";
                    step = inLibrary ? "Sal por la puerta: el plano de Lira señala el arco bajo su árbol."
                                     : "Cruza el arco de raíces bajo el árbol de Lira: la flor dorada del plano lo señala.";
                    target = inLibrary ? "valdara.biblioteca.salida" : GardenPassage.Map;
                }
                else if (Has("testimonio_cambio") && hasSunkenPassage && !Has("sumergida_llegada"))
                {
                    bool marked = Has("valdara.carta_boyas");
                    question = marked ? "¿Qué han marcado las boyas en la ribera de la biblioteca?"
                                      : "¿Qué muestran juntos Cambio y Memoria? Lira guarda la carta de las boyas en el " +
                                        "librero izquierdo.";
                    target = marked ? (inLibrary ? "valdara.biblioteca.salida" : "valdara.ruta_sumergida")
                                    : (inLibrary ? "valdara.carta_boyas" : "valdara.biblioteca.entrada");
                }
            }
            else if (TrackingSwamp || Has("testimonio_cambio") || Has(Assignment) && !Has(Route))
            {
                if (inLibrary)
                {
                    question = "Timo prepara la expedición en el taller del alambique, al nordeste del pozo.";
                    target = "valdara.biblioteca.salida";
                }
                else if (!Has(Assignment))
                {
                    question = "¿Qué sabe Timo de las voces del Pantano? Trabaja junto al alambique.";
                    target = "valdara.pantano.timo";
                }
                else if (!Packed)
                {
                    question = "¿Qué hace falta para cruzar la niebla y volver al taller?";
                    target = Has(Lamp) ? "valdara.pantano.provisiones" : "valdara.pantano.lampara";
                }
                else
                {
                    question = "La carta de Timo sitúa el laboratorio y los refugios del Pantano.";
                    target = Has(Route) ? TimoMap : "valdara.pantano.refugios";
                }
            }
            return question != null;
        }

        public void Report(Vector3 at)
        {
            if (Has(MoraHeard) && Has(Recording) && !Has(EiraExpedition.Trail))
            {
                GameState.SetFlag(EiraExpedition.Trail);
                Notebook.NotePlace("Las dos figuras del mapa", "El dibujo de Mora repite dos figuras y un poste con dos muescas. La ficha protegida del turno lleva el nombre de Eira. Su voz en la bobina indica la estación de refugio.");
                Messages.Show("Mora: «Eira. Mi hermana. La segunda figura era ella. Busca las dos muescas en la pasarela del Pantano, antes de la caseta».");
                return;
            }
            if (playingRecording)
            {
                PauseRecording();
                return;
            }
            if (Has(MoraPaused) && !Has(MoraHeard))
            {
                GameState.SetFlag(MoraHeard);
                Emit(eiraCall, at);
                Notebook.NotePlace("Mora y Eira", "Al volver a oír «Voy dejando señales», Mora recuerda el mapa abierto " +
                                                      "en el suelo de la estación. No sabe aún en qué momento ocurrió.");
                Notebook.SetObjective(Has("testimonio_cambio")
                                          ? "Compara los dos testimonios para partir a la Aldea Sumergida."
                                          : "En la biblioteca espera la pista del Jardín del Último Atardecer.");
                Messages.Show("Mora: «No sé dónde está este recuerdo. Pero sé que me hace falta. ¿Miramos juntos estas dos figuras de mi mapa?».");
                return;
            }
            Emit(eiraCall, at);
            timeInListening = 0;
            playingRecording = true;
            Messages.Show("La grabación de Eira: «Voy dejando señales, hermana». Puedes detenerla.");
        }

        void PauseRecording()
        {
            playingRecording = false;
            if (voice)
                voice.Stop();
            GameState.SetFlag(MoraPaused);
            Messages.Show(
                "Mora: «Espera. Esa expresión… Déjala aquí un momento». Puedes hablar con ella cuando esté lista.");
        }

        // Solo se solicita al accionar la palanca. Las partidas que ya descargaron el Coro
        // restituyen la puerta abierta sin arrancar un plano al cargar.
        internal void ShowDischarge(Transform lever)
        {
            if (!lever || !traveller || !outsideLanding) return;
            var film = Cutscene.CreateManual(gameObject, "pantano.corto.descarga_del_coro", traveller);
            Vector3 front = Vector3.ProjectOnPlane(traveller.transform.position - lever.position, Vector3.up).normalized;
            if (front.sqrMagnitude < .1f) front = Vector3.back;
            film.Steps.Add(new CutsceneStep {
                kind = CutsceneStepKind.Shot, frame = CutsceneFrame.Follow, target = lever,
                from = front * 1.65f + Vector3.Cross(Vector3.up, front) * .65f + Vector3.up * 1.05f,
                lookAt = Vector3.up * .05f, fieldOfView = 43f, blend = .18f, stillWhenReduced = true
            });
            var outward = outsideLanding.forward;
            film.Steps.Add(new CutsceneStep {
                kind = CutsceneStepKind.Shot, start = 1.25f, frame = CutsceneFrame.Follow, target = outsideLanding,
                from = outward * 3.2f + outsideLanding.right * .85f + Vector3.up * 1.45f,
                lookAt = -outward * .45f + Vector3.up * .78f, fieldOfView = 49f, stillWhenReduced = true
            });
            film.Steps.Add(new CutsceneStep {
                kind = CutsceneStepKind.Line, start = 1.28f, seconds = 2.65f, speaker = "Timo",
                text = "Escucha… Han callado. Ya podemos entrar por la escalera."
            });
            film.Steps.Add(new CutsceneStep { kind = CutsceneStepKind.ReturnToGame, start = 4f, seconds = .65f });
            film.Play();
        }

        public void ReadPendingOrder(Vector3 source)
        {
            Notebook.NotePlace("Una orden sin ejecutar", "La aguja anuncia un golpe antes de que vibre el junco. La orden " +
                                                             "es una previsión, y el pulso puede interrumpirla.");
            GameState.SetFlag("pantano_orden_observada");
            GameAudio.PlayAt(SoundKeys.DialClick, source);
            Messages.Show("Timo: «Mira. La orden ya está en la aguja y las máscaras aún están quietas. Esa descarga " +
                          "todavía se puede impedir».");
        }

        public string MoraPrompt => Has(MoraHeard) && Has(Recording) && !Has(EiraExpedition.Trail)
                                    ? "Cotejar el dibujo de Mora con la bobina y la ficha protegida"
                                    : playingRecording                     ? "Pausar la grabación de Eira"
                                    : Has(MoraPaused) && !Has(MoraHeard) ? "Escuchar lo que Mora recuerda"
                                                                         : "Reproducir la voz de Eira con Mora";
        public void TimoSpeaks()
        {
            timoGestureUntil = Time.time + 2f;
            timoAnimator?.SetTalking(true);
        }

        CameraDirector laboratoryCamera;
        CameraZone laboratoryZone;
        Transform laboratory, insideLanding, outsideLanding;
        CatMotor traveller;
        bool crossing, recoverInteriorSave;
        internal bool ExteriorBench { get; private set; }
        static readonly (string label, Vector3 origin) WorkshopSite = ("Sala de las bobinas", new Vector3(80, 8, 0));

        public bool InLaboratory => laboratoryZone && laboratoryZone.isActiveAndEnabled &&
                                    laboratoryZone.Contains(cat.position, false);
        internal bool LaboratoryReady => !crossing && laboratoryCamera && laboratoryCamera.CanInspect &&
                                         traveller && !traveller.IsLocked && !traveller.IsBusy;

        internal void CrossLaboratory(bool leave)
        {
            if (!LaboratoryReady || leave != InLaboratory || (!leave && !Has(Off))) return;
            StartCoroutine(Cross());

            IEnumerator Cross()
            {
                crossing = true;
                try
                {
                    laboratory.gameObject.SetActive(true);
                    GameAudio.PlayAt(SoundKeys.DoorOpen, cat.position);
                    yield return TravelArrival.Cross(traveller, laboratoryCamera, leave ? outsideLanding : insideLanding, this);
                    if (InLaboratory != leave)
                    {
                        GameAudio.PlayAt(SoundKeys.DoorClose, cat.position);
                        Notebook.SetObjective(LocalQuestion);
                    }
                }
                finally
                {
                    crossing = false;
                    if (laboratory) laboratory.gameObject.SetActive(InLaboratory);
                }
            }
        }

        static readonly string[] WorkshopModels = {
            "Tabla_Ponton_B", "Durmiente", "Pilote_Atado", "Cadran_De_Presion", "Indice_Grabado",
            "Lector_Tres", "Auricular_De_Timon", "Candil_De_Orilla", "Brazo_De_Descarga",
            "Asiento_Contacto_1", "Asiento_Contacto_2"
        };

        // Blender distingue duplicados con .001, .002, etc. Se conservan los índices reales como _1 y _2.
        static string KitName(string name)
        {
            int i = name.Length - 4;
            return i > 0 && name[i] == '.' && char.IsDigit(name[i+1]) && char.IsDigit(name[i+2]) &&
                   char.IsDigit(name[i+3]) ? name.Substring(0, i) : name;
        }

        static bool UsableModel(MeshFilter filter)
        {
            if (!filter || !filter.sharedMesh || filter.sharedMesh.vertexCount == 0 ||
                filter.sharedMesh.subMeshCount == 0 || !filter.TryGetComponent<MeshRenderer>(out var renderer))
                return false;
            var materials = renderer.sharedMaterials;
            return materials.Length >= filter.sharedMesh.subMeshCount &&
                   System.Array.TrueForAll(materials, m => m && m.shader);
        }

        // No crear umbrales ni sacar el banco de su ubicación original hasta comprobar todas las fuentes.
        string CheckWorkshop(Transform facade, Transform bench, Dictionary<string,MeshFilter> pieces)
        {
            if (!traveller || !laboratoryCamera) return "gato o director de cámara";
            if (!facade || !UsableModel(facade.GetComponent<MeshFilter>())) return "Laboratorio_Humedal";
            if (!bench || !bench.TryGetComponent<SwampStation>(out var pickup) || pickup.PersistentId != LaboratoryMaster)
                return "estación de la bobina maestra";
            if (!UsableModel(masterCoil.GetComponentInChildren<MeshFilter>(true))) return "Bobina_De_Registro";
            if (!shutter || !UsableModel(shutter.GetComponentInChildren<MeshFilter>(true))) return "Resguardo_Interior";
            foreach (var filter in transform.parent.GetComponentsInChildren<MeshFilter>(true))
            {
                var mesh = filter.sharedMesh;
                if (!mesh) continue;
                string raw = mesh.name, key = KitName(raw);
                if (System.Array.IndexOf(WorkshopModels, key) < 0) continue;
                if (pieces.TryGetValue(key, out var found) && (raw != key || found.sharedMesh.name == key)) continue;
                if (!UsableModel(filter)) continue;
                if (key is "Tabla_Ponton_B" or "Durmiente" or "Pilote_Atado")
                {
                    var size = mesh.bounds.size;
                    if (!(size.x > 0 && size.y > 0 && size.z > 0)) continue;
                }
                pieces[key] = filter;
            }
            return System.Array.Find(WorkshopModels, key => !pieces.ContainsKey(key));
        }

        void MountLaboratory()
        {
            traveller = cat ? cat.GetComponent<CatMotor>() : null;
            laboratoryCamera = FindAnyObjectByType<CameraDirector>();
            var bench = masterCoil ? masterCoil.transform.parent : null;
            var facade = transform.parent ? transform.parent.Find("Hitos y construcciones/Laboratorio_Humedal") : null;
            var pieces = new Dictionary<string,MeshFilter>();
            string missing = CheckWorkshop(facade, bench, pieces);
            var threshold = facade ? facade.position : Vector3.zero;
            if (missing == null)
            {
                var stairs = transform.parent.Find("Pisable/Cinta-escalera-laboratorio");
                if (stairs && stairs.TryGetComponent<Collider>(out var tread) &&
                    tread.Raycast(new Ray(threshold + Vector3.up * 3f, Vector3.down), out var hit, 6f))
                    threshold.y = hit.point.y;
                else missing = "la superficie de la escalera del laboratorio";
            }
            if (missing != null)
            {
                ExteriorBench = recoverInteriorSave = true;
                Debug.LogWarning("[Pantano C06.04] No se montó el laboratorio. Falta la referencia, malla o material de " +
                                 missing + ". Se conserva el banco de la escalera tras la descarga del Coro.", this);
                return;
            }
            var outward = -facade.forward;

            Transform At(Transform parent, string label, Vector3 local)
            {
                var t = new GameObject(label).transform;
                t.SetParent(parent, false);
                t.localPosition = local;
                return t;
            }

            // Los goznes forman parte del modelo exterior. El picaporte queda delante de su plano
            // y la llegada en el eje de la escalera, nunca detrás de la fachada.
            var door = At(transform, "Umbral del laboratorio", transform.InverseTransformPoint(
                threshold + outward * .17f + Vector3.up * .61f));
            SwampStation.Door(door, this, false);
            // El aro sobresale 17 cm. Hay que dejar sitio también para la cápsula y su margen.
            // TravelArrival encuentra el suelo de la rampa unos 22 cm por debajo del umbral.
            outsideLanding = At(transform, "Descanso de la escalera", transform.InverseTransformPoint(
                threshold + outward * .50f + Vector3.up * .03f));
            outsideLanding.rotation = Quaternion.LookRotation(outward);

            // La envolvente del edificio está cerrada. La sala usa la misma escena y un origen
            // fijo, como la casa del relojero. El guardado normal conserva los pies y la cámara.
            laboratory = At(transform, WorkshopSite.label, WorkshopSite.origin);
            var volume = laboratory.gameObject.AddComponent<BoxCollider>();
            volume.center = Vector3.up * 1.34f;
            volume.size = new Vector3(5.9f, 3.6f, 5.9f);
            volume.isTrigger = true;
            laboratoryZone = laboratory.gameObject.AddComponent<CameraZone>();
            laboratoryZone.ConfigureInterior(LaboratoryRoom, 10f);
            insideLanding = At(laboratory, "Recepción del laboratorio", new Vector3(1.43f, .03f, -.68f));
            insideLanding.localRotation = Quaternion.Euler(0,-31,0);
            SwampStation.Door(At(laboratory, "Picaporte de regreso", new Vector3(2.47f,.60f,-.43f)), this, true);

            // El mismo banco, el mismo identificador y la misma cubierta. No queda otro punto
            // de recogida en el desembarco ni se concede el sello del cotejo de la biblioteca.
            bench.SetParent(laboratory, false);
            bench.localPosition = new Vector3(.40f, .62f, 1.58f);
            bench.localRotation = Quaternion.identity;
            masterCoil.SetActive(!Has(Master));
            MakeWorkshop(facade, pieces, At);
            GardenMarshInteriorArt.Install(laboratory, false);

            var gauge = At(laboratory, "Leer la presión", new Vector3(-1.64f, .82f, 1.46f));
            var stand = At(laboratory, "Ante el manómetro", new Vector3(-1.64f, .025f, .67f));
            var dial = gauge.gameObject.AddComponent<InspectionPoint>();
            dial.ConfigureInterior(LaboratoryDial, "el manómetro", "La presión del Coro",
                "La aguja se ha detenido en el tope. Las barras de cobre están levantadas y la mesa ha quedado libre.",
                stand, gauge);
        }

        // Las tablas biseladas, los postes, la cantería y los instrumentos proceden de esta
        // escena. Se comparten mallas y materiales. Las colisiones las dan el suelo y los muebles.
        void MakeWorkshop(Transform facade, Dictionary<string,MeshFilter> pieces,
                          System.Func<Transform,string,Vector3,Transform> at)
        {
            // PMat traduce algunos nombres del FBX. Sin acabado opcional se usa la paleta validada de la pieza.
            var surfaces = facade.GetComponent<MeshRenderer>().sharedMaterials;
            Material Finish(string name, string alias = null) =>
                System.Array.Find(surfaces, m => KitName(m.name) == name || KitName(m.name) == alias);
            var stone = Finish("PiedraCalida");
            var slate = Finish("SillarCoro");
            var amber = Finish("Farol ámbar", "LuzPantano");
            var wood = Finish("Madera oscura", "MaderaHumeda");
            var metal = Finish("Metal gris", "MetalPantano");
            var room = laboratory;

            Transform Model(string key, Vector3 pos, Quaternion rotation, Vector3 size, Material finish = null)
            {
                var src = pieces[key];
                var t = at(room, key, pos);
                var mesh = t.gameObject.AddComponent<MeshFilter>().sharedMesh = src.sharedMesh;
                var renderer = t.gameObject.AddComponent<MeshRenderer>();
                var palette = src.GetComponent<MeshRenderer>().sharedMaterials;
                if (finish) for (int i = 0; i < palette.Length; i++) palette[i] = finish;
                renderer.sharedMaterials = palette;
                t.localRotation = rotation;
                if (size != Vector3.zero)
                {
                    var bounds = mesh.bounds;
                    t.localScale = new Vector3(size.x/bounds.size.x, size.y/bounds.size.y, size.z/bounds.size.z);
                    t.localPosition -= rotation * Vector3.Scale(bounds.center, t.localScale);
                }
                return t;
            }
            Transform Board(Vector3 pos, Vector3 size, Material finish = null, float yaw = 0, float tilt = 0)
                => Model("Tabla_Ponton_B", pos, Quaternion.Euler(tilt,yaw,0), size, finish);
            void Timber(Vector3 pos, Vector3 size, float roll = 0)
                => Model("Durmiente", pos, Quaternion.Euler(0,0,roll), size, wood);
            void Solid(string label, Vector3 center, Vector3 size)
            {
                var box = at(room,label,center).gameObject.AddComponent<BoxCollider>();
                box.size = size;
            }
            void LightAt(Vector3 point, Color tint, float strength, float range)
            {
                var lamp = at(room,"Luz de banco",point).gameObject.AddComponent<Light>();
                lamp.type = LightType.Point;
                lamp.shadows = LightShadows.None;
                lamp.color = tint;
                lamp.intensity = strength;
                lamp.range = range;
            }
            Solid("Suelo del laboratorio",new Vector3(0,-.09f,0),new Vector3(5.65f,.18f,5.65f));
            Board(new Vector3(0,-.115f,0),new Vector3(5.79f,.07f,5.79f),wood);
            for (int row=0; row<18; row++)
            {
                float seam = (row%3-1)*.67f;
                float z = (row-8.5f)*.32f;
                Board(new Vector3((seam-2.88f)/2,-.035f,z),new Vector3(2.88f+seam,.07f,.325f),row%3==1?wood:null);
                Board(new Vector3((seam+2.88f)/2,-.035f,z),new Vector3(2.88f-seam,.07f,.325f),row%3==2?wood:null,180);
            }
            for (int side=0; side<4; side++)
            {
                var frame = Quaternion.Euler(0,90*side,0);
                var center = frame*new Vector3(0,1.46f,2.87f);
                Solid("Muro del laboratorio",center,side%2==0?new Vector3(5.83f,3,.18f):new Vector3(.18f,3,5.83f));
                // Piedra malva hasta el alféizar, revoco cálido arriba y cerchas a la vista.
                Board(center,new Vector3(5.88f,.18f,3.1f),stone,90*side,-90);
                for (int row=0; row<3; row++)
                    for (int k=0; k<5; k++)
                        Board(frame*new Vector3((k-2)*1.15f,(row+.5f)*.24f,2.735f),
                            new Vector3(1.15f,.095f,.24f),slate,90*side,-90);
                foreach (float h in new[]{.76f,2.56f})
                    Board(frame*new Vector3(0,h,2.68f),new Vector3(5.65f,.125f,.16f),wood,90*side);
                foreach (float x in new[]{-2.64f,-1.23f,1.23f})
                    Model("Pilote_Atado",frame*new Vector3(x,1.4f,2.67f),frame,new Vector3(.19f,2.85f,.19f));
            }
            Board(new Vector3(0,2.96f,0),new Vector3(5.82f,.12f,5.82f),wood);
            foreach (float z in new[]{-1.95f,0,1.95f})
            {
                Timber(new Vector3(0,2.65f,z),new Vector3(5.57f,.21f,.16f));
                foreach(int side in new[]{-1,1})
                    Timber(new Vector3(side*2.19f,2.19f,z),new Vector3(1.36f,.13f,.13f),side*43);
            }

            // Ventanas altas con travesaños de hierro y el color de la luz de la fachada.
            foreach (int side in new[]{-1,1})
            {
                float x = side*1.92f;
                Board(new Vector3(x,1.64f,2.64f),new Vector3(.89f,.06f,1.19f),amber,0,-90);
                foreach (float dx in new[]{-.46f,0,.46f})
                    Board(new Vector3(x+dx,1.64f,2.57f),new Vector3(.067f,.08f,1.34f),metal,0,-90);
                foreach (float h in new[]{1.02f,1.71f,2.26f})
                    Timber(new Vector3(x,h,2.56f),new Vector3(1.01f,.09f,.11f));
            }
            // A la derecha, las mismas dos hojas y el aro de latón que dan a la pasarela.
            for (int n=0;n<6;n++)
                Board(new Vector3(2.565f,.83f,-.43f+(n-2.5f)*.18f),new Vector3(1.67f,.125f,.18f),
                      n%2==0?wood:null).Rotate(0,0,90,Space.Self);
            foreach (float h in new[]{.23f,1.32f,1.71f})
                Board(new Vector3(2.48f,h,-.43f),new Vector3(1.13f,.09f,.085f),metal,90);
            Model("Brazo_De_Descarga",new Vector3(2.42f,.55f,-.48f),Quaternion.Euler(0,90,0),Vector3.zero);
            Solid("Hojas de la puerta",new Vector3(2.68f,.85f,-.43f),new Vector3(.23f,1.7f,1.12f));

            // Dos puestos separados. El índice sin presión se puede leer incluso después de retirar la bobina.
            foreach (float x in new[]{-1.64f,.40f})
            {
                Solid("Banco de instrumentos",new Vector3(x,.31f,1.75f),new Vector3(1.43f,.62f,.74f));
                for (int r=0; r<3; r++)
                    Board(new Vector3(x,.56f,1.48f+r*.264f),new Vector3(1.52f,.12f,.27f));
                foreach (float dx in new[]{-.56f,.56f})
                    foreach(float z in new[]{1.49f,2.00f})
                        Model("Pilote_Atado",new Vector3(x+dx,.27f,z),Quaternion.identity,new Vector3(.13f,.56f,.13f));
                Timber(new Vector3(x,.41f,1.49f),new Vector3(1.28f,.13f,.11f));
                Model("Candil_De_Orilla",new Vector3(x+.53f,1.13f,1.98f),Quaternion.Euler(0,167,0),Vector3.zero);
            }
            // La guía sujeta el resguardo de cobre una vez alzado.
            foreach (float x in new[]{.11f,.69f})
                Model("Durmiente",new Vector3(x,1.15f,1.43f),Quaternion.Euler(0,0,90),new Vector3(1.07f,.062f,.065f),metal);
            Model("Durmiente",new Vector3(.40f,1.66f,1.43f),Quaternion.identity,new Vector3(.68f,.088f,.082f),metal);
            var tilt = Quaternion.Euler(-67,0,0);
            var dial = new Vector3(-1.64f,.705f,1.74f);
            Model("Cadran_De_Presion",dial,tilt,Vector3.zero);
            Model("Indice_Grabado",dial+tilt*Vector3.up*.316f,tilt*Quaternion.Euler(0,-35,0),Vector3.zero);
            Model("Auricular_De_Timon",new Vector3(-2.08f,.62f,1.66f),Quaternion.identity,Vector3.zero);
            Model("Lector_Tres",new Vector3(.36f,.62f,1.98f),Quaternion.identity,Vector3.zero);
            for(int i=0;i<2;i++)
                Model("Asiento_Contacto_"+(i+1),new Vector3(-.11f,.62f,1.51f+.27f*i),Quaternion.identity,Vector3.zero);
            LightAt(new Vector3(.50f,1.54f,1.35f),new Color(1,.68f,.33f),2.40f,3.55f);
            LightAt(new Vector3(-1.61f,1.58f,1.42f),new Color(.57f,.78f,1f),1.58f,3.15f);
        }

        [SerializeField]
        ElBosque.Interaction.Examinable[] previewInspections;
        [SerializeField]
        GameObject oldTimo;
        void Start()
        {
            if (gameObject.scene.name == "Valdara") EiraWellReunion.Install(this);
            if (gameObject.scene.name == "PantanoOlvido")
            {
                bool active = Has(Assignment) && Has("nara_rutas_leidas");
                if (oldTimo)
                    oldTimo.SetActive(!active);
                foreach (var sample in previewInspections)
                    if (sample)
                        sample.enabled = !active;
                if (!active)
                {
                    foreach (Transform prop in transform)
                        prop.gameObject.SetActive(false);
                    if (portableLamp)
                        portableLamp.SetActive(false);
                    enabled = false;
                    return;
                }
                FitWindow();
                EiraExpedition.Mount(this);
                Notebook.SetObjective(LocalQuestion);
            }
            shutterRaised = Has(Off) ? 1f : 0f;
        }
        void RestoreCompanion()
        {
            int last = timoWalk.Length - 1;
            walkProgress = GameState.GetValue(WalkProgress, -1f);
            if (walkProgress < 0f)
            {
                // En las partidas antiguas cualquiera de las dos voces acredita la llegada.
                walkProgress = Has(TimoVoice) || Has(Echo) ? last : 0f;
                if (walkProgress == 0f && Vector3.Distance(cat.position, timoWalk[0].position) >= 5f)
                {
                    // Sin una voz registrada, recuperar solo el trecho de pasarela donde se guardó el gato.
                    float nearest = 2.5f * 2.5f;
                    for (int i = 0; i < last; i++)
                    {
                        Vector3 start = timoWalk[i].position, segment = timoWalk[i + 1].position - start;
                        if (segment.sqrMagnitude < .0001f) continue;
                        float along = Mathf.Clamp01(Vector3.Dot(cat.position - start, segment) / segment.sqrMagnitude);
                        float distance = (cat.position - (start + segment * along)).sqrMagnitude;
                        if (distance >= nearest) continue;
                        nearest = distance;
                        walkProgress = i + along;
                    }
                }
            }
            walkProgress = Mathf.Clamp(walkProgress, 0f, last);
            int step = Mathf.FloorToInt(walkProgress);
            Vector3 from = timoWalk[step].position, to = timoWalk[Mathf.Min(step + 1, last)].position;
            Vector3 facing = to - from;
            if (step == last && step > 0) facing = from - timoWalk[step - 1].position;
            timo.SetPositionAndRotation(Vector3.Lerp(from, to, walkProgress - step),
                facing.sqrMagnitude > .0001f ? Quaternion.LookRotation(facing) : timoWalk[step].rotation);
            GameState.SetValue(WalkProgress, walkProgress);
            Notebook.SetObjective(LocalQuestion);
        }
        void Update()
        {
            // Esperar a que SaveSystem y la llegada entre regiones sitúen al gato en Start.
            if (walkProgress < 0f && timo && cat && timoWalk.Length > 0) RestoreCompanion();
            // SaveSystem aplica los pies en Start. Si se cargó dentro de una sala que ya no puede
            // montarse, devolver al mismo punto de la escalera que emplea la prueba con mando.
            if (recoverInteriorSave)
            {
                recoverInteriorSave = false;
                if (traveller && (transform.InverseTransformPoint(cat.position) - WorkshopSite.origin).sqrMagnitude < 25f)
                {
                    traveller.Teleport(new Vector3(7.56f,1.41f,10.56f), Quaternion.Euler(0,31,0));
                    if (laboratoryCamera) laboratoryCamera.EncuadrarPosicionGuardada(null);
                    Messages.Show("La sala no está disponible. Estás junto al banco de la escalera del laboratorio.");
                }
            }
            // La posición guardada ya ha sido aplicada en Start. Fuera de la sala no se
            // mantienen luces, geometría ni inspecciones activas en el mapa exterior.
            if (laboratory && laboratory.gameObject.activeSelf && !crossing && !InLaboratory)
                laboratory.gameObject.SetActive(false);
            if (Has("pantano_mapa_elegido"))
            {
                PreferSwamp(true);
                GameState.SetFlag("pantano_mapa_elegido", false);
            }
            if (Has("jardin_mapa_elegido"))
            {
                PreferSwamp(false);
                GameState.SetFlag("jardin_mapa_elegido", false);
            }
            if (Time.timeScale == 0)
                return;
            if (replaying && Time.time >= nextFragmentAt)
                PlayNextFragment();
            FollowLight();
            // El corto se encola antes de tomar la cámara. Ambas voces quedan a cargo de sus subtítulos.
            bool narratingWindow = windowEchoFilm && (!windowEchoFilm.HasPlayed || windowEchoFilm.IsPlaying);
            if (!narratingWindow && !TrackingLight && !(laboratoryCamera && laboratoryCamera.CinematicActive) && window && timo && cat && !Voices && Vector3.Distance(window.position, cat.position) < 3.4f && AtTheHut &&
                Time.time >= ambientVoiceAt)
            {
                Vector3 caller = nextVoiceAtWindow ? window.position : timo.position;
                HearTimo(caller, nextVoiceAtWindow);
                ambientVoiceCaption = (nextVoiceAtWindow ? "Ventana" : "Timo") + " · " + Direction(caller) + " · «¿Escuchas?»";
                Messages.Show(ambientVoiceCaption);
                nextVoiceAtWindow = !nextVoiceAtWindow;
                ambientVoiceAt = Time.time + 4.6f;
            }
            if (movingGlint && glintRoute.Length >= 2)
            {
                bool show = SampleWindowLight(out float fraction);
                bool pair = show && ElBosque.Vfx.Vfx.ReducedMotion;
                if (secondGlint && secondGlint.gameObject.activeSelf != pair) secondGlint.gameObject.SetActive(pair);
                if (movingGlint.gameObject.activeSelf != show) movingGlint.gameObject.SetActive(show);
                if (show)
                {
                    float along = fraction * (glintRoute.Length - 1);
                    int i = Mathf.Min(Mathf.FloorToInt(along), glintRoute.Length - 2);
                    movingGlint.position = Vector3.Lerp(glintRoute[i].position, glintRoute[i + 1].position, along - i);
                }
            }
            if (playingRecording && (timeInListening += Time.deltaTime) >= 4f)
                PauseRecording();
            if (voice && voice.isPlaying)
                voice.volume = .8f * GameAudio.EffectsVolume;
            if (portableLamp && portableLamp.activeSelf != Has(Lamp))
                portableLamp.SetActive(Has(Lamp));
            if (travelLight && portableLamp.activeSelf)
            {
                float range = TimoMachineQuest.Rewarded ? originalLampRange * 1.8f : originalLampRange;
                if (!Mathf.Approximately(travelLight.range, range)) travelLight.range = range;
            }
            if (luminousRoot)
            {
                bool lit = Has(Echo) || TrackingLight;
                if (luminousRoot.activeSelf != lit) luminousRoot.SetActive(lit);
            }
            if (masterCoil && masterCoil.activeSelf != !Has(Master))
                masterCoil.SetActive(!Has(Master));
            if (shutter)
            {
                shutterRaised = Mathf.MoveTowards(shutterRaised, Has(Off) ? 1 : 0, Time.deltaTime * 1.55f);
                shutter.localPosition = Vector3.up * (.08f + .59f * Mathf.SmoothStep(0, 1, shutterRaised));
            }
            if (timoGestureUntil > 0 && Time.time >= timoGestureUntil)
            {
                timoAnimator?.SetTalking(false);
                timoGestureUntil = 0;
            }
            if (!timo || !cat || timoWalk.Length == 0)
                return;
            int leg = Mathf.FloorToInt(walkProgress);
            float distance = Vector3.Distance(timo.position, cat.position);
            bool moving = leg + 1 < timoWalk.Length && distance < 5;
            if (moving)
            {
                bool wasAtHut = AtTheHut;
                Vector3 start = timoWalk[leg].position, next = timoWalk[leg + 1].position;
                Vector3 direction = next - start;
                float length = direction.magnitude;
                if (length > .001f)
                {
                    float speed = timoAnimator ? timoAnimator.LimitSpeed(2.2f) : 2.2f;
                    walkProgress = Mathf.MoveTowards(walkProgress, leg + 1, speed * Time.deltaTime / length);
                    timo.rotation =
                        Quaternion.RotateTowards(timo.rotation, Quaternion.LookRotation(direction), 250 * Time.deltaTime);
                }
                else walkProgress = leg + 1;
                timo.position = Vector3.Lerp(start, next, walkProgress - leg);
                GameState.SetValue(WalkProgress, walkProgress);
                if (!wasAtHut && AtTheHut && !Voices) Notebook.SetObjective(LocalQuestion);
            }
            timoAnimator?.SetMoving(moving);
        }
    }
}
