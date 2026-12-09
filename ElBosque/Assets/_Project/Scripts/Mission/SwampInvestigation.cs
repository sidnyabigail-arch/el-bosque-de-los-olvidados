using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Pruebas del laboratorio del Pantano. Los contactos se pueden alinear por cualquier orden y volver a
    /// escuchar.</summary>
    public sealed class SwampInvestigation : MonoBehaviour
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
        int leg;
        float timoGestureUntil;
        float timeInListening;
        bool playingRecording;

        public static string LocalQuestion =>
            !Voices           ? "¿Cómo oigo a Timo en la caseta si sigue a mi lado?"
            : !Has(Recording) ? "¿Qué voces guarda la bobina dañada del rellano del laboratorio?"
            : !Has(Off)       ? "¿Qué mantiene en marcha las máscaras del Coro?"
            : !Has(Master)    ? "¿Qué firma conserva la bobina de la sala interior?"
                              : "¿Coincide la bobina maestra con la copia que Lira conserva en Valdara?";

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

        static bool hasSunkenPassage;
        void Awake()
        {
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

        public static bool TryVillageGuide(bool inLibrary, out string question, out string target)
        {
            question = null;
            target = null;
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
                    question = "Lira conserva la otra pista de Nara en el plano de la flor dorada.";
                    target = inLibrary ? GardenPassage.Map : "valdara.biblioteca.entrada";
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
                Messages.Show("Mora: «No sé dónde está este recuerdo. Pero sé que me hace falta».");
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

        public void ReadPendingOrder(Vector3 source)
        {
            Notebook.NotePlace("Una orden sin ejecutar", "La aguja anuncia un golpe antes de que vibre el junco. La orden " +
                                                             "es una previsión, y el pulso puede interrumpirla.");
            GameState.SetFlag("pantano_orden_observada");
            GameAudio.PlayAt(SoundKeys.DialClick, source);
            Messages.Show("Timo: «Mira. La orden ya está en la aguja y las máscaras aún están quietas. Esa descarga " +
                          "todavía se puede impedir».");
        }

        public string MoraPrompt => playingRecording                     ? "Pausar la grabación de Eira"
                                    : Has(MoraPaused) && !Has(MoraHeard) ? "Escuchar lo que Mora recuerda"
                                                                         : "Reproducir la voz de Eira con Mora";
        public void TimoSpeaks()
        {
            timoGestureUntil = Time.time + 2f;
            timoAnimator?.SetTalking(true);
        }

        [SerializeField]
        ElBosque.Interaction.Examinable[] previewInspections;
        [SerializeField]
        GameObject oldTimo;
        void Start()
        {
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
                Notebook.SetObjective(LocalQuestion);
            }
            shutterRaised = Has(Off) ? 1f : 0f;
            if (timo && timoWalk.Length > 0)
                timo.SetPositionAndRotation(timoWalk[Has(TimoVoice) ? timoWalk.Length - 1 : 0].position,
                                            timoWalk[0].rotation);
            if (timo && Has(TimoVoice))
                leg = timoWalk.Length - 1;
        }
        void Update()
        {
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
            if (window && timo && cat && !Voices && Vector3.Distance(window.position, cat.position) < 3.4f && AtTheHut &&
                Time.time >= ambientVoiceAt)
            {
                Vector3 caller = nextVoiceAtWindow ? window.position : timo.position;
                HearTimo(caller, nextVoiceAtWindow);
                Messages.Show((nextVoiceAtWindow ? "Ventana" : "Timo") + " · " + Direction(caller) + " · «¿Escuchas?»");
                nextVoiceAtWindow = !nextVoiceAtWindow;
                ambientVoiceAt = Time.time + 4.6f;
            }
            if (movingGlint && glintRoute.Length >= 2)
            {
                bool show = Has(Echo) && Time.time < echoUntil;
                movingGlint.gameObject.SetActive(show);
                if (show)
                {
                    float along = Mathf.Clamp01(1f - (echoUntil - Time.time) / 1.35f) * (glintRoute.Length - 1);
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
            if (luminousRoot)
                luminousRoot.SetActive(Has(Echo));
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
            float distance = Vector3.Distance(timo.position, cat.position);
            bool moving = leg + 1 < timoWalk.Length && distance < 5;
            if (moving)
            {
                Vector3 next = timoWalk[leg + 1].position;
                Vector3 delta = next - timo.position;
                if (delta.sqrMagnitude < .0064f)
                    leg++;
                else
                {
                    timo.rotation =
                        Quaternion.RotateTowards(timo.rotation, Quaternion.LookRotation(delta), 250 * Time.deltaTime);
                    timo.position = Vector3.MoveTowards(
                        timo.position, next, (timoAnimator ? timoAnimator.LimitSpeed(2.2f) : 2.2f) * Time.deltaTime);
                }
            }
            timoAnimator?.SetMoving(moving);
        }
    }
}
