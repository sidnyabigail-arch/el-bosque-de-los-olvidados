using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Gira a partir de un hito. Antes puede girar de otra manera: la rueda del molino gira «por magia» sin
    /// agua hasta restaurar el circuito y después solo con el agua que le llega (C03.01, C03.04, §9.7).
    /// </summary>
    public class Spinner : MonoBehaviour
    {
        [Tooltip("Gira a partir de este hito; vacío = siempre.")]
        [SerializeField] string requiredFlag;
        [SerializeField] Vector3 degreesPerSecond = new Vector3(40f, 0f, 0f);
        [Tooltip("Giro antes del hito (cero = quieta).")]
        [SerializeField] Vector3 degreesBeforeFlag;

        void Update()
        {
            bool reached = string.IsNullOrEmpty(requiredFlag) || GameState.Reached(requiredFlag);
            transform.Rotate((reached ? degreesPerSecond : degreesBeforeFlag) * Time.deltaTime, Space.Self);
        }
    }
}
