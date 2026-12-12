using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Un objeto que la historia cambia de sitio (Brumo saca la caja de testigos de la cabaña y la deja junto a su banco):
    /// al cargar, solo se mueve durante el tramo en que corresponde. El corto se ocupa de devolverlo al sitio original.
    /// </summary>
    public class MovedByStory : MonoBehaviour
    {
        [Tooltip("Marca o evento consumido desde el que el objeto está en su sitio nuevo.")]
        [SerializeField] string key;
        [Tooltip("Al cargar una partida posterior a este corto se conserva la posición original de la escena.")]
        [SerializeField] string until;
        [Tooltip("Sitio nuevo, en coordenadas de mundo.")]
        [SerializeField] Vector3 position;
        [SerializeField] float yaw;

        void Update()
        {
            if (string.IsNullOrEmpty(key) || !GameState.Reached(key)) return;
            if (string.IsNullOrEmpty(until) || !GameState.Reached(until))
                transform.SetPositionAndRotation(position, Quaternion.Euler(0f, yaw, 0f));
            enabled = false;
        }
    }
}
