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
        const string Verified = "cumbres.nara.plano_cotejado";
        [SerializeField] Transform[] villageSupports;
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
        [SerializeField] DialogueAsset greeting, reunion, supporting, galleryStory, crossingStory, galleryQuestions;
        [SerializeField] Transform galleryCorner;
        bool movingToShelter, heardInGallery, awaitingReunion;
        string pendingCheckpoint;
        float stillTime;
        Vector3 lastCatPosition;
        [SerializeField] AnimationClip setTable;
        [SerializeField] Transform cup, upperArm, forearm, hand;
        Transform cupParent;
        Vector3 handleOffset;
        Vector3[] tabletRests;
        Vector3 cupRest, approachAisle;
        bool leavingChair, onChair;
        float gestureTime = -1;
        Vector3 closed;
        int carried;
        bool crossing;
        NpcAnimator animator;
        Transform destination;
        void Awake()
        {
            // También se aplica a la escena serializada antes de ampliar la galería.
            var galeria = transform.Find("Galería").GetComponent<CameraZone>();
            galeria.transform.localPosition = new Vector3(8f, 1.37f, 0f);
            galeria.ConfigurarGaleriaDelPacto();
            transform.Find("Vestíbulo").GetComponent<CameraZone>().GaleriaContigua = galeria;
            transform.Find("Mirador").GetComponent<CameraZone>().GaleriaContigua = galeria;
        }

        void Start()
        {
            HogarDeNara.Montar(transform, cup, InteriorKit.Load(transform, "CasaNaraInvierno_v1"));
            GaleriaDelPacto.Montar(transform, gate, villageSupports, InteriorKit.Load(transform, "GaleriaPacto_v1"));
            var techo = InteriorKit.Load(transform, "TechoNara_v1");
            if (techo) techo.Place("TechoArtesonadoDeNara", transform, Vector3.zero);

            animator = nara.GetComponentInChildren<NpcAnimator>(true);
            tabletRests = new Vector3[tablets.Length];
            // El latón del modelo mira a +Z. En el banco y en el retablo la sala queda hacia −Z.
            for (int i = 0; i < tablets.Length; i++)
            {
                tablets[i].localRotation = Quaternion.Euler(0f, 180f, 0f);
                tabletRests[i] = tablets[i].position;
            }
            // En la galería los engastes de los testimonios están en la pared opuesta.
            foreach (var marca in socketMarks) marca.transform.localRotation = Quaternion.identity;
            closed = gate.localPosition;
            cupParent = cup.parent;
            // El asa sobresale por el lado que marca el centro del mesh importado.
            var cupMesh = cup.GetComponent<MeshFilter>().sharedMesh;
            handleOffset = cup.TransformVector(new Vector3(Mathf.Sign(cupMesh.bounds.center.x)*.105f,.068f,0));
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
            // Mesa y mano siguen el mismo arco. La taza conserva su escala y no hereda
            // las correcciones de los huesos del Animator en los fotogramas intermedios.
            cup.position = place;
            if (gestureTime < release+.32f)
            {
                float reach = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.22f, grip, gestureTime));
                reach *= 1f-Mathf.SmoothStep(0,1,Mathf.InverseLerp(release,release+.32f,gestureTime));
                ReachForHandle(Vector3.Lerp(hand.position, place + handleOffset, reach));
            }
            if (gestureTime >= setTable.length)
            {
                cup.localPosition = cupRest + Vector3.right * .18f;
                gestureTime = -1;
                ResumeNaraAnimator();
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
            AimAt(upperArm, forearm, elbow);
            AimAt(forearm, hand, shoulder + axis * distance);
        }
        static void AimAt(Transform bone, Transform child, Vector3 target)
        {
            // El FBX refleja un eje del esqueleto. Una rotación en el espacio local
            // del padre conserva esa reflexión al orientar el hueso.
            Vector3 origin = bone.localPosition;
            Vector3 actual = bone.parent.InverseTransformPoint(child.position) - origin;
            Vector3 desired = bone.parent.InverseTransformPoint(target) - origin;
            bone.localRotation = Quaternion.FromToRotation(actual, desired) * bone.localRotation;
        }
        static bool Has(string id) => GameState.HasFlag(id);
        static string Tablet(int i) => "cumbres.nara.tablilla." + i;
        static string Socket(int i) => "sendero.testimonio_instalado." + i;
        static bool All(string prefix) => Has(prefix+"0") && Has(prefix+"1") && Has(prefix+"2");
        void Update()
        {
            if (Time.deltaTime<=0) return;
            if (Has(Open) && villageSupports != null && outside &&
                (cat.transform.position-outside.position).sqrMagnitude < 64f)
            {
                float strain = Mathf.InverseLerp(11f,16f,transform.InverseTransformPoint(cat.transform.position).x);
                for(int i=0;i<villageSupports.Length;i++)
                    villageSupports[i].localRotation = Quaternion.Euler(0,0,strain*13f*Mathf.Sin(Time.time*2.7f+i*.6f));
            }
            var wanted = closed + (Has(Open) ? Vector3.up*2.7f : Vector3.zero);
            gate.localPosition=Vector3.MoveTowards(gate.localPosition,wanted,1.8f*Time.deltaTime);
            if (awaitingReunion && !dialogue.IsRunning && !framing.IsPlaying)
            {
                awaitingReunion=false; gestureTime=0;
                // El clip y la cinemática controlan la postura hasta que suelta la taza.
                if(animator && animator.Animator) { animator.enabled=false; animator.Animator.enabled=false; }
                var film=Cutscene.CreateManual(gameObject,"cumbres.corto.taza_de_nara",cat);
                film.Steps.Add(new CutsceneStep {
                    kind=CutsceneStepKind.Shot, frame=CutsceneFrame.Follow, target=chair,
                    from=transform.TransformVector(new Vector3(-1.00f,1.12f,-1.55f)),
                    lookAt=transform.TransformVector(new Vector3(.02f,.49f,-.23f)),fieldOfView=40f,stillWhenReduced=true
                });
                film.Steps.Add(new CutsceneStep {kind=CutsceneStepKind.ReturnToGame,start=1.78f,seconds=.4f});
                film.Play();
                onChair=true;
                approachAisle=transform.TransformPoint(new Vector3(-2.54f,0,-.5f));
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
            Vector3 goal=onChair ? transform.TransformPoint(new Vector3(-2.34f,0,1.55f)) :
                                    leavingChair ? approachAisle : destination.position;
            if(onChair && Vector3.Distance(nara.position,goal)<.03f) onChair=false;
            if(leavingChair && Vector3.Distance(nara.position,approachAisle)<.03f) leavingChair=false;
            bool moving = Vector3.Distance(nara.position,goal)>.025f;
            animator?.SetMoving(moving);
            if(moving)
            {
                Vector3 way = goal-nara.position;
                nara.rotation = Quaternion.RotateTowards(nara.rotation,Quaternion.LookRotation(Vector3.ProjectOnPlane(way,Vector3.up)),130*Time.deltaTime);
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
            else if(!Has(Verified) && !Has(Support)) question="¿Coincide el plano con el cuaderno exterior y los dos testimonios? Toca la campanilla junto al soporte portátil.";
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
                case TowerAction.SupportMap: return "Leer el plano de los apoyos de Valdara";
                case TowerAction.FamilyPhoto: return "Comparar las dos fotografías de Alma";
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
                case TowerAction.SupportMap:
                    const string links="Desde la torre salen tres líneas hacia Valdara. El oeste, el noreste y el sureste de la plaza dependen de Nara mientras siga en la frontera.";
                    Notebook.NotePlace("Los apoyos de Valdara",links); Messages.Show(links); return;
                case TowerAction.FamilyPhoto:
                    var photo=database.FindEvidence("foto_alma_nara");
                    if(!Notebook.Has(photo)) { Messages.Show("En la pared aparece una familia delante de la torre. Me falta la fotografía de la carta para cotejarla."); return; }
                    GameState.SetFlag(Photo); Notebook.NotePlace("Las fotografías de Nara","La torre de la carta aparece detrás de Alma a distintas edades.");
                    RefreshObjective(); Messages.Show("En la foto del sobre, Alma es pequeña y lleva a Nara de la mano. En la otra ya alcanza la marca alta del marco."); return;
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
                    if(All("cumbres.nara.tablilla.")) Messages.Show("Nara: «Recuerdo a Alma midiendo su altura en la puerta. Ya no recuerdo si aquel día vino a despedirse. ¿Guardará mi carta alguna pista?»");
                    break;
                case TowerAction.Lantern:
                    if(!Has(Support))
                    {
                        if(!Has(Verified)) { Messages.Show("Abre el cuaderno por la carta y el croquis de casa. Toca la campanilla junto al plano de Nara."); return; }
                        GameState.SetFlag(Support);GameState.SetFlag(Farewell);
                        Notebook.Record(farewell,"Placa sellada de Nara, cotejada en la torre con los dos testimonios y la firma de la campanilla");
                        destination=galleryCorner;movingToShelter=true;
                        pendingCheckpoint="El soporte portátil de Nara";Talk(supporting);
                    }
                    else Messages.Show("El soporte lleva los sellos de Memoria, Cambio y Despedida.");
                    break;
                case TowerAction.Gallery:
                    if(!heardInGallery) TellGalleryStory(); else Talk(galleryQuestions); return;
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
                    Save("Al otro lado del sendero");Messages.Show("Los apoyos de Valdara oscilan al alejarnos del umbral. Nara sigue al otro lado, junto al paso abierto."); return;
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
        public void CompareSources()
        {
            if(Has(Support) || Has(Verified) || !All("cumbres.nara.tablilla.")) return;
            foreach(string id in new[]{"carta_nara","croquis_casa_alma","testimonio_memoria","testimonio_cambio"})
                if(!Notebook.Has(database.FindEvidence(id))) { Messages.Show("Para cotejar el plano hacen falta la carta, el croquis de casa y los testimonios de Memoria y Cambio."); return; }
            GameState.SetFlag(Verified);
            Notebook.NotePlace("Las firmas del plano","Reconocí la letra de la carta. El croquis conserva dónde deja Alma su taza en casa, pero no fecha su despedida. Memoria conserva la firma original y Cambio confirma que cada familia podía decidir.");
            RefreshObjective();
            Messages.Show("Los dos testimonios responden al trazo original. La orden que lo cubre queda muda.");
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
        void ResumeNaraAnimator()
        {
            if(animator && animator.Animator) { animator.Animator.enabled=true; animator.enabled=true; }
        }
        void OnDisable()
        {
            if(crossing) { if(director) director.OverlayFade=0; if(cat) cat.Unlock(this); crossing=false; }
            if(gestureTime>=0 && cup)
            {
                cup.localPosition=cupRest+Vector3.right*.18f;
                gestureTime=-1;
                ResumeNaraAnimator();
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
