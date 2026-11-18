using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Efectos del Jardín Último: materiales de agua quieta, agua que cae, vidrio y resplandor, los pétalos
    /// que giran alrededor de la cervatilla, las chispas de luz y las hojas de arce que caen de las copas.
    /// Todo con semilla fija: la escena sale igual en cada construcción.
    /// </summary>
    public static partial class SandboxBuilder
    {
        // Copas que sueltan hojas: árbol, centro de la copa (en su espacio), radio, media altura y hojas por segundo.
        static readonly List<(Transform tree, Vector3 crown, float radius, float half, float rate)> jardinLeafSources =
            new List<(Transform, Vector3, float, float, float)>();

        static Material JardinSpecialMaterial(string name, string shaderName, System.Action<Material> setup)
        {
            if (!AssetDatabase.IsValidFolder(JardinMaterialFolder)) AssetDatabase.CreateFolder(Root + "/Materials", "Jardin");
            string path = $"{JardinMaterialFolder}/{name}.mat";
            Shader shader = Shader.Find(shaderName);
            if (shader == null)
            {
                Debug.LogError($"[El Bosque] Jardín: no se encontró el shader {shaderName}");
                return null;
            }
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }
            else if (material.shader != shader)
            {
                material.shader = shader;
            }
            setup(material);
            EditorUtility.SetDirty(material);
            return material;
        }

        /// <summary>Agua quieta: verde azulada y honda, con el cielo del atardecer reflejado a manchas.</summary>
        static Material JardinPondMaterial() => JardinSpecialMaterial("Agua quieta", "ElBosque/Estanque", m =>
        {
            // El agua del concepto es oscura y parda, con el atardecer encima: (139, 97, 87) de media.
            m.SetColor("_BaseColor", new Color(0.36f, 0.5f, 0.5f));
            m.SetColor("_DeepColor", new Color(0.18f, 0.27f, 0.3f));
            m.SetColor("_RippleColor", new Color(0.92f, 0.8f, 0.72f));
            m.SetColor("_SkyColor", new Color(1f, 0.62f, 0.46f));
            m.SetFloat("_Fall", 0f);
            m.SetFloat("_Speed", 0.5f);
            m.SetFloat("_Scale", 1f);
            m.SetFloat("_Sparkle", 0.5f);
            m.SetColor("_ShadeColor", new Color(0.6f, 0.5f, 0.62f));
            m.SetFloat("_LightAmount", 0.9f);
        });

        /// <summary>Agua que cae: chorros de la fuente y cascada.</summary>
        static Material JardinFallMaterial() => JardinSpecialMaterial("Agua que cae", "ElBosque/Estanque", m =>
        {
            m.SetColor("_RippleColor", new Color(0.72f, 0.88f, 0.92f));
            m.SetColor("_FoamColor", new Color(0.97f, 0.98f, 1f));
            m.SetFloat("_Fall", 1f);
            m.SetFloat("_Speed", 0.8f);
            m.SetFloat("_Scale", 1f);
            m.SetColor("_ShadeColor", new Color(0.7f, 0.66f, 0.74f));
            m.SetFloat("_LightAmount", 0.45f);
        });

        static Material JardinGlassMaterial() => JardinSpecialMaterial("Vidrio del invernadero", "ElBosque/Cristal", m =>
        {
            // Vidrio encendido por dentro: en el concepto los paños son ámbar, no azulados.
            m.SetColor("_BaseColor", new Color(1f, 0.66f, 0.4f));
            m.SetFloat("_Alpha", 0.36f);
            m.SetFloat("_EdgeAlpha", 0.6f);
            m.SetColor("_GlowColor", new Color(1f, 0.52f, 0.16f));
            m.SetFloat("_Glow", 1.25f);
            m.SetFloat("_Streaks", 0.35f);
            m.renderQueue = (int)RenderQueue.Transparent;
        });

        static Material JardinGlowMaterial() => JardinSpecialMaterial("Resplandor", "ElBosque/Resplandor", m =>
        {
            m.SetColor("_Color", Color.white);
            m.SetFloat("_Power", 2f);
            m.renderQueue = (int)RenderQueue.Transparent + 10;
        });

        /// <summary>Halo grande y suave. El color de una partícula no pasa de 1: el brillo de más lo pone el tinte.</summary>
        static Material JardinHaloMaterial() => JardinSpecialMaterial("Halo", "ElBosque/Resplandor", m =>
        {
            m.SetColor("_Color", new Color(2.6f, 2.6f, 2.6f, 1f));
            m.SetFloat("_Power", 2.2f);
            m.renderQueue = (int)RenderQueue.Transparent + 9;
        });

        static ParticleSystem JardinParticles(Transform parent, string name, Vector3 position, uint seed)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = position;
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            ps.useAutoRandomSeed = false;
            ps.randomSeed = seed;
            var renderer = go.GetComponent<ParticleSystemRenderer>();
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            renderer.lightProbeUsage = LightProbeUsage.Off;
            renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
            return ps;
        }

        static Gradient FadeInOut(float fadeIn, float fadeOut)
        {
            var fade = new Gradient();
            fade.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, fadeIn), new GradientAlphaKey(1f, fadeOut), new GradientAlphaKey(0f, 1f) });
            return fade;
        }

        /// <summary>Vaivén (y latido de una luz) con Mission.Hover.</summary>
        static void AddHover(GameObject target, float height, float period, float phase, Light pulse = null, float pulseAmount = 0.15f)
        {
            var hover = target.AddComponent<ElBosque.Mission.Hover>();
            SetFloat(hover, "height", height);
            SetFloat(hover, "period", period);
            SetFloat(hover, "phase", phase);
            SetFloat(hover, "pulseAmount", pulseAmount);
            if (pulse != null) SetRef(hover, "pulse", pulse);
        }

        /// <summary>Halo fijo: una sola partícula aditiva que mira siempre a la cámara.</summary>
        static void BuildHalo(Transform parent, string name, Vector3 position, float size, Color color)
        {
            ParticleSystem ps = JardinParticles(parent, name, position, 1);
            var main = ps.main;
            main.duration = 1f;
            main.loop = false;
            main.startLifetime = 1e8f;
            main.startSpeed = 0f;
            main.startSize = size;
            main.startColor = color;
            main.maxParticles = 1;
            main.playOnAwake = true;
            main.cullingMode = ParticleSystemCullingMode.AlwaysSimulate;
            var emission = ps.emission;
            emission.rateOverTime = 0f;
            emission.SetBursts(new[] { new ParticleSystem.Burst(0f, 1) });
            var shape = ps.shape;
            shape.enabled = false;
            var renderer = ps.GetComponent<ParticleSystemRenderer>();
            renderer.renderMode = ParticleSystemRenderMode.Billboard;
            renderer.sharedMaterial = JardinHaloMaterial();
            renderer.maxParticleSize = 2f;
        }

        /// <summary>Motas de luz que suben despacio y se apagan.</summary>
        static void BuildSparkles(Transform parent, string name, Vector3 center, float radius, float height, int count, Color color, uint seed)
        {
            ParticleSystem ps = JardinParticles(parent, name, center, seed);
            var main = ps.main;
            main.duration = 4f;
            main.loop = true;
            main.prewarm = true;
            main.startLifetime = new ParticleSystem.MinMaxCurve(2f, 4f);
            main.startSpeed = 0f;
            main.startSize = new ParticleSystem.MinMaxCurve(0.09f, 0.2f);
            main.startColor = new Color(color.r * 1.6f, color.g * 1.6f, color.b * 1.6f, 1f);
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.maxParticles = count * 2;
            main.cullingMode = ParticleSystemCullingMode.Pause;
            var emission = ps.emission;
            emission.rateOverTime = count / 3f;
            var shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Sphere;
            shape.radius = radius;
            shape.scale = new Vector3(1f, Mathf.Max(height / Mathf.Max(radius, 0.01f), 0.2f), 1f);
            var velocity = ps.velocityOverLifetime;
            velocity.enabled = true;
            velocity.space = ParticleSystemSimulationSpace.World;
            velocity.x = new ParticleSystem.MinMaxCurve(-0.06f, 0.06f);
            velocity.y = new ParticleSystem.MinMaxCurve(0.08f, 0.3f);
            velocity.z = new ParticleSystem.MinMaxCurve(-0.06f, 0.06f);
            var fade = ps.colorOverLifetime;
            fade.enabled = true;
            fade.color = new ParticleSystem.MinMaxGradient(FadeInOut(0.2f, 0.6f));
            var renderer = ps.GetComponent<ParticleSystemRenderer>();
            renderer.renderMode = ParticleSystemRenderMode.Billboard;
            renderer.sharedMaterial = JardinGlowMaterial();
        }

        /// <summary>Halo dorado, chispas y los pétalos rosas que dan vueltas alrededor de la cervatilla.</summary>
        static void BuildFawnEffects(Transform fawn)
        {
            BuildHalo(fawn, "Halo", new Vector3(0f, 0.85f, 0f), 3.8f, new Color(0.62f, 0.4f, 0.17f, 1f));
            BuildSparkles(fawn, "Chispas", new Vector3(0f, 0.9f, 0f), 1.1f, 1f, 22, new Color(1f, 0.8f, 0.4f), 211);

            ParticleSystem ps = JardinParticles(fawn, "Pétalos", new Vector3(0f, 0.95f, 0f), 977);
            var main = ps.main;
            main.duration = 8f;
            main.loop = true;
            main.prewarm = true;
            main.startLifetime = new ParticleSystem.MinMaxCurve(5f, 8f);
            main.startSpeed = 0f;
            main.startSize = new ParticleSystem.MinMaxCurve(0.2f, 0.32f);
            main.startRotation3D = true;
            main.startRotationX = new ParticleSystem.MinMaxCurve(0f, 2f * Mathf.PI);
            main.startRotationY = new ParticleSystem.MinMaxCurve(0f, 2f * Mathf.PI);
            main.startRotationZ = new ParticleSystem.MinMaxCurve(0f, 2f * Mathf.PI);
            main.startColor = new ParticleSystem.MinMaxGradient(new Color(1f, 0.42f, 0.62f), new Color(1f, 0.72f, 0.8f));
            main.simulationSpace = ParticleSystemSimulationSpace.Local;
            main.maxParticles = 32;
            main.cullingMode = ParticleSystemCullingMode.Pause;
            var emission = ps.emission;
            emission.rateOverTime = 3.6f;
            // Un aro horizontal alrededor de la cervatilla.
            var shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Circle;
            shape.radius = 1.15f;
            shape.radiusThickness = 0.25f;
            shape.rotation = new Vector3(90f, 0f, 0f);
            var velocity = ps.velocityOverLifetime;
            velocity.enabled = true;
            velocity.space = ParticleSystemSimulationSpace.Local;
            velocity.orbitalX = new ParticleSystem.MinMaxCurve(0f, 0f);
            velocity.orbitalY = new ParticleSystem.MinMaxCurve(0.5f, 0.75f);
            velocity.orbitalZ = new ParticleSystem.MinMaxCurve(0f, 0f);
            velocity.radial = new ParticleSystem.MinMaxCurve(0f, 0f);
            velocity.y = new ParticleSystem.MinMaxCurve(-0.08f, 0.18f);
            velocity.x = new ParticleSystem.MinMaxCurve(0f, 0f);
            velocity.z = new ParticleSystem.MinMaxCurve(0f, 0f);
            var rotation = ps.rotationOverLifetime;
            rotation.enabled = true;
            rotation.separateAxes = true;
            rotation.x = new ParticleSystem.MinMaxCurve(-2f, 2f);
            rotation.y = new ParticleSystem.MinMaxCurve(-1.5f, 1.5f);
            rotation.z = new ParticleSystem.MinMaxCurve(-1f, 1f);
            var fade = ps.colorOverLifetime;
            fade.enabled = true;
            fade.color = new ParticleSystem.MinMaxGradient(FadeInOut(0.12f, 0.8f));
            var sheet = ps.textureSheetAnimation;
            sheet.enabled = true;
            sheet.mode = ParticleSystemAnimationMode.Grid;
            sheet.numTilesX = 1;
            sheet.numTilesY = LeafShapes;
            sheet.animation = ParticleSystemAnimationType.SingleRow;
            sheet.rowMode = ParticleSystemAnimationRowMode.Custom;
            sheet.rowIndex = 0;
            sheet.frameOverTime = new ParticleSystem.MinMaxCurve(0f);
            var renderer = ps.GetComponent<ParticleSystemRenderer>();
            renderer.renderMode = ParticleSystemRenderMode.Mesh;
            renderer.mesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            renderer.alignment = ParticleSystemRenderSpace.World;
            renderer.sharedMaterial = LeafMaterial(LeafMaterialPath, LeafTexture(), transparent: true);
        }

        /// <summary>Rojo, naranja y oro de los arces: los colores de las hojas que caen.</summary>
        static Gradient JardinLeafColors()
        {
            var gradient = new Gradient();
            gradient.SetKeys(new[]
            {
                new GradientColorKey(new Color(0.78f, 0.16f, 0.12f), 0f),
                new GradientColorKey(new Color(0.92f, 0.3f, 0.12f), 0.22f),
                new GradientColorKey(new Color(0.97f, 0.5f, 0.12f), 0.48f),
                new GradientColorKey(new Color(0.99f, 0.68f, 0.18f), 0.74f),
                new GradientColorKey(new Color(1f, 0.82f, 0.3f), 1f),
            }, new[] { new GradientAlphaKey(1f, 0f), new GradientAlphaKey(1f, 1f) });
            return gradient;
        }

        /// <summary>Hojas de arce que caen de las copas del jardín (las que registró JardinTree).</summary>
        static void BuildJardinFallingLeaves()
        {
            if (jardinLeafSources.Count == 0) return;
            Material falling = LeafMaterial(LeafMaterialPath, LeafTexture(), transparent: true);
            Gradient colors = JardinLeafColors();
            Mesh quad = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            int decor = LayerMask.NameToLayer(Rendimiento.DecorLayer);
            int total = 0;
            for (int i = 0; i < jardinLeafSources.Count; i++)
            {
                var (tree, crown, radius, half, rate) = jardinLeafSources[i];
                float life = Mathf.Max(3f, crown.y / LeafFallSpeed);
                var source = new LeafSource
                {
                    Parent = tree, Center = crown, Radius = radius, HalfHeight = half, Rate = rate, Life = life,
                    Cap = Mathf.CeilToInt(rate * life * 1.25f) + 1,
                };
                total += source.Cap;
                LeafEmitter(source, (uint)(9103 + i * 7919), quad, falling, colors, decor);
                // Hojas grandes de arce, como las del concepto.
                ParticleSystem ps = tree.GetChild(tree.childCount - 1).GetComponent<ParticleSystem>();
                var main = ps.main;
                main.startSize = new ParticleSystem.MinMaxCurve(0.24f, 0.4f);
                var sheet = ps.textureSheetAnimation;
                sheet.rowMode = ParticleSystemAnimationRowMode.Custom;
                sheet.rowIndex = LeafShapes - 1;
            }
            Debug.Log($"[El Bosque] Jardín: {jardinLeafSources.Count} copas sueltan hojas ({total} partículas como máximo)");
        }
    }
}
