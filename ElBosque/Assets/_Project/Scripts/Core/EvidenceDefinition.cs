using UnityEngine;

namespace ElBosque.Core
{
    /// <summary>Por qué una prueba conserva su validez (§10.6).</summary>
    public enum Provenance
    {
        /// <summary>Llegó de fuera del bosque: el archivo no pudo sobrescribirla.</summary>
        Exterior,
        /// <summary>Registrada en la caja de testigos antes de un cambio (R08).</summary>
        WitnessBox,
        /// <summary>Forma parte de un ancla protegida.</summary>
        ProtectedAnchor,
    }

    /// <summary>Prueba que se puede anotar en el cuaderno.</summary>
    [CreateAssetMenu(menuName = "El Bosque/Prueba", fileName = "Prueba")]
    public class EvidenceDefinition : ScriptableObject
    {
        [SerializeField] string id;
        [SerializeField] string title;
        [SerializeField, TextArea(2, 6)] string description;
        [SerializeField] Provenance provenance;

        [SerializeField] Texture2D illustration;

        public Texture2D Illustration => illustration;
        public string Id => id;
        public string Title => title;
        public string Description => description;
        public Provenance Provenance => provenance;

        public static string Describe(Provenance value)
        {
            switch (value)
            {
                case Provenance.Exterior: return "Exterior: llegó de fuera del bosque";
                case Provenance.WitnessBox: return "Caja de testigos: registrada antes del cambio";
                default: return "Ancla protegida";
            }
        }
    }
}
