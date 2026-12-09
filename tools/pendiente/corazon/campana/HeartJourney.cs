using System.Collections;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    public sealed class HeartJourney : MonoBehaviour
    {
        public const string Authority="subbosque_autoridad_distribuida", Departure="corazon_partida_acordada";
        public const string Restored="pacto_restaurado", Valdara="valdara.salida_hacia_corazon", South="corazon.desde_valdara";
        const string Presented="pacto.asamblea_presentada", Freed="pacto.anclas_libres", Prepared="pacto.lista_de_partida";
        const string First="corazon.control_local_roto", House="corazon.casa_contrastada", Last="corazon.orden_detenida";
        const string Window="corazon.ventana_cotejada", Cups="corazon.loza_cotejada", Bell="corazon.campanilla_falsa";
        const string Hinge="epilogo.cierre_reparado", Letter="epilogo.carta_escrita", Sent="epilogo.carta_enviada";
        const string Visited="epilogo.alma_en_la_casa", Shared="epilogo.mesa_compartida", Ended="epilogo.paseo_libre";
        static readonly string[] Marks={"testimonio_memoria","testimonio_cambio","testimonio_despedida"};
        static readonly string[] Names={"Memoria","Cambio","Despedida"};
        static readonly string[] Limits={"Las personas pueden conservar sus nombres.","Los lugares pueden cambiar con quienes los habitan.","Nadie tiene que quedarse para sostener una frontera."};
        [SerializeField] bool inVillage;
        [SerializeField] CatMotor cat;
        [SerializeField] CameraDirector director;
        [SerializeField] SaveSystem saves;
        [SerializeField] GameDatabase database;
        [SerializeField] DialogueRunner dialogue;
        [SerializeField] Cutscene framing;
        [SerializeField] DialogueAsset assembly, beforeDeparture, introduction, renunciation, arrival, future;
        [SerializeField] DialogueAsset[] communities;
        [SerializeField] Transform[] speakers;
        [SerializeField] Transform falseHouse, houseDoor, arenaReturn, alma, almaSeat;
        [SerializeField] EnsayoConservador defence;
        [SerializeField] HeartClearing[] clearings;
        [SerializeField] GameObject[] installedPrinciples;
        [SerializeField] Renderer[] dawnLights;
        bool movingAlma;
        string pendingSave;
        static bool Has(string key)=>GameState.HasFlag(key);
        static string Witness(int i)=>"pacto.comunidad."+i;
        static string Principle(int i)=>"corazon.permiso_devuelto."+i;
        static string Clearing(int i)=>"corazon.claro_seguro."+i;
        bool AllWitnesses=>Has(Witness(0))&&Has(Witness(1))&&Has(Witness(2));
        bool AllPrinciples=>Has(Principle(0))&&Has(Principle(1))&&Has(Principle(2));
        bool InStudy=>Has(First)&&!Has(House);
        void Start()
        {
            if(!inVillage)
            {
                if(InStudy && Vector3.Distance(cat.transform.position,houseDoor.position)>16f) MoveTo(houseDoor);
                if(defence && (RestoredGame || InStudy || Has(Last))) defence.gameObject.SetActive(false);
            }
            else if(alma && Has(Visited)) alma.position=almaSeat.position;
            Display();
        }
        bool RestoredGame=>Has(Restored);
        void Update()
        {
            if(!string.IsNullOrEmpty(pendingSave) && !dialogue.IsRunning && !director.CinematicActive && !director.CombatActive && !cat.IsLocked)
            { saves.RequestSave(pendingSave);pendingSave=null; }
            if(movingAlma && !dialogue.IsRunning && Time.deltaTime>0)
            {
                var npc=alma.GetComponent<NpcAnimator>();
                Vector3 path=almaSeat.position-alma.position;
                bool moves=path.sqrMagnitude>.012f;
                npc?.SetMoving(moves);
                if(moves && Vector3.Distance(alma.position,cat.transform.position)<3.3f)
                {
                    alma.rotation=Quaternion.RotateTowards(alma.rotation,Quaternion.LookRotation(path),130*Time.deltaTime);
                    alma.position=Vector3.MoveTowards(alma.position,almaSeat.position,.88f*Time.deltaTime);
                }
                if(!moves) movingAlma=false;
            }
            if(inVillage || !defence || !defence.isActiveAndEnabled) return;
            if(!Has(First) && defence.Estado==EnsayoConservador.Fase.Defensa && defence.Restaurados>=3)
            {
                defence.Salir();defence.gameObject.SetActive(false);GameState.SetFlag(First);
                MoveTo(houseDoor);Save("La casa que ofrece el archivo");Display();
            }
            if(Has(House) && !Has(Last) && defence.Estado==EnsayoConservador.Fase.Cedido)
            {
                defence.Salir();GameState.SetFlag(Last);Speak(renunciation,0);Save("El Conservador deja de resistir");Display();
            }
        }
        void MoveTo(Transform t) {cat.Teleport(t.position,t.rotation); Physics.SyncTransforms();}
        void Speak(DialogueAsset words,int speaker)
        {
            if(!words || dialogue.IsRunning)return;
            dialogue.Begin(words,speaker==1?"Alma":"Nara");
            if(framing && speakers.Length>speaker && speakers[speaker] && Vector3.Distance(cat.transform.position,speakers[speaker].position)<5)
                framing.Stage(speakers[speaker],DialogueStage.Settings.Default);
        }
        void Save(string label) {pendingSave=label;}
        void Display()
        {
            if(!inVillage)
            {
                if(falseHouse)falseHouse.gameObject.SetActive(InStudy);
                for(int i=0;i<installedPrinciples.Length;i++) if(installedPrinciples[i])installedPrinciples[i].SetActive(Has(Principle(i)));
                foreach(var lamp in dawnLights) if(lamp)lamp.enabled=RestoredGame;
                if(Has(Departure)) Notebook.SetObjective(Has(Restored)?"¿A quién le contaré que el camino sigue abierto?":Has(Last)?"¿Qué permiso devuelve cada testimonio al ancla?":
                    Has(House)?"¿Qué soportes dejan el sello sin órdenes?":Has(First)?"¿Es ésta la casa que dibujé antes de partir?":
                    Has(Clearing(0))&&Has(Clearing(1))?"¿Qué sostiene todavía la orden del Conservador?":"¿Quién está pidiendo ayuda en el camino del árbol?");
                return;
            }
            if(alma)alma.gameObject.SetActive(Has(Visited));
            if(Has(Authority)) Notebook.SetObjective(RestoredGame?(Has(Ended)?"Los caminos vuelven a estar abiertos.":Has(Visited)?"¿Qué quiere contarme Alma junto a la mesa?":
                Has(Sent)?"Alguien llama a la casa de Nara.":Has(Hinge)?"¿Cómo llegará mi carta hasta Alma?":"¿Qué quiero reparar en la cabaña de Brumo?"):
                Has(Departure)?"El sendero al Corazón está señalado. Puedo prepararme y regresar.":Has(Freed)?"¿Qué falta preparar antes de la partida?":"¿Qué elige cada comunidad al oír las pruebas?");
        }
        public string Verb(HeartAction action,int i)
        {
            switch(action)
            {
                case HeartAction.Assembly:return "Mostrar las pruebas a la asamblea";
                case HeartAction.Witness:return new[]{"Llevar la placa al soporte de los testigos","Escuchar a quienes tomarán la salida","Consultar el registro del refugio provisional"}[i];
                case HeartAction.Leave:return "Repasar los apoyos con Nara";
                case HeartAction.Depart:return "Confirmar los preparativos del viaje";
                case HeartAction.Refuge:return "Escuchar la respuesta del refugio";
                case HeartAction.Defences:return "Examinar el aviso de las raíces";
                case HeartAction.Encounter:return "Acercarse al conducto del claro";
                case HeartAction.MeetKeeper:return Has(House)?"Acercarse otra vez al sello":"Responder al Conservador";
                case HeartAction.KitchenWindow:return "Cotejar la ventana con el croquis";
                case HeartAction.KitchenCups:return "Comparar las grapas de las dos tazas";
                case HeartAction.FalseBell:return "Escuchar la campanilla de la mesa";
                case HeartAction.Principle:return "Instalar "+Names[i]+" en el sello";
                case HeartAction.LastSeal:return "Escuchar el sello del árbol";
                case HeartAction.Dawn:return "Mirar el sendero al amanecer";
                case HeartAction.Hinge:return "Reparar el cierre de la cabaña";
                case HeartAction.Letter:return "Terminar mi carta para Alma";
                case HeartAction.Messenger:return "Entregar la carta al viajero";
                case HeartAction.Visit:return "Abrir la puerta a Alma";
                case HeartAction.Table:return "Reunirse con Alma y Nara";
                default:return "Acompañar a Alma hasta el sendero";
            }
        }
        public Availability Check(HeartAction action,int i,out string reason)
        {
            reason=null;
            if(!director.CanInspect || dialogue.IsRunning) return Availability.Hidden;
            switch(action)
            {
                case HeartAction.Assembly: if(!Has(Authority)||Has(Presented))return Availability.Hidden;break;
                case HeartAction.Witness: if(!Has(Presented)||Has(Witness(i)))return Availability.Hidden;break;
                case HeartAction.Leave: if(!Has(Presented)||Has(Prepared))return Availability.Hidden;
                    if(!Has(Freed))reason="Falta escuchar a quienes participarán, saldrán o esperarán.";break;
                case HeartAction.Depart: if(!Has(Prepared)||Has(Departure))return Availability.Hidden;break;
                case HeartAction.Refuge: case HeartAction.Defences: case HeartAction.Encounter:
                    if(!Has(Departure)||Has(Clearing(i))||Has(First))return Availability.Hidden;
                    if(action==HeartAction.Encounter && !Has("corazon.aviso."+i))reason="Hay una inscripción junto al alcance de las raíces.";
                    break;
                case HeartAction.MeetKeeper: if(!Has(Departure)||Has(Last)||InStudy)return Availability.Hidden;
                    if(!Has(Clearing(0))||!Has(Clearing(1))) reason="Todavía hay raíces activas en los claros del camino.";break;
                case HeartAction.KitchenCups: case HeartAction.KitchenWindow: case HeartAction.FalseBell:
                    if(!InStudy)return Availability.Hidden;break;
                case HeartAction.Principle: if(!Has(Last)||RestoredGame||Has(Principle(i)))return Availability.Hidden;
                    if(!Has(Marks[i]))reason="Este engaste necesita el testimonio original de "+Names[i]+".";break;
                case HeartAction.LastSeal: if(!Has(Last)||RestoredGame)return Availability.Hidden;break;
                case HeartAction.Dawn: if(!RestoredGame)return Availability.Hidden;break;
                case HeartAction.Hinge:if(!RestoredGame||Has(Hinge))return Availability.Hidden;break;
                case HeartAction.Letter:if(!RestoredGame||Has(Letter))return Availability.Hidden;break;
                case HeartAction.Messenger:if(!RestoredGame||Has(Sent))return Availability.Hidden;
                    if(!Has(Letter))reason="La carta de Alma sigue abierta sobre la mesa.";break;
                case HeartAction.Visit:if(!Has(Sent)||Has(Visited))return Availability.Hidden;break;
                case HeartAction.Table:if(!Has(Visited)||Has(Shared))return Availability.Hidden;
                    if(movingAlma)reason="Alma está entrando. Acompáñala hasta la mesa.";break;
                case HeartAction.Home:if(!Has(Shared)||Has(Ended))return Availability.Hidden;break;
            }
            return reason==null?Availability.Ready:Availability.Blocked;
        }
        public void Use(HeartAction action,int i)
        {
            switch(action)
            {
                case HeartAction.Assembly:
                    GameState.SetFlag(Presented);Speak(assembly,0);Save("Asamblea en la plaza");break;
                case HeartAction.Witness:
                    GameState.SetFlag(Witness(i));Speak(communities[i],0);
                    string[] plans={"Quienes participan aceptan afianzar su lugar al soporte con los testimonios.",
                        "Las familias que quieren salir pueden tomar la ruta exterior y regresar.",
                        "El refugio provisional seguirá recibiendo a quienes todavía no han podido decidir."};
                    Notebook.NotePlace(new[]{"Ancla de la plaza","Camino exterior","Refugio provisional"}[i],plans[i]);
                    if(AllWitnesses){GameState.SetFlag(Freed);Save("Las anclas acompañan a Nara");}
                    break;
                case HeartAction.Leave:
                    GameState.SetFlag(Prepared);Speak(beforeDeparture,0);break;
                case HeartAction.Depart:
                    GameState.SetFlag(Departure);Save("Preparados para el Corazón Blanco");
                    Messages.Show("El camino al árbol sigue abierto. Puedes volver a las misiones desde este mismo sendero.");break;
                case HeartAction.Refuge:
                    GameState.SetFlag("corazon.refugio."+i);
                    Notebook.NotePlace("El refugio del claro "+(i+1),"Al mover el farol de sitio, la familia lo siguió con la mirada y pidió que se lo dejara allí.");
                    Messages.Show("Una voz responde al farol: «Déjalo junto a la puerta. A la niña le da miedo el agua».");
                    clearings[i].LightRefuge();break;
                case HeartAction.Defences:
                    GameState.SetFlag("corazon.aviso."+i);
                    Notebook.NotePlace("Raíces del claro "+(i+1),"El dibujo abierto en el suelo anuncia el siguiente golpe. Al pasar deja el conducto al alcance.");
                    Messages.Show("El arco dibuja un surco. Una de las raíces vuelve a su sitio con el extremo al aire.");break;
                case HeartAction.Encounter:clearings[i].Begin();break;
                case HeartAction.MeetKeeper:
                    if(!Has("corazon.guardian_reconocido")) {GameState.SetFlag("corazon.guardian_reconocido");Speak(introduction,0);break;}
                    defence.gameObject.SetActive(true);
                    if(Has(House)) defence.EnterFinalSeal(); else defence.Entrar();
                    break;
                case HeartAction.KitchenWindow: case HeartAction.KitchenCups:
                    if(!Notebook.Has(database.FindEvidence("croquis_casa_alma")))
                    {Messages.Show("Necesito el croquis de casa que traje en el cuaderno.");break;}
                    bool window=action==HeartAction.KitchenWindow;
                    GameState.SetFlag(window?Window:Cups);
                    string finding=window?"En mi croquis la ventana está a la izquierda del hogar; en esta casa ocupa la pared contraria.":
                        "Las dos tazas tienen la misma grieta y dos grapas. En casa solo había una taza reparada.";
                    Notebook.NotePlace(window?"Ventana de la casa copiada":"Tazas de la casa copiada",finding);Messages.Show(finding);break;
                case HeartAction.FalseBell:
                    GameState.SetFlag(Bell);GameAudio.PlayAt(SoundKeys.DialClick,cat.transform.position);
                    Messages.Show("El metal suena. El sello de la mesa no responde. Puedo contrastarlo con mi campanilla.");break;
                case HeartAction.Principle:
                    GameState.SetFlag(Principle(i));Notebook.NotePlace("Permiso de "+Names[i],Limits[i]);
                    GameAudio.PlayAt(SoundKeys.DialClick,cat.transform.position);Messages.Show(Limits[i]);break;
                case HeartAction.LastSeal: Messages.Show(AllPrinciples?"El mecanismo espera la firma original.":"Aún quedan engastes vacíos bajo el sello.");break;
                case HeartAction.Dawn:
                    Notebook.NotePlace("Caminos al amanecer","La red mantiene los refugios provisionales. Las rutas de ida y vuelta siguen abiertas.");
                    Messages.Show("Sigue el sendero hasta el puesto de regreso a Valdara.");break;
                case HeartAction.Hinge:
                    GameState.SetFlag(Hinge);GameAudio.PlayAt(SoundKeys.DialClick,cat.transform.position);
                    Notebook.NotePlace("La cabaña prestada","He arreglado el cierre que Brumo me enseñó a usar la primera noche.");Save("La cabaña reparada");break;
                case HeartAction.Letter:
                    GameState.SetFlag(Letter);Notebook.NotePlace("Carta para Alma","Le he dibujado el camino hasta la casa de Nara. Falta entregarla al viajero.");break;
                case HeartAction.Messenger:
                    GameState.SetFlag(Sent);Save("La carta toma el camino exterior");
                    Messages.Show("El viajero dobla el mapa y guarda la carta junto a él.");break;
                case HeartAction.Visit:
                    GameState.SetFlag(Visited);alma.gameObject.SetActive(true);movingAlma=true;
                    Messages.Show("Varios días después, Alma cruza la puerta y reconoce las dos tazas.");Save("La visita de Alma");break;
                case HeartAction.Table:
                    GameState.SetFlag(Shared);Speak(arrival,1);Save("Las dos tazas de Nara");break;
                case HeartAction.Home:
                    GameState.SetFlag(Ended);Speak(future,1);Save("Un hogar con puertas abiertas");break;
            }
            Display();
        }
        public void Secured(int i)
        {
            GameState.SetFlag(Clearing(i));Save("El claro "+(i+1)+" queda libre");
            Messages.Show(Has("corazon.refugio."+i)?"Desde la puerta, alguien levanta el farol para señalar el camino.":"El conducto se apaga. El camino al árbol está libre.");
            Display();
        }
        public void Ring(HeartAction action)
        {
            if(action==HeartAction.FalseBell)
            {
                if(!(Has(Window)&&Has(Cups)&&Has(Bell))){Messages.Show("El metal devuelve un eco corto. Hay detalles en la cocina que puedo cotejar.");return;}
                GameState.SetFlag(House);MoveTo(arenaReturn);Save("El croquis deshace la casa falsa");
                GameAudio.PlayAt(SoundKeys.BellAnswer,cat.transform.position);
            }
            if(action==HeartAction.LastSeal && AllPrinciples)
            {
                GameState.SetFlag(Restored);defence.gameObject.SetActive(false);
                GameAudio.PlayAt(SoundKeys.BellAnswer,cat.transform.position);
                Notebook.NotePlace("Registro de las órdenes","Nara conserva el registro. Ningún ancla puede sustituir a los habitantes de otra.");
                Save("El pacto restaurado");
            }
            Display();
        }
    }
}
