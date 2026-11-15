using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Volumen que marca un hito al entrar el gato (llegar a la plaza, al patio). Se comprueba la
    /// posición cada fotograma, así también cuenta tras teletransportes y cargas.
    /// </summary>
    [RequireComponent(typeof(BoxCollider))]
    public class FlagTrigger : MonoBehaviour
    {
        [SerializeField] Transform player;
        [SerializeField] string flag;
        [Tooltip("Solo cuenta a partir de este hito; vacío = siempre.")]
        [SerializeField] string requiredFlag;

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
            if (Mathf.Abs(local.x) <= half.x && Mathf.Abs(local.y) <= half.y && Mathf.Abs(local.z) <= half.z)
                GameState.SetFlag(flag);
        }
    }
}
