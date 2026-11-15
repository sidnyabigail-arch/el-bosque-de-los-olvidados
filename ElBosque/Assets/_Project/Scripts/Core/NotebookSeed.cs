using UnityEngine;

namespace ElBosque.Core
{
    /// <summary>
    /// Contenido inicial del cuaderno (§9.1): la carta y la fotografía que vienen de casa, el
    /// objetivo de partida y los lugares conocidos.
    /// </summary>
    public class NotebookSeed : MonoBehaviour
    {
        [SerializeField] EvidenceDefinition[] initialEvidence;
        [SerializeField] string where = "Traída de casa";
        [SerializeField, TextArea(2, 4)] string objective;
        [SerializeField] string[] placeNames;
        [SerializeField] string[] placeNotes;

        void Start()
        {
            foreach (EvidenceDefinition evidence in initialEvidence) Notebook.Record(evidence, where);
            if (string.IsNullOrEmpty(Notebook.Objective)) Notebook.SetObjective(objective);
            for (int i = 0; i < placeNames.Length; i++)
            {
                bool known = false;
                foreach (Notebook.Place place in Notebook.Places) known |= place.Name == placeNames[i];
                if (!known) Notebook.NotePlace(placeNames[i], i < placeNotes.Length ? placeNotes[i] : "");
            }
        }
    }
}
