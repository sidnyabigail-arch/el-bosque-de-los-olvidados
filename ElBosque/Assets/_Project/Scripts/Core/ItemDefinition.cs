using UnityEngine;

namespace ElBosque.Core
{
    /// <summary>Objeto que puede llevar el gato: piezas, recursos y pruebas.</summary>
    [CreateAssetMenu(menuName = "El Bosque/Objeto", fileName = "Objeto")]
    public class ItemDefinition : ScriptableObject
    {
        [SerializeField] string id;
        [Tooltip("Singular en minúscula, tal como aparece en una frase: «tabla».")]
        [SerializeField] string displayName;
        [SerializeField] string pluralName;

        public string Id => id;
        public string DisplayName => displayName;
        public string PluralName => string.IsNullOrEmpty(pluralName) ? displayName : pluralName;

        /// <summary>«1 tabla», «2 tablas».</summary>
        public string Describe(int count) => count == 1 ? $"1 {displayName}" : $"{count} {PluralName}";
    }
}
