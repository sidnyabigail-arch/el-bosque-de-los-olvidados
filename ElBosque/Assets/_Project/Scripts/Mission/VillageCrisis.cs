using System;
using System.Collections;
using System.Linq;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;
using Act = ElBosque.Mission.VillageCrisisStation.Action;

namespace ElBosque.Mission
{
    public sealed partial class VillageCrisis : MonoBehaviour
    {
        public const string StartFlag = "valdara_despedidas", DayFault = "valdara_correccion_diurna",
                            RestoredName = "valdara_nombre_del_taller", ChoseToStay = "valdara_vuelve_por_decision",
                            Defence = "valdara_defensa_en_plaza", Well = "valdara_pozo_estable";
        public const string WorkshopPage = "La firma en la lista de mechas";
        public const string FromPeaks = "valdara.regreso_desde_mirador", ToUnderground = "valdara.pozo_hacia_subbosque";
        const string ReadSignature = "valdara_lista_de_mechas_leida";
        public static readonly string[] Neighbours = { "Mora", "Brumo", "Lira", "Timo" };
        static readonly string[] Presents = { "La copia del mapa de Mora", "La figura de la cabaña", "El registro de Lira",
                                              "Los puentes del exterior" };
        static readonly string[] GoodbyeLine = {
            "Si ves otro camino donde el papel dice que acaba, dibújalo. Aquí está tu copia, con la marca del solar.",
            "Para que sepas dónde dejaste la cama. Tallé la cabaña que te dio refugio.",
            "He dejado hojas libres en este registro. Podrás fechar lo que encuentres fuera y distinguirlo de nuestras copias.",
            "Cuando conozcas los puentes de fuera, descríbemelos. ¿Qué sostienen cuando el viento mueve el tablero?"
        };
        static readonly string[] NotebookLine = {
            "Mora me entregó su mapa. Tocó la marca del solar donde comparamos sus dibujos.",
            "Brumo me entregó una figura de la cabaña. Reconozco el tejado de la casa donde dormí.",
            "Lira preparó un registro para el exterior. Dejó en blanco el lugar, la fecha y la procedencia.",
            "Timo quiere que le dibuje los puentes de fuera. En su taller vi la firma de quien revisó las dos mechas."
        };
        [SerializeField]
        CatMotor cat;
        [SerializeField]
        CameraDirector director;
        [SerializeField]
        SaveSystem saves;
        [SerializeField]
        DialogueRunner dialogue;
        [SerializeField]
        NotebookView book;
        [SerializeField]
        TimeOfDay daylight;
        [SerializeField]
        Transform nara, crisisPair, apprentice, detectorNeedle, lateMora, realBrumo;
        [SerializeField]
        Transform[] goodbyeMarkers;
        [SerializeField]
        Transform villageCarpenter, workBenchFeet;
        [SerializeField]
        VillageRoutine carpenterRoutine;
        bool movedCarpenter;
        Vector3 carpenterOrigin;
        Quaternion carpenterFacing;
        [SerializeField]
        GameObject crisisRoots, chapterObjects, mountainSign, wellSign;
        bool presentLastFrame;
        [SerializeField]
        Transform[] windowLeaves, windowShadows;
        [SerializeField]
        Transform windowFocus;
        [SerializeField]
        Cutscene windowPortrait;
        [SerializeField]
        AudioSource storyVoice;
        [SerializeField]
        AudioClip[] voices;
        string lastUtterance;
        Action<int> response;
        DialogueAsset activePage;
        int answerCount;
        static bool Has(string flag) => GameState.Reached(flag);
        static string Visit(int i) => "valdara_despedida_" + i;
        public static bool AllGoodbyes => Enumerable.Range(0, 4).All(i => Has(Visit(i)));
        public static string Id(Act act, int index = 0) => "valdara.crisis." + act.ToString().ToLowerInvariant() + "." + index;
        public bool Busy => activePage || dialogue.IsRunning || crossing;

