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
    /// Aldea Sumergida (C07), sobre el concepto Art/Regions/conceptos-v1/04-aldea-sumergida.png. El plano y sus
    /// medidas están en Art/AldeaSumergida/PLANO-SUMERGIDA.md. Todo lo de esta región lleva el prefijo
    /// «Sumergida» o «S»: «Aldea» ya es la aldea de Valdara (SandboxBuilder.Aldea.cs).
    ///
    /// El agua está en y = 0. Como en el jardín, la cámara ISO mira al norte (azimut 0): x es la derecha de la
    /// pantalla y z el fondo. Las posiciones se dan en píxeles de la pintura con <see cref="SPx"/>, que los
    /// pasa a puntos del mundo con la cámara adoptada para ella; así lo construido cae sobre lo pintado.
    /// Se puede volver a ejecutar: regenera la escena.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string SumergidaPath = Root + "/Scenes/AldeaSumergida.unity";
        const string SumergidaProfilePath = AtmosphereFolder + "/Sumergida_Ambiente.asset";

        // Cámara de la pintura (píxeles de la imagen de 1536 × 1024): focal, fila del horizonte y altura.
        // La pintura no es una proyección exacta (las elipses dan menos inclinación que las aristas): es la
        // cámara que mejor reparte el error. Escala jugable 1,6, como en el jardín.
        public const float SFocal = 5000f, SHorizon = -1500f, SConceptWidth = 1536f, SConceptHeight = 1024f;
        public const float SCamHeight = 38.1f;
        // El origen del plano es el punto del agua que cae en el píxel (768, 560).
        const float SOriginRow = 560f;
        public const float SCamDistance = SFocal * SCamHeight / (SOriginRow - SHorizon);
        public static readonly Vector3 SumergidaReviewPosition = new Vector3(0f, SCamHeight, -SCamDistance);

        /// <summary>
        /// Punto del mundo que la pintura dibuja en el píxel (px, py), sabiendo a qué altura sobre el agua está.
        /// Un metro de altura mal supuesto mueve el punto unos 2,5 m en el fondo: las alturas se miden en la
        /// pintura (largo de los postes hasta el agua), no se suponen.
        /// </summary>
        internal static Vector3 SPx(float px, float py, float h = 0f)
        {
            float d = SFocal * (SCamHeight - h) / (py - SHorizon);
            return new Vector3((px - SConceptWidth / 2f) * d / SFocal, h, d - SCamDistance);
        }

        [MenuItem("El Bosque/Construir Aldea Sumergida")]
        public static void BuildSumergida()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Ids = "sumergida";
            placedTrees.Clear();
            PixelArt.SetupRenderer();
            LoadSumergidaPieces();

            BuildSumergidaLighting();
            // El gato llega por la pasarela del oeste, mirando hacia el muelle.
            GameObject cat = BuildCat(SPx(40f, 656f, 0.6f) + Vector3.up * 0.05f, 131f);
            Camera camera = BuildCamera(cat.transform);
            camera.farClipPlane = 200f;
            // Más allá de los riscos no hay cielo: penumbra verde azulada.
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(0.07f, 0.13f, 0.14f);
            // La pintura se mira desde el sur: en esta escena la cámara ISO no gira 45°.
            SetFloat(camera.GetComponent<CameraRigISO>(), "azimuth", 0f);
            BuildSumergidaAtmosphere(camera);
            Interactor interactor = WireCat(cat, camera.transform);
            CameraDirector director = BuildDirector(camera, cat);
            AddCatCombat(cat, director);
            AddResonance(cat, director);
            AddCatAnimation(cat);
            BuildSystems(cat.GetComponent<PlayerInputReader>(), interactor, director, camera);
            AddP05Interface(cat, director, "Explora la Aldea Sumergida.");

            Transform world = new GameObject("Mundo").transform;
            BuildSumergidaWorld(world);
            PrepareFloodedVillage(world, false);
            BuildSumergidaReviewCamera(world);

            MontaAmbienteRegional(scene, "AldeaSumergida");
            EditorSceneManager.SaveScene(scene, SumergidaPath);
            RegisterScenes();
            AssetDatabase.SaveAssets();
            string missing = sumergidaMissing.Count == 0 ? "" : $"; faltan {sumergidaMissing.Count} piezas: {string.Join(", ", sumergidaMissing)}";
            Debug.Log($"[El Bosque] Aldea Sumergida construida en {SumergidaPath}{missing}");
        }

        // ---------- Luz y ambiente ----------

        /// <summary>
        /// Día cubierto y suave: en la pintura la sombra del gato cae hacia la izquierda y un poco hacia la
        /// cámara, así que el sol viene de la derecha y algo de detrás. Ambiente verde azulado del lago.
        /// </summary>
        static void BuildSumergidaLighting()
        {
            var sun = new GameObject("Sol (día cubierto)").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.color = new Color(1f, 0.93f, 0.8f);
            sun.intensity = 1.15f;
            sun.shadows = LightShadows.Soft;
            sun.shadowStrength = 0.8f;
            sun.transform.rotation = Quaternion.Euler(50f, 255f, 0f);

            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(0.55f, 0.68f, 0.7f);
            RenderSettings.ambientEquatorColor = new Color(0.45f, 0.55f, 0.55f);
            RenderSettings.ambientGroundColor = new Color(0.22f, 0.3f, 0.3f);
            RenderSettings.fog = false;
        }

        static void BuildSumergidaAtmosphere(Camera camera)
        {
            var volume = new GameObject("Ambiente (posprocesado)").AddComponent<Volume>();
            volume.isGlobal = true;
            volume.weight = 1f;

            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(SumergidaProfilePath);
            if (profile == null)
            {
                if (!AssetDatabase.IsValidFolder(AtmosphereFolder)) AssetDatabase.CreateFolder(Root, "Settings");
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, SumergidaProfilePath);
            }
            Effect<Tonemapping>(profile).mode.Override(TonemappingMode.Neutral);
            var color = Effect<ColorAdjustments>(profile);
            color.postExposure.Override(0f);
            color.contrast.Override(22f);
            color.saturation.Override(8f);
            // La captura salía 10 puntos más roja y 4 menos azul que la pintura: un punto de frío.
            var balance = Effect<WhiteBalance>(profile);
            balance.temperature.Override(-8f);
            balance.tint.Override(0f);
            var bloom = Effect<Bloom>(profile);
            bloom.threshold.Override(0.95f);
            bloom.intensity.Override(0.8f);
            bloom.scatter.Override(0.66f);
            bloom.clamp.Override(16f);
            bloom.tint.Override(new Color(1f, 0.88f, 0.7f));
            bloom.highQualityFiltering.Override(true);
            var vignette = Effect<Vignette>(profile);
            vignette.intensity.Override(0.2f);
            vignette.smoothness.Override(0.45f);
            vignette.color.Override(new Color(0.04f, 0.1f, 0.11f));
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

        static void BuildSumergidaReviewCamera(Transform world)
        {
            var go = new GameObject("Vista de revisión");
            go.transform.SetParent(world, false);
            go.transform.SetPositionAndRotation(SumergidaReviewPosition, Quaternion.identity);
            var review = go.AddComponent<Camera>();
            review.nearClipPlane = 8f;
            review.farClipPlane = 320f;
            review.allowHDR = true;
            review.clearFlags = CameraClearFlags.SolidColor;
            review.backgroundColor = new Color(0.07f, 0.13f, 0.14f);
            review.enabled = false;
            review.GetUniversalAdditionalCameraData().renderPostProcessing = true;
        }

        // ---------- Mundo ----------

        static void BuildSumergidaWorld(Transform world)
        {
            sWalks.Clear();
            sAreas.Clear();
            sumergidaMeshes.Clear();
            sumergidaBuildings.Clear();

            DefineSumergidaWalks();
            BuildSumergidaWater(world);
            BuildSumergidaDecks(world);
            BuildSumergidaTerrain(world);
            BuildSumergidaWoodwork(world);
            BuildSumergidaBlockout(world);
            BuildSumergidaVegetation(world);
            BuildSumergidaProps(world);
            SaveSumergidaMeshes();
            Rendimiento.Apply(world);
        }
    }
}
