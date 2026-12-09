using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;
using static ElBosque.Mission.SwampInvestigation;

namespace ElBosque.Mission
{
    public sealed class SwampStation : PersistentInteractable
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
            ProtectedStamp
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
                Action.Master => Has(Off) && !Has(SwampInvestigation.Master),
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
                investigation.HearTimo(InteractionPoint, true);
                Mark(Echo, "Ventana · " + investigation.Direction(InteractionPoint) +
                               " · «¿Escuchas?» El destello viaja por la raíz hacia la caseta vacía.");
                break;
            case Action.Coil:
                Mark(Spare, "La bobina abollada conserva tres contactos. El lector está en este rellano.");
                break;
            case Action.Mount:
                Mark(Mounted, "La aguja oscila. Tres contactos llevan una señal interrumpida.");
                break;
            case Action.Contact:
                investigation.Align(index, transform.position);
                break;
            case Action.Replay:
                investigation.ReplayFragments(transform.position);
                break;
            case Action.Order:
                investigation.ReadPendingOrder(transform.position);
                break;
            case Action.Discharge:
                Mark(Off,
                     "El Coro pierde presión. Las máscaras quedan inmóviles y se abre el resguardo de la bobina maestra.");
                GameAudio.PlayAt(SoundKeys.GateSlide, transform.position);
                break;
            case Action.Master:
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
            if (action == Action.Gesture || action == Action.Window)
                if (Voices)
                    Notebook.NotePlace(
                        "La voz en dos sitios",
                        "El gesto de Timo coincide con su voz. Las raíces llevan la misma frase hasta la ventana vacía.");
            if (gameObject.scene.name == "PantanoOlvido")
                Notebook.SetObjective(LocalQuestion);
            return null;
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
