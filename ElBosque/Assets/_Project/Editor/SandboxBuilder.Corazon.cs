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
    /// Corazón Blanco (C12.03–C13.06), la región final, sobre el concepto Art/Regions/conceptos-v1/07-corazon-blanco-v2.png.
    /// El plano, sus medidas y el catálogo de piezas están en Art/CorazonBlanco/region/PLANO-CORAZON-BLANCO.md (cifras de
    /// plano_corazon.py). Todo lo de esta región lleva el prefijo «Corazon» o «C».
    ///
    /// La cámara ISO mira al norte (azimut 0): x es la derecha de la pantalla y z el fondo, como en la pintura. y = 0 es el
    /// suelo de la arena; fuera del anillo, −0,40. Las posiciones pintadas se dan en píxeles con <see cref="CPx"/>, que los
    /// pasa al mundo con la cámara medida para la pintura; así lo construido cae sobre lo pintado.
    ///
    /// Solo son mallas generadas el terreno, los sectores de la arena, los caminos, el agua y el fondo (REGION_TERRENO de
    /// tools/region/regiones/corazon.env), cada una en su objeto con el pivote en su centro. Todo lo demás son piezas del
    /// kit puestas una a una con <see cref="CKit"/> (o sus piezas de prueba, mientras el kit no exista).
    /// Se puede volver a ejecutar: regenera la escena entera.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string CorazonPath = Root + "/Scenes/CorazonBlanco.unity";
        const string CorazonProfilePath = AtmosphereFolder + "/Corazon_Ambiente.asset";

        // Cámara de la pintura (imagen de 1536 × 1024): focal, fila del horizonte, altura sobre el suelo de la arena y sitio.
        // Medida con siete círculos del suelo (error < 3,4 %) y el gato; escala jugable 1,6 (§1 del plano).
        public const float CFocal = 5899f, CHorizon = -1666f, CConceptWidth = 1536f, CConceptHeight = 1024f;
        public const float CCamHeight = 53.03f, CCamX = -0.17f, CCamZ = -144.16f;
        public static readonly Vector3 CorazonReviewPosition = new Vector3(CCamX, CCamHeight, CCamZ);

        // El fondo de la cámara: el azul verdoso del bosque al anochecer.
        static Color CorazonBackground => new Color(0.12f, 0.16f, 0.19f);

        /// <summary>
        /// Punto del mundo que la pintura dibuja en el píxel (px, py), sabiendo a qué altura está. Un metro de altura mal
        /// supuesto mueve el punto 2,7 m en el fondo: las alturas son las cotas del plano, no se suponen.
        /// </summary>
        internal static Vector3 CPx(float px, float py, float h = 0f)
        {
            float d = CFocal * (CCamHeight - h) / (py - CHorizon);
            return new Vector3(CCamX + (px - CConceptWidth / 2f) * d / CFocal, h, CCamZ + d);
        }

        /// <summary>Píxel de la pintura en el que cae un punto del mundo (lo contrario de <see cref="CPx"/>).</summary>
        internal static Vector2 CPixel(Vector3 p)
        {
            float d = p.z - CCamZ;
            return new Vector2(CConceptWidth / 2f + (p.x - CCamX) * CFocal / d, CHorizon + CFocal * (CCamHeight - p.y) / d);
        }

        [MenuItem("El Bosque/Construir Corazón Blanco")]
        public static void BuildCorazon()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Ids = "corazon";
            placedTrees.Clear();
            PixelArt.SetupRenderer();
            LoadCorazonPieces();
            corazonMeshes.Clear();

            BuildCorazonLighting();
            // El gato llega por el camino de entrada, donde lo pinta el concepto (píxel 765, 887), mirando al árbol.
            GameObject cat = BuildCat(CPx(765f, 887f, CFuera) + Vector3.up * 0.05f, 0f);
            Camera camera = BuildCamera(cat.transform);
            camera.farClipPlane = 200f;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = CorazonBackground;
            // La pintura se mira desde el sur: en esta escena la cámara ISO no gira 45°.
            SetFloat(camera.GetComponent<CameraRigISO>(), "azimuth", 0f);
            BuildCorazonAtmosphere(camera);
            Interactor interactor = WireCat(cat, camera.transform);
            CameraDirector director = BuildDirector(camera, cat);
            AddCatCombat(cat, director);
            AddResonance(cat, director);
            AddCatAnimation(cat);
            BuildSystems(cat.GetComponent<PlayerInputReader>(), interactor, director, camera);
            AddP05Interface(cat, director, "Llega al Corazón Blanco.");

            Transform world = new GameObject("Mundo").transform;
            BuildCorazonWorld(world);
            BuildCorazonReviewCamera(world);
            // El final de la campaña (SandboxBuilder.CorazonCampana.cs): también se instala solo, sin reconstruir la región.
            BuildCorazonCampana(world);

            MontaAmbienteRegional(scene, "CorazonBlanco");
            EditorSceneManager.SaveScene(scene, CorazonPath);
            RegisterScenes();
            // RegisterScenes (SandboxBuilder.Valdara.cs) todavía no conoce esta escena: se añade aquí sin tocar ese archivo.
            var scenes = new System.Collections.Generic.List<EditorBuildSettingsScene>(EditorBuildSettings.scenes);
            if (!scenes.Exists(s => s.path == CorazonPath)) scenes.Add(new EditorBuildSettingsScene(CorazonPath, true));
            EditorBuildSettings.scenes = scenes.ToArray();
            AssetDatabase.SaveAssets();
            Debug.Log($"[El Bosque] Corazón Blanco construido en {CorazonPath}: {corazonFromFbx.Count} piezas de FBX" +
                      (corazonFromFbx.Count > 0 ? $" ({string.Join(", ", corazonFromFbx)})" : "") +
                      $"; {corazonTestPieces.Count} piezas de prueba ({string.Join(", ", corazonTestPieces)})" +
                      (corazonMissing.Count > 0 ? $"; SIN PIEZA NI PRUEBA: {string.Join(", ", corazonMissing)}" : ""));
        }

        // ---------- Luz y ambiente ----------

        /// <summary>
        /// Anochecer azul y sin sol (§1 y §11 del plano), medido en la pintura: la luz direccional es el cielo del anochecer,
        /// fría y tenue, del norte y de arriba (alumbra las caras de arriba y deja en penumbra las que miran a la cámara, el
        /// frente del pretil y las patas del arco); el ambiente es bajo y azul; el calor lo ponen las luces puntuales del
        /// resplandor del árbol sobre la arena, del propio árbol, de los faroles y de los cristales
        /// (SandboxBuilder.CorazonEfectos.cs). Las cifras están en SandboxBuilder.CorazonKit.cs, junto a <see cref="CSeen"/>,
        /// que calibra los materiales con ellas.
        /// </summary>
        static void BuildCorazonLighting()
        {
            var tree = new GameObject("Cielo del anochecer (luz direccional)").AddComponent<Light>();
            tree.type = LightType.Directional;
            tree.color = new Color(CLuzR, CLuzG, CLuzB);
            tree.intensity = CLuzIntensidad;
            tree.shadows = LightShadows.Soft;
            // Sombras blandas y cortas: «manchas blandas bajo cada cosa».
            tree.shadowStrength = 0.55f;
            tree.transform.rotation = Quaternion.Euler(CLuzElevacion, 180f, 0f);

            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(CCieloR, CCieloG, CCieloB).gamma;
            RenderSettings.ambientEquatorColor = new Color(CHorizonteR, CHorizonteG, CHorizonteB).gamma;
            RenderSettings.ambientGroundColor = new Color(CSueloR, CSueloG, CSueloB).gamma;
            RenderSettings.fog = false;
        }

        static void BuildCorazonAtmosphere(Camera camera)
        {
            var volume = new GameObject("Ambiente (posprocesado)").AddComponent<Volume>();
            volume.isGlobal = true;
            volume.weight = 1f;

            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(CorazonProfilePath);
            if (profile == null)
            {
                if (!AssetDatabase.IsValidFolder(AtmosphereFolder)) AssetDatabase.CreateFolder(Root, "Settings");
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, CorazonProfilePath);
            }
            // Sin tonemapper (pulido de color, 2026-11-25). El proyecto gradúa en LDR (PC_RPAsset, m_ColorGradingMode 0): el tonemapper
            // se aplica a la luz y lo que sale (como mucho su valor de 1,0) pasa por la LUT. Con Neutral, el blanco más claro posible
            // de la escena medía (227, 229, 238) y la copa no pasaba de (205–222, 181–194, 177–191), cuando la pintura llega a
            // (242–252, 209–245, 204–230). Sin tonemapper el color llega entero hasta 255, como suponía CSeen; los tonos de 30 a 130
            // apenas cambian (2 % más oscuros) y los claros ganan el recorrido que les faltaba (tono global: desviación 46 → 50).
            Effect<Tonemapping>(profile).mode.Override(TonemappingMode.None);
            var color = Effect<ColorAdjustments>(profile);
            // Medido (fase 6): con la luz del anochecer la captura salía un 5 % más oscura y 8 puntos menos azul que la pintura;
            // +0,04 más tras oscurecer la copa y el tronco en la ronda de contraste del árbol.
            color.postExposure.Override(0.12f);
            color.contrast.Override(15f);
            color.saturation.Override(5f);
            var balance = Effect<WhiteBalance>(profile);
            balance.temperature.Override(-5f);
            balance.tint.Override(0f);
            // Faroles, cristales, glifos y la luz del árbol brillan (emisiones cerca de 1).
            var bloom = Effect<Bloom>(profile);
            // Bajado en la ronda de contraste del árbol: con 0,9 / 0,9 suavizaba el contorno de la copa.
            bloom.threshold.Override(1f);
            bloom.intensity.Override(0.55f);
            bloom.scatter.Override(0.68f);
            bloom.clamp.Override(16f);
            bloom.tint.Override(new Color(1f, 0.88f, 0.7f));
            bloom.highQualityFiltering.Override(true);
            var vignette = Effect<Vignette>(profile);
            vignette.intensity.Override(0.25f);
            vignette.smoothness.Override(0.5f);
            vignette.color.Override(new Color(0.03f, 0.05f, 0.07f));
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

        static void BuildCorazonReviewCamera(Transform world)
        {
            var go = new GameObject("Vista de revisión");
            go.transform.SetParent(world, false);
            go.transform.SetPositionAndRotation(CorazonReviewPosition, Quaternion.identity);
            var review = go.AddComponent<Camera>();
            review.nearClipPlane = 8f;
            review.farClipPlane = 340f;
            review.allowHDR = true;
            review.clearFlags = CameraClearFlags.SolidColor;
            review.backgroundColor = CorazonBackground;
            review.enabled = false;
            review.GetUniversalAdditionalCameraData().renderPostProcessing = true;
        }

        // ---------- Mundo ----------

        static void BuildCorazonWorld(Transform world)
        {
            BuildCorazonGround(world);        // terreno, sectores de la arena, caminos, arroyo y fondo (CorazonSuelo)
            BuildCorazonRing(world);          // muro del anillo, pilares con farol y escalinata (CorazonAnillo)
            BuildCorazonSeal(world);          // sello, zonas seguras, nichos, conductos y juntas (CorazonAnillo)
            BuildCorazonTree(world);          // el árbol (CorazonExterior)
            BuildCorazonOutside(world);       // arco, campanario, refugio, escalera, vallas, ruinas, rocas, flores (CorazonExterior)
            BuildCorazonForest(world);        // bosque y límite (CorazonBosque)
            BuildCorazonLights(world);        // luces, halos, hilos, estelas, motas y pétalos (CorazonEfectos)
            CTreeOcclusion(world);            // qué se oculta del árbol con el gato debajo o detrás, por grupos (CorazonExterior)
            SaveCorazonMeshes();
            Rendimiento.Apply(world);
        }
    }
}
