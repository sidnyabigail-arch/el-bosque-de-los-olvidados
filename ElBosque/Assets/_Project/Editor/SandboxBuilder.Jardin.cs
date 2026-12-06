using ElBosque.Cameras;
using ElBosque.Dialogue;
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
    /// Jardín del Último Atardecer (C05), sobre el concepto
    /// Art/Regions/conceptos-v1/02-jardin-ultimo-atardecer.png. El plano y sus medidas están en
    /// Art/JardinUltimo/PLANO-JARDIN.md. La fuente está en el origen; se entra por el arco del muro sur y la
    /// terraza de la Guardiana queda al norte. Aquí la cámara ISO mira al norte (azimut 0), como el concepto:
    /// x es la derecha de la pantalla y z el fondo. Se puede volver a ejecutar: regenera la escena.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string JardinPath = Root + "/Scenes/JardinUltimo.unity";
        const string JardinProfilePath = AtmosphereFolder + "/Jardin_Ambiente.asset";

        static readonly Vector3 JardinSpawn = new Vector3(-1.6f, 0f, -14.5f);

        // Vista de revisión: la cámara del concepto. Mira al norte en horizontal, con el encuadre desplazado
        // hacia abajo (verticales paralelas y fondo comprimido, como la pintura). Ver JardinReview.
        public static readonly Vector3 JardinReviewPosition = new Vector3(-0.6f, 23.4f, -50.62f);

        [MenuItem("El Bosque/Construir Jardín Último")]
        public static void BuildJardin()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Ids = "jardin";
            placedTrees.Clear();
            PixelArt.SetupRenderer();
            LoadJardinPieces();

            BuildJardinLighting();
            GameObject cat = BuildCat(JardinSpawn, 0f);
            Camera camera = BuildCamera(cat.transform);
            camera.farClipPlane = 160f;
            // Más allá del bosque no hay cielo: penumbra cálida.
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(0.1f, 0.06f, 0.07f);
            // El concepto se mira desde el sur: en esta escena la cámara ISO no gira 45°.
            SetFloat(camera.GetComponent<CameraRigISO>(), "azimuth", 0f);
            BuildJardinAtmosphere(camera);
            Interactor interactor = WireCat(cat, camera.transform);
            CameraDirector director = BuildDirector(camera, cat);
            AddCatCombat(cat, director);
            AddResonance(cat, director);
            AddCatAnimation(cat);
            BuildSystems(cat.GetComponent<PlayerInputReader>(), interactor, director, camera);
            AddP05Interface(cat, director, "Explora el Jardín del Último Atardecer.");

            Transform world = new GameObject("Mundo").transform;
            BuildJardinWorld(world);
            PrepareGardenExpedition(world);
            BuildJardinReviewCamera(world);

            MontaAmbienteRegional(scene, "JardinUltimo");
            EditorSceneManager.SaveScene(scene, JardinPath);
            RegisterScenes();
            AssetDatabase.SaveAssets();
            string missing = jardinMissing.Count == 0 ? "" : $"; faltan {jardinMissing.Count} piezas: {string.Join(", ", jardinMissing)}";
            Debug.Log($"[El Bosque] Jardín Último construido en {JardinPath}{missing}");
        }

        // ---------- Luz y ambiente ----------

        /// <summary>
        /// Atardecer del concepto: sol bajo y dorado desde detrás a la derecha (noreste), así las sombras caen
        /// hacia la cámara y a la izquierda, y un ambiente rosado cálido que no deja grises las caras en sombra.
        /// Art/scripts/texturas_jardin.py divide los colores del concepto por esta luz: van a la par.
        /// </summary>
        static void BuildJardinLighting()
        {
            var sun = new GameObject("Sol (último atardecer)").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.color = new Color(1f, 0.8f, 0.58f);
            sun.intensity = 1.25f;
            sun.shadows = LightShadows.Soft;
            sun.shadowStrength = 0.9f;
            sun.transform.rotation = Quaternion.Euler(38f, 220f, 0f);

            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(0.7f, 0.6f, 0.66f);
            RenderSettings.ambientEquatorColor = new Color(0.62f, 0.48f, 0.44f);
            RenderSettings.ambientGroundColor = new Color(0.3f, 0.22f, 0.2f);
            RenderSettings.fog = false;
        }

        /// <summary>Posprocesado del jardín: dorado cálido y resplandor en faroles, cristales y espíritus.</summary>
        static void BuildJardinAtmosphere(Camera camera)
        {
            var volume = new GameObject("Ambiente (posprocesado)").AddComponent<Volume>();
            volume.isGlobal = true;
            volume.weight = 1f;

            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(JardinProfilePath);
            if (profile == null)
            {
                if (!AssetDatabase.IsValidFolder(AtmosphereFolder)) AssetDatabase.CreateFolder(Root, "Settings");
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, JardinProfilePath);
            }
            Effect<Tonemapping>(profile).mode.Override(TonemappingMode.Neutral);
            var color = Effect<ColorAdjustments>(profile);
            color.postExposure.Override(-0.1f);
            color.contrast.Override(20f);
            color.saturation.Override(0f);
            var balance = Effect<WhiteBalance>(profile);
            balance.temperature.Override(-4f);
            balance.tint.Override(10f);
            var bloom = Effect<Bloom>(profile);
            bloom.threshold.Override(0.95f);
            bloom.intensity.Override(0.9f);
            bloom.scatter.Override(0.68f);
            bloom.clamp.Override(16f);
            bloom.tint.Override(new Color(1f, 0.86f, 0.66f));
            bloom.highQualityFiltering.Override(true);
            var vignette = Effect<Vignette>(profile);
            vignette.intensity.Override(0.2f);
            vignette.smoothness.Override(0.45f);
            vignette.color.Override(new Color(0.16f, 0.07f, 0.08f));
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

        static void BuildJardinReviewCamera(Transform world)
        {
            var go = new GameObject("Vista de revisión");
            go.transform.SetParent(world, false);
            go.transform.SetPositionAndRotation(JardinReviewPosition, Quaternion.identity);
            var review = go.AddComponent<Camera>();
            review.nearClipPlane = 5f;
            review.farClipPlane = 220f;
            review.allowHDR = true;
            review.clearFlags = CameraClearFlags.SolidColor;
            review.backgroundColor = new Color(0.1f, 0.06f, 0.07f);
            review.enabled = false;
            review.GetUniversalAdditionalCameraData().renderPostProcessing = true;
        }

        // ---------- Mundo ----------

        static void BuildJardinWorld(Transform world)
        {
            jardinPaths.Clear();
            jardinFootprints.Clear();
            jardinLeafSources.Clear();
            jardinPolygon = null;

            // Caminos de losas (puntos x, z): salen del paseo de la fuente hacia cada rincón.
            AddJardinPath("Entrada", 2.3f, -1.65f, -24f, -1.65f, -16f, -1.65f, -10.4f, -1.55f, -8.2f, -1.15f, -6.4f, -0.95f, -5.3f);
            AddJardinPath("Escalinata", 2.5f, 1.5f, 5.6f, 1.8f, 7.3f);
            AddJardinPath("Salida norte", 1.3f, -2.7f, 5.3f, -3f, 7.6f, -3.7f, 10.2f, -4.6f, 12.3f, -5.8f, 14.6f, -6.9f, 17.5f, -7.4f, 21f);
            AddJardinPath("Alcoba oeste", 1.5f, -3.9f, -4.75f, -4.8f, -6f, -5.5f, -6.8f);
            AddJardinPath("De la alcoba oeste a la entrada", 1.3f, -5.3f, -7.1f, -3.9f, -7.75f, -2.5f, -7.9f);
            AddJardinPath("Santuario", 1.3f, 0.6f, -5.6f, 0.75f, -6.9f, 1.35f, -8.2f, 2.3f, -8.75f, 3f, -8.8f);
            AddJardinPath("Alcoba este", 1.2f, 4.7f, -7.85f, 5.3f, -8.3f, 5.8f, -8.3f);
            AddJardinPath("Frente de la fuente", 1.8f, 0f, -3f, 0f, -4.9f);
            AddJardinPath("Invernadero", 1.7f, -5.7f, 2.35f, -5.15f, 1.75f);
            foreach (JardinCamino path in jardinPaths) SampleJardinPath(path);

            BuildJardinWall(world);
            BuildJardinFountain(world);
            BuildJardinTerrace(world);
            // Alcobas: la de la dama cierva al oeste (escalera al sureste) y la de la dama coneja al este.
            BuildJardinAlcove(world, "Alcoba de la dama cierva", JDeerAlcove, -32f, "Estatua_Cierva", -65f, "Arco_Flores_Crema",
                new[] { new Vector3(-5.85f, 0f, -3.1f), new Vector3(-10.35f, 0f, -6.8f) }, 51);
            BuildJardinAlcove(world, "Alcoba de la dama coneja", JRabbitAlcove, 231f, "Estatua_Coneja", 60f, "Arco_Naranjos",
                new[] { new Vector3(5.8f, 0f, -3f), new Vector3(7.9f, 0f, -8.42f) }, 67);
            BuildJardinShrine(world);
            BuildJardinGazebo(world);
            BuildJardinGreenhouse(world);
            // Faroles del paseo.
            JardinLantern(world, new Vector3(-1.8f, 0f, 4.1f));
            JardinLantern(world, new Vector3(3.7f, 0f, 5.7f));

            BuildJardinGround(world);
            BuildJardinVegetation(world);
            BuildJardinFallingLeaves();
            SaveJardinMeshes();
            Rendimiento.Apply(world);
        }
    }
}
