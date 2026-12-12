using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;
using static ElBosque.Mission.SwampInvestigation;

namespace ElBosque.Mission
{
    public sealed class SwampStation : PersistentInteractable, IInteractionSession
    {
        public enum Action
        {
            Timo,
            Fabricate,
            Stow,
            Map,
            Gesture,
            Window,
            Coil,
            Mount,
            Contact,
            Replay,
            Discharge,
            Master,
            Compare,
            Mora,
            Order,
            MasterStamp,
            ProtectedStamp,
            LaboratoryEnter,
            LaboratoryExit
        }
        [SerializeField]
        Action action;
        [SerializeField]
        int index;
        [SerializeField]
        SwampInvestigation investigation;
        [SerializeField]
        Transform movable;
        Quaternion rest;
        Vector3 restPoint;
        Vector2 slider;
        bool sliding;
        Vector2 Socket => index==0 ? Vector2.left : index==1 ? Vector2.up : Vector2.right;
        string SocketName => index==0 ? "izquierda" : index==1 ? "arriba" : "derecha";

        void Start()
        {
            if(action!=Action.Contact || !movable)return;
            restPoint=movable.localPosition;
            // La pista y el asiento se ven aunque la lengüeta esté levantada.
            var mats=movable.GetComponentInChildren<MeshRenderer>().sharedMaterials;
            var metal=mats[mats.Length-1];
            Vector3 direction=new Vector3(Socket.x,0,Socket.y);
            for(int mark=0;mark<=index+1;mark++)
            {
                var pin=GameObject.CreatePrimitive(PrimitiveType.Cube);
                var c=pin.GetComponent<Collider>();c.enabled=false;Destroy(c);
                pin.name=mark==0?"Carril del contacto":"Muesca del asiento";
                pin.transform.SetParent(transform,false);
                pin.transform.localRotation=Quaternion.LookRotation(direction);
                pin.transform.localPosition=restPoint+direction*(mark==0?.15f:.24f+(mark-1)*.045f)
                    +Vector3.up*(mark==0?-.05f:-.027f);
                pin.transform.localScale=mark==0?new Vector3(.035f,.025f,.30f):new Vector3(.15f,.042f,.027f);
                pin.GetComponent<Renderer>().sharedMaterial=metal;
            }
        }

        // Las dos caras del umbral se montan también sobre las escenas de campaña ya guardadas.
        internal static void Door(Transform point, SwampInvestigation owner, bool exit)
        {
            var station = point.gameObject.AddComponent<SwampStation>();
            station.action = exit ? Action.LaboratoryExit : Action.LaboratoryEnter;
            station.investigation = owner;
            // Misma prioridad que SwampUse. En la escalera se elige la aguja o el picaporte al mirar.
            station.SetRuntimePriority(3);
            station.SetRuntimeId(exit ? LaboratoryExit : LaboratoryEntry);
        }

