using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>Contrato mínimo de un objeto con el que el gato puede interactuar (§10.4–10.5).</summary>
    public interface IInteractable
    {
        /// <summary>Verbo y objeto que muestra el indicador: «Subir al borde», «Hablar con Mora».</summary>
        string Prompt { get; }

        /// <summary>Desempata entre objetivos válidos; nunca vuelve válido uno fuera de alcance.</summary>
        int Priority { get; }

        /// <summary>Punto que se usa para medir alcance, orientación y línea de visión.</summary>
        Vector3 InteractionPoint { get; }

        bool CanInteract(Interactor interactor);

        void Interact(Interactor interactor);
    }
}
