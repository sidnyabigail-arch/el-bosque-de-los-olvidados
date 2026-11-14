using System.Collections;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>Paso que un mecanismo abre hundiéndolo en el suelo. Deja de bloquear al terminar.</summary>
    public class SlidingGate : MonoBehaviour
    {
        [SerializeField] float drop = 0.65f;
        [SerializeField] float seconds = 0.5f;

        bool open;
        Vector3 closedPosition;

        public bool IsOpen => open;

        void Awake() => closedPosition = transform.localPosition;

        public void Open()
        {
            if (open) return;
            open = true;
            StartCoroutine(Sink());
        }

        IEnumerator Sink()
        {
            Vector3 target = closedPosition + Vector3.down * drop;
            for (float t = 0f; t < 1f; t += Time.deltaTime / seconds)
            {
                transform.localPosition = Vector3.Lerp(closedPosition, target, Mathf.SmoothStep(0f, 1f, t));
                yield return null;
            }
            transform.localPosition = target;
            foreach (Collider blocker in GetComponentsInChildren<Collider>()) blocker.enabled = false;
        }
    }
}
