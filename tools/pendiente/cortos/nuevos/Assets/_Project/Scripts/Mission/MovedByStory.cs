using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Un objeto que la historia cambia de sitio (Brumo saca la caja de testigos de la cabaña y la deja junto a su banco):
    /// desde el hito se queda en su sitio nuevo, también al cargar la partida o si el corto que lo mueve se omite.
    /// </summary>
    public class MovedByStory : MonoBehaviour
    {
        [Tooltip("Marca o evento consumido desde el que el objeto está en su sitio nuevo.")]
        [SerializeField] string key;
        [Tooltip("Sitio nuevo, en coordenadas de mundo.")]
        [SerializeField] Vector3 position;
        [SerializeField] float yaw;

        void Update()
        {
            if (string.IsNullOrEmpty(key) || !GameState.Reached(key)) return;
            transform.SetPositionAndRotation(position, Quaternion.Euler(0f, yaw, 0f));
            enabled = false;
        }
    }
}
