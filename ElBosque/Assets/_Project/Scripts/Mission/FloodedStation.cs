using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Resonance;
using UnityEngine;

namespace ElBosque.Mission
{
    public sealed class FloodedStation : PersistentInteractable, IResonant, IInteractionSession
    {
        public enum Use { OldMap, ActualMap, Wheel, Piece, Pump, Refuge, Rest, Front, Side, Dial,
            CompareClock, Meet, Knot, Key, Climb, CompareRoute, ExitClock, MapTable, ClockTrace }
        [SerializeField] FloodedVillage village;
        [SerializeField] Use action;
        [SerializeField] string caption, required, secondRequired, blocked, completed;
        [SerializeField] int index;
        [SerializeField] Transform landing, landingReturn;
        [SerializeField] CameraDirector director;
        float dialDwell;
        int aimedDate=-1;
        internal static void PlaceTrace(Transform holder,FloodedVillage owner,int number)
        {
            var station=holder.gameObject.AddComponent<FloodedStation>();
            station.action=Use.ClockTrace;station.village=owner;station.index=number;
            station.SetRuntimeId(FloodedVillage.Trace(number));
            station.SetRuntimePriority(3);
        }

        Vector3 start;
        float climbed;
        bool finished, crossing;
        bool Descending => action == Use.Piece && village.AtBasinTop;
        public override Vector3 InteractionPoint => action==Use.ClockTrace ? transform.position+Vector3.up*.32f : Descending ? village.BasinGrip : base.InteractionPoint;
        public override string Prompt => action == Use.Refuge && !FloodedVillage.H(FloodedVillage.Pump) ? "Hablar con la habitante del huerto"
            : action==Use.Pump ? "Sujetar la válvula y el émbolo"
            : Descending ? "Bajar por la escala de la compuerta"
            : action == Use.Wheel
            ? (village.LowWater ? "Subir el agua del recinto" : "Bajar el agua del recinto")
            : action==Use.ClockTrace ? "Reconocer "+FloodedVillage.TraceNames[index]
            : action==Use.Dial ? "Orientar la aguja · " + FloodedVillage.Dates[village.DateIndex] : caption;
        FloodedGardenPump pump;
        void Start()
        {
            if(action!=Use.Pump) return;
            pump=gameObject.AddComponent<FloodedGardenPump>();
            pump.Install(village);
        }
        public override float HoldSeconds => 0f;

        // El asidero del dial está sobre el rellano. Comparar los pies con su base,
        // igual que en los vestigios del taller, distingue la planta baja de la tarima.
        bool AlNivelDelDial(Interactor player) => player && player.transform.position.y >= transform.position.y - .32f;

        public override Availability GetAvailability(Interactor interactor,out string reason)
        {
            reason=null;
            if(action==Use.Dial && !AlNivelDelDial(interactor)) return Availability.Hidden;
            if(action==Use.ClockTrace)
            {
                if(!FloodedVillage.H(FloodedVillage.Register)||FloodedVillage.Known(index) ||
                    !interactor || Mathf.Abs(interactor.transform.position.y-transform.position.y)>.32f) return Availability.Hidden;
                return Availability.Ready;
            }
            if (action==Use.MapTable || crossing || !director.CanInspect || action==Use.Knot || (action==Use.Key && !FloodedVillage.H(FloodedVillage.Freed)) ||
                (!string.IsNullOrEmpty(completed) && FloodedVillage.H(completed))) return Availability.Hidden;
            if (action == Use.Refuge && !FloodedVillage.H(FloodedVillage.Pump)) return Availability.Ready;
            // Los sellos comparten el atril con los planos. Primero se leen las dos cartas.
            if (action == Use.OldMap || action == Use.ActualMap)
            {
                if (!FloodedVillage.H(FloodedVillage.MapOld) || !FloodedVillage.H(FloodedVillage.MapNow))
                    return Availability.Hidden;
                // Desde el lugar de lectura se enfoca el pliego. Un paso hacia la
                // prensa delantera permite estampar sin tapar la lectura del otro.
                if (interactor && transform.parent && transform.parent.TryGetComponent<FloodedStation>(out var table) &&
                    table.action == Use.MapTable &&
                    Vector3.ProjectOnPlane(interactor.transform.position - InteractionPoint, Vector3.up).sqrMagnitude > .46f * .46f)
                    return Availability.Hidden;
            }
            // En la plataforma superior, el agarre bajo conserva más prioridad que la placa.
            if (action == Use.Climb && interactor && interactor.transform.position.y >= landing.position.y - .30f)
                return Availability.Hidden;
            if (action == Use.Piece && (!isActiveAndEnabled || !village.LowWater ||
                (!Descending && !village.OnBasinFloor))) return Availability.Hidden;
            // El cotejo y la carta se leen desde el mismo lateral. Su prioridad
            // no debe ocultar la inspección de la carta antes de leerla.
            if (action == Use.CompareRoute && !FloodedVillage.H(FloodedVillage.Letter))
                return Availability.Hidden;
            if (action==Use.CompareClock && (!FloodedVillage.H(FloodedVillage.Date(0))||
                !FloodedVillage.H(FloodedVillage.Date(1))||!FloodedVillage.H(FloodedVillage.Date(2))))
            { reason="Faltan fechas por examinar. Gira el selector y lee las tres marcas."; return Availability.Blocked; }
            if ((!string.IsNullOrEmpty(required)&&!FloodedVillage.H(required)) ||
                (!string.IsNullOrEmpty(secondRequired)&&!FloodedVillage.H(secondRequired)))
            { reason=blocked; return Availability.Blocked; }
            // Al girarse hacia el pliego, el selector no conserva el foco por
            // encima de la lectura aunque siga dentro del margen de retención.
            if (action == Use.Dial && interactor && village.FacingRecord(interactor.transform, InteractionPoint))
                return Availability.Hidden;
            if (Descending && !interactor.Motor.IsSpaceFree(village.BasinFoot))
            { reason="El pie de la escala está ocupado."; return Availability.Blocked; }
            if (action==Use.Climb && !interactor.Motor.IsSpaceFree(landing.position))
            { reason="El agarre de arriba está ocupado."; return Availability.Blocked; }
            return Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor player)
        {
            if (GetAvailability(player,out _)!=Availability.Ready) return null;
            switch (action)
            {
                case Use.OldMap: village.ChooseMap(false); break;
                case Use.ActualMap: village.ChooseMap(true); break;
                case Use.Wheel: village.ToggleWater(); break;
                case Use.Piece:
                    if (Descending)
                    {
                        // Avanza a ras del rellano. Al salir del paso contextual, el
                        // motor baja por gravedad los 45 cm hasta el suelo del cajón.
                        Vector3 ledge = village.BasinFoot;
                        ledge.y = player.transform.position.y;
                        player.Motor.TryStepUp(ledge, .55f);
                    }
                    else village.Mark(FloodedVillage.Part,"La pieza conserva el encaje del refugio.");
                    break;
                case Use.Pump: pump.Grip(); return this;
                case Use.Refuge:
                    if (FloodedVillage.H(FloodedVillage.Pump)) village.Anchor();
                    else village.AskAboutPump();
                    break;
                case Use.Rest: village.Rest(); break;
                case Use.Front:
                case Use.Side:
                case Use.ExitClock:
                    StartCoroutine(CrossClock(player));
                    break;
                case Use.ClockTrace: village.FindTrace(index);break;
                case Use.Dial:
                    aimedDate=-1;dialDwell=0f;
                    ElBosque.UI.Messages.Show("Sujeta la aguja. Arriba: una muesca. Abajo derecha: dos. Abajo izquierda: tres.");
                    return this;
                case Use.CompareClock: village.CompareClock(); break;
                case Use.Meet: village.ReadyBoat(); break;
                case Use.Key: village.AcceptKey(); break;
                case Use.Climb:
                    start=player.transform.position; climbed=0; finished=false;
                    player.Motor.Lock(this);
                    return this;
                case Use.CompareRoute: village.CompareRoute(); break;
            }
            return null;
        }

