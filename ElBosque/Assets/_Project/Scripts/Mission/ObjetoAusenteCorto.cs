using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Resultado persistente del síntoma de C01.05. El corto solo anima, este componente fija el estado al omitir o cargar.</summary>
    public sealed class ObjetoAusenteCorto : MonoBehaviour
    {
        [SerializeField] GameObject objectVisual;
        [SerializeField] GameObject roots;
        [SerializeField] GameObject smoothGrass;
        const string EvidenceFlag = "contradiccion_objeto_este";

        void Start()
        {
            if (GameState.HasFlag(EvidenceFlag)) Apply();
        }

        public void Apply()
        {
            if (objectVisual != null) objectVisual.SetActive(false);
            if (roots != null) roots.SetActive(false);
            if (smoothGrass != null) smoothGrass.SetActive(true);
            GameState.SetFlag(EvidenceFlag);
            Notebook.NotePlace("Este de Valdara", "Un cobertizo se deshizo entre raíces blancas y dejó hierba lisa. Pip pasó junto al claro sin recordar que hubiera existido.");
            Notebook.SetObjective("Habla con Brumo en su cabaña. La campanilla ha sonado distinto y necesitas entenderlo.");
        }
    }
}
