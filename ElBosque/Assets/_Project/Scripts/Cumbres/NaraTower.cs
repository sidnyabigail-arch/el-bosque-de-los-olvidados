using System.Collections;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Dialogue;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Regiones.Cumbres
{
    // La puerta del oficio, la llave física del Barquero y la decisión posterior de Valdara son tres hitos diferentes.
    public sealed class NaraTower : MonoBehaviour
    {
        public const string Farewell = "testimonio_despedida", Support = "cumbres.nara.soporte_portatil";
        public const string Open = "sendero.conexion_exterior", Returned = "sendero.probado_ida_y_vuelta";
        const string Provisions = "cumbres.nara.despensa", Photo = "cumbres.nara.retrato", Met = "cumbres.nara.dos_tazas";
        const string Greeted = "cumbres.nara.saludo", GalleryStory = "cumbres.nara.historia_de_alma";
        const string Key = "sendero.llave_instalada", Seen = "sendero.mirador_exterior", Carried = "cumbres.nara.tablilla_en_mano";
        static readonly string[] Symbols = { "ondas", "espiral", "doble arco" };
        static readonly string[] Subjects = { "La campanera dejaba pasar el testimonio de cada familia.", "Una orden posterior hizo repetir una sola versión.", "Al liberar el paso, cada viajero podía elegir adónde ir." };
        static readonly string[] Recesses = { "Oficio original", "Orden modificada", "Derecho de partida" };
        static readonly string[] Signatures = { "testimonio_memoria", "testimonio_cambio", Farewell };
        static readonly string[] Principles = { "Memoria", "Cambio", "Despedida" };
        [SerializeField] CatMotor cat;
        [SerializeField] CameraDirector director;
        [SerializeField] SaveSystem saves;
        [SerializeField] GameDatabase database;
        [SerializeField] Transform threshold, indoorLanding, nara, chair, workbench, innerSide, outside, gate, companionShelter;
        [SerializeField] Transform[] tablets, footprints;
        [SerializeField] GameObject photoOnTable, bellOnTable, installedKey;
        [SerializeField] GameObject[] socketMarks;
        [SerializeField] EvidenceDefinition farewell;
        [SerializeField] DialogueRunner dialogue;
        [SerializeField] Cutscene framing;
        [SerializeField] DialogueAsset greeting, reunion, supporting, galleryStory, crossingStory;
        [SerializeField] Transform galleryCorner;
        bool movingToShelter, heardInGallery, awaitingReunion;
        string pendingCheckpoint;
        float stillTime;
        Vector3 lastCatPosition;
        [SerializeField] AnimationClip setTable;
        [SerializeField] Transform cup, upperArm, forearm, hand;
        Transform cupParent;
        Quaternion cupOrientation;
        bool grasped;
        Vector3[] tabletRests;
        Vector3 cupRest, approachAisle;
        bool leavingChair;
        float gestureTime = -1;
        Vector3 closed;
        int carried;
        bool crossing;
        NpcAnimator animator;
        Transform destination;
        void Start()
        {
            animator = nara.GetComponentInChildren<NpcAnimator>(true);
            tabletRests = new Vector3[tablets.Length];
            for (int i=0;i<tablets.Length;i++) tabletRests[i]=tablets[i].position;
            closed = gate.localPosition;
            cupParent = cup.parent;
            cupOrientation = cup.localRotation;
            cupRest = cup.localPosition;
            if (Has(Met)) cup.localPosition += Vector3.right * .18f;
            carried = Mathf.Clamp(Mathf.RoundToInt(GameState.GetValue(Carried,-1)), -1, 2);
            RefreshProps();
            gate.localPosition = closed + (Has(Open) ? Vector3.up * 2.7f : Vector3.zero);
            destination = Has(Support) ? companionShelter : Has(Met) ? workbench : chair;
            nara.position = destination.position;
            heardInGallery=Has(GalleryStory);
            lastCatPosition=cat.transform.position;
            RefreshObjective();
        }
        void LateUpdate()
        {
            if(gestureTime<0 || !setTable || Time.deltaTime<=0) return;
            gestureTime = Mathf.Min(setTable.length, gestureTime+Time.deltaTime);
            setTable.SampleAnimation(nara.gameObject,gestureTime);
            const float grip = .68f, release = 1.16f;
            float pass = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(grip, release, gestureTime));
            Vector3 place = cupParent.TransformPoint(cupRest + Vector3.right * (.18f * pass)
                                                   + Vector3.up * (.045f * Mathf.Sin(pass * Mathf.PI)));
            Vector3 handle = place + cupParent.TransformVector(new Vector3(.08f, .06f, 0));
            if (gestureTime <= release || grasped)
            {
                float reach = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.22f, grip, gestureTime));
                ReachForHandle(Vector3.Lerp(hand.position, handle, reach));
            }
            if (!grasped && gestureTime >= grip && gestureTime < release)
            {
                cup.SetParent(hand, true);
                grasped = true;
            }
            if (grasped)
            {
                cup.rotation = cupParent.rotation * cupOrientation;
                cup.position = hand.position - cupParent.TransformVector(new Vector3(.08f, .06f, 0));
                if (gestureTime >= release)
                {
                    cup.SetParent(cupParent, true);
                    cup.SetLocalPositionAndRotation(cupRest + Vector3.right * .18f, cupOrientation);
                    grasped = false;
                }
            }
            if (gestureTime >= setTable.length)
            {
                cup.localPosition = cupRest + Vector3.right * .18f;
                gestureTime = -1;
            }
        }
        void ReachForHandle(Vector3 target)
        {
            // Conserva el plano del codo del clip y las longitudes originales del rig.
            Vector3 shoulder = upperArm.position;
            Vector3 reach = target - shoulder;
            float armLength = Vector3.Distance(shoulder, forearm.position);
            float wristLength = Vector3.Distance(forearm.position, hand.position);
            if (reach.sqrMagnitude < .000001f || armLength < .001f || wristLength < .001f) return;
            Vector3 axis = reach.normalized;
            float distance = Mathf.Clamp(reach.magnitude, Mathf.Abs(armLength - wristLength) + .0001f,
                                         armLength + wristLength - .0001f);
            float along = (distance * distance + armLength * armLength - wristLength * wristLength) / (2 * distance);
            Vector3 elbowPlane = Vector3.ProjectOnPlane(forearm.position - shoulder, axis);
            if (elbowPlane.sqrMagnitude < .000001f)
                elbowPlane = Vector3.ProjectOnPlane(-nara.right + Vector3.down, axis);
            Vector3 elbow = shoulder + axis * along + elbowPlane.normalized *
                            Mathf.Sqrt(Mathf.Max(0, armLength * armLength - along * along));
            upperArm.rotation = Quaternion.FromToRotation(forearm.position - shoulder, elbow - shoulder) * upperArm.rotation;
            forearm.rotation = Quaternion.FromToRotation(hand.position - forearm.position,
                                                         shoulder + axis * distance - forearm.position) * forearm.rotation;
        }
        static bool Has(string id) => GameState.HasFlag(id);
        static string Tablet(int i) => "cumbres.nara.tablilla." + i;
        static string Socket(int i) => "sendero.testimonio_instalado." + i;
        static bool All(string prefix) => Has(prefix+"0") && Has(prefix+"1") && Has(prefix+"2");
        void Update()
        {
            if (Time.deltaTime<=0) return;
            var wanted = closed + (Has(Open) ? Vector3.up*2.7f : Vector3.zero);
            gate.localPosition=Vector3.MoveTowards(gate.localPosition,wanted,1.8f*Time.deltaTime);
            if (awaitingReunion && !dialogue.IsRunning && !framing.IsPlaying)
            {
                awaitingReunion=false; gestureTime=0;
                approachAisle=chair.TransformPoint(new Vector3(-.18f,0,-1.86f));
                leavingChair=true; destination=workbench;
            }
            if (!director.IsCameraSafe || director.CinematicActive || director.CombatActive || dialogue.IsRunning) return;
            if (!string.IsNullOrEmpty(pendingCheckpoint))
            {
                saves.RequestSave(pendingCheckpoint); pendingCheckpoint=null;
            }
            if(movingToShelter && Vector3.Distance(nara.position,galleryCorner.position)<.05f) destination=companionShelter;
            if(movingToShelter && Vector3.Distance(nara.position,companionShelter.position)<.05f) movingToShelter=false;
            bool inGallery = transform.InverseTransformPoint(cat.transform.position).x > 4f;
            if (Has(Support) && !heardInGallery && inGallery && Vector3.Distance(cat.transform.position,nara.position)<2.5f)
            {
                bool quiet = Vector3.Distance(cat.transform.position,lastCatPosition)<.008f;
                stillTime=quiet ? stillTime+Time.deltaTime : 0;
                if(stillTime>=2f) TellGalleryStory();
            }
            lastCatPosition=cat.transform.position;
            if(movingToShelter && Vector3.Distance(nara.position,cat.transform.position)>3.0f)
            { animator?.SetMoving(false); return; }
            if(gestureTime>=0) return;
            Vector3 goal=leavingChair ? approachAisle : destination.position;
            if(leavingChair && Vector3.Distance(nara.position,goal)<.03f) leavingChair=false;
            bool moving = Vector3.Distance(nara.position,goal)>.025f;
            animator?.SetMoving(moving);
            if(moving)
            {
                Vector3 way = goal-nara.position;
                nara.rotation = Quaternion.RotateTowards(nara.rotation,Quaternion.LookRotation(way),130*Time.deltaTime);
                nara.position = Vector3.MoveTowards(nara.position,goal,.92f*Time.deltaTime);
            }
        }
        public void RefreshObjective()
        {
            string question;
            if(!Has(CumbresRecorrido.Puerta)) question="¿Qué enseñan las campanas sobre el camino a la torre?";
            else if(!Has(Photo)||!Has(Provisions)) question="¿Quién cuida todavía este taller?";
            else if(!Has(Greeted)) question="¿Es ella la campanera de la foto?";
            else if(!Has(Met)) question="¿Qué objetos del viaje reconocerá Nara?";
            else if(!All("cumbres.nara.tablilla.")) question="¿Qué cambió en el oficio de la campanera?";
            else if(!Has(Support)) question="¿Cómo puede Nara separarse de la torre?";
            else if(!Has(Open)) question="¿Qué necesita el paso para sostenerse desde los dos lados?";
            else if(!Has(Seen)) question="¿Hasta dónde llega el sendero que acabamos de abrir?";
            else if(!Has(Returned)) question="¿Sigue abierto el paso de vuelta junto a Nara?";
            else question="¿Qué querrán confiarme los vecinos antes de mi partida?";
            Notebook.SetObjective(question);
        }
        void Talk(DialogueAsset words)
        {
            dialogue.Begin(words,"Nara");
            var shot=DialogueStage.Settings.Default;
            shot.turnToCat=false;
            framing.Stage(nara,shot);
        }
        void TellGalleryStory()
        {
            heardInGallery=true;GameState.SetFlag(GalleryStory);
            Talk(galleryStory);
            Notebook.NotePlace("Las tazas de Alma","Alma escondía una taza por el taller para retrasar la hora de dormir.");
        }
        public string Verb(TowerAction a,int i)
        {
            switch(a)
            {
                case TowerAction.Enter: return "Entrar en el taller de la torre";
                case TowerAction.Exit: return "Volver al pórtico";
                case TowerAction.Pantry: return "Examinar la despensa y el huerto";
                case TowerAction.FamilyPhoto: return "Comparar el retrato de Alma";
                case TowerAction.Table: return Has(Met) ? "Recordar la mesa de Alma" :
                    Has(Greeted) ? "Poner la campanilla y la foto en la mesa" : "Sentarse con Nara";
                case TowerAction.Plaque: return "Tomar la tablilla de " + Symbols[i];
                case TowerAction.Slot: return "Examinar la inscripción «"+Recesses[i]+"»";
                case TowerAction.Lantern: return Has(Support) ? "Examinar el soporte portátil" : "Ajustar el soporte portátil";
                case TowerAction.Gallery: return "Hablar con Nara en el umbral";
                case TowerAction.Key: return Has(Key) ? "Examinar la llave instalada" : "Probar la llave del Barquero";
                case TowerAction.Socket: return "Colocar el testimonio de "+Principles[i];
                case TowerAction.Bell: return "Escuchar la respuesta del umbral";
                case TowerAction.Lookout: return "Mirar el bosque desde fuera";
                default: return "Volver junto a Nara";
            }
        }
        public Availability AvailabilityOf(TowerAction a,int i,out string reason)
        {
            reason=null;
            if(crossing || !director.CanInspect) return Availability.Hidden;
            if (a==TowerAction.Enter && !Has(CumbresRecorrido.Puerta)) reason="El pórtico espera la firma del oficio.";
            if (a==TowerAction.Table && (!Has(Provisions)||!Has(Photo))) reason=!Has(Provisions) && !Has(Photo) ? "La despensa tiene huellas recientes. En la pared hay un retrato familiar." :
                    !Has(Provisions) ? "Hay tierra húmeda y conservas en el rincón del huerto." : "Una fotografía cuelga en la pared junto a la despensa.";
            if ((a==TowerAction.Slot || a==TowerAction.Plaque) && !Has(Met)) return Availability.Hidden;
            if ((a==TowerAction.Slot || a==TowerAction.Plaque) && Has(Tablet(i))) return Availability.Hidden;
            if (a==TowerAction.Lantern && (!Has("testimonio_memoria")||!Has("testimonio_cambio"))) reason="El detector no encuentra aún las marcas de Cambio y Memoria.";
            if (a==TowerAction.Lantern && !All("cumbres.nara.tablilla.")) reason="El plano de las conexiones tiene tres huecos.";
            if ((a==TowerAction.Gallery || a==TowerAction.Key) && !Has(Support)) reason="La campanera sostiene todavía el apoyo de la torre.";
            if (a==TowerAction.Key && !Has("sumergida_llave_del_camino")) reason="La cerradura tiene la misma marca que la placa del Barquero.";
            if (a==TowerAction.Socket && (!Has(Key)||!Has(Signatures[i]))) reason="El receptáculo necesita la llave instalada y el testimonio sellado.";
            if ((a==TowerAction.Lookout || a==TowerAction.Return) && !Has(Open)) return Availability.Hidden;
            return reason==null ? Availability.Ready : Availability.Blocked;
        }
        public void Use(TowerAction a,int i)
        {
            switch(a)
            {
                case TowerAction.Enter: StartCoroutine(Cross(indoorLanding)); return;
                case TowerAction.Exit: StartCoroutine(Cross(threshold)); return;
                case TowerAction.Pantry:
                    GameState.SetFlag(Provisions);
                    Notebook.NotePlace("Huerto de la torre","Hay tierra removida, un cazo húmedo y un registro reciente de conservas. Alguien vive aquí.");
                    RefreshObjective(); Messages.Show("La tierra sigue húmeda. En la lista de provisiones hay entradas de esta semana."); return;
                case TowerAction.FamilyPhoto:
                    var photo=database.FindEvidence("foto_alma_nara");
                    if(!Notebook.Has(photo)) { Messages.Show("En la pared aparece una familia delante de la torre. Me falta la fotografía de la carta para cotejarla."); return; }
                    GameState.SetFlag(Photo); Notebook.NotePlace("Las fotografías de Nara","La torre de la carta aparece detrás de Alma a distintas edades.");
                    RefreshObjective(); Messages.Show("Es la misma torre y la misma campanera que en la foto del sobre."); return;
                case TowerAction.Table:
                    if(!Has(Greeted))
                    {
                        GameState.SetFlag(Greeted); pendingCheckpoint="El saludo de Nara"; Talk(greeting);
                    }
                    else if(!Has(Met))
                    {
                        GameState.SetFlag(Met);awaitingReunion=true;pendingCheckpoint="La mesa de Nara";
                        Notebook.NotePlace("Las dos tazas","Coloqué mi campanilla y la foto de la carta sobre la mesa. Nara preguntó por su hija y le conté que Alma está viva.");
                        Talk(reunion);
                    }
                    else Messages.Show("La foto del sobre y la campanilla siguen entre las dos tazas.");
                    break;
                case TowerAction.Plaque:
                    carried=i; GameState.SetValue(Carried,i); Messages.Show("La tablilla de "+Symbols[i]+" recuerda: «"+Subjects[i]+"»"); break;
                case TowerAction.Slot:
                    if(carried!=i)
                    {
                        Messages.Show(carried<0 ? "El hueco lleva la inscripción «"+Recesses[i]+"». Las tablillas están al alcance de la mesa." :
                            "Ese relato no corresponde a «"+Recesses[i]+"». La tablilla conserva su relieve de "+Symbols[carried]+".");
                        return;
                    }
                    GameState.SetFlag(Tablet(i));carried=-1;GameState.SetValue(Carried,-1);
                    GameAudio.PlayAt(SoundKeys.DialClick,footprints[i].position);
                    Notebook.NotePlace(Recesses[i],Subjects[i]);
                    if(All("cumbres.nara.tablilla.")) Messages.Show("Nara: «Esos apoyos siguen dependiendo de mí. Podemos trasladar el punto de apoyo a esta pieza».");
                    break;
                case TowerAction.Lantern:
                    if(!Has(Support))
                    {
                        GameState.SetFlag(Support);GameState.SetFlag(Farewell);
                        Notebook.Record(farewell,"Placa sellada de Nara, cotejada en la torre con los dos testimonios y la firma de la campanilla");
                        destination=galleryCorner;movingToShelter=true;
                        pendingCheckpoint="El soporte portátil de Nara";Talk(supporting);
                    }
                    else Messages.Show("El soporte lleva los sellos de Memoria, Cambio y Despedida.");
                    break;
                case TowerAction.Gallery:
                    TellGalleryStory(); return;
                case TowerAction.Key:
                    GameState.SetFlag(Key); Save("La llave en el umbral");
                    Messages.Show("La llave encaja y permanece en la cerradura. A un lado aparecen tres receptáculos."); break;
                case TowerAction.Socket:
                    GameState.SetFlag(Socket(i));GameAudio.PlayAt(SoundKeys.DialClick,innerSide.position);
                    Messages.Show("El soporte responde a "+Principles[i]+".");break;
                case TowerAction.Bell: Messages.Show("El bronce responde al sonido, como el pórtico. Toca la campanilla junto al llamador.");return;
                case TowerAction.Lookout:
                    GameState.SetFlag(Seen);RefreshObjective();
                    Notebook.NotePlace("Mirador exterior","Crucé el corredor. Desde fuera veo el cielo y aún distingo la entrada por la que puedo regresar.");
                    Save("Al otro lado del sendero");Messages.Show("Desde aquí se oye el viento de fuera. Al mirar hacia atrás se ve a Nara junto al paso abierto."); return;
                case TowerAction.Return:
                    if(Has(Seen))
                    {
                        GameState.SetFlag(Returned);RefreshObjective();pendingCheckpoint="De vuelta en el umbral";Talk(crossingStory);
                    }
                    return;
            }
            RefreshProps();
            RefreshObjective();
        }
        public void Ring()
        {
            if(!Has(Key)||!All("sendero.testimonio_instalado.")) { Messages.Show("El eco se interrumpe. Bajo el llamador se ven los engastes que siguen vacíos."); return; }
            if(GameState.HasFlag(Open)) { Messages.Show("La campanilla responde desde los dos lados del paso."); return; }
            GameState.SetFlag(Open);RefreshObjective();GameAudio.PlayAt(SoundKeys.GateSlide,gate.position);
            Notebook.NotePlace("Corredor exterior","La llave y las tres placas mantienen este paso abierto en ambos sentidos.");
            Save("El corredor del pacto");Messages.Show("Nara sostiene el umbral. Más allá se ve ya el cielo exterior.");
        }
        void RefreshProps()
        {
            photoOnTable.SetActive(Has(Met));bellOnTable.SetActive(Has(Met));installedKey.SetActive(Has(Key));
            for(int i=0;i<3;i++)
            {
                tablets[i].position=Has(Tablet(i)) ? footprints[i].position : tabletRests[i];
                tablets[i].gameObject.SetActive(carried!=i||Has(Tablet(i)));
                socketMarks[i].SetActive(Has(Socket(i)));
            }
        }
        void OnDisable()
        {
            if(crossing) { if(director) director.OverlayFade=0; if(cat) cat.Unlock(this); crossing=false; }
            if(grasped && cupParent && cup)
            {
                cup.SetParent(cupParent,true);
                cup.SetLocalPositionAndRotation(cupRest+Vector3.right*.18f,cupOrientation);
                grasped=false;
            }
        }
        void Save(string label) => saves.RequestSave(label);
        IEnumerator Cross(Transform landing)
        {
            crossing=true; cat.Lock(this);
            try
            {
                for(float t=0;t<1;t+=Time.unscaledDeltaTime/.22f) { director.OverlayFade=t;yield return null; }
                director.OverlayFade=1; cat.Teleport(landing.position,landing.rotation);
                yield return ElBosque.Interaction.TravelArrival.Settle(cat, director, landing, 2.5f);
                for(float t=0;t<1;t+=Time.unscaledDeltaTime/.22f){director.OverlayFade=1-t;yield return null;}
            }
            finally { director.OverlayFade=0;cat.Unlock(this);crossing=false; }
        }
    }
}
