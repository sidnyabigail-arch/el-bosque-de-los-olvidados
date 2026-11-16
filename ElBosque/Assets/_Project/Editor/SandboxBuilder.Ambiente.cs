using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Ambiente pintado de Valdara (H8, concepto Art/Regions/conceptos-v1/01-valdara.png): luz dorada
    /// cálida, verdes ricos pero apagados, sombras de verde azulado, luces color crema y ventanas y faroles
    /// que brillan. Crea o actualiza el perfil de posprocesado (Settings/Valdara_Ambiente.asset), pone un
    /// volumen global en la escena y añade la oclusión ambiental de URP al renderizador de PC sin tocar el
    /// pase de bordes. La corrección es la misma en las tres fases: TimeOfDay solo cambia la luz, y sus
    /// preajustes de tarde, noche y amanecer ya cuentan con ella. Nada de profundidad de campo, desenfoque
    /// de movimiento ni grano. Se puede volver a ejecutar: actualiza el perfil y la oclusión que ya existan.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string AtmosphereFolder = Root + "/Settings";
        const string AtmosphereProfilePath = AtmosphereFolder + "/Valdara_Ambiente.asset";
        const string PcRendererPath = "Assets/Settings/PC_Renderer.asset";
        const string OcclusionFeatureName = "Oclusión ambiental";

        /// <summary>Volumen global con el perfil del ambiente; la cámara dibuja el posprocesado y lo recibe.</summary>
        static void BuildAtmosphere(Camera camera)
        {
            var volume = new GameObject("Ambiente (posprocesado)").AddComponent<Volume>();
            volume.isGlobal = true;
            volume.weight = 1f;
            volume.sharedProfile = AtmosphereProfile();

            // HDR: solo la emisión (por encima de 1) pasa el umbral del resplandor.
            camera.allowHDR = true;
            UniversalAdditionalCameraData data = camera.GetUniversalAdditionalCameraData();
            data.renderPostProcessing = true;
            data.volumeLayerMask |= 1 << volume.gameObject.layer;

            SetupOcclusion();
            CheckPipeline();
            AssetDatabase.SaveAssets();
        }

        static VolumeProfile AtmosphereProfile()
        {
            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(AtmosphereProfilePath);
            if (profile == null)
            {
                if (!AssetDatabase.IsValidFolder(AtmosphereFolder)) AssetDatabase.CreateFolder(Root, "Settings");
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, AtmosphereProfilePath);
            }

            // Mapeo neutro: casi no toca los tonos oscuros y medios (sombras, hierba, caminos) y redondea las
            // luces (enlucido y flores al sol, ventanas) en vez de quemarlas en blanco.
            Effect<Tonemapping>(profile).mode.Override(TonemappingMode.Neutral);

            // Medido en capturas de juego contra el concepto: con más saturación la hierba salía lima y el
            // empedrado amarillo; así queda oliva (≈114,106,54) y rosado (≈148,127,95).
            var color = Effect<ColorAdjustments>(profile);
            color.postExposure.Override(0.3f);
            color.contrast.Override(12f);
            color.saturation.Override(4f);

            // Un punto más fresco que la luz de tarde, para que el sol cálido no apague el azul.
            var balance = Effect<WhiteBalance>(profile);
            balance.temperature.Override(-2f);
            balance.tint.Override(-2f);

            // Sombras de verde azulado, tonos medios neutros (el dorado ya lo pone el sol) y luces crema. Los límites van en luminancia
            // lineal, medida en Valdara: sombra por debajo de 0,16, hierba y caminos al sol entre 0,2 y 0,3,
            // enlucido al sol por encima de 0,5. De noche casi todo cae en la sombra (TimeOfDay lo compensa).
            var tones = Effect<ShadowsMidtonesHighlights>(profile);
            tones.shadows.Override(new Vector4(0.88f, 0.96f, 1.05f, 0f));
            tones.midtones.Override(new Vector4(1f, 1f, 1f, 0f));
            tones.highlights.Override(new Vector4(1f, 0.99f, 0.97f, 0f));
            tones.shadowsStart.Override(0.05f);
            tones.shadowsEnd.Override(0.16f);
            tones.highlightsStart.Override(0.3f);
            tones.highlightsEnd.Override(0.85f);

            // Resplandor de ventanas y faroles. El umbral (1,25 en gamma, unos 1,67 en lineal, rodilla desde
            // 0,83) deja fuera las superficies al sol (hasta 1,1–1,4) y recoge la emisión (2,5–4).
            var bloom = Effect<Bloom>(profile);
            bloom.threshold.Override(1.25f);
            bloom.intensity.Override(0.8f);
            bloom.scatter.Override(0.6f);
            bloom.clamp.Override(16f);
            bloom.tint.Override(new Color(1f, 0.9f, 0.76f));
            bloom.highQualityFiltering.Override(true);
            bloom.filter.Override(BloomFilterMode.Gaussian);
            bloom.downscale.Override(BloomDownscaleMode.Half);
            bloom.maxIterations.Override(6);

            // Viñeta suave, de color ciruela oscuro y no negro, para cerrar el encuadre sin apagar la noche.
            var vignette = Effect<Vignette>(profile);
            vignette.intensity.Override(0.18f);
            vignette.smoothness.Override(0.45f);
            vignette.color.Override(new Color(0.1f, 0.07f, 0.08f));
            vignette.rounded.Override(false);

            // Apagados a propósito, por si el perfil de calidad de URP (SampleSceneProfile) los activa:
            // desenfocan o ensucian el dibujo.
            Effect<DepthOfField>(profile).mode.Override(DepthOfFieldMode.Off);
            Effect<MotionBlur>(profile).intensity.Override(0f);
            Effect<FilmGrain>(profile).intensity.Override(0f);
            Effect<ChromaticAberration>(profile).intensity.Override(0f);
            Effect<LensDistortion>(profile).intensity.Override(0f);
            Effect<PaniniProjection>(profile).distance.Override(0f);

            EditorUtility.SetDirty(profile);
            return profile;
        }

        /// <summary>Efecto del perfil (lo crea como subasset si falta) activo y listo para fijar valores.</summary>
        static T Effect<T>(VolumeProfile profile) where T : VolumeComponent
        {
            if (!profile.TryGet(out T effect))
            {
                effect = profile.Add<T>();
                AssetDatabase.AddObjectToAsset(effect, profile);
            }
            effect.active = true;
            EditorUtility.SetDirty(effect);
            return effect;
        }

        /// <summary>
        /// Oclusión ambiental de pantalla (SSAO) en el renderizador de PC: sombras de contacto suaves bajo
        /// casas, árboles, vallas y rocas, como en el concepto. Dibujo.shader no lee la textura de oclusión,
        /// así que se aplica «después de opacos» (multiplica el color antes de los transparentes, y antes del
        /// pase de bordes, que sigue negro encima). El renderizador de móvil no la lleva, por coste.
        /// </summary>
        static void SetupOcclusion()
        {
            var renderer = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(PcRendererPath);
            if (renderer == null)
            {
                Debug.LogWarning($"[El Bosque] No se encontró {PcRendererPath}; el ambiente queda sin oclusión ambiental");
                return;
            }

            var feature = renderer.rendererFeatures.OfType<ScreenSpaceAmbientOcclusion>().FirstOrDefault();
            if (feature == null)
            {
                // Mismo alta que el pase de bordes (PixelArt.SetupRenderer): subasset, lista y mapa de identificadores.
                feature = ScriptableObject.CreateInstance<ScreenSpaceAmbientOcclusion>();
                feature.name = OcclusionFeatureName;
                AssetDatabase.AddObjectToAsset(feature, renderer);
                renderer.rendererFeatures.Add(feature);
                AssetDatabase.SaveAssets();
                AssetDatabase.TryGetGUIDAndLocalFileIdentifier(feature, out string _, out long id);
                var serialized = new SerializedObject(renderer);
                SerializedProperty map = serialized.FindProperty("m_RendererFeatureMap");
                map.arraySize++;
                map.GetArrayElementAtIndex(map.arraySize - 1).longValue = id;
                serialized.ApplyModifiedPropertiesWithoutUndo();
            }

            // Los ajustes son internos de URP: se fijan por sus nombres serializados. Enumeraciones de
            // ScreenSpaceAmbientOcclusionSettings: Source 1 = DepthNormals, NormalSamples 1 = Medium,
            // Samples 1 = Medium, BlurQuality 0 = High (bilateral), AOMethod 0 = BlueNoise.
            Set(feature, "m_Settings.AfterOpaque", p => p.boolValue = true);
            Set(feature, "m_Settings.Downsample", p => p.boolValue = false);
            SetInt(feature, "m_Settings.Source", 1);
            SetInt(feature, "m_Settings.NormalSamples", 1);
            SetInt(feature, "m_Settings.Samples", 1);
            SetInt(feature, "m_Settings.BlurQuality", 0);
            SetInt(feature, "m_Settings.AOMethod", 0);
            SetInt(feature, "m_Settings.SampleCount", -1);
            // Radio en metros: contacto de casas y troncos sin oscurecer praderas enteras. El alcance cubre la
            // cámara ISO (a 40 m) y la vista de revisión (a 108 m y más).
            SetFloat(feature, "m_Settings.Intensity", 1.2f);
            SetFloat(feature, "m_Settings.Radius", 0.35f);
            SetFloat(feature, "m_Settings.Falloff", 220f);
            SetFloat(feature, "m_Settings.DirectLightingStrength", 0.25f);
            feature.SetActive(true);
            EditorUtility.SetDirty(feature);
            EditorUtility.SetDirty(renderer);
            // Reconstruye los pases del renderizador con la oclusión ya configurada.
            renderer.SetDirty();
        }

        /// <summary>Avisa si el recurso de URP no deja ver el ambiente (sin HDR o sin datos de posprocesado).</summary>
        static void CheckPipeline()
        {
            foreach (string guid in AssetDatabase.FindAssets("t:UniversalRenderPipelineAsset", new[] { "Assets/Settings" }))
            {
                var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(AssetDatabase.GUIDToAssetPath(guid));
                if (pipeline != null && !pipeline.supportsHDR)
                    Debug.LogWarning($"[El Bosque] {pipeline.name} no tiene HDR: sin él no hay resplandor en ventanas ni faroles");
            }
            foreach (string guid in AssetDatabase.FindAssets("t:UniversalRendererData", new[] { "Assets/Settings" }))
            {
                var renderer = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(AssetDatabase.GUIDToAssetPath(guid));
                if (renderer != null && renderer.postProcessData == null)
                    Debug.LogWarning($"[El Bosque] {renderer.name} no tiene PostProcessData: el posprocesado no se dibuja");
            }
        }
    }
}