        public static bool TryGuide(out string text, out string id)
        {
            text = id = null;
            if (!Has(StartFlag) || Has("subbosque_autoridad_distribuida"))
                return false;
            if (Has(Defence))
                return DefenceGuide(out text, out id);
            if (!AllGoodbyes)
            {
                int next = Enumerable.Range(0, 4).First(i => !Has(Visit(i)));
                text = "Antes de salir, quiero despedirme. " +
                       string.Join(" · ", Enumerable.Range(0, 4).Where(i => !Has(Visit(i))).Select(i => Neighbours[i]));
                id = Id(Act.Goodbye, next);
            }
            else if (!Has(DayFault))
            {
                text = "El detector de la plaza está sonando en pleno día. ¿Qué ha visto?";
                id = Id(Act.Detector);
            }
            else if (!Has(RestoredName))
            {
                text = "La maestra no reconoce a su aprendiz. En mi cuaderno quedó la lista firmada en el taller de Timo.";
                id = Id(Act.Name);
            }
            else if (!Has(ChoseToStay))
            {
                text = "Nara espera en el cruce del sur. Desde allí todavía se ve el camino de salida.";
                id = Id(Act.Nara);
            }
            else
            {
                text = "Quiero que ellos también puedan salir. Volveré por el arco del sur hasta la mesa de la plaza.";
                id = Id(Act.Return);
            }
            return true;
        }
        void Start()
        {
            if (villageCarpenter)
            {
                carpenterOrigin = villageCarpenter.position;
                carpenterFacing = villageCarpenter.rotation;
            }
            PrepareDefence();
            RefreshWorld();
        }
        void Update()
        {
            bool entered = Has(StartFlag);
            if (entered != presentLastFrame)
                RefreshWorld();
            if (!entered)
                return;
            UpdateMapMora();
            if (Has(Defence) && !Has(Network) && AllSupports)
                Mark(Network, "Los tres soportes sostienen la plaza");
            if (activePage && !dialogue.IsRunning)
            {
                int chosen = -1;
                for (int i = 0; i < answerCount; i++)
                {
                    if (Has(Answer(i)))
                        chosen = i;
                    GameState.SetFlag(Answer(i), false);
                }
                var complete = response;
                response = null;
                Destroy(activePage);
                activePage = null;
                complete?.Invoke(chosen);
                RefreshWorld();
            }
            if (Has(DayFault) && !Has(RestoredName) && !Has(ReadSignature) && book.OpenPlaceName == WorkshopPage)
                GameState.SetFlag(ReadSignature);
            if (TryGuide(out string question, out _) && Notebook.Objective != question)
                Notebook.SetObjective(question);
            if (Has(DayFault) && !Has(RestoredName))
                detectorNeedle.localRotation = Quaternion.Euler(0, 0, 18f * Mathf.Sin(Time.time * 5));
            TickVoices();
            TickDefence();
        }
        void OnDestroy()
        {
            if (activePage)
                Destroy(activePage);
            if (cat && crossing)
                cat.Unlock(this);
            if (director && crossing)
                director.OverlayFade = 0;
        }
        void TickVoices()
        {
            string who = dialogue.IsRunning ? dialogue.Speaker : null;
            string line = dialogue.IsRunning ? dialogue.CurrentLine?.text : null;
            for (int i = 0; i < windowLeaves.Length; i++)
            {
                bool speaking = i == 0 ? who == "Maestra de las mechas" : who == "Ciro";
                float angle = speaking ? (i == 0 ? -81f : 81f) : 0;
                windowShadows[i].gameObject.SetActive(speaking);
                windowLeaves[i].localRotation =
                    Quaternion.RotateTowards(windowLeaves[i].localRotation, Quaternion.Euler(0, angle, 0), Time.deltaTime * 135);
            }
            if (line == lastUtterance)
                return;
            lastUtterance = line;
            int voice = who == "Conservador"                                       ? 0
                        : line != null && line.StartsWith("Recuerdo las lámparas") ? 1
                        : line != null && line.StartsWith("Ciro. Firmaste tú")     ? 2
                        : line != null && line.StartsWith("Aquí sigo.")            ? 3
                                                                                   : -1;
            if (voice < 0)
                return;
            Vector3 source = voice == 0 ? detectorNeedle.position + Vector3.up * 4 : windowLeaves[voice == 3 ? 1 : 0].position;
            SayAt(voice, source);
        }
        void SayAt(int index, Vector3 anchorPosition)
        {
            storyVoice.transform.position = anchorPosition;
            storyVoice.Stop();
            storyVoice.clip = voices[index];
            storyVoice.Play();
        }
        static string Answer(int i) => "valdara_crisis_respuesta_" + i;
        void Speak(string title, string[] lines, Action done = null) => Ask(title, lines, null,
                                                                            _ => done?.Invoke());
        void Ask(string title, string[] lines, string[] options, Action<int> done)
        {
            if (Busy)
                return;
            answerCount = options?.Length ?? 0;
            activePage = ScriptableObject.CreateInstance<DialogueAsset>();
            activePage.name = "Valdara · " + title;
            var first = new DialogueNode { id = "visita", focusFirstChoice = true };
            foreach (string line in lines)
            {
                int cut = line.IndexOf('|');
                first.lines.Add(new DialogueLine { speaker = cut < 0 ? title : line.Substring(0, cut),
                                                   text = cut < 0 ? line : line.Substring(cut + 1) });
            }
            activePage.Nodes.Add(first);
            for (int i = 0; i < answerCount; i++)
            {
                GameState.SetFlag(Answer(i), false);
                string target = "respuesta_" + i;
                first.choices.Add(new DialogueChoice { text = options[i], target = target });
                activePage.Nodes.Add(new DialogueNode { id = target, setFlag = Answer(i) });
            }
            if (options != null)
                first.choices.Add(new DialogueChoice { text = "Cerrar y volver después" });
            response = done;
            dialogue.Begin(activePage, title);
            if (title == "Maestra de las mechas")
            {
                var settings = DialogueStage.Settings.Default;
                settings.turnToCat = false;
                windowPortrait.Stage(windowFocus, settings);
            }
        }
        void Mark(string id, string label)
        {
            GameState.SetFlag(id);
            RefreshWorld();
            if (TryGuide(out string text, out _))
                Notebook.SetObjective(text);
            saves.RequestSave(label);
        }
        // La misma Mora pasa a la asamblea y después sigue su horario allí.
        void UpdateMapMora()
        {
            if (Has("pacto.asamblea_presentada")) return;
            bool atMap = Has(StartFlag) && (!Has(Defence) || Has("subbosque_pip_elio_rescatados"));
            if (lateMora.gameObject.activeSelf != atMap) lateMora.gameObject.SetActive(atMap);
        }

