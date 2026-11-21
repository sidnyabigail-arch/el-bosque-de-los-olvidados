using UnityEngine;

namespace ElBosque.Cameras
{
    /// <summary>
    /// Hace que lo dibujado con una foto ya iluminada (los árboles de recorte del bosque) siga la luz de la escena:
    /// la foto se tomó con la luz de la tarde, así que de noche o al amanecer se tiñe en la misma proporción en que
    /// cambian el sol y la luz ambiente respecto a aquella. Sin esto, de noche esos árboles seguirían de día.
    /// No toca los materiales: usa un bloque de propiedades por renderizador.
    /// </summary>
    public class BakedLightFollower : MonoBehaviour
    {
        static readonly int BaseColor = Shader.PropertyToID("_BaseColor");

        [SerializeField] Light sun;
        [SerializeField] Renderer[] renderers = new Renderer[0];
        [Tooltip("Tinte propio de estos objetos con la luz de referencia.")]
        [SerializeField] Color tint = Color.white;
        [Tooltip("Luz (lineal) con la que se tomaron las fotos: la da el constructor con Measure().")]
        [SerializeField] Vector3 reference = Vector3.one;

        MaterialPropertyBlock block;
        Vector3 applied = new Vector3(-1f, -1f, -1f);

        /// <summary>Luz que recibe el bosque en sombra, en lineal: mitad sol, mitad ambiente.</summary>
        public static Vector3 Measure(Light sun)
        {
            Color direct = sun != null ? sun.color.linear * sun.intensity : Color.black;
            Color ambient = RenderSettings.ambientEquatorColor.linear * 0.6f + RenderSettings.ambientSkyColor.linear * 0.4f;
            return new Vector3(direct.r * 0.5f + ambient.r, direct.g * 0.5f + ambient.g, direct.b * 0.5f + ambient.b);
        }

        void LateUpdate()
        {
            Vector3 now = Measure(sun);
            if ((now - applied).sqrMagnitude < 1e-6f) return;
            applied = now;
            Color linear = tint.linear;
            var color = new Color(
                linear.r * now.x / Mathf.Max(reference.x, 0.01f),
                linear.g * now.y / Mathf.Max(reference.y, 0.01f),
                linear.b * now.z / Mathf.Max(reference.z, 0.01f), 1f).gamma;
            block ??= new MaterialPropertyBlock();
            foreach (Renderer target in renderers)
            {
                if (target == null) continue;
                target.GetPropertyBlock(block);
                block.SetColor(BaseColor, color);
                target.SetPropertyBlock(block);
            }
        }
    }
}
