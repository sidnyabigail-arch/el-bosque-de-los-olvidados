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
            CompareClock, Meet, Knot, Key, Climb, CompareRoute, ExitClock, MapTable }
        [SerializeField] FloodedVillage village;
        [SerializeField] Use action;
        [SerializeField] string caption, required, secondRequired, blocked, completed;
        [SerializeField] int index;
        [SerializeField] Transform landing, landingReturn;
        [SerializeField] CameraDirector director;
        Vector3 start;
        float climbed;
        bool finished, crossing;
        public override string Prompt => action == Use.Wheel
            ? (village.LowWater ? "Subir el agua del recinto" : "Bajar el agua del recinto")
            : action==Use.Dial ? "Girar selector · " + FloodedVillage.Dates[village.DateIndex] : caption;
        public override float HoldSeconds => action==Use.Pump ? .8f : 0f;

        public override Availability GetAvailability(Interactor interactor,out string reason)
        {
            reason=null;
            if (action==Use.MapTable || crossing || !director.CanInspect || action==Use.Knot || (action==Use.Key && !FloodedVillage.H(FloodedVillage.Freed)) ||
                (!string.IsNullOrEmpty(completed) && FloodedVillage.H(completed))) return Availability.Hidden;
            if (action==Use.CompareClock && (!FloodedVillage.H(FloodedVillage.Date(0))||
                !FloodedVillage.H(FloodedVillage.Date(1))||!FloodedVillage.H(FloodedVillage.Date(2))))
            { reason="Faltan fechas por examinar. Gira el selector y lee las tres marcas."; return Availability.Blocked; }
            if ((!string.IsNullOrEmpty(required)&&!FloodedVillage.H(required)) ||
                (!string.IsNullOrEmpty(secondRequired)&&!FloodedVillage.H(secondRequired)))
            { reason=blocked; return Availability.Blocked; }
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
                case Use.Piece: village.Mark(FloodedVillage.Part,"La pieza conserva el encaje del refugio."); break;
                case Use.Pump: village.Mark(FloodedVillage.Pump,"La rueda gira y el agua vuelve a las acequias del huerto."); break;
                case Use.Refuge: village.Anchor(); break;
                case Use.Rest: village.Rest(); break;
                case Use.Front:
                case Use.Side:
                case Use.ExitClock:
                    StartCoroutine(CrossClock(player));
                    break;
                case Use.Dial: village.TurnDial(); break;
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
