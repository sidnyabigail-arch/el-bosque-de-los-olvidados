using System.Collections.Generic;
using ElBosque.Cameras;
using ElBosque.Interaction;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Región C06 Pantano del Olvido. El agua ocupa el plano bajo y las pasarelas son el suelo recorrible.
    /// La composición sigue las zonas medidas en Art/PantanoOlvido/PLANO-PANTANO-OLVIDO.md.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string PantanoPath = Root + "/Scenes/PantanoOlvido.unity";
        const string PantanoProfilePath = AtmosphereFolder + "/Pantano_Ambiente.asset";
        static readonly Vector3 PantanoSpawn = new Vector3(-3.3f, 0.02f, -8.4f);
        // Cámara medida sobre la pintura C06 (§4 de RECOMENDACIONES-PANTANO). El origen es el tocón central.
        public static readonly Vector3 PantanoReviewPosition = new Vector3(-0.32f, 13.81f, -44.12f);
        public static readonly Vector3 PantanoReviewFocus = new Vector3(0f, 1.0f, 0f);

        [MenuItem("El Bosque/Construir Pantano del Olvido")]
        public static void BuildPantano()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Ids = "pantano";
            channels.Clear();
            placedTrees.Clear();
            PixelArt.SetupRenderer();
            LoadPantanoPieces();

            BuildPantanoLighting();
            GameObject cat = BuildCat(PantanoSpawn, 35f);
            Camera camera = BuildCamera(cat.transform);
            camera.farClipPlane = 170f;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(0.07f, 0.12f, 0.17f);
            SetFloat(camera.GetComponent<CameraRigISO>(), "azimuth", 35f);
            BuildPantanoAtmosphere(camera);
            Interactor interactor = WireCat(cat, camera.transform);
            CameraDirector director = BuildDirector(camera, cat);
            AddCatCombat(cat, director);
            AddResonance(cat, director);
            AddCatAnimation(cat);
            BuildSystems(cat.GetComponent<PlayerInputReader>(), interactor, director, camera);
            AddP05Interface(cat, director, "El agua repite voces que no pertenecen al presente.");

            Transform world = new GameObject("Mundo").transform;
            BuildPantanoWater(world);
            BuildPantanoPaths(world);
            BuildPantanoLandmarks(world);
            BuildPantanoVegetation(world);
            BuildPantanoReviewCamera(world);

            EditorSceneManager.SaveScene(scene, PantanoPath);
            RegisterScenes();
            AssetDatabase.SaveAssets();
            string missing = pantanoMissing.Count == 0 ? "" : $"; faltan {pantanoMissing.Count} piezas: {string.Join(", ", pantanoMissing)}";
            Debug.Log($"[El Bosque] Pantano del Olvido construido en {PantanoPath}{missing}");
        }

        static void BuildPantanoLighting()
        {
            var sun = new GameObject("Sol (amanecer entre niebla)").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.color = new Color(1.0f, 0.84f, 0.72f);
            sun.intensity = 1.36f;
            sun.shadows = LightShadows.Soft;
            sun.shadowStrength = 0.78f;
            sun.transform.rotation = Quaternion.Euler(42f, 235f, 0f);

            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(0.58f, 0.60f, 0.66f);
            RenderSettings.ambientEquatorColor = new Color(0.46f, 0.42f, 0.44f);
            RenderSettings.ambientGroundColor = new Color(0.22f, 0.17f, 0.18f);
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.fogColor = new Color(0.30f, 0.34f, 0.36f);
            RenderSettings.fogDensity = 0.006f;
        }

        static void BuildPantanoAtmosphere(Camera camera)
        {
            var volume = new GameObject("Ambiente (niebla del pantano)").AddComponent<Volume>();
            volume.isGlobal = true;
            volume.weight = 1f;
            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(PantanoProfilePath);
            if (profile == null)
            {
                if (!AssetDatabase.IsValidFolder(AtmosphereFolder)) AssetDatabase.CreateFolder(Root, "Settings");
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, PantanoProfilePath);
            }
            Effect<Tonemapping>(profile).mode.Override(TonemappingMode.Neutral);
            var color = Effect<ColorAdjustments>(profile);
            color.postExposure.Override(0.16f);
            color.contrast.Override(14f);
            color.saturation.Override(2f);
            var balance = Effect<WhiteBalance>(profile);
            balance.temperature.Override(-4f);
            balance.tint.Override(4f);
            var bloom = Effect<Bloom>(profile);
            bloom.threshold.Override(0.92f);
            bloom.intensity.Override(0.80f);
            bloom.scatter.Override(0.66f);
            bloom.tint.Override(new Color(1.0f, 0.78f, 0.62f));
            var vignette = Effect<Vignette>(profile);
            vignette.intensity.Override(0.17f);
            vignette.smoothness.Override(0.48f);
            vignette.color.Override(new Color(0.03f, 0.08f, 0.12f));
            Effect<DepthOfField>(profile).mode.Override(DepthOfFieldMode.Off);
            Effect<MotionBlur>(profile).intensity.Override(0f);
            Effect<FilmGrain>(profile).intensity.Override(0f);
            EditorUtility.SetDirty(profile);
            volume.sharedProfile = profile;
            camera.allowHDR = true;
            UniversalAdditionalCameraData data = camera.GetUniversalAdditionalCameraData();
            data.renderPostProcessing = true;
            data.volumeLayerMask |= 1 << volume.gameObject.layer;
            SetupOcclusion();
            CheckPipeline();
            AssetDatabase.SaveAssets();
        }

        static void BuildPantanoWater(Transform world)
        {
            var water = Primitive(PrimitiveType.Plane, "Agua principal", world, new Vector3(0f, -0.34f, 0f), new Vector3(20f, 1f, 20f), PantanoWaterMaterial());
            Object.DestroyImmediate(water.GetComponent<Collider>());
            var silt = Primitive(PrimitiveType.Plane, "Fango bajo el agua", world, new Vector3(0f, -0.48f, 0f), new Vector3(20f, 1f, 20f), PMat("FangoPantano"));
            Object.DestroyImmediate(silt.GetComponent<Collider>());
            var waterfall = Primitive(PrimitiveType.Plane, "Cascada de salida", world, new Vector3(4.6f, -0.12f, -9.0f), new Vector3(0.04f, 1f, 0.18f), PantanoWaterMaterial(), Quaternion.Euler(90f, 0f, 0f));
            Object.DestroyImmediate(waterfall.GetComponent<Collider>());

            // Islas que hacen legible la altura y dan descansos seguros en las dos rutas.
            Island(world, "Isla del tocón", new Vector3(0f, 0f, 0f), new Vector3(4.8f, 0.8f, 4.4f));
            Island(world, "Isla laboratorio", new Vector3(4.9f, 0.55f, 9.7f), new Vector3(6.2f, 1.1f, 5.2f));
            Island(world, "Isla coro", new Vector3(-2.6f, 0f, 15f), new Vector3(7.0f, 1.1f, 5.8f));
            Island(world, "Isla taller", new Vector3(1.8f, 0f, -3.9f), new Vector3(5.8f, 0.75f, 3.8f));
        }

        static void Island(Transform world, string name, Vector3 center, Vector3 size)
        {
            // La parte superior queda a la altura indicada por `center.y`, mientras la base se hunde en el agua.
            GameObject island = Primitive(PrimitiveType.Cylinder, name, world, center + Vector3.up * (-size.y * 0.5f + 0.02f), new Vector3(size.x * 0.5f, size.y * 0.5f, size.z * 0.5f), PMat("TierraIsla"));
            Object.DestroyImmediate(island.GetComponent<Collider>());
            var islandCollider = island.AddComponent<BoxCollider>();
            islandCollider.center = new Vector3(0f, 0.5f, 0f);
            islandCollider.size = Vector3.one;
        }

        static void BuildPantanoPaths(Transform world)
        {
            // Entrada oeste → refugio → isla → plataforma del coro.
            PantanoPathRun(world, "Bucle oeste", new[] { new Vector3(-3.3f, 0f, -8.4f), new Vector3(-3.6f, 0f, -5f), new Vector3(-3.5f, 0f, 0f), new Vector3(-2f, 0f, 0f), new Vector3(0f, 0f, 0f), new Vector3(-0.5f, 0f, 5f), new Vector3(-1.5f, 0f, 10f), new Vector3(-2.6f, 0f, 15f) });
            // Isla → laboratorio → taller → salida fluvial.
            PantanoPathRun(world, "Bucle este", new[] { new Vector3(0f, 0f, 0f), new Vector3(1f, 0f, 3f), new Vector3(2f, 0.2f, 4.5f), new Vector3(3f, 0.4f, 6.5f), new Vector3(4.9f, 0.55f, 9.7f) });
            PantanoPathRun(world, "Bucle sureste", new[] { new Vector3(0f, 0f, 0f), new Vector3(0.8f, 0f, -1.8f), new Vector3(1.8f, 0f, -3.9f), new Vector3(3.2f, 0f, -6f), new Vector3(4.6f, 0f, -8.8f) });
            PantanoPathRun(world, "Pasarela del río", new[] { new Vector3(4.6f, 0f, -8.8f), new Vector3(5.8f, -0.12f, -10.0f) });
            Box("Plataforma de entrada", world, PantanoSpawn + Vector3.down * 0.08f, new Vector3(2.2f, 0.16f, 2.2f), PMat("MaderaPantano"));
            PantanoKit("Puente_Roto", world, new Vector3(3.2f, 0f, -6f), 0f, 0.8f, true);
        }

        static void PantanoPathRun(Transform world, string name, Vector3[] points)
        {
            Transform parent = Group(name, world);
            for (int i = 0; i < points.Length - 1; i++)
            {
                Vector3 a = points[i], b = points[i + 1];
                Vector3 d = b - a;
                float length = new Vector2(d.x, d.z).magnitude;
                int count = Mathf.Max(1, Mathf.CeilToInt(length / 1.45f));
                Vector3 dir = new Vector3(d.x, 0f, d.z).normalized;
                // Unity gira el eje local +X hacia (cos(yaw), -sin(yaw)); el signo negativo alinea la
                // pasarela y su colisión con el segmento del plano.
                float yaw = Mathf.Atan2(-dir.z, dir.x) * Mathf.Rad2Deg;
                for (int k = 0; k < count; k++)
                {
                    float t = (k + 0.5f) / count;
                    Vector3 p = Vector3.Lerp(a, b, t);
                    PantanoKit("Pasarela_Tramo", parent, p, yaw, 0.62f, true);
                }
                Vector3 deckCenter = Vector3.Lerp(a, b, 0.5f);
                deckCenter.y -= 0.08f;
                Box($"Suelo {name} {i}", parent, deckCenter, new Vector3(length + 0.35f, 0.16f, 1.75f), PMat("MaderaPantano"), yaw);
            }
            for (int i = 0; i < points.Length; i++)
            {
                Vector3 nodeCenter = points[i];
                nodeCenter.y -= 0.08f;
                Box($"Nudo {name} {i}", parent, nodeCenter, new Vector3(2.35f, 0.16f, 2.35f), PMat("MaderaPantano"));
            }
            for (int i = 0; i < points.Length; i += 2)
            {
                Vector3 lamp = points[i] + Vector3.up * 0.02f;
                PantanoKit("Farol_Pasarela", parent, lamp, 0f, 0.82f, false);
                PantanoLamp(parent, lamp + Vector3.up * 0.70f);
            }
        }

        static void PantanoLamp(Transform parent, Vector3 position)
        {
            var light = new GameObject("Luz de farol").AddComponent<Light>();
            light.transform.SetParent(parent, false);
            light.transform.localPosition = position;
            light.type = LightType.Point;
            light.color = new Color(1f, 0.43f, 0.14f);
            light.intensity = 2.4f;
            light.range = 3.6f;
            light.shadows = LightShadows.None;
        }

        static void BuildPantanoLandmarks(Transform world)
        {
            Transform coro = Group("Coro del Lodo", world);
            coro.localPosition = new Vector3(-2.6f, 0f, 15f);
            Box("Suelo del coro", coro, new Vector3(0f, 0.04f, 0f), new Vector3(10.4f, 0.08f, 10.4f), PMat("PiedraPantano"));
            PantanoKit("Coro_Detallado", coro, Vector3.zero, 0f, 0.80f);
            PantanoKit("Mascara_A", coro, new Vector3(0f, 0.55f, 3.0f), 180f, 0.88f);
            PantanoKit("Mascara_B", coro, new Vector3(-2.5f, 0.55f, 2.5f), 150f, 0.70f);
            PantanoKit("Mascara_C", coro, new Vector3(2.5f, 0.55f, 2.5f), 210f, 0.70f);
            // Siluetas de máscara reforzadas en Unity para que el motivo se lea en la cámara de juego y en la revisión.
            foreach (var item in new[] { (x: 0f, z: 3.15f, yaw: 180f, scale: 1.15f), (x: -2.75f, z: -1.55f, yaw: 60f, scale: 0.95f), (x: 2.75f, z: -1.55f, yaw: -60f, scale: 0.95f) })
            {
                GameObject mask = Primitive(PrimitiveType.Capsule, "Máscara tallada", coro, new Vector3(item.x, 1.45f, item.z), new Vector3(0.72f * item.scale, 1.1f * item.scale, 0.34f * item.scale), PMat("MascaraPantano"), Quaternion.Euler(0f, item.yaw, 0f));
                Object.DestroyImmediate(mask.GetComponent<Collider>());
                GameObject eye = Primitive(PrimitiveType.Cube, "Relieve de ojos", coro, new Vector3(item.x, 1.58f * item.scale, item.z - 0.33f * item.scale), new Vector3(0.38f * item.scale, 0.07f * item.scale, 0.04f), PMat("MascaraLuz"), Quaternion.Euler(0f, item.yaw, 0f));
                Object.DestroyImmediate(eye.GetComponent<Collider>());
            }
            for (int i = 0; i < 3; i++) PantanoKit("Marcador_Conexion", coro, new Vector3(-2.2f + i * 2.2f, 0.76f, -0.6f), 0f, 0.8f, false);

            Transform lab = Group("Laboratorio elevado", world);
            lab.localPosition = new Vector3(4.9f, 0.55f, 9.7f);
            Box("Suelo del laboratorio", lab, new Vector3(0f, 0.05f, 0f), new Vector3(8.4f, 0.10f, 5.4f), PMat("MaderaHumeda"));
            PantanoKit("Laboratorio_Detallado", lab, Vector3.zero, 180f, 0.76f);
            for (int i = 0; i < 3; i++) PantanoKit("Marcador_Conexion", lab, new Vector3(-2.0f + i * 2.0f, 0.05f, -2.65f), 0f, 0.75f, false);
            PantanoKit("Farol_Pasarela", lab, new Vector3(-3.1f, 0f, -2.55f), 0f, 0.9f, false);
            PantanoLamp(lab, new Vector3(-3.1f, 0.72f, -2.55f));
            GameObject coil = Primitive(PrimitiveType.Cylinder, "Bobina de resonancia", lab, new Vector3(0f, 0.72f, -0.7f), new Vector3(0.48f, 0.72f, 0.48f), PMat("MetalPantano"));
            var coilDetail = coil.AddComponent<Examinable>();
            SetString(coilDetail, "persistentId", Id("laboratorio.bobina"));
            SetString(coilDetail, "label", "bobina");
            SetString(coilDetail, "observation", "La bobina devuelve una voz con fecha posterior al archivo de Mora.");
            SetString(coilDetail, "placeName", "Pantano del Olvido");
            SetString(coilDetail, "note", "La grabación de la bobina contradice el registro del laboratorio.");

            Transform refuge = Group("Refugio oeste", world);
            refuge.localPosition = new Vector3(-3.5f, 0f, 0f);
            Box("Suelo del refugio", refuge, new Vector3(0f, 0.04f, 0f), new Vector3(5.5f, 0.08f, 3.6f), PMat("MaderaPantano"));
            PantanoKit("Caseta_Te_Detallada", refuge, Vector3.zero, 25f, 0.64f);
            PantanoKit("Farol_Pasarela", refuge, new Vector3(0f, 0f, -1.7f), 0f, 0.95f, false);
            PantanoLamp(refuge, new Vector3(0f, 0.72f, -1.7f));
            GameObject lamp = Primitive(PrimitiveType.Cylinder, "Lámpara de Timo", refuge, new Vector3(1.0f, 0.65f, -1.15f), new Vector3(0.18f, 0.55f, 0.18f), PMat("LuzPantano"));
            var lampDetail = lamp.AddComponent<Examinable>();
            SetString(lampDetail, "persistentId", Id("refugio.lampara"));
            SetString(lampDetail, "label", "lámpara");
            SetString(lampDetail, "observation", "La luz revela raíces blancas bajo las tablas y separa la voz presente de la repetición.");
            SetString(lampDetail, "placeName", "Pantano del Olvido");
            SetString(lampDetail, "note", "La lámpara revela las raíces que transportan sonido.");

            Transform workshop = Group("Taller embarcadero", world);
            workshop.localPosition = new Vector3(1.8f, 0f, -3.9f);
            Box("Suelo del taller", workshop, new Vector3(0f, 0.04f, 0f), new Vector3(6.5f, 0.08f, 4.0f), PMat("MaderaPantano"));
            PantanoKit("Taller_Grua_Detallado", workshop, Vector3.zero, -18f, 0.72f);

            PantanoKit("Tocon_Detallado", world, new Vector3(0f, 0.05f, 0f), 0f, 0.78f);
            PantanoKit("Portal_Entrada_Detallado", world, new Vector3(-3.3f, 0f, -8.4f), 0f, 0.68f);
            PantanoKit("Agua_Onda", world, new Vector3(0f, -0.31f, 0f), 0f, 1.1f, false);
            PantanoKit("Caja_Crate", world, new Vector3(2.8f, 0f, -4.8f), 20f, 0.9f);
            PantanoKit("Caja_Crate", world, new Vector3(3.2f, 0f, -4.2f), -12f, 0.75f);
        }

        static void BuildPantanoVegetation(Transform world)
        {
            foreach (var tree in new[] {
                ("Cipres_A", new Vector3(-8.4f, 0f, 13f), 0f, 0.46f), ("Cipres_B", new Vector3(-4.0f, 0f, 18f), 18f, 0.44f),
                ("Cipres_C", new Vector3(5.0f, 0f, 18f), -12f, 0.42f), ("Cipres_A", new Vector3(8.3f, 0f, 12f), 25f, 0.46f),
                ("Cipres_B", new Vector3(-8.0f, 0f, -6f), -18f, 0.40f), ("Cipres_C", new Vector3(8.0f, 0f, -8f), 12f, 0.40f) })
                PantanoKit(tree.Item1, world, tree.Item2, tree.Item3, tree.Item4, true);
            foreach (var reed in new[] { ("Juncos_A", new Vector3(-5f, 0f, 7f), -10f, 0.78f), ("Juncos_B", new Vector3(3.5f, 0f, 5f), 20f, 0.72f), ("Juncos_A", new Vector3(6.0f, 0f, -6f), 0f, 0.68f), ("Juncos_B", new Vector3(-6.0f, 0f, -4f), 12f, 0.72f) })
                PantanoKit(reed.Item1, world, reed.Item2, reed.Item3, reed.Item4, false);
            foreach (var knee in new[] { ("Rodilla_A", new Vector3(-3f, -0.02f, 6f), 0f, 0.8f), ("Rodilla_B", new Vector3(3.5f, -0.02f, 3f), 25f, 0.75f), ("Rodilla_A", new Vector3(6f, -0.02f, 1f), -10f, 0.72f) })
                PantanoKit(knee.Item1, world, knee.Item2, knee.Item3, knee.Item4, true);
            foreach (var rock in new[] { ("Roca_Musgo_A", new Vector3(-6f, 0f, 9f), 12f, 0.65f), ("Roca_Musgo_B", new Vector3(4f, 0f, 12f), -20f, 0.60f), ("Roca_Musgo_A", new Vector3(6f, 0f, -6f), 5f, 0.62f) })
                PantanoKit(rock.Item1, world, rock.Item2, rock.Item3, rock.Item4, true);
            foreach (var lily in new[] { ("Nenufares_A", new Vector3(-4f, -0.31f, 2f), 0f, 0.82f), ("Nenufares_B", new Vector3(3f, -0.31f, -2f), 17f, 0.78f), ("Nenufares_A", new Vector3(5f, -0.31f, -6f), -12f, 0.70f), ("Nenufares_B", new Vector3(-2f, -0.31f, -7f), 8f, 0.68f) })
                PantanoKit(lily.Item1, world, lily.Item2, lily.Item3, lily.Item4, false);
        }

        static void BuildPantanoReviewCamera(Transform world)
        {
            GameObject go = new GameObject("Vista de revisión");
            go.transform.SetParent(world, false);
            go.transform.SetPositionAndRotation(PantanoReviewPosition, Quaternion.identity);
            Camera review = go.AddComponent<Camera>();
            review.nearClipPlane = 5f;
            review.farClipPlane = 220f;
            review.fieldOfView = 36f;
            review.allowHDR = true;
            review.clearFlags = CameraClearFlags.SolidColor;
            review.backgroundColor = new Color(0.28f, 0.32f, 0.34f);
            review.enabled = false;
            review.GetUniversalAdditionalCameraData().renderPostProcessing = true;
        }
    }
}
