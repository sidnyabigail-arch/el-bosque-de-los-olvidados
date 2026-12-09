using ElBosque.Player;
using UnityEngine;
namespace ElBosque.Mission
{
    public sealed class FloodedDryEdge : MonoBehaviour
    {
        [SerializeField] FloodedVillage village;
        [SerializeField] int index;
        void OnTriggerEnter(Collider other)
        {
            if(other.TryGetComponent<CatMotor>(out _)) village.ReachDryEdge(index);
        }
    }
}
