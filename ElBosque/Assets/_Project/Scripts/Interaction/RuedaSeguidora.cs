using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Rueda dentada que gira en el plano del muro (eje z) siguiendo a la vara de la palanca con la relación de dientes del
    /// piñón que va en ella (el engranaje grande del molino gira −½ y sigue engranando). Solo es dibujo: sin colisión ni
    /// estado propio.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class RuedaSeguidora : MonoBehaviour
    {
        [SerializeField] Transform referencia;
        [SerializeField] float proporcion = -.5f;

        void LateUpdate()
        {
            if (!referencia) return;
            float angulo = Mathf.DeltaAngle(0f, referencia.localEulerAngles.z);
            transform.localRotation = Quaternion.Euler(0f, 0f, angulo * proporcion);
        }
    }
}
