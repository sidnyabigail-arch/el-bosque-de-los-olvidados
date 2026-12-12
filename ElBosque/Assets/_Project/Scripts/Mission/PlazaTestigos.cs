using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.UI;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Los tres testimonios se pueden recuperar por separado. La visión es una proyección sin colisiones.</summary>
    [DefaultExecutionOrder(80)]
    public sealed class PlazaTestigos : MonoBehaviour
    {
        public const string Ribbon = "plaza_cinta_expuesta";
        public const string Complete = "memoria_compartida";
        const string Showing = "plaza_vision_en_curso";
        public const string Table = "valdara.testigos.cinta";
        public static readonly string[] Voices = { "plaza_voz_mora", "plaza_voz_brumo", "plaza_voz_lira" };
        public static readonly string[] Proofs = { "plaza_prueba_mora", "plaza_prueba_brumo", "plaza_prueba_lira" };
        public static readonly string[] Objects = { "valdara.testigos.mapa", "valdara.testigos.cierre", "valdara.testigos.paquete" };
        public static readonly string[] Speakers = { "Testigo_Mora", "Testigo_Brumo", "Testigo_Lira" };
        static readonly string[] Names = { "Mora", "Brumo", "Lira" };
        static readonly string[] ObjectGoals = { "Señala en el mapa dónde Mora entregó los sacos al siguiente carro.", "Gira el cierre de Brumo y busca la huella de su lima.", "Compara el recibo con los paquetes del registro de Lira." };

        [SerializeField] GameObject furniture, ribbon, originalBrumo, originalLira, witnesses, mora, outline;
        [SerializeField] GameObject moraDelPatio;
        [SerializeField] FlagGate liraGate;
        [SerializeField] Transform player;
        [SerializeField] LineRenderer[] outlines;
        public const string HouseFilm = "valdara.corto_casa_de_pip";
        Cutscene houseFilm;
        MemoryStroke[] strokes;

        // El tejado, la carpintería de la ventana y el umbral aparecen con sus testigos.
        sealed class MemoryStroke
        {
            readonly LineRenderer line;
            readonly Vector3[] points;
            readonly float[] length;
            readonly float start;
            float lastProgress = -1f;

            public MemoryStroke(LineRenderer line)
            {
                this.line = line;
                points = new Vector3[line.positionCount];
                line.GetPositions(points);
                length = new float[points.Length];
                for (int i = 1; i < points.Length; i++)
                    length[i] = length[i - 1] + Vector3.Distance(points[i - 1], points[i]);

                start = line.name switch
                {
                    "Marco de la ventana" or "Parteluz" or "Jardinera de Pip" => WindowCue,
                    "Puerta cerrada" or "Ventanita de la puerta" => DoorCue,
                    _ => .35f
                };
            }

            public void Draw(float time, float width, bool still)
            {
                float progress = still ? 1f : Mathf.SmoothStep(0f, 1f, (time - start) / 1.3f);
                line.widthMultiplier = width;
                if (progress == lastProgress || points.Length < 2) return;
                lastProgress = progress;
                line.enabled = progress > 0f;
                if (!line.enabled) return;

                float drawn = progress * length[length.Length - 1];
                Vector3 tip = points[0];
                for (int i = 1; i < points.Length; i++)
                {
                    if (drawn >= length[i]) tip = points[i];
                    else if (drawn > length[i - 1])
                        tip = Vector3.Lerp(points[i - 1], points[i], Mathf.InverseLerp(length[i - 1], length[i], drawn));
                    line.SetPosition(i, tip);
                }
            }
        }

        const float WindowCue = 4.55f, DoorCue = 8.35f;
        float elapsed;
        bool suppressedLira, suppressedBrumo;

        public static bool VisionVisible => GameState.Reached(Showing);
        public static bool AllProofs => GameState.Reached(Proofs[0]) && GameState.Reached(Proofs[1]) && GameState.Reached(Proofs[2]);
        public static bool Guide(out string objetivo, out string destino)
        {
            objetivo = destino = null;
            if (!GameState.Reached(ArchiveDrawer.Delivered) || GameState.Reached(Complete)) return false;
            destino = Table;
            if (!GameState.Reached(Ribbon))
                objetivo = "Lleva la cinta y el recibo a la mesa del solar de Pip, al este de la plaza.";
            else if (GameState.Reached(Showing))
            {
                objetivo = "Mira la casa de Pip. Puedes acercarte al umbral.";
                destino = null;
            }
            else if (AllProofs)
                objetivo = "Reúne las tres marcas con la cinta en la mesa central.";
            else
            {
                for (int i = 0; i < 3; i++)
                    if (!GameState.Reached(Proofs[i]) && GameState.Reached(Voices[i]))
                    {
                        objetivo = ObjectGoals[i]; destino = Objects[i]; return true;
                    }
                for (int i = 0; i < 3; i++)
                {
                    if (GameState.Reached(Proofs[i]) || i == 0 && !GameState.Reached("plaza_mora_llego")) continue;
                    objetivo = "Muestra la cinta a los testigos del solar. Puedes seguir con " + Names[i] + ".";
                    destino = Speakers[i]; return true;
                }
                objetivo = "Mora viene desde el molino al solar del este. Espérala junto al mapa.";
            }
            return true;
        }

        void Start()
        {
            // Una partida anterior puede guardar la proyección mientras aún se dibuja.
            if (VisionVisible) FinishVision();
        }

        void StartHouseFilm()
        {
            strokes = System.Array.ConvertAll(outlines, line => new MemoryStroke(line));
            houseFilm = Cutscene.CreateManual(gameObject, HouseFilm, player.GetComponent<CatMotor>());
            houseFilm.Steps.Add(new CutsceneStep {
                kind = CutsceneStepKind.Shot, frame = CutsceneFrame.Follow, target = outline.transform,
                from = new Vector3(-4.6f, 3.8f, -8.3f), lookAt = Vector3.up * 1.05f,
                fieldOfView = 46f, blend = .55f, stillWhenReduced = true
            });
            void Subtitle(float start, float seconds, string speaker, string text)
            {
                houseFilm.Steps.Add(new CutsceneStep { kind = CutsceneStepKind.Line,
                    start = start, seconds = seconds, speaker = speaker, text = text });
            }
            Subtitle(.65f, 3.7f, "Mora", "Aquí coinciden la cinta y la marca de mi mapa. ¡Mira el tejado!");
            Subtitle(WindowCue, 3.6f, "Brumo", "Y esa es la ventana que arreglé. Aquí iba el cierre.");
            Subtitle(DoorCue, 6.5f, "Lira", "Al juntar lo que recordamos, la casa se dibuja otra vez. Mira la puerta: todavía se ve la hierba a través.");
            houseFilm.Steps.Add(new CutsceneStep { kind = CutsceneStepKind.ReturnToGame, start = 15f, seconds = .8f });
            houseFilm.Play();
        }

        public void Arrange()
        {
            if (!GameState.Reached(Ribbon))
            {
                GameState.SetFlag(Ribbon);
                GameAudio.Play(SoundKeys.NotebookOpen);
                Messages.Show("Cinta y recibo sobre la mesa. Puedes empezar con cualquiera de los testigos.");
            }
            else if (AllProofs && !VisionVisible && !GameState.Reached(Complete))
            {
                elapsed = 0;
                GameState.SetFlag(Showing);
                GameAudio.PlayAt(SoundKeys.BellAnswer, outline.transform.position);
                StartHouseFilm();
            }
        }

        void Update()
        {
            bool delivered = GameState.Reached(ArchiveDrawer.Delivered);
            bool complete = GameState.Reached(Complete);
            bool active = delivered && !complete;
            // Quienes acaban de presenciar la visión se despiden en el solar hasta que el gato se aleja.
            bool nearby = (player.position - furniture.transform.position).sqrMagnitude < 100f;
            if (complete && !nearby && !GameState.IsConsumed("plaza/testigos_al_archivo"))
                GameState.TryConsume("plaza/testigos_al_archivo");
            bool gathered = active || (complete && !GameState.IsConsumed("plaza/testigos_al_archivo"));
            Show(furniture, gathered);
            Show(witnesses, gathered);
            bool moraEnElSolar = GameState.Reached("plaza_mora_llego");
            if (moraEnElSolar) Show(moraDelPatio, false);
            Show(mora, moraEnElSolar);
            Show(ribbon, GameState.Reached(Ribbon));
            if (gathered != suppressedLira)
            {
                suppressedLira = gathered;
                liraGate.enabled = !gathered;
                if (gathered) Show(originalLira, false);
            }
            bool hideBrumo = delivered && (!GameState.IsConsumed("ceremonia/testigo_regresa") || gathered);
            if (hideBrumo != suppressedBrumo)
            {
                suppressedBrumo = hideBrumo;
                Show(originalBrumo, !hideBrumo);
            }

            bool vision = active && GameState.Reached(Showing);
            Show(outline, vision);
            if (!vision) return;
            // Tras el corto (visto u omitido) quedan los siete segundos de paseo por el umbral.
            bool framing = houseFilm && (!houseFilm.HasPlayed || houseFilm.IsPlaying);
            if (!framing) elapsed += Time.deltaTime;
            // Omitir revela el dibujo entero durante el paseo libre. Con movimiento reducido
            // la casa permanece quieta y conserva el fundido al despedirse.
            float filmTime = framing ? houseFilm.CurrentTime : float.PositiveInfinity;
            float width = .038f * Mathf.Clamp01((7f - elapsed) / 1.2f);
            if (strokes != null)
                foreach (var stroke in strokes) stroke.Draw(filmTime, width, GameSettings.ReducedMotion);
            if (elapsed < 7) return;
            FinishVision();
        }

        static void FinishVision()
        {
            GameState.SetFlag(Showing, false);
            GameState.SetFlag(Complete);
            GameState.SetFlag("arraigos_comunitarios");
            Notebook.NotePlace("Solar de Pip", "La cinta enlazó el encargo, el cierre reparado y el paquete. Entre varios podemos sostener una memoria. El paso principal sigue dentro del archivo.");
            Messages.Show("Lira señala el puente. «Reunámonos en la biblioteca del árbol, con Brumo».");
        }

        static void Show(GameObject target, bool visible)
        {
            if (target.activeSelf != visible) target.SetActive(visible);
        }
    }
}