        void Awake()
        {
            if (movable)
                rest = movable.localRotation;
        }
        public override float HoldSeconds => action == Action.Fabricate ? .66f : 0f;
        public override string Prompt =>
            action switch { Action.Timo => "Preguntar a Timo por el hueco del aparato",
                            Action.Fabricate => "Montar la lámpara del alambique",
                            Action.Stow => "Guardar mecha, aceite y provisiones",
                            Action.Map => "Marcar las rutas entre faroles y refugios",
                            Action.Gesture => "Escuchar la voz junto a Timo",
                            Action.Window => "Alumbrar la ventana de la caseta",
                            Action.Coil => "Recoger la bobina de prueba abollada",
                            Action.Mount => "Encajar la bobina en el lector",
                            Action.Contact => (Has(SwampInvestigation.Contact + index + ".puesto") ? "Separar" : "Alinear") +
                                              " el contacto " + (index + 1),
                            Action.Replay =>
                                investigation.Replaying ? "Pausar la grabación" : "Escuchar los contactos anotados",
                            Action.Order => "Comprobar la aguja del detector",
                            Action.Discharge => "Bajar la palanca de descarga",
                            Action.LaboratoryEnter => Has(Off) ? "Entrar en el laboratorio" : "Puerta del laboratorio",
                            Action.LaboratoryExit => "Salir a la pasarela del laboratorio",
                            Action.Master => "Extraer la bobina maestra",
                            Action.MasterStamp => "Girar la bobina para leer el sello",
                            Action.ProtectedStamp => "Leer la hoja del registro aislado",
                            Action.Compare => "Superponer las marcas con Lira",
                            Action.Mora => investigation.MoraPrompt,
                            _ => "" };
        public override Availability GetAvailability(Interactor interactor, out string reason)
        {
            reason = null;
            if (!Has("nara_rutas_leidas"))
                return Availability.Hidden;
            bool available = action switch {
                Action.Timo => !Has(Assignment),
                Action.Fabricate => Has(Assignment) && !Has(Lamp),
                Action.Stow => Has(Assignment) && !Has(Rations),
                Action.Map => Packed && !Has(Route),
                Action.Gesture or Action.Window => Has(Started),
                Action.Coil => Has(Started) && Voices && !Has(Spare),
                Action.Mount => Has(Spare) && !Has(Mounted),
                Action.Contact => Has(Mounted),
                Action.Replay => Has(SwampInvestigation.Contact + "0") || Has(SwampInvestigation.Contact + "1") ||
                                 Has(SwampInvestigation.Contact + "2"),
                Action.Order => Has(Recording),
                Action.Discharge => Has(Recording) && !Has(Off),
                Action.LaboratoryEnter => Has(Started) && investigation.LaboratoryReady && !investigation.InLaboratory,
                Action.LaboratoryExit => investigation.LaboratoryReady && investigation.InLaboratory,
                Action.Master => Has(Off) && !Has(SwampInvestigation.Master) &&
                                 (investigation.ExteriorBench ? Has(Started) :
                                  investigation.InLaboratory && investigation.LaboratoryReady),
                Action.MasterStamp => Has(SwampInvestigation.Master) && !Has(SwampInvestigation.MasterStamp),
                Action.ProtectedStamp => Has(SwampInvestigation.Master) && !Has(SwampInvestigation.ProtectedStamp),
                Action.Compare => Has(SwampInvestigation.Master) && Has(SwampInvestigation.MasterStamp) &&
                                  Has(SwampInvestigation.ProtectedStamp) && !Has(Memory),
                Action.Mora => Has(Memory),
                _ => false
            };
            if (!available)
                return Availability.Hidden;
            if ((action == Action.Gesture || action == Action.Window) && !investigation.AtTheHut)
            {
                reason = "Timo te espera en la pasarela. Acerquémonos juntos a la caseta.";
                return Availability.Blocked;
            }
            if (action == Action.LaboratoryEnter && !Has(Off))
            {
                reason = "La presión del Coro mantiene cerrada la sala. La descarga está junto a las máscaras.";
                return Availability.Blocked;
            }
            if (action == Action.Discharge && !Three(Pipe))
            {
                reason = "Tres conductos llevan presión a esta palanca. Las máscaras vibran con su descarga.";
                return Availability.Blocked;
            }
            return Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) != Availability.Ready)
                return null;
            if (action is Action.LaboratoryEnter or Action.LaboratoryExit or Action.Master)
            {
                if (!interactor || Vector3.Distance(interactor.transform.position, InteractionPoint) > 1.8f)
                    return null;
            }
            if (interactor)
                interactor.Motor.FaceTowards(transform.position - interactor.transform.position);
            switch (action)
            {
            case Action.Timo:
                PreferSwamp(true);
                investigation.HearTimo(InteractionPoint, false);
                Mark(Assignment, "Timo: «Aquí falta la bobina del laboratorio. En la niebla confío en la mecha y en las " +
                                 "marcas de los refugios».");
                Notebook.SetObjective("¿Qué hace falta para cruzar la niebla y regresar al taller de Timo?");
                break;
            case Action.Fabricate:
                Mark(Lamp, "La mecha arde detrás del vidrio. Las raíces transmisoras devuelven su luz.");
                GameAudio.PlayAt(SoundKeys.Repair, transform.position);
                break;
            case Action.Stow:
                Mark(Rations,
                     "Timo guarda aceite, mecha de repuesto y provisiones. Los refugios conservan reservas de vuelta.");
                GameAudio.PlayAt(SoundKeys.Pickup, transform.position);
                break;
            case Action.Map:
                Mark(Route, "Timo ha marcado el embarcadero de regreso y el refugio de la caseta.");
                Notebook.NotePlace("Carta del Pantano", "Entrada junto al lintel, caseta al oeste, antesala del " +
                                                        "laboratorio al nordeste, islote del Coro al norte.");
                Notebook.SetObjective("El mapa del taller lleva al Pantano del Olvido.");
                break;
            case Action.Gesture:
                investigation.HearTimo(InteractionPoint, false);
                Mark(TimoVoice, "A tu lado · Timo levanta la mano: «¿Escuchas?» La voz y el gesto coinciden.");
                break;
            case Action.Window:
                investigation.RaiseLamp();
                break;
            case Action.Coil:
                Mark(Spare, "La bobina abollada conserva tres contactos. El lector está en este rellano.");
                break;
            case Action.Mount:
                Mark(Mounted, "La aguja oscila. Tres contactos llevan una señal interrumpida.");
                break;
            case Action.Contact:
                if(Has(SwampInvestigation.Contact+index+".puesto"))
                {
                    investigation.Align(index,transform.position);
                    break;
                }
                sliding=true;slider=Vector2.zero;
                Messages.Show("Sujeta la lengüeta. Deslízala hacia "+SocketName+" hasta el asiento de "+(index+1)+" muescas. Al soltar vuelve al centro.");
                return this;
            case Action.Replay:
                investigation.ReplayFragments(transform.position);
                break;
            case Action.Order:
                investigation.ReadPendingOrder(transform.position);
                break;
            case Action.Discharge:
                Mark(Off,
                     "El Coro pierde presión. Las máscaras quedan inmóviles. Ya puedes volver a la escalera y entrar al laboratorio.");
                GameAudio.PlayAt(SoundKeys.GateSlide, transform.position);
                investigation.ShowDischarge(movable);
                break;
            case Action.LaboratoryEnter:
            case Action.LaboratoryExit:
                investigation.CrossLaboratory(action == Action.LaboratoryExit);
                break;
            case Action.Master:
                GameAudio.PlayAt(SoundKeys.Pickup, InteractionPoint);
                Mark(SwampInvestigation.Master,
                     "Timo: «Ahora sí puedo llevar el detector. Lira conserva un registro aislado de esta firma».");
                Notebook.NotePlace("Bobina maestra", "Recuperada en la sala interior después de descargar el Coro. Para " +
                                                     "verificar la firma falta el registro aislado.");
                break;
            case Action.MasterStamp:
                Mark(SwampInvestigation.MasterStamp,
                     "La bobina lleva una espiral abierta, una muesca triangular y las palabras «Guardar la voz».");
                Notebook.NotePlace("Firma de la bobina maestra",
                                   "Espiral abierta y muesca triangular. Primera mitad: «Guardar la voz».");
                break;
            case Action.ProtectedStamp:
                Mark(SwampInvestigation.ProtectedStamp, "La hoja aislada repite la espiral y el triángulo. Completa el " +
                                                        "principio: «no sustituye a quien habló».");
                Notebook.NotePlace("Registro aislado de Memoria",
                                   "El registro anterior a la corrección conserva la espiral y el triángulo: «Guardar la " +
                                   "voz no sustituye a quien habló».");
                break;
            case Action.Compare:
                investigation.Verify();
                break;
            case Action.Mora:
                investigation.Report(InteractionPoint);
                break;
            }
            if (action == Action.Gesture) investigation.RecordVoices();
            if (gameObject.scene.name == "PantanoOlvido")
            {
                Notebook.SetObjective(investigation.LocalQuestion);
                if (action == Action.Discharge) investigation.SaveCheckpoint("El Coro queda en silencio");
                if (action == Action.Master) investigation.SaveCheckpoint("La bobina maestra del laboratorio");
            }
            return null;
        }
        public bool Tick(Interactor player,float dt)
        {
            slider=Vector2.ClampMagnitude(slider+player.Input.Move*(dt*2.15f),1f);
            if(movable)movable.localPosition=restPoint+new Vector3(slider.x,0,slider.y)*.30f;
            if(Vector2.Distance(slider,Socket)>.22f)return true;
            investigation.Align(index,transform.position);
            return false;
        }

        public void End(Interactor player)
        {
            sliding=false;
            if(movable) movable.localPosition=Has(SwampInvestigation.Contact+index+".puesto")
                ?restPoint+new Vector3(Socket.x,0,Socket.y)*.30f:restPoint;
        }

        void Update()
        {
            if (!movable)
                return;
            if (action == Action.Order)
            {
                movable.localRotation =
                    rest * Quaternion.Euler(0, Has(Recording) && !Has(Off) ? Mathf.Sin(Time.time * 2) * 35f : -35f, 0);
                return;
            }
            bool lowered = action == Action.Contact ? Has(SwampInvestigation.Contact + index + ".puesto")
                                                    : action == Action.Discharge && Has(Off);
            if(action==Action.Contact && !sliding)
                movable.localPosition=lowered?restPoint+new Vector3(Socket.x,0,Socket.y)*.30f:restPoint;
            movable.localRotation = Quaternion.RotateTowards(
                movable.localRotation, rest * Quaternion.Euler(lowered ? 64 : 0, 0, 0), Time.deltaTime * 180);
        }
        static void Mark(string flag, string words)
        {
            GameState.SetFlag(flag);
            Messages.Show(words);
        }
    }
}
