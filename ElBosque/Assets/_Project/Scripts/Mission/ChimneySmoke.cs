using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Humo de una chimenea (H8): unas pocas bocanadas opacas que suben, crecen y se deshacen en bucle.
    /// Se mueven a saltos, como el resto de la animación dibujada, y el pase de bordes les da contorno.
    /// Solo es ambiente: no depende de ningún hito.
    /// </summary>
    public class ChimneySmoke : MonoBehaviour
    {
        [SerializeField] Transform[] puffs;
        [Tooltip("Metros que sube cada bocanada antes de deshacerse.")]
        [SerializeField] float rise = 1.7f;
        [SerializeField] float seconds = 4.5f;
        [Tooltip("Deriva del viento al final de la subida.")]
        [SerializeField] Vector3 drift = new Vector3(0.55f, 0f, 0.25f);
        [SerializeField] float size = 0.34f;
        [SerializeField] float framesPerSecond = 12f;

        void Update()
        {
            float time = Mathf.Floor(Time.time * framesPerSecond) / framesPerSecond;
            for (int i = 0; i < puffs.Length; i++)
            {
                float t = Mathf.Repeat(time / seconds + (float)i / puffs.Length, 1f);
                puffs[i].localPosition = Vector3.up * (rise * t) + drift * (t * t);
                puffs[i].localScale = Vector3.one * (size * (0.45f + 0.75f * t) * (1f - Mathf.SmoothStep(0.72f, 1f, t)));
            }
        }
    }
}
