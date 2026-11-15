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

        public EvidenceDefinition FindEvidence(string id) => evidence.Find(candidate => candidate != null && candidate.Id == id);
    }
}
