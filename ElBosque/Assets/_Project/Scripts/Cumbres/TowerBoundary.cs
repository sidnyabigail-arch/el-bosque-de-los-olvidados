using ElBosque.Core;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Regiones.Cumbres
{
    public sealed class TowerBoundary : MonoBehaviour
    {
        [SerializeField] bool exterior;
        [SerializeField] SaveSystem saves;
        void OnTriggerEnter(Collider other)
        {
            if(!GameState.HasFlag(NaraTower.Open) || !other.GetComponentInParent<CatMotor>())return;
            if(GameState.HasFlag("sendero.al_otro_lado")==exterior)return;
            GameState.SetFlag("sendero.al_otro_lado",exterior);
            saves.RequestSave(exterior ? "Cruce al exterior" : "Regreso al santuario");
        }
    }
}
