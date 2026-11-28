using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Volumen que marca un hito al entrar el gato (llegar a la plaza, al patio). Se comprueba la
    /// posición cada fotograma, así también cuenta tras teletransportes y cargas. Con «unseen», además,
    /// espera a que ninguno de esos puntos esté a la vista de la cámara: lo que cambia con el hito no
    /// cambia delante del jugador (C01.01, el camino de fuera).
    /// </summary>
    [RequireComponent(typeof(BoxCollider))]
    public class FlagTrigger : MonoBehaviour
    {
        [SerializeField] Transform player;
        [SerializeField] string flag;
        [Tooltip("Solo cuenta a partir de este hito; vacío = siempre.")]
        [SerializeField] string requiredFlag;
        [Tooltip("Solo cuenta mientras estos puntos quedan fuera del encuadre de la cámara principal. Vacío = da igual.")]
        [SerializeField] Transform[] unseen = new Transform[0];

        BoxCollider volume;

        void Awake()
        {
            volume = GetComponent<BoxCollider>();
            volume.isTrigger = true;
        }

        void Update()
        {
            if (GameState.HasFlag(flag)) return;
            if (!string.IsNullOrEmpty(requiredFlag) && !GameState.Reached(requiredFlag)) return;
            Vector3 local = transform.InverseTransformPoint(player.position + Vector3.up * 0.4f) - volume.center;
            Vector3 half = volume.size * 0.5f;
            if (Mathf.Abs(local.x) <= half.x && Mathf.Abs(local.y) <= half.y && Mathf.Abs(local.z) <= half.z && !AnyInView())
                GameState.SetFlag(flag);
        }

        bool AnyInView()
        {
            if (unseen == null || unseen.Length == 0) return false;
            Camera view = Camera.main;
            if (view == null) return false;
            foreach (Transform point in unseen)
            {
                if (point == null) continue;
                // Con margen: lo que asoma por el borde de la pantalla también se ve.
                Vector3 v = view.WorldToViewportPoint(point.position);
                if (v.z > 0f && v.x > -0.2f && v.x < 1.2f && v.y > -0.2f && v.y < 1.2f) return true;
            }
            return false;
        }
    }
}
