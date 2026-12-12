using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Cameras;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>El cilindro toma los tres cambios emitidos por la figura durante una vuelta completa.
    /// Al reproducir, muestra lo guardado al lado de la figura y comprueba qué se ha visto.</summary>
    public sealed class GardenFawnInvestigation : MonoBehaviour
    {
        public const string Gate = "jardin_tres_soportes_examinados";
        public const string Watched = "jardin_cervatilla_espera";
        public const string Asked = "jardin_cervatilla_pregunta";
        public const string TookStone = "jardin_piedra_azul_recogida";
        public const string Placed = "jardin_piedra_azul_colocada";
        public const string Ignored = "jardin_cervatilla_objeto_ignorado";
        public const string Recorded = "jardin_cilindro_grabado";
        public const string Compared = "jardin_cilindro_cotejado";
        public const string Drawer = "jardin_armario_bandeja_abierta";
        public const string FamilyRecord = "jardin.familia.registro";
        public const string Classified = "jardin_cervatilla_eco_demostrado";
        public const string Fawn = "jardin.cervatilla.espera";
        public const string Pebble = "jardin.cervatilla.piedra";
        public const string Cylinder = "jardin.cervatilla.cilindro";
        public const string Cabinet = "jardin.familia.armario";
        public const string Support = "jardin.ciclo.gotas";

        public static bool Available => GameState.Reached(Gate);
        public static bool HasProofs => Has(Watched) && Has(Asked) && Has(Ignored) && Has(Compared) && Has(FamilyRecord);
        public const string Conduit = "jardin_conducto_del_soporte_visto";
        public static string GuideTarget => Has(Classified) ? FinalTarget : !Has(Watched) || !Has(Asked) ? Fawn :
            !Has(TookStone) ? Pebble : !Has(Ignored) ? Fawn : !Has(Compared) ? Cylinder :
            !Has(Drawer) ? Cabinet : !Has(FamilyRecord) ? FamilyRecord : Cylinder;
        static string FinalTarget => !Has(Conduit) ? Support : GardenGreenhouse.GuideTarget;
        public const string Question = "¿Se da cuenta de lo que hago distinto?";
        public static bool Investigating => Available && !Has(Classified);
        public static string GuideText => Investigating ? Question : NextHint;
        public static string Observations()
        {
            var notes = new System.Text.StringBuilder();
            void Seen(string key,string line) { if (Has(key)) notes.Append("\n").Append(line); }
            Seen(Watched,"Vi que mira la concha antes de volverse hacia el arco.");
            Seen(Asked,"Le pregunté por mi bufanda. Volvió a hablar de su madre.");
            Seen(Ignored,"Dejé el guijarro en su concha. Repitió el mismo gesto.");
            Seen(Compared,"La figura y el cilindro dijeron la misma frase al mismo tiempo.");
            Seen(FamilyRecord,"Su familia dejó por escrito cuándo ocurrió el accidente.");
            return notes.ToString();
        }
        public static string NextHint
        {
            get
            {
                if (Has(Classified) && Has(Conduit))
                    return GardenGreenhouse.GuideText;
                if (Has(Classified)) return "Vuelve a mirar la estela de las tres gotas al este de la terraza. Sigue sus raíces para averiguar cómo liberar a la niña de su espera.";
                if (!Has(Watched)) return "Baja de la terraza y sigue las conchas por el oeste de la fuente. Desde la concha grande, observa a la cervatilla.";
                if (Has(TookStone) && !Has(Ignored))
                    return Has(Placed) ? "Observa otra espera con el guijarro a la vista." : "Deja el guijarro en la concha que mira la cervatilla.";
                if (!Has(Asked)) return "Desde la concha, pregúntale por algo que acabas de traer al Jardín.";
                if (!Has(TookStone)) return "Recoge el guijarro azul del banco al suroeste de la fuente.";
                if (!Has(Recorded)) return "En el borde sureste, graba la espera en el cilindro que lleva las tres gotas.";
                if (!Has(Compared)) return "Reproduce el cilindro y compara su figura con la de la fuente hasta el final.";
                if (!Has(Drawer)) return "Sigue el camino a la alcoba oeste. Extrae la bandeja del armario con patas de porcelana.";
                if (!Has(FamilyRecord)) return "Abre el registro familiar de la bandeja y lee hasta el último pliego.";
                return "Vuelve al cilindro de las tres gotas. Junta las pruebas en tu cuaderno.";
            }
        }
        public const string ToldLira = "jardin_cervatilla_contada_a_lira";
        /// <summary>Lira ya lo sabe todo: el viaje de vuelta al Jardín sale por el arco de raíces bajo su árbol.</summary>
        public static bool ReturnsToGarden => Has(Classified) && !Has(GardenGuardian.Change) && Has(ToldLira);

        /// <summary>
        /// Guía de la biblioteca. Con <see cref="ToldLira"/> el destino es la puerta de salida: el arco del Jardín está fuera, en
        /// el claro (quien guía desde fuera apunta a <c>GardenPassage.Map</c>).
        /// </summary>
        public static bool TryLibraryGuide(out string text, out string target)
        {
            text = target = null;
            if (!Has(Classified) || Has(GardenGuardian.Change)) return false;
            target = Has(ToldLira) ? "valdara.biblioteca.salida" : "Lira_DosCopias";
            if (Has(ToldLira) && Has(GardenGuardian.Consent))
                text = "Vuelve al Jardín por el arco de raíces de Lira. La Guardiana te pidió terminar la espera en el santuario de cristales.";
            else if (Has(ToldLira) && GardenGreenhouse.Finished)
                text = "El arco de raíces bajo el árbol de Lira vuelve al Jardín. Las sujeciones del altar llegan hasta la terraza de la Guardiana.";
            else if (Has(ToldLira))
                text = Has(Conduit) ? "El arco de raíces bajo el árbol de Lira vuelve al Jardín. El conducto que viste lleva hasta el invernadero." :
                    "El arco de raíces bajo el árbol de Lira vuelve al Jardín. El soporte de las gotas está al este de la terraza.";
            else
                text = Has(Conduit) ? "Cuéntale a Lira lo que descubriste en el registro, el cilindro y el conducto de las tres gotas." :
                    "Cuéntale a Lira lo que revelaron el cilindro y el registro familiar del Jardín.";
            return true;
        }

        public enum Action { Observe, Ask, WithStone, Record, Replay }
        [SerializeField] GardenFountainLoop fountain;
        [SerializeField] PlayerInputReader player;
        [SerializeField] Camera view;
        [SerializeField] Transform figure, projection, tray;
        [SerializeField] Hover ambientBreathing;
        [SerializeField] Light figureLight;
        [SerializeField] EvidenceDefinition conclusion;
        [SerializeField] GameObject looseStone, placedStone, folio;
        [SerializeField] Transform watchPoint, cylinderPoint;
        Quaternion rest, copyRest;
        Vector3 closed, restPosition;
        float fullLight, shellYaw, archYaw;
        CameraDirector director;
        Animator cat;
        Vector3 benchSeat, shellSeat, release;
        float handTime;
        enum Transfer { None, PickUp, Place }
        Transfer transfer;
        bool Still => Vfx.Vfx.ReducedMotion || (director && director.ReducedTransitions);
        Highlight shell, pebble, seatedPebble, recorder;
        Action action;
        bool requested, running, seenAll;
        bool drawerWasOpen;
        int lastCycle, nextBeat, nextCopy, recordedCount;
        readonly int[] codes = new int[3];
        readonly float[] times = new float[3];
        static readonly float[] Beats = { 0f, 1.45f, 2.75f };
        static readonly string[] Cues = {
            "La cervatilla espera junto al agua.",
            "Se inclina hacia la concha y levanta la cara hacia el arco.",
            "Cervatilla: «Cuando vuelva mamá, le enseñaré la fuente»."
        };
        static bool Has(string key) => GameState.Reached(key);
        static string TimeKey(int i) => "jardin/cilindro/tiempo/" + i;
        static string CodeKey(int i) => "jardin/cilindro/gesto/" + i;
        public bool Busy => requested || running;
        public bool StoneOnRim => placedStone.activeSelf;
        public int LastLiveBeat { get; private set; } = -1;
        public int LastCopyBeat { get; private set; } = -1;

        void Awake()
        {
            rest = figure.localRotation;
            restPosition = figure.localPosition;
            fullLight = figureLight.intensity;
            copyRest = projection.localRotation;
            closed = tray.localPosition;
            director = view.GetComponent<CameraDirector>();
            cat = player.GetComponentInChildren<Animator>();
            benchSeat = looseStone.transform.localPosition;
            shellSeat = placedStone.transform.localPosition;
            shell = new Highlight(watchPoint.parent);
            pebble = new Highlight(looseStone.transform);
            seatedPebble = new Highlight(placedStone.transform);
            recorder = new Highlight(cylinderPoint.parent);
            // El hocico del modelo mira a +X. El arco de entrada queda al sur.
            // Los dos rumbos son los de la fuente, también para la copia en miniatura.
            Vector3 toShell = Vector3.ProjectOnPlane(placedStone.transform.position - figure.position, Vector3.up);
            shellYaw = Vector3.SignedAngle(figure.right, toShell, Vector3.up);
            archYaw = Vector3.SignedAngle(figure.right, -transform.forward, Vector3.up);
        }
        void Start()
        {
            lastCycle = fountain.Cycles;
            UpdateProps(true);
        }
        public void Begin(Action next)
        {
            if (Busy) return;
            action = next;
            requested = true;
            if (next == Action.WithStone && !Has(Placed))
            {
                // Una carga durante el gesto conserva el guijarro, nunca la respuesta.
                // Al volver a observar tras haberse alejado no se lanza por segunda vez.
                GameState.SetFlag(Placed);
                handTime = 0f;
                transfer = Transfer.Place;
                release = Paw();
                placedStone.transform.position = release;
                placedStone.SetActive(true);
            }
            var hint = next == Action.Ask ? "Tú: «¿De qué color es la bufanda que llevo hoy?»" :
                next == Action.WithStone ? "Tú: «Te dejo el guijarro azul en la concha, donde miras»." :
                next == Action.Record ? "El cilindro espera la primera gota para empezar a grabar." :
                next == Action.Replay ? "Al caer la primera gota, compara la copia pequeña con la figura del agua." :
                "El gato espera a que la fuente empiece otra vuelta.";
            Messages.Show(hint);
        }
        public void RefreshGuide()
        {
            if (Available) Notebook.SetObjective(GuideText);
        }
        void LateUpdate()
        {
            UpdateProps(false);
            if (!Available) return;
            if (GameState.HasFlag(GardenGuardian.Change) && !fountain.enabled)
            {
                figure.gameObject.SetActive(false);
                figureLight.enabled = false;
                projection.gameObject.SetActive(false);
                return;
            }
            if (ambientBreathing.enabled)
            {
                ambientBreathing.enabled = false;
                figure.localPosition = restPosition;
            }
            if (Notebook.Objective != GuideText) RefreshGuide();
            if (!player.IsGameplay || Time.deltaTime <= 0f) return;
            float phase = fountain.Phase;
            figureLight.intensity = Still ? fullLight :
                fullLight * (1f + .12f * Mathf.Sin(phase * Mathf.PI*2f/GardenFountainLoop.Period));
            bool wrapped = lastCycle != fountain.Cycles;
            lastCycle = fountain.Cycles;
            if (Busy && !CanWitness())
            {
                requested = running = false;
                projection.gameObject.SetActive(false);
                Messages.Show("Desde aquí se pierde el gesto. Puedes repetir la observación al acercarte.");
            }
            if (wrapped && running)
            {
                FinishCycle();
                running = false;
                projection.gameObject.SetActive(false);
            }
            if (wrapped && requested)
            {
                requested = false;
                running = seenAll = true;
                nextBeat = nextCopy = recordedCount = 0;
                LastLiveBeat = LastCopyBeat = -1;
                projection.gameObject.SetActive(action == Action.Replay);
                if (action == Action.Record || action == Action.Replay)
                    GameAudio.PlayAt(SoundKeys.GlassCylinder, cylinderPoint.position, 0f, .58f);
            }
            ShowClues(phase);
            Pose(figure, rest, phase, Beats[1], Beats[2]);
            if (!running) return;
            while (nextBeat < Beats.Length && phase >= Beats[nextBeat])
            {
                EmitLive(nextBeat, Beats[nextBeat]);
                nextBeat++;
            }
            if (action != Action.Replay) return;
            float leanAt = GameState.GetValue(TimeKey(1), -1f);
            float faceAt = GameState.GetValue(TimeKey(2), -1f);
            Pose(projection, copyRest, phase, leanAt, faceAt);
            while (nextCopy < Beats.Length && phase >= GameState.GetValue(TimeKey(nextCopy), 0f))
            {
                int code = (int)GameState.GetValue(CodeKey(nextCopy), -1f);
                seenAll &= nextCopy < nextBeat && code == codes[nextCopy] && Mathf.Abs(GameState.GetValue(TimeKey(nextCopy), -1f) - Beats[nextCopy]) < .02f;
                LastCopyBeat = code;
                if (code >= 0 && code < Cues.Length) Messages.Show("Fuente y cilindro · " + Cues[code]);
                nextCopy++;
            }
        }
        void EmitLive(int code, float at)
        {
            LastLiveBeat = code;
            codes[nextBeat] = code;
            if (action == Action.Record)
                times[recordedCount++] = at;
            if (action != Action.Replay) Messages.Show(Cues[code]);
        }
        void Pose(Transform model, Quaternion neutral, float phase, float leanAt, float faceAt)
        {
            // Los tres estados pertenecen solo al ciclo grabado. Ni una pregunta,
            // ni el guijarro ni la posición del gato cambian la mirada del eco.
            float Transition(float at, float duration) => Still ? (phase >= at ? 1f : 0f) :
                Mathf.SmoothStep(0, 1, Mathf.InverseLerp(at, at + duration, phase));
            float lean = Transition(leanAt, .40f);
            float face = Transition(faceAt, .55f);
            float turn = face * (Still ? 1f : 1f - Transition(4.05f, .65f));
            model.localRotation = neutral * Quaternion.Euler(0,
                Mathf.LerpAngle(shellYaw, archYaw, turn), -14f * lean * (1f - face));
        }
        bool CanWitness()
        {
            var point = action == Action.Record || action == Action.Replay ? cylinderPoint : watchPoint;
            if ((point.position - player.transform.position).sqrMagnitude > 3.1f * 3.1f) return false;
            return OnScreen(figure) && (action != Action.WithStone || OnScreen(watchPoint.parent)) &&
                (action != Action.Replay || OnScreen(projection));
        }
        bool OnScreen(Transform item)
        {
            Vector3 p = view.WorldToViewportPoint(item.position);
            return p.z > 0 && p.x > .025f && p.x < .975f && p.y > .035f && p.y < .965f;
        }
        void FinishCycle()
        {
            if (nextBeat != Beats.Length) return;
            switch (action)
            {
                case Action.Observe:
                    GameState.SetFlag(Watched);
                    break;
                case Action.Ask:
                    GameState.SetFlag(Asked);
                    Notebook.NotePlace("Pregunta junto a la fuente", "Le pregunté de qué color era mi bufanda. Miró hacia el arco y volvió a hablar de su madre.");
                    break;
                case Action.WithStone:
                    GameState.SetFlag(Ignored);
                    Notebook.NotePlace("Guijarro en la concha", "La piedra azul seguía donde la dejé. La cervatilla miró el mismo lugar y repitió su frase.");
                    break;
                case Action.Record:
                    if (recordedCount != Beats.Length) return;
                    for (int i = 0; i < recordedCount; i++)
                    {
                        GameState.SetValue(TimeKey(i), times[i]);
                        GameState.SetValue(CodeKey(i), codes[i]);
                    }
                    GameState.SetFlag(Recorded);
                    Messages.Show("Quedó grabada una vuelta. Ya puedes reproducirla.");
                    break;
                case Action.Replay:
                    if (!seenAll || nextCopy != Beats.Length) return;
                    GameState.SetFlag(Compared);
                    Notebook.NotePlace("Cilindro de las tres gotas", "La copia y la figura esperan, se inclinan hacia la concha y pronuncian la misma frase al mismo tiempo.");
                    break;
            }
            RefreshGuide();
        }
        public void Classify()
        {
            if (!Available || !HasProofs || Has(Classified)) return;
            GameState.SetFlag(Classified);
            Notebook.Record(conclusion, "Cilindro de la fuente y registro familiar del armario aislado del Jardín");
            Notebook.NotePlace("La niña de la fuente · eco comprobado",
                "Le hice una pregunta y dejé una piedra. Ninguna cambió el gesto ni la frase que conserva el cilindro. Su familia documentó el accidente antes de la primera proyección. El cilindro lleva las tres gotas de la estela oriental.");
            GameAudio.Play(SoundKeys.EvidenceNoted);
            Messages.Show("Eco anotado. Las tres gotas del cilindro identifican la estela que obliga a repetir la espera.");
            RefreshGuide();
        }

        public void PickUpStone()
        {
            if (Has(TookStone)) return;
            GameState.SetFlag(TookStone);
            GameAudio.PlayAt(SoundKeys.Pickup, looseStone.transform.position, 0f, .60f);
            handTime = 0f;
            transfer = Transfer.PickUp;
        }

        Vector3 Paw()
        {
            if (Vfx.VfxBones.TryPosition(cat, HumanBodyBones.RightHand, out Vector3 hand))
                return hand + player.transform.forward * .07f;
            return player.transform.position + Vector3.up * .42f + player.transform.forward * .25f;
        }

        void MoveStone()
        {
            if (transfer == Transfer.None || !player.IsGameplay || Time.deltaTime <= 0f) return;
            handTime += Time.deltaTime;
            if (transfer == Transfer.PickUp)
            {
                float reach = Still ? 1f : Mathf.SmoothStep(0f, 1f, handTime / .32f);
                var stone = looseStone.transform;
                stone.position = Vector3.Lerp(stone.parent.TransformPoint(benchSeat), Paw(), reach);
                if (reach < 1f) return;
                stone.localPosition = benchSeat;
            }
            else
            {
                // La animación de uso ya extiende la pata. Soltamos la pieza desde
                // esa posición y la dejamos exactamente en el asiento de la escena.
                var stone = placedStone.transform;
                if (handTime <= .18f) release = Paw();
                float t = Still ? 1f : Mathf.Clamp01((handTime - .18f) / .50f);
                Vector3 end = stone.parent.TransformPoint(shellSeat);
                stone.position = Vector3.Lerp(release, end, t) + Vector3.up * (1.32f * t * (1f - t));
                if (t < 1f) return;
                stone.localPosition = shellSeat;
                GameAudio.PlayAt(SoundKeys.Place, stone.position, 0f, .72f);
            }
            transfer = Transfer.None;
        }

        // Mismo pigmento y relieve del atlas. Solo se modifica la luz reflejada
        // por cada pieza, sin clonar materiales ni alterar el resto de la fuente.
        sealed class Highlight
        {
            static readonly int BaseColor = Shader.PropertyToID("_BaseColor");
            readonly Renderer surface;
            readonly MaterialPropertyBlock block = new MaterialPropertyBlock();
            readonly Color color;
            float previous = 1f;
            public Highlight(Transform piece)
            {
                surface = piece.GetComponent<Renderer>();
                if (surface) color = surface.sharedMaterial.GetColor(BaseColor);
            }
            public void Set(float gain)
            {
                if (!surface || Mathf.Approximately(previous, gain)) return;
                previous = gain;
                surface.GetPropertyBlock(block);
                block.SetColor(BaseColor, new Color(color.r * gain, color.g * gain, color.b * gain, color.a));
                surface.SetPropertyBlock(block);
            }
        }

        void ShowClues(float phase)
        {
            bool investigating = !Has(Classified);
            bool atRim = !Has(Watched) || !Has(Asked) || (Has(TookStone) && !Has(Ignored));
            bool reading = running && (action == Action.Record || action == Action.Replay);
            // La concha recoge la luz al bajar el hocico, aun estando vacía.
            // Con el guijarro dentro se distingue la veta y la piedra permanece
            // cuando se reinicia la fuente. El cilindro marca los tres tiempos.
            float down = Still ? 0f : Mathf.SmoothStep(0, 1, Mathf.InverseLerp(Beats[1], 1.85f, phase)) *
                (1f - Mathf.SmoothStep(0, 1, Mathf.InverseLerp(Beats[2], 3.30f, phase)));
            shell.Set(investigating && (atRim || running) ? 1.85f + down * 1.35f : 1f);
            pebble.Set(investigating && !Has(TookStone) ? 3.2f : 1f);
            seatedPebble.Set(Has(Placed) ? 2.4f : 1f);
            float beat = 0f;
            if (reading && !Still)
                foreach (float at in Beats)
                    beat = Mathf.Max(beat, 1f - Mathf.Abs(phase - at - .20f) / .32f);
            recorder.Set(investigating && (!Has(Compared) || HasProofs) ?
                (reading ? 2.3f + beat * 1.35f : 1.85f) : 1f);
        }

        void UpdateProps(bool snap)
        {
            bool active = Available;
            if (active) MoveStone();
            looseStone.SetActive(active && (!Has(TookStone) || transfer == Transfer.PickUp));
            placedStone.SetActive(active && Has(Placed));
            if (!running || action != Action.Replay) projection.gameObject.SetActive(false);
            bool open = active && Has(Drawer);
            var end = open ? closed + Vector3.back * .35f : closed;
            tray.localPosition = snap ? end : Vector3.MoveTowards(tray.localPosition, end, Time.deltaTime * 1.1f);
            if (snap || open != drawerWasOpen) folio.SetActive(open);
            drawerWasOpen = open;
        }
    }
}
