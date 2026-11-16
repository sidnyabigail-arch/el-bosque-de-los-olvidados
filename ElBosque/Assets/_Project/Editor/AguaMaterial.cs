using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Material del agua en movimiento (Shaders/Agua.shader): río turquesa de los conceptos, con trazos que
    /// bajan con la corriente, espuma en las orillas y rápidos blancos donde cae. Sirve igual para la cinta
    /// del río (que trae la corriente en sus UV, SandboxBuilder.BuildWater) y para las cajas de Unity del canal
    /// del molino y de la caída sobre la rueda, que corren a lo largo de su eje Z local (o X si es mucho más
    /// largo) y hacen espuma cuanto más bajan. Es otro archivo que "Agua.mat": Mat() lo devolvería a Dibujo.
    /// </summary>
    public static class AguaMaterial
    {
        public const string AssetPath = "Assets/_Project/Materials/Greybox/Agua en movimiento.mat";

        /// <summary>Cuántas veces más deprisa corre el agua en las caídas (rápidos de la loma, lámina de la rueda).</summary>
        public const float CascadeSpeedUp = 3.5f;

        public static Material Get()
        {
            Shader shader = Shader.Find("ElBosque/Agua");
            if (shader == null)
            {
                Debug.LogError("[El Bosque] No se encontró el shader ElBosque/Agua (Shaders/Agua.shader)");
                return null;
            }
            var material = AssetDatabase.LoadAssetAtPath<Material>(AssetPath);
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, AssetPath);
            }
            else if (material.shader != shader)
            {
                material.shader = shader;
            }
            // Turquesa de la orilla, azul verdoso hondo en el centro, crestas claras y espuma casi blanca: algo
            // más frío que el concepto, porque la luz de la tarde lo calienta.
            material.SetColor("_BaseColor", new Color(0.24f, 0.55f, 0.62f));
            material.SetColor("_DeepColor", new Color(0.1f, 0.32f, 0.44f));
            material.SetColor("_DarkColor", new Color(0.07f, 0.24f, 0.34f));
            material.SetColor("_CrestColor", new Color(0.52f, 0.8f, 0.88f));
            material.SetColor("_FoamColor", new Color(0.92f, 0.96f, 0.97f));
            material.SetColor("_SkyColor", new Color(0.72f, 0.82f, 0.9f));
            material.SetColor("_ShadeColor", new Color(0.6f, 0.5f, 0.62f));
            material.SetFloat("_FlowSpeed", 0.7f);
            material.SetFloat("_CascadeSpeed", CascadeSpeedUp);
            material.SetFloat("_StreakAmount", 0.5f);
            material.SetFloat("_BankFoam", 0.18f);
            material.SetFloat("_Sparkle", 0.6f);
            material.SetFloat("_LightAmount", 0.7f);
            EditorUtility.SetDirty(material);
            return material;
        }
    }
}
