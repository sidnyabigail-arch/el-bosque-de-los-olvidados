using ElBosque.Core;
using ElBosque.Interaction;

namespace ElBosque.Mission
{
    public sealed class FloodedChart : InspectionPoint
    {
        public const string Chart = "valdara.carta_boyas";
        public override Availability GetAvailability(Interactor player,out string reason)
        {
            if (!GameState.HasFlag("testimonio_cambio") || !GameState.HasFlag("testimonio_memoria"))
            { reason=null; return Availability.Hidden; }
            return base.GetAvailability(player,out reason);
        }
    }
}
