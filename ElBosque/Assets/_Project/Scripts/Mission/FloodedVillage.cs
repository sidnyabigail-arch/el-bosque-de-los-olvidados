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
        Renderer[][] tableSurfaces;
        MaterialPropertyBlock tableTint;
        Color[][][] tableColors;
        Coroutine dateTurn;
        static readonly int BaseTint = Shader.PropertyToID("_BaseColor");
        public bool InCampaign => H(Entered);
        Vector3[] rests;
        public float AlarmTime => beat;
        public bool CaseActive => currentOrder >= 0;
        bool Armed => H(BeforeBoat) && !H(Freed);
        public bool LowWater => H(Low);
        public int DateIndex => (int)GameState.GetValue("sumergida/reloj", 0);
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
                records[i].SetActive(i == DateIndex);
            }
            input = cat.GetComponent<PlayerInputReader>();
            combat = cat.GetComponent<CatCombat>();
            health = cat.GetComponent<Health>();
            lines = new Renderer[bonds.Length];
            for (int i = 0; i < lines.Length; i++) lines[i] = bonds[i].GetComponentInChildren<Renderer>();
            rests = new Vector3[platforms.Length];
            for (int i = 0; i < platforms.Length; i++) rests[i] = platforms[i].localPosition;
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
            dialHand.localRotation = Quaternion.Euler(0,0,-120f * DateIndex);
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

        public void TurnDial()
        {
            if (dateTurn != null) return;
            int from = DateIndex;
            int to = (from + 1) % Dates.Length;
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
            if (!H(Date(0)) || !H(Date(1)) || !H(Date(2)) || !H(Register)) return;
            Mark(Proof,"Las tres habitaciones corresponden a las fechas anotadas en el refugio.");
            Notebook.Record(retention,"Reloj de las tres fechas y registro de evacuación del refugio");
            if(clockVoices) runner.Begin(clockVoices,"Registro del relojero");
        }

        public void ReadyBoat()
        {
            Mark(BeforeBoat,"La cuerda se tensa antes del tirón. Esquiva, sube al peldaño y toca la campanilla junto al nudo abierto.");
            saves.RequestSave("Antes del Barquero · borde seco del embarcadero");
            beat=0f;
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
            float move = Mathf.Sin(Mathf.InverseLerp(2.5f,3.55f,beat)*Mathf.PI) * (reduced ? .035f : .19f);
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
            saves.RequestSave("Rumbo a las Cumbres del Eco");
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

        public string Goal()
        {
            if (!H(MapOld)||!H(MapNow)) return "Abre los dos planos en el embarcadero. Fíjate en qué se apoya la pasarela de hoy.";
            if (!H(MapMatched)) return H(Tested) || LowWater
                ? "Vuelve a los dos planos del muelle. ¿Qué estructura coincide con la marca de cal y los puntales?"
                : "Desde la pasarela alta, llega al torno y comprueba dónde deja el agua su marca de cal.";
            if (!H(Part)) return "Desde la pasarela alta llega a la compuerta. Baja el agua del recinto y recoge la pieza por su escalera.";
            if (!H(Pump)) return "Sigue la senda del oeste hasta el huerto. Repara la bomba del manantial.";
            if (!H(Refuge)) return "Entrega la pieza de ancla al refugio, sobre las escaleras del huerto.";
            if (!H(Register)) return "Lee el registro de evacuación que conservan en el refugio.";
            if (!H(Front)||!H(Side)) return "Abre los dos accesos de la casa del relojero, por la terraza de madera y el costado.";
            if (!H(Date(0))||!H(Date(1))||!H(Date(2))) return "En el piso del reloj, gira el selector y examina las tres fechas que anotó el refugio.";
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
}
