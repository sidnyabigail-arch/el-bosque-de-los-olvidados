using UnityEngine;

namespace ElBosque.Regiones.Cumbres
{
    public sealed class CumbresBarrera : MonoBehaviour
    {
        [SerializeField] string id;
        [SerializeField] Collider[] obstaculos;
        public string Id => id;
        public Collider[] Obstaculos => obstaculos;
        public void Configurar(string nombre,Collider[] hojas) { id=nombre; obstaculos=hojas; }
    }
}
