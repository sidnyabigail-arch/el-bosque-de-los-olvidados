using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>Interactuable cuyo estado sobrevive a la escena mediante un identificador estable (§12.1).</summary>
    public abstract class PersistentInteractable : Interactable
    {
        [Tooltip("Identificador único y estable: «sandbox.tabla_1». Se usa en GameState.")]
        [SerializeField] string persistentId;

        // Las estaciones creadas al entrar en la región necesitan el mismo ID tras una carga.
        protected void SetRuntimeId(string id)
        {
            if (string.IsNullOrWhiteSpace(id)) throw new System.ArgumentException("Falta el identificador de la estación.", nameof(id));
            persistentId = id;
        }

        public string PersistentId => persistentId;
    }
}
