using ElBosque.Core;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static partial void AplicarAtmosferaRegional(VolumeProfile perfil, string region, TimeOfDay.Phase fase);

        static VolumeProfile PerfilDeVolumenRegional(string region, TimeOfDay.Phase fase, string nombre)
        {
            const string carpeta = AtmosphereFolder + "/Luz";
            if (!AssetDatabase.IsValidFolder(carpeta)) AssetDatabase.CreateFolder(AtmosphereFolder, "Luz");
            string ruta = $"{carpeta}/{region}-{nombre}.asset";
            var perfil = AssetDatabase.LoadAssetAtPath<VolumeProfile>(ruta);
            if (!perfil)
            {
                perfil = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(perfil, ruta);
            }
            if (region == "Valdara") GraduarValdara(perfil, fase);
            AplicarAtmosferaRegional(perfil, region, fase);
            EditorUtility.SetDirty(perfil);
            AssetDatabase.SaveAssetIfDirty(perfil);
            return perfil;
        }

        static void GraduarValdara(VolumeProfile perfil, TimeOfDay.Phase fase)
        {
            bool noche = fase == TimeOfDay.Phase.Night;
            bool alba = fase == TimeOfDay.Phase.Dawn;
            var ajustes = Effect<ColorAdjustments>(perfil);
            ajustes.postExposure.Override(noche ? 1.12f : alba ? 1.86f : 1.48f);
            ajustes.contrast.Override(noche ? 17f : alba ? 31f : 36f);
            ajustes.saturation.Override(noche ? 6f : 5f);
            var balance = Effect<WhiteBalance>(perfil);
            balance.temperature.Override(noche ? -2f : 0);
            balance.tint.Override(noche ? -4f : -2f);

            var tonos = Effect<ShadowsMidtonesHighlights>(perfil);
            tonos.shadows.Override(noche ? new Vector4(.84f, .98f, 1.04f, 0) : new Vector4(alba ? .80f : .89f, 1f, alba ? 1.15f : 1.07f, 0));
            tonos.midtones.Override(new Vector4(1, 1, 1, 0));
            tonos.highlights.Override(noche ? new Vector4(1.31f, 1f, .76f, 0) : new Vector4(1.045f, 1f, .96f, 0));
            tonos.shadowsStart.Override(.035f);
            tonos.shadowsEnd.Override(.17f);
            tonos.highlightsStart.Override(noche ? .20f : .28f);
            tonos.highlightsEnd.Override(noche ? .68f : .78f);

            var bloom = Effect<Bloom>(perfil);
            bloom.threshold.Override(noche ? .90f : 1.22f);
            bloom.intensity.Override(noche ? 1.12f : .68f);
            bloom.scatter.Override(noche ? .63f : .56f);
            bloom.tint.Override(new Color(1f, .94f, .83f));

            var vignette = Effect<Vignette>(perfil);
            vignette.intensity.Override(noche ? .43f : alba ? .34f : .38f);
            vignette.smoothness.Override(noche ? .52f : .48f);
            vignette.color.Override(new Color(.055f, .07f, .075f));
        }
    }
}
