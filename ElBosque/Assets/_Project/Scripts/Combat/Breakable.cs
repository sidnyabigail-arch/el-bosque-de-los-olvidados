using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>Objetivo inmóvil de práctica (la raíz de C01.03): al agotarse se hunde y deja de bloquear.</summary>
    [RequireComponent(typeof(Health))]
    public class Breakable : MonoBehaviour
    {
        [SerializeField] Transform visual;
        [SerializeField] float sinkTo = 0.25f;

        void Awake() => GetComponent<Health>().Died += Break;

        void Break()
        {
            if (visual != null) visual.localScale = new Vector3(visual.localScale.x, visual.localScale.y * sinkTo, visual.localScale.z);
            foreach (Collider blocker in GetComponentsInChildren<Collider>()) blocker.enabled = false;
        }
    }
}
