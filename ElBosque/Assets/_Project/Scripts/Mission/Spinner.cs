using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Gira a partir de un hito (la rueda del molino recupera su comportamiento, §9.7).</summary>
    public class Spinner : MonoBehaviour
    {
        [Tooltip("Gira a partir de este hito; vacío = siempre.")]
        [SerializeField] string requiredFlag;
        [SerializeField] Vector3 degreesPerSecond = new Vector3(40f, 0f, 0f);

        void Update()
        {
            if (string.IsNullOrEmpty(requiredFlag) || GameState.Reached(requiredFlag))
                transform.Rotate(degreesPerSecond * Time.deltaTime, Space.Self);
        }
    }
}