        System.Collections.IEnumerator CrossClock(Interactor player)
        {
            crossing=true;
            try
            {
                yield return TravelArrival.Cross(player.Motor,director,landing,this);
                if (action!=Use.ExitClock && Vector3.Distance(player.transform.position,landing.position)<1.60f)
                    village.Mark(action==Use.Front ? FloodedVillage.Front : FloodedVillage.Side,"El pestillo se levanta desde este lado.");
            }
            finally { crossing=false; }
        }

        public bool Tick(Interactor player,float dt)
        {
            if(action==Use.Dial)
            {
                if(!AlNivelDelDial(player)) return false;
                var stick=player.Input.Move;
                if(stick.sqrMagnitude<.16f){aimedDate=-1;dialDwell=0;return true;}
                float angle=Mathf.Repeat(Mathf.Atan2(stick.x,stick.y)*Mathf.Rad2Deg,360);
                village.AimClock(angle);
                int nearest=Mathf.RoundToInt(angle/120f)%3;
                if(Mathf.Abs(Mathf.DeltaAngle(angle,nearest*120f))>28f){aimedDate=-1;dialDwell=0;return true;}
                if(aimedDate!=nearest){aimedDate=nearest;dialDwell=0;}
                dialDwell+=dt;
                if(dialDwell<.28f)return true;
                if(FloodedVillage.Known(nearest))village.TurnDial(nearest);
                else ElBosque.UI.Messages.Show("Falta reconocer "+FloodedVillage.TraceNames[nearest]+(nearest==2?" en el rellano.":" en la planta baja."));
                return false;
            }
            if(action==Use.Pump) return pump.Drive(player,dt);
            climbed=Mathf.Min(1f,climbed+dt/1.55f);
            Vector3 next=Vector3.Lerp(start,landing.position,Mathf.SmoothStep(0,1,climbed));
            next.y+=.32f*Mathf.Sin(climbed*Mathf.PI);
            player.Motor.MoveBy(next-player.transform.position);
            if (climbed<1) return true;
            finished=Vector3.Distance(player.transform.position,landing.position)<.30f;
            if (finished) village.Mark(FloodedVillage.Ascended,"Desde el agarre se ve la escalera del risco. La placa de ruta está al alcance.");
            return false;
        }
        public void End(Interactor player)
        {
            if(action==Use.Dial){village.ReleaseClock();return;}
            if(action==Use.Pump) return;
            if (!finished) player.Motor.Teleport(landingReturn.position,landingReturn.rotation);
            player.Motor.Unlock(this);
        }

        protected override void OnEnable()
        {
            base.OnEnable(); if (action==Use.Knot) Resonants.Register(this);
        }
        protected override void OnDisable()
        {
            Resonants.Unregister(this); base.OnDisable();
        }
        public float ResonanceDistance(Vector3 origin)=> Vector3.Distance(origin,InteractionPoint);
        public void Resonate(ResonancePulse pulse)
        {
            if (action==Use.Knot && ResonanceDistance(pulse.transform.position)<=1.65f) village.Ring(index);
        }
    }
}
