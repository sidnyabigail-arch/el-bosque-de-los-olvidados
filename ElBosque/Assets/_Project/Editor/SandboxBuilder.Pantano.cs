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
        // Las medidas de la pintura son el espacio de autoría. En juego una puerta de .865 m
        // pasa a 1.60 m y el gato conserva la cápsula, el modelo y la velocidad del proyecto.
        public const float PantanoMetersPerUnit = 1.85f;
        static readonly Vector3 PantanoCameraLocal = new Vector3(-.32f,13.81f,-44.12f);
        static Vector3 PantanoSpawn => PantanoPx(395, 862) + Vector3.up * .025f;
        // Cámara medida sobre la pintura C06 (§4 de RECOMENDACIONES-PANTANO). El origen es el tocón central.
        public static readonly Vector3 PantanoReviewPosition = PantanoCameraLocal * PantanoMetersPerUnit;
        public static readonly Vector3 PantanoReviewFocus = Vector3.up * PantanoMetersPerUnit;

        [MenuItem("El Bosque/Construir Pantano del Olvido")]
        public static void BuildPantano()
        {
            var active = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (active.isDirty) throw new System.InvalidOperationException($"Escena con cambios sin guardar: {active.path}");
            LoadPantanoPieces();
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Ids = "pantano";
            channels.Clear();
            placedTrees.Clear();

            BuildPantanoLighting();
            GameObject cat = BuildCat(PantanoSpawn, 35f);
            Camera camera = BuildCamera(cat.transform);
            camera.farClipPlane = 170f;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(0.07f, 0.12f, 0.17f);
            var iso = camera.GetComponent<CameraRigISO>();
            SetFloat(iso, "azimuth", 0f);
            SetFloat(iso, "visibleHeight", 11f);
            BuildPantanoAtmosphere(camera);
            Interactor interactor = WireCat(cat, camera.transform);
            CameraDirector director = BuildDirector(camera, cat);
            AddCatCombat(cat, director);
            AddResonance(cat, director);
            AddCatAnimation(cat);
            BuildSystems(cat.GetComponent<PlayerInputReader>(), interactor, director, camera);
            AddP05Interface(cat, director, "El agua repite voces que no pertenecen al presente.");

            Transform world = new GameObject("Mundo").transform;
            BuildPantanoMeasured(world);
            world.localScale = Vector3.one * PantanoMetersPerUnit;
            BuildPantanoReviewCamera(world);
            PrepareSwampJourney(world,false);

            if (pantanoMissing.Count > 0)
                throw new System.InvalidOperationException("Faltan mallas del Pantano: " + string.Join(", ", pantanoMissing));
            MontaReflejos(scene, "PantanoOlvido");
            MontaVida(scene, "PantanoOlvido");
            MontaLuz(scene, "PantanoOlvido");
            MontarClima(scene, "PantanoOlvido");
            EditorSceneManager.SaveScene(scene, PantanoPath);
            PantanoReview.FrameSceneView();
            AssetDatabase.SaveAssets();
            string missing = pantanoMissing.Count == 0 ? "" : $"; faltan {pantanoMissing.Count} piezas: {string.Join(", ", pantanoMissing)}";
            Debug.Log($"[El Bosque] Pantano del Olvido construido en {PantanoPath}{missing}");
        }

        static void BuildPantanoLighting()
        {
            var sun = new GameObject("Sol (amanecer entre niebla)").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.color = new Color(1f, .966f, .934f);
            sun.intensity = 1.21f;
            sun.shadows = LightShadows.Soft;
            sun.shadowBias = .10f;
            sun.shadowNormalBias = .20f;
            sun.shadowStrength = .62f;
            sun.transform.rotation = Quaternion.Euler(49f, 153f, 0f);

            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(.64f, .67f, .72f);
            RenderSettings.ambientEquatorColor = new Color(.48f, .50f, .53f);
            RenderSettings.ambientGroundColor = new Color(.25f, .24f, .27f);
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.fogColor = new Color(0.30f, 0.34f, 0.36f);
            RenderSettings.fogDensity = .008f / PantanoMetersPerUnit;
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
            color.postExposure.Override(.14f);
            color.contrast.Override(15f);
            color.saturation.Override(2f);
            var balance = Effect<WhiteBalance>(profile);
            balance.temperature.Override(-4f);
            balance.tint.Override(4f);
            var bloom = Effect<Bloom>(profile);
            bloom.threshold.Override(.81f);
            bloom.intensity.Override(.37f);
            bloom.scatter.Override(0.66f);
            bloom.tint.Override(new Color(1.0f, 0.78f, 0.62f));
            var vignette = Effect<Vignette>(profile);
            vignette.intensity.Override(.08f);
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
            data.requiresDepthTexture = true;
            data.volumeLayerMask |= 1 << volume.gameObject.layer;
            CheckPipeline();
            AssetDatabase.SaveAssets();
        }

        static void PantanoLamp(Transform parent, Vector3 position)
        {
            var light = new GameObject("Luz de farol").AddComponent<Light>();
            light.transform.SetParent(parent, false);
            light.transform.localPosition = position;
            light.type = LightType.Point;
            light.color = new Color(1f, 0.58f, 0.23f);
            light.intensity = 1.1f * PantanoMetersPerUnit * PantanoMetersPerUnit;
            light.range = 1.5f * PantanoMetersPerUnit;
            light.shadows = LightShadows.None;
            // La aureola pintada conserva el ámbar incluso a la distancia del Coro.
            var motes = JardinParticles(parent, "Aureola del candil", position, 329);
            var main = motes.main;
            main.loop = false;
            main.startLifetime = 1e8f;
            main.startSpeed = 0f;
            main.scalingMode = ParticleSystemScalingMode.Hierarchy;
            main.startSize = .58f;
            main.startColor = new Color(1f,.49f,.15f);
            main.maxParticles = 1;
            main.cullingMode = ParticleSystemCullingMode.AlwaysSimulate;
            var shape = motes.shape;
            shape.enabled = false;
            var emission = motes.emission;
            emission.rateOverTime = 0f;
            emission.SetBursts(new[] { new ParticleSystem.Burst(0f,1) });
            var dust = motes.GetComponent<ParticleSystemRenderer>();
            var glaze = PantanoSpecial("Aureola de miel", "ElBosque/Resplandor");
            glaze.SetColor("_Color", new Color(1.32f,.88f,.48f));
            glaze.SetFloat("_Power", 2.6f);
            dust.sharedMaterial = glaze;
        }

        static void BuildPantanoReviewCamera(Transform world)
        {
            GameObject go = new GameObject("Vista de revisión");
            go.transform.SetParent(world, false);
            go.transform.SetPositionAndRotation(PantanoReviewPosition, Quaternion.identity);
            Camera review = go.AddComponent<Camera>();
            review.nearClipPlane = 5f * PantanoMetersPerUnit;
            review.farClipPlane = 220f;
            review.fieldOfView = 36f;
            review.allowHDR = true;
            review.clearFlags = CameraClearFlags.SolidColor;
            review.backgroundColor = new Color(0.28f, 0.32f, 0.34f);
            review.enabled = false;
            var reviewData = review.GetUniversalAdditionalCameraData();
            reviewData.renderPostProcessing = true;
            reviewData.requiresDepthTexture = true;
        }
    }
}
