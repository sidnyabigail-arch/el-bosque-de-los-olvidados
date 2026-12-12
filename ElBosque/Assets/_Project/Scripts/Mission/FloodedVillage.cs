using System.Collections.Generic;
using ElBosque.UI;
using ElBosque.Audio;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.Resonance;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Esclusa del lago, registros de las tres fechas y órdenes del Barquero. Los estados permanentes se guardan por hito.</summary>
    public sealed class FloodedVillage : MonoBehaviour
    {
        public const string Entered = "sumergida_llegada", FromValdara = "sumergida.desde_valdara", DockInValdara = "valdara.ruta_sumergida";
        public const string ToSummit = "sumergida.ruta_cumbres", FromVillage = "cumbres.desde_aldea";
        public const string MapOld = "sumergida.plano_archivo", MapNow = "sumergida.plano_actual", MapMatched = "sumergida_plano_cotejado";
        public const string Tested = "sumergida_torno_probado", MapTable = "sumergida.mesa_de_los_planos";
        public const string Low = "sumergida_agua_baja", Part = "sumergida_pieza_de_ancla", Pump = "sumergida_bomba_reparada";
        public const string Refuge = "sumergida_refugio_anclado", Register = "sumergida.registro_evacuacion";
        internal const string PlaqueCheckpoint = "Placa de la llave del último camino";
        internal const string LetterCheckpoint = "Carta de Nara bajo el sello";
        internal const string RouteCheckpoint = "Rumbo a las Cumbres del Eco";
        internal const string RegisterCheckpoint = "Registro de evacuación del manantial";
        internal const string ClockCheckpoint = "Las tres fechas del relojero";
        public const string Front = "sumergida_acceso_frontal", Side = "sumergida_acceso_lateral", Proof = "sumergida_retencion";
        public const string BeforeBoat = "sumergida_barquero_encontrado", Freed = "sumergida_barquero_libre", Key = "sumergida_llave_del_camino";
        public const string Ascended = "sumergida_ascenso_felino", Letter = "sumergida.carta_de_nara", Plaque = "sumergida.placa_de_ruta", ToMountains = "sumergida_ruta_cotejada";
        public static string Date(int i) => "sumergida.fecha_" + i;
        public static string Order(int i) => "sumergida_orden_cortada_" + i;
        public static readonly string[] Dates = { "Víspera · una muesca", "Primer día · dos muescas", "Segundo día · tres muescas" };

        [SerializeField] CatMotor cat;
        [SerializeField] SaveSystem saves;
        [SerializeField] DialogueRunner runner;
        [SerializeField] DialogueAsset survivor, clockVoices, ferryman;
        [SerializeField] EvidenceDefinition retention, routeEvidence;
        [SerializeField] Transform basinWater, dialHand;
        [SerializeField] GameObject pumpPart, frontLeaf, sideLeaf, ferrymanVisual;
        [SerializeField] GameObject[] records, warningShapes, bonds, bodyWraps;
        [SerializeField] Transform[] platforms, safeEdges;
        [SerializeField] Transform[] shoulderWaistAnkle;
        [SerializeField] LineRenderer[] orderRopes;
        [SerializeField] Material taut, relaxed;
        [SerializeField] Animator heronAnimator;
        [SerializeField] SkinnedMeshRenderer heronSkin;
        int reliefShape=-1, ankleShape=-1;
        bool lastRelieved;
        PlayerInputReader input;
        CatCombat combat;
        Health health;
        string lastGoal;
        Renderer[] lines;
        int currentOrder = -1;
        bool stoodInPull;
        float beat, rescueAt;
        RegionPassage returnToValdara;
        Renderer[][] tableSurfaces;
        MaterialPropertyBlock tableTint;
        Color[][][] tableColors;
        Coroutine dateTurn;
        static readonly int BaseTint = Shader.PropertyToID("_BaseColor");
        public bool InCampaign => H(Entered);
        Vector3[] rests;
        public float AlarmTime => beat;
        public bool CaseActive => currentOrder >= 0;
        const float MaxPontoonMove = .19f;
        bool Armed => H(BeforeBoat) && !H(Freed);
        internal Material WaterMaterial => basinWater.GetComponent<MeshRenderer>().sharedMaterial;
        public bool LowWater => H(Low);
        // La escala ya tiene un paso de regreso. Hay que ofrecer la bajada desde
        // el otro lado de la baranda, antes de que la pieza sea visible desde el suelo.
        Transform basinStep;
        internal bool AtBasinTop => basinStep &&
            Vector3.Dot(cat.transform.position - basinStep.position, basinStep.forward) < -.24f;
        internal Vector3 BasinGrip => basinStep.position - basinStep.forward * .39f + Vector3.up * .60f;
        internal Vector3 BasinFoot => basinStep.position + basinStep.forward * .33f - Vector3.up * .10f;
        internal bool OnBasinFloor => basinStep && Mathf.Abs(cat.transform.position.y - BasinFoot.y) < .18f;

        void BindBasinStep()
        {
            foreach (var step in GetComponentsInChildren<ContextualStep>())
            {
                if ((step.InteractionPoint - basinWater.parent.position).sqrMagnitude > 1f) continue;
                // Solo el punto de enfoque de la escala, sin malla ni colisión.
                // El asidero original quedaba dentro del canto de piedra del rellano.
                basinStep = step.transform;
                basinStep.position += basinStep.forward * .26f;
                break;
            }
        }

        void BindClockStairs()
        {
            var room = transform.Find("Interior de la casa del relojero");
            if (!room) return;
            var steps = new BoxCollider[4];
            for (int i = 0; i < steps.Length; i++)
            {
                var step = room.Find("Escalón del taller " + (i + 1));
                if (!step || !step.TryGetComponent(out steps[i])) return;
            }

            // Las contrahuellas de 15,6 cm superan los 12 cm del gato. La pendiente
            // une la tarima con el último peldaño, que sirve de descanso al bajar.
            var first = steps[0];
            var last = steps[3];
            Vector3 top = last.transform.localPosition + new Vector3(0, last.size.y * .5f, -last.size.z * .5f);
            float tread = steps[1].transform.localPosition.z - first.transform.localPosition.z;
            Vector3 foot = new Vector3(top.x, 0, top.z - steps.Length * tread);
            var slope = new GameObject("Apoyo de la escalera del relojero").transform;
            slope.SetParent(room, false);
            slope.localPosition = (foot + top) * .5f;
            slope.localRotation = Quaternion.LookRotation(top - foot);
            var support = slope.gameObject.AddComponent<BoxCollider>();
            support.size = new Vector3(first.size.x, .10f, Vector3.Distance(foot, top));
            support.center = Vector3.down * (support.size.y * .5f);
            for (int i = 0; i < steps.Length - 1; i++) steps[i].enabled = false;
        }

        void BindRefugePages()
        {
            // Solo los asideros, sin desplazar las tablas, el muro ni el depósito.
            foreach (var page in GetComponentsInChildren<InspectionPoint>())
            {
                if (page.PersistentId == Plaque)
                {
                    // La cara sur da al agua. Se lee desde la mitad norte del piso de ascenso.
                    var reader = page.transform.Find("Lectura desde el rellano");
                    if (reader) reader.localPosition = new Vector3(-.19f, .02f, .52f);
                    page.FirstReadClosed.AddListener(() => SaveReading(PlaqueCheckpoint));
                    continue;
                }
                if (page.PersistentId != Register && page.PersistentId != Letter) continue;
                if (page.PersistentId == Letter)
                {
                    page.FirstReadClosed.AddListener(() => SaveReading(LetterCheckpoint));
                    // Al borde de la cabaña faltaban 6,8 cm para la cápsula del gato.
                    var feet = page.transform.Find("Lectura desde el rellano");
                    if (feet) feet.localPosition = new Vector3(.22f, .02f, -.68f);
                    foreach (var station in GetComponentsInChildren<FloodedStation>())
                        if (station.PersistentId == "sumergida.cotejo_ruta")
                            ExposeGrip(station.transform.Find("Asidero de " + station.Prompt), page.ActorPosition);
                }
                ExposeGrip(page.transform.Find("Frente del pliego"), page.ActorPosition);
                if (page.PersistentId == Register) page.FirstReadClosed.AddListener(() => SaveReading(RegisterCheckpoint));
            }
        }

        void SaveReading(string checkpoint)
        {
            RefreshGoal();
            saves.RequestSave(checkpoint);
        }

        void ExposeGrip(Transform grip, Vector3 from)
        {
            if (!grip) return;
            from.y = grip.position.y;
            Vector3 toGrip = grip.position - from;
            float reach = toGrip.magnitude;
            foreach (var hit in Physics.RaycastAll(from, toGrip, reach, ~0, QueryTriggerInteraction.Ignore))
            {
                if (!(hit.collider is BoxCollider) || hit.distance >= reach || hit.transform.IsChildOf(cat.transform)) continue;
                grip.position = hit.point + hit.normal * .04f;
                reach = hit.distance;
            }
        }

        public int DateIndex => Mathf.Clamp((int)GameState.GetValue("sumergida/reloj", 0),0,2);
        internal static string Trace(int i) => "sumergida.reloj.rastro_"+i;
        internal static bool Known(int i) => H(Trace(i)) || H(Date(i)) || H(Proof);
        internal static readonly string[] TraceNames={"el equipaje de la familia","la orden tras la reja","el pliego rasgado"};
        bool aimingClock;
        internal void AimClock(float angle)
        {
            aimingClock=true;
            dialHand.localRotation=Quaternion.Euler(0,0,-angle);
        }
        internal void ReleaseClock()
        {
            aimingClock=false;
            dialHand.localRotation=Quaternion.Euler(0,0,-120f*DateIndex);
        }
        internal void FindTrace(int i)
        {
            string[] notes={"El asa de la maleta tiene una muesca. La familia se preparaba para salir.",
                "La orden lleva dos muescas y está detrás de la reja. El Conservador detuvo la salida.",
                "Los trozos de lacre encajan. Tres muescas: la familia reclamó poder decidir."};
            Notebook.NotePlace("Taller del relojero · "+TraceNames[i],notes[i]);
            Mark(Trace(i),notes[i]);
            if(DateIndex==i)records[i].SetActive(true);
        }
        void MountClockWorkshop()
        {
            var dial = dialHand.parent;
            var room = dial.parent;
            var kit = InteriorKit.Load(room, "Relojeria_v1");
            if (kit)
            {
                kit.Place("TallerDelLago", room, Vector3.zero);
                foreach (Transform child in room)
                {
                    if (!child.TryGetComponent<BoxCollider>(out var box) || box.isTrigger) continue;
                    foreach (var oldPlank in child.GetComponentsInChildren<MeshRenderer>(true))
                        oldPlank.enabled = false;
                }
                kit.Replace("RelojDeMareas", dial.Find("Reloj_De_Evacuacion"));
                kit.Replace("AgujaDeMareas", dialHand.Find("Aguja_De_Evacuacion"));
                kit.Replace("BancoDeArchivo", room.Find("Escritorio de la familia/Mesa_Del_Relojero"));
                InteriorKit.Lamp(room, new Vector3(.70f, 1.37f, 1.19f), new Color(1f, .74f, .46f), 2.45f, 1.25f);
                InteriorKit.Lamp(room, new Vector3(-2.12f, 1.64f, .10f), new Color(.56f, .79f, 1f), 2.8f, .68f);
            }

            Vector3[] positions = {new(-.08f,0,-.43f), new(.85f,0,.12f), new(2.13f,.64f,.84f)};
            string[] traces = {"Equipaje", "OrdenEnrejada", "LacrePartido"};
            string[] pages = {"Solicitud", "Mandato", "Reclamo"};
            for (int i = 0; i < records.Length; i++)
            {
                var holder = new GameObject("Vestigio · " + TraceNames[i]).transform;
                holder.SetParent(room, false);
                holder.localPosition = positions[i];
                var art = records[i].GetComponentInChildren<MeshFilter>(true);
                if (kit)
                {
                    // Desde la terraza, el asa y la primera muesca asoman junto al gato.
                    kit.Place(traces[i], holder, Vector3.zero, i == 0 ? 18f : 0f);
                    kit.Replace(pages[i], art.transform);
                    art.transform.localScale = Vector3.one;
                    art.transform.localPosition = new Vector3(0f, .338f, .045f);
                    records[i].GetComponent<InspectionPoint>().EnmarcarDocumentoDelRelojero();
                }
                else
                {
                    PlaceOriginalTrace(holder, art, i);
                }
                FloodedStation.PlaceTrace(holder, this, i);
            }
        }

        void PlaceOriginalTrace(Transform holder, MeshFilter art, int index)
        {
            var metal = dialHand.GetComponentInChildren<MeshRenderer>().sharedMaterial;
            for (int tick = 0; tick <= index; tick++)
            {
                float angle = index * 120f * Mathf.Deg2Rad + (tick - index * .5f) * .13f;
                var bead = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                bead.name = "Remache de la fecha " + (index + 1);
                var collider = bead.GetComponent<Collider>();
                collider.enabled = false;
                Destroy(collider);
                bead.transform.SetParent(dialHand.parent, false);
                bead.transform.localPosition = new Vector3(.31f * Mathf.Sin(angle), .55f + .31f * Mathf.Cos(angle), -.132f);
                bead.transform.localScale = new Vector3(.029f, .029f, .019f);
                bead.GetComponent<Renderer>().sharedMaterial = metal;
            }
            var prop = new GameObject(art.name).transform;
            prop.SetParent(holder, false);
            prop.localPosition = new Vector3(.26f, -.14f, 0);
            prop.gameObject.AddComponent<MeshFilter>().sharedMesh = art.sharedMesh;
            prop.gameObject.AddComponent<MeshRenderer>().sharedMaterials = art.GetComponent<MeshRenderer>().sharedMaterials;
        }
        public static bool H(string key) => GameState.Reached(key);

        System.Collections.IEnumerator Start()
        {
            // La llegada de RegionPassage registra la campaña en Start, cualquiera que sea
            // el orden de los componentes. Sus extremos se conservan activos para la validación.
            yield return null;
            if (!InCampaign)
            {
                foreach (Transform child in transform)
                    if (!child.TryGetComponent<RegionPassage>(out _)) child.gameObject.SetActive(false);
                ferrymanVisual.SetActive(false);
                enabled = false;
                yield break;
            }
            foreach (var passage in GetComponentsInChildren<RegionPassage>())
                if (passage.PersistentId == FromValdara) { returnToValdara = passage; break; }
            MountClockWorkshop();
            tableTint = new MaterialPropertyBlock();
            tableColors = new Color[records.Length][][];
            tableSurfaces = new Renderer[records.Length][];
            for (int i = 0; i < records.Length; i++)
            {
                tableSurfaces[i] = records[i].GetComponentsInChildren<Renderer>(true);
                tableColors[i] = new Color[tableSurfaces[i].Length][];
                for (int r=0;r<tableSurfaces[i].Length;r++)
                {
                    var materials=tableSurfaces[i][r].sharedMaterials;
                    var colors=tableColors[i][r]=new Color[materials.Length];
                    for(int slot=0;slot<colors.Length;slot++) colors[slot]=materials[slot].GetColor(BaseTint);
                }
                records[i].SetActive(i == DateIndex && Known(i));
            }
            BindBasinStep();
            BindClockStairs();
            BindRefugePages();
            input = cat.GetComponent<PlayerInputReader>();
            combat = cat.GetComponent<CatCombat>();
            health = cat.GetComponent<Health>();
            lines = new Renderer[bonds.Length];
            for (int i = 0; i < lines.Length; i++) lines[i] = bonds[i].GetComponentInChildren<Renderer>();
            rests = new Vector3[platforms.Length];
            pontoonFloors = new BoxCollider[platforms.Length];
            for (int i = 0; i < platforms.Length; i++)
            {
                var deck = platforms[i];
                rests[i] = deck.localPosition;
                var floor = deck.Find("Tablones de la plataforma");
                if (floor) floor.TryGetComponent(out pontoonFloors[i]);
                // Las escenas existentes guardan ambos puntos del peldaño como hermanos del pontón.
                string stepName = "Trepar al peldaño " + (i + 1);
                var edge = deck.parent.Find(stepName);
                var landing = deck.parent.Find(stepName + " · llegada");
                if (edge && landing && edge.TryGetComponent<ContextualStep>(out _))
                {
                    edge.SetParent(deck, true);
                    landing.SetParent(deck, true);
                }
            }
            SyncPontoonRails(Armed || (H(Freed) && AbovePontoon()));
            reliefShape=FindShape(heronSkin.sharedMesh,"Alivio");
            ankleShape=FindShape(heronSkin.sharedMesh,"SoltarTobillo");
            ApplyPose(true);
            RefreshGoal();
        }

        static int FindShape(Mesh mesh, string name)
        {
            for (int i=0;i<mesh.blendShapeCount;i++)
            {
                string imported=mesh.GetBlendShapeName(i);
                if (imported==name || imported.EndsWith("."+name,System.StringComparison.Ordinal)) return i;
            }
            return -1;
        }

        void Update()
        {
            if (!input || !cat || !input.IsGameplay) return;
            if (Armed) SyncPontoonRails(true);
            else if (pontoonRailOwner && !AbovePontoon()) SyncPontoonRails(false);
            ApplyPose(false);
            if (Armed) UpdateOrders(Time.deltaTime);
            if (cat.transform.position.y < -.60f && Time.time >= rescueAt) Rescue();
            RefreshGoal();
        }

        void ApplyPose(bool instant)
        {
            Vector3 water = basinWater.localPosition;
            float surface = LowWater ? -.13f : .63f;
            water.y = instant ? surface : Mathf.MoveTowards(water.y, surface, Time.deltaTime * .64f);
            basinWater.localPosition = water;
            bool dry = LowWater && water.y <= .04f;
            pumpPart.SetActive(dry && !H(Part));
            frontLeaf.SetActive(!H(Front)); sideLeaf.SetActive(!H(Side));
            if(!aimingClock) dialHand.localRotation = Quaternion.Euler(0,0,-120f * DateIndex);
            bool relieved = H(Freed);
            if (instant || relieved!=lastRelieved)
            {
                if (relieved) heronAnimator.Play("Alivio",0,instant ? 1f : 0f);
                else heronAnimator.Play("Reposo");
                lastRelieved=relieved;
            }
            if (reliefShape>=0)
            {
                float target=relieved ? 100f : 0f;
                heronSkin.SetBlendShapeWeight(reliefShape,instant ? target : Mathf.MoveTowards(heronSkin.GetBlendShapeWeight(reliefShape),target,Time.deltaTime*85f));
            }
            if (ankleShape>=0) heronSkin.SetBlendShapeWeight(ankleShape,H(Order(2)) ? 100f : 0f);
            for(int i=0;i<orderRopes.Length;i++)
            {
                var rope=orderRopes[i]; bool attached=!H(Order(i));
                bodyWraps[i].SetActive(attached);
                rope.enabled=attached;
                if (!attached) continue;
                Vector3 a=shoulderWaistAnkle[i].position,b=bonds[i].transform.position+Vector3.up*.28f;
                bool tense=currentOrder==i && beat>=1.05f && beat<2.55f;
                float sag=tense ? .035f : .23f;
                rope.startWidth=rope.endWidth=tense ? .060f : .047f;
                for(int point=0;point<5;point++)
                {
                    float ratio=point*.25f;
                    rope.SetPosition(point,Vector3.Lerp(a,b,ratio)-Vector3.up*(sag*Mathf.Sin(ratio*Mathf.PI)));
                }
            }
            if (!Armed) for (int i = 0; i < bonds.Length; i++)
            {
                bonds[i].SetActive(!H(Order(i)));
                warningShapes[i].SetActive(false);
            }
        }

        public void Mark(string key, string note)
        {
            GameState.SetFlag(key);
            if (!string.IsNullOrEmpty(note)) Messages.Show(note);
            RefreshGoal();
        }

        public void ChooseMap(bool present)
        {
            if (!H(MapNow) || !H(MapOld)) { Messages.Show("Abre los dos planos del muelle antes de comparar las pasarelas."); return; }
            if (present) Mark(MapMatched, "La pasarela actual conserva los puntales. El plano presente coincide con el borde de piedra.");
            else Messages.Show("Ese plano muestra la calle que hoy está bajo el agua. Desde el torno puedes comprobar las dos marcas y seguir los puntales de la pasarela.");
        }

        public void ToggleWater()
        {
            GameState.SetFlag(Low,!LowWater);
            GameState.SetFlag(Tested);
            GameAudio.PlayAt(SoundKeys.DialWater,basinWater.position);
            Messages.Show(LowWater ? "La marca de piedra queda sobre el agua. Baja por los peldaños hasta la pieza." : "La boya vuelve a la marca alta. El rellano y su escalera siguen secos.");
            RefreshGoal();
        }

        DialogueAsset encounterLine;
        void Speak(string speaker,string text)
        {
            if (!runner || runner.IsRunning) return;
            if (!encounterLine)
            {
                encounterLine = ScriptableObject.CreateInstance<DialogueAsset>();
                var node = new DialogueNode { id = "inicio" };
                node.lines.Add(new DialogueLine());
                encounterLine.Nodes.Add(node);
            }
            var line = encounterLine.Nodes[0].lines[0];
            line.speaker = speaker;
            line.text = text;
            runner.Begin(encounterLine,speaker);
        }

        void OnDestroy() { if (encounterLine) Destroy(encounterLine); }

        public void AskAboutPump() => Speak("Habitante", H(Part)
            ? "¡Traes la pieza de ancla! La bomba está al pie de estos escalones. La salida de la izquierda riega el huerto; la otra purga el aire hacia la orilla."
            : "El huerto se está secando. En el cajón de la compuerta hay una pieza de ancla. Desde el muelle puedes comparar los planos para encontrarla.");

        public void Anchor()
        {
            Mark(Refuge,"Refugio estabilizado. El manantial, el huerto y la escalera de la orilla quedan accesibles.");
            Notebook.NotePlace("Refugio del manantial", "La señal de Pip se vio en otro refugio, más adentro del archivo. La pieza de ancla mantiene abierta esta salida.");
            health.Restore(); saves.RequestSave("Refugio del manantial");
            if (survivor) runner.Begin(survivor,"Habitante del refugio");
        }

        public void Rest()
        {
            health.Restore(); saves.RequestSave("Descanso en el manantial");
            Messages.Show("El agua del manantial te devuelve las fuerzas.");
        }

        internal bool FacingRecord(Transform reader, Vector3 selector)
        {
            var record = records[DateIndex];
            if (!record.activeInHierarchy || !record.TryGetComponent<InspectionPoint>(out var page)) return false;
            Vector3 toPage = Vector3.ProjectOnPlane(page.InteractionPoint - reader.position, Vector3.up);
            Vector3 toDial = Vector3.ProjectOnPlane(selector - reader.position, Vector3.up);
            if (toPage.sqrMagnitude > 1.10f * 1.10f || toPage.sqrMagnitude >= toDial.sqrMagnitude) return false;
            float facing = Vector3.Dot(reader.forward, toPage.normalized);
            return facing >= .2f && facing > Vector3.Dot(reader.forward, toDial.normalized);
        }

        public void TurnDial(int to)
        {
            if (dateTurn != null) return;
            int from = DateIndex;
            if(to==from || !Known(to)) return;
            GameState.SetValue("sumergida/reloj", to);
            string cue = to == 0 ? SoundKeys.NotebookPage : to == 1 ? SoundKeys.Place : SoundKeys.LockOpen;
            GameAudio.PlayAt(cue, dialHand.position);
            Messages.Show("Selector del reloj · " + Dates[to] + ". Examina la habitación registrada.");
            dateTurn = StartCoroutine(TurnRecord(from, to));
        }

        System.Collections.IEnumerator TurnRecord(int from, int to)
        {
            const float halfTurn = .16f;
            for (float t=0; t < halfTurn; t+=Time.deltaTime)
            {
                TintRecord(from, 1f - Mathf.SmoothStep(0f, 1f, t / halfTurn));
                yield return null;
            }
            records[from].SetActive(false);
            TintRecord(to, 0f);
            records[to].SetActive(true);
            for (float t=0; t < halfTurn; t+=Time.deltaTime)
            {
                TintRecord(to, Mathf.SmoothStep(0f, 1f, t / halfTurn));
                yield return null;
            }
            TintRecord(to, 1f);
            dateTurn = null;
        }

        void TintRecord(int date, float light)
        {
            for (int r=0;r<tableSurfaces[date].Length;r++)
            {
                var part=tableSurfaces[date][r];var colors=tableColors[date][r];
                for(int slot=0;slot<colors.Length;slot++)
                {
                    if(light>=1)
                    {
                        part.SetPropertyBlock(null,slot);
                        continue;
                    }
                    part.GetPropertyBlock(tableTint,slot);
                    tableTint.SetColor(BaseTint,Color.Lerp(colors[slot]*.06f,colors[slot],light));
                    part.SetPropertyBlock(tableTint,slot);
                }
            }
        }

        public void CompareClock()
        {
            if (H(Proof) || !H(Date(0)) || !H(Date(1)) || !H(Date(2)) || !H(Register)) return;
            Mark(Proof,"Las tres habitaciones corresponden a las fechas anotadas en el refugio.");
            Notebook.Record(retention,"Reloj de las tres fechas y registro de evacuación del refugio");
            if(clockVoices) runner.Begin(clockVoices,"Registro del relojero");
            saves.RequestSave(ClockCheckpoint);
        }

        public void ReadyBoat()
        {
            SyncPontoonRails(true);
            Mark(BeforeBoat,"La cuerda se tensa antes del tirón. Esquiva, sube al peldaño y toca la campanilla junto al nudo abierto.");
            saves.RequestSave("Antes del Barquero · borde seco del embarcadero");
            beat=0f;
            Speak("Barquero", "Cuando se tensan los cabos, mis remos vuelven solos al mismo destino. ¿Puedes soltar las tres órdenes?");
        }

        BoxCollider[] pontoonFloors;
        PontoonRailOpenings pontoonRailOwner;

        bool AbovePontoon()
        {
            // Incluye la cápsula al abandonar un peldaño o cargar sobre él.
            Vector3 feet = cat.transform.position;
            foreach (var floor in pontoonFloors)
            {
                if (!floor) continue;
                var bounds = floor.bounds;
                if (feet.y < bounds.min.y - .20f || feet.y > bounds.max.y + 1f) continue;
                Vector3 point = new Vector3(feet.x, bounds.center.y, feet.z);
                if (bounds.SqrDistance(point) <= .25f * .25f) return true;
            }
            return false;
        }

        void SyncPontoonRails(bool open)
        {
            if (open == (pontoonRailOwner != null)) return;
            if (!open)
            {
                pontoonRailOwner.Release(this);
                pontoonRailOwner = null;
                return;
            }
            var rails = transform.parent.Find("Barandas (colisión)");
            if (!rails) return;
            if (!rails.TryGetComponent(out pontoonRailOwner))
                pontoonRailOwner = rails.gameObject.AddComponent<PontoonRailOpenings>();
            var openings = new List<Bounds>();
            for (int i = 0; i < pontoonFloors.Length; i++)
            {
                var floor = pontoonFloors[i];
                if (!floor) continue;
                var bounds = floor.bounds;
                bounds.center += platforms[i].parent.TransformVector(rests[i] - platforms[i].localPosition);
                // Intersección de las huellas del tablón en reposo y con el máximo tirón.
                Vector3 shift = floor.transform.parent.parent.TransformVector(Vector3.right * MaxPontoonMove);
                bounds.center += shift * .5f;
                bounds.size -= new Vector3(Mathf.Abs(shift.x), 0, Mathf.Abs(shift.z));
                openings.Add(bounds);
            }
            pontoonRailOwner.Acquire(this, openings);
        }

        void OnDisable()
        {
            SyncPontoonRails(false);
        }

        void UpdateOrders(float dt)
        {
            int next = -1;
            for (int i = 0; i < bonds.Length; i++) if (!H(Order(i))) { next=i; break; }
            if (next < 0) return;
            if (next != currentOrder) { currentOrder=next; beat=0; stoodInPull=false; }
            // Hasta que el gato vuelve al muelle no se disparan ni acumulan tirones.
            Vector3 flat = Vector3.ProjectOnPlane(cat.transform.position - platforms[next].position, Vector3.up);
            if (flat.sqrMagnitude>14f)
            {
                beat=0; stoodInPull=false; warningShapes[next].SetActive(false);
                platforms[next].localPosition=rests[next];
                return;
            }
            float prev=beat; beat+=dt;
            if (prev<1.05f && beat>=1.05f) GameAudio.PlayAt(SoundKeys.BellAnswer,bonds[next].transform.position);
            bool warning=beat>=1.05f && beat<2.50f;
            warningShapes[next].SetActive(warning);
            lines[next].sharedMaterial=warning?taut:relaxed;
            bool onDeck = flat.sqrMagnitude < 1.70f && cat.transform.position.y >= platforms[next].position.y-.12f;
            // Una esquiva válida puede sacar las cuatro patas fuera del tablón antes del tirón.
            if (onDeck && beat>=2.26f && prev<2.50f) stoodInPull=true;
            if (prev<2.50f && beat>=2.50f)
            {
                if (stoodInPull && combat.IsInvulnerable)
                    GameState.SetFlag("sumergida_esquiva_" + next);
                else if (onDeck) { Rescue(); return; }
            }
            bool reduced = ElBosque.Vfx.Vfx.ReducedMotion;
            float move = Mathf.Sin(Mathf.InverseLerp(2.5f,3.55f,beat)*Mathf.PI) * (reduced ? .035f : MaxPontoonMove);
            platforms[next].localPosition=rests[next] + Vector3.right*move;
            if (beat>=5.2f) { beat=0; stoodInPull=false; }
        }

        public void Ring(int index)
        {
            if (index!=currentOrder || !Armed) return;
            if (!H("sumergida_esquiva_"+index)) { Messages.Show("Falta soltar la tensión. Esquiva cuando la orden tire de esta plataforma."); return; }
            if (beat<2.55f || beat>5.1f || cat.transform.position.y < platforms[index].position.y+.18f)
            { Messages.Show("Tras el tirón, sube al peldaño marcado. Desde arriba el nudo responde al pulso."); return; }
            Mark(Order(index), "La orden deja de sujetar la barca.");
            platforms[index].localPosition=rests[index];
            bonds[index].SetActive(false); warningShapes[index].SetActive(false); currentOrder=-1;
            if (H(Order(0))&&H(Order(1))&&H(Order(2)))
            {
                Mark(Freed,"El Barquero afloja los remos. Acércate a elegir tu destino.");
                saves.RequestSave("Barquero libre");
            }
        }

        void Rescue()
        {
            if (Time.time<rescueAt) return;
            rescueAt=Time.time+1.5f;
            int index=Mathf.Clamp((int)GameState.GetValue("sumergida/borde_seco",0),0,safeEdges.Length-1);
            var edge=safeEdges[index];
            cat.Teleport(edge.position,edge.rotation);
            if (returnToValdara) returnToValdara.RequireHoldAtRescueEdge(edge.position);
            if (health.Current>1) health.TakeHit(new Hit{Amount=1});
            Messages.Show("La cuerda te devuelve al último borde seco.");
            if (currentOrder>=0) {
                platforms[currentOrder].localPosition=rests[currentOrder];
                warningShapes[currentOrder].SetActive(false);
            }
            beat=0; stoodInPull=false;
        }

        public void ReachDryEdge(int index)
        {
            if (index < 0 || index>=safeEdges.Length) return;
            GameState.SetValue("sumergida/borde_seco",index);
        }

        public void AcceptKey()
        {
            if (H(Freed) && !H(Key) && ferryman && !runner.IsRunning)
                runner.Begin(ferryman, "Barquero");
        }

        public void CompareRoute()
        {
            if (!H(Letter)||!H(Plaque)||!H(Key)||!H(Ascended)) return;
            Mark(ToMountains,"La ruta sube a las Cumbres del Eco. Fuera del archivo, el paso sigue esperando la firma de Despedida.");
            Notebook.Record(routeEvidence,"Placa de la llave y nota de Nara bajo el sello de evacuación");
            saves.RequestSave(RouteCheckpoint);
        }

        void RefreshGoal()
        {
            string next = Goal();
            if (lastGoal==next) return;
            lastGoal=next; Notebook.SetObjective(next);
        }

        public string GuideTarget()
        {
            if (!H(MapOld)) return MapOld;
            if (!H(MapNow)) return MapNow;
            if (!H(MapMatched)) return H(Tested) || LowWater ? MapTable : "sumergida.manivela";
            if (!H(Part)) return LowWater ? "sumergida.pieza" : "sumergida.manivela";
            if (!H(Pump)) return "sumergida.bomba";
            if (!H(Refuge)) return "sumergida.habitante";
            if (!H(Register)) return Register;
            if (!H(Front)) return "sumergida.puerta_frontal";
            if (!H(Side)) return "sumergida.puerta_costado";
            for(int i=0;i<3;i++) if(!Known(i))return Trace(i);
            if (!H(Date(0)) || !H(Date(1)) || !H(Date(2))) return H(Date(DateIndex)) ? "sumergida.selector" : Date(DateIndex);
            if (!H(Proof)) return "sumergida.cotejo_reloj";
            if (!H(BeforeBoat)) return "sumergida.encuentro_barquero";
            if (!H(Freed)) { for (int i=0;i<3;i++) if(!H(Order(i))) return "sumergida.nudo_"+i; }
            if (!H(Key)) return "sumergida.aceptar_llave";
            if (!H(Ascended)) return "sumergida.agarre";
            if (!H(Plaque)) return Plaque;
            if (!H(Letter)) return Letter;
            return H(ToMountains) ? ToSummit : "sumergida.cotejo_ruta";
        }

        bool InDryBasin => LowWater && OnBasinFloor &&
            (cat.transform.position - BasinFoot).sqrMagnitude < 2.4f * 2.4f;

        public string Goal()
        {
            if (!H(MapOld)||!H(MapNow)) return "Abre los dos planos en el embarcadero. Fíjate en qué se apoya la pasarela de hoy.";
            if (!H(MapMatched)) return H(Tested) || LowWater
                ? "Vuelve a los dos planos del muelle. ¿Qué estructura coincide con la marca de cal y los puntales?"
                : "Desde la pasarela alta, llega al torno y comprueba dónde deja el agua su marca de cal.";
            if (InDryBasin) return H(Part)
                ? "Vuelve por la escala al rellano de la compuerta. La bomba está al oeste, en el huerto."
                : "Recoge la pieza de ancla del cajón, junto al pie de la escala.";
            if (!H(Part)) return LowWater
                ? "El nivel ha bajado. Desde el rellano de la compuerta, usa la escala para llegar al cajón."
                : "Desde la pasarela alta, baja el agua con el torno de la compuerta.";
            if (!H(Pump)) return "Sigue la senda del oeste hasta el huerto. Repara la bomba del manantial.";
            if (!H(Refuge)) return "Entrega la pieza de ancla al refugio, sobre las escaleras del huerto.";
            if (!H(Register)) return "Lee el registro de evacuación que conservan en el refugio.";
            if (!H(Front)||!H(Side)) return "Abre los dos accesos de la casa del relojero, por la terraza de madera y el costado.";
            if(!Known(0)||!Known(1))return "Busca la maleta y la orden enrejada en la planta baja del relojero. Cuenta las muescas.";
            if(!Known(2))return "Sube la escalera del taller. En el extremo del rellano quedan dos mitades de un sello.";
            if (!H(Date(0))||!H(Date(1))||!H(Date(2))) return "Orienta la aguja hacia las muescas de cada vestigio y examina el registro que aparece.";
            if (!H(Proof)) return "Coteja las tres fechas con el registro de evacuación en el banco del relojero.";
            if (!H(BeforeBoat)) return "Vuelve al muelle. Habla con el Barquero desde el borde seco antes de pisar las plataformas.";
            if (!H(Freed)) return "Rompe las tres órdenes del muelle. Esquiva el tirón, toma el peldaño y toca el nudo con la campanilla.";
            if (!H(Key)) return "Habla con el Barquero libre y acepta la llave del último camino.";
            if (!H(Ascended)) return "Sujeta el agarre junto al embarcadero para subir. Soltarlo a mitad te devuelve al muelle.";
            if (!H(Plaque)) return "Lee la placa de la llave desde el alto del embarcadero.";
            if (!H(Letter)) return "Abre la cara posterior del registro de evacuación: lleva una nota firmada por Nara.";
            return H(ToMountains) ? "Toma el camino de las Cumbres en lo alto de la escalera del risco." : "Coteja la nota de Nara con la placa de ruta sellada en el refugio.";
        }
    }

    // Un propietario por grupo de barandas. Dos recorridos que compartan el grupo
    // conservan cada uno sus aperturas hasta liberar la última referencia.
    internal sealed class PontoonRailOpenings : MonoBehaviour
    {
        readonly Dictionary<FloodedVillage, List<Bounds>> openings = new();
        readonly List<BoxCollider> originals = new(), pieces = new();

        public void Acquire(FloodedVillage village, List<Bounds> floors)
        {
            openings[village] = floors;
            Rebuild();
        }

        public void Release(FloodedVillage village)
        {
            if (openings.Remove(village)) Rebuild();
        }

        void Rebuild()
        {
            foreach (var piece in pieces)
                if (piece) { piece.enabled = false; Destroy(piece); }
            pieces.Clear();
            foreach (var rail in originals) if (rail) rail.enabled = true;
            originals.Clear();
            if (openings.Count == 0) return;
            foreach (var rail in GetComponentsInChildren<BoxCollider>())
            {
                if (!rail.enabled || rail.isTrigger || rail.name != "Baranda" ||
                    rail.transform.parent != transform || rail.center != Vector3.zero) continue;
                var cuts = new List<Vector2>();
                float length = rail.size.z;
                Vector3 axis = rail.transform.forward;
                Vector3 start = rail.transform.position - axis * (length * .5f);
                foreach (var floors in openings.Values)
                foreach (var floor in floors)
                {
                    if (rail.bounds.min.y > floor.max.y || rail.bounds.max.y < floor.min.y) continue;
                    var inside = floor;
                    inside.Expand(new Vector3(-rail.size.x, 0, -rail.size.x));
                    Vector3 a = new Vector3(start.x, inside.center.y, start.z);
                    Vector3 b = a + axis * length;
                    float enter = 0, back = 0;
                    if ((!inside.Contains(a) && !inside.IntersectRay(new Ray(a, axis), out enter)) ||
                        (!inside.Contains(b) && !inside.IntersectRay(new Ray(b, -axis), out back))) continue;
                    float lo = Mathf.Max(0, enter), hi = Mathf.Min(length, length - Mathf.Max(0, back));
                    if (hi > lo) cuts.Add(new Vector2(lo, hi));
                }
                if (cuts.Count == 0) continue;
                cuts.Sort((a,b) => a.x.CompareTo(b.x));
                originals.Add(rail);
                float cursor = 0;
                void Keep(float end)
                {
                    if (end <= cursor) return;
                    var piece = rail.gameObject.AddComponent<BoxCollider>();
                    piece.center = Vector3.forward * ((cursor + end - length) * .5f);
                    piece.size = new Vector3(rail.size.x, rail.size.y, end - cursor);
                    pieces.Add(piece);
                }
                foreach (var cut in cuts) { Keep(cut.x); cursor = Mathf.Max(cursor, cut.y); }
                Keep(length);
                rail.enabled = false;
            }
        }
    }
}
