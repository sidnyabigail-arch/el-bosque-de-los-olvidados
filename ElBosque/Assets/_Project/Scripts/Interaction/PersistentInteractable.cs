using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>Interactuable cuyo estado sobrevive a la escena mediante un identificador estable (§12.1).</summary>
    public abstract class PersistentInteractable : Interactable
    {
        [Tooltip("Identificador único y estable: «sandbox.tabla_1». Se usa en GameState.")]
        [SerializeField] string persistentId;

        public string PersistentId => persistentId;
    }
}
