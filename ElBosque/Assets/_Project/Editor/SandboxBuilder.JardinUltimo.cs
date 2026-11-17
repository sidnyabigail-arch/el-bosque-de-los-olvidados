using System;
using System.Collections.Generic;
using ElBosque.Cameras;
using ElBosque.Interaction;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Jardín Último: santuario de otoño alrededor de una fuente, construido como escena autónoma a partir de
    /// Art/Regions/conceptos-v1/02-jardin-ultimo-atardecer.png. Conserva el mismo gato, cámara, materiales,
    /// controles y reacción de vegetación de Valdara, pero no comparte su terreno ni sus IDs de misión.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string JardinUltimoPath = Root + "/Scenes/JardinUltimo.unity";
        const string JardinMaterialFolder = Root + "/Materials/JardinUltimo";
        const string JardinGlassPath = JardinMaterialFolder + "/Cristal del invernadero.mat";
        static readonly Vector3 JardinSpawn = new Vector3(0f, 0f, -23f);

        static Material jardinLeaf;
        static Material jardinLeafDark;
        static Material jardinFlowerPink;
        static Material jardinFlowerGold;
        static Material jardinFlowerCoral;
        static Material jardinTrunk;
        static Material jardinStone;
        static Material jardinStoneLight;
        static Material jardinPath;
        static Material jardinPathEdge;
        static Material jardinGold;

        [MenuItem("El Bosque/Construir Jardín Último")]
        public static void BuildJardinUltimo()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Ids = "jardin-ultimo";
            channels.Clear();
            placedTrees.Clear();
            kitMaterialCache.Clear();
            PixelArt.SetupRenderer();

            BuildLighting();
            Light sun = GameObject.Find("Sol (tarde)")?.GetComponent<Light>();
            if (sun != null)
            {
                sun.color = new Color(1f, 0.62f, 0.38f);
                sun.intensity = 1.15f;
                sun.transform.rotation = Quaternion.Euler(38f, -42f, 0f);
            }
            RenderSettings.ambientSkyColor = new Color(0.32f, 0.2f, 0.3f);
            RenderSettings.ambientEquatorColor = new Color(0.55f, 0.3f, 0.24f);
            RenderSettings.ambientGroundColor = new Color(0.16f, 0.09f, 0.08f);

            GameObject cat = BuildCat(JardinSpawn, 0f);
            Camera camera = BuildCamera(cat.transform);
            camera.farClipPlane = 170f;
            BuildAtmosphere(camera);
            Interactor interactor = WireCat(cat, camera.transform);
            CameraDirector director = BuildDirector(camera, cat);
            AddCatCombat(cat, director);
            AddResonance(cat, director);
            AddCatAnimation(cat);
            BuildSystems(cat.GetComponent<PlayerInputReader>(), interactor, director, camera);

            Transform world = new GameObject("Mundo").transform;
            BuildJardinTerrain(world);
            BuildJardinPaths(world);
            BuildJardinStructures(world);
            BuildJardinTrees(world);
            BuildJardinDecor(world);
            BuildJardinReviewCamera(world);
            Rendimiento.Apply(world);

            EditorSceneManager.SaveScene(scene, JardinUltimoPath);
            RegisterScenes();
            AssetDatabase.SaveAssets();
            Debug.Log($"[El Bosque] Jardín Último construido en {JardinUltimoPath}");
        }

        static Material JardinMat(string suffix, Color color, bool emissive = false)
        {
            return Mat($"Jardín {suffix}", color, emissive);
        }

        static Material JardinVegetation(string suffix, Color color, string swayName)
        {
            Material material = JardinMat(suffix, color);
            Viento.Configure(material, swayName);
            return material;
        }

        static void JardinMaterials()
        {
            jardinLeaf ??= JardinVegetation("Copa otoñal", new Color(0.68f, 0.23f, 0.12f), "Copa");
            jardinLeafDark ??= JardinVegetation("Copa otoñal oscura", new Color(0.38f, 0.12f, 0.12f), "Copa");
            jardinFlowerPink ??= JardinVegetation("Flores rosas", new Color(0.92f, 0.31f, 0.48f), "Flor rosa");
            jardinFlowerGold ??= JardinVegetation("Flores doradas", new Color(1f, 0.62f, 0.13f), "Flor amarilla");
            jardinFlowerCoral ??= JardinVegetation("Flores coral", new Color(0.95f, 0.24f, 0.2f), "Flor rosa");
            jardinTrunk ??= JardinVegetation("Corteza otoñal", new Color(0.3f, 0.12f, 0.08f), "Corteza de árbol");
            jardinStone ??= JardinMat("Piedra cálida", new Color(0.55f, 0.32f, 0.28f));
            jardinStoneLight ??= JardinMat("Piedra rosada", new Color(0.78f, 0.49f, 0.39f));
            jardinPath ??= JardinMat("Sendero de ladrillo", new Color(0.74f, 0.42f, 0.3f));
            jardinPathEdge ??= JardinMat("Borde del sendero", new Color(0.38f, 0.2f, 0.18f));
            jardinGold ??= JardinMat("Luz del santuario", new Color(1f, 0.53f, 0.12f), emissive: true);
        }

        static Material JardinGlass()
        {
            if (!AssetDatabase.IsValidFolder(JardinMaterialFolder))
            {
                if (!AssetDatabase.IsValidFolder(Root + "/Materials")) AssetDatabase.CreateFolder(Root, "Materials");
                AssetDatabase.CreateFolder(Root + "/Materials", "JardinUltimo");
            }
            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            Material material = AssetDatabase.LoadAssetAtPath<Material>(JardinGlassPath);
            if (material == null)
            {
                material = new Material(shader) { name = "Cristal del invernadero" };
                AssetDatabase.CreateAsset(material, JardinGlassPath);
            }
            material.shader = shader;
            material.SetFloat("_Surface", 1f);
            material.SetFloat("_Blend", 0f);
            material.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
            material.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
            material.SetFloat("_ZWrite", 0f);
            material.SetColor("_BaseColor", new Color(0.48f, 0.72f, 0.57f, 0.22f));
            material.SetColor("_EmissionColor", new Color(0.22f, 0.5f, 0.32f, 0.08f));
            material.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            material.renderQueue = (int)RenderQueue.Transparent;
            EditorUtility.SetDirty(material);
            return material;
        }

        static void BuildJardinTerrain(Transform world)
        {
            JardinMaterials();
            Transform terrain = Group("Terreno del jardín", world);
            Box("Suelo", terrain, new Vector3(0f, -0.1f, 0f), new Vector3(56f, 0.2f, 50f), JardinMat("Hierba", new Color(0.28f, 0.22f, 0.14f)));

            Transform bounds = Group("Límites del jardín", world);
            WallChain("Límite sur", bounds, new[] { new Vector3(-28f, 0f, -25f), new Vector3(28f, 0f, -25f) }, 1f, 4f);
            WallChain("Límite oeste", bounds, new[] { new Vector3(-28f, 0f, -25f), new Vector3(-28f, 0f, 25f) }, 1f, 4f);
            WallChain("Límite norte", bounds, new[] { new Vector3(-28f, 0f, 25f), new Vector3(28f, 0f, 25f) }, 1f, 4f);
            WallChain("Límite este", bounds, new[] { new Vector3(28f, 0f, 25f), new Vector3(28f, 0f, -25f) }, 1f, 4f);

            // Arroyo estrecho al este: es agua real dibujada con el shader animado del proyecto y dos puentes
            // bajos que devuelven la ruta al anillo central.
            Transform creek = Group("Arroyo oriental", world);
            GameObject water = Primitive(PrimitiveType.Cube, "Agua", creek, new Vector3(22f, 0.02f, 1f), new Vector3(2.8f, 0.04f, 42f), AguaMaterial.Get());
            UnityEngine.Object.DestroyImmediate(water.GetComponent<Collider>());
            Part(PrimitiveType.Cylinder, "Remanso", creek, new Vector3(20.2f, 0.035f, 9f), new Vector3(5.4f, 0.02f, 5.4f), AguaMaterial.Get());
            for (int i = 0; i < 2; i++)
            {
                float z = -9f + i * 18f;
                Box($"Puente del arroyo {i + 1}", world, new Vector3(22f, 0.22f, z), new Vector3(4.8f, 0.42f, 2.6f), jardinStoneLight, 90f);
                for (int side = -1; side <= 1; side += 2)
                    Part(PrimitiveType.Cube, "Baranda del arroyo", world, new Vector3(22f + side * 2f, 0.85f, z), new Vector3(0.14f, 0.9f, 2.8f), jardinStone);
            }
        }

        static void BuildJardinPaths(Transform world)
        {
            Transform paths = Group("Senderos del jardín", world);
            Part(PrimitiveType.Cylinder, "Plaza circular", paths, new Vector3(0f, 0.012f, 0f), new Vector3(20f, 0.025f, 20f), jardinPath);
            JardinArcPath(paths, 10.8f, -180f, 180f, 2.4f);
            JardinPath(paths, new Vector3(0f, 0f, -24f), new Vector3(0f, 0f, -10f), 2.7f);
            JardinPath(paths, new Vector3(0f, 0f, 10f), new Vector3(0f, 0f, 18.2f), 2.6f);
            JardinPath(paths, new Vector3(-8f, 0f, 2f), new Vector3(-15f, 0f, 6f), 2.2f);
            JardinPath(paths, new Vector3(-8f, 0f, -5f), new Vector3(-15.5f, 0f, -8f), 2.1f);
            JardinPath(paths, new Vector3(8f, 0f, 3f), new Vector3(16f, 0f, 7f), 2.1f);
            JardinPath(paths, new Vector3(9f, 0f, -4f), new Vector3(16f, 0f, -10f), 2.1f);
            JardinPath(paths, new Vector3(11f, 0f, 0f), new Vector3(19.8f, 0f, 0f), 1.8f);
            JardinPath(paths, new Vector3(19.8f, 0f, -9f), new Vector3(19.8f, 0f, -12f), 1.6f);
            JardinArcPath(paths, 16.8f, -140f, 140f, 1.8f);
        }

        static void JardinPath(Transform parent, Vector3 a, Vector3 b, float width)
        {
            Strip("Borde del sendero", parent, a, b, width + 0.34f, jardinPathEdge, 0.006f);
            Strip("Sendero", parent, a, b, width, jardinPath, 0.009f);
        }

        static void JardinArcPath(Transform parent, float radius, float start, float end, float width)
        {
            int segments = Mathf.Max(10, Mathf.CeilToInt(Mathf.Abs(end - start) / 14f));
            Vector3 previous = new Vector3(Mathf.Cos(start * Mathf.Deg2Rad) * radius, 0f, Mathf.Sin(start * Mathf.Deg2Rad) * radius);
            for (int i = 1; i <= segments; i++)
            {
                float angle = Mathf.Lerp(start, end, i / (float)segments) * Mathf.Deg2Rad;
                Vector3 next = new Vector3(Mathf.Cos(angle) * radius, 0f, Mathf.Sin(angle) * radius);
                JardinPath(parent, previous, next, width);
                previous = next;
            }
        }

        static void BuildJardinStructures(Transform world)
        {
            BuildJardinFountain(world);
            BuildJardinGreenhouse(world);
            BuildJardinTerrace(world);
            BuildJardinSideGardens(world);
            BuildJardinAnchor(world);
            BuildJardinEntrance(world);
            BuildJardinLamps(world);
        }

        static void BuildJardinFountain(Transform world)
        {
            Transform fountain = Group("Fuente central", world);
            GameObject basin = Primitive(PrimitiveType.Cylinder, "Cuenca", fountain, new Vector3(0f, 0.22f, 0f), new Vector3(8f, 0.22f, 8f), jardinStoneLight);
            basin.GetComponent<Collider>().isTrigger = false;
            Part(PrimitiveType.Cylinder, "Agua de la fuente", fountain, new Vector3(0f, 0.48f, 0f), new Vector3(6.8f, 0.025f, 6.8f), AguaMaterial.Get());
            Primitive(PrimitiveType.Cylinder, "Pedestal", fountain, new Vector3(0f, 0.95f, 0f), new Vector3(2.2f, 0.95f, 2.2f), jardinStone);
            Part(PrimitiveType.Cylinder, "Luz de la fuente", fountain, new Vector3(0f, 1.92f, 0f), new Vector3(1.45f, 0.025f, 1.45f), jardinGold);
            JardinDeer(fountain, new Vector3(0f, 1.9f, 0f), 1.05f, glow: true);
            for (int i = 0; i < 8; i++)
            {
                float angle = i * 45f * Mathf.Deg2Rad;
                Vector3 p = new Vector3(Mathf.Cos(angle) * 4.1f, 0.54f, Mathf.Sin(angle) * 4.1f);
                Part(PrimitiveType.Sphere, "Flor del agua", fountain, p, new Vector3(0.22f, 0.06f, 0.22f), i % 2 == 0 ? jardinFlowerPink : jardinFlowerGold);
            }
        }

        static void BuildJardinGreenhouse(Transform world)
        {
            Transform greenhouse = Group("Invernadero", world);
            greenhouse.localPosition = new Vector3(-16.5f, 0f, 6f);
            float w = 11f, d = 8f, h = 4f;
            Material frame = JardinMat("Marco del invernadero", new Color(0.35f, 0.15f, 0.1f));
            Material glass = JardinGlass();
            Box("Zócalo del invernadero", greenhouse, new Vector3(0f, 0.16f, 0f), new Vector3(w, 0.32f, d), jardinStone);
            foreach (float x in new[] { -w / 2f, w / 2f })
                foreach (float z in new[] { -d / 2f, d / 2f })
                    Part(PrimitiveType.Cube, "Pilar de cristal", greenhouse, new Vector3(x, h / 2f, z), new Vector3(0.22f, h, 0.22f), frame);
            for (int i = -2; i <= 2; i++)
            {
                float x = i * 2.15f;
                JardinGlassPanel(greenhouse, new Vector3(x, 2.1f, -d / 2f), new Vector3(2f, 3.6f, 0.035f), glass);
                JardinGlassPanel(greenhouse, new Vector3(x, 2.1f, d / 2f), new Vector3(2f, 3.6f, 0.035f), glass);
            }
            for (int i = -1; i <= 1; i++)
            {
                float z = i * 2.35f;
                JardinGlassPanel(greenhouse, new Vector3(-w / 2f, 2.1f, z), new Vector3(0.035f, 3.6f, 2.1f), glass);
                JardinGlassPanel(greenhouse, new Vector3(w / 2f, 2.1f, z), new Vector3(0.035f, 3.6f, 2.1f), glass);
            }
            Part(PrimitiveType.Cube, "Cumbrera", greenhouse, new Vector3(0f, h + 0.35f, 0f), new Vector3(w + 0.4f, 0.18f, 0.22f), frame);
            for (int i = -2; i <= 2; i++)
                Part(PrimitiveType.Cube, "Viga del techo", greenhouse, new Vector3(i * 2.1f, h + 0.2f, 0f), new Vector3(0.13f, 0.13f, d + 0.3f), frame, Quaternion.Euler(0f, 0f, i % 2 == 0 ? 25f : -25f));
            JardinGlassPanel(greenhouse, new Vector3(0f, h + 0.18f, -2.15f), new Vector3(w, 0.035f, 4f), glass, Quaternion.Euler(25f, 0f, 0f));
            JardinGlassPanel(greenhouse, new Vector3(0f, h + 0.18f, 2.15f), new Vector3(w, 0.035f, 4f), glass, Quaternion.Euler(-25f, 0f, 0f));
            for (int i = -2; i <= 2; i++)
            {
                JardinKit("Flores_Violetas", greenhouse, new Vector3(i * 1.7f, 0.35f, 0.8f), i * 17f, 0.7f, jardinFlowerPink);
                JardinKit("Flores_Blancas", greenhouse, new Vector3(i * 1.7f, 0.35f, -1f), i * 23f, 0.7f, jardinFlowerGold);
            }
            Box("Escalón del invernadero", greenhouse, new Vector3(0f, 0.12f, -4.25f), new Vector3(2.6f, 0.24f, 0.8f), jardinStoneLight);
        }

        static void JardinGlassPanel(Transform parent, Vector3 position, Vector3 scale, Material glass, Quaternion? rotation = null)
        {
            GameObject panel = Primitive(PrimitiveType.Cube, "Panel de cristal", parent, position, scale, glass, rotation);
            UnityEngine.Object.DestroyImmediate(panel.GetComponent<Collider>());
        }

        static void BuildJardinTerrace(Transform world)
        {
            Transform terrace = Group("Terraza de la Guardiana", world);
            terrace.localPosition = new Vector3(0f, 0f, 19.5f);
            Box("Plataforma ritual", terrace, new Vector3(0f, 0.6f, 0f), new Vector3(15f, 1.2f, 8.5f), jardinStone);
            for (int i = 0; i < 5; i++)
                Box("Escalón ritual", terrace, new Vector3(0f, 0.12f + i * 0.22f, -5.1f + i * 0.65f), new Vector3(6f, 0.24f, 0.75f), jardinStoneLight);
            Part(PrimitiveType.Cylinder, "Círculo de raíces", terrace, new Vector3(0f, 1.23f, 0.7f), new Vector3(12f, 0.02f, 6.2f), jardinPath);
            foreach (float x in new[] { -5f, 0f, 5f }) JardinRootAltar(terrace, new Vector3(x, 1.25f, 0.75f));
            JardinDeer(terrace, new Vector3(8.2f, 1.25f, 1.3f), 1.4f, glow: true);
            for (int i = 0; i < 7; i++)
                JardinKit(i % 2 == 0 ? "Flores_Violetas" : "Flores_Blancas", terrace, new Vector3(-6.2f + i * 2f, 1.25f, 3.1f), i * 21f, 0.8f, i % 2 == 0 ? jardinFlowerPink : jardinFlowerGold);
        }

        static void JardinRootAltar(Transform parent, Vector3 position)
        {
            Part(PrimitiveType.Cylinder, "Altar de raíz", parent, position, new Vector3(2.8f, 0.12f, 2.8f), jardinStoneLight);
            Material root = JardinMat("Raíz blanca", new Color(0.95f, 0.78f, 0.7f), emissive: true);
            for (int i = 0; i < 4; i++)
            {
                float angle = i * 90f * Mathf.Deg2Rad;
                Vector3 p = position + new Vector3(Mathf.Cos(angle) * 0.65f, 0.3f, Mathf.Sin(angle) * 0.65f);
                Part(PrimitiveType.Capsule, "Raíz blanca", parent, p, new Vector3(0.12f, 0.75f, 0.12f), root, Quaternion.Euler(0f, 0f, Mathf.Sin(angle) * 45f));
            }
            Part(PrimitiveType.Sphere, "Núcleo de raíz", parent, position + Vector3.up * 1.1f, new Vector3(0.3f, 0.3f, 0.3f), jardinGold);
        }

        static void BuildJardinSideGardens(Transform world)
        {
            Transform left = Group("Jardín de la estatua oeste", world);
            left.localPosition = new Vector3(-17f, 0f, -8f);
            Part(PrimitiveType.Cylinder, "Plataforma de la estatua", left, Vector3.up * 0.12f, new Vector3(7f, 0.24f, 7f), jardinStoneLight);
            JardinStatue(left, new Vector3(0f, 0.25f, 0f), 1.1f);
            JardinKit("Arco_Rosas", left, new Vector3(0f, 0f, -3f), 180f, 1.25f, jardinFlowerPink);
            JardinKit("Flores_Blancas", left, new Vector3(-2.5f, 0f, 1.9f), 40f, 1.1f, jardinFlowerGold);
            JardinKit("Flores_Violetas", left, new Vector3(2.4f, 0f, 1.5f), 80f, 1.1f, jardinFlowerCoral);

            Transform right = Group("Jardín de la glorieta este", world);
            right.localPosition = new Vector3(17f, 0f, 7f);
            JardinKit("Arco_Rosas", right, new Vector3(0f, 0f, 1.2f), 90f, 1.35f, jardinFlowerCoral);
            Part(PrimitiveType.Cube, "Banco de la glorieta", right, new Vector3(0f, 0.28f, -1.2f), new Vector3(2.4f, 0.25f, 0.5f), jardinStone);
            JardinStatue(right, new Vector3(0f, 0f, 2.9f), 0.75f);
            for (int i = 0; i < 8; i++)
            {
                float angle = i * 45f * Mathf.Deg2Rad;
                JardinKit(i % 2 == 0 ? "Flores_Violetas" : "Flores_Blancas", right,
                    new Vector3(Mathf.Cos(angle) * 3f, 0f, 1.8f + Mathf.Sin(angle) * 2.3f), i * 13f, 0.9f,
                    i % 2 == 0 ? jardinFlowerPink : jardinFlowerGold);
            }
        }

        static void JardinStatue(Transform parent, Vector3 position, float scale)
        {
            Material stone = JardinMat("Estatua crema", new Color(0.83f, 0.6f, 0.49f));
            Part(PrimitiveType.Capsule, "Cuerpo de estatua", parent, position + Vector3.up * (0.7f * scale), new Vector3(0.38f * scale, 0.65f * scale, 0.32f * scale), stone);
            Part(PrimitiveType.Sphere, "Cabeza de estatua", parent, position + Vector3.up * (1.55f * scale), Vector3.one * (0.45f * scale), stone);
            Part(PrimitiveType.Capsule, "Oreja izquierda", parent, position + new Vector3(-0.22f, 1.9f, 0f) * scale, new Vector3(0.12f, 0.3f, 0.1f) * scale, stone, Quaternion.Euler(0f, 0f, -28f));
            Part(PrimitiveType.Capsule, "Oreja derecha", parent, position + new Vector3(0.22f, 1.9f, 0f) * scale, new Vector3(0.12f, 0.3f, 0.1f) * scale, stone, Quaternion.Euler(0f, 0f, 28f));
        }

        static void BuildJardinAnchor(Transform world)
        {
            Transform anchor = Group("Arraigo dorado", world);
            anchor.localPosition = new Vector3(15f, 0f, -10.5f);
            Primitive(PrimitiveType.Cylinder, "Base del arraigo", anchor, new Vector3(0f, 0.25f, 0f), new Vector3(5.5f, 0.25f, 5.5f), jardinStone);
            Part(PrimitiveType.Cylinder, "Anillo dorado", anchor, new Vector3(0f, 0.55f, 0f), new Vector3(2.6f, 0.08f, 2.6f), jardinGold);
            Part(PrimitiveType.Capsule, "Raíz luminosa", anchor, new Vector3(0f, 1.3f, 0f), new Vector3(0.24f, 1.2f, 0.24f), jardinGold, Quaternion.Euler(0f, 0f, 35f));
            Part(PrimitiveType.Sphere, "Núcleo dorado", anchor, new Vector3(0f, 2.45f, 0f), new Vector3(0.65f, 0.65f, 0.65f), jardinGold);
            var light = new GameObject("Luz del arraigo").AddComponent<Light>();
            light.transform.SetParent(anchor, false);
            light.transform.localPosition = new Vector3(0f, 1.7f, 0f);
            light.type = LightType.Point;
            light.color = new Color(1f, 0.42f, 0.12f);
            light.range = 7f;
            light.intensity = 2.4f;
        }

        static void BuildJardinEntrance(Transform world)
        {
            Transform entrance = Group("Entrada del jardín", world);
            entrance.localPosition = new Vector3(0f, 0f, -22f);
            JardinKit("Arco_Rosas", entrance, Vector3.zero, 0f, 1.7f, jardinFlowerCoral);
            for (int side = -1; side <= 1; side += 2)
            {
                JardinLamp(world, new Vector3(side * 3.2f, 0f, -21.7f));
                JardinKit("Flores_Blancas", entrance, new Vector3(side * 3.5f, 0f, 1.1f), side * 15f, 1.15f, jardinFlowerGold);
            }
        }

        static void BuildJardinLamps(Transform world)
        {
            foreach (Vector3 p in new[]
            {
                new Vector3(-8.6f, 0f, -7.5f), new Vector3(8.5f, 0f, -7.2f), new Vector3(-8.6f, 0f, 7.4f),
                new Vector3(8.7f, 0f, 7.5f), new Vector3(-4.2f, 0f, 14.5f), new Vector3(4.5f, 0f, 14.7f),
                new Vector3(-18.8f, 0f, -1.5f), new Vector3(16.4f, 0f, -1.5f), new Vector3(19.6f, 0f, 17f),
            }) JardinLamp(world, p);
        }

        static void JardinLamp(Transform parent, Vector3 position)
        {
            Transform lamp = Group("Farol del jardín", parent);
            lamp.localPosition = position;
            Part(PrimitiveType.Cylinder, "Poste del farol", lamp, new Vector3(0f, 0.85f, 0f), new Vector3(0.08f, 0.85f, 0.08f), jardinStone);
            JardinKit("Farol", lamp, Vector3.zero, position.x * 29f, 0.7f, null);
            var light = new GameObject("Luz cálida").AddComponent<Light>();
            light.transform.SetParent(lamp, false);
            light.transform.localPosition = new Vector3(0f, 1.65f, 0f);
            light.type = LightType.Point;
            light.color = new Color(1f, 0.48f, 0.18f);
            light.range = 5f;
            light.intensity = 1.35f;
        }

        static void BuildJardinTrees(Transform world)
        {
            Transform trees = Group("Arboleda otoñal", world);
            foreach (Vector3 p in new[]
            {
                new Vector3(-24f, 0f, -20f), new Vector3(-18f, 0f, -21f), new Vector3(-10f, 0f, -23f), new Vector3(10f, 0f, -22f),
                new Vector3(19f, 0f, -20f), new Vector3(25f, 0f, -13f), new Vector3(-25f, 0f, -5f), new Vector3(-25f, 0f, 10f),
                new Vector3(-25f, 0f, 21f), new Vector3(-17f, 0f, 22f), new Vector3(13f, 0f, 22f), new Vector3(23f, 0f, 22f),
                new Vector3(26f, 0f, 8f), new Vector3(25f, 0f, -1f), new Vector3(-8f, 0f, 24f), new Vector3(9f, 0f, 24f),
                new Vector3(-21f, 0f, 5f), new Vector3(22f, 0f, 14f), new Vector3(-21f, 0f, 15f), new Vector3(7f, 0f, -20f),
            }) JardinTree(trees, p, 0.9f + Mathf.Abs(Mathf.Sin(p.x * 1.2f + p.z)) * 0.45f, (Mathf.Abs(Mathf.RoundToInt(p.x + p.z)) % 3) == 0);
        }

        static void JardinTree(Transform parent, Vector3 position, float scale, bool dark)
        {
            Transform tree = Group("Árbol de otoño", parent);
            tree.localPosition = position;
            tree.gameObject.AddComponent<IsoOccluder>();
            Solid(Primitive(PrimitiveType.Cylinder, "Tronco", tree, new Vector3(0f, 1.25f * scale, 0f), new Vector3(0.45f * scale, 1.25f * scale, 0.45f * scale), null));
            GameObject visual = Kit(TreeVariants[Mathf.Abs(Mathf.RoundToInt(position.x * 7f + position.z * 13f)) % TreeVariants.Length], tree, Vector3.zero,
                (position.x * 37f + position.z * 53f) % 360f, scale);
            TintJardinKit(visual, jardinTrunk, dark ? jardinLeafDark : jardinLeaf, null);
        }

        static void BuildJardinDecor(Transform world)
        {
            Transform decor = Group("Decorado", world);
            var random = new System.Random(1207);
            for (int i = 0; i < 240; i++)
            {
                Vector3 p = new Vector3(-25f + (float)random.NextDouble() * 50f, 0f, -22f + (float)random.NextDouble() * 45f);
                if (!JardinOpen(p, 0.5f)) continue;
                string piece = i % 4 == 0 ? "Flores_Blancas" : (i % 3 == 0 ? "Flores_Violetas" : "Flores_Blancas");
                Material flower = i % 5 == 0 ? jardinFlowerCoral : (i % 2 == 0 ? jardinFlowerPink : jardinFlowerGold);
                JardinKit(piece, decor, p, (float)random.NextDouble() * 360f, 0.72f + (float)random.NextDouble() * 0.45f, flower);
            }
            for (int i = 0; i < 120; i++)
            {
                Vector3 p = new Vector3(-25f + (float)random.NextDouble() * 50f, 0f, -22f + (float)random.NextDouble() * 45f);
                if (!JardinOpen(p, 1.2f)) continue;
                JardinKit("Mata", decor, p, (float)random.NextDouble() * 360f, 0.75f + (float)random.NextDouble() * 0.55f, jardinLeafDark);
            }
            for (int i = 0; i < 32; i++)
            {
                float z = -19f + i * 1.25f;
                Vector3 p = new Vector3(20.3f + (float)random.NextDouble() * 2.8f, 0f, z);
                JardinKit("Juncos", decor, p, (float)random.NextDouble() * 360f, 0.9f + (float)random.NextDouble() * 0.4f, jardinFlowerGold);
            }
            for (int i = 0; i < 16; i++)
            {
                Vector3 p = new Vector3(-24f + (float)random.NextDouble() * 48f, 0f, -23f + (float)random.NextDouble() * 47f);
                if (!JardinOpen(p, 1.4f)) continue;
                JardinKit(i % 2 == 0 ? "Roca_A" : "Roca_B", decor, p, (float)random.NextDouble() * 360f, 0.7f + (float)random.NextDouble() * 0.6f, jardinStone);
            }
        }

        static bool JardinOpen(Vector3 p, float margin)
        {
            if (Mathf.Abs(p.x - 22f) < 3.3f + margin) return false;
            if (new Vector2(p.x, p.z).sqrMagnitude < (10.8f + margin) * (10.8f + margin)) return false;
            if ((p - new Vector3(-16.5f, 0f, 6f)).sqrMagnitude < (7.2f + margin) * (7.2f + margin)) return false;
            if ((p - new Vector3(0f, 0f, 19.5f)).sqrMagnitude < (8.2f + margin) * (8.2f + margin)) return false;
            if (p.z < -18f && Mathf.Abs(p.x) < 4.2f + margin) return false;
            if ((p - new Vector3(-17f, 0f, -8f)).sqrMagnitude < (4.6f + margin) * (4.6f + margin)) return false;
            if ((p - new Vector3(17f, 0f, 7f)).sqrMagnitude < (4.8f + margin) * (4.8f + margin)) return false;
            return true;
        }

        static GameObject JardinKit(string piece, Transform parent, Vector3 position, float yaw, float scale, Material overrideMaterial)
        {
            GameObject go = Kit(piece, parent, position, yaw, scale, shadows: false);
            if (overrideMaterial != null) TintJardinKit(go, null, null, overrideMaterial);
            return go;
        }

        static void TintJardinKit(GameObject go, Material trunk, Material leaf, Material flower)
        {
            foreach (Renderer renderer in go.GetComponentsInChildren<Renderer>())
            {
                Material[] materials = renderer.sharedMaterials;
                if (flower != null && trunk == null && leaf == null)
                {
                    for (int i = 0; i < materials.Length; i++) materials[i] = flower;
                    renderer.sharedMaterials = materials;
                    continue;
                }
                for (int i = 0; i < materials.Length; i++)
                {
                    string name = materials[i] != null ? materials[i].name.ToLowerInvariant() : string.Empty;
                    if (flower != null && name.Contains("flor")) materials[i] = flower;
                    else if (leaf != null && (name.Contains("copa") || name.Contains("seto") || name.Contains("mata") || name.Contains("junco"))) materials[i] = leaf;
                    else if (trunk != null && name.Contains("corteza")) materials[i] = trunk;
                }
                renderer.sharedMaterials = materials;
            }
        }

        static void JardinDeer(Transform parent, Vector3 position, float scale, bool glow)
        {
            Material ivory = JardinMat("Ciervo marfil", new Color(0.96f, 0.75f, 0.56f), glow);
            Part(PrimitiveType.Capsule, "Cuerpo del ciervo", parent, position + new Vector3(0f, 0.55f, 0f) * scale, new Vector3(0.75f, 0.38f, 0.4f) * scale, ivory, Quaternion.Euler(0f, 0f, 90f));
            Part(PrimitiveType.Capsule, "Cuello del ciervo", parent, position + new Vector3(0.35f, 1.15f, 0f) * scale, new Vector3(0.28f, 0.65f, 0.28f) * scale, ivory, Quaternion.Euler(0f, 0f, -18f));
            Part(PrimitiveType.Sphere, "Cabeza del ciervo", parent, position + new Vector3(0.62f, 1.7f, 0f) * scale, Vector3.one * (0.42f * scale), ivory);
            for (int side = -1; side <= 1; side += 2)
                for (int leg = 0; leg < 2; leg++)
                    Part(PrimitiveType.Capsule, "Pata del ciervo", parent, position + new Vector3(-0.32f + leg * 0.5f, 0.2f, side * 0.18f) * scale, new Vector3(0.1f, 0.38f, 0.1f) * scale, ivory);
            for (int side = -1; side <= 1; side += 2)
            {
                Part(PrimitiveType.Cube, "Astas del ciervo", parent, position + new Vector3(0.52f, 2.08f, side * 0.16f) * scale, new Vector3(0.08f, 0.6f, 0.08f) * scale, ivory, Quaternion.Euler(0f, 0f, side * 28f));
                Part(PrimitiveType.Cube, "Rama del asta", parent, position + new Vector3(0.34f, 2.3f, side * 0.2f) * scale, new Vector3(0.07f, 0.32f, 0.07f) * scale, ivory, Quaternion.Euler(0f, 0f, side * -42f));
            }
        }

        static void BuildJardinReviewCamera(Transform world)
        {
            var go = new GameObject("Vista de revisión del Jardín Último");
            go.transform.SetParent(world, false);
            Vector3 target = new Vector3(0f, 1.2f, 1.5f);
            go.transform.position = target + Quaternion.Euler(34f, 0f, 0f) * Vector3.back * 62f;
            go.transform.LookAt(target);
            var review = go.AddComponent<Camera>();
            review.fieldOfView = 35f;
            review.nearClipPlane = 1f;
            review.farClipPlane = 220f;
            review.enabled = false;
        }
    }
}
