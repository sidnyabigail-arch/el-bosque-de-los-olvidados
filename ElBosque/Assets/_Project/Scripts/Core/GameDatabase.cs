using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Core
{
    /// <summary>Catálogo de definiciones que una partida guardada nombra por su identificador.</summary>
    [CreateAssetMenu(menuName = "El Bosque/Catálogo", fileName = "GameDatabase")]
    public class GameDatabase : ScriptableObject
    {
        [SerializeField] List<EvidenceDefinition> evidence = new List<EvidenceDefinition>();

        public List<EvidenceDefinition> Evidence => evidence;

        public void RecordTravelKeepsakes()
        {
            Notebook.Record(FindEvidence("carta_nara"), "Dentro del sobre que Alma guardó en casa");
            Notebook.Record(FindEvidence("foto_alma_nara"), "En el sobre de la carta de Nara");
            Notebook.Record(FindEvidence("croquis_casa_alma"), "Dibujado en casa de Alma, antes de entrar en el bosque");
        }

        public EvidenceDefinition FindEvidence(string id) => evidence.Find(candidate => candidate != null && candidate.Id == id);
    }
}
