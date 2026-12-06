using ElBosque.Interaction;
using UnityEngine;

namespace ElBosque.Combat
{
    public sealed class SelloEnsayoConservador : Interactable
    {
        [SerializeField] EnsayoConservador ensayo;
        [SerializeField] bool salida;
        // El rayo de interacción llega al cristal por encima del suelo y de las piedras del sendero.
        public override Vector3 InteractionPoint => transform.position + Vector3.up * 0.38f;
        public override float HoldSeconds => salida && ensayo.Estado != EnsayoConservador.Fase.Cedido ? 0.55f : 0f;
        public override string Prompt => salida ? "Volver al Sandbox" : "Desafiar al Conservador";
        public override Availability GetAvailability(Interactor actor, out string motivo)
        {
            motivo = null;
            bool disponible = salida ? ensayo.Estado != EnsayoConservador.Fase.Fuera : ensayo.PuedeEntrar;
            return disponible ? Availability.Ready : Availability.Hidden;
        }
        public override IInteractionSession Interact(Interactor actor)
        {
            if (salida) ensayo.Salir();
            else ensayo.Entrar();
            return null;
        }
    }
}
