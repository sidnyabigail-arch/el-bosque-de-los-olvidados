using ElBosque.Interaction;
using ElBosque.Resonance;
using UnityEngine;

namespace ElBosque.Regiones.Cumbres
{
    public enum AccionCumbres { Atril, Campana, Anilla, Palanca, Candado, Disco, Firma, Gruta }

    public sealed class CumbresPunto : Interactable, IResonant
    {
        [SerializeField] CumbresRecorrido recorrido;
        [SerializeField] AccionCumbres accion;
        [SerializeField] int indice;
        [SerializeField] Transform alcance;
        [SerializeField] float cotaDeSuelo;
        public AccionCumbres Accion => accion;
        public int Indice => indice;
        public override Vector3 InteractionPoint => alcance ? alcance.position : transform.position;
        public override float HoldSeconds => accion == AccionCumbres.Anilla ? .6f : 0f;
        public override string Prompt => recorrido ? recorrido.Verbo(accion,indice) : "";
        bool AceptaPulso => accion == AccionCumbres.Firma || accion == AccionCumbres.Anilla;
        public void Configurar(CumbresRecorrido ruta, AccionCumbres tipo, int numero, Transform punto, float suelo)
        {
            recorrido=ruta; accion=tipo; indice=numero; alcance=punto; cotaDeSuelo=suelo;
        }
        protected override void OnEnable()
        {
            base.OnEnable();
            if (AceptaPulso) Resonants.Register(this);
        }
        protected override void OnDisable()
        {
            Resonants.Unregister(this); base.OnDisable();
        }
        public override Availability GetAvailability(Interactor agente,out string razon)
        {
            razon=null;
            if (!recorrido || !agente || !recorrido.EsJugador(agente)) return Availability.Hidden;
            if (accion == AccionCumbres.Palanca && Mathf.Abs(agente.transform.position.y-cotaDeSuelo)>.50f)
                return Availability.Hidden;
            return recorrido.Disponibilidad(accion,indice,out razon);
        }
        public override IInteractionSession Interact(Interactor agente)
        {
            if (GetAvailability(agente,out _) == Availability.Ready) recorrido.Usar(accion,indice);
            return null;
        }
        public float ResonanceDistance(Vector3 origen) => Vector3.Distance(origen,InteractionPoint);
        public void Resonate(ResonancePulse pulso)
        {
            if (recorrido && recorrido.EsCampanilla(pulso) && ResonanceDistance(pulso.transform.position + Vector3.up*.5f)<=pulso.Radius)
                recorrido.Responder(accion);
        }
    }
}