        void RefreshWorld()
        {
            bool present = Has(StartFlag);
            presentLastFrame = present;
            chapterObjects.SetActive(present);
            mountainSign.SetActive(present);
            wellSign.SetActive(Has(Well));
            UpdateMapMora();
            nara.gameObject.SetActive(present && Has(RestoredName) && !Has(ChoseToStay));
            crisisPair.gameObject.SetActive(present && Has(DayFault) && !Has(Defence));
            crisisRoots.SetActive(present && Has(DayFault) && !Has(Well));
            for (int i = 0; i < goodbyeMarkers.Length; i++)
                goodbyeMarkers[i].gameObject.SetActive(present && !Has(Visit(i)));
            bool presentCarpenter =
                villageCarpenter && workBenchFeet && carpenterRoutine && present && !Has("subbosque_autoridad_distribuida");
            if (presentCarpenter)
            {
                var at = BothRoads ? realBrumo : workBenchFeet;
                carpenterRoutine.enabled = false;
                villageCarpenter.SetPositionAndRotation(at.position, at.rotation);
                movedCarpenter = true;
            }
            else if (movedCarpenter)
            {
                villageCarpenter.SetPositionAndRotation(carpenterOrigin, carpenterFacing);
                carpenterRoutine.enabled = true;
                movedCarpenter = false;
            }
            RefreshDefence();
        }
        public void ReadCellarDoor()
        {
            Notebook.NotePlace("La otra casa comunal",
                               "Las dos raíces de la puerta regresan al mismo surco. El verdadero Brumo seguía reparando la " +
                                   "plaza. Los refugiados deben salir antes de abrir el sótano.");
            Mark(EchoExamined, "El surco que repite la casa");
        }
        public bool Available(Act act, int i)
        {
            if (!Has(StartFlag) || Busy || !director.IsCameraSafe)
                return false;
            return act switch { Act.Goodbye => !Has(Defence) && !Has(Visit(i)),
                                Act.Detector => AllGoodbyes && !Has(DayFault),
                                Act.Name => Has(DayFault) && !Has(RestoredName),
                                Act.Nara => Has(RestoredName) && !Has(ChoseToStay),
                                Act.Return => Has(ChoseToStay) && !Has(Defence),
                                _ => DefenceAvailable(act, i) };
        }
        public string Prompt(Act act, int i) => act switch { Act.Goodbye => "Despedirme de " + Neighbours[i],
                                                             Act.Detector => "Escuchar el aviso del detector",
                                                             Act.Name => "Ayudar a la maestra a recordar el nombre",
                                                             Act.Nara => "Mirar el camino con Nara",
                                                             Act.Return => "Reunirme con Timo en la plaza",
                                                             _ => DefencePrompt(act, i) };
        public void Use(Act act, int i)
        {
            if (act == Act.Goodbye)
            {
                Speak(Neighbours[i], new[] { GoodbyeLine[i] },
                      () =>
                      {
                          Notebook.NotePlace(Presents[i], NotebookLine[i]);
                          if (i == 3)
                              Notebook.NotePlace(WorkshopPage,
                                                 "En el registro del taller leí: «He revisado las mechas de los " +
                                                     "dos puentes. Ciro, aprendiz del taller». Debajo firma la maestra.");
                          Mark(Visit(i), "Despedida de " + Neighbours[i]);
                      });
            }
            else if (act == Act.Detector)
            {
                GameAudio.PlayAt(SoundKeys.BellNoAnswer, detectorNeedle.position);
                Speak("Timo",
                      new[] { "¡El detector! Hay luz en las ventanas. La corrección se ha adelantado.",
                              "Conservador|Valdara está incompleta. Conservaré la versión en la que nadie faltaba.",
                              "Tú|Las raíces alcanzan el empedrado a plena luz. Por encima de los tejados se extiende una copia " +
                                  "del cielo." },
                      () =>
                      {
                          daylight.TransitionTo(TimeOfDay.Phase.Night);
                          Mark(DayFault, "La corrección diurna");
                      });
            }
            else if (act == Act.Name)
            {
                if (!Has(ReadSignature))
                    Speak("Maestra de las mechas",
                          new[] { "Recuerdo las lámparas que revisamos, pero no cómo llamarte. ¿Anotaste quién firmó la lista?",
                                  "Tú|Abriré el cuaderno. En Lugares quedó la firma en la lista de mechas." });
                else
                    Ask("Maestra de las mechas", new[] { "¿Qué registro reconoce a mi aprendiz?" },
                        new[] { Presents[0], WorkshopPage, Presents[1] },
                        choice =>
                        {
                            if (choice < 0)
                                return;
                            if (choice == 1)
                                Speak("Maestra de las mechas",
                                      new[] { "Ciro. Firmaste tú la lista, y yo vi cómo probabas cada mecha.",
                                              "Ciro|Aquí sigo. En el otro puente también quedó mi marca." },
                                      () => Mark(RestoredName, "Ciro recupera su nombre"));
                            else
                                Speak("Maestra de las mechas", new[] {
                                    choice == 0
                                        ? "El mapa lleva la mano de Mora. Ubica el puente, pero no dice quién revisó sus mechas."
                                        : "Reconozco la figura de Brumo. Recuerda su cabaña, pero no lleva la firma de quien " +
                                              "trabajó conmigo."
                                });
                        });
            }
            else if (act == Act.Nara)
                Speak("Nara",
                      new[] { "No tienes que quedarte porque yo lo hice.",
                              "Tú|No me quedo por eso. Quiero que ellos también puedan salir." },
                      () => Mark(ChoseToStay, "Regresar por voluntad propia"));
            else if (act == Act.Return)
                Speak("Timo",
                      new[] {
                          "Has vuelto. Al sur y al nordeste pasan vecinos. Estas dos lámparas nos permitirán traerlos a la plaza.",
                          "Nara|Podéis comparar los planes. Nadie sale hacia un puente hasta que confirméis la preparación."
                      },
                      () => Mark(Defence, "La plaza prepara su defensa"));
            else
                UseDefence(act, i);
        }
    }
}
